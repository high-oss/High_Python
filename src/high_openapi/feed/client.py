# Copyright (c) 2026 Truestock
# SPDX-License-Identifier: MIT

"""``AsyncHighFeed`` and ``HighFeed`` — the live datafeed clients, a separate
pair beside ``HighClient``/``AsyncHighClient``, built from the same options.

::

    from high_openapi import AsyncHighFeed

    async def main():
        feed = AsyncHighFeed(access_token=access_token)
        await feed.connect()
        await feed.subscribe_quotes(["NSE@2885"])
        async for event in feed:
            print(event)

::

    from high_openapi import HighFeed

    feed = HighFeed(access_token=access_token)
    feed.add_listener(print)
    feed.connect()
    feed.subscribe_quotes(["NSE@2885"])

The transport is the vendored HyperSync library (see :mod:`._transport`): it
is a process-wide singleton, so **only one feed can be connected at a time**.

**Production only.** ``open-feed.high.live`` — there is no sandbox feed, so a
client resolved to the sandbox environment refuses to construct at all.

**Auth is a gate.** ``connect()`` returns once the server has accepted the
access token; nothing may be subscribed before that. A rejected token raises
:class:`~high_openapi.feed.errors.HighFeedAuthError` and is never retried.
Reconnection applies only to a connection lost *after* a successful connect,
and restores the channel modes and every subscription. A token rejected during
a reconnect ends the feed: the async iterator raises it, and so does the next
call on the client.

**Public surface is scrip keys, not feed identifiers.** Quotes and depth take
ordinary HIGH scrip keys (an index key is rejected: use the index methods).
Indices take only keys from the committed index table.
"""

from __future__ import annotations

import asyncio
import threading
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, Iterable, List, Optional, Set, Tuple, Union

from .._engine import backoff_ms
from ..config import HighClientOptions, ResolvedConfig, resolve_config
from . import _protocol, _transport, translate
from .args import FeedChannel, FeedMode, FeedRequest, ScripKey
from .errors import HighFeedAuthError, HighFeedError, HighFeedLimitError
from .models import ClientMessage, FeedEvent

__all__ = ["AsyncHighFeed", "HighFeed"]

ScripKeys = Union[str, ScripKey, Iterable[Union[str, ScripKey]], FeedRequest]
Mode = Optional[Union[FeedMode, str]]
Listener = Callable[[FeedEvent], None]
MessageListener = Callable[[ClientMessage], None]

_STOP = object()

# Events kept for the async iterator before the oldest is dropped.
_MAX_UNREAD_EVENTS = 10_000
_MAX_RECONNECT_DELAY_MS = 10_000
# A connection must last this long for the delay to start from the bottom again.
_STABLE_SECONDS = 30.0

# Subscription kind -> the feed it is made on.
_FEEDS = {"quote": "sf", "depth": "dp", "index": "if"}
# Kind -> mode -> channel. Depth has one channel whatever the mode.
_CHANNELS = {
    "quote": {FeedMode.LITE: FeedChannel.LITE, FeedMode.FULL: FeedChannel.FULL},
    "depth": {FeedMode.LITE: FeedChannel.DEPTH, FeedMode.FULL: FeedChannel.DEPTH},
    "index": {FeedMode.LITE: FeedChannel.INDEX, FeedMode.FULL: FeedChannel.INDEX_FULL},
}
_DEFAULT_MODE = {"quote": FeedMode.FULL, "depth": FeedMode.FULL, "index": FeedMode.LITE}
# Channels the server must be told to send in full; the rest stay lite.
_FULL_CHANNELS = (FeedChannel.FULL, FeedChannel.INDEX_FULL)
# The quote field numbers a lite tick carries: last price, previous close,
# multiplier, precision, change, percent change. The rest are full-only, and are
# withheld when nothing keeps them current. (Index ticks are the same in both
# modes.)
_PRECISION_FIELD = 24
_LITE_QUOTE_FIELDS = frozenset({5, 21, 23, _PRECISION_FIELD, 25, 26})


