"""
Тесты для парсера меню.
RED фаза TDD - тесты пишутся до реализации.
"""

import pytest
import requests
from unittest.mock import patch, Mock

from parser.domstolovaya_parser import DomstolovayaParser


# =============================================================================
# Шаг 3.1: Тесты инициализации парсера
# =============================================================================

def test_parser_initialization():
    """
    Проверяет корректность инициализации парсера с пользовательскими значениями.
    """
    parser = DomstolovayaParser(
        url="https://example.com/menu",
        timeout=20
    )

    assert parser.url == "https://example.com/menu"
    assert parser.timeout == 20


def test_parser_initialization_with_defaults():
    """
    Проверяет, что парсер использует значения из settings по умолчанию.
    """
    parser = DomstolovayaParser()

    from config.settings import settings
    assert parser.url == settings.PARSER_URL
    assert parser.timeout == settings.PARSER_REQUEST_TIMEOUT


# =============================================================================
# Шаг 3.2: Тесты HTTP-запроса
# =============================================================================

@patch("parser.domstolovaya_parser.requests.get")
def test_parse_menu_makes_request(mock_get):
    """
    Проверяет, что метод parse_menu() отправляет HTTP GET запрос.
    """
    mock_response = Mock()
    mock_response.status_code = 200
    mock_response.text = "<html><body>Empty menu</body></html>"
    mock_response.raise_for_status = Mock()
    mock_get.return_value = mock_response

    parser = DomstolovayaParser(url="https://test.com/menu", timeout=10)
    result = parser.parse_menu()

    mock_get.assert_called_once()
    call_args = mock_get.call_args

    assert call_args[0][0] == "https://test.com/menu"
    assert call_args[1]["timeout"] == 10
    assert isinstance(result, list)


@patch("parser.domstolovaya_parser.requests.get")
def test_parse_menu_handles_timeout(mock_get):
    """
    Проверяет обработку таймаута HTTP-запроса.
    """
    mock_get.side_effect = requests.exceptions.Timeout("Connection timeout")

    parser = DomstolovayaParser(url="https://test.com/menu", timeout=1)

    with pytest.raises(requests.exceptions.Timeout):
        parser.parse_menu()


@patch("parser.domstolovaya_parser.requests.get")
def test_parse_menu_handles_http_error(mock_get):
    """
    Проверяет обработку HTTP-ошибок (4xx, 5xx).
    """
    mock_response = Mock()
    mock_response.status_code = 500
    mock_response.raise_for_status.side_effect = requests.exceptions.HTTPError("500 Server Error")
    mock_get.return_value = mock_response

    parser = DomstolovayaParser(url="https://test.com/menu", timeout=10)

    with pytest.raises(requests.exceptions.HTTPError):
        parser.parse_menu()


@patch("parser.domstolovaya_parser.requests.get")
def test_parse_menu_handles_connection_error(mock_get):
    """
    Проверяет обработку ошибок соединения.
    """
    mock_get.side_effect = requests.exceptions.ConnectionError("DNS error")

    parser = DomstolovayaParser(url="https://test.com/menu", timeout=10)

    with pytest.raises(requests.exceptions.ConnectionError):
        parser.parse_menu()


# =============================================================================
# Шаг 3.3: Тесты парсинга HTML с реальной структурой domstolovaya.ru
# =============================================================================

