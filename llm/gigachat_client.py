"""
Клиент для работы с API GigaChat.

Инкапсулирует всю работу с LLM: формирование запросов, вызов API,
обработку ответов и повторные попытки при ошибках.
"""

import logging
import time
from typing import Dict, List

from gigachat import GigaChat
from gigachat.models import Chat, Messages, MessagesRole

from config.settings import settings

# Настройка логирования для модуля
logger = logging.getLogger(__name__)


class GigaChatClient:
    """
    Клиент для взаимодействия с GigaChat API.

    Отвечает за:
    - Инициализацию клиента GigaChat с настройками из конфигурации
    - Формирование запросов к API
    - Обработку ответов и ошибок
    - Реализацию retry-логики с экспоненциальной задержкой
    - Логирование всех этапов работы

    Атрибуты:
        client: экземпляр клиента GigaChat SDK
        model: название модели для использования
        max_retries: максимальное количество повторных попыток
        base_delay: базовая задержка между попытками в секундах
    """

    def __init__(self) -> None:
        """
        Инициализация клиента GigaChat.

        Создает клиент с параметрами из конфигурации:
        - credentials из GIGACHAT_AUTH_KEY
        - model из GIGACHAT_MODEL
        - timeout из GIGACHAT_TIMEOUT
        - max_retries из GIGACHAT_MAX_RETRIES
        """
        self.model = settings.GIGACHAT_MODEL
        self.max_retries = settings.GIGACHAT_MAX_RETRIES
        self.base_delay = 1.0  # Базовая задержка 1 секунда

        # Инициализируем клиент GigaChat
        # Используем GIGACHAT_AUTH_KEY как credentials
        # В реальном проекте здесь может быть OAuth flow
        try:
            self.client = GigaChat(
                credentials=settings.GIGACHAT_AUTH_KEY,
                scope="GIGACHAT_API_PERS",
                model=self.model,
                timeout=settings.GIGACHAT_TIMEOUT,
                verify_ssl_certs=False,  # Для упрощения отключаем проверку SSL
            )
            logger.info(
                "gigachat_client_initialized",
                extra={
                    "model": self.model,
                    "timeout": settings.GIGACHAT_TIMEOUT,
                    "max_retries": self.max_retries,
                }
            )
        except Exception as e:
            logger.error(
                "gigachat_client_init_failed",
                extra={"error": str(e)},
                exc_info=True
            )
            raise

    def complete(self, system_prompt: str, user_prompt: str) -> Dict:
        """
        Вызов API GigaChat с retry-логикой.

        Отправляет запрос к API с системным и пользовательским промптом.
        При ошибке повторяет попытку с экспоненциальной задержкой.

        Args:
            system_prompt: системный промпт (роль, инструкции)
            user_prompt: пользовательский промпт (запрос)

        Returns:
            Dict: словарь с полями:
                - content (str): текстовый ответ модели
                - model (str): использованная модель
                - usage (Dict): информация об использовании токенов

        Raises:
            Exception: если все попытки исчерпаны
        """
        # Формируем сообщения для API (используем модели Pydantic из SDK)
        messages = [
            Messages(
                role=MessagesRole.SYSTEM,
                content=system_prompt,
            ),
            Messages(
                role=MessagesRole.USER,
                content=user_prompt,
            ),
        ]

        # Создаем объект Chat
        chat_request = Chat(messages=messages)

        last_exception = None

        # Retry-логика с экспоненциальной задержкой
        for attempt in range(1, self.max_retries + 1):
            try:
                logger.info(
                    "gigachat_api_call_started",
                    extra={
                        "attempt": attempt,
                        "max_retries": self.max_retries,
                        "model": self.model,
                    }
                )

                start_time = time.time()

                # Вызываем API
                response = self.client.chat(chat_request)

                duration_ms = int((time.time() - start_time) * 1000)

                # Извлекаем контент из ответа
                content = response.choices[0].message.content

                # Извлекаем информацию об использовании токенов
                usage = {
                    "prompt_tokens": response.usage.prompt_tokens if response.usage else 0,
                    "completion_tokens": response.usage.completion_tokens if response.usage else 0,
                    "total_tokens": response.usage.total_tokens if response.usage else 0,
                }

                logger.info(
                    "gigachat_api_call_success",
                    extra={
                        "attempt": attempt,
                        "duration_ms": duration_ms,
                        "content_length": len(content),
                        "total_tokens": usage["total_tokens"],
                    }
                )

                return {
                    "content": content,
                    "model": self.model,
                    "usage": usage,
                }

            except Exception as e:
                last_exception = e
                logger.warning(
                    "gigachat_api_call_failed",
                    extra={
                        "attempt": attempt,
                        "max_retries": self.max_retries,
                        "error": str(e),
                    },
                    exc_info=(attempt == self.max_retries)  # Полная трассировка только на последней попытке
                )

                # Если это не последняя попытка, ждем перед следующей
                if attempt < self.max_retries:
                    delay = self.base_delay * (2 ** (attempt - 1))  # Экспоненциальная задержка
                    logger.info(
                        "gigachat_retry_delay",
                        extra={
                            "attempt": attempt,
                            "next_attempt": attempt + 1,
                            "delay_seconds": delay,
                        }
                    )
                    time.sleep(delay)

        # Все попытки исчерпаны
        logger.error(
            "gigachat_all_retries_exhausted",
            extra={
                "max_retries": self.max_retries,
                "last_error": str(last_exception),
            },
            exc_info=True
        )
        raise last_exception


# Глобальный экземпляр клиента для использования в других модулях
gigachat_client = GigaChatClient()