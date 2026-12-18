"""Formatting and delivery for verified Solana REP/DEM swap buy events.

A transaction decoder/indexer must create BuyEvent only after confirming a successful
swap that acquired one of the configured REP/DEM mints. SPL transfers are not buys.
"""
from dataclasses import dataclass
from html import escape
from pathlib import Path
from urllib.parse import urlparse

from aiogram import Bot
from aiogram.types import FSInputFile


@dataclass(frozen=True)
class BuyEvent:
    token_symbol: str
    buyer: str
    token_amount: str
    signature: str
    solscan_url: str


def format_buy_alert(event: BuyEvent) -> str:
    symbol = event.token_symbol.upper()
    if symbol not in {"REP", "DEM"}:
        raise ValueError("Only REP and DEM buy events are supported.")
    if not event.buyer or not event.token_amount or not event.signature:
        raise ValueError("Buyer, amount, and transaction signature are required.")

    parsed = urlparse(event.solscan_url)
    if parsed.scheme != "https" or parsed.netloc not in {"solscan.io", "www.solscan.io"}:
        raise ValueError("Transaction link must be an HTTPS Solscan URL.")
    if parsed.path.rstrip("/") != f"/tx/{event.signature}":
        raise ValueError("Solscan transaction URL must match the supplied signature.")

    color = "🔴" if symbol == "REP" else "🔵"
    return (
        f"{color} <b>{symbol} BUY</b>\\n"
        f"Amount: <code>{escape(event.token_amount)}</code>\\n"
        f"Buyer: <code>{escape(event.buyer)}</code>\\n"
        f'<a href="{escape(event.solscan_url, quote=True)}">View transaction</a>'
    )


async def publish_buy_alert(bot: Bot, group_id: int, event: BuyEvent) -> None:
    """Send every verified REP/DEM buy with the configured banner image."""
    banner_path = Path(__file__).resolve().parent.parent / "assets" / "buy-alert-banner.png"
    if not banner_path.is_file():
        raise FileNotFoundError(
            f"Buy-alert banner not found at {banner_path}. Add assets/buy-alert-banner.png to the deployment."
        )

    await bot.send_photo(
        chat_id=group_id,
        photo=FSInputFile(banner_path),
        caption=format_buy_alert(event),
        parse_mode="HTML",
    )