def _reject_sandbox(config: ResolvedConfig) -> None:
    if config.environment == "sandbox":
        raise ValueError(
            'There is no sandbox datafeed: open-feed.high.live is production-only. '
            'Construct HighFeed/AsyncHighFeed with environment="production" (the default) '
            "or without an environment at all — never with environment=\"sandbox\"."
        )
    if config.ws_base_url is None:
        # Defensive: a config built by hand could reach here without a host.
        raise ValueError("No datafeed host is configured (ws_base_url is unset). Pass ws_base_url explicitly.")


@dataclass
class _Subscription:
    scrip_key: str
    feed_key: str
    channels: Set[int] = field(default_factory=set)


def _resolve(kind: str, scrip_keys: ScripKeys, mode: Mode) -> Tuple[List[str], int]:
    """The caller's argument -> (scrip key strings, channel)."""
    if isinstance(scrip_keys, FeedRequest):
        if mode is not None and scrip_keys.mode is not None and FeedMode(mode) != scrip_keys.mode:
            raise ValueError("The FeedRequest and the mode argument name different modes.")
        mode = scrip_keys.mode if mode is None else mode
        scrip_keys = scrip_keys.scrip_keys
    if isinstance(scrip_keys, (str, ScripKey)):
        scrip_keys = [scrip_keys]
    keys = [str(key) if isinstance(key, ScripKey) else key for key in scrip_keys]
    resolved = _DEFAULT_MODE[kind] if mode is None else FeedMode(mode)
    return keys, _CHANNELS[kind][resolved]


