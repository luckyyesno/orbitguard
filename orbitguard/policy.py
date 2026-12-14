"""Spending policy engine for an autonomous agent wallet on Stellar.

The policy is evaluated *before* any transaction is built or signed.
A denied request never reaches the network.
"""
from __future__ import annotations

import hashlib
from dataclasses import dataclass, field


@dataclass
class Policy:
    """Guardrails a human owner sets for their payment agent."""

    per_tx_cap_xlm: float = 25.0
    daily_cap_xlm: float = 100.0
    allowlist: set[str] = field(default_factory=set)
    require_invoice: bool = True


@dataclass
class PaymentRequest:
    destination: str
    amount_xlm: float
    invoice_id: str = ""
    purpose: str = ""

    @property
    def invoice_hash(self) -> str:
        return hashlib.sha256(self.invoice_id.encode()).hexdigest()


@dataclass
class Decision:
    approved: bool
    reasons: list[str]


def evaluate(
    policy: Policy,
    request: PaymentRequest,
    spent_today_xlm: float,
    paid_invoice_hashes: set[str],
) -> Decision:
    reasons: list[str] = []
    if request.amount_xlm <= 0:
        reasons.append("amount must be positive")
    if request.amount_xlm > policy.per_tx_cap_xlm:
        reasons.append(
            f"amount {request.amount_xlm} XLM exceeds per-transaction cap "
            f"{policy.per_tx_cap_xlm} XLM"
        )
    if spent_today_xlm + request.amount_xlm > policy.daily_cap_xlm:
        reasons.append(
            f"daily cap exceeded: spent {spent_today_xlm} + "
            f"{request.amount_xlm} > {policy.daily_cap_xlm} XLM"
        )
    if policy.allowlist and request.destination not in policy.allowlist:
        reasons.append("destination is not on the owner allowlist")
    if policy.require_invoice and not request.invoice_id:
        reasons.append("invoice_id is required")
    if request.invoice_id and request.invoice_hash in paid_invoice_hashes:
        reasons.append("invoice already paid (duplicate blocked)")
    return Decision(approved=not reasons, reasons=reasons)
