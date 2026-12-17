# Copyright (c) 2026 Truestock
# SPDX-License-Identifier: MIT

"""Pure, I/O-free decoding: the field-index tables, the delta merge and the
model builders. The vendor library delivers ``(field_indices, values)`` pairs
of raw integers, and only for fields that changed; a price is
``value / (10 ** precision * multiplier)``."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from decimal import ROUND_HALF_UP, Decimal
from typing import Any, Dict, Iterator, List, Optional, Sequence, Set, Tuple

from .models import Depth, DepthLevel, IndexTick, Quote

PRICE, INT, TIME = "price", "int", "time"

# Field index -> (model field, kind).
QUOTE_FIELDS: Dict[int, Tuple[str, str]] = {
    2: ("feed_time", TIME),
    3: ("last_traded_time", TIME),
    4: ("volume", INT),
    5: ("last_traded_price", PRICE),
    6: ("last_traded_quantity", INT),
    7: ("total_buy_quantity", INT),
    8: ("total_sell_quantity", INT),
    9: ("best_bid_price", PRICE),
    10: ("best_ask_price", PRICE),
    11: ("best_bid_quantity", INT),
    12: ("best_ask_quantity", INT),
    13: ("average_trade_price", PRICE),
    14: ("low", PRICE),
    15: ("high", PRICE),
    16: ("lower_circuit_limit", PRICE),
    17: ("upper_circuit_limit", PRICE),
    18: ("year_high", PRICE),
    19: ("year_low", PRICE),
    20: ("open", PRICE),
    21: ("previous_close", PRICE),
    22: ("open_interest", INT),
    23: ("multiplier", INT),
    24: ("precision", INT),
    25: ("change", PRICE),
    26: ("change_percent", PRICE),
    27: ("turnover", PRICE),
    28: ("previous_open_interest", INT),
    29: ("open_interest_change", INT),
    30: ("open_interest_change_percent", PRICE),
}

INDEX_FIELDS: Dict[int, Tuple[str, str]] = {
    2: ("index_value", PRICE),
    3: ("previous_close", PRICE),
    4: ("feed_time", TIME),
    5: ("high", PRICE),
    6: ("low", PRICE),
    7: ("open", PRICE),
    8: ("year_high", PRICE),
    9: ("year_low", PRICE),
    10: ("multiplier", INT),
    11: ("precision", INT),
    12: ("change", PRICE),
    13: ("change_percent", PRICE),
}

# Depth: five consecutive indices from each base, best level first.
DEPTH_LEVELS = 5
DEPTH_BID_PRICE, DEPTH_ASK_PRICE = 2, 7
DEPTH_BID_QTY, DEPTH_ASK_QTY = 12, 17
DEPTH_BID_ORDERS, DEPTH_ASK_ORDERS = 22, 27
DEPTH_MULTIPLIER, DEPTH_PRECISION = 32, 33

_TOP_OF_BOOK = frozenset({9, 10, 11, 12})

IST = timezone(timedelta(hours=5, minutes=30))

# Merged per-instrument state: field index -> last raw value.
State = Dict[int, int]


def chunk(items: Sequence[Any], size: int) -> Iterator[Sequence[Any]]:
    if size <= 0:
        yield items
        return
    for start in range(0, len(items), size):
        yield items[start:start + size]


def merge(state: State, indices: Sequence[int], values: Sequence[int]) -> Set[int]:
    """Applies one delta to ``state`` and returns the indices it carried."""
    changed = set()
    for index, value in zip(indices, values):
        if index >= 0:
            state[index] = value
            changed.add(index)
    return changed


def _scale(state: State, multiplier_at: int, precision_at: int) -> Tuple[int, int]:
    multiplier = state.get(multiplier_at) or 1
    precision = state.get(precision_at)
    if precision is None or not 0 <= precision <= 8:
        precision = 2
    return max(multiplier, 1), precision


def _price(raw: int, multiplier: int, precision: int) -> Decimal:
    value = Decimal(raw).scaleb(-precision)
    return value if multiplier == 1 else value / multiplier


def ist_datetime(seconds: int) -> Optional[datetime]:
    """Epoch seconds -> naive IST wall-clock time; ``None`` when unset."""
    if seconds <= 0:
        return None
    return datetime.fromtimestamp(seconds, IST).replace(tzinfo=None)


def _fields(state: State, table: Dict[int, Tuple[str, str]], scale: Tuple[int, int]) -> Dict[str, Any]:
    out: Dict[str, Any] = {}
    extra: Dict[str, int] = {}
    for index, raw in state.items():
        mapped = table.get(index)
        if mapped is None:
            extra[str(index)] = raw
            continue
        name, kind = mapped
        if kind == PRICE:
            out[name] = _price(raw, *scale)
        elif kind == TIME:
            out[name] = ist_datetime(raw)
        else:
            out[name] = raw
    out["extra"] = extra
    return out


def _derive_change(fields: Dict[str, Any], last_key: str, precision: int) -> None:
    """Change and percent from the previous close when it is known, else the
    previous close from the feed's own change."""
    last = fields.get(last_key)
    if last is None:
        return
    previous = fields.get("previous_close")
    if previous is not None and previous > 0:
        fields["change"] = last - previous
    elif fields.get("change") is not None:
        previous = last - fields["change"]
        fields["previous_close"] = previous
    else:
        return
    if previous:
        step = Decimal(1).scaleb(-max(precision, 2))
        fields["change_percent"] = (fields["change"] / previous * 100).quantize(step, rounding=ROUND_HALF_UP)


def _changed_names(changed: Set[int], table, last_index: int, close_index: int, fields) -> frozenset:
    names = {table[i][0] for i in changed if i in table}
    if last_index in changed or close_index in changed:
        names.update(n for n in ("change", "change_percent") if n in fields)
    return frozenset(names)


def build_quote(scrip_key: str, state: State, changed: Set[int]) -> Optional[Quote]:
    if not changed:
        return None
    multiplier, precision = _scale(state, 23, 24)
    fields = _fields(state, QUOTE_FIELDS, (multiplier, precision))
    _derive_change(fields, "last_traded_price", precision)
    return Quote(
        scrip_key=scrip_key, changed_fields=_changed_names(changed, QUOTE_FIELDS, 5, 21, fields), **fields
    )


def build_top_of_book(scrip_key: str, state: State, changed: Set[int]) -> Optional[Depth]:
    """The one-level book a full-mode quote tick carries, when it moved."""
    if not changed & _TOP_OF_BOOK:
        return None
    scale = _scale(state, 23, 24)

    def price(index: int) -> Optional[Decimal]:
        return _price(state[index], *scale) if index in state else None

    moved = set()
    if changed & {9, 11}:
        moved.add("bids")
    if changed & {10, 12}:
        moved.add("asks")
    return Depth(
        scrip_key=scrip_key, level_count=1, source="quote",
        bids=[DepthLevel(price=price(9), quantity=state.get(11))],
        asks=[DepthLevel(price=price(10), quantity=state.get(12))],
        changed_fields=frozenset(moved),
    )


def build_depth(scrip_key: str, state: State, changed: Set[int]) -> Optional[Depth]:
    if not changed:
        return None
    scale = _scale(state, DEPTH_MULTIPLIER, DEPTH_PRECISION)

    def side(price_at: int, quantity_at: int, orders_at: int) -> Tuple[List[DepthLevel], bool]:
        levels = []
        moved = False
        for level in range(DEPTH_LEVELS):
            price = state.get(price_at + level)
            levels.append(DepthLevel(
                price=None if price is None else _price(price, *scale),
                quantity=state.get(quantity_at + level),
                orders=state.get(orders_at + level),
            ))
            moved = moved or bool(changed & {price_at + level, quantity_at + level, orders_at + level})
        return levels, moved

    bids, bids_moved = side(DEPTH_BID_PRICE, DEPTH_BID_QTY, DEPTH_BID_ORDERS)
    asks, asks_moved = side(DEPTH_ASK_PRICE, DEPTH_ASK_QTY, DEPTH_ASK_ORDERS)
    names = {name for name, moved in (("bids", bids_moved), ("asks", asks_moved)) if moved}
    last_named = DEPTH_PRECISION  # indices 2..33 are all named above
    return Depth(
        scrip_key=scrip_key, level_count=5, source="depth", bids=bids, asks=asks,
        extra={str(i): v for i, v in state.items() if i < 2 or i > last_named}, changed_fields=frozenset(names),
    )


def build_index(scrip_key: str, index_name: str, state: State, changed: Set[int]) -> Optional[IndexTick]:
    if not changed:
        return None
    multiplier, precision = _scale(state, 10, 11)
    fields = _fields(state, INDEX_FIELDS, (multiplier, precision))
    _derive_change(fields, "index_value", precision)
    return IndexTick(
        scrip_key=scrip_key, index_name=index_name,
        changed_fields=_changed_names(changed, INDEX_FIELDS, 2, 3, fields), **fields,
    )
