# Copyright (c) 2026 Truestock
# SPDX-License-Identifier: MIT

"""Runnable example for technical indicators, async client.

    HIGH_ENVIRONMENT=sandbox HIGH_API_KEY=... HIGH_ACCESS_TOKEN=... python examples/technicals_async.py

Needs the market data plan on your HIGH account. The request is a POST, so it
is never retried by the SDK.
"""

from __future__ import annotations

import asyncio

from high_openapi import AsyncHighClient, HighApiError


async def main() -> None:
    async with AsyncHighClient() as high:  # picks up HIGH_* environment variables
        try:
            technicals = await high.scrips.technicals({
                "scrips": [{"tradingSymbol": "RELIANCE-EQ"}, {"exchangeSegment": "NSE", "scripCode": "2885"}],
                "timeframe": "15",
                "indicators": ["EMA_20", "RSI_14", "STOCH", "PIVOT_CAMARILLA"],
            })
        except HighApiError as error:
            print(f"HIGH API error: status={error.status} code={error.code} request_id={error.request_id}")
            raise

        for result in technicals.results:
            if result.error:  # one scrip can fail while the call succeeds
                print(f"{result.tradingSymbol}: {result.error.code} {result.error.message}")
                continue
            print(f"{result.tradingSymbol}: close={result.close} {result.data}")


if __name__ == "__main__":
    asyncio.run(main())
