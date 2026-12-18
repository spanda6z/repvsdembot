from aiogram import F, Router
from aiogram.types import Message

from app.config import settings

router = Router()


@router.message(F.chat.type == "private", F.text == "/start")
async def private_start(message: Message) -> None:
    await message.answer(
        "👋 Welcome to REP vs DEM!\n\n"
        "I can help you find the official project links and token contracts.\n\n"
        "Commands:\n"
        "/help — show this help\n"
        "/rep — REP contract address\n"
        "/dem — DEM contract address\n"
        "/website — official website\n"
        "/community — Telegram community"
    )


@router.message(F.chat.type == "private", F.text == "/help")
async def private_help(message: Message) -> None:
    await private_start(message)


@router.message(F.chat.type == "private", F.text == "/rep")
async def private_rep(message: Message) -> None:
    await message.answer(f"🔴 REP contract:\n<code>{settings.rep_mint}</code>")


@router.message(F.chat.type == "private", F.text == "/dem")
async def private_dem(message: Message) -> None:
    await message.answer(f"🔵 DEM contract:\n<code>{settings.dem_mint}</code>")


@router.message(F.chat.type == "private", F.text == "/website")
async def private_website(message: Message) -> None:
    await message.answer(f"🌐 Official website:\n{settings.website_url}")


@router.message(F.chat.type == "private", F.text == "/community")
async def private_community(message: Message) -> None:
    await message.answer(f"💬 Telegram community:\n{settings.telegram_url}")
