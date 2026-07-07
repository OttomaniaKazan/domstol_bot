"""
Тесты для шаблонов промптов.
RED фаза TDD - тесты пишутся до реализации.
"""

from llm.promts import SYSTEM_PROMPT, build_user_prompt, _format_menu_for_prompt


def test_system_prompt_exists():
    """
    Проверяет наличие и содержимое системного промпта.

    SYSTEM_PROMPT должен содержать:
    - Роль помощника в столовой
    - Инструкции на русском языке
    - Примеры формата ответа
    """
    # Проверяем, что SYSTEM_PROMPT существует и не пустой
    assert SYSTEM_PROMPT is not None
    assert len(SYSTEM_PROMPT) > 0

    # Проверяем ключевые элементы
    assert "помощник" in SYSTEM_PROMPT.lower()
    assert "столов" in SYSTEM_PROMPT.lower()
    assert "русском" in SYSTEM_PROMPT.lower() or "русский" in SYSTEM_PROMPT.lower()

    # Проверяем наличие инструкций
    assert "меню" in SYSTEM_PROMPT.lower()
    assert "рекоменд" in SYSTEM_PROMPT.lower() or "совет" in SYSTEM_PROMPT.lower()


def test_build_user_prompt_includes_menu():
    """
    Проверяет, что build_user_prompt включает меню в промпт.

    Промпт должен содержать:
    - Все блюда из меню
    - Названия блюд
    - Цены блюд
    - Запрос пользователя
    """
    menu = [
        {
            "name": "Борщ украинский",
            "price": 180,
            "category": "Супы",
            "description": "С говядиной и овощами"
        },
        {
            "name": "Салат Цезарь",
            "price": 220,
            "category": "Салаты",
            "description": "С курицей и соусом"
        },
        {
            "name": "Котлета по-киевски",
            "price": 250,
            "category": "Горячие блюда",
            "description": "Куриное филе с маслом"
        }
    ]

    query = "Что посоветуешь на обед?"

    prompt = build_user_prompt(menu, query)

    # Проверяем, что промпт не пустой
    assert len(prompt) > 0

    # Проверяем, что все блюда включены
    assert "Борщ украинский" in prompt
    assert "Салат Цезарь" in prompt
    assert "Котлета по-киевски" in prompt

    # Проверяем, что цены включены
    assert "180" in prompt
    assert "220" in prompt
    assert "250" in prompt

    # Проверяем, что категории включены
    assert "Супы" in prompt
    assert "Салаты" in prompt
    assert "Горячие блюда" in prompt

    # Проверяем, что запрос пользователя включен
    assert query in prompt


def test_format_menu_for_prompt():
    """
    Проверяет форматирование меню для промпта.

    Функция должна:
    - Группировать блюда по категориям
    - Включать названия, цены и описания
    - Формировать читаемое представление
    """
    menu = [
        {"name": "Борщ", "price": 180, "category": "Супы", "description": "С мясом"},
        {"name": "Щи", "price": 150, "category": "Супы", "description": "С капустой"},
        {"name": "Салат", "price": 120, "category": "Салаты", "description": "Овощной"}
    ]

    formatted = _format_menu_for_prompt(menu)

    # Проверяем, что категории выделены
    assert "Супы" in formatted
    assert "Салаты" in formatted

    # Проверяем, что блюда включены
    assert "Борщ" in formatted
    assert "Щи" in formatted
    assert "Салат" in formatted

    # Проверяем, что цены включены
    assert "180" in formatted
    assert "150" in formatted
    assert "120" in formatted


def test_format_menu_empty():
    """
    Проверяет обработку пустого меню.
    """
    formatted = _format_menu_for_prompt([])

    # Должно вернуть сообщение о пустом меню
    assert "пустое" in formatted.lower() or "недоступно" in formatted.lower()


def test_build_user_prompt_with_empty_menu():
    """
    Проверяет формирование промпта с пустым меню.
    """
    menu = []
    query = "Что посоветуешь?"

    prompt = build_user_prompt(menu, query)

    # Промпт должен быть сформирован, даже если меню пустое
    assert len(prompt) > 0
    assert query in prompt


def test_build_user_prompt_long_description():
    """
    Проверяет обработку длинных описаний.

    Длинные описания должны быть обрезаны для экономии токенов.
    """
    long_description = "Очень длинное описание блюда, " * 20  # ~500 символов

    menu = [
        {
            "name": "Блюдо с длинным описанием",
            "price": 200,
            "category": "Тест",
            "description": long_description
        }
    ]

    formatted = _format_menu_for_prompt(menu)

    # Описание должно быть обрезано (не более ~100 символов + "...")
    # Проверяем, что полное описание не включено целиком
    assert long_description not in formatted
    assert "..." in formatted  # Должно быть многоточие