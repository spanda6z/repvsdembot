import asyncio
import random

from aiogram import Bot, F, Router
from aiogram.types import CallbackQuery, ChatMemberUpdated, InlineKeyboardButton, InlineKeyboardMarkup, Message
from aiogram.utils.keyboard import InlineKeyboardBuilder

from app.config import settings

router = Router()
_pending: dict[tuple[int, int], int] = {}


def verification_keyboard(answer: int) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    choices = list({answer, answer + random.randint(1, 3), max(0, answer - random.randint(1, 3))})
    random.shuffle(choices)
    for choice in choices:
        builder.button(text=str(choice), callback_data=f"verify_math:{choice}")
    builder.button(text="I agree to the group rules", callback_data="verify_rules")
    builder.adjust(3, 1)
    return builder.as_markup()


@router.message(F.new_chat_members)
async def on_new_members(message: Message, bot: Bot) -> None:
    # Remove Telegram's automatic join notification to keep the chat clean.
    try:
        await message.delete()
    except Exception:
        pass

    for member in message.new_chat_members or []:
        if member.is_bot:
            continue
        a, b = random.randint(2, 9), random.randint(2, 9)
        answer = a + b
        key = (message.chat.id, member.id)
        _pending[key] = answer

        try:
            await bot.restrict_chat_member(
                chat_id=message.chat.id,
                user_id=member.id,
                permissions={"can_send_messages": False, "can_send_photos": False, "can_send_videos": False},
            )
            prompt = await message.answer(
                f"Welcome, {member.mention_html()}! 👋\n\n"
                f"Step 1 of 2: Solve {a} + {b}.\n"
                "Step 2 of 2: After the correct answer, accept the group rules.",
                reply_markup=verification_keyboard(answer),
            )
            asyncio.create_task(_expire_verification(bot, key, prompt.message_id))
        except Exception:
            _pending.pop(key, None)


@router.callback_query(F.data.startswith("verify_math:"))
async def verify_math(callback: CallbackQuery) -> None:
    if not callback.message or not callback.from_user:
        return
    key = (callback.message.chat.id, callback.from_user.id)
    expected = _pending.get(key)
    if expected is None:
        await callback.answer("This verification has expired.", show_alert=True)
        return
    try:
        selected = int((callback.data or "").split(":", 1)[1])
    except ValueError:
        await callback.answer("Invalid answer.", show_alert=True)
        return
    if selected != expected:
        await callback.answer("Incorrect answer. Try again.", show_alert=True)
        return
    await callback.message.edit_text(
        "Step 1 complete. Now accept the group rules to finish verification.",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=[[
            InlineKeyboardButton(text="I agree to the group rules", callback_data="verify_rules")
        ]]),
    )
    await callback.answer("Correct!")


@router.callback_query(F.data == "verify_rules")
async def verify_rules(callback: CallbackQuery, bot: Bot) -> None:
    if not callback.message or not callback.from_user:
        return
    key = (callback.message.chat.id, callback.from_user.id)
    if key not in _pending:
        await callback.answer("Complete the math check first.", show_alert=True)
        return
    try:
        await bot.restrict_chat_member(
            chat_id=key[0],
            user_id=key[1],
            permissions={
                "can_send_messages": True,
                "can_send_audios": True,
                "can_send_documents": True,
                "can_send_photos": True,
                "can_send_videos": True,
                "can_send_video_notes": True,
                "can_send_voice_notes": True,
                "can_send_polls": True,
                "can_send_other_messages": True,
                "can_add_web_page_previews": True,
            },
        )
        _pending.pop(key, None)
        await callback.message.edit_text("✅ Verification complete. Welcome to REP vs DEM!")
        await callback.answer("You're verified!")
    except Exception:
        await callback.answer("Verification could not be completed. Please contact an admin.", show_alert=True)


async def _expire_verification(bot: Bot, key: tuple[int, int], message_id: int) -> None:
    await asyncio.sleep(settings.verification_timeout_seconds)
    if key not in _pending:
        return
    _pending.pop(key, None)
    try:
        await bot.ban_chat_member(chat_id=key[0], user_id=key[1])
        await bot.delete_message(chat_id=key[0], message_id=message_id)
    except Exception:
        pass


@router.message(F.left_chat_member)
async def on_member_left(message: Message) -> None:
    try:
        await message.delete()
    except Exception:
        pass
