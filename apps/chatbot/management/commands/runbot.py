import asyncio
import logging

from aiogram import Bot, Dispatcher
from aiogram.fsm.storage.memory import MemoryStorage
from django.conf import settings
from django.core.management.base import BaseCommand

from apps.chatbot.handlers import router

logger = logging.getLogger(__name__)


async def main(token: str) -> None:
    bot = Bot(token=token)
    dp = Dispatcher(storage=MemoryStorage())
    dp.include_router(router)

    logger.info("Бот запущено.")
    await dp.start_polling(bot)


class Command(BaseCommand):
    help = "Запустити Telegram-бота"

    def handle(self, *args, **kwargs) -> None:
        token = getattr(settings, "TELEGRAM_BOT_TOKEN", None)
        if not token:
            self.stderr.write(
                self.style.ERROR("TELEGRAM_BOT_TOKEN не задано в налаштуваннях Django.")
            )
            return
        asyncio.run(main(token))