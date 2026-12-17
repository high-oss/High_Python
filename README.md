# high-openapi

Official Python SDK for the [HIGH Open API](https://openapi.high.live). Typed
against the canonical OpenAPI contract with pydantic v2 models, with sync and
async clients.

## Install

```bash
pip install high-openapi
```

Python 3.9 or newer. Runtime dependencies: [`httpx`](https://www.python-httpx.org/)
(sync and async transport), [`pydantic`](https://docs.pydantic.dev/) v2
(request validation and response models), and
[`websocket-client`](https://github.com/websocket-client/websocket-client)
(the live datafeed client, `HighFeed`/`AsyncHighFeed` — see
[Live datafeed](#live-datafeed) below). Nothing else.

## Quickstart

```python
import os
from high_openapi import HighClient

high = HighClient(
    environment="sandbox",        # or "production" (the default)
    api_key=os.environ["HIGH_API_KEY"],
    access_token=os.environ["HIGH_ACCESS_TOKEN"],
)

funds = high.portfolio.funds()
print(funds.availableBalance)
```

Async:

```python
import asyncio
from high_openapi import AsyncHighClient

async def main():
    async with AsyncHighClient(access_token=access_token) as high:
        funds = await high.portfolio.funds()
        print(funds.availableBalance)

asyncio.run(main())
```

`HighClient` owns one pooled `httpx.Client` for its lifetime; `AsyncHighClient`
owns one pooled `httpx.AsyncClient`. Use them as context managers (`with` /
`async with`), or call `.close()` / `await .aclose()` yourself.

## Configuration

| Option | Default | Notes |
|---|---|---|
| `environment` | `production` | `production` or `sandbox` |
| `base_url` | from `environment` | Overrides the REST host |
| `ws_base_url` | from `environment` | Datafeed socket host, used by `HighFeed`/`AsyncHighFeed`. Production-only — `sandbox` resolves this to `None`, since there is no sandbox feed |
| `version_path` | `v1` | The segment between host and operation path |
| `api_key` | `HIGH_API_KEY` | Sent as `x-api-key`, for `auth.generate_access_token` |
| `access_token` | `HIGH_ACCESS_TOKEN` | Sent as `Authorization: Bearer` |
| `timeout_ms` | `30000` | Per request, covering headers and body |
| `max_retries` | `2` | Idempotent reads only |
| `max_retry_delay_ms` | `30000` | Ceiling on one retry delay; a longer `Retry-After` fails fast |
| `log_level` | `silent` | `silent`, `error`, `warn`, `info`, `debug` |
| `log_sink` | stderr/stdout | Where log lines go |
| `user_agent` | — | Appended to the SDK's own |
| `http_client` | a new `httpx.Client`/`httpx.AsyncClient` | Transport override, for tests or a proxy-aware client |
| `instrument_allowed_hosts` | the instrument list's usual CDN host | Hosts `high.instruments` may download the CSV files from |

Options can be passed as a mapping (`HighClient({"api_key": ...})`) or as
keyword arguments (`HighClient(api_key=...)`) — both are equivalent.

Host resolution order: explicit `base_url`, then explicit `environment`, then
`HIGH_BASE_URL`, then `HIGH_ENVIRONMENT`, then production. **An explicit
`environment` suppresses the environment-variable hosts entirely** — a client
written as `environment="sandbox"` is never silently rerouted to production by
a stray `HIGH_BASE_URL` left in a shell profile. An unknown environment raises
at construction, naming the valid values — never at request time.

Sandbox and production issue **separate API keys**. Switching environment
means switching credentials too; the SDK does not rewrite them for you.

## Authentication

The SDK covers the **TOTP flow**, which is one call:

```python
high = HighClient(api_key=api_key)

token = high.auth.generate_access_token(client_id="C1", t_otp="123456")
token.dataPlan                # Data API subscription at the time of issue

# Use it for everything else.
trading = HighClient(access_token=token.accessToken)
```

A HIGH access token lasts 24 hours. The SDK attaches whatever you give it and
**does not refresh** — minting the next one needs a fresh TOTP, so the timing
is yours to choose. Configuration is settled at construction, so a new token
means a new client.

### What this SDK does not do

It wraps the TOTP endpoint and nothing else from the auth area. The redirect
consent flow (`/auth/generate-consent`, `/auth/login`, `/auth/consume-consent`)
is built around a browser page only a human can complete. If you need it, call
those endpoints directly. A caller learns a token is invalid from the next
call's 401.

## Errors

Every failure is a `HighApiError`, including timeouts and transport failures
(which carry `status=0`). No raw `httpx` exception and no JSON decode error
escapes the SDK.

```python
from high_openapi import HighApiError

try:
    high.orders.place(order)
except HighApiError as error:
    error.status       # HTTP status, or 0 for transport failures
    error.code          # e.g. "ORDER_REJECTED" — see ERROR_CODES
    error.request_id     # quote this in support tickets
    error.messages         # validation errors return several
    error.body               # the parsed payload, for a non-standard error
    error.order_id           # ORDER_REJECTED only, when the broker registered the order
```

`ERROR_CODES` holds the documented catalogue. The gateway can return codes
outside it, so `code` is a plain string — compare against the constants, but
do not assume the set is closed.

A caller-cancelled operation is **not** a `HighApiError`: the sync client
raises `high_openapi.OperationCancelled`, and the async client lets
`asyncio.CancelledError` propagate — see Cancellation below.

Request and response bodies are also validated against the pinned spec by
pydantic. A payload that disagrees with the spec (a bad enum value, a missing
required field) raises `pydantic.ValidationError` before anything is sent —
a stronger guarantee than a purely static type system gives, since it also
catches a caller building a dict by hand.

## Retries

Retried: `GET` and `HEAD` only, on 429, 500, 502, 503 and 504, honouring
`Retry-After` in both its seconds and HTTP-date forms, with exponential
backoff otherwise. A `Retry-After` longer than `max_retry_delay_ms` (30s by
default) is not waited out — the SDK gives up and raises, rather than
blocking your call inside a wait you cannot interrupt.

Never retried: `POST`, `PATCH`, `DELETE` — a retried `orders.place` would be a
duplicate order, and a retried square-off would be a second square-off.
Transport failures and timeouts are never retried either, on any method: they
raise immediately rather than going through the retry decision.

## Logging

Off by default. Each level prints itself and everything more severe.

```python
high = HighClient(access_token=access_token, log_level="debug")
# 2026-09-28T17:05:12.345Z DEBUG HIGH -> POST https://openapi.high.live/v1/orders
#   {'body': {'tradeSide': 'B', 'tradingSymbol': 'RELIANCE-EQ', 'quantity': 1, ...}}
# 2026-09-28T17:05:12.488Z DEBUG HIGH <- 200 in 143ms https://openapi.high.live/v1/orders
#   {'requestId': 'a1b2c3', 'body': {'orderId': '2609250000123456', 'error': ''}}
```

| Level | What it prints |
|---|---|
| `error` | API error responses (status, code, requestId), timeouts, transport failures |
| `warn` | Each retry, and giving up when `Retry-After` exceeds the ceiling |
| `info` | One line per request: method and URL |
| `debug` | The above plus request and response bodies, and response timing |

Every line is prefixed with an ISO-8601 timestamp and the level.

Credentials never reach the log. Headers are not logged at all, and the
`tOtp`, `apiKey`, `accessToken`, `tokenId` and `stepToken` query parameters
are replaced with `REDACTED` — so debug logs are safe to ship to an
aggregator. Pass `log_sink` (an object with `error`/`warn`/`info`/`debug`
methods) to route lines somewhere other than stderr/stdout.

## Cancellation

Python has no single cancellation primitive shared by sync and async code, so
the two clients use the idiomatic mechanism for each:

- **Async** (`AsyncHighClient`): no explicit parameter. Cancel the enclosing
  `asyncio.Task` (`task.cancel()`) and `asyncio.CancelledError` propagates
  unchanged — honoured both mid-request and mid-retry-delay, the full
  realisation of the contract's cancellation guarantee.
- **Sync** (`HighClient`): every method takes an optional `cancel_event`
  (a `threading.Event`) as a keyword argument, checked before each attempt is
  sent and interruptible during a retry delay:

  ```python
  import threading

  cancel_event = threading.Event()
  threading.Timer(1.0, cancel_event.set).start()
  high.scrips.quotes({"symbols": ["RELIANCE-EQ"]}, cancel_event=cancel_event)
  ```

  **Known limitation**: Python's synchronous socket I/O has no
  cooperative-cancellation hook (unlike JS's `AbortSignal`), so setting the
  event cannot abort a request already handed to `httpx`'s blocking `send()`
  — only the request timeout bounds that case. If you need a hard mid-request
  cancellation guarantee, use `AsyncHighClient`.

## Resources

29 operations across six namespaces, methods named per PEP 8:

| Namespace | Methods |
|---|---|
| `auth` | `generate_access_token` |
| `orders` | `place` · `modify` · `get` · `cancel` · `list` · `trades` · `trades_for` · `charges` · `margin` |
| `portfolio` | `positions` · `holdings` · `funds` · `convert_position` · `set_stoploss` · `set_target` · `exit_all_positions` · `exit_position` |
| `profile` | `get` |
| `scrips` | `quotes` · `ohlc` · `depth` · `expiries` · `future_data` · `historical` · `intraday` · `option_chain` · `technicals` |
| `market` | `status` |

`historical`, `intraday`, `set_stoploss`, `set_target` and each item of
`technicals`' `scrips` name the instrument either by `tradingSymbol` or by `exchangeSegment` + `scripCode`; a body with
neither raises `ValidationError` before anything is sent. `set_stoploss`,
`set_target`, `convert_position` and both exit operations require a static IP
registered with HIGH, and none of the writes is ever retried.

Each method returns a parsed pydantic model — the `{requestId, data}`
envelope is unwrapped for you, and `request_id` reaches you on the error. A
request body can be passed as a plain `dict` or as the exact generated
request model (`high_openapi.resources.orders.PlaceOrderRequest`, etc.);
either way it is validated against the pinned spec before anything is sent.

### Quantities are in units, MCX included

Order placement and modification, the order book, trade book, positions and
position exit all take and return `quantity` in **units** (lots × lot size),
on every exchange including MCX. To trade 2 lots of an MCX contract with a lot
size of 100, send `200`. An MCX quantity that is not a whole number of lots is
rejected with `QUANTITY_NOT_IN_LOTS`. If your code sent MCX quantities in
lots, multiply by the lot size.

The one exception is the `quantity` in the response of `orders.charges` (and in
its `funding` block), which is in lots for instruments with a lot size above 1.

A few shapes worth knowing, because they are not what you might guess:

```python
# quotes and ohlc return a dict keyed by trading symbol, not a list
quotes = high.scrips.quotes({"symbols": ["RELIANCE-EQ"]})
quotes["RELIANCE-EQ"].LTP

# historical returns COLUMNAR lists — index i across them is one candle
c = high.scrips.historical({
    "tradingSymbol": "RELIANCE-EQ",
    "interval": "1D",
    "fromTime": 1789929000,   # epoch seconds
    "toTime": 1790330400,
})
c.close[0]                   # not c[0].close

# positions and holdings both have `snapshot`, with different shapes
high.portfolio.positions().snapshot.totalPL
high.portfolio.holdings().snapshot.investment
```

Intraday candles are the same columnar shape, for the most recent trading
session. Name the instrument either way:

```python
today = high.scrips.intraday({"tradingSymbol": "RELIANCE-EQ", "interval": "5m"})
today = high.scrips.intraday({"exchangeSegment": "NSE", "scripCode": "2885", "interval": "1h"})
today.close[-1]              # last candle's close
```

Stop-loss and target exits on an open position. Both are PATCH requests:
they place a new exit order, or amend the existing one, and return a
`PositionRiskOrderResult`. Both need a static IP registered with HIGH, and
neither is ever retried, so check the order book before resending after a
transport failure.

```python
position = {"tradingSymbol": "RELIANCE-EQ", "flavor": "REGULAR", "productType": "INTRADAY"}

stoploss = high.portfolio.set_stoploss({**position, "triggerPrice": 2400})
print(stoploss.action.value, stoploss.orderId, stoploss.limitPrice)   # PLACED or MODIFIED

target = high.portfolio.set_target({**position, "targetPrice": 2600})
print(target.action.value, target.orderId, target.price)
```

`historical` and `intraday` accept `NSE`, `BSE`, `NSEFO`, `BSEFO`, `NSECDS`,
`NSECDSFO`, `BSECDSFO`, `MCX` and `MCXFO` as `exchangeSegment`.

### Option chain with Greeks

Set `includeGreeks` to add implied volatility and Greeks per leg, plus
chain-level `summary` and `pricing`. `rate` is the risk-free rate as a
fraction (0 to 0.25, default 0.065).

```python
chain = high.scrips.option_chain({
    "tradingSymbol": "RELIANCE-EQ",
    "strikeCount": 5,
    "includeGreeks": True,
    "rate": 0.065,
})
for row in chain.optionChain:
    if row.call.analytics:
        print(row.strikePrice, row.call.analytics.iv, row.call.analytics.delta)
if chain.summary:
    print(chain.summary.atmIv, chain.summary.pcrOi, chain.summary.maxPain)
```

`summary` and `pricing` are `None` when the underlying has no quote, a leg's
`analytics` is `None` when the leg has no price, and any single value that
cannot be computed is `None`.

### Technical indicators

Up to 5 NSE/BSE equity or index instruments and 30 indicators, at one
`timeframe` (`"1"`, `"5"`, `"15"` minutes or `"D"`), from closed candles only.
Needs the data plan.

```python
technicals = high.scrips.technicals({
    "scrips": [{"tradingSymbol": "RELIANCE-EQ"}],
    "timeframe": "D",
    "indicators": ["SMA_20", "RSI_14", "MACD", "PIVOT_CAMARILLA"],
})
for result in technicals.results:
    if result.error:                       # this scrip failed; the others did not
        print(result.tradingSymbol, result.error.code)
        continue
    data = result.data or {}
    data.get("SMA_20")                     # a float
    data.get("MACD")                       # {"macd": ..., "signal": ..., "hist": ...}
    data.get("PIVOT_CAMARILLA")            # pivot, r1-r4, s1-s4
```

An indicator without enough history is absent from `data`, so use `.get()`.

| Indicators | Value |
|---|---|
| `SMA_` / `EMA_` 5, 10, 20, 50, 100, 200 | number |
| `RSI_14`, `MACD_HIST`, `STOCHRSI_14`, `ATR_14`, `ADX_14`, `UO`, `ROC`, `WILLR` | number |
| `STOCH` | `k`, `d` |
| `MACD` | `macd`, `signal`, `hist` |
| `DMI_14` | `adx`, `plusDi`, `minusDi` |
| `PIVOT_CLASSIC`, `PIVOT_FIBONACCI` | `pivot`, `r1`-`r3`, `s1`-`s3` |
| `PIVOT_CAMARILLA` | `pivot`, `r1`-`r4`, `s1`-`s4` |

### Other response fields

- `portfolio.funds()`: `normalMarginUtilised` and `mtfMarginUtilised`, both
  positive amounts. `marginUtilized` keeps the broker's sign.
- `orders.charges()`: `funding` (your share and the broker's) for MTF on an
  eligible equity, otherwise `None`.
- `market.status()`: `ocassion` names the holiday or weekend (the spelling is
  the API's); `None` on a trading day.
- Quotes: `volume` on derivatives, currently usually `None`.

Runnable versions live in [`examples/`](./examples): `intraday_candles.py`,
`position_stoploss_target.py`, `technicals.py`, and their `_async`
counterparts.

### Instrument list

`high.instruments` fetches the scrip master — every instrument HIGH knows —
as one of five categories:

| Category | Contents |
|---|---|
| `all` | Every scrip, all exchanges |
| `equity` | NSE/BSE cash equity |
| `derivatives` | NSE/BSE futures and options |
| `commodity` | MCX futures, options and spot |
| `etfs` | NSE/BSE exchange-traded funds |

It needs **no credentials** — neither `api_key` nor `access_token` is sent
for this call, so it works even on a client constructed with neither. The
streaming form is the primary API; `all` and `derivatives` run to 14 MB and
11 MB, so avoid `list()` for those unless you actually need every row in
memory at once.

```python
# Streaming (primary) — never buffers the whole file in memory.
for row in high.instruments.stream("equity"):
    print(row.high_trading_symbol, row.symbol, row.lot_size)

# Eager — materialises the whole category into a list.
equities = high.instruments.list("equity")
```

Async:

```python
async for row in high.instruments.stream("equity"):
    print(row.high_trading_symbol)

equities = await high.instruments.list("equity")
```

Every row has these 17 columns. A blank CSV field comes back as `None`, not
an empty string:

| Column | Type | Notes |
|---|---|---|
| `exchange` | `str` | |
| `segment` | `str` | |
| `instrument` | `str \| None` | |
| `high_trading_symbol` | `str` | |
| `scrip_key` | `str` | |
| `isin` | `str \| None` | |
| `scrip_code` | `int` | |
| `symbol` | `str` | |
| `name` | `str` | |
| `group_series` | `str \| None` | |
| `has_fno` | `int` | |
| `underlying_symbol` | `str \| None` | Derivatives only |
| `expiry` | `date \| None` | Derivatives only |
| `option_type` | `str \| None` | Options only |
| `strike_price` | `float \| None` | Options only |
| `price_tick` | `int` | **Not normalised** — its scale varies by segment; do not rescale it yourself without checking which segment a row belongs to |
| `lot_size` | `int` | |

The files are rebuilt once each trading morning and do not change
intraday — download once a day and cache the result rather than fetching it
on every call. `stream()` / `list()` both take an optional `timeout_ms` to
raise the ceiling for a single call, without changing the client's global
`timeout_ms`:

```python
equities = high.instruments.list("equity", timeout_ms=60_000)
```

## Live datafeed

`HighFeed` (sync) and `AsyncHighFeed` (async) stream live quotes, market depth
and index values. They are separate from `HighClient`/`AsyncHighClient` and take
the same options and credentials. The feed host is `wss://open-feed.high.live`.

- [Requirements and install](#requirements-and-install)
- [Feed quick start](#feed-quick-start)
- [Scrip keys and exchanges](#scrip-keys-and-exchanges)
- [Subscribe](#subscribe)
- [Unsubscribe](#unsubscribe)
- [Channels and lite/full modes](#channels-and-litefull-modes)
- [Index feed](#index-feed)
- [Data models](#data-models)
- [Events, errors and reconnection](#events-errors-and-reconnection)
- [Limits and known limitations](#limits-and-known-limitations)

### Requirements and install

```bash
pip install high-openapi
```

Python 3.9 or newer. The feed is part of the package: there is no extra to
install. It runs on the HyperSync datafeed library, which is included (see
`THIRD-PARTY-NOTICES.md`), and uses `websocket-client`.

You need an access token. Pass `access_token=`, or set `HIGH_ACCESS_TOKEN`.

| Option | Meaning |
|---|---|
| `access_token` | The token to authenticate with (`HIGH_ACCESS_TOKEN`) |
| `ws_base_url` | Another feed host. `HIGH_WS_BASE_URL` does the same when you pass no `environment` |
| `timeout_ms` | How long to wait when connecting. Default 30000 |
| `log_level`, `log_sink` | The same logging options as the REST clients |

The feed is production only. There is no sandbox feed, so
`environment="sandbox"` raises `ValueError` when the client is constructed.

### Feed quick start

Async. Events are read one at a time from the client:

```python
import asyncio
import os

from high_openapi import AsyncHighFeed, Depth, IndexTick, Quote


async def main():
    feed = AsyncHighFeed(access_token=os.environ["HIGH_ACCESS_TOKEN"])
    await feed.connect()  # returns once the server has accepted the token
    try:
        await feed.subscribe_quotes(["NSE@2885"])     # quotes, full mode
        await feed.subscribe_depth(["NSE@2885"])      # five-level market depth
        await feed.subscribe_indices(["NSE@26000"])   # Nifty 50, lite mode

        async for event in feed:
            if isinstance(event, Quote):
                print(event.scrip_key, event.last_traded_price, sorted(event.changed_fields))
            elif isinstance(event, Depth):
                print(event.scrip_key, event.level_count, event.bids[0])
            elif isinstance(event, IndexTick):
                print(event.index_name, event.index_value)
    finally:
        await feed.close()


asyncio.run(main())
```

Sync. Events are passed to your listener on the feed's own thread:

```python
import os
import time

from high_openapi import HighFeed

with HighFeed(access_token=os.environ["HIGH_ACCESS_TOKEN"]) as feed:  # closes on exit
    feed.add_listener(print)
    feed.connect()
    feed.subscribe_quotes(["NSE@2885"])
    time.sleep(60)  # your program's own work
```

Do not call the feed's methods from inside a listener of a `HighFeed`: the call
would wait on the thread that is running the listener.

The examples below use a connected `AsyncHighFeed` called `feed`. `HighFeed` has
the same methods, without `await`.

### Scrip keys and exchanges

An instrument is named by its scrip key, `<Exchange>@<Token>`, the same key the
REST API uses. `NSE@2885` is one example.

| Exchange | Covers |
|---|---|
| `NSE` | NSE cash |
| `NSEFO` | NSE futures and options |
| `BSE` | BSE cash |
| `BSEFO` | BSE futures and options |
| `MCXFO` | MCX futures and options |

MCX spot (`MCX@`) has no feed and is rejected. Indices use `NSE@` and `BSE@`
keys too, but have their own methods: see [Index feed](#index-feed).

Every method that takes keys accepts a string, a `ScripKey`, a list of either,
or a `FeedRequest`:

```python
from high_openapi.feed import FeedExchange, FeedMode, FeedRequest, ScripKey

key = ScripKey(FeedExchange.NSE, "2885")
assert key == ScripKey.parse("NSE@2885")
assert str(key) == "NSE@2885"

request = FeedRequest([key], FeedMode.LITE)
await feed.subscribe_quotes(request)
await feed.unsubscribe_quotes(request)
```

All keys in one call are checked before anything is sent. If one is wrong, the
call raises `HighFeedKeyError` and none of them is subscribed.

### Subscribe

| Method | Delivers | Keys | Default mode |
|---|---|---|---|
| `subscribe_quotes(keys, mode=None)` | `Quote`, and a one-level `Depth` in full mode | Any non-index key | full |
| `subscribe_depth(keys)` | Five-level `Depth` | Any non-index key | (one mode) |
| `subscribe_indices(keys, mode=None)` | `IndexTick` | Index keys | lite |

```python
await feed.subscribe_quotes(["NSE@2885", "BSE@500325"], mode="lite")
await feed.subscribe_depth("NSE@2885")
await feed.subscribe_indices("NSE@26000", mode="full")
```

`snapshot_quotes`, `snapshot_depth` and `snapshot_indices` take the same
arguments and deliver the current values through the normal events:

```python
await feed.snapshot_quotes("NSE@2885")
```

The feed has no one-off request for an instrument you are not subscribed to. A
snapshot of a key you do not hold in that mode therefore subscribes it, and it
stays subscribed until you unsubscribe.

### Unsubscribe

Each call removes one subscription: the keys you name, of that kind, in that
mode. **Leaving out `mode` means the method's default mode, not every mode.**

| Call | Removes | Leaves in place |
|---|---|---|
| `unsubscribe_quotes(keys)` | Full-mode quotes | Lite quotes, depth |
| `unsubscribe_quotes(keys, mode="full")` | Full-mode quotes | Lite quotes, depth |
| `unsubscribe_quotes(keys, mode="lite")` | Lite-mode quotes | Full quotes, depth |
| `unsubscribe_depth(keys)` | Market depth | Quotes |
| `unsubscribe_indices(keys)` | Lite-mode index | Full-mode index |
| `unsubscribe_indices(keys, mode="lite")` | Lite-mode index | Full-mode index |
| `unsubscribe_indices(keys, mode="full")` | Full-mode index | Lite-mode index |

A `FeedRequest` without a mode follows the same defaults. Unsubscribing
something you do not hold does nothing. There is no "unsubscribe everything"
call; `close()` ends them all.

```python
await feed.subscribe_quotes("NSE@2885", mode="lite")

await feed.unsubscribe_quotes("NSE@2885")               # removes nothing: only lite is held
await feed.unsubscribe_quotes("NSE@2885", mode="lite")  # removes it
await feed.unsubscribe_depth("NSE@2885")
await feed.unsubscribe_indices("NSE@26000", mode="full")
```

### Channels and lite/full modes

Pass `mode="lite"`, `mode="full"`, or the `FeedMode` enum.

- **Quotes.** A lite quote has `last_traded_price`, `previous_close`, `change`,
  `change_percent`, `multiplier` and `precision`. A full quote can carry every
  field of [`Quote`](#quote). On a lite-only subscription every other field is
  `None`.
- **Indices.** Lite and full carry the same [`IndexTick`](#indextick) fields.

The SDK sends each kind of subscription on a fixed channel. `FeedChannel` names
them for reference; you never pass one.

| `FeedChannel` | Number | Carries |
|---|---|---|
| `LITE` | 1 | Quotes, lite mode |
| `FULL` | 2 | Quotes, full mode |
| `DEPTH` | 3 | Market depth |
| `INDEX` | 4 | Indices, lite mode |
| `INDEX_FULL` | 5 | Indices, full mode |

**To switch a subscription from one mode to the other,** subscribe in the new
mode and then unsubscribe the old one. In that order there is no gap.

```python
from high_openapi.feed import FeedMode

await feed.subscribe_quotes("NSE@2885", mode=FeedMode.FULL)

# full -> lite
await feed.subscribe_quotes("NSE@2885", mode=FeedMode.LITE)
await feed.unsubscribe_quotes("NSE@2885", mode=FeedMode.FULL)

# lite -> full
await feed.subscribe_quotes("NSE@2885", mode=FeedMode.FULL)
await feed.unsubscribe_quotes("NSE@2885", mode=FeedMode.LITE)
```

Indices switch the same way with `subscribe_indices` and `unsubscribe_indices`.

You may also hold a key in both modes. There is then still a single series of
events for it, not one per mode, with the full fields.

Once you drop full mode for a quote, the full-only fields become `None` instead
of keeping values that no longer update. If you go back to full, they return
when the server next sends the instrument.

### Index feed

```python
await feed.subscribe_indices(["NSE@26000", "NSE@26009"])   # Nifty 50, Nifty Bank
await feed.subscribe_indices("NSE@26000", mode="full")
await feed.unsubscribe_indices(["NSE@26000", "NSE@26009"])
await feed.unsubscribe_indices("NSE@26000", mode="full")
```

Index methods accept only the index keys the SDK knows the feed carries. A
non-index key passed to `subscribe_indices`, or an index key passed to
`subscribe_quotes` or `subscribe_depth`, raises `HighFeedKeyError`.

### Data models

All are frozen pydantic models, dataclasses or enums, importable from
`high_openapi.feed`. Prices are `Decimal` with scaling already applied,
quantities are `int`, and timestamps are naive `datetime` values in IST.

#### Argument models

| Model | Fields | Meaning |
|---|---|---|
| `ScripKey` | `exchange: FeedExchange`, `token: str` | One instrument. The token must be digits |
| `FeedRequest` | `scrip_keys: tuple[ScripKey, ...]`, `mode: FeedMode \| None` | Keys plus an optional mode. Depth ignores the mode |
| `FeedMode` | `LITE = "lite"`, `FULL = "full"` | How much each quote carries |
| `FeedExchange` | `NSE`, `NSEFO`, `BSE`, `BSEFO`, `MCXFO` | The exchanges the feed covers |
| `FeedChannel` | `LITE`, `FULL`, `DEPTH`, `INDEX`, `INDEX_FULL` | Channel numbers, for reference only |

#### Events

The feed delivers `Quote`, `Depth` and `IndexTick` (together, `FeedEvent`).
Updates from the server are partial. The SDK merges them, so an event holds the
last known value of every field received since the connection opened. A field
not yet received, or not carried by your mode, is `None`. All three have:

| Field | Type | Meaning |
|---|---|---|
| `scrip_key` | `str` | The key you subscribed with |
| `kind` | `str` | `"quote"`, `"depth"` or `"index"` |
| `changed_fields` | `frozenset[str]` | Which of this model's fields the update carried |
| `extra` | `dict[str, int]` | Raw values of fields this version does not name, keyed by field number |

#### Quote

| Field | Type | Meaning |
|---|---|---|
| `trading_symbol` | `str \| None` | Always `None`: the datafeed library does not deliver it |
| `last_traded_price` | `Decimal \| None` | Price of the last trade |
| `last_traded_quantity` | `int \| None` | Quantity of the last trade |
| `last_traded_time` | `datetime \| None` | Time of the last trade |
| `volume` | `int \| None` | Quantity traded today |
| `turnover` | `Decimal \| None` | Value traded today |
| `average_trade_price` | `Decimal \| None` | Today's average trade price |
| `open`, `high`, `low` | `Decimal \| None` | Today's prices |
| `previous_close` | `Decimal \| None` | Previous close |
| `year_high`, `year_low` | `Decimal \| None` | 52-week high and low |
| `change` | `Decimal \| None` | Last price minus previous close |
| `change_percent` | `Decimal \| None` | `change` as a percentage of the previous close |
| `best_bid_price`, `best_ask_price` | `Decimal \| None` | Best prices in the book |
| `best_bid_quantity`, `best_ask_quantity` | `int \| None` | Quantity at the best prices |
| `total_buy_quantity`, `total_sell_quantity` | `int \| None` | Pending quantity on each side |
| `open_interest` | `int \| None` | Open interest (derivatives) |
| `previous_open_interest` | `int \| None` | Previous open interest |
| `open_interest_change` | `int \| None` | Change in open interest, only if the server sends it |
| `open_interest_change_percent` | `Decimal \| None` | The same as a percentage, only if the server sends it |
| `lower_circuit_limit`, `upper_circuit_limit` | `Decimal \| None` | Price band |
| `feed_time` | `datetime \| None` | When the feed sent the update |
| `multiplier` | `Decimal \| None` | Price scaling factor, already applied |
| `precision` | `int \| None` | Price decimal places, already applied |

#### Depth

| Field | Type | Meaning |
|---|---|---|
| `level_count` | `1` or `5` | `5` from `subscribe_depth`; `1` for the best bid and ask taken from a full-mode quote |
| `source` | `"quote"` or `"depth"` | Which subscription produced it |
| `bids`, `asks` | `list[DepthLevel]` | Best level first |

`changed_fields` holds `bids`, `asks` or both.

`DepthLevel`:

| Field | Type | Meaning |
|---|---|---|
| `price` | `Decimal \| None` | Price of the level |
| `quantity` | `int \| None` | Quantity at that price |
| `orders` | `int \| None` | Number of orders; always `None` in a one-level book |

#### IndexTick

| Field | Type | Meaning |
|---|---|---|
| `index_name` | `str \| None` | The index's name on the feed |
| `index_value` | `Decimal \| None` | Current value |
| `previous_close` | `Decimal \| None` | Previous close |
| `open`, `high`, `low` | `Decimal \| None` | Today's values |
| `year_high`, `year_low` | `Decimal \| None` | 52-week high and low |
| `change`, `change_percent` | `Decimal \| None` | Against the previous close |
| `feed_time` | `datetime \| None` | When the feed sent the update |
| `multiplier`, `precision` | `Decimal \| None`, `int \| None` | Scaling, already applied |

#### FeedTick and ClientMessage

`FeedTick.of(event)` wraps any event in one shape, for code that treats them
alike: `kind`, `scrip_key`, `data` (the event) and `changed_fields`.

`ClientMessage` has one field, `message: str`: a text message from the feed
server. It is delivered only to message listeners.

### Events, errors and reconnection

Both clients offer `add_listener(callback)`, `remove_listener(callback)`,
`add_message_listener(callback)` and `remove_message_listener(callback)`.
`AsyncHighFeed` can also be read with `async for`, which ends after `close()`.
An exception raised by a listener is logged, and one raised by your `log_sink`
is ignored. Neither stops the feed or its reconnection.

```python
def on_message(message):
    print(message.message)

feed.add_message_listener(on_message)
feed.remove_message_listener(on_message)
```

**Reconnection.** When a connection is lost the client waits, reconnects and
restores every subscription and its mode. Delivery then resumes. The wait starts
at about a quarter of a second and doubles after each failed attempt, up to 10
seconds; it keeps trying until you call `close()`. The delay starts over only
after a connection has lasted 30 seconds. A
connection that goes silent counts as lost: after 15 seconds with nothing from
the server the client sends a request it expects an answer to, and after 30
seconds with none it reconnects. There is no reconnect event; reconnection is
reported in the log. Subscribe, unsubscribe and snapshot calls made while
reconnecting raise `HighFeedError`.

**A rejected token is never retried.** `connect()` raises `HighFeedAuthError`.
If the rejection happens on a reconnect, `async for` raises it, and so does
every later call on the client: create a new client with a new token. A
`HighFeed` that only listens is told nothing apart from the error log until you
next call it. A server that takes the token and closes with code 1000 or 1008
without answering counts as a rejection too (`st_code` is then the close code).
A cut connection or any other close code is retried.

| Exception | Raised when | Extra attributes |
|---|---|---|
| `HighFeedError` | Base class. Also: cannot connect, not connected, closed, or another feed is connected | |
| `HighFeedAuthError` | The server refused the token or the account's data access | `st_code`, `msg` |
| `HighFeedKeyError` | A key is malformed, unsupported, or given to the wrong method | `key` |
| `HighFeedAmbiguousIndexError` | An index key stands for more than one index (none does at present) | `key`, `candidates` |
| `HighFeedLimitError` | A subscription would exceed the connection limit | `requested`, `limit` |

The server does not say why it refused a token, so a bad token and a missing
data plan look the same. `HighFeedNoDataPlanError` and
`HighFeedInvalidTokenError` are exported but not currently raised.

An unknown mode, or a mode that disagrees with the one in a `FeedRequest`,
raises `ValueError`.

```python
from high_openapi.feed import HighFeedKeyError

try:
    await feed.subscribe_quotes("MCX@1")
except HighFeedKeyError as error:
    print(error.key, error)
```

### Limits and known limitations

- **One connected feed per process.** A second `connect()` raises
  `HighFeedError` until the first feed is closed.
- **At most 5 connections per API key,** counted across all your programs and
  machines. The SDK cannot see the others and does not enforce this. Close feeds
  you no longer need.
- **Up to 2000 scrip keys per connection,** or fewer if the server says so.
  Each instrument or index counts once, however you hold it: quotes, depth, lite,
  full. A call that would go over raises `HighFeedLimitError` and sends nothing.
- **Up to 100 keys per request.** Longer lists, including the resubscription
  after a reconnect, are split for you.
- **A batch that fails does not stop the others.** The call does not raise: a
  warning is logged, the keys stay subscribed as far as the client is concerned,
  and they are sent again on the next reconnect. To retry at once, call the same
  subscribe method again.
- **At most 10,000 unread events are kept.** They wait for `async for`; when the
  limit is reached the oldest is dropped. Listeners are called for every event,
  so a listener-only program misses nothing. A reader that falls far behind the
  feed does, and because updates are already merged, each later event is still
  complete.
- A closed client cannot reconnect; create a new one.
- A subscription the server refuses raises nothing; it is logged as a warning.
- `Quote.trading_symbol` is always `None`.
- No sandbox feed, and no feed for MCX spot.
- The SDK writes no files and prints nothing by default. The datafeed library's
  log lines go to your `log_sink` at `log_level="debug"`, with the token masked.

## Regenerating from the spec

Models come from the canonical spec at the commit pinned in `spec.lock.json`,
generated with [`datamodel-code-generator`](https://github.com/koxudaxi/datamodel-code-generator)
as pydantic v2 (not `openapi-python-client`, which only emits `attrs`
dataclasses and cannot satisfy the pydantic v2 requirement — see
`scripts/regenerate.py`'s docstring for the full reasoning).

```bash
python scripts/regenerate.py   # rewrites src/high_openapi/generated/ from that commit
```

`generated/` is committed and never hand-edited. To move to a newer contract,
update `spec.lock.json`, regenerate, and commit both. The script makes two
small rewrites to the generator's output (see its docstrings), one of which
turns `IndicatorValue` into a plain `Union`.

## Development

Python is not required on the host; everything runs in Docker.

```bash
docker run --rm -v "$(pwd):/w" -w //w python:3.12-slim bash -lc \
  "pip install -q -e '.[dev]' && pytest -q"
```

Tests run against a real local `http.server.ThreadingHTTPServer` rather than a
mocked transport, so a change in how the SDK builds requests is caught rather
than asserted around.

## Licence

MIT. See [LICENSE](./LICENSE).
