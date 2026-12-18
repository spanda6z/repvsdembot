from aiogram import F, Router
from aiogram.types import Message

from app.config import settings
from app.storage import get_filter

router = Router()


@router.message(F.chat.id == settings.group_id, F.text, ~F.text.startswith("/"))
async def keyword_reply(message: Message) -> None:
    response = get_filter((message.text or "").strip())
    if response:
        await message.reply(response, disable_web_page_preview=True)
