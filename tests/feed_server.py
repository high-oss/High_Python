# Copyright (c) 2026 Truestock
# SPDX-License-Identifier: MIT

"""A local WebSocket server that speaks the HyperSync binary protocol (v2.0),
so the client under test runs the real vendored library end to end: its
request builders produce what this server parses, and its decoder reads the
frames this server builds.

The protocol here is reconstructed from the vendored library's own code —
there is no server implementation or specification to check it against, so it
proves the client is self-consistent, not that the live server behaves so.
"""

from __future__ import annotations

import asyncio
import json
import struct
import threading
from typing import Any, Dict, List, Optional, Tuple

import websockets
from websockets.exceptions import ConnectionClosed

BASE_TIME = 1_700_000_000

# Wire request types (v2.0), after the 2-byte length.
_REQUEST_NAMES = {-32504: "subscribe", -32505: "unsubscribe", -32508: "resume", -32512: "mode"}

# FieldRules values.
_PLAIN, _PRICE, _QUANTITY, _DATE = 0, 1, 2, 3

# Fields the client derives or takes from the snapshot header; never sent.
_NOT_ON_WIRE = {"f101", "f102", "f103", "f106", "f107", "f112", "f113", "f104", "f105", "f108", "f109", "f110", "f111"}


def _layout(named: Dict[int, Tuple[str, int]], size: int):
    """``{client index: (field id, rule)}`` -> the mapping's server-order list,
    client-order list, field definitions, and ``client index -> (wire id,
    rule)``."""
    server: List[str] = []
    user: List[str] = []
    fields: List[dict] = []
    wire: Dict[int, Tuple[int, int]] = {}
    for index in range(size):
        fid, rule = named.get(index, (f"pad{size}_{index}", _PLAIN))
        user.append(fid)
        fields.append({"fid": fid, "type": "int", "details": fid, "index": index, "fld": fid,
                       "dataType": "int", "rule": rule})
        if index in named and fid not in _NOT_ON_WIRE:
            wire[index] = (len(server), rule)
            server.append(fid)
    return server, user, fields, wire


_SCRIP = {
    2: ("s101", _DATE), 3: ("s102", _DATE), 4: ("s104", _QUANTITY), 5: ("s105", _PRICE),
    6: ("s106", _QUANTITY), 7: ("s107", _QUANTITY), 8: ("s108", _QUANTITY), 9: ("s109", _PRICE),
    10: ("s110", _PRICE), 11: ("s111", _QUANTITY), 12: ("s112", _QUANTITY), 13: ("s113", _PRICE),
    14: ("s114", _PRICE), 15: ("s115", _PRICE), 16: ("s116", _PRICE), 17: ("s117", _PRICE),
    18: ("s118", _PRICE), 19: ("s119", _PRICE), 20: ("s120", _PRICE), 21: ("s121", _PRICE),
    22: ("s122", _QUANTITY), 23: ("f106", _PLAIN), 24: ("f107", _PLAIN), 25: ("f101", _PLAIN),
    26: ("f102", _PLAIN), 27: ("f103", _PLAIN), 28: ("s123", _QUANTITY), 29: ("f112", _PLAIN),
    30: ("f113", _PLAIN),
}
_INDEX = {
    2: ("i102", _PRICE), 3: ("i103", _PRICE), 4: ("i101", _DATE), 5: ("i104", _PRICE), 6: ("i105", _PRICE),
    7: ("i106", _PRICE), 8: ("i107", _PRICE), 9: ("i108", _PRICE), 10: ("f108", _PLAIN),
    11: ("f109", _PLAIN), 12: ("f104", _PLAIN), 13: ("f105", _PLAIN),
}
_DEPTH = {i: (f"d{i}", _PRICE if i < 12 else _QUANTITY) for i in range(2, 32)}
_DEPTH.update({32: ("f110", _PLAIN), 33: ("f111", _PLAIN)})

_LAYOUTS = {"sf": _layout(_SCRIP, 31), "if": _layout(_INDEX, 14), "dp": _layout(_DEPTH, 34)}


