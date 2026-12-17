# Copyright (c) 2026 Truestock
# SPDX-License-Identifier: MIT

"""End-to-end datafeed tests: the real clients and the real vendored library
against a local server speaking its binary protocol (``tests/feed_server.py``).
"""

from __future__ import annotations

import asyncio
import logging
import socket
import threading
import time
from decimal import Decimal

import pytest

from high_openapi.feed import _transport, client
from high_openapi.feed import (
    AsyncHighFeed,
    ClientMessage,
    Depth,
    FeedChannel,
    FeedMode,
    FeedRequest,
    FeedTick,
    HighFeed,
    IndexTick,
    Quote,
    ScripKey,
)
from high_openapi.feed.errors import HighFeedAuthError, HighFeedError, HighFeedKeyError, HighFeedLimitError

from .feed_server import BASE_TIME, FeedTestServer

SCRIP = "sf|nse_cm|2885"


@pytest.fixture
def server():
    server = FeedTestServer()
    yield server
    server.close()


@pytest.fixture
async def feed(server):
    feed = AsyncHighFeed(access_token="tok", ws_base_url=server.url)
    await feed.connect()
    yield feed
    await feed.close()


async def _next(feed, timeout: float = 5.0):
    return await asyncio.wait_for(feed.__anext__(), timeout=timeout)


async def _until(predicate, timeout: float = 10.0) -> None:
    deadline = time.monotonic() + timeout
    while not predicate():
        assert time.monotonic() < deadline, "condition never became true within the timeout"
        await asyncio.sleep(0.02)


def _wait(predicate, timeout: float = 10.0) -> None:
    deadline = time.monotonic() + timeout
    while not predicate():
        assert time.monotonic() < deadline, "condition never became true within the timeout"
        time.sleep(0.02)


class TestConnect:
    async def test_the_token_is_sent_and_full_mode_is_set_on_the_full_channels(self, server, feed):
        await _until(lambda: server.of_type("mode"))
        assert server.requests[0] == {"type": "auth", "token": "tok"}
        assert server.requests[1] == {"type": "mode", "mode": ord("F"), "channels": [2, 5]}

    async def test_a_subscribe_before_connect_is_rejected(self):
        with pytest.raises(HighFeedError):
            await AsyncHighFeed(access_token="tok").subscribe_quotes("NSE@2885")

    async def test_a_rejected_token_raises_and_is_never_retried(self):
        server = FeedTestServer(ok=False)
        try:
            feed = AsyncHighFeed(access_token="bad", ws_base_url=server.url)
            with pytest.raises(HighFeedAuthError) as caught:
                await feed.connect()
            assert caught.value.st_code == 11001
            await asyncio.sleep(1.5)
            assert len(server.of_type("auth")) == 1
        finally:
            server.close()

    async def test_an_unreachable_server_raises(self):
        feed = AsyncHighFeed(access_token="tok", ws_base_url="ws://127.0.0.1:1", timeout_ms=5000)
        with pytest.raises(HighFeedError):
            await feed.connect()

    async def test_only_one_live_connection_per_process(self, server, feed):
        other = AsyncHighFeed(access_token="tok", ws_base_url=server.url)
        with pytest.raises(HighFeedError, match="one live datafeed connection"):
            await other.connect()
        await feed.close()
        await other.connect()
        await other.close()


class TestClose:
    async def test_closing_at_once_still_ends_the_iterator(self, feed):
        await feed.close()
        with pytest.raises(StopAsyncIteration):
            await _next(feed)

    async def test_closing_while_connecting_fails_the_connect_promptly(self):
        with socket.socket() as silent:  # accepts TCP, never answers the handshake
            silent.bind(("127.0.0.1", 0))
            silent.listen()
            feed = AsyncHighFeed(access_token="tok", ws_base_url=f"ws://127.0.0.1:{silent.getsockname()[1]}")
            connecting = asyncio.ensure_future(feed.connect())
            await asyncio.sleep(0.2)
            await feed.close()
            with pytest.raises(HighFeedError):
                await asyncio.wait_for(connecting, timeout=8)


