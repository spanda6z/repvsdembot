from datetime import datetime, timedelta, timezone
from html import escape

from aiogram import Bot, Router
from aiogram.filters import Command
from aiogram.types import ChatPermissions, Message

from app.config import settings
from app.moderation import is_admin
from app.storage import add_filter, list_filters, remove_filter

router = Router()
_warning_counts: dict[tuple[int, int], int] = {}


def authorized(message: Message) -> bool:
    return (
        message.chat.id == settings.group_id
        and message.from_user is not None
        and is_admin(message.from_user.id)
    )


@router.message(Command("id"))
async def show_chat_id(message: Message) -> None:
    if authorized(message):
        await message.answer(f"Chat ID: <code>{message.chat.id}</code>\nYour user ID: <code>{message.from_user.id}</code>")


@router.message(Command("warn"))
async def warn_member(message: Message, bot: Bot) -> None:
    if not authorized(message):
        return
    target = message.reply_to_message.from_user if message.reply_to_message else None
    if not target:
        await message.reply("Reply to a member's message with /warn.")
        return
    key = (message.chat.id, target.id)
    _warning_counts[key] = _warning_counts.get(key, 0) + 1
    count = _warning_counts[key]
    if count >= 3:
        await bot.restrict_chat_member(
            chat_id=message.chat.id,
            user_id=target.id,
            permissions=ChatPermissions(can_send_messages=False),
            until_date=datetime.now(timezone.utc) + timedelta(minutes=10),
        )
        _warning_counts[key] = 0
        await message.reply(f"⛔ {target.mention_html()} received 3 warnings and was muted for 10 minutes.")
        return
    await message.reply(f"⚠️ Warning {count}/3 issued to {target.mention_html()}.")


@router.message(Command("mute"))
async def mute_member(message: Message, bot: Bot) -> None:
    if not authorized(message):
        return
    target = message.reply_to_message.from_user if message.reply_to_message else None
    if not target:
        await message.reply("Reply to a member's message with /mute [minutes].")
        return
    parts = (message.text or "").split()
    minutes = int(parts[1]) if len(parts) > 1 and parts[1].isdigit() else 10
    if not 1 <= minutes <= 10080:
        await message.reply("Choose a mute duration from 1 to 10080 minutes.")
        return
    await bot.restrict_chat_member(
        chat_id=message.chat.id,
        user_id=target.id,
        permissions=ChatPermissions(can_send_messages=False),
        until_date=datetime.now(timezone.utc) + timedelta(minutes=minutes),
    )
    await message.reply(f"🔇 {target.mention_html()} muted for {minutes} minutes.")


@router.message(Command("unmute"))
async def unmute_member(message: Message, bot: Bot) -> None:
    if not authorized(message):
        return
    target = message.reply_to_message.from_user if message.reply_to_message else None
    if not target:
        await message.reply("Reply to a member's message with /unmute.")
        return
    await bot.restrict_chat_member(
        chat_id=message.chat.id,
        user_id=target.id,
        permissions=ChatPermissions(
            can_send_messages=True,
            can_send_audios=True,
            can_send_documents=True,
            can_send_photos=True,
            can_send_videos=True,
            can_send_video_notes=True,
            can_send_voice_notes=True,
            can_send_polls=True,
            can_send_other_messages=True,
            can_add_web_page_previews=True,
        ),
    )
    _warning_counts.pop((message.chat.id, target.id), None)
    await message.reply(f"🔊 {target.mention_html()} can send messages again.")


@router.message(Command("ban"))
async def ban_member(message: Message, bot: Bot) -> None:
    if not authorized(message):
        return
    target = message.reply_to_message.from_user if message.reply_to_message else None
    if not target:
        await message.reply("Reply to a member's message with /ban.")
        return
    await bot.ban_chat_member(message.chat.id, target.id)
    await message.reply(f"🚫 {target.mention_html()} banned.")


@router.message(Command("unban"))
async def unban_member(message: Message, bot: Bot) -> None:
    if not authorized(message):
        return
    parts = (message.text or "").split()
    if len(parts) != 2 or not parts[1].lstrip("-").isdigit():
        await message.reply("Usage: /unban USER_ID")
        return
    await bot.unban_chat_member(message.chat.id, int(parts[1]), only_if_banned=True)
    await message.reply("✅ Member unbanned.")


@router.message(Command("filter_add"))
async def add_keyword_filter(message: Message) -> None:
    if not authorized(message):
        return
    raw = (message.text or "").partition(" ")[2]
    keyword, separator, response = raw.partition("|")
    if not separator or not keyword.strip() or not response.strip():
        await message.reply("Usage: /filter_add keyword | response")
        return
    if len(keyword.strip()) > 48 or len(response.strip()) > 1000:
        await message.reply("Keyword limit: 48 characters. Reply limit: 1000 characters.")
        return
    add_filter(keyword, response)
    await message.reply(f"✅ Saved keyword filter for <code>{escape(keyword.strip())}</code>.")


@router.message(Command("filter_remove"))
async def delete_keyword_filter(message: Message) -> None:
    if not authorized(message):
        return
    keyword = (message.text or "").partition(" ")[2].strip()
    if not keyword:
        await message.reply("Usage: /filter_remove keyword")
        return
    if remove_filter(keyword):
        await message.reply(f"🗑 Removed filter for <code>{escape(keyword)}</code>.")
    else:
        await message.reply("No saved filter found for that keyword.")


@router.message(Command("filter_list"))
async def show_keyword_filters(message: Message) -> None:
    if not authorized(message):
        return
    filters = list_filters()
    if not filters:
        await message.reply("No custom keyword filters saved yet.")
        return
    lines = [f"• <code>{escape(keyword)}</code> → {escape(response[:120])}" for keyword, response in filters]
    await message.reply("<b>Saved keyword filters</b>\n" + "\n".join(lines))
