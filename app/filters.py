from aiogram import Router
from aiogram.types import Message

from app.config import settings
from app.storage import get_filter

router = Router()


@router.message()
async def keyword_reply(message: Message) -> None:
    if message.chat.id != settings.group_id or not message.text or message.text.startswith("/"):
        return
    response = get_filter(message.text.strip())
    if response:
        await message.reply(response, disable_web_page_preview=True)
