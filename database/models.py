"""
SQLAlchemy модели для базы данных меню.

Содержит определение таблицы menu, в которой хранится
актуальное меню столовой с привязкой к дате.
"""

from sqlalchemy import Column, Date, Integer, Text, String
from sqlalchemy.orm import declarative_base


# Базовый класс для всех моделей SQLAlchemy
Base = declarative_base()


class Menu(Base):
    """
    Модель таблицы menu.

    Хранит меню столовой на определенную дату.
    Используется для кеширования меню с TTL = 1 день.

    Поля:
        id: первичный ключ (автоинкремент)
        menu_date: дата меню (уникальная, проиндексирована)
        dishes_json: список блюд в формате JSON
        created_at: дата создания записи
        updated_at: дата последнего обновления записи
    """

    __tablename__ = "menu"

    # Первичный ключ - автоинкрементное целое число
    id = Column(
        Integer,
        primary_key=True,
        autoincrement=True,
        comment="Первичный ключ",
    )

    # Дата меню - уникальная, проиндексирована для быстрого поиска
    menu_date = Column(
        Date,
        nullable=False,
        unique=True,
        index=True,
        comment="Дата меню (уникальная, для кеширования по дню)",
    )

    # Список блюд в формате JSON-строки
    dishes_json = Column(
        Text,
        nullable=False,
        comment="Список блюд в формате JSON",
    )

    # Дата и время создания записи (строка для совместимости)
    created_at = Column(
        String,
        nullable=False,
        comment="Дата создания записи",
    )

    # Дата и время последнего обновления записи
    updated_at = Column(
        String,
        nullable=False,
        comment="Дата последнего обновления записи",
    )

    def __repr__(self) -> str:
        """
        Строковое представление объекта Menu.

        Используется для удобного отображения в логах и отладке.
        """
        return (
            f"<Menu(id={self.id}, "
            f"menu_date='{self.menu_date}', "
            f"dishes_count={len(self.dishes_json) if self.dishes_json else 0}, "
            f"created_at='{self.created_at}', "
            f"updated_at='{self.updated_at}')>"
        )

    def __str__(self) -> str:
        """
        Человекочитаемое строковое представление.
        """
        return f"Menu on {self.menu_date} (id={self.id})"