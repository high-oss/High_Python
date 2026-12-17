# Copyright (c) 2026 Truestock
# SPDX-License-Identifier: MIT

"""The only module that talks to the vendored HyperSync library.

The library is thread based (websocket-client) and a process-wide singleton.
:class:`Connection` is one connect attempt: its callbacks arrive on the
library's socket thread and are moved onto the owning asyncio loop.

The library logs to ``logs/pythonsdk.log`` in the working directory by
default. That is switched off here, at import; its lines go to the SDK's own
logger at debug level, with the access token masked.
"""

from __future__ import annotations

import asyncio
import re
import threading
import time
from typing import Any, Callable, List, Optional, Sequence, Tuple
from urllib.parse import urlsplit

from .._vendor.hypersync.hsconnection import HSConnection
from .._vendor.hypersync.hsenums import ChannelModes, ConnectionStatus
from .._vendor.hypersync.hsfeedlistener import HSFeedListener
from .._vendor.hypersync.hslog import HSLog
from ..logger import Logger
from .args import FeedChannel
from .errors import HighFeedAuthError, HighFeedError

# The datafeed's limits: scrips in one request, and unique scrip keys on one
# connection. A server that declares less is obeyed.
MAX_PER_REQUEST = 100
MAX_PER_CONNECTION = 2000

_AUTH_REJECTED = 11001
_LOST_CODES = frozenset({11001, 11003, 11006, 11007, 11043, 11044, 13000})
# A connection that says nothing for this long, despite being asked to half way
# through, is dead. The library pings but never notices a missing reply.
IDLE_TIMEOUT = 30.0

# A close frame with one of these codes (normal, policy violation) and no answer
# to the token is the server declining it. Anything else — a cut connection, a
# restart, an overloaded proxy — is a transport failure.
_REFUSAL_CLOSE_CODES = frozenset({1000, 1008})
_CLOSE_FRAME = 8  # WebSocket opcode

_LIMITS = re.compile(r"maxScripsPerReq : (\d+), maxScripsPerConn : (\d+)")


class _NoFile:
    """Stands in for the library's file logger."""

    def info(self, *_: Any) -> None:
        pass


HSLog._logger = _NoFile()

_owner_lock = threading.Lock()
_owner: Optional[Tuple[Any, asyncio.AbstractEventLoop]] = None


def claim(owner: Any, loop: asyncio.AbstractEventLoop) -> None:
    """Reserves the process's one live connection for ``owner``."""
    global _owner
    with _owner_lock:
        if _owner is not None and _owner[0] is not owner and not _owner[1].is_closed():
            raise HighFeedError(
                "Only one live datafeed connection is possible per process (the vendored HyperSync client "
                "is a singleton). close() the other HighFeed/AsyncHighFeed first."
            )
        _owner = (owner, loop)


def release(owner: Any) -> None:
    global _owner
    with _owner_lock:
        if _owner is not None and _owner[0] is owner:
            _owner = None
            HSLog.on_log = None


