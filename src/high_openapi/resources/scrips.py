# Copyright (c) 2026 Truestock
# SPDX-License-Identifier: MIT

"""``ExpiryType`` is hand-written rather than generated: the spec's
``/scrips/{symbol}/{type}/expiries`` ``type`` path parameter is an inline
parameter schema, and no ``datamodel-code-generator`` scope combination
turns an inline *parameter* (as opposed to a request body) into a named
type — see the build plan's tooling ruling. ``test_review_findings.py``
reads the pinned spec and asserts this literal still matches its enum, the
runtime analogue of the Node SDK's compile-time
``paths['/scrips/{symbol}/{type}/expiries']['get']['parameters']['path']['type']``
derivation.
"""

from __future__ import annotations

from typing import List, Literal

import httpx

from .. import http_async, http_sync
from ..config import ResolvedConfig
from ..generated.models import (
    Expiry,
    HistoricalCandles,
    HistoricalRequest,
    IntradayRequest,
    MarketDepth,
    OhlcRequest,
    OptionChain,
    OptionChainRequest,
    QuotesRequest,
    ScripInfo,
    Technicals,
    TechnicalsRequest,
    Touchline,
)
from ..paths import path_of
from ._shared import (
    Body,
    dump_body,
    dump_instrument_body,
    dump_scrip_list_body,
    parse,
    parse_list,
    parse_map,
)

__all__ = [
    "ScripsResource", "AsyncScripsResource", "ExpiryType",
    "QuotesRequest", "OhlcRequest", "HistoricalRequest", "IntradayRequest", "OptionChainRequest",
    "TechnicalsRequest",
]

ExpiryType = Literal["futures", "options"]


class ScripsResource:
    def __init__(self, client: httpx.Client, config: ResolvedConfig) -> None:
        self._client = client
        self._config = config

    def quotes(self, body: Body, *, cancel_event=None) -> "dict[str, Touchline]":
        """Last traded price and session change, keyed by trading symbol."""
        payload = dump_body(QuotesRequest, body)
        data = http_sync.send_request(
            self._client, self._config, method="POST", path="/scrips/quotes", auth="bearer",
            body=payload, cancel_event=cancel_event,
        )
        return parse_map(Touchline, data)

    def ohlc(self, body: Body, *, cancel_event=None) -> "dict[str, Touchline]":
        """Quotes plus the session OHLCV block, keyed by trading symbol."""
        payload = dump_body(OhlcRequest, body)
        data = http_sync.send_request(
            self._client, self._config, method="POST", path="/scrips/ohlc", auth="bearer",
            body=payload, cancel_event=cancel_event,
        )
        return parse_map(Touchline, data)

    def depth(self, symbol: str, *, cancel_event=None) -> MarketDepth:
        """Five levels of bids and asks."""
        data = http_sync.send_request(
            self._client, self._config, method="GET", path=path_of("/scrips/{symbol}/depth", {"symbol": symbol}),
            auth="bearer", cancel_event=cancel_event,
        )
        return parse(MarketDepth, data)

    def expiries(self, symbol: str, type: ExpiryType, *, cancel_event=None) -> List[Expiry]:  # noqa: A002
        """Available expiries for a derivative underlying."""
        data = http_sync.send_request(
            self._client, self._config, method="GET",
            path=path_of("/scrips/{symbol}/{type}/expiries", {"symbol": symbol, "type": type}),
            auth="bearer", cancel_event=cancel_event,
        )
        return parse_list(Expiry, data)

    def future_data(self, symbol: str, *, cancel_event=None) -> List[ScripInfo]:
        """The futures contracts on an underlying."""
        data = http_sync.send_request(
            self._client, self._config, method="GET",
            path=path_of("/scrips/{symbol}/future-data", {"symbol": symbol}), auth="bearer",
            cancel_event=cancel_event,
        )
        return parse_list(ScripInfo, data)

    def historical(self, body: Body, *, cancel_event=None) -> HistoricalCandles:
        """Historical candles, returned columnar: every array has the same
        length and index i across them describes one candle. The instrument
        is named by tradingSymbol, or by exchangeSegment + scripCode."""
        payload = dump_instrument_body(HistoricalRequest, body)
        data = http_sync.send_request(
            self._client, self._config, method="POST", path="/scrips/historical", auth="bearer",
            body=payload, cancel_event=cancel_event,
        )
        return parse(HistoricalCandles, data)

    def intraday(self, body: Body, *, cancel_event=None) -> HistoricalCandles:
        """Candles of the most recent trading session, in the same columnar
        shape as historical. The instrument is named by tradingSymbol, or by
        exchangeSegment + scripCode."""
        payload = dump_instrument_body(IntradayRequest, body)
        data = http_sync.send_request(
            self._client, self._config, method="POST", path="/scrips/intraday", auth="bearer",
            body=payload, cancel_event=cancel_event,
        )
        return parse(HistoricalCandles, data)

    def option_chain(self, body: Body, *, cancel_event=None) -> OptionChain:
        """The option chain for one underlying and expiry. ``includeGreeks``
        adds ``analytics`` to each leg, plus ``summary`` and ``pricing``;
        ``rate`` is the risk-free rate as a fraction (default 0.065)."""
        payload = dump_body(OptionChainRequest, body)
        data = http_sync.send_request(
            self._client, self._config, method="POST", path="/scrips/option-chain", auth="bearer",
            body=payload, cancel_event=cancel_event,
        )
        return parse(OptionChain, data)

    def technicals(self, body: Body, *, cancel_event=None) -> Technicals:
        """Indicator values for up to 5 NSE/BSE equity or index instruments at
        one timeframe, from closed candles only. Each instrument is named by
        tradingSymbol, or by exchangeSegment + scripCode. A scrip that fails
        comes back with ``error`` set instead of failing the call, and an
        indicator without enough history is missing from ``data``. Needs the
        data plan."""
        payload = dump_scrip_list_body(TechnicalsRequest, body)
        data = http_sync.send_request(
            self._client, self._config, method="POST", path="/scrips/technicals", auth="bearer",
            body=payload, cancel_event=cancel_event,
        )
        return parse(Technicals, data)