class TestChannels:
    async def test_quotes_default_to_full_and_indices_to_lite(self, server, feed):
        await feed.subscribe_quotes("NSE@2885")
        await feed.subscribe_quotes(["NSE@2885"], mode=FeedMode.LITE)
        await feed.subscribe_depth(ScripKey.parse("NSE@2885"))
        await feed.subscribe_indices(FeedRequest([ScripKey.parse("NSE@26000")]))
        await feed.subscribe_indices("NSE@26009", mode="full")
        await _until(lambda: len(server.of_type("subscribe")) == 5)
        assert [(r["channel"], r["scrips"]) for r in server.of_type("subscribe")] == [
            (FeedChannel.FULL, [SCRIP]),
            (FeedChannel.LITE, [SCRIP]),
            (FeedChannel.DEPTH, ["dp|nse_cm|2885"]),
            (FeedChannel.INDEX, ["if|nse_cm|Nifty 50"]),
            (FeedChannel.INDEX_FULL, ["if|nse_cm|Nifty Bank"]),
        ]

    async def test_unsubscribing_one_mode_leaves_the_other(self, server, feed):
        await feed.subscribe_quotes("NSE@2885")
        await feed.subscribe_quotes("NSE@2885", mode="lite")
        await _until(lambda: len(server.of_type("subscribe")) == 2)
        await feed.unsubscribe_quotes(FeedRequest([ScripKey.parse("NSE@2885")], FeedMode.LITE))
        await _until(lambda: server.of_type("unsubscribe"))
        assert server.of_type("unsubscribe") == [{"type": "unsubscribe", "channel": 1, "scrips": [SCRIP]}]
        server.tick(SCRIP, {5: 10000}, base=(1, 2))
        assert (await _next(feed)).last_traded_price == Decimal("100.00")

    async def test_conflicting_modes_are_rejected(self, feed):
        with pytest.raises(ValueError):
            await feed.subscribe_quotes(FeedRequest([], FeedMode.LITE), mode="full")

    async def test_bad_keys_are_rejected_and_nothing_is_sent(self, server, feed):
        for key in ["XSE@1", "MCX@1", "NSE@26000"]:
            with pytest.raises(HighFeedKeyError, match=key):
                await feed.subscribe_quotes(["NSE@2885", key])
        with pytest.raises(HighFeedKeyError, match="NSE@2885"):
            await feed.subscribe_indices("NSE@2885")
        await asyncio.sleep(0.2)
        assert server.of_type("subscribe") == []


class TestLimits:
    async def test_the_connection_limit_is_enforced_before_sending(self):
        server = FeedTestServer(max_per_conn=2)
        try:
            feed = AsyncHighFeed(access_token="tok", ws_base_url=server.url)
            await feed.connect()
            with pytest.raises(HighFeedLimitError) as caught:
                await feed.subscribe_quotes(["NSE@1", "NSE@2", "NSE@3"])
            assert caught.value.limit == 2
            await asyncio.sleep(0.2)
            assert server.of_type("subscribe") == []
            await feed.close()
        finally:
            server.close()

    async def test_requests_are_split_at_one_hundred(self, server, feed):
        await feed.subscribe_quotes([f"NSE@{i}" for i in range(1, 121)])
        await _until(lambda: len(server.of_type("subscribe")) == 2)
        assert [len(r["scrips"]) for r in server.of_type("subscribe")] == [100, 20]


def _keys(count: int, start: int = 1):
    return [f"NSE@{i}" for i in range(start, start + count)]


def _sizes(server, type_: str):
    return [len(r["scrips"]) for r in server.of_type(type_)]


@pytest.fixture(params=[(5000, 500), (None, None)], ids=["server-declares-more", "server-declares-nothing"])
async def open_feed(request):
    server = FeedTestServer(max_per_conn=request.param[0], max_per_req=request.param[1])
    feed = AsyncHighFeed(access_token="tok", ws_base_url=server.url)
    await feed.connect()
    yield server, feed
    await feed.close()
    server.close()


