# Third-party notices

The MIT licence in `LICENSE` covers the HIGH SDK's own code. It does **not**
cover the components listed here.

## HyperSync Python datafeed SDK 7.0.0

- Location: `high_openapi/_vendor/hypersync/`
- A third-party component supplied by HyperSync (https://devhub.hypersync.in).
  All rights remain with its owner. It is not licensed under the MIT licence.
- Changes: import paths only (`from SDK.x import` became `from .x import`).
- The vendor distribution carried no licence or notice file of its own.

It depends on [`websocket-client`](https://github.com/websocket-client/websocket-client)
(Apache-2.0), which is installed as a normal dependency and not bundled here.
