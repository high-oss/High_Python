# Copyright (c) 2026 Truestock
# SPDX-License-Identifier: MIT

"""Runnable example for technical indicators.

    HIGH_ENVIRONMENT=sandbox HIGH_API_KEY=... HIGH_ACCESS_TOKEN=... python examples/technicals.py

Each instrument is named either by tradingSymbol, or by exchangeSegment +
scripCode (NSE/BSE equity and index only, at most 5 per call). Values come from
closed candles only.

Needs the market data plan on your HIGH account. The request is a POST, so
it is never retried by the SDK.
"""

from __future__ import annotations

from high_openapi import HighApiError, HighClient


def main() -> None:
    with HighClient() as high:  # picks up HIGH_* environment variables
        try:
            technicals = high.scrips.technicals({
                "scrips": [{"tradingSymbol": "RELIANCE-EQ"}, {"exchangeSegment": "NSE", "scripCode": "2885"}],
                "timeframe": "D",
                "indicators": ["SMA_20", "RSI_14", "MACD", "PIVOT_CLASSIC"],
            })
        except HighApiError as error:
            print(f"HIGH API error: status={error.status} code={error.code} request_id={error.request_id}")
            raise

        for result in technicals.results:
            # One scrip can fail while the call succeeds.
            if result.error:
                print(f"{result.tradingSymbol}: {result.error.code} {result.error.message}")
                continue
            print(f"{result.tradingSymbol}: close={result.close} candles={result.candles}")
            # A number, or a dict for MACD and the pivots. Missing when history is too short.
            for name, value in (result.data or {}).items():
                print(f"  {name}: {value}")


if __name__ == "__main__":
    main()
