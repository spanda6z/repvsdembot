"""Poll Alchemy Solana transaction history and publish verified REP/DEM swap buys.

This is a conservative first-pass decoder: it requires a successful transaction,
a positive token balance delta, and swap/buy instruction evidence in program logs.
It intentionally ignores plain SPL transfers.
"""
import asyncio
import logging
from decimal import Decimal
from typing import Any

import aiohttp
from aiogram import Bot

from app.buy_alerts import BuyEvent, publish_buy_alert
from app.config import settings
from app.storage import (
    alchemy_is_initialized,
    alchemy_mark_initialized,
    alchemy_signature_seen,
    alchemy_mark_signature,
)

log = logging.getLogger(__name__)

SWAP_LOG_MARKERS = (
    "instruction: swap",
    "instruction: buy",
    "instruction: swapv2",
    "instruction: buyexact",
    "instruction: route",
    "instruction: exactin",
)


def _account_owner_deltas(tx: dict[str, Any], mint: str) -> list[tuple[str, Decimal]]:
    meta = tx.get("meta") or {}
    if meta.get("err") is not None:
        return []
    totals: dict[str, Decimal] = {}
    for field, sign in (("preTokenBalances", -1), ("postTokenBalances", 1)):
        for balance in meta.get(field) or []:
            if balance.get("mint") != mint:
                continue
            owner = balance.get("owner")
            if not owner:
                continue
            amount = (balance.get("uiTokenAmount") or {}).get("uiAmountString")
            if amount is None:
                raw = (balance.get("uiTokenAmount") or {}).get("amount", "0")
                decimals = int((balance.get("uiTokenAmount") or {}).get("decimals", 0))
                amount = str(Decimal(raw) / (Decimal(10) ** decimals))
            totals[owner] = totals.get(owner, Decimal(0)) + sign * Decimal(str(amount))
    return [(owner, delta) for owner, delta in totals.items() if delta > 0]


def decode_swap_buy(tx: dict[str, Any], mint_to_symbol: dict[str, str]) -> BuyEvent | None:
    """Return a buy only when swap/buy logs and a positive REP/DEM token delta agree."""
    meta = tx.get("meta") or {}
    if meta.get("err") is not None:
        return None
    logs = " ".join(meta.get("logMessages") or []).casefold()
    if not any(marker in logs for marker in SWAP_LOG_MARKERS):
        return None

    signature = tx.get("signature")
    if not signature:
        signatures = ((tx.get("transaction") or {}).get("signatures") or [])
        signature = signatures[0] if signatures else None
    if not signature:
        return None

    candidates: list[tuple[str, str, Decimal]] = []
    for mint, symbol in mint_to_symbol.items():
        for owner, delta in _account_owner_deltas(tx, mint):
            candidates.append((owner, symbol, delta))
    if not candidates:
        return None
    buyer, symbol, amount = max(candidates, key=lambda item: item[2])
    amount_text = f"{amount:,.6f}".rstrip("0").rstrip(".")
    return BuyEvent(
        token_symbol=symbol,
        buyer=buyer,
        token_amount=amount_text,
        signature=signature,
        solscan_url=f"https://solscan.io/tx/{signature}",
    )


class AlchemyBuyListener:
    def __init__(self, bot: Bot, group_id: int) -> None:
        self.bot = bot
        self.group_id = group_id
        self.endpoint = settings.alchemy_rpc_url
        self.mints = {
            settings.rep_mint: "REP",
            settings.dem_mint: "DEM",
        }
        self._request_id = 0

    async def _transactions(self, session: aiohttp.ClientSession, mint: str) -> list[dict[str, Any]]:
        self._request_id += 1
        payload = {
            "jsonrpc": "2.0",
            "id": self._request_id,
            "method": "getTransactionsForAddress",
            "params": [
                mint,
                {
                    "transactionDetails": "full",
                    "sortOrder": "desc",
                    "limit": 100,
                    "encoding": "jsonParsed",
                    "maxSupportedTransactionVersion": 1,
                    "filters": {"status": "succeeded"},
                },
            ],
        }
        async with session.post(self.endpoint, json=payload) as response:
            response.raise_for_status()
            body = await response.json()
        if body.get("error"):
            raise RuntimeError(f"Alchemy RPC error: {body['error']}")
        result = body.get("result") or {}
        return result.get("data") or []

    async def run(self) -> None:
        timeout = aiohttp.ClientTimeout(total=25)
        async with aiohttp.ClientSession(timeout=timeout) as session:
            while True:
                try:
                    for mint, symbol in self.mints.items():
                        transactions = await self._transactions(session, mint)
                        if not alchemy_is_initialized(mint):
                            for tx in transactions:
                                signature = tx.get("signature")
                                if signature:
                                    alchemy_mark_signature(signature)
                            alchemy_mark_initialized(mint)
                            log.info("Alchemy listener initialized for %s", symbol)
                            continue

                        for tx in reversed(transactions):
                            signature = tx.get("signature")
                            if not signature or alchemy_signature_seen(signature):
                                continue
                            # Mark before publishing to avoid duplicate posts after a restart.
                            alchemy_mark_signature(signature)
                            event = decode_swap_buy(tx, self.mints)
                            if event:
                                await publish_buy_alert(self.bot, self.group_id, event)
                                log.info("Published %s buy alert: %s", event.token_symbol, signature)
                except asyncio.CancelledError:
                    raise
                except Exception:
                    log.exception("Alchemy buy listener poll failed")
                await asyncio.sleep(settings.alchemy_poll_seconds)
