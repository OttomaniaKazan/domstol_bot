"""
Парсер меню с сайта столовой domstolovaya.ru.

Извлекает информацию о блюдах с сайта и формирует структурированный
список для дальнейшего использования в сервисе рекомендаций.
"""

import logging
import re
import time
from typing import Dict, List, Optional

import requests
from bs4 import BeautifulSoup

from config.settings import settings

# Настройка логирования для модуля
logger = logging.getLogger(__name__)


class DomstolovayaParser:
    """
    Парсер меню с сайта столовой.

    Отвечает за:
    - Выполнение HTTP-запроса к сайту столовой
    - Парсинг HTML и извлечение информации о блюдах
    - Обработку сетевых ошибок и ошибок парсинга
    - Логирование всех этапов работы

    Атрибуты:
        url: URL страницы меню столовой
        timeout: таймаут HTTP-запроса в секундах
    """

    def __init__(self, url: Optional[str] = None, timeout: Optional[int] = None) -> None:
        """
        Инициализация парсера.

        Args:
            url: URL страницы меню. Если не указан, берется из settings.PARSER_URL
            timeout: таймаут запроса в секундах. Если не указан, берется из settings.PARSER_REQUEST_TIMEOUT
        """
        self.url = url or settings.PARSER_URL
        self.timeout = timeout or settings.PARSER_REQUEST_TIMEOUT

    def parse_menu(self) -> List[Dict]:
        """
        Парсинг меню с сайта столовой.

        Выполняет HTTP GET запрос к сайту, получает HTML и извлекает
        информацию о блюдах.

        Returns:
            List[Dict]: список блюд, где каждое блюдо - словарь с полями:
                - name (str): название блюда
                - price (int): цена в рублях
                - category (str): категория блюда
                - description (str): описание блюда (состав)

        Raises:
            requests.exceptions.RequestException: при сетевых ошибках
            ValueError: при ошибке парсинга HTML
        """
        start_time = time.time()
        logger.info(
            "parser_started",
            extra={"url": self.url, "timeout": self.timeout}
        )

        try:
            # Отправляем HTTP GET запрос
            response = requests.get(
                self.url,
                timeout=self.timeout,
                headers={
                    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) MenuRecommenderBot/1.0"
                }
            )

            # Проверяем статус ответа
            response.raise_for_status()

            # Парсим HTML
            dishes = self._parse_html(response.text)

            duration_ms = int((time.time() - start_time) * 1000)
            logger.info(
                "parser_completed",
                extra={
                    "dishes_count": len(dishes),
                    "duration_ms": duration_ms,
                    "url": self.url,
                }
            )

            return dishes

        except requests.exceptions.Timeout as e:
            logger.error(
                "parser_failed",
                extra={
                    "error": "Connection timeout",
                    "url": self.url,
                    "timeout": self.timeout,
                },
                exc_info=True
            )
            raise

        except requests.exceptions.HTTPError as e:
            logger.error(
                "parser_failed",
                extra={
                    "error": f"HTTP error: {e.response.status_code if e.response else 'unknown'}",
                    "url": self.url,
                },
                exc_info=True
            )
            raise

        except requests.exceptions.ConnectionError as e:
            logger.error(
                "parser_failed",
                extra={
                    "error": "Connection error",
                    "url": self.url,
                },
                exc_info=True
            )
            raise

        except requests.exceptions.RequestException as e:
            logger.error(
                "parser_failed",
                extra={
                    "error": f"Request error: {str(e)}",
                    "url": self.url,
                },
                exc_info=True
            )
            raise

        except Exception as e:
            logger.error(
                "parser_failed",
                extra={
                    "error": f"Unexpected error: {str(e)}",
                    "url": self.url,
                },
                exc_info=True
            )
            raise

    def _parse_html(self, html: str) -> List[Dict]:
        """
        Парсинг HTML и извлечение информации о блюдах.

        Структура сайта domstolovaya.ru:
        - Все блюда находятся в div.assortment__item с атрибутом data-section
        - Фильтры категорий (span.menu__filter-item) имеют атрибут data-section
        - Название блюда: div.assortment__item-title--name
        - Цена: div.assortment__item-title--price
        - Вес: div.assortment__item-title--weight
        - Калории: div.assortment__item-title--calories
        - Описание: атрибут data-text (HTML с составом)

        Args:
            html: HTML-контент страницы меню

        Returns:
            List[Dict]: список блюд с полями name, price, category, description

        Raises:
            ValueError: если не удалось распарсить HTML
        """
        try:
            soup = BeautifulSoup(html, "lxml")
            dishes = []

            # Шаг 1: Создаем маппинг data-section → название категории
            section_to_category = self._extract_section_mapping(soup)
            logger.info(
                "parser_section_mapping",
                extra={"categories_count": len(section_to_category)}
            )

            # Шаг 2: Извлекаем все блюда
            items = soup.find_all(class_="assortment__item")
            logger.info(
                "parser_items_found",
                extra={"items_count": len(items)}
            )

            for item in items:
                dish = self._extract_dish_info(item, section_to_category)
                if dish and dish.get("name"):
                    dishes.append(dish)

            if not dishes:
                logger.warning(
                    "parser_no_dishes_found",
                    extra={"url": self.url, "html_length": len(html)}
                )

            return dishes

        except Exception as e:
            logger.error(
                "parser_html_error",
                extra={"error": str(e)},
                exc_info=True
            )
            raise ValueError(f"Ошибка парсинга HTML: {str(e)}") from e

    def _extract_section_mapping(self, soup: BeautifulSoup) -> Dict[str, str]:
        """
        Извлечение маппинга data-section → название категории из фильтров.

        Фильтры находятся в span.menu__filter-item с атрибутом data-section.

        Args:
            soup: BeautifulSoup объект

        Returns:
            Dict[str, str]: маппинг section_id → category_name
        """
        mapping = {}
        filters = soup.find_all(class_="menu__filter-item")

        for filter_elem in filters:
            section_id = filter_elem.get("data-section")
            category_name = filter_elem.get_text(strip=True)

            if section_id and category_name and section_id != "all":
                mapping[section_id] = category_name

        return mapping

    def _extract_dish_info(
        self,
        item,
        section_to_category: Dict[str, str]
    ) -> Optional[Dict]:
        """
        Извлечение информации о блюде из элемента.

        Args:
            item: BeautifulSoup элемент блюда (div.assortment__item)
            section_to_category: маппинг section_id → category_name

        Returns:
            Optional[Dict]: словарь с информацией о блюде или None
        """
        try:
            # Извлекаем data-section для определения категории
            section_id = item.get("data-section", "")
            category = section_to_category.get(section_id, "Блюда")

            # Извлекаем название
            name_elem = item.find(class_="assortment__item-title--name")
            name = name_elem.get_text(strip=True) if name_elem else ""

            if not name:
                return None

            # Извлекаем цену
            price_elem = item.find(class_="assortment__item-title--price")
            price_text = price_elem.get_text(strip=True) if price_elem else ""
            price = self._parse_price(price_text)

            # Извлекаем вес
            weight_elem = item.find(class_="assortment__item-title--weight")
            weight = weight_elem.get_text(strip=True) if weight_elem else ""

            # Извлекаем калории
            calories_elem = item.find(class_="assortment__item-title--calories")
            calories = calories_elem.get_text(strip=True) if calories_elem else ""

            # Извлекаем описание из атрибута data-text
            data_text = item.get("data-text", "")
            description = self._extract_description(data_text)

            # Формируем полное описание с весом и калориями
            full_description = self._build_description(description, weight, calories)

            return {
                "name": name,
                "price": price,
                "category": category,
                "description": full_description,
            }

        except Exception as e:
            logger.warning(
                "parser_dish_extraction_error",
                extra={"error": str(e)}
            )
            return None

    def _extract_description(self, data_text: str) -> str:
        """
        Извлечение описания (состава) из атрибута data-text.

        data-text содержит HTML с составом и КБЖУ.
        Пример: "<b>Состав: </b>Помидоры, перец болг., огурцы..."

        Args:
            data_text: HTML-строка с описанием

        Returns:
            str: очищенный текст описания
        """
        if not data_text:
            return ""

        try:
            # Парсим HTML из data-text
            soup = BeautifulSoup(data_text, "lxml")
            text = soup.get_text(separator=" ", strip=True)

            # Удаляем лишние пробелы
            text = re.sub(r"\s+", " ", text).strip()

            return text

        except Exception:
            return ""

    def _build_description(
        self,
        description: str,
        weight: str,
        calories: str
    ) -> str:
        """
        Формирование полного описания блюда.

        Объединяет состав, вес и калорийность в одно описание.

        Args:
            description: состав блюда
            weight: вес порции
            calories: калорийность

        Returns:
            str: полное описание блюда
        """
        parts = []

        if description:
            parts.append(description)

        if weight:
            parts.append(f"Вес: {weight}")

        if calories:
            parts.append(f"Калорийность: {calories}")

        return ". ".join(parts) if parts else ""

    def _parse_price(self, price_text: str) -> int:
        """
        Преобразование строки с ценой в число.

        Извлекает цифры из строки, игнорируя символы валюты и пробелы.
        Примеры: "82 р." → 82, "1 200 руб." → 1200

        Args:
            price_text: строка с ценой

        Returns:
            int: цена в рублях или 0, если не удалось распарсить
        """
        if not price_text:
            return 0

        try:
            # Удаляем все нецифровые символы
            numbers = re.findall(r"\d+", price_text.replace(" ", ""))
            if numbers:
                return int(numbers[0])
        except (ValueError, AttributeError):
            pass

        return 0


# Глобальный экземпляр парсера для использования в других модулях
menu_parser = DomstolovayaParser()