class AsyncHighFeed:
    """The async datafeed client. Delivery is an async iterator
    (``async for event in feed``); :meth:`add_listener` is also available
    for callback-style consumption (it is how the sync :class:`HighFeed`
    bridges events out to its own callers)."""

    def __init__(
        self,
        options: Optional[HighClientOptions] = None,
        *,
        env: Optional[Dict[str, str]] = None,
        **kwargs: Any,
    ) -> None:
        merged: dict = dict(options or {})
        merged.update(kwargs)
        self._init(resolve_config(merged, env))

    @classmethod
    def _from_resolved(cls, config: ResolvedConfig) -> "AsyncHighFeed":
        self = cls.__new__(cls)
        self._init(config)
        return self

    def _init(self, config: ResolvedConfig) -> None:
        _reject_sandbox(config)
        self.config = config

        # Both keyed by (feed, lower-cased feed key). Subscriptions outlive a
        # reconnect; the merged field state belongs to one connection.
        self._registry: Dict[Tuple[str, str], _Subscription] = {}
        self._states: Dict[Tuple[str, str], _protocol.State] = {}
        # Quotes whose full-only values are out of date: full was dropped and
        # the server has not sent the key in full since.
        self._stale: Set[Tuple[str, str]] = set()

        self._conn: Optional[_transport.Connection] = None
        self._task: Optional["asyncio.Future"] = None
        self._queue: "asyncio.Queue" = asyncio.Queue()
        self._dropped = False  # whether the queue has ever overflowed
        self._attempt = 0  # reconnects since a connection last held
        self._listeners: List[Listener] = []
        self._message_listeners: List[MessageListener] = []

        self._connecting = False
        self._connected = False
        self._closed = False
        self._fatal_error: Optional[Exception] = None

    # -- lifecycle ---------------------------------------------------------

    async def connect(self) -> None:
        """Opens the connection and waits until the server has accepted the
        access token. Raises :class:`~high_openapi.feed.errors.HighFeedAuthError`
        (never retried) when it does not. Only after this returns may
        :meth:`subscribe_quotes` and friends be called."""
        if self._closed:
            raise HighFeedError("This feed client has been closed. Construct a new one to reconnect.")
        if self._fatal_error is not None:
            raise self._fatal_error
        if self._task is not None or self._connecting:
            return  # already connected (or connecting)
        if not self.config.access_token:
            raise HighFeedError("HighFeed needs an access_token. Pass it to the client, or set HIGH_ACCESS_TOKEN.")

        _transport.claim(self, asyncio.get_running_loop())
        self._connecting = True
        try:
            await self._open()
        except BaseException:
            _transport.release(self)
            raise
        finally:
            self._connecting = False
        if self._closed:
            await self._shut_connection()
            raise HighFeedError("This feed client was closed while connecting.")
        self._connected = True
        self._task = asyncio.ensure_future(self._run_forever())
        # A callback, not a finally block: a task cancelled before its first
        # step never runs its body, and the iterator must still be stopped.
        self._task.add_done_callback(lambda _: self._queue.put_nowait(_STOP))

    async def _open(self) -> None:
        self.config.logger.info(f"HIGH feed connecting to {self.config.ws_base_url}")
        conn = _transport.Connection(
            token=self.config.access_token,
            logger=self.config.logger,
            on_data=self._handle_data,
            on_message=self._handle_client_message,
        )
        self._conn = conn
        self._states = {}
        self._stale = set()
        try:
            await conn.open(self.config.ws_base_url, self.config.timeout_ms / 1000)
        except BaseException:
            await conn.close()
            raise
        conn.set_full_mode(_FULL_CHANNELS)
        self.config.logger.info(
            f"HIGH feed authenticated (maxScripPerConn={conn.max_per_connection}, "
            f"maxScripPerReq={conn.max_per_request})"
        )

    async def _shut_connection(self) -> None:
        if self._conn is not None:
            try:
                await self._conn.close()
            except Exception as exc:  # noqa: BLE001 — closing must never raise
                self.config.logger.warn(f"HIGH feed: error while closing: {exc}")

    async def close(self) -> None:
        """Closes the connection. Idempotent. The async iterator stops
        cleanly; no reconnect is attempted."""
        if self._closed:
            return
        self._closed = True
        self._connected = False
        if self._conn is not None:
            self._conn.lost.set()  # wakes the run loop
        if self._task is not None:
            self._task.cancel()
            try:
                await self._task
            except asyncio.CancelledError:
                pass
        else:
            self._queue.put_nowait(_STOP)
        await self._shut_connection()
        _transport.release(self)

    # -- subscription --------------------------------------------------

    async def subscribe_quotes(self, scrip_keys: ScripKeys, mode: Mode = None) -> None:
        """Subscribes to quotes, in :attr:`FeedMode.FULL` unless ``mode``
        says otherwise. Rejects an index key — use :meth:`subscribe_indices`."""
        await self._subscribe("quote", scrip_keys, mode, translate.translate_instrument)

    async def unsubscribe_quotes(self, scrip_keys: ScripKeys, mode: Mode = None) -> None:
        """Drops one mode's subscription; the other mode, if held, stays."""
        await self._unsubscribe("quote", scrip_keys, mode, translate.translate_instrument)

    async def snapshot_quotes(self, scrip_keys: ScripKeys, mode: Mode = None) -> None:
        """Delivers the current values through the normal event stream. A key
        not yet subscribed in this mode is subscribed, and stays so."""
        await self._snapshot("quote", scrip_keys, mode, translate.translate_instrument)

    async def subscribe_depth(self, scrip_keys: ScripKeys) -> None:
        """Subscribes to five-level market depth. Rejects an index key —
        use :meth:`subscribe_indices`."""
        await self._subscribe("depth", scrip_keys, None, translate.translate_instrument)

    async def unsubscribe_depth(self, scrip_keys: ScripKeys) -> None:
        await self._unsubscribe("depth", scrip_keys, None, translate.translate_instrument)

    async def snapshot_depth(self, scrip_keys: ScripKeys) -> None:
        await self._snapshot("depth", scrip_keys, None, translate.translate_instrument)

    async def subscribe_indices(self, scrip_keys: ScripKeys, mode: Mode = None) -> None:
        """Subscribes to index ticks, in :attr:`FeedMode.LITE` unless ``mode``
        says otherwise. Only accepts keys from the committed index table."""
        await self._subscribe("index", scrip_keys, mode, translate.translate_index)

    async def unsubscribe_indices(self, scrip_keys: ScripKeys, mode: Mode = None) -> None:
        await self._unsubscribe("index", scrip_keys, mode, translate.translate_index)

    async def snapshot_indices(self, scrip_keys: ScripKeys, mode: Mode = None) -> None:
        await self._snapshot("index", scrip_keys, mode, translate.translate_index)

    def _translate(self, kind: str, scrip_keys: ScripKeys, mode: Mode, translator):
        """Validates every key before anything is sent. Returns the channel and
        ``{registry key: (scrip key, feed key)}``."""
        self._require_connected()
        keys, channel = _resolve(kind, scrip_keys, mode)
        wanted: Dict[Tuple[str, str], Tuple[str, str]] = {}
        for key in keys:
            segment, identifier = translator(key)
            feed_key = f"{segment}|{identifier}"
            wanted.setdefault((_FEEDS[kind], feed_key.lower()), (key, feed_key))
        return int(channel), wanted

    async def _subscribe(self, kind: str, scrip_keys: ScripKeys, mode: Mode, translator) -> None:
        channel, wanted = self._translate(kind, scrip_keys, mode, translator)
        if wanted:
            self._add(_FEEDS[kind], channel, wanted)

    def _add(self, feed: str, channel: int, wanted: Dict[Tuple[str, str], Tuple[str, str]]) -> None:
        limit = self._conn.max_per_connection
        # Unique scrip keys: quotes and depth of one instrument count once.
        held = {feed_key for _, feed_key in self._registry}
        new = {feed_key for _, feed_key in wanted} - held
        total = len(held) + len(new)
        if new and total > limit:
            raise HighFeedLimitError(
                f"Subscribing would bring this connection to {total} scrips, over its maximum of {limit}.",
                requested=total, limit=limit,
            )
        for reg, (scrip_key, feed_key) in wanted.items():
            self._registry.setdefault(reg, _Subscription(scrip_key, feed_key)).channels.add(channel)
        self._send(self._conn.subscribe, feed, [feed_key for _, feed_key in wanted.values()], channel)

    async def _unsubscribe(self, kind: str, scrip_keys: ScripKeys, mode: Mode, translator) -> None:
        channel, wanted = self._translate(kind, scrip_keys, mode, translator)
        held = []
        for reg in wanted:
            subscription = self._registry.get(reg)
            if subscription is None or channel not in subscription.channels:
                continue
            subscription.channels.discard(channel)
            if channel == FeedChannel.FULL:
                self._stale.add(reg)
            if not subscription.channels:
                del self._registry[reg]
            held.append(subscription.feed_key)
        if held:
            self._send(self._conn.unsubscribe, _FEEDS[kind], held, channel)

    async def _snapshot(self, kind: str, scrip_keys: ScripKeys, mode: Mode, translator) -> None:
        channel, wanted = self._translate(kind, scrip_keys, mode, translator)
        feed = _FEEDS[kind]
        held = {
            reg: value for reg, value in wanted.items()
            if reg in self._registry and channel in self._registry[reg].channels
        }
        new = {reg: value for reg, value in wanted.items() if reg not in held}
        if new:
            self._add(feed, channel, new)  # the server answers with a snapshot
        if held:
            for group in _protocol.chunk([feed_key for _, feed_key in held.values()], self._conn.max_per_request):
                try:
                    self._conn.snapshot(feed, group)
                except Exception as exc:  # noqa: BLE001 — as in _send
                    self.config.logger.warn(f"HIGH feed: could not request a snapshot of {len(group)} scrip(s): {exc}")
            # The library passes on only values that differ from what it
            # already holds, so hand over what is known now.
            for reg in held:
                state = self._states.get(reg)
                if state:
                    self._deliver(reg, state, set(state))

    def _send(self, method, feed: str, feed_keys: List[str], channel: int) -> None:
        """Sends in batches. A batch that cannot be sent is logged and does not
        stop the rest: the registry, already updated, is what a reconnect
        replays."""
        for group in _protocol.chunk(feed_keys, self._conn.max_per_request):
            self.config.logger.debug(f"HIGH feed -> {method.__name__} {feed} channel {channel}: {len(group)} scrip(s)")
            try:
                method(feed, group, channel)
            except Exception as exc:  # noqa: BLE001
                self.config.logger.warn(f"HIGH feed: could not send {len(group)} scrip(s) to {method.__name__}: {exc}")

    def _resubscribe_all(self) -> None:
        groups: Dict[Tuple[str, int], List[str]] = {}
        for (feed, _), subscription in self._registry.items():
            for channel in subscription.channels:
                groups.setdefault((feed, channel), []).append(subscription.feed_key)
        total = len({feed_key for _, feed_key in self._registry})
        if total > self._conn.max_per_connection:
            self.config.logger.warn(
                f"HIGH feed: the server now allows {self._conn.max_per_connection} scrips and {total} are "
                "subscribed; it may refuse some"
            )
        for (feed, channel), feed_keys in groups.items():
            self._send(self._conn.subscribe, feed, feed_keys, channel)

    def _require_connected(self) -> None:
        if self._closed:
            raise HighFeedError("This feed client has been closed.")
        if self._fatal_error is not None:
            raise self._fatal_error
        if not self._connected:
            raise HighFeedError("HighFeed is not connected. Call (and await) connect() before subscribing.")

    # -- delivery ---------------------------------------------------------

    def _handle_data(self, conn, feed: str, feed_key: str, indices: List[int], values: List[int]) -> None:
        if conn is not self._conn or self._closed:
            return
        reg = (feed, feed_key.lower())
        # Merged even with no subscription: the library keeps the values it has
        # sent and will not repeat them if the key is subscribed again.
        state = self._states.setdefault(reg, {})
        changed = _protocol.merge(state, indices, values)
        # A snapshot (it carries the precision) or any full-only value on a key
        # held in full means the stored values are current again.
        if reg in self._stale and self._holds_full(reg):
            if _PRECISION_FIELD in changed or changed - _LITE_QUOTE_FIELDS:
                self._stale.discard(reg)
        self._deliver(reg, state, changed)

    def _holds_full(self, reg: Tuple[str, str]) -> bool:
        subscription = self._registry.get(reg)
        return subscription is not None and FeedChannel.FULL in subscription.channels

    def _deliver(self, reg: Tuple[str, str], state: _protocol.State, changed: Set[int]) -> None:
        subscription = self._registry.get(reg)
        if subscription is None:
            return
        feed, scrip_key = reg[0], subscription.scrip_key
        if feed == "sf":
            if not self._holds_full(reg) or reg in self._stale:
                state = {index: value for index, value in state.items() if index in _LITE_QUOTE_FIELDS}
                changed = changed & _LITE_QUOTE_FIELDS
            events = [
                _protocol.build_quote(scrip_key, state, changed),
                _protocol.build_top_of_book(scrip_key, state, changed),
            ]
        elif feed == "dp":
            events = [_protocol.build_depth(scrip_key, state, changed)]
        else:
            name = subscription.feed_key.split("|", 1)[1]
            events = [_protocol.build_index(scrip_key, name, state, changed)]
        for event in events:
            if event is not None:
                self._emit(event)

    def _emit(self, event: FeedEvent) -> None:
        if self._queue.qsize() >= _MAX_UNREAD_EVENTS:
            self._queue.get_nowait()
            if not self._dropped:
                self._dropped = True
                # Expected when only listeners are used, so not a warning.
                self.config.logger.debug(
                    f"HIGH feed: over {_MAX_UNREAD_EVENTS} unread events, dropping the oldest"
                )
        self._queue.put_nowait(event)
        self._notify(self._listeners, event)

    def _handle_client_message(self, conn, text: str) -> None:
        if conn is self._conn and not self._closed:
            self._notify(self._message_listeners, ClientMessage(message=text))

    def _notify(self, listeners, item) -> None:
        for listener in list(listeners):
            try:
                listener(item)
            except Exception as exc:  # noqa: BLE001 — a listener's bug must not kill the feed
                self.config.logger.error("HIGH feed: a listener raised while handling an event", str(exc))

    # -- reconnect --------------------------------------------------------

    async def _run_forever(self) -> None:
        loop = asyncio.get_running_loop()
        while not self._closed:
            since = loop.time()
            await self._wait_until_lost()
            if self._closed:
                return
            # A server that accepts and then drops (a connection limit, say)
            # must not be hammered: only a connection that held resets the delay.
            if loop.time() - since >= _STABLE_SECONDS:
                self._attempt = 0
            self._connected = False
            self.config.logger.error("HIGH feed: connection lost, reconnecting")
            await self._shut_connection()
            if not await self._reconnect_with_backoff():
                return

    async def _wait_until_lost(self) -> None:
        # The library drops some connections without calling back, so its
        # status is polled as well.
        while self._conn.alive:
            try:
                await asyncio.wait_for(self._conn.lost.wait(), min(0.25, _transport.IDLE_TIMEOUT / 10))
            except asyncio.TimeoutError:
                self._conn.check_idle()

    async def _reconnect_with_backoff(self) -> bool:
        while not self._closed:
            attempt = self._attempt
            delay_ms = min(backoff_ms(min(attempt, 16)), _MAX_RECONNECT_DELAY_MS)
            self.config.logger.warn(f"HIGH feed: reconnect attempt {attempt + 1} in {delay_ms:.0f}ms")
            await asyncio.sleep(delay_ms / 1000)
            self._attempt = attempt = attempt + 1
            try:
                await self._open()
                self._resubscribe_all()
            except HighFeedAuthError as exc:
                # Never retried: the server will keep refusing. Surfaced to
                # whoever is consuming events (see __anext__).
                self._fatal_error = exc
                self.config.logger.error(f"HIGH feed: reconnect auth failed, giving up: {exc}")
                _transport.release(self)
                return False
            except Exception as exc:  # noqa: BLE001 — any other failure just tries again
                await self._shut_connection()
                self.config.logger.warn(f"HIGH feed: reconnect attempt {attempt} failed: {exc}")
                continue
            self._connected = True
            self.config.logger.info("HIGH feed: reconnected and resubscribed everything")
            return True
        return False

    # -- async iteration -------------------------------------------------

    def __aiter__(self) -> "AsyncHighFeed":
        return self

    async def __anext__(self) -> FeedEvent:
        item = await self._queue.get()
        if item is _STOP:
            if self._fatal_error is not None:
                raise self._fatal_error
            raise StopAsyncIteration
        return item

    # -- callback listeners ------------------------------------------------

    def add_listener(self, callback: Listener):
        self._listeners.append(callback)
        return callback

    def remove_listener(self, callback: Listener) -> None:
        try:
            self._listeners.remove(callback)
        except ValueError:
            pass

    def add_message_listener(self, callback: MessageListener):
        """Registers for text messages the server addresses to this client."""
        self._message_listeners.append(callback)
        return callback

    def remove_message_listener(self, callback: MessageListener) -> None:
        try:
            self._message_listeners.remove(callback)
        except ValueError:
            pass


