# OrbitGuard

**A spending-policy guardrail for AI agents that pay on Stellar.**

Give an agent a wallet and it will eventually pay the wrong invoice, pay
twice, or pay ten times too much. OrbitGuard sits between the agent and
the Stellar network: every payment request is checked against the owner's
policy *before* anything is signed, and approved payments carry the
invoice hash in the transaction memo, so the payment is auditable and
provably non-duplicated.

## What it enforces

- **Per-transaction cap** — no single payment above the owner's limit
- **Daily cap** — cumulative spend per day is bounded
- **Allowlist** — only owner-approved destinations can be paid
- **Invoice required** — no invoice ID, no payment
- **Duplicate blocking** — the same invoice can never be paid twice;
  the invoice hash travels in the on-chain memo for verification

Denied requests never reach the network. Approved ones are real Stellar
payments (testnet in the demo, mainnet is a config change).

## Who it's for

Anyone letting an AI agent spend money: API credits, data feeds, compute,
freelancer invoices. The owner sets the guardrails once; the agent pays
freely inside them; every payment leaves an on-chain receipt tied to an
invoice.

## Run it

```bash
pip install -r requirements.txt
python3 -m unittest discover -s tests   # policy engine tests
python3 demo.py                          # end-to-end on Stellar testnet
```

`demo.py` creates an agent wallet and a payee via Friendbot, runs four
requests through the policy (one approved, three denied for different
reasons), submits the approved payment to Stellar testnet, and writes
`receipts.json` + `dashboard.html` with the transaction hash.

## Honest scope

- Demo runs on **testnet** with Friendbot-funded accounts; no real funds.
- Policy state (spent-today, paid invoices) is in-memory in the demo;
  production would persist it and/or move enforcement into a Soroban
  smart account.
- The agent's secret key lives in process memory in the demo; a real
  deployment should use a signer service / smart-account delegation.

## Verified on testnet

Demo run 2026-12-14: approved payment of 12.5 XLM with invoice-hash memo
landed on Stellar testnet, ledger 6243868 —
tx `68af5068ed60a11b0c5648c9bf7ef98693c01948d62f733f7d57ec09649ef7e1`
(https://stellar.expert/explorer/testnet/tx/68af5068ed60a11b0c5648c9bf7ef98693c01948d62f733f7d57ec09649ef7e1).
The three denied requests (over cap / not allowlisted / duplicate
invoice) produced no transactions. Full record in `receipts.json`.

## Layout

- `orbitguard/policy.py` — pure policy engine (no network, fully tested)
- `orbitguard/stellar_client.py` — Friendbot funding + payment submission
- `demo.py` — end-to-end scenario + receipt dashboard
- `tests/test_policy.py` — policy unit tests
