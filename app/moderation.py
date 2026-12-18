import re
import time
from collections import defaultdict, deque

from aiogram import Bot, Router
from aiogram.enums import ChatMemberStatus
from aiogram.types import ChatMemberUpdated, Message

from app.config import settings

router = Router()
_recent: dict[int, deque[float]] = defaultdict(deque)
_url_pattern = re.compile(r"(https?://|www\.)", re.IGNORECASE)
_scam_terms = ("seed phrase", "claim your airdrop", "connect wallet", "wallet drainer")


def is_admin(user_id: int) -> bool:
    return user_id in settings.admin_ids


@router.message()
async def moderate_messages(message: Message, bot: Bot) -> None:
    if not message.from_user or message.chat.id != settings.group_id:
        return
    if is_admin(message.from_user.id):
        return

    now = time.monotonic()
    queue = _recent[message.from_user.id]
    while queue and now - queue[0] > settings.spam_window_seconds:
        queue.popleft()
    queue.append(now)

    text = (message.text or message.caption or "").lower()
    if len(queue) > settings.max_messages_per_window or any(term in text for term in _scam_terms):
        try:
            await message.delete()
            await bot.restrict_chat_member(
                chat_id=message.chat.id,
                user_id=message.from_user.id,
                permissions={"can_send_messages": False},
            )
        except Exception:
            # Missing Telegram admin permissions should not crash polling.
            return


@router.message()
async def reserved_for_future_mod_commands(message: Message) -> None:
    # Admin moderation commands are registered in the command handlers.
    return


@router.chat_member()
async def delete_membership_service_messages(event: ChatMemberUpdated, bot: Bot) -> None:
    # Telegram service messages are handled by the new/left-member handlers in joins.py.
    return
