import asyncio
import logging
import random

from aiogram import Bot, F, Router
from aiogram.types import (
    CallbackQuery,
    ChatPermissions,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    Message,
)
from aiogram.utils.keyboard import InlineKeyboardBuilder

from app.config import settings
from app.storage import get_setting

logger = logging.getLogger(__name__)
router = Router()
# key -> {"answer": expected integer, "math_passed": bool}
_pending: dict[tuple[int, int], dict[str, int | bool]] = {}


def math_keyboard(answer: int) -> InlineKeyboardMarkup:
    choices = {answer}
    while len(choices) < 3:
        choices.add(max(0, answer + random.choice([-3, -2, -1, 1, 2, 3])))
    options = list(choices)
    random.shuffle(options)

    builder = InlineKeyboardBuilder()
    for choice in options:
        builder.button(text=str(choice), callback_data=f"verify_math:{choice}")
    builder.adjust(3)
    return builder.as_markup()


async def _remove_unverified_member(bot: Bot, chat_id: int, user_id: int) -> None:
    """Kick a member who did not verify, without permanently banning future re-entry."""
    try:
        await bot.ban_chat_member(chat_id=chat_id, user_id=user_id)
        await bot.unban_chat_member(chat_id=chat_id, user_id=user_id, only_if_banned=True)
    except Exception:
        logger.exception("Could not remove unverified user %s from chat %s", user_id, chat_id)


@router.message(F.new_chat_members)
async def on_new_members(message: Message, bot: Bot) -> None:
    if get_setting("group_verification", "1") != "1":
        return
    # Remove Telegram's automatic join notification to keep the chat clean.
    try:
        await message.delete()
    except Exception:
        logger.debug("Could not delete join service message", exc_info=True)

    for member in message.new_chat_members or []:
        if member.is_bot:
            continue

        a, b = random.randint(2, 9), random.randint(2, 9)
        key = (message.chat.id, member.id)
        _pending[key] = {"answer": a + b, "math_passed": False}

        try:
            await bot.restrict_chat_member(
                chat_id=message.chat.id,
                user_id=member.id,
                permissions=ChatPermissions(
                    can_send_messages=False,
                    can_send_audios=False,
                    can_send_documents=False,
                    can_send_photos=False,
                    can_send_videos=False,
                    can_send_video_notes=False,
                    can_send_voice_notes=False,
                    can_send_polls=False,
                    can_send_other_messages=False,
                    can_add_web_page_previews=False,
                ),
            )
            prompt = await bot.send_message(
                chat_id=message.chat.id,
                text=(
                    f"Welcome, {member.mention_html()}! 👋\n\n"
                    f"Step 1 of 2: Solve {a} + {b}.\n"
                    "After the correct answer, accept the group rules to finish verification."
                ),
                reply_markup=math_keyboard(a + b),
            )
            asyncio.create_task(_expire_verification(bot, key, prompt.message_id))
        except Exception:
            _pending.pop(key, None)
            logger.exception("Could not start verification for user %s", member.id)
            await _remove_unverified_member(bot, message.chat.id, member.id)


@router.callback_query(F.data.startswith("verify_math:"))
async def verify_math(callback: CallbackQuery) -> None:
    if not callback.message or not callback.from_user:
        return
    key = (callback.message.chat.id, callback.from_user.id)
    state = _pending.get(key)
    if state is None:
        await callback.answer("This verification has expired.", show_alert=True)
        return

    try:
        selected = int((callback.data or "").split(":", 1)[1])
    except ValueError:
        await callback.answer("Invalid answer.", show_alert=True)
        return

    if selected != state["answer"]:
        await callback.answer("Incorrect answer. Try again.", show_alert=True)
        return

    state["math_passed"] = True
    await callback.message.edit_text(
        "Step 1 complete. Step 2 of 2: accept the group rules to finish verification.",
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
    state = _pending.get(key)
    if state is None or not state["math_passed"]:
        await callback.answer("Complete the math check first.", show_alert=True)
        return

    try:
        await bot.restrict_chat_member(
            chat_id=key[0],
            user_id=key[1],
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
        _pending.pop(key, None)
        await callback.message.edit_text("✅ Verification complete. Welcome to REP vs DEM!")
        await callback.answer("You're verified!")
    except Exception:
        logger.exception("Could not release verified user %s", callback.from_user.id)
        await callback.answer(
            "Verification could not be completed. Please contact an admin.",
            show_alert=True,
        )


async def _expire_verification(bot: Bot, key: tuple[int, int], message_id: int) -> None:
    await asyncio.sleep(settings.verification_timeout_seconds)
    if key not in _pending:
        return
    _pending.pop(key, None)
    await _remove_unverified_member(bot, key[0], key[1])
    try:
        await bot.delete_message(chat_id=key[0], message_id=message_id)
    except Exception:
        pass


@router.message(F.left_chat_member)
async def on_member_left(message: Message) -> None:
    try:
        await message.delete()
    except Exception:
        logger.debug("Could not delete leave service message", exc_info=True)
