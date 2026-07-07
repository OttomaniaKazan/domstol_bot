"""
Бот для мессенджера MAX.

Принимает сообщения от пользователей, отправляет запросы к FastAPI
для получения рекомендаций и возвращает отформатированные ответы.
"""

import logging
from typing import Dict, Optional

import requests

from config.settings import settings

# Настройка логирования
logger = logging.getLogger(__name__)


class MaxBot:
    """
    Бот для мессенджера MAX.

    Отвечает за:
    - Прием сообщений от пользователей
    - Отправку запросов к FastAPI /recommend
    - Форматирование ответов
    - Отправку ответов пользователям через MAX API
    - Обработку команд (/start, /help, /menu)

    Атрибуты:
        api_url: URL FastAPI приложения
        max_client: клиент MAX API для отправки сообщений
    """

    def __init__(
        self,
        api_url: Optional[str] = None,
        max_client=None,
    ) -> None:
        """
        Инициализация бота.

        Args:
            api_url: URL FastAPI приложения. По умолчанию из settings.API_URL
            max_client: клиент MAX API. Если None, создается новый
        """
        self.api_url = api_url or f"http://{settings.API_HOST}:{settings.API_PORT}"
        self.max_client = max_client

        logger.info(
            "max_bot_initialized",
            extra={"api_url": self.api_url}
        )

    def _handle_message(self, text: str, user_id: str) -> str:
        """
        Обработка входящего сообщения от пользователя.

        Отправляет запрос к FastAPI /recommend и возвращает отформатированный ответ.

        Args:
            text: текст сообщения от пользователя
            user_id: идентификатор пользователя

        Returns:
            str: отформатированный ответ для пользователя

        Raises:
            Exception: при ошибке запроса к API
        """
        logger.info(
            "handling_message",
            extra={"user_id": user_id, "text": text, "text_length": len(text)}
        )

        try:
            # Отправляем запрос к FastAPI
            response = requests.post(
                f"{self.api_url}/recommend",
                json={"query": text},
                timeout=30,
            )

            # Проверяем статус ответа
            response.raise_for_status()

            # Получаем JSON-ответ
            data = response.json()

            logger.info(
                "api_response_received",
                extra={
                    "user_id": user_id,
                    "status": data.get("status"),
                    "dishes_count": len(data.get("dishes", [])),
                }
            )

            # Форматируем ответ
            formatted_response = self._format_response(data)

            return formatted_response

        except requests.exceptions.Timeout:
            logger.error(
                "api_timeout",
                extra={"user_id": user_id},
                exc_info=True,
            )
            return "Извините, сервис временно недоступен. Пожалуйста, попробуйте позже."

        except requests.exceptions.RequestException as e:
            logger.error(
                "api_request_error",
                extra={"user_id": user_id, "error": str(e)},
                exc_info=True,
            )
            return "Извините, произошла ошибка при обработке запроса. Пожалуйста, попробуйте позже."

        except Exception as e:
            logger.error(
                "unexpected_error",
                extra={"user_id": user_id, "error": str(e)},
                exc_info=True,
            )
            return "Извините, произошла непредвиденная ошибка. Пожалуйста, попробуйте позже."

    def _format_response(self, data: Dict) -> str:
        """
        Форматирование ответа от API в читаемое сообщение.

        Args:
            data: словарь с ответом от API:
                {
                    "status": "success" | "fallback",
                    "dishes": [...],
                    "total_price": int,
                    "message": str,
                }

        Returns:
            str: отформатированное сообщение для пользователя
        """
        status = data.get("status", "unknown")
        dishes = data.get("dishes", [])
        total_price = data.get("total_price", 0)
        message = data.get("message", "")

        # Если статус success и есть message от LLM, используем его
        if status == "success" and message:
            return message

        # Fallback: формируем сообщение из списка блюд
        lines = []

        if dishes:
            lines.append("Вот несколько блюд из сегодняшнего меню:\n")

            for i, dish in enumerate(dishes, 1):
                name = dish.get("name", "Без названия")
                price = dish.get("price", 0)
                category = dish.get("category", "")
                description = dish.get("description", "")

                # Формируем строку блюда
                line = f"{i}. {name}"
                if price > 0:
                    line += f" — {price} руб."
                if category:
                    line += f" ({category})"

                lines.append(line)

                # Добавляем описание, если есть
                if description:
                    # Ограничиваем длину описания
                    short_desc = description[:150] + "..." if len(description) > 150 else description
                    lines.append(f"   {short_desc}")

            # Добавляем итоговую стоимость
            if total_price > 0:
                lines.append(f"\n💰 Общая стоимость: {total_price} руб.")

            # Добавляем комментарий
            lines.append("\n💡 Приятного аппетита!")

        else:
            # Если блюд нет, используем message
            if message:
                return message
            else:
                return "К сожалению, меню на сегодня недоступно. Пожалуйста, попробуйте позже."

        return "\n".join(lines)

    def handle_command(self, command: str, user_id: str) -> str:
        """
        Обработка команд бота.

        Args:
            command: текст команды (например, "/start", "/help", "/menu")
            user_id: идентификатор пользователя

        Returns:
            str: ответ на команду
        """
        command = command.lower().strip()

        logger.info(
            "handling_command",
            extra={"user_id": user_id, "command": command}
        )

        if command == "/start":
            return self._handle_start(user_id)
        elif command == "/help":
            return self._handle_help(user_id)
        elif command == "/menu":
            return self._handle_menu(user_id)
        else:
            return "Неизвестная команда. Используйте /help для списка доступных команд."

    def _handle_start(self, user_id: str) -> str:
        """
        Обработка команды /start.
        """
        return (
            "Привет! Я бот-помощник столовой 'Домостоловая'.\n\n"
            "Я могу помочь тебе выбрать блюда из меню на основе твоих предпочтений.\n\n"
            "Просто напиши мне, что ты хочешь съесть, например:\n"
            "• 'Что посоветуешь на обед?'\n"
            "• 'Что есть вегетарианского?'\n"
            "• 'Что низкокалорийное?'\n\n"
            "Используй /help для списка команд."
        )

    def _handle_help(self, user_id: str) -> str:
        """
        Обработка команды /help.
        """
        return (
            "Доступные команды:\n\n"
            "/start - Начало работы с ботом\n"
            "/help - Показать это сообщение\n"
            "/menu - Получить рекомендации из меню\n\n"
            "Или просто напиши мне свой запрос, например:\n"
            "• 'Что посоветуешь на обед?'\n"
            "• 'Что есть на десерт?'\n"
            "• 'Рекомендуй что-нибудь легкое'"
        )

    def _handle_menu(self, user_id: str) -> str:
        """
        Обработка команды /menu.
        """
        # Вызываем handle_message с дефолтным запросом
        return self._handle_message("Что посоветуешь из меню на сегодня?", user_id)