def mapping_json() -> str:
    return json.dumps({
        "version": "test", "protocol": "2.0", "constTmSec": BASE_TIME,
        "scrip_lite": {"hfid": 3}, "index_lite": {"hfid": 2},
        "fields": [f for layout in _LAYOUTS.values() for f in layout[2]],
        "scrip": _LAYOUTS["sf"][0], "user-scrip": _LAYOUTS["sf"][1],
        "index": _LAYOUTS["if"][0], "user-index": _LAYOUTS["if"][1],
        "depth": _LAYOUTS["dp"][0], "user-depth": _LAYOUTS["dp"][1],
    }, separators=(",", ":"))


def _framed(body: bytes) -> bytes:
    return struct.pack(">H", len(body)) + body


def _field(fid: int, value: bytes) -> bytes:
    return bytes([fid]) + struct.pack(">H", len(value)) + value


def ack_frame(ok: bool, max_per_conn: Optional[int], max_per_req: Optional[int]) -> bytes:
    """``max_per_conn=None`` leaves both limits out of the acknowledgement."""
    if not ok:
        return _framed(bytes([1, 1]) + _field(1, b"N"))
    limits = b""
    if max_per_conn is not None:
        limits = _field(4, struct.pack(">i", max_per_conn)) + _field(5, struct.pack(">i", max_per_req))
    return _framed(
        bytes([1, 3 if max_per_conn is None else 5])
        + _field(1, b"K")
        + _field(2, struct.pack(">i", 0))  # ack count
        + _field(3, mapping_json().encode())
        + limits
    )


def _framed_resume_ack() -> bytes:
    return struct.pack(">Hh", 1, -32508) + b"K"


def _parse_scrips(block: bytes, with_ids: bool) -> List[Tuple[Optional[int], str]]:
    count, pos, out = struct.unpack_from(">H", block)[0], 2, []
    for _ in range(count):
        topic_id = None
        if with_ids:
            topic_id = struct.unpack_from(">H", block, pos)[0]
            pos += 2
        length = block[pos]
        out.append((topic_id, block[pos + 1:pos + 1 + length].decode()))
        pos += 1 + length
    return out


def _parse_fields(data: bytes, pos: int, count: int) -> Dict[int, bytes]:
    out = {}
    for _ in range(count):
        fid, length = data[pos], struct.unpack_from(">H", data, pos + 1)[0]
        out[fid] = data[pos + 3:pos + 3 + length]
        pos += 3 + length
    return out