class TestFullSizeLimits:
    async def test_two_thousand_keys_fit_and_the_next_is_refused_whole(self, open_feed):
        server, feed = open_feed
        await feed.subscribe_quotes(_keys(1999))
        await _until(lambda: sum(_sizes(server, "subscribe")) == 1999)
        assert _sizes(server, "subscribe") == [100] * 19 + [99]

        with pytest.raises(HighFeedLimitError) as caught:
            await feed.subscribe_quotes(_keys(2, start=5000))
        assert (caught.value.requested, caught.value.limit) == (2001, 2000)
        with pytest.raises(HighFeedLimitError):
            await feed.snapshot_quotes(_keys(2, start=5000))
        await feed.subscribe_indices("NSE@26000")  # the 2000th
        with pytest.raises(HighFeedLimitError):
            await feed.subscribe_indices("NSE@26009")
        await _until(lambda: len(server.of_type("subscribe")) == 21)
        await asyncio.sleep(0.2)
        assert sum(_sizes(server, "subscribe")) == 2000

    async def test_depth_and_the_other_mode_do_not_count_again(self, open_feed):
        server, feed = open_feed
        await feed.subscribe_quotes(_keys(2000))
        await feed.subscribe_depth(_keys(2000))  # the library must accept these too
        await feed.subscribe_quotes(_keys(2000), mode="lite")
        await feed.unsubscribe_quotes(_keys(2000))
        await feed.snapshot_depth(_keys(150))
        await _until(lambda: len(server.of_type("snapshot")) == 2)
        assert sum(_sizes(server, "subscribe")) == 6000 and max(_sizes(server, "subscribe")) == 100
        assert _sizes(server, "unsubscribe") == [100] * 20
        assert _sizes(server, "snapshot") == [100, 50]

        server.requests.clear()
        await asyncio.to_thread(server.drop_all)
        await _until(lambda: sum(_sizes(server, "subscribe")) == 4000, timeout=20)
        assert _sizes(server, "subscribe") == [100] * 40

    async def test_a_failed_batch_does_not_stop_the_rest_and_is_replayed(self, server, feed, monkeypatch):
        connection = feed._conn
        original, calls = connection.subscribe, []

        def flaky(name, keys, channel):
            calls.append(len(keys))
            if len(calls) == 2:
                raise OSError("boom")
            original(name, keys, channel)

        monkeypatch.setattr(connection, "subscribe", flaky)
        await feed.subscribe_quotes(_keys(250))
        await _until(lambda: len(server.of_type("subscribe")) == 2)
        assert calls == [100, 100, 50] and _sizes(server, "subscribe") == [100, 50]
        assert len(feed._registry) == 250

        server.requests.clear()
        await asyncio.to_thread(server.drop_all)
        await _until(lambda: sum(_sizes(server, "subscribe")) == 250)


