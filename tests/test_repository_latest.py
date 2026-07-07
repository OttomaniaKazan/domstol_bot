"""
Тесты для метода get_latest_menu репозитория.
RED фаза TDD - тесты пишутся до реализации.
"""

import gc
import tempfile
import time
from datetime import date
from pathlib import Path


def test_get_latest_menu_exists(monkeypatch):
    """
    Проверяет получение самого свежего меню из базы данных.

    Сохраняет несколько меню на разные даты, затем вызывает
    get_latest_menu() и проверяет, что возвращается самое свежее.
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
            # Сохраняем меню на разные даты (вразнобой, не по порядку)
            dishes_1 = [{"name": "Борщ", "price": 180}]
            dishes_2 = [{"name": "Щи", "price": 150}]
            dishes_3 = [{"name": "Суп-пюре", "price": 200}]

            # Сохраняем вразнобой: сначала старая дата, потом новая, потом средняя
            repository.save_menu(date(2026, 7, 5), dishes_1)
            repository.save_menu(date(2026, 7, 8), dishes_2)  # самая свежая
            repository.save_menu(date(2026, 7, 6), dishes_3)

            # Получаем самое свежее меню
            result = repository.get_latest_menu()

            # Проверяем, что меню найдено
            assert result is not None, "get_latest_menu() не должен вернуть None при наличии данных"
            assert isinstance(result, dict), "Результат должен быть словарем"

            # Проверяем, что вернулось именно самое свежее меню (2026-07-08)
            assert result["date"] == "2026-07-08", (
                f"Должно вернуться меню на 2026-07-08, получено: {result['date']}"
            )

            # Проверяем содержимое
            assert len(result["dishes"]) == 1
            assert result["dishes"][0]["name"] == "Щи"
            assert result["dishes"][0]["price"] == 150

            # Проверяем наличие всех обязательных полей
            assert "created_at" in result
            assert "updated_at" in result

        finally:
            repository.engine.dispose()
            menu_repository.engine.dispose()
            gc.collect()
            time.sleep(0.1)


def test_get_latest_menu_empty_database(monkeypatch):
    """
    Проверяет возврат None для пустой базы данных.

    Создает репозиторий без сохранения данных и проверяет,
    что get_latest_menu() возвращает None.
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

        # Создаем репозиторий (таблицы создадутся, но данных не будет)
        repository = MenuRepository()

        try:
            # Пытаемся получить самое свежее меню из пустой БД
            result = repository.get_latest_menu()

            # Проверяем, что возвращается None
            assert result is None, (
                "get_latest_menu() должен вернуть None для пустой базы данных"
            )

        finally:
            repository.engine.dispose()
            menu_repository.engine.dispose()
            gc.collect()
            time.sleep(0.1)