class FeedTestServer:
    """``requests`` holds every decoded client request, in order."""

    def __init__(self, *, ok: bool = True, max_per_conn: int = 1000, max_per_req: int = 500) -> None:
        self.ok = ok
        self.max_per_conn = max_per_conn
        self.max_per_req = max_per_req
        self.requests: List[dict] = []
        self.close_on_auth: Optional[int] = None  # close with this code instead of answering
        self.close_after_ack: Optional[int] = None  # accept, then close with this code
        self.cut_on_auth = False  # cut the TCP connection instead of answering
        self._silent: List[Any] = []  # connections that are no longer answered
        self._topics: Dict[str, int] = {}  # "sf|nse_cm|2885" -> the client's topic id
        self._connections: List[Any] = []
        ready = threading.Event()

        def _run() -> None:
            self._loop = asyncio.new_event_loop()
            asyncio.set_event_loop(self._loop)

            async def _main() -> None:
                self._server = await websockets.serve(self._handler, "127.0.0.1", 0)
                port = self._server.sockets[0].getsockname()[1]
                self.url = f"ws://127.0.0.1:{port}"

            self._loop.run_until_complete(_main())
            ready.set()
            self._loop.run_forever()

        self._thread = threading.Thread(target=_run, name="feed-test-server", daemon=True)
        self._thread.start()
        ready.wait()

    async def _handler(self, websocket, *_legacy_path) -> None:
        self._connections.append(websocket)
        self._topics = {}
        try:
            async for data in websocket:
                if websocket in self._silent:
                    continue
                if data[2] == 1:  # CONNECTION_GBL
                    fields = _parse_fields(data, 4, data[3])
                    self.requests.append({"type": "auth", "token": fields[1].decode()})
                    if self.cut_on_auth:
                        websocket.transport.abort()
                        continue
                    if self.close_on_auth is not None:
                        await websocket.close(code=self.close_on_auth)
                        continue
                    await websocket.send(ack_frame(self.ok, self.max_per_conn, self.max_per_req))
                    if self.close_after_ack is not None:
                        await websocket.close(code=self.close_after_ack)
                elif data[2] == 9:  # snapshot, which the library sends in the v1 framing
                    fields = _parse_fields(data, 4, data[3])
                    self.requests.append({"type": "snapshot", "scrips": [s for _, s in _parse_scrips(fields[1], False)]})
                else:
                    self._record(data)
                    if self.requests and self.requests[-1]["type"] == "resume":
                        await websocket.send(_framed_resume_ack())
        except ConnectionClosed:
            pass
        finally:
            if websocket in self._connections:
                self._connections.remove(websocket)

    def _record(self, data: bytes) -> None:
        if len(data) < 15:
            return  # ping and other housekeeping
        name = _REQUEST_NAMES.get(struct.unpack_from(">h", data, 2)[0])
        if name is None:
            return
        fields = _parse_fields(data, 15, data[14])
        if name == "mode":
            mask = struct.unpack(">q", fields[1])[0]
            self.requests.append({
                "type": "mode", "mode": fields[2][0], "channels": [c for c in range(1, 64) if mask >> c & 1],
            })
            return
        if name == "resume":
            self.requests.append({"type": name})
            return
        scrips = _parse_scrips(fields[1], name == "subscribe")
        for topic_id, scrip in scrips:
            if topic_id is not None:
                self._topics[scrip] = topic_id
        self.requests.append({"type": name, "channel": fields[2][0], "scrips": [s for _, s in scrips]})

    def of_type(self, type_: str) -> List[dict]:
        return [r for r in list(self.requests) if r["type"] == type_]

    # -- pushing data ------------------------------------------------------

    def tick(self, scrip: str, values: Dict[int, int], *, base: Optional[Tuple[int, int]] = None) -> None:
        """Sends one data frame for ``scrip`` (``"sf|nse_cm|2885"``) carrying
        ``{client field index: raw value}``. ``base=(multiplier, precision)``
        makes it the first, "snapshot" frame of that instrument."""
        kind = scrip.split("|")[0]
        wire = _LAYOUTS[kind][3]
        body = b""
        for index, value in values.items():
            wire_id, rule = wire[index]
            if rule == _DATE:
                value -= BASE_TIME
            sign = 0
            if rule in (_PRICE, _DATE) and value < 0:
                sign, value = 1, -value
            body += bytes([wire_id << 3 | sign << 2 | 3]) + struct.pack("<I", value)
        if base is None:
            entry = bytes([len(values) << 3]) + body
        else:
            multiplier, precision = base
            name = scrip.split("|")[-1].encode()
            header = bytes([31 << 3, len(name)]) + name + struct.pack("<HBi", multiplier, precision, 0)
            if kind != "if":
                header += struct.pack("<HH", 1, 1)  # tick size, lot size
            entry = bytes([(len(values) + 1) << 3]) + header + body
        self._push(struct.pack(">H", 1) + bytes([self._topics[scrip]]) + entry)

    def client_message(self, text: str) -> None:
        self._push(struct.pack(">Hh", 1, -32520) + bytes([len(text)]) + text.encode())

    def _push(self, frame: bytes) -> None:
        async def _send() -> None:
            for ws in list(self._connections):
                await ws.send(frame)

        asyncio.run_coroutine_threadsafe(_send(), self._loop).result(timeout=5)

    def go_silent(self) -> None:
        """The connections open now stay open and are never answered again."""
        self._silent.extend(self._connections)

    def drop_all(self, code: int = 1011) -> None:
        """Closes every connection from the server side."""
        async def _drop() -> None:
            for ws in list(self._connections):
                await ws.close(code=code, reason="test-induced drop")

        asyncio.run_coroutine_threadsafe(_drop(), self._loop).result(timeout=15)

    def close(self) -> None:
        async def _shutdown() -> None:
            self._server.close()
            await self._server.wait_closed()

        try:
            asyncio.run_coroutine_threadsafe(_shutdown(), self._loop).result(timeout=15)
        except Exception:  # noqa: BLE001 — best-effort teardown
            pass
        self._loop.call_soon_threadsafe(self._loop.stop)
        self._thread.join(timeout=5)
