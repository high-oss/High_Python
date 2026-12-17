# Changelog

All notable changes to this package are documented here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and this project
adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Added

- Datafeed argument models `FeedExchange`, `ScripKey`, `FeedMode` and
  `FeedRequest`, the named `FeedChannel`s, and `mode=` on the quote and index
  methods.
- `Quote` gains best bid/ask price and quantity, previous open interest and
  open interest change; `IndexTick` gains the 52-week range and scaling
  fields; every event has `kind`. New `FeedTick`, and `ClientMessage` with
  `add_message_listener`.
- `high.profile.get` on both clients (`GET /profile`): the account holder's
  identity, demat and bank details as a `Profile`. PAN, Aadhaar and bank
  account numbers are masked to their last four characters.
- `scrips.technicals` on both clients (`POST /scrips/technicals`): indicator
  values for up to 5 NSE/BSE equity or index instruments. Needs the data plan.
- `scrips.option_chain` accepts `includeGreeks` and `rate`, and returns each
  leg's `analytics` plus `summary` and `pricing`. Earlier versions dropped all
  of these silently.
- `Funds.normalMarginUtilised` and `Funds.mtfMarginUtilised`,
  `Touchline.volume`, `AccessToken.dataPlan`, `OrderCharges.funding` and
  `MarketStatus.ocassion` (spelt as the API spells it). Earlier versions
  dropped these silently.
- `HighApiError.order_id`: the order number of an `ORDER_REJECTED` order the
  broker had registered.
- `historical` and `intraday` accept the `MCX` and `NSECDS` exchange segments.
- New `ERROR_CODES` entries from the contract's catalogue.

### Changed

- **The datafeed now runs on the HyperSync datafeed library**, vendored in the
  package (`THIRD-PARTY-NOTICES.md`), and connects to
  `wss://open-feed.high.live`. The old `openapi-feed.high.live` host does not
  exist. The runtime dependency `websockets` is replaced by
  `websocket-client`.
- Only one datafeed connection per process; a second one raises.
- A datafeed connection silent for 30 seconds is dropped and reconnected.
- A close with code 1000 or 1008 in place of an answer to the token raises
  `HighFeedAuthError` and is not retried.
- Once a quote is no longer held in full mode its full-only fields are `None`,
  not the last values seen.
- The datafeed reconnect delay is capped at 10 seconds, and starts over only
  after a connection has lasted 30 seconds.
- A datafeed connection holds up to 2000 unique scrip keys, or fewer if the
  server says so; quotes and depth of one instrument count once. Calls are split
  into requests of at most 100 keys.
- At most 10,000 unread datafeed events are kept for the async iterator; the
  oldest are dropped first.
- An exception from a `log_sink` is ignored instead of reaching the caller, for
  the REST clients as well as the feed.
- Indices subscribe in lite mode unless `mode="full"` is passed.
- A rejected token raises `HighFeedAuthError` itself; the server gives no
  reason, so `HighFeedNoDataPlanError` and `HighFeedInvalidTokenError` are no
  longer raised.
- `Quote.trading_symbol` is always `None`. `Depth.changed_fields` is `bids`
  and/or `asks`. `extra` is keyed by field number, with integer values.
- Snapshotting a key that is not subscribed subscribes it.
- The index table follows the HIGH app: `NSE@26002`, `26020`, `26034`,
  `26040`, `26044` and `26046` are no longer ambiguous, and `NSE@26144`
  (Nifty Housing) is added.
- **MCX quantities are in units** (lots × lot size), like every other
  exchange, in order placement, modification, the order book, trades,
  positions and exit. This is an API behaviour change: code that sent or read
  MCX quantities as lots must convert. A quantity that is not a whole number
  of lots is rejected with `QUANTITY_NOT_IN_LOTS`.
- `Funds` requires `normalMarginUtilised` and `mtfMarginUtilised`, as the
  contract now does.

## [0.1.0] — 2026-10-24

Synced to the canonical spec at commit `c1f37de`. Pre-1.0: the surface may
still change.

### Added

- `scrips.intraday` on both clients: candles of the most recent trading
  session, by `tradingSymbol` or by `exchangeSegment` + `scripCode`, returned
  in the same columnar shape as `historical`. Needs the data plan.
- `high.portfolio.set_stoploss` and `high.portfolio.set_target` on both
  clients: place a stop-loss or target exit for an open position, or amend
  the existing one. Each returns the new `PositionRiskOrderResult`. Requires a
  static IP. Never retried.
- Request bodies that name an instrument (`historical`, `intraday`,
  `set_stoploss`, `set_target`) accept either `tradingSymbol` or
  `exchangeSegment` + `scripCode`. Neither is rejected with `ValidationError`
  before anything is sent.

### Changed

- `scrips.historical` no longer requires `tradingSymbol`; it accepts
  `exchangeSegment` + `scripCode` instead.
- The pinned spec is now `c1f37de`, with 31 contract operations (27 wrapped
  by the SDK, 3 deliberately excluded auth operations, and the instrument
  list).

### Removed

- `ScripInfo.logo`. The contract no longer returns logos, so the field is
  gone from the generated model. Code that read `logo` from
  `future_data` results must stop doing so.

