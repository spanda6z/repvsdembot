from aiogram import Router
from aiogram.filters import BaseFilter
from aiogram.types import Message

from app.config import settings

router = Router()

RESPONSES = {
    "website": lambda: f"🌐 Official REP vs DEM website:\n{settings.website_url}",
    "rep ca": lambda: f"🔴 REP contract address:\n\`{settings.rep_mint}\`",
    "rep contract": lambda: f"🔴 REP contract address:\n\`{settings.rep_mint}\`",
    "dem ca": lambda: f"🔵 DEM contract address:\n\`{settings.dem_mint}\`",
    "dem contract": lambda: f"🔵 DEM contract address:\n\`{settings.dem_mint}\`",
    "telegram": lambda: f"💬 Official Telegram community:\n{settings.telegram_url}",
    "twitter": lambda: f"𝕏 Official account:\n{settings.x_url}",
    "competition": lambda: "🏆 Competition information will be posted by the official admins. Please check the pinned announcements.",
}


class KeywordFilter(BaseFilter):
    async def __call__(self, message: Message) -> bool:
        text = (message.text or "").strip().lower()
        return bool(text) and text in RESPONSES


@router.message(KeywordFilter())
async def keyword_reply(message: Message) -> None:
    text = (message.text or "").strip().lower()
    response = RESPONSES.get(text)
    if response:
        await message.reply(response(), disable_web_page_preview=True)
