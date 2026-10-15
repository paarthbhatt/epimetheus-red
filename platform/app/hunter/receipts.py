"""Small, append-only evidence receipts used by the Hunter phase gates."""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime
from enum import Enum
from typing import Any


class ReceiptKind(str, Enum):
    """The finite set of facts a Hunter run may record."""

    SCOPE_OK = "SCOPE_OK"
    SCOPE_DENIED = "SCOPE_DENIED"
    PROBE = "PROBE"
    VERIFY = "VERIFY"
    EVIDENCE = "EVIDENCE"
    IRON_LAW_BLOCK = "IRON_LAW_BLOCK"


RECEIPT_KINDS = frozenset(ReceiptKind)


@dataclass(frozen=True, slots=True)
class Receipt:
    """A timestamped, machine-checkable fact from a Hunter run."""

    kind: ReceiptKind | str
    detail: Any
    ts: datetime = field(default_factory=lambda: datetime.now(UTC))

    def __post_init__(self) -> None:
        try:
            kind = self.kind if isinstance(self.kind, ReceiptKind) else ReceiptKind(str(self.kind).upper())
        except ValueError as exc:
            raise ValueError(f"unknown Hunter receipt kind: {self.kind!r}") from exc
        object.__setattr__(self, "kind", kind)