def test_parse_html_extracts_dishes_with_real_structure():
    """
    Проверяет извлечение блюд из HTML с реальной структурой domstolovaya.ru.
    """
    html = """
    <html>
    <body>
        <div class="menu">
            <span class="menu__filter-item" data-section="1">Холодные закуски</span>
            <span class="menu__filter-item" data-section="2">Блюда завтрака</span>
            <span class="menu__filter-item" data-section="7">Супы</span>
        </div>
        
        <div class="assortment__item dishes" data-section="1" data-text="<b>Состав:</b> Огурцы, помидоры">
            <div class="assortment__item-title">
                <div class="assortment__item-title--name">Салат Витаминный</div>
                <div class="assortment__item-title--weight">150 г</div>
                <div class="assortment__item-title--calories">120 ккал</div>
                <div class="assortment__item-title--price">110 р.</div>
            </div>
        </div>
        
        <div class="assortment__item dishes" data-section="7" data-text="<b>Состав:</b> Капуста, свекла, мясо">
            <div class="assortment__item-title">
                <div class="assortment__item-title--name">Борщ украинский</div>
                <div class="assortment__item-title--weight">250 г</div>
                <div class="assortment__item-title--calories">180 ккал</div>
                <div class="assortment__item-title--price">180 р.</div>
            </div>
        </div>
        
        <div class="assortment__item dishes" data-section="2" data-text="<b>Состав:</b> Творог, мука, яйца">
            <div class="assortment__item-title">
                <div class="assortment__item-title--name">Сырники со сметаной</div>
                <div class="assortment__item-title--weight">200 г</div>
                <div class="assortment__item-title--calories">250 ккал</div>
                <div class="assortment__item-title--price">150 р.</div>
            </div>
        </div>
    </body>
    </html>
    """

    parser = DomstolovayaParser()
    dishes = parser._parse_html(html)

    # Проверяем количество блюд
    assert len(dishes) == 3

    # Проверяем первое блюдо (Холодные закуски)
    assert dishes[0]["name"] == "Салат Витаминный"
    assert dishes[0]["price"] == 110
    assert dishes[0]["category"] == "Холодные закуски"
    assert "Огурцы, помидоры" in dishes[0]["description"]
    assert "150 г" in dishes[0]["description"]
    assert "120 ккал" in dishes[0]["description"]

    # Проверяем второе блюдо (Супы)
    assert dishes[1]["name"] == "Борщ украинский"
    assert dishes[1]["price"] == 180
    assert dishes[1]["category"] == "Супы"
    assert "Капуста, свекла, мясо" in dishes[1]["description"]

    # Проверяем третье блюдо (Блюда завтрака)
    assert dishes[2]["name"] == "Сырники со сметаной"
    assert dishes[2]["price"] == 150
    assert dishes[2]["category"] == "Блюда завтрака"


def test_extract_section_mapping():
    """
    Проверяет извлечение маппинга data-section → название категории.
    """
    html = """
    <html>
    <body>
        <div class="menu">
            <span class="menu__filter-item" data-section="1">Холодные закуски</span>
            <span class="menu__filter-item" data-section="2">Блюда завтрака</span>
            <span class="menu__filter-item" data-section="all">Все</span>
            <span class="menu__filter-item" data-section="7">Супы</span>
        </div>
    </body>
    </html>
    """

    from bs4 import BeautifulSoup
    soup = BeautifulSoup(html, "lxml")
    
    parser = DomstolovayaParser()
    mapping = parser._extract_section_mapping(soup)

    # Проверяем, что маппинг создан
    assert len(mapping) == 3  # "all" должен быть исключен
    assert mapping["1"] == "Холодные закуски"
    assert mapping["2"] == "Блюда завтрака"
    assert mapping["7"] == "Супы"
    assert "all" not in mapping


def test_extract_description():
    """
    Проверяет извлечение описания из атрибута data-text.
    """
    parser = DomstolovayaParser()

    # Тест с HTML
    data_text = "<b>Состав:</b> Помидоры, перец болг., огурцы, лук репчатый"
    description = parser._extract_description(data_text)
    assert "Помидоры" in description
    assert "перец болг." in description

    # Тест с пустой строкой
    assert parser._extract_description("") == ""

    # Тест с обычным текстом
    assert parser._extract_description("Просто текст") == "Просто текст"


def test_build_description():
    """
    Проверяет формирование полного описания блюда.
    """
    parser = DomstolovayaParser()

    # Полное описание
    desc = parser._build_description("Состав: овощи", "150 г", "120 ккал")
    assert "Состав: овощи" in desc
    assert "150 г" in desc
    assert "120 ккал" in desc

    # Только состав
    desc = parser._build_description("Состав: мясо", "", "")
    assert "Состав: мясо" in desc

    # Пустое описание
    desc = parser._build_description("", "", "")
    assert desc == ""


def test_parse_price():
    """
    Проверяет преобразование строки с ценой в число.
    """
    parser = DomstolovayaParser()

    # Различные форматы цен
    assert parser._parse_price("110 р.") == 110
    assert parser._parse_price("180 руб.") == 180
    assert parser._parse_price("180₽") == 180
    assert parser._parse_price("1 200 руб.") == 1200
    assert parser._parse_price("1 200,50 руб.") == 1200
    assert parser._parse_price("  250  ") == 250
    assert parser._parse_price("") == 0
    assert parser._parse_price("бесплатно") == 0