class TestTicks:
    async def test_a_full_tick_decodes_to_a_quote_and_a_top_of_book(self, server, feed):
        await feed.subscribe_quotes("NSE@2885")
        await _until(lambda: server.of_type("subscribe"))
        server.tick(SCRIP, {
            2: BASE_TIME, 3: BASE_TIME - 5, 4: 1000, 5: 10050, 6: 7, 7: 500, 8: 600, 9: 10045, 10: 10055,
            11: 10, 12: 20, 13: 10010, 14: 9900, 15: 10100, 16: 9000, 17: 11000, 18: 12000, 19: 8000,
            20: 9950, 21: 10000, 22: 4000, 28: 3000,
        }, base=(1, 2))
        quote = await _next(feed)
        book = await _next(feed)
        assert isinstance(quote, Quote)
        assert quote.scrip_key == "NSE@2885"
        assert quote.last_traded_price == Decimal("100.50")
        assert quote.previous_close == Decimal("100.00")
        assert quote.change == Decimal("0.50")
        assert quote.change_percent == Decimal("0.50")
        assert (quote.best_bid_price, quote.best_bid_quantity) == (Decimal("100.45"), 10)
        assert (quote.best_ask_price, quote.best_ask_quantity) == (Decimal("100.55"), 20)
        assert (quote.open_interest, quote.previous_open_interest, quote.open_interest_change) == (4000, 3000, 1000)
        assert quote.open_interest_change_percent == Decimal("33.33")
        assert quote.turnover == Decimal("100100.00")
        assert (quote.volume, quote.last_traded_quantity) == (1000, 7)
        assert str(quote.feed_time) == "2023-11-15 03:43:20"
        assert (quote.multiplier, quote.precision, quote.trading_symbol) == (1, 2, None)
        assert quote.extra == {}
        assert isinstance(book, Depth) and (book.level_count, book.source) == (1, "quote")
        assert book.bids[0].price == Decimal("100.45") and book.asks[0].quantity == 20
        tick = FeedTick.of(quote)
        assert (tick.kind, tick.scrip_key, tick.data) == ("quote", "NSE@2885", quote)

    async def test_deltas_are_merged(self, server, feed):
        await feed.subscribe_quotes("NSE@2885", mode="lite")
        await _until(lambda: server.of_type("subscribe"))
        server.tick(SCRIP, {5: 10100, 21: 10000}, base=(1, 2))
        first = await _next(feed)
        assert (first.change, first.change_percent, first.open) == (Decimal("1.00"), Decimal("1.00"), None)
        server.tick(SCRIP, {5: 9800})
        second = await _next(feed)
        assert (second.last_traded_price, second.previous_close) == (Decimal("98.00"), Decimal("100.00"))
        assert (second.change, second.change_percent) == (Decimal("-2.00"), Decimal("-2.00"))
        assert second.changed_fields == {"last_traded_price", "change", "change_percent"}

    async def test_five_level_depth(self, server, feed):
        await feed.subscribe_depth("NSE@2885")
        await _until(lambda: server.of_type("subscribe"))
        values = {base + level: base * 100 + level for base in (2, 7, 12, 17, 22, 27) for level in range(5)}
        server.tick("dp|nse_cm|2885", values, base=(1, 2))
        depth = await _next(feed)
        assert (depth.level_count, depth.source, depth.kind) == (5, "depth", "depth")
        assert [level.price for level in depth.bids] == [Decimal(200 + i) / 100 for i in range(5)]
        assert [level.price for level in depth.asks] == [Decimal(700 + i) / 100 for i in range(5)]
        assert [level.quantity for level in depth.bids] == [1200 + i for i in range(5)]
        assert [level.orders for level in depth.asks] == [2700 + i for i in range(5)]
        assert depth.changed_fields == {"bids", "asks"} and depth.extra == {}

    async def test_index_tick_comes_back_under_the_high_key(self, server, feed):
        await feed.subscribe_indices("NSE@26000")
        await _until(lambda: server.of_type("subscribe"))
        server.tick("if|nse_cm|Nifty 50", {2: 2500000, 3: 2450000, 4: BASE_TIME, 8: 2600000}, base=(1, 2))
        tick = await _next(feed)
        assert isinstance(tick, IndexTick)
        assert (tick.scrip_key, tick.index_name, tick.kind) == ("NSE@26000", "Nifty 50", "index")
        assert (tick.index_value, tick.change, tick.change_percent) == (
            Decimal("25000.00"), Decimal("500.00"), Decimal("2.04"))
        assert tick.year_high == Decimal("26000.00")

    async def test_the_vendor_multiplier_is_applied(self, server, feed):
        await feed.subscribe_quotes("NSE@2885")
        await _until(lambda: server.of_type("subscribe"))
        server.tick(SCRIP, {5: 1005000}, base=(100, 2))
        assert (await _next(feed)).last_traded_price == Decimal("100.50")

    async def test_a_snapshot_of_a_held_key_redelivers_it(self, server, feed):
        await feed.snapshot_quotes("NSE@2885")  # not held yet: subscribes
        await _until(lambda: server.of_type("subscribe"))
        server.tick(SCRIP, {5: 10000}, base=(1, 2))
        await _next(feed)
        await feed.snapshot_quotes("NSE@2885")
        again = await _next(feed)
        assert again.last_traded_price == Decimal("100.00")
        await _until(lambda: server.of_type("snapshot"))
        assert server.of_type("snapshot") == [{"type": "snapshot", "scrips": [SCRIP]}]

    async def test_a_client_message_reaches_its_listener_only(self, server, feed):
        messages = []
        feed.add_message_listener(messages.append)
        server.client_message("market closing")
        await _until(lambda: messages)
        assert messages == [ClientMessage(message="market closing")]


