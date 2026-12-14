"""End-to-end demo on Stellar testnet.

Creates an agent wallet + a payee via Friendbot, then runs four requests
through the policy engine. Only the approved one is signed and submitted;
its transaction memo carries the invoice hash, so anyone can verify on
Horizon that this exact invoice was paid exactly once.

Writes receipts.json and dashboard.html next to this file.
"""
from __future__ import annotations

import html
import json
from pathlib import Path

from orbitguard.policy import PaymentRequest, Policy, evaluate
from orbitguard.stellar_client import create_funded_account, fetch_tx, pay

HERE = Path(__file__).parent


def main() -> None:
    agent = create_funded_account()
    payee = create_funded_account()
    stranger = create_funded_account()
    print(f"agent wallet : {agent.public_key}")
    print(f"payee        : {payee.public_key}")

    policy = Policy(per_tx_cap_xlm=25, daily_cap_xlm=100, allowlist={payee.public_key})
    requests = [
        PaymentRequest(payee.public_key, 12.5, "inv-2026-001", "API credits for December"),
        PaymentRequest(payee.public_key, 80.0, "inv-2026-002", "over the per-tx cap"),
        PaymentRequest(stranger.public_key, 5.0, "inv-2026-003", "not allowlisted"),
        PaymentRequest(payee.public_key, 12.5, "inv-2026-001", "duplicate of first invoice"),
    ]

    spent = 0.0
    paid_hashes: set[str] = set()
    receipts = []
    for req in requests:
        decision = evaluate(policy, req, spent, paid_hashes)
        row = {
            "invoice_id": req.invoice_id,
            "purpose": req.purpose,
            "destination": req.destination,
            "amount_xlm": req.amount_xlm,
            "approved": decision.approved,
            "reasons": decision.reasons,
            "tx_hash": None,
        }
        if decision.approved:
            tx_hash = pay(agent, req.destination, req.amount_xlm, req.invoice_hash)
            onchain = fetch_tx(tx_hash)
            row["tx_hash"] = tx_hash
            row["ledger"] = onchain.get("ledger")
            row["memo_type"] = onchain.get("memo_type")
            spent += req.amount_xlm
            paid_hashes.add(req.invoice_hash)
            print(f"APPROVED {req.invoice_id}: {req.amount_xlm} XLM tx={tx_hash}")
        else:
            print(f"DENIED   {req.invoice_id}: {'; '.join(decision.reasons)}")
        receipts.append(row)

    out = {
        "network": "stellar-testnet",
        "agent_wallet": agent.public_key,
        "payee": payee.public_key,
        "policy": {
            "per_tx_cap_xlm": policy.per_tx_cap_xlm,
            "daily_cap_xlm": policy.daily_cap_xlm,
            "allowlist": sorted(policy.allowlist),
        },
        "receipts": receipts,
    }
    (HERE / "receipts.json").write_text(json.dumps(out, indent=2))
    (HERE / "dashboard.html").write_text(render_dashboard(out))
    print("wrote receipts.json and dashboard.html")


def render_dashboard(data: dict) -> str:
    rows = []
    for r in data["receipts"]:
        status = "APPROVED" if r["approved"] else "DENIED"
        tx = (
            f'<a href="https://stellar.expert/explorer/testnet/tx/{r["tx_hash"]}">'
            f'{r["tx_hash"][:16]}…</a>'
            if r["tx_hash"]
            else "—"
        )
        rows.append(
            "<tr>"
            f"<td>{html.escape(r['invoice_id'])}</td>"
            f"<td>{r['amount_xlm']} XLM</td>"
            f"<td>{status}</td>"
            f"<td>{html.escape('; '.join(r['reasons']) or 'within policy')}</td>"
            f"<td>{tx}</td></tr>"
        )
    return f"""<!doctype html><meta charset="utf-8">
<title>OrbitGuard receipts</title>
<style>body{{font-family:system-ui;margin:2rem;background:#0b1020;color:#e8ecf8}}
table{{border-collapse:collapse}}td,th{{border:1px solid #334;padding:.5rem .8rem}}
a{{color:#8fd0ff}}</style>
<h1>OrbitGuard — agent payment receipts (Stellar testnet)</h1>
<p>Agent wallet: <code>{data['agent_wallet']}</code></p>
<p>Policy: per-tx cap {data['policy']['per_tx_cap_xlm']} XLM ·
daily cap {data['policy']['daily_cap_xlm']} XLM · allowlist only ·
invoice hash in tx memo · duplicates blocked</p>
<table><tr><th>Invoice</th><th>Amount</th><th>Decision</th><th>Reason</th><th>Tx</th></tr>
{''.join(rows)}</table>
"""


if __name__ == "__main__":
    main()
