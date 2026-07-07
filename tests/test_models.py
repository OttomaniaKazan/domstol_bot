"""
Тесты для SQLAlchemy модели Menu.
RED фаза TDD - тесты пишутся до реализации.
"""

from sqlalchemy import Date, Integer, String, Text

from database.models import Menu


def test_menu_model_table_name():
    """
    Проверяет, что имя таблицы соответствует спецификации "menu".
    """
    assert Menu.__tablename__ == "menu"


def test_menu_model_fields():
    """
    Проверяет наличие всех обязательных полей в модели.
    """
    expected_fields = {"id", "menu_date", "dishes_json", "created_at", "updated_at"}
    actual_fields = set(Menu.__table__.columns.keys())

    assert actual_fields == expected_fields, (
        f"Ожидаемые поля: {expected_fields}, получено: {actual_fields}"
    )


def test_menu_model_field_types():
    """
    Проверяет типы и основные атрибуты полей модели.
    """
    columns = Menu.__table__.columns

    # id: Integer, primary_key=True
    assert isinstance(columns["id"].type, Integer)
    assert columns["id"].primary_key is True
    assert columns["id"].autoincrement is True

    # menu_date: Date, nullable=False, unique=True
    assert isinstance(columns["menu_date"].type, Date)
    assert columns["menu_date"].nullable is False
    assert columns["menu_date"].unique is True

    # dishes_json: Text, nullable=False
    assert isinstance(columns["dishes_json"].type, Text)
    assert columns["dishes_json"].nullable is False

    # created_at: String, nullable=False
    assert isinstance(columns["created_at"].type, String)
    assert columns["created_at"].nullable is False

    # updated_at: String, nullable=False
    assert isinstance(columns["updated_at"].type, String)
    assert columns["updated_at"].nullable is False


def test_menu_model_repr():
    """
    Проверяет, что метод __repr__ возвращает строку с ожидаемой структурой.
    """
    # Создаем экземпляр без сохранения в БД
    menu_instance = Menu(
        menu_date="2026-07-08",
        dishes_json='[{"name": "Борщ", "price": 180}]',
        created_at="2026-07-08 10:00:00",
        updated_at="2026-07-08 10:00:00"
    )

    repr_output = repr(menu_instance)
    assert "Menu" in repr_output
    assert "2026-07-08" in repr_output
    assert "created_at" in repr_output