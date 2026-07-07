"""
Тесты для метода get_menu_by_date репозитория.
RED фаза TDD - тесты пишутся до реализации.
"""

import gc
import tempfile
import time
from datetime import date
from pathlib import Path


def test_get_menu_by_date_found(monkeypatch):
    """
    Проверяет получение существующего меню из базы данных.

    Сохраняет меню, затем получает его по дате и проверяет,
    что данные корректны.
    """
    with tempfile.TemporaryDirectory() as tmp_dir:
        db_path = Path(tmp_dir) / "test.db"
        db_url = f"sqlite:///{db_path}"

        monkeypatch.setenv("DATABASE_URL", db_url)

        import importlib
        import config.settings
        importlib.reload(config.settings)
        
        import database.repository
        importlib.reload(database.repository)
        
        from database.repository import MenuRepository, menu_repository

        repository = MenuRepository()

        try:
            # Тестовые данные
            test_date = date(2026, 7, 8)
            test_dishes = [
                {"name": "Борщ", "price": 180, "category": "Супы"},
                {"name": "Салат Цезарь", "price": 220, "category": "Салаты"}
            ]

            # Сохраняем меню
            save_result = repository.save_menu(test_date, test_dishes)
            assert save_result is True, "Не удалось сохранить тестовое меню"

            # Получаем меню по дате
            result = repository.get_menu_by_date(test_date)

            # Проверяем, что меню найдено
            assert result is not None, "get_menu_by_date() должен вернуть меню, а не None"
            assert isinstance(result, dict), "Результат должен быть словарем"

            # Проверяем, что блюда корректны
            assert "dishes" in result
            assert len(result["dishes"]) == 2
            assert result["dishes"][0]["name"] == "Борщ"
            assert result["dishes"][1]["price"] == 220

        finally:
            repository.engine.dispose()
            menu_repository.engine.dispose()
            gc.collect()
            time.sleep(0.1)


def test_get_menu_by_date_not_found(monkeypatch):
    """
    Проверяет возврат None для несуществующей даты.

    Пытается получить меню на дату, которой нет в базе,
    и проверяет, что возвращается None.
    """
    with tempfile.TemporaryDirectory() as tmp_dir:
        db_path = Path(tmp_dir) / "test.db"
        db_url = f"sqlite:///{db_path}"

        monkeypatch.setenv("DATABASE_URL", db_url)

        import importlib
        import config.settings
        importlib.reload(config.settings)
        
        import database.repository
        importlib.reload(database.repository)
        
        from database.repository import MenuRepository, menu_repository

        repository = MenuRepository()

        try:
            # Пытаемся получить меню на дату, которой нет в БД
            nonexistent_date = date(2020, 1, 1)
            result = repository.get_menu_by_date(nonexistent_date)

            # Проверяем, что возвращается None
            assert result is None, "get_menu_by_date() должен вернуть None для несуществующей даты"

        finally:
            repository.engine.dispose()
            menu_repository.engine.dispose()
            gc.collect()
            time.sleep(0.1)


def test_get_menu_returns_correct_structure(monkeypatch):
    """
    Проверяет структуру возвращаемого словаря.

    Сохраняет меню, получает его и проверяет, что все
    обязательные поля присутствуют и имеют правильные типы.
    """
    with tempfile.TemporaryDirectory() as tmp_dir:
        db_path = Path(tmp_dir) / "test.db"
        db_url = f"sqlite:///{db_path}"

        monkeypatch.setenv("DATABASE_URL", db_url)

        import importlib
        import config.settings
        importlib.reload(config.settings)
        
        import database.repository
        importlib.reload(database.repository)
        
        from database.repository import MenuRepository, menu_repository

        repository = MenuRepository()

        try:
            # Тестовые данные
            test_date = date(2026, 7, 8)
            test_dishes = [
                {"name": "Суп", "price": 150, "category": "Супы", "description": "Горячий суп"}
            ]

            # Сохраняем меню
            save_result = repository.save_menu(test_date, test_dishes)
            assert save_result is True

            # Получаем меню
            result = repository.get_menu_by_date(test_date)

            # Проверяем структуру
            assert result is not None

            # Проверяем наличие всех обязательных полей
            assert "date" in result, "Поле 'date' отсутствует в результате"
            assert "dishes" in result, "Поле 'dishes' отсутствует в результате"
            assert "created_at" in result, "Поле 'created_at' отсутствует в результате"
            assert "updated_at" in result, "Поле 'updated_at' отсутствует в результате"

            # Проверяем типы данных
            assert isinstance(result["date"], str), "Поле 'date' должно быть строкой"
            assert isinstance(result["dishes"], list), "Поле 'dishes' должно быть списком"
            assert isinstance(result["created_at"], str), "Поле 'created_at' должно быть строкой"
            assert isinstance(result["updated_at"], str), "Поле 'updated_at' должно быть строкой"

            # Проверяем, что дата в правильном формате (ISO)
            assert result["date"] == "2026-07-08", f"Дата должна быть '2026-07-08', получено: {result['date']}"

            # Проверяем, что блюда содержат все поля из исходных данных
            assert len(result["dishes"]) == 1
            dish = result["dishes"][0]
            assert dish["name"] == "Суп"
            assert dish["price"] == 150
            assert dish["category"] == "Супы"
            assert dish["description"] == "Горячий суп"

            # Проверяем, что created_at и updated_at не пустые
            assert len(result["created_at"]) > 0, "Поле 'created_at' не должно быть пустым"
            assert len(result["updated_at"]) > 0, "Поле 'updated_at' не должно быть пустым"

        finally:
            repository.engine.dispose()
            menu_repository.engine.dispose()
            gc.collect()
            time.sleep(0.1)