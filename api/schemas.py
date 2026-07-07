"""
Pydantic-схемы для валидации HTTP API.

Определяют структуру запросов и ответов для эндпоинтов FastAPI.
"""

from typing import Dict, List

from pydantic import BaseModel, Field


class RecommendRequest(BaseModel):
    """
    Схема запроса для получения рекомендаций.

    Атрибуты:
        query: текстовый запрос пользователя (1-500 символов)
    """

    query: str = Field(
        ...,
        min_length=1,
        max_length=500,
        description="Текстовый запрос пользователя (например, 'Что посоветуешь на обед?')",
        examples=["Что посоветуешь на обед?", "Что есть вегетарианского?"],
    )


class RecommendResponse(BaseModel):
    """
    Схема ответа с рекомендациями.

    Атрибуты:
        status: статус ответа ("success" или "fallback")
        dishes: список рекомендованных блюд
        total_price: общая стоимость блюд в рублях
        message: текстовое сообщение от LLM или fallback
    """

    status: str = Field(
        ...,
        description="Статус ответа: 'success' (LLM ответил) или 'fallback' (упрощенный ответ)",
        examples=["success", "fallback"],
    )
    dishes: List[Dict] = Field(
        default_factory=list,
        description="Список рекомендованных блюд",
        examples=[
            [
                {"name": "Борщ", "price": 180, "category": "Супы"},
                {"name": "Салат Цезарь", "price": 220, "category": "Салаты"},
            ]
        ],
    )
    total_price: int = Field(
        default=0,
        description="Общая стоимость рекомендованных блюд в рублях",
        examples=[400],
    )
    message: str = Field(
        ...,
        description="Текстовое сообщение с рекомендациями или объяснением",
        examples=["Рекомендую борщ и салат Цезарь на обед!"],
    )