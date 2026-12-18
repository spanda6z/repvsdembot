from html import escape

from aiogram import Router
from aiogram.filters import BaseFilter
from aiogram.types import Message

from app.config import settings
from app.storage import get_filter

router = Router()

BUILT_IN_RESPONSES = {
    "website": lambda: f"🌐 Official REP vs DEM website:\n{escape(settings.website_url)}",
    "rep ca": lambda: f"🔴 REP contract address:\n<code>{escape(settings.rep_mint)}</code>",
    "rep contract": lambda: f"🔴 REP contract address:\n<code>{escape(settings.rep_mint)}</code>",
    "dem ca": lambda: f"🔵 DEM contract address:\n<code>{escape(settings.dem_mint)}</code>",
    "dem contract": lambda: f"🔵 DEM contract address:\n<code>{escape(settings.dem_mint)}</code>",
    "telegram": lambda: f"💬 Official Telegram community:\n{escape(settings.telegram_url)}",
    "twitter": lambda: f"𝕏 Official account:\n{escape(settings.x_url)}",
    "x": lambda: f"𝕏 Official account:\n{escape(settings.x_url)}",
    "competition": lambda: "🏆 Competition information will be posted by the official admins. Please check the pinned announcements.",
}


class KeywordFilter(BaseFilter):
    async def __call__(self, message: Message) -> bool:
        if message.chat.id != settings.group_id:
            return False
        text = (message.text or "").strip().casefold()
        return bool(text) and (text in BUILT_IN_RESPONSES or get_filter(text) is not None)


@router.message(KeywordFilter())
async def keyword_reply(message: Message) -> None:
    text = (message.text or "").strip().casefold()
    built_in = BUILT_IN_RESPONSES.get(text)
    custom = None if built_in else get_filter(text)
    response = built_in() if built_in else escape(custom or "")
    if response:
        await message.reply(response, disable_web_page_preview=True)