def test_parse_html_handles_missing_fields():
    """
    Проверяет обработку отсутствующих полей в HTML.
    """
    html = """
    <html>
    <body>
        <div class="menu">
            <span class="menu__filter-item" data-section="7">Супы</span>
        </div>
        
        <div class="assortment__item dishes" data-section="7">
            <div class="assortment__item-title">
                <div class="assortment__item-title--name">Борщ</div>
            </div>
        </div>
    </body>
    </html>
    """

    parser = DomstolovayaParser()
    dishes = parser._parse_html(html)

    assert len(dishes) == 1
    assert dishes[0]["name"] == "Борщ"
    assert dishes[0]["price"] == 0
    assert dishes[0]["category"] == "Супы"
    assert dishes[0]["description"] == ""


def test_parse_html_unknown_category():
    """
    Проверяет обработку блюда с неизвестной категорией.
    """
    html = """
    <html>
    <body>
        <div class="assortment__item dishes" data-section="999">
            <div class="assortment__item-title">
                <div class="assortment__item-title--name">Неизвестное блюдо</div>
                <div class="assortment__item-title--price">100 р.</div>
            </div>
        </div>
    </body>
    </html>
    """

    parser = DomstolovayaParser()
    dishes = parser._parse_html(html)

    assert len(dishes) == 1
    assert dishes[0]["name"] == "Неизвестное блюдо"
    assert dishes[0]["category"] == "Блюда"  # Категория по умолчанию


# =============================================================================
# Шаг 3.4: Тесты интеграции запроса и парсинга
# =============================================================================

@patch("parser.domstolovaya_parser.requests.get")
def test_parse_menu_returns_list(mock_get):
    """
    Проверяет, что parse_menu() возвращает список.
    """
    html = """
    <html>
    <body>
        <div class="menu">
            <span class="menu__filter-item" data-section="7">Супы</span>
        </div>
        <div class="assortment__item dishes" data-section="7">
            <div class="assortment__item-title">
                <div class="assortment__item-title--name">Борщ</div>
                <div class="assortment__item-title--price">180 р.</div>
            </div>
        </div>
    </body>
    </html>
    """

    mock_response = Mock()
    mock_response.status_code = 200
    mock_response.text = html
    mock_response.raise_for_status = Mock()
    mock_get.return_value = mock_response

    parser = DomstolovayaParser()
    result = parser.parse_menu()

    assert isinstance(result, list)


@patch("parser.domstolovaya_parser.requests.get")
def test_parse_menu_returns_correct_structure(mock_get):
    """
    Проверяет структуру каждого блюда в результате.
    """
    html = """
    <html>
    <body>
        <div class="menu">
            <span class="menu__filter-item" data-section="7">Супы</span>
        </div>
        <div class="assortment__item dishes" data-section="7" data-text="<b>Состав:</b> Овощи">
            <div class="assortment__item-title">
                <div class="assortment__item-title--name">Борщ</div>
                <div class="assortment__item-title--weight">250 г</div>
                <div class="assortment__item-title--calories">180 ккал</div>
                <div class="assortment__item-title--price">180 р.</div>
            </div>
        </div>
    </body>
    </html>
    """

    mock_response = Mock()
    mock_response.status_code = 200
    mock_response.text = html
    mock_response.raise_for_status = Mock()
    mock_get.return_value = mock_response

    parser = DomstolovayaParser()
    result = parser.parse_menu()

    assert len(result) == 1

    dish = result[0]

    # Проверяем наличие всех обязательных полей
    assert "name" in dish
    assert "price" in dish
    assert "category" in dish
    assert "description" in dish

    # Проверяем типы
    assert isinstance(dish["name"], str)
    assert isinstance(dish["price"], int)
    assert isinstance(dish["category"], str)
    assert isinstance(dish["description"], str)

    # Проверяем значения
    assert dish["name"] == "Борщ"
    assert dish["price"] == 180
    assert dish["category"] == "Супы"
    assert "Овощи" in dish["description"]
    assert "250 г" in dish["description"]
    assert "180 ккал" in dish["description"]


def test_parse_html_empty_html():
    """
    Проверяет обработку пустого HTML.
    """
    parser = DomstolovayaParser()
    dishes = parser._parse_html("<html><body></body></html>")

    assert dishes == []


def test_parse_html_invalid_html():
    """
    Проверяет обработку невалидного HTML.
    """
    parser = DomstolovayaParser()
    html = "<html><body><div class='assortment__item'><div class='name'>Борщ</div>"

    dishes = parser._parse_html(html)

    assert isinstance(dishes, list)