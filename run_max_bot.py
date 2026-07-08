"""
Запуск MAX бота с реальной интеграцией.

Использование:
    python run_max_bot.py

Требования:
    - Установлена библиотека maxapi: pip install maxapi
    - Переменная MAX_BOT_TOKEN в .env
    - FastAPI сервер запущен: uvicorn api.main:app
"""

import asyncio
import logging

from maxapi import Bot, Dispatcher, F
from maxapi.types import MessageCreated, Command

from config.settings import settings
from bot.max_bot import MaxBot

# Настройка логирования
logging.basicConfig(
    level=getattr(logging, settings.LOG_LEVEL),
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)


# Инициализация бота с явной передачей токена
bot = Bot(token=settings.MAX_BOT_TOKEN)
dp = Dispatcher()

# Создаем экземпляр нашего бота для обработки сообщений
menu_bot = MaxBot()


@dp.message_created(Command('start'))
async def start_handler(event: MessageCreated):
    """Обработчик команды /start."""
    user_id = str(event.message.sender.user_id)
    response = menu_bot.handle_command("/start", user_id)
    await event.message.answer(response)


@dp.message_created(Command('help'))
async def help_handler(event: MessageCreated):
    """Обработчик команды /help."""
    user_id = str(event.message.sender.user_id)
    response = menu_bot.handle_command("/help", user_id)
    await event.message.answer(response)


@dp.message_created(Command('menu'))
async def menu_handler(event: MessageCreated):
    """Обработчик команды /menu."""
    user_id = str(event.message.sender.user_id)
    response = menu_bot.handle_command("/menu", user_id)
    await event.message.answer(response)


@dp.message_created(F.message.body.text)
async def message_handler(event: MessageCreated):
    """Обработчик всех текстовых сообщений."""
    user_id = str(event.message.sender.user_id)
    text = event.message.body.text
    
    logger.info(f"Получено сообщение от {user_id}: {text}")
    
    # Проверяем, не команда ли это
    if text.startswith('/'):
        response = menu_bot.handle_command(text, user_id)
    else:
        # Обрабатываем как обычный запрос
        response = menu_bot._handle_message(text, user_id)
    
    logger.info(f"Отправлен ответ пользователю {user_id}")
    await event.message.answer(response)


async def main():
    """Запуск бота."""
    logger.info("=" * 50)
    logger.info("Запуск MAX бота-рекомендатора...")
    logger.info(f"API URL: {menu_bot.api_url}")
    logger.info("=" * 50)
    
    # Проверяем, что FastAPI сервер запущен
    try:
        import requests
        response = requests.get(f"{menu_bot.api_url}/health", timeout=5)
        if response.status_code == 200:
            logger.info("✅ FastAPI сервер доступен")
        else:
            logger.warning("⚠️ FastAPI сервер вернул неожиданный статус")
    except Exception as e:
        logger.error(f"❌ FastAPI сервер недоступен: {e}")
        logger.error("Запустите сервер командой:")
        logger.error("  uvicorn api.main:app --host 127.0.0.1 --port 8000")
        return
    
    logger.info("Бот запущен и готов к работе!")
    logger.info("Нажмите Ctrl+C для остановки")
    
    # Запуск бота в режиме polling
    await dp.start_polling(bot)


if __name__ == '__main__':
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("Бот остановлен пользователем")