class HighFeed:
    """The synchronous datafeed client. Runs :class:`AsyncHighFeed` on a
    dedicated background thread and its own event loop; every method here
    blocks until the corresponding async operation completes. Delivery is by
    callback: register with :meth:`add_listener` (before or after
    :meth:`connect`) and it is invoked, from the background thread, with
    every event the feed delivers."""

    def __init__(
        self,
        options: Optional[HighClientOptions] = None,
        *,
        env: Optional[Dict[str, str]] = None,
        **kwargs: Any,
    ) -> None:
        merged: dict = dict(options or {})
        merged.update(kwargs)
        self.config: ResolvedConfig = resolve_config(merged, env)
        _reject_sandbox(self.config)  # fail fast, before ever starting a thread

        self._loop: Optional[asyncio.AbstractEventLoop] = None
        self._thread: Optional[threading.Thread] = None
        self._async: Optional[AsyncHighFeed] = None
        self._listeners: List[Listener] = []
        self._message_listeners: List[MessageListener] = []
        self._lock = threading.Lock()

    def _ensure_started(self) -> None:
        if self._loop is not None:
            return
        ready = threading.Event()

        def _run() -> None:
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            self._async = AsyncHighFeed._from_resolved(self.config)
            for callback in self._listeners:
                self._async.add_listener(callback)
            for message_callback in self._message_listeners:
                self._async.add_message_listener(message_callback)
            self._loop = loop
            ready.set()
            loop.run_forever()

        self._thread = threading.Thread(target=_run, name="high-feed", daemon=True)
        self._thread.start()
        ready.wait()

    def _call(self, factory: Callable[[], "asyncio.Future"], timeout: Optional[float] = None):
        self._ensure_started()
        future = asyncio.run_coroutine_threadsafe(factory(), self._loop)
        return future.result(timeout=timeout)

    def connect(self) -> None:
        self._call(lambda: self._async.connect())

    def close(self) -> None:
        if self._loop is None:
            return
        try:
            self._call(lambda: self._async.close(), timeout=10)
        finally:
            loop = self._loop
            loop.call_soon_threadsafe(loop.stop)
            if self._thread is not None:
                self._thread.join(timeout=5)
            self._loop = None

    def subscribe_quotes(self, scrip_keys: ScripKeys, mode: Mode = None) -> None:
        self._call(lambda: self._async.subscribe_quotes(scrip_keys, mode))

    def unsubscribe_quotes(self, scrip_keys: ScripKeys, mode: Mode = None) -> None:
        self._call(lambda: self._async.unsubscribe_quotes(scrip_keys, mode))

    def snapshot_quotes(self, scrip_keys: ScripKeys, mode: Mode = None) -> None:
        self._call(lambda: self._async.snapshot_quotes(scrip_keys, mode))

    def subscribe_depth(self, scrip_keys: ScripKeys) -> None:
        self._call(lambda: self._async.subscribe_depth(scrip_keys))

    def unsubscribe_depth(self, scrip_keys: ScripKeys) -> None:
        self._call(lambda: self._async.unsubscribe_depth(scrip_keys))

    def snapshot_depth(self, scrip_keys: ScripKeys) -> None:
        self._call(lambda: self._async.snapshot_depth(scrip_keys))

    def subscribe_indices(self, scrip_keys: ScripKeys, mode: Mode = None) -> None:
        self._call(lambda: self._async.subscribe_indices(scrip_keys, mode))

    def unsubscribe_indices(self, scrip_keys: ScripKeys, mode: Mode = None) -> None:
        self._call(lambda: self._async.unsubscribe_indices(scrip_keys, mode))

    def snapshot_indices(self, scrip_keys: ScripKeys, mode: Mode = None) -> None:
        self._call(lambda: self._async.snapshot_indices(scrip_keys, mode))

    def add_listener(self, callback: Listener):
        with self._lock:
            self._listeners.append(callback)
            if self._async is not None:
                self._async.add_listener(callback)
        return callback

    def remove_listener(self, callback: Listener) -> None:
        with self._lock:
            if callback in self._listeners:
                self._listeners.remove(callback)
            if self._async is not None:
                self._async.remove_listener(callback)

    def add_message_listener(self, callback: MessageListener):
        """Registers for text messages the server addresses to this client."""
        with self._lock:
            self._message_listeners.append(callback)
            if self._async is not None:
                self._async.add_message_listener(callback)
        return callback

    def remove_message_listener(self, callback: MessageListener) -> None:
        with self._lock:
            if callback in self._message_listeners:
                self._message_listeners.remove(callback)
            if self._async is not None:
                self._async.remove_message_listener(callback)

    def __enter__(self) -> "HighFeed":
        return self

    def __exit__(self, *exc_info: Any) -> None:
        self.close()