class TestReconnect:
    @pytest.mark.parametrize("code", [1011, 1000])
    async def test_a_dropped_connection_reconnects_and_replays(self, server, feed, code):
        await feed.subscribe_quotes("NSE@2885", mode="lite")
        await feed.subscribe_indices("NSE@26000", mode="full")
        await _until(lambda: len(server.of_type("subscribe")) == 2)
        server.requests.clear()

        await asyncio.to_thread(server.drop_all, code)

        await _until(lambda: len(server.of_type("subscribe")) == 2)
        assert [r["type"] for r in server.requests] == ["auth", "mode", "subscribe", "subscribe"]
        assert sorted(r["channel"] for r in server.of_type("subscribe")) == [1, 5]
        await _until(lambda: feed._connected)
        server.tick(SCRIP, {5: 11100}, base=(1, 2))
        assert (await _next(feed)).last_traded_price == Decimal("111.00")

    async def test_a_token_rejected_on_reconnect_ends_the_feed(self, server, feed):
        server.ok = False
        await asyncio.to_thread(server.drop_all)
        with pytest.raises(HighFeedAuthError):
            await _next(feed, timeout=10)
        with pytest.raises(HighFeedAuthError):
            await feed.subscribe_quotes("NSE@2885")
        await asyncio.sleep(1.5)
        assert len(server.of_type("auth")) == 2


class TestDeadConnection:
    @pytest.fixture(autouse=True)
    def short_idle_timeout(self, monkeypatch):
        monkeypatch.setattr(_transport, "IDLE_TIMEOUT", 1.0)

    async def test_a_silent_server_is_probed_then_replaced(self, server, feed):
        await feed.subscribe_quotes("NSE@2885", mode="lite")
        await _until(lambda: server.of_type("subscribe"))
        server.requests.clear()

        server.go_silent()

        await _until(lambda: server.of_type("subscribe"))
        assert [r["type"] for r in server.requests] == ["auth", "mode", "subscribe"]
        await _until(lambda: feed._connected)
        server.tick(SCRIP, {5: 11100}, base=(1, 2))
        assert (await _next(feed)).last_traded_price == Decimal("111.00")

    async def test_a_quiet_server_that_answers_the_probe_is_kept(self, server, feed):
        await asyncio.sleep(3.5)
        assert server.of_type("resume")
        assert len(server.of_type("auth")) == 1

    def test_the_sync_feed_replaces_a_silent_connection(self, server):
        received = []
        with HighFeed(access_token="tok", ws_base_url=server.url) as feed:
            feed.add_listener(received.append)
            feed.connect()
            feed.subscribe_quotes("NSE@2885", mode="lite")
            _wait(lambda: server.of_type("subscribe"))
            server.requests.clear()

            server.go_silent()

            _wait(lambda: server.of_type("subscribe"))
            _wait(lambda: feed._async._connected)
            server.tick(SCRIP, {5: 11100}, base=(1, 2))
            _wait(lambda: received)
            assert received[0].last_traded_price == Decimal("111.00")


