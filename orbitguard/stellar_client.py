"""Thin Stellar testnet client: fund via Friendbot, pay with invoice memo."""
from __future__ import annotations

import requests
from stellar_sdk import Asset, HashMemo, Keypair, Network, Server, TransactionBuilder

HORIZON = "https://horizon-testnet.stellar.org"
FRIENDBOT = "https://friendbot.stellar.org"


def create_funded_account() -> Keypair:
    kp = Keypair.random()
    resp = requests.get(FRIENDBOT, params={"addr": kp.public_key}, timeout=30)
    resp.raise_for_status()
    return kp


def pay(source: Keypair, destination: str, amount_xlm: float, memo_hash_hex: str) -> str:
    """Submit a native XLM payment; memo carries the invoice hash (32 bytes)."""
    server = Server(HORIZON)
    account = server.load_account(source.public_key)
    tx = (
        TransactionBuilder(
            source_account=account,
            network_passphrase=Network.TESTNET_NETWORK_PASSPHRASE,
            base_fee=100,
        )
        .append_payment_op(destination, Asset.native(), f"{amount_xlm:.7f}")
        .add_memo(HashMemo(bytes.fromhex(memo_hash_hex)))
        .set_timeout(300)
        .build()
    )
    tx.sign(source)
    result = server.submit_transaction(tx)
    return result["hash"]


def fetch_tx(tx_hash: str) -> dict:
    resp = requests.get(f"{HORIZON}/transactions/{tx_hash}", timeout=30)
    resp.raise_for_status()
    return resp.json()