class Connection(HSFeedListener):
    def __init__(
        self,
        *,
        token: str,
        logger: Logger,
        on_data: Callable[["Connection", str, str, List[int], List[int]], None],
        on_message: Callable[["Connection", str], None],
    ) -> None:
        self._token = token
        self._logger = logger
        self._on_data = on_data
        self._on_message = on_message
        self._hs = HSConnection.get_instance()
        self._loop = asyncio.get_running_loop()
        self._opened: "asyncio.Future" = self._loop.create_future()
        self.lost = asyncio.Event()
        self.max_per_request = MAX_PER_REQUEST
        self.max_per_connection = MAX_PER_CONNECTION
        self._heard = time.monotonic()  # when the server was last heard from
        self._stamp: Any = None
        self._probed_at: Optional[float] = None

    # -- lifecycle ---------------------------------------------------------

    async def open(self, url: str, timeout: float) -> None:
        parts = urlsplit(url)
        if parts.scheme not in ("ws", "wss") or not parts.netloc:
            raise HighFeedError(f"The datafeed URL must start with wss:// or ws://, got {url!r}.")
        address = url.split("://", 1)[1]

        HSLog.on_log = self._log_line
        self._hs.connect_with_x_access_token(address, self, self._token, is_secure=parts.scheme == "wss")
        self._watch_close()
        try:
            await asyncio.wait_for(self._opened, timeout)
        except asyncio.TimeoutError:
            raise HighFeedError("Timed out waiting for the datafeed to accept the connection.") from None
        await self._wait_until_ready(timeout)

    def _watch_close(self) -> None:
        # The library drops the close code, which is what tells a refusal by
        # closing from a failed network. websocket-client hands the close frame
        # to on_error in some releases and its code to on_close in others.
        app = getattr(self._hs._hs_socket, "ws_channel", None)
        if app is None:
            return
        vendor_on_error, vendor_on_close = app.on_error, app.on_close

        def on_error(ws, error):
            if getattr(error, "opcode", None) == _CLOSE_FRAME:
                data = error.data[:2]
                self._post(self._handle_close, int.from_bytes(data, "big") if len(data) == 2 else None)
            vendor_on_error(ws, error)

        def on_close(ws, code, reason):
            self._post(self._handle_close, code)  # ahead of the library's own report
            vendor_on_close(ws, code, reason)

        app.on_error, app.on_close = on_error, on_close

    def _handle_close(self, code: Optional[int]) -> None:
        if self._opened.done():
            return
        if code in _REFUSAL_CLOSE_CODES:
            self._opened.set_exception(HighFeedAuthError(
                f"HIGH feed auth failed: the server closed the connection (close code {code}) without "
                "accepting the access token.", st_code=code, msg="closed without answering",
            ))
        else:
            self._opened.set_exception(HighFeedError(
                f"The datafeed connection closed before the server answered (close code {code})."
            ))

    async def _wait_until_ready(self, timeout: float) -> None:
        # The library reports success just before it finishes wiring up its
        # request builder, on its own thread; sending in between fails.
        deadline = self._loop.time() + timeout
        socket = self._hs._hs_socket
        while getattr(getattr(socket, "_umRgUDNW", None), "hs_auth_data_model", None) is None:
            if self._loop.time() > deadline:
                raise HighFeedError("The datafeed connection did not become ready.")
            await asyncio.sleep(0.005)

    @property
    def alive(self) -> bool:
        return not self.lost.is_set() and self._hs.get_status() == ConnectionStatus.CONNECTED

    def check_idle(self) -> None:
        """Called regularly while connected. Sets :attr:`lost` when the server
        has gone silent."""
        # The parser stamps every frame it receives, heartbeat replies included.
        parser = getattr(self._hs._hs_socket, "_JoPFGnnw", None)
        stamp = getattr(parser, "last_update_time", None)
        now = time.monotonic()
        if stamp != self._stamp:
            self._stamp = stamp
            self._heard = now
        heard = self._heard
        if now - heard < IDLE_TIMEOUT / 2:
            return
        if self._probed_at is None or self._probed_at < heard:
            # A quiet market is not a dead socket: ask for something the server
            # acknowledges. Resuming a channel that is not paused changes nothing.
            self._probed_at = now
            self._hs.channel_resume([int(FeedChannel.LITE)])
        elif now - heard >= IDLE_TIMEOUT and now - self._probed_at >= IDLE_TIMEOUT / 2:
            self._logger.warn(f"HIGH feed: nothing heard from the server for {now - heard:.0f}s")
            self.lost.set()

    async def close(self) -> None:
        if not self._opened.done():  # closed while still connecting
            self._opened.set_exception(HighFeedError("The datafeed connection was closed while connecting."))
            self._opened.exception()  # marks it retrieved when nothing awaits it
        socket = self._hs._hs_socket
        if socket is None or socket._NBPMOgUP not in (self, None):
            return  # already replaced by a newer connection
        # to_thread: the closing handshake can block for a few seconds.
        await asyncio.to_thread(self._hs.disconnect)
        # The library never cancels its ping timer.
        parser = getattr(socket, "_JoPFGnnw", None)
        if parser is not None:
            parser.ping_interval = 10**8
            timer = getattr(parser, "_oazcOvoh", None)
            if timer is not None:
                timer.cancel()

    # -- requests ----------------------------------------------------------

    def subscribe(self, feed: str, feed_keys: Sequence[str], channel: int) -> None:
        method = {"sf": self._hs.subscribe_scrip, "dp": self._hs.subscribe_depth, "if": self._hs.subscribe_index}
        method[feed](list(feed_keys), channel)

    def unsubscribe(self, feed: str, feed_keys: Sequence[str], channel: int) -> None:
        method = {"sf": self._hs.unsubscribe_scrip, "dp": self._hs.unsubscribe_depth, "if": self._hs.unsubscribe_index}
        method[feed](list(feed_keys), channel)

    def snapshot(self, feed: str, feed_keys: Sequence[str]) -> None:
        method = {"sf": self._hs.snapshot_scrip, "dp": self._hs.snapshot_depth, "if": self._hs.snapshot_index}
        method[feed](list(feed_keys))

    def set_full_mode(self, channels: Sequence[int]) -> None:
        self._hs.channel_mode(ChannelModes.FULL, list(channels))

    # -- library callbacks (socket thread) ---------------------------------

    def response(self, st_code, msg, response_type, sub=None, data=None):
        # Other codes include the library's own reports of a failed send.
        if st_code == 200:
            self._heard = time.monotonic()
        self._post(self._handle_response, st_code, msg, getattr(response_type, "name", ""), data)

    def scrip_data(self, key, ex_chg, token, field_indices, field_values):
        self._heard = time.monotonic()
        self._post(self._on_data, self, "sf", key, list(field_indices), list(field_values))

    def depth_data(self, key, ex_chg, token, field_indices, field_values):
        self._heard = time.monotonic()
        self._post(self._on_data, self, "dp", key, list(field_indices), list(field_values))

    def index_data(self, key, ex_chg, token, field_indices, field_values):
        self._heard = time.monotonic()
        self._post(self._on_data, self, "if", key, list(field_indices), list(field_values))

    def _post(self, callback, *args) -> None:
        try:
            self._loop.call_soon_threadsafe(callback, *args)
        except RuntimeError:  # the loop has closed; nobody is listening
            pass

    def _log_line(self, line: str) -> None:
        self._logger.debug(line.replace(self._token, "REDACTED"))

    # -- loop side ----------------------------------------------------------

    def _set_limits(self, acknowledgement: str) -> None:
        declared = _LIMITS.search(acknowledgement)
        per_request, per_connection = (int(n) for n in declared.groups()) if declared else (0, 0)
        if per_request > 0:
            self.max_per_request = min(per_request, MAX_PER_REQUEST)
        if per_connection > 0:
            self.max_per_connection = min(per_connection, MAX_PER_CONNECTION)
        # The library enforces limits of its own: 500 when the server declares
        # none, counted separately for quotes and depth. The client counts
        # unique keys, so give the library room for both.
        socket = self._hs._hs_socket
        if socket is not None:
            socket._oUvneKmv = 2 * self.max_per_connection
            if per_request <= 0:
                socket._JNTDjSBq = MAX_PER_REQUEST

    def _fail_open(self, message: str) -> None:
        if not self._opened.done():
            self._opened.set_exception(HighFeedError(message))

    def _handle_response(self, code: int, msg: str, kind: str, data: Any) -> None:
        if kind == "CLIENT_MSG":
            self._on_message(self, str(data))
            return
        if code == 200 and kind == "CONNECTION_GBL":
            self._set_limits(str(msg))
            if not self._opened.done():
                self._opened.set_result(None)
            return
        if code != 200:
            self._logger.warn(f"HIGH feed: {code} {msg}".replace(self._token, "REDACTED"))
        if not self._opened.done():
            if code == _AUTH_REJECTED:
                self._opened.set_exception(HighFeedAuthError(
                    f"HIGH feed auth failed: the server rejected the access token or the account's data "
                    f"access (code {code}: {msg})", st_code=code, msg=str(msg),
                ))
            elif code in _LOST_CODES:
                # The library reports a close frame as an error before it
                # reports the close. Leave the close, which says more, to arrive.
                self._loop.call_later(0.2, self._fail_open, f"Could not connect to the datafeed: {msg} (code {code})")
        elif code in _LOST_CODES:
            self.lost.set()
