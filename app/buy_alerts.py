"""Formatting and delivery for verified REP/DEM swap buy events."""
from dataclasses import dataclass
from html import escape
from pathlib import Path
from urllib.parse import urlparse

from aiogram import Bot
from aiogram.types import FSInputFile

from app.storage import get_setting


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
    mode = get_setting("alert_emoji", "both")
    emoji = ""
    if mode == "both":
        emoji = "🔴" if symbol == "REP" else "🔵"
    elif mode == symbol.lower():
        emoji = "🔴" if symbol == "REP" else "🔵"
    prefix = f"{emoji} " if emoji else ""
    return (
        f"{prefix}<b>{symbol} BUY</b>\n"
        f"Amount: <code>{escape(event.token_amount)}</code>\n"
        f"Buyer: <code>{escape(event.buyer)}</code>\n"
        f'<a href="{escape(event.solscan_url, quote=True)}">View transaction</a>'
    )


async def publish_buy_alert(bot: Bot, group_id: int, event: BuyEvent) -> None:
    caption = format_buy_alert(event)
    banner = Path(__file__).resolve().parent.parent / "assets" / "buy-alert-banner.png"
    if get_setting("alert_image", "1") == "1" and banner.is_file():
        await bot.send_photo(chat_id=group_id, photo=FSInputFile(banner), caption=caption, parse_mode="HTML")
    else:
        await bot.send_message(chat_id=group_id, text=caption, parse_mode="HTML", disable_web_page_preview=True)
