from datetime import timedelta

from aiogram import Bot, Router
from aiogram.filters import Command
from aiogram.types import Message

from app.config import settings
from app.moderation import is_admin

router = Router()


@router.message(Command("id"))
async def show_chat_id(message: Message) -> None:
    if message.from_user and is_admin(message.from_user.id):
        await message.answer(f"Chat ID: {message.chat.id}\nYour user ID: {message.from_user.id}")


@router.message(Command("warn"))
async def warn_member(message: Message) -> None:
    if not message.from_user or not is_admin(message.from_user.id):
        return
    if not message.reply_to_message or not message.reply_to_message.from_user:
        await message.reply("Reply to a member's message with /warn.")
        return
    await message.reply(f"⚠️ Warning issued to {message.reply_to_message.from_user.mention_html()}.")


@router.message(Command("mute"))
async def mute_member(message: Message, bot: Bot) -> None:
    if not message.from_user or not is_admin(message.from_user.id):
        return
    if not message.reply_to_message or not message.reply_to_message.from_user:
        await message.reply("Reply to a member's message with /mute [minutes].")
        return
    parts = (message.text or "").split()
    minutes = int(parts[1]) if len(parts) > 1 and parts[1].isdigit() else 10
    await bot.restrict_chat_member(
        chat_id=message.chat.id,
        user_id=message.reply_to_message.from_user.id,
        permissions={"can_send_messages": False},
        until_date=timedelta(minutes=minutes),
    )
    await message.reply(f"🔇 Muted for {minutes} minutes.")


@router.message(Command("ban"))
async def ban_member(message: Message, bot: Bot) -> None:
    if not message.from_user or not is_admin(message.from_user.id):
        return
    if not message.reply_to_message or not message.reply_to_message.from_user:
        await message.reply("Reply to a member's message with /ban.")
        return
    await bot.ban_chat_member(message.chat.id, message.reply_to_message.from_user.id)
    await message.reply("🚫 Member banned.")


@router.message(Command("unban"))
async def unban_member(message: Message, bot: Bot) -> None:
    if not message.from_user or not is_admin(message.from_user.id):
        return
    parts = (message.text or "").split()
    if len(parts) < 2 or not parts[1].lstrip("-").isdigit():
        await message.reply("Usage: /unban USER_ID")
        return
    await bot.unban_chat_member(message.chat.id, int(parts[1]), only_if_banned=True)
    await message.reply("✅ Member unbanned.")
