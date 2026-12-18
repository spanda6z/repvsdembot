import asyncio
import logging

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode

from app.admin import router as admin_router
from app.alchemy_listener import AlchemyBuyListener
from app.config import settings
from app.filters import router as filters_router
from app.joins import router as joins_router
from app.moderation import router as moderation_router
from app.private import router as private_router
from app.settings_commands import router as settings_router


async def main() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
    )
    if not settings.admin_ids:
        raise RuntimeError("Set ADMIN_IDS to one or more Telegram numeric user IDs before starting.")

    bot = Bot(
        token=settings.bot_token,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML),
    )
    dp = Dispatcher()
    listener_task = None
    if settings.alchemy_rpc_url:
        listener_task = asyncio.create_task(AlchemyBuyListener(bot, settings.group_id).run())
        logging.info("Alchemy REP/DEM buy listener enabled")
    else:
        logging.warning("ALCHEMY_RPC_URL is not set; live buy alerts are disabled.")

    dp.include_router(admin_router)
    dp.include_router(joins_router)
    dp.include_router(filters_router)
    dp.include_router(private_router)
    dp.include_router(settings_router)
    dp.include_router(moderation_router)

    try:
        await bot.delete_webhook(drop_pending_updates=False)
        me = await bot.get_me()
        logging.info("Starting REP vs DEM bot as @%s", me.username)
        await dp.start_polling(
            bot,
            allowed_updates=["message", "callback_query"],
            close_bot_session=False,
        )
    finally:
        if listener_task:
            listener_task.cancel()
            try:
                await listener_task
            except asyncio.CancelledError:
                pass
        await bot.session.close()


if __name__ == "__main__":
    asyncio.run(main())