class TestRefusalByClosing:
    @pytest.mark.parametrize("code", [1000, 1008])
    async def test_closing_without_an_answer_on_reconnect_ends_the_feed(self, server, feed, code):
        server.close_on_auth = code
        await asyncio.to_thread(server.drop_all)
        with pytest.raises(HighFeedAuthError) as caught:
            await _next(feed, timeout=10)
        assert caught.value.st_code == code
        await asyncio.sleep(1.5)
        assert len(server.of_type("auth")) == 2

    async def test_closing_without_an_answer_on_connect_raises_at_once(self, server):
        server.close_on_auth = 1000
        feed = AsyncHighFeed(access_token="bad", ws_base_url=server.url)
        with pytest.raises(HighFeedAuthError):
            await asyncio.wait_for(feed.connect(), 5)
        assert len(server.of_type("auth")) == 1

    @pytest.mark.parametrize("failure", [("close_on_auth", 1011), ("close_on_auth", 1012), ("cut_on_auth", True)])
    async def test_a_transport_failure_before_the_answer_is_retried(self, server, feed, failure):
        setattr(server, *failure)
        await asyncio.to_thread(server.drop_all)
        await _until(lambda: len(server.of_type("auth")) >= 3)
        server.close_on_auth, server.cut_on_auth = None, False
        await _until(lambda: feed._connected)

    def test_the_sync_feed_does_not_retry_a_rejected_token(self, server):
        with HighFeed(access_token="tok", ws_base_url=server.url) as feed:
            feed.connect()
            server.ok = False
            server.drop_all()
            _wait(lambda: feed._async._fatal_error is not None)
            with pytest.raises(HighFeedAuthError):
                feed.subscribe_quotes("NSE@2885")
            time.sleep(1.5)
            assert len(server.of_type("auth")) == 2


async def _sent(server, type_: str, count: int) -> None:
    await _until(lambda: len(server.of_type(type_)) == count)


class TestStaleFullFields:
    async def test_dropping_full_clears_the_full_only_fields(self, server, feed):
        await feed.subscribe_quotes("NSE@2885", mode="full")
        await feed.subscribe_quotes("NSE@2885", mode="lite")
        await _sent(server, "subscribe", 2)
        server.tick(SCRIP, {4: 500, 5: 10000, 9: 9990, 21: 9000}, base=(1, 2))
        assert (await _next(feed)).volume == 500
        assert (await _next(feed)).kind == "depth"

        await feed.unsubscribe_quotes("NSE@2885", mode="full")
        await _sent(server, "unsubscribe", 1)
        server.tick(SCRIP, {5: 10100})
        quote = await _next(feed)
        assert quote.volume is None and quote.best_bid_price is None
        assert quote.last_traded_price == Decimal("101.00") and quote.previous_close == Decimal("90.00")

    async def test_unsubscribing_and_resubscribing_in_lite_shows_no_old_values(self, server, feed):
        await feed.subscribe_quotes("NSE@2885")
        await _sent(server, "subscribe", 1)
        server.tick(SCRIP, {4: 500, 5: 10000}, base=(1, 2))
        await _next(feed)

        await feed.unsubscribe_quotes("NSE@2885")
        await feed.subscribe_quotes("NSE@2885", mode="lite")
        await _sent(server, "subscribe", 2)
        server.tick(SCRIP, {5: 10100})
        assert (await _next(feed)).volume is None

    async def test_a_late_full_snapshot_on_a_lite_subscription_is_cut_down(self, server, feed):
        await feed.subscribe_quotes("NSE@2885", mode="lite")
        await _sent(server, "subscribe", 1)
        server.tick(SCRIP, {4: 500, 5: 10000, 9: 9990}, base=(1, 2))
        quote = await _next(feed)
        assert quote.volume is None and "volume" not in quote.changed_fields
        server.tick(SCRIP, {5: 10100})
        assert (await _next(feed)).kind == "quote"  # no top of book came between

    async def test_going_back_to_full_waits_for_the_server_then_shows_them(self, server, feed):
        await feed.subscribe_quotes("NSE@2885")
        await _sent(server, "subscribe", 1)
        server.tick(SCRIP, {4: 500, 5: 10000}, base=(1, 2))
        await _next(feed)
        await feed.unsubscribe_quotes("NSE@2885")
        await feed.subscribe_quotes("NSE@2885")
        await _sent(server, "subscribe", 2)

        server.tick(SCRIP, {5: 10100})  # in flight from before the snapshot
        assert (await _next(feed)).volume is None
        # The snapshot: the library reports only what differs, and the scaling.
        server.tick(SCRIP, {4: 500, 5: 10100}, base=(1, 2))
        assert (await _next(feed)).volume == 500

    async def test_index_fields_survive_a_switch_to_lite(self, server, feed):
        await feed.subscribe_indices("NSE@26000", mode="full")
        await feed.subscribe_indices("NSE@26000", mode="lite")
        await _sent(server, "subscribe", 2)
        server.tick("if|nse_cm|Nifty 50", {2: 2500000, 5: 2510000}, base=(1, 2))
        await _next(feed)
        await feed.unsubscribe_indices("NSE@26000", mode="full")
        await _sent(server, "unsubscribe", 1)
        server.tick("if|nse_cm|Nifty 50", {2: 2500100})
        assert (await _next(feed)).high == Decimal("25100.00")


