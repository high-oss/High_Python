# Copyright (c) 2026 Truestock
# SPDX-License-Identifier: MIT

"""Decoding and argument models — pure, no socket involved."""

from datetime import datetime
from decimal import Decimal

import pytest

from high_openapi.feed import FeedChannel, FeedExchange, FeedRequest, ScripKey
from high_openapi.feed._protocol import build_depth, build_index, build_quote, chunk, ist_datetime, merge
from high_openapi.feed.errors import HighFeedKeyError


class TestScripKey:
    @pytest.mark.parametrize("exchange", [e.value for e in FeedExchange])
    def test_parses_and_formats(self, exchange):
        key = ScripKey.parse(f"{exchange}@2885")
        assert (key.exchange, key.token, str(key)) == (FeedExchange(exchange), "2885", f"{exchange}@2885")
        assert ScripKey(exchange, "2885") == key

    @pytest.mark.parametrize(
        "bad", ["", "NSE", "NSE@", "@1", "NSE@1@2", "nse@1", "MCX@1", "nse_cm|2885", "NSE@ 1", "NSE@ABC", "1@2885", None]
    )
    def test_rejects_anything_else(self, bad):
        with pytest.raises(HighFeedKeyError):
            ScripKey.parse(bad)

    def test_a_request_takes_scrip_keys_only(self):
        assert FeedRequest([ScripKey.parse("NSE@1")]).mode is None
        with pytest.raises(TypeError):
            FeedRequest(["NSE@1"])


class TestChannels:
    def test_the_numbers_match_the_high_app(self):
        assert [(c.name, c.value) for c in FeedChannel] == [
            ("LITE", 1), ("FULL", 2), ("DEPTH", 3), ("INDEX", 4), ("INDEX_FULL", 5)
        ]


class TestDecoding:
    def test_chunk(self):
        assert list(chunk([1, 2, 3], 2)) == [[1, 2], [3]]
        assert list(chunk([], 2)) == []

    def test_epoch_seconds_become_ist_wall_clock(self):
        assert ist_datetime(1_700_000_000) == datetime(2023, 11, 15, 3, 43, 20)
        assert ist_datetime(0) is None

    def test_previous_close_is_derived_from_change_when_not_sent(self):
        state = {}
        quote = build_quote("NSE@1", state, merge(state, [5, 25, 23, 24], [10100, 100, 1, 2]))
        assert quote.previous_close == Decimal("100.00")
        assert quote.change_percent == Decimal("1.00")

    def test_missing_fields_are_none_and_unknown_indices_are_kept(self):
        state = {}
        quote = build_quote("NSE@1", state, merge(state, [5, 39], [100, 7]))
        assert quote.last_traded_price == Decimal("1.00")
        assert (quote.previous_close, quote.change, quote.volume) == (None, None, None)
        assert quote.extra == {"39": 7}

    def test_depth_levels_not_sent_are_none(self):
        state = {}
        depth = build_depth("NSE@1", state, merge(state, [2], [100]))
        assert len(depth.bids) == len(depth.asks) == 5
        assert depth.bids[1].price is None and depth.changed_fields == {"bids"}

    def test_no_change_no_event(self):
        assert build_quote("NSE@1", {}, set()) is None
        assert build_index("NSE@26000", "Nifty 50", {}, set()) is None