class AsyncScripsResource:
    def __init__(self, client: httpx.AsyncClient, config: ResolvedConfig) -> None:
        self._client = client
        self._config = config

    async def quotes(self, body: Body) -> "dict[str, Touchline]":
        payload = dump_body(QuotesRequest, body)
        data = await http_async.send_request(
            self._client, self._config, method="POST", path="/scrips/quotes", auth="bearer", body=payload,
        )
        return parse_map(Touchline, data)

    async def ohlc(self, body: Body) -> "dict[str, Touchline]":
        payload = dump_body(OhlcRequest, body)
        data = await http_async.send_request(
            self._client, self._config, method="POST", path="/scrips/ohlc", auth="bearer", body=payload,
        )
        return parse_map(Touchline, data)

    async def depth(self, symbol: str) -> MarketDepth:
        data = await http_async.send_request(
            self._client, self._config, method="GET", path=path_of("/scrips/{symbol}/depth", {"symbol": symbol}),
            auth="bearer",
        )
        return parse(MarketDepth, data)

    async def expiries(self, symbol: str, type: ExpiryType) -> List[Expiry]:  # noqa: A002
        data = await http_async.send_request(
            self._client, self._config, method="GET",
            path=path_of("/scrips/{symbol}/{type}/expiries", {"symbol": symbol, "type": type}), auth="bearer",
        )
        return parse_list(Expiry, data)

    async def future_data(self, symbol: str) -> List[ScripInfo]:
        data = await http_async.send_request(
            self._client, self._config, method="GET",
            path=path_of("/scrips/{symbol}/future-data", {"symbol": symbol}), auth="bearer",
        )
        return parse_list(ScripInfo, data)

    async def historical(self, body: Body) -> HistoricalCandles:
        payload = dump_instrument_body(HistoricalRequest, body)
        data = await http_async.send_request(
            self._client, self._config, method="POST", path="/scrips/historical", auth="bearer", body=payload,
        )
        return parse(HistoricalCandles, data)

    async def intraday(self, body: Body) -> HistoricalCandles:
        payload = dump_instrument_body(IntradayRequest, body)
        data = await http_async.send_request(
            self._client, self._config, method="POST", path="/scrips/intraday", auth="bearer", body=payload,
        )
        return parse(HistoricalCandles, data)

    async def option_chain(self, body: Body) -> OptionChain:
        payload = dump_body(OptionChainRequest, body)
        data = await http_async.send_request(
            self._client, self._config, method="POST", path="/scrips/option-chain", auth="bearer", body=payload,
        )
        return parse(OptionChain, data)

    async def technicals(self, body: Body) -> Technicals:
        payload = dump_scrip_list_body(TechnicalsRequest, body)
        data = await http_async.send_request(
            self._client, self._config, method="POST", path="/scrips/technicals", auth="bearer", body=payload,
        )
        return parse(Technicals, data)