## [0.0.1] — 2026-09-28

First release. Pre-1.0: the surface may still change.

### Added

- `HighClient` (sync) and `AsyncHighClient` (async) covering 24 of the 27
  HIGH Open API operations across five namespaces: `auth`, `orders`,
  `portfolio`, `scrips` and `market`.
- Pydantic v2 models generated from the canonical OpenAPI contract with
  `datamodel-code-generator`, pinned by commit in `spec.lock.json` and
  regenerated with `python scripts/regenerate.py`. Request bodies accept a
  plain `dict` or the generated request model, validated against the pinned
  spec either way.
- Configuration by `environment` (`production` / `sandbox`) or explicit
  `base_url`, with an independently settable `version_path`, and environment
  variable fallbacks. An unknown environment or a bad numeric option fails at
  construction, never mid-request.
- One `HighApiError` for every failure, including timeouts and transport
  failures, carrying `status`, `code`, `request_id`, `messages` and `body`.
- Retries for `GET` and `HEAD` only, on 429 and 5xx, honouring `Retry-After`
  in both its forms, capped by `max_retry_delay_ms`. Writes, transport
  failures and timeouts are never retried.
- Configurable logging (`silent` to `debug`) with ISO-8601 timestamps, request
  and response bodies at `debug`, and credential redaction throughout.
- Cancellation: `asyncio.Task.cancel()` on the async client (native, covers
  mid-request and mid-retry-delay); an optional `cancel_event`
  (`threading.Event`) on the sync client, honoured before each attempt and
  during a retry delay (documented limitation: cannot abort an in-flight
  synchronous request — see the README's Cancellation section).
- Credentials (`api_key`, `access_token`) are never attributes of the
  resolved config's own `__dict__`, so they never appear in `repr()`,
  `str()` or `vars()` of the client, its config, or its resources.
- Only two runtime dependencies: `httpx` and `pydantic` (v2).
- `high.instruments`: the scrip master as five categories (`all`, `equity`,
  `derivatives`, `commodity`, `etfs`), each downloadable as a typed,
  17-column row model. `stream()` (sync generator / async generator) is the
  primary form; `list()` materialises the same rows eagerly. Needs no
  credentials. Blank CSV fields become `None`; `price_tick` is left exactly
  as reported, never rescaled. Takes an optional per-call `timeout_ms` for
  the larger categories. A new `instrument_allowed_hosts` client option
  restricts which hosts the CSV may be downloaded from.
- `HighFeed` (sync) / `AsyncHighFeed` (async): the live datafeed client, a
  second pair of clients beside `HighClient`/`AsyncHighClient`, built from
  the same options. Production only (`openapi-feed.high.live`) — a client
  resolved to `sandbox` raises `ValueError` at construction, since there is
  no sandbox feed. Auth (`{"type":"cn","sessionid":...}`, no caller-settable
  `mode`) is a gate: nothing else is sent until its acknowledgement arrives,
  and a rejected auth (`HighFeedAuthError`, with `HighFeedNoDataPlanError`/
  `HighFeedInvalidTokenError` subtypes) is never retried or reconnected.
  `subscribe_quotes`/`subscribe_depth`/`subscribe_indices` (plus
  `unsubscribe_*`/`snapshot_*`) take HIGH scrip keys only; indices get their
  own methods and are validated both ways against the committed index table
  (`scripts/regenerate_index_map.py`, `src/high_openapi/feed/_index_map.py`,
  rendered from the canonical `index-feed-map.json`, 81 unambiguous entries)
  — an index key on the quote/depth methods, or a non-index key on the
  index methods, raises `HighFeedKeyError` naming the key. Six scripKeys the
  live scrip master maps to two genuinely different indices each (a
  confirmed data defect) are excluded from the table entirely and raise the
  more specific `HighFeedAmbiguousIndexError`, naming both candidates,
  rather than resolving to either one — a silently wrong pick would look
  like a normal, plausibly-priced tick and never be noticed.
  `maxScripPerConn`/`maxScripPerReq` from
  the auth acknowledgement are honoured, splitting large subscriptions and
  raising `HighFeedLimitError` rather than exceeding the connection cap.
  Ticks are deltas, merged into typed `Quote`/`Depth`/`IndexTick` snapshots
  keyed by the caller's own scrip key, with `changed_fields`, `Decimal`
  prices, per-field timestamp parsing, and unknown fields preserved in
  `extra`. A FULL-mode quote tick's top-of-book fields are split into a
  separate one-level `Depth` event, never presented as the five-level book
  the dedicated depth feed carries. Reconnects on transport failure only,
  with backoff, re-authenticating and fully re-subscribing before reporting
  connected again. Delivery: `async for event in feed` on `AsyncHighFeed`;
  `feed.add_listener(callback)` on the synchronous `HighFeed`. The one new
  runtime dependency this adds is `websockets`.

### Notes

- The redirect consent flow and token introspection are not wrapped. Auth is
  the TOTP endpoint only.
- Models are generated with `datamodel-code-generator`, not
  `openapi-python-client` — the latter only emits `attrs` dataclasses and
  cannot produce the pydantic v2 models this SDK's stack requires. See
  `scripts/regenerate.py`.