class TestCallbacksAndFatalState:
    async def test_raising_callbacks_do_not_break_reconnection(self, server):
        def boom(*_):
            raise RuntimeError("user bug")

        class Sink:
            error = warn = info = debug = staticmethod(boom)

        feed = AsyncHighFeed(access_token="tok", ws_base_url=server.url, log_level="debug", log_sink=Sink())
        feed.add_listener(boom)
        feed.add_message_listener(boom)
        await feed.connect()
        try:
            await feed.subscribe_quotes("NSE@2885", mode="lite")
            await _sent(server, "subscribe", 1)
            server.tick(SCRIP, {5: 10000}, base=(1, 2))
            server.client_message("hello")
            await _next(feed)
            await asyncio.to_thread(server.drop_all)
            await _sent(server, "subscribe", 2)
            await _until(lambda: feed._connected)
            server.tick(SCRIP, {5: 10100}, base=(1, 2))
            assert (await _next(feed)).last_traded_price == Decimal("101.00")
        finally:
            await feed.close()

    async def test_connect_after_a_rejection_raises_and_registers_nothing(self, server, feed):
        await feed.subscribe_quotes("NSE@2885", mode="lite")
        server.ok = False
        await asyncio.to_thread(server.drop_all)
        with pytest.raises(HighFeedAuthError):
            await _next(feed, timeout=10)
        server.ok = True
        for call in (feed.connect(), feed.subscribe_quotes("NSE@11536")):
            with pytest.raises(HighFeedAuthError):
                await call
        assert len(feed._registry) == 1
        assert len(server.of_type("auth")) == 2


class TestBounds:
    async def test_the_reconnect_delay_stops_at_ten_seconds(self, monkeypatch):
        feed = AsyncHighFeed(access_token="tok")
        delays = []

        async def sleep(seconds):
            delays.append(seconds)

        async def refuse():
            if len(delays) >= 2000:
                feed._closed = True
            raise HighFeedError("down")

        monkeypatch.setattr(client.asyncio, "sleep", sleep)
        monkeypatch.setattr(feed, "_open", refuse)
        assert not await feed._reconnect_with_backoff()
        assert delays[0] < 0.4
        assert max(delays) == 10.0 and delays[-1] == 10.0

    async def test_unread_events_are_bounded_and_the_oldest_go_first(self, server, monkeypatch):
        monkeypatch.setattr(client, "_MAX_UNREAD_EVENTS", 3)
        feed = AsyncHighFeed(access_token="tok", ws_base_url=server.url)
        heard = []
        feed.add_listener(heard.append)
        await feed.connect()
        await feed.subscribe_quotes("NSE@2885", mode="lite")
        await _sent(server, "subscribe", 1)
        server.tick(SCRIP, {5: 100}, base=(1, 2))
        for price in range(101, 110):
            server.tick(SCRIP, {5: price})
        await _until(lambda: len(heard) == 10)
        assert feed._queue.qsize() == 3
        await feed.close()
        kept = [event.last_traded_price async for event in feed]
        assert kept == [Decimal("1.07"), Decimal("1.08"), Decimal("1.09")]

    def test_a_listener_only_sync_feed_is_bounded_too(self, server, monkeypatch):
        monkeypatch.setattr(client, "_MAX_UNREAD_EVENTS", 3)
        heard = []
        with HighFeed(access_token="tok", ws_base_url=server.url) as feed:
            feed.add_listener(heard.append)
            feed.connect()
            feed.subscribe_quotes("NSE@2885", mode="lite")
            _wait(lambda: server.of_type("subscribe"))
            server.tick(SCRIP, {5: 100}, base=(1, 2))
            for price in range(101, 110):
                server.tick(SCRIP, {5: price})
            _wait(lambda: len(heard) == 10)
            assert feed._async._queue.qsize() == 3


