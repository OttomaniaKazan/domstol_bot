"""
Центральный сервис рекомендаций.

Координирует работу всех компонентов системы:
- Парсер меню (извлечение данных с сайта)
- Репозиторий (кеширование в базе данных)
- LLM клиент (генерация рекомендаций через GigaChat)

Реализует паттерн orchestrator: принимает запрос пользователя,
обеспечивает наличие актуального меню и формирует ответ.
"""

import logging
from datetime import date
from typing import Dict, Optional

from database.repository import menu_repository
from llm.gigachat_client import gigachat_client
from llm.promts import SYSTEM_PROMPT, build_user_prompt
from parser.domstolovaya_parser import menu_parser

# Настройка логирования для модуля
logger = logging.getLogger(__name__)


class RecommendationService:
    """
    Сервис рекомендаций блюд.

    Отвечает за:
    - Прием и обработку запросов пользователей
    - Проверку актуальности меню (кеширование)
    - Парсинг меню при необходимости
    - Вызов LLM для генерации рекомендаций
    - Fallback-ответ при ошибках LLM
    - Логирование всех этапов работы

    Атрибуты:
        repository: экземпляр MenuRepository для работы с БД
        parser: экземпляр DomstolovayaParser для извлечения меню
        llm_client: экземпляр GigaChatClient для вызова LLM
    """

    def __init__(
        self,
        repository=None,
        parser=None,
        llm=None,
    ) -> None:
        """
        Инициализация сервиса.

        Все зависимости передаются через конструктор для возможности
        внедрения зависимостей (dependency injection) и тестирования.

        Args:
            repository: экземпляр MenuRepository. По умолчанию - глобальный menu_repository
            parser: экземпляр DomstolovayaParser. По умолчанию - глобальный menu_parser
            llm: экземпляр GigaChatClient. По умолчанию - глобальный gigachat_client
        """
        self.repository = repository or menu_repository
        self.parser = parser or menu_parser
        self.llm_client = llm or gigachat_client

        logger.info(
            "recommendation_service_initialized",
            extra={
                "repository_type": type(self.repository).__name__,
                "parser_type": type(self.parser).__name__,
                "llm_client_type": type(self.llm_client).__name__,
            }
        )

    def process_request(self, query: str) -> Dict:
        """
        Обработка запроса пользователя.

        Основной метод сервиса. Выполняет следующие шаги:
        1. Проверяет актуальность меню (cache hit/miss)
        2. Формирует промпт с меню и запросом
        3. Вызывает LLM для генерации рекомендации
        4. При ошибке LLM - возвращает fallback-ответ

        Args:
            query: текстовый запрос пользователя
                   (например, "Что посоветуешь на обед?")

        Returns:
            Dict: словарь с ответом:
                {
                    "success": bool,       # True если LLM ответил, False если fallback
                    "message": str,        # текстовый ответ
                    "dishes": list,        # список рекомендованных блюд (для fallback)
                    "total_price": int,    # общая стоимость (для fallback)
                    "source": str,         # "llm" или "fallback"
                }
        """
        logger.info(
            "request_received",
            extra={"query": query, "query_length": len(query)}
        )

        # Шаг 1: Проверяем актуальность меню
        try:
            menu = self._ensure_menu_is_actual()
        except Exception as e:
            logger.error(
                "menu_ensuring_failed",
                extra={"error": str(e)},
                exc_info=True
            )
            return {
                "success": False,
                "message": "Извините, не удалось загрузить меню. Попробуйте позже.",
                "dishes": [],
                "total_price": 0,
                "source": "error",
            }

        # Шаг 2: Формируем промпт
        dishes = menu.get("dishes", [])
        user_prompt = build_user_prompt(dishes, query)

        logger.info(
            "prompt_prepared",
            extra={
                "dishes_count": len(dishes),
                "prompt_length": len(user_prompt),
            }
        )

        # Шаг 3: Вызываем LLM
        try:
            logger.info("llm_call_started")

            result = self.llm_client.complete(
                system_prompt=SYSTEM_PROMPT,
                user_prompt=user_prompt,
            )

            logger.info(
                "llm_call_success",
                extra={"content_length": len(result.get("content", ""))}
            )

            return {
                "success": True,
                "message": result["content"],
                "dishes": [],
                "total_price": 0,
                "source": "llm",
            }

        except Exception as e:
            # Шаг 4: Fallback при ошибке LLM
            logger.warning(
                "llm_call_failed",
                extra={"error": str(e)},
                exc_info=True
            )

            logger.info("fallback_activated")
            return self._get_fallback(menu)

    def _ensure_menu_is_actual(self) -> Dict:
        """
        Проверка актуальности меню.

        Проверяет, есть ли в базе данных меню на текущую дату.
        Если есть - возвращает его (cache hit).
        Если нет - вызывает парсер, сохраняет результат и возвращает (cache miss).

        Returns:
            Dict: меню в формате:
                {
                    "date": "2026-07-08",
                    "dishes": [...],
                    "created_at": "...",
                    "updated_at": "..."
                }

        Raises:
            Exception: если не удалось получить меню ни из кеша, ни из парсера
        """
        today = date.today()

        # Проверяем наличие меню в базе данных
        logger.info(
            "checking_menu_cache",
            extra={"date": str(today)}
        )

        menu = self.repository.get_menu_by_date(today)

        if menu is not None:
            # Cache hit - меню найдено в базе данных
            logger.info(
                "cache_hit",
                extra={
                    "date": str(today),
                    "dishes_count": len(menu.get("dishes", [])),
                }
            )
            return menu

        # Cache miss - меню не найдено, нужно спарсить
        logger.info(
            "cache_miss_parsing",
            extra={"date": str(today), "url": self.parser.url}
        )

        # Парсим меню с сайта
        dishes = self.parser.parse_menu()

        logger.info(
            "menu_parsed",
            extra={"dishes_count": len(dishes)}
        )

        # Сохраняем в базу данных
        save_success = self.repository.save_menu(today, dishes)

        if not save_success:
            logger.warning(
                "menu_save_failed",
                extra={"date": str(today)}
            )

        # Возвращаем меню в стандартном формате
        menu = {
            "date": today.isoformat(),
            "dishes": dishes,
            "created_at": "",
            "updated_at": "",
        }

        return menu

    def _get_fallback(self, menu: Dict) -> Dict:
        """
        Формирование fallback-ответа при недоступности LLM.

        Берет первые 5 блюд из меню, считает общую стоимость
        и формирует простое текстовое сообщение.

        Args:
            menu: словарь с меню

        Returns:
            Dict: fallback-ответ:
                {
                    "success": False,
                    "message": str,
                    "dishes": list,
                    "total_price": int,
                    "source": "fallback",
                }
        """
        dishes = menu.get("dishes", [])

        # Берем первые 5 блюд
        fallback_dishes = dishes[:5]

        # Считаем общую стоимость
        total_price = sum(dish.get("price", 0) for dish in fallback_dishes)

        # Формируем текстовое сообщение
        if fallback_dishes:
            dish_lines = []
            for dish in fallback_dishes:
                name = dish.get("name", "Без названия")
                price = dish.get("price", 0)
                dish_lines.append(f"  - {name} ({price} руб.)")

            dishes_text = "\n".join(dish_lines)
            message = (
                "К сожалению, сервис рекомендаций временно недоступен. "
                "Вот несколько блюд из сегодняшнего меню:\n\n"
                f"{dishes_text}\n\n"
                f"Общая стоимость: {total_price} руб.\n\n"
                "Пожалуйста, попробуйте задать вопрос позже."
            )
        else:
            message = (
                "К сожалению, сервис рекомендаций временно недоступен "
                "и меню на сегодня не найдено. Пожалуйста, попробуйте позже."
            )

        return {
            "success": False,
            "message": message,
            "dishes": fallback_dishes,
            "total_price": total_price,
            "source": "fallback",
        }