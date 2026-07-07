"""
Тесты для Pydantic-схем API.
RED фаза TDD - тесты пишутся до реализации.
"""

import pytest
from pydantic import ValidationError

from api.schemas import RecommendRequest, RecommendResponse


def test_recommend_request_validation():
    """
    Проверяет валидацию RecommendRequest.

    Валидный запрос должен проходить валидацию,
    невалидный - отклоняться с ошибкой.
    """
    # Валидный запрос
    request = RecommendRequest(query="Что посоветуешь на обед?")
    assert request.query == "Что посоветуешь на обед?"

    # Запрос с минимальной длиной (1 символ)
    request = RecommendRequest(query="А")
    assert request.query == "А"

    # Запрос с максимальной длиной (500 символов)
    long_query = "А" * 500
    request = RecommendRequest(query=long_query)
    assert request.query == long_query
    assert len(request.query) == 500


def test_recommend_request_rejects_empty_query():
    """
    Проверяет, что пустой запрос отклоняется.

    Запрос с min_length=1 не должен принимать пустую строку.
    """
    # Пустая строка
    with pytest.raises(ValidationError) as exc_info:
        RecommendRequest(query="")

    # Проверяем, что ошибка связана с длиной
    errors = exc_info.value.errors()
    assert len(errors) > 0
    assert any("min_length" in str(error) or "string_too_short" in str(error.get("type", "")) for error in errors)


def test_recommend_request_rejects_too_long_query():
    """
    Проверяет, что слишком длинный запрос отклоняется.

    Запрос с max_length=500 не должен принимать строки длиннее 500 символов.
    """
    # Запрос длиннее 500 символов
    long_query = "А" * 501

    with pytest.raises(ValidationError) as exc_info:
        RecommendRequest(query=long_query)

    # Проверяем, что ошибка связана с длиной
    errors = exc_info.value.errors()
    assert len(errors) > 0
    assert any("max_length" in str(error) or "string_too_long" in str(error.get("type", "")) for error in errors)


def test_recommend_response_creation():
    """
    Проверяет создание RecommendResponse.

    Ответ должен содержать все обязательные поля.
    """
    response = RecommendResponse(
        status="success",
        dishes=[
            {"name": "Борщ", "price": 180, "category": "Супы"},
            {"name": "Салат", "price": 120, "category": "Салаты"},
        ],
        total_price=300,
        message="Рекомендую борщ и салат!",
    )

    assert response.status == "success"
    assert len(response.dishes) == 2
    assert response.dishes[0]["name"] == "Борщ"
    assert response.total_price == 300
    assert response.message == "Рекомендую борщ и салат!"


def test_recommend_response_defaults():
    """
    Проверяет значения по умолчанию в RecommendResponse.

    dishes и total_price должны иметь значения по умолчанию.
    """
    response = RecommendResponse(
        status="fallback",
        message="Сервис временно недоступен",
    )

    assert response.status == "fallback"
    assert response.dishes == []  # По умолчанию пустой список
    assert response.total_price == 0  # По умолчанию 0
    assert response.message == "Сервис временно недоступен"