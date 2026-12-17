# Copyright (c) 2026 Truestock
# SPDX-License-Identifier: MIT

"""Argument models for the datafeed's subscription methods, and the channels
the SDK subscribes on."""

from __future__ import annotations

import re
from dataclasses import dataclass
from enum import Enum, IntEnum
from typing import Iterable, Optional, Tuple

from .errors import HighFeedKeyError

__all__ = ["FeedChannel", "FeedExchange", "FeedMode", "FeedRequest", "ScripKey"]


class FeedExchange(str, Enum):
    """The exchanges the datafeed covers. MCX spot has no feed."""

    NSE = "NSE"
    NSEFO = "NSEFO"
    BSE = "BSE"
    BSEFO = "BSEFO"
    MCXFO = "MCXFO"


class FeedMode(str, Enum):
    """``LITE`` ticks carry only the last traded price, previous close and
    change; ``FULL`` ticks carry everything."""

    LITE = "lite"
    FULL = "full"


class FeedChannel(IntEnum):
    """The channel each kind of subscription is made on. The SDK picks the
    channel from the method and :class:`FeedMode`; callers never pass one."""

    LITE = 1
    """Quotes in lite mode."""
    FULL = 2
    """Quotes in full mode."""
    DEPTH = 3
    """Five-level market depth."""
    INDEX = 4
    """Indices in lite mode."""
    INDEX_FULL = 5
    """Indices in full mode."""


_TOKEN = re.compile(r"[0-9]+")


@dataclass(frozen=True)
class ScripKey:
    """One instrument: ``exchange`` + ``token``, written ``<Exchange>@<Token>``
    (``NSE@2885``). An index is addressed the same way (``NSE@26000``).
    Anything else raises :class:`~high_openapi.feed.errors.HighFeedKeyError`."""

    exchange: FeedExchange
    token: str

    def __post_init__(self) -> None:
        text = f"{getattr(self.exchange, 'value', self.exchange)}@{self.token}"
        try:
            exchange = FeedExchange(self.exchange)
        except ValueError:
            raise HighFeedKeyError(
                f"{text!r}: the datafeed exchanges are {', '.join(e.value for e in FeedExchange)}.", key=text
            ) from None
        if not isinstance(self.token, str) or not _TOKEN.fullmatch(self.token):
            raise HighFeedKeyError(f"{text!r}: the token must be a string of digits.", key=text)
        object.__setattr__(self, "exchange", exchange)

    @classmethod
    def parse(cls, value: str) -> "ScripKey":
        if not isinstance(value, str) or value.count("@") != 1:
            raise HighFeedKeyError(
                f"{value!r} is not a HIGH scrip key (expected \"<Exchange>@<Token>\", e.g. \"NSE@2885\").",
                key=value,
            )
        exchange, token = value.split("@")
        return cls(exchange, token)  # type: ignore[arg-type]

    def __str__(self) -> str:
        return f"{self.exchange.value}@{self.token}"


@dataclass(frozen=True)
class FeedRequest:
    """The argument of a subscribe, unsubscribe or snapshot call.

    ``mode`` selects the lite or full channel for quotes and indices; ``None``
    means the method's default (full for quotes, lite for indices). Depth has
    one channel and ignores it."""

    scrip_keys: Tuple[ScripKey, ...]
    mode: Optional[FeedMode] = None

    def __init__(self, scrip_keys: Iterable[ScripKey], mode: Optional[FeedMode] = None) -> None:
        keys = tuple(scrip_keys)
        for key in keys:
            if not isinstance(key, ScripKey):
                raise TypeError(f"FeedRequest.scrip_keys takes ScripKey values, got {key!r}. Use ScripKey.parse.")
        object.__setattr__(self, "scrip_keys", keys)
        object.__setattr__(self, "mode", None if mode is None else FeedMode(mode))
