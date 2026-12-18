import asyncio
import re
import time
from collections import defaultdict, deque
from urllib.parse import urlparse

from aiogram import Bot, Router
from aiogram.types import ChatPermissions, Message

from app.config import settings
from app.storage import get_setting

router = Router()
_recent: dict[tuple[int, int], deque[float]] = defaultdict(deque)
_url_pattern = re.compile(r"(?:https?://|www\.)[^\s<>()]+", re.IGNORECASE)
_allowed_domains = {
    "rep-vs-dem-meme-showdown-website.vercel.app",
    "t.me",
    "x.com",
    "twitter.com",
    "solscan.io",
}
_scam_terms = (
    "seed phrase",
    "claim your airdrop",
    "connect wallet to claim",
    "wallet drainer",
    "send crypto to receive",
)


def is_admin(user_id: int) -> bool:
    return user_id in settings.admin_ids


def contains_untrusted_link(text: str) -> bool:
    for candidate in _url_pattern.findall(text):
        parsed = urlparse(candidate if "://" in candidate else f"https://{candidate}")
        host = (parsed.hostname or "").casefold().rstrip(".")
        if not host or not any(host == domain or host.endswith("." + domain) for domain in _allowed_domains):
            return True
    return False


@router.message()
async def moderate_messages(message: Message, bot: Bot) -> None:
    if message.chat.id != settings.group_id or not message.from_user:
        return
    if message.from_user.is_bot or is_admin(message.from_user.id):
        return
    if get_setting("group_moderation", "1") != "1":
        return

    now = time.monotonic()
    key = (message.chat.id, message.from_user.id)
    queue = _recent[key]
    while queue and now - queue[0] > settings.spam_window_seconds:
        queue.popleft()
    queue.append(now)

    text = (message.text or message.caption or "").casefold()
    spam_detected = len(queue) > settings.max_messages_per_window
    scam_detected = any(term in text for term in _scam_terms) or contains_untrusted_link(text)
    if not (spam_detected or scam_detected):
        return

    try:
        await message.delete()
        await bot.restrict_chat_member(
            chat_id=message.chat.id,
            user_id=message.from_user.id,
            permissions=ChatPermissions(can_send_messages=False),
            until_date=int(time.time()) + settings.spam_mute_seconds,
        )
        notice = await bot.send_message(
            message.chat.id,
            f"⚠️ {message.from_user.mention_html()} was temporarily muted for suspected spam or an unsafe link.",
        )
        asyncio.create_task(_delete_later(bot, message.chat.id, notice.message_id, 15))
    except Exception:
        return


async def _delete_later(bot: Bot, chat_id: int, message_id: int, delay: int) -> None:
    await asyncio.sleep(delay)
    try:
        await bot.delete_message(chat_id, message_id)
    except Exception:
        pass
