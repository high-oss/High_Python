# Copyright (c) 2026 Truestock
# SPDX-License-Identifier: MIT

"""Typed models for the data the datafeed delivers.

Every market-data model carries the caller's own ``scrip_key`` and
``changed_fields`` — the names of *this model's own* fields that arrived in the
tick that produced it. Ticks are deltas, so the rest of the model is the
merged last-known value of every field seen on this connection; a field the
feed has not sent (a lite tick carries only a few) is ``None``.

Prices are ``Decimal``, never ``float``. Quantities are ``int``. Timestamps are
naive ``datetime`` in IST.
"""

from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from typing import Dict, FrozenSet, List, Literal, Optional, Union

from pydantic import BaseModel, ConfigDict

__all__ = ["ClientMessage", "Depth", "DepthLevel", "FeedEvent", "FeedTick", "IndexTick", "Quote"]


class Quote(BaseModel):
    """A market-watch snapshot of one instrument."""

    model_config = ConfigDict(frozen=True)

    scrip_key: str
    trading_symbol: Optional[str] = None
    """Always ``None``: the vendor datafeed library does not deliver it."""
    last_traded_price: Optional[Decimal] = None
    last_traded_quantity: Optional[int] = None
    last_traded_time: Optional[datetime] = None
    volume: Optional[int] = None
    """Traded quantity for the day."""
    turnover: Optional[Decimal] = None
    average_trade_price: Optional[Decimal] = None
    open: Optional[Decimal] = None
    high: Optional[Decimal] = None
    low: Optional[Decimal] = None
    previous_close: Optional[Decimal] = None
    year_high: Optional[Decimal] = None
    """52-week high."""
    year_low: Optional[Decimal] = None
    """52-week low."""
    change: Optional[Decimal] = None
    change_percent: Optional[Decimal] = None
    total_buy_quantity: Optional[int] = None
    total_sell_quantity: Optional[int] = None
    best_bid_price: Optional[Decimal] = None
    best_bid_quantity: Optional[int] = None
    best_ask_price: Optional[Decimal] = None
    best_ask_quantity: Optional[int] = None
    open_interest: Optional[int] = None
    previous_open_interest: Optional[int] = None
    open_interest_change: Optional[int] = None
    """Sent only if the server's field configuration includes it."""
    open_interest_change_percent: Optional[Decimal] = None
    """Sent only if the server's field configuration includes it."""
    lower_circuit_limit: Optional[Decimal] = None
    upper_circuit_limit: Optional[Decimal] = None
    feed_time: Optional[datetime] = None
    multiplier: Optional[Decimal] = None
    """Price scaling factor; already applied to every price here."""
    precision: Optional[int] = None
    """Price decimal places; already applied to every price here."""
    extra: Dict[str, int] = {}
    """Raw integers for fields this SDK version does not name."""
    changed_fields: FrozenSet[str] = frozenset()

    @property
    def kind(self) -> Literal["quote"]:
        return "quote"


class DepthLevel(BaseModel):
    """One price level of a book."""

    model_config = ConfigDict(frozen=True)

    price: Optional[Decimal] = None
    quantity: Optional[int] = None
    orders: Optional[int] = None


class Depth(BaseModel):
    """A book snapshot, either one level (top-of-book, split out of a full-mode
    quote tick) or five (from ``subscribe_depth``). ``level_count`` states
    which, so a one-level book is never mistaken for a thin five-level one.
    Levels are best first."""

    model_config = ConfigDict(frozen=True)

    scrip_key: str
    level_count: Literal[1, 5]
    source: Literal["quote", "depth"]
    bids: List[DepthLevel]
    asks: List[DepthLevel]
    extra: Dict[str, int] = {}
    changed_fields: FrozenSet[str] = frozenset()

    @property
    def kind(self) -> Literal["depth"]:
        return "depth"


class IndexTick(BaseModel):
    """The current value of one index."""

    model_config = ConfigDict(frozen=True)

    scrip_key: str
    index_name: Optional[str] = None
    index_value: Optional[Decimal] = None
    previous_close: Optional[Decimal] = None
    open: Optional[Decimal] = None
    high: Optional[Decimal] = None
    low: Optional[Decimal] = None
    year_high: Optional[Decimal] = None
    """52-week high."""
    year_low: Optional[Decimal] = None
    """52-week low."""
    change: Optional[Decimal] = None
    change_percent: Optional[Decimal] = None
    feed_time: Optional[datetime] = None
    multiplier: Optional[Decimal] = None
    precision: Optional[int] = None
    extra: Dict[str, int] = {}
    changed_fields: FrozenSet[str] = frozenset()

    @property
    def kind(self) -> Literal["index"]:
        return "index"


FeedEvent = Union[Quote, Depth, IndexTick]
"""What the feed yields and passes to listeners."""


class FeedTick(BaseModel):
    """The uniform envelope of a feed event: ``FeedTick.of(event)``."""

    model_config = ConfigDict(frozen=True)

    kind: Literal["quote", "depth", "index"]
    scrip_key: str
    data: FeedEvent
    changed_fields: FrozenSet[str] = frozenset()

    @classmethod
    def of(cls, event: FeedEvent) -> "FeedTick":
        return cls(kind=event.kind, scrip_key=event.scrip_key, data=event, changed_fields=event.changed_fields)


class ClientMessage(BaseModel):
    """A text message the feed server addressed to this client. Delivered to
    ``add_message_listener``, not through the market-data events."""

    model_config = ConfigDict(frozen=True)

    message: str