class TestRefusedConnection:
    async def test_accept_then_drop_backs_off_instead_of_looping(self, server, feed, monkeypatch):
        attempts = []
        original = client.backoff_ms

        def recording(attempt):
            attempts.append(attempt)
            return original(attempt)

        monkeypatch.setattr(client, "backoff_ms", recording)
        server.close_after_ack = 1013
        await asyncio.to_thread(server.drop_all)
        await _until(lambda: len(attempts) >= 4, timeout=30)
        assert attempts[:4] == [0, 1, 2, 3]

    async def test_a_connection_that_held_starts_the_delay_over(self, server, feed, monkeypatch):
        monkeypatch.setattr(client, "_STABLE_SECONDS", 0.0)
        feed._attempt = 5
        await asyncio.to_thread(server.drop_all)
        await _sent(server, "auth", 2)
        await _until(lambda: feed._connected)
        assert feed._attempt == 1


class TestSandboxRefusedAtConstruction:
    def test_both_clients_refuse_sandbox(self):
        for cls in (AsyncHighFeed, HighFeed):
            with pytest.raises(ValueError, match="sandbox"):
                cls(environment="sandbox", access_token="tok")

    def test_the_production_default_host(self):
        assert HighFeed(access_token="tok", env={}).config.ws_base_url == "wss://open-feed.high.live"


class TestNothingLeaks:
    async def test_no_token_in_logs_no_files_and_no_output(self, server, tmp_path, monkeypatch, capfd, caplog):
        monkeypatch.chdir(tmp_path)
        caplog.set_level(logging.DEBUG)
        lines = []

        class Sink:
            def __getattr__(self, name):
                return lambda message, detail=None: lines.append(f"{message} {detail}")

        quiet = AsyncHighFeed(access_token="SECRET-TOKEN", ws_base_url=server.url)
        await quiet.connect()
        await quiet.close()
        assert capfd.readouterr() == ("", "")

        feed = AsyncHighFeed(access_token="SECRET-TOKEN", ws_base_url=server.url, log_level="debug", log_sink=Sink())
        await feed.connect()
        await feed.subscribe_quotes("NSE@2885")
        await _until(lambda: server.of_type("subscribe"))
        await feed.close()

        assert any("HSSocket" in line for line in lines), "vendor log lines reach the SDK logger"
        assert not any("SECRET-TOKEN" in line for line in lines)
        assert "SECRET-TOKEN" not in caplog.text
        assert list(tmp_path.iterdir()) == []


class TestHighFeedSync:
    def test_connect_subscribe_and_receive_via_a_callback(self, server):
        received = []
        got = threading.Event()
        with HighFeed(access_token="tok", ws_base_url=server.url) as feed:
            feed.add_listener(lambda event: (received.append(event), got.set()))
            feed.connect()
            feed.subscribe_quotes("NSE@2885", mode="lite")
            deadline = time.monotonic() + 5
            while not server.of_type("subscribe") and time.monotonic() < deadline:
                time.sleep(0.02)
            server.tick(SCRIP, {5: 4200}, base=(1, 2))
            assert got.wait(5)
            feed.unsubscribe_quotes("NSE@2885", mode="lite")
        assert received[0].last_traded_price == Decimal("42.00")
