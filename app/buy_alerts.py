"""Buy-alert adapter boundary.

Do not treat SPL token transfers as buys. A production adapter must supply parsed,
successful swap events and prove that the transaction acquired REP or DEM in a swap.
"""
from dataclasses import dataclass


@dataclass(frozen=True)
class BuyEvent:
    token_symbol: str
    buyer: str
    token_amount: str
    signature: str
    solscan_url: str


def format_buy_alert(event: BuyEvent) -> str:
    if event.token_symbol not in {"REP", "DEM"}:
        raise ValueError("Only REP and DEM buy events are supported.")
    return (
        f"🟢 <b>{event.token_symbol} BUY DETECTED</b>\n"
        f"Amount: <code>{event.token_amount}</code>\n"
        f"Wallet: <code>{event.buyer}</code>\n"
        f'<a href="{event.solscan_url}">View transaction</a>'
    )
