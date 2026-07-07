"""
Тесты для метода save_menu репозитория.
RED фаза TDD - тесты пишутся до реализации.
"""

import gc
import json
import tempfile
import time
from datetime import date
from pathlib import Path
from unittest.mock import patch

from database.repository import MenuRepository


def test_save_new_menu(monkeypatch):
    """
    Проверяет сохранение нового меню в базу данных.

    Создает репозиторий, сохраняет меню на определенную дату
    и проверяет, что оно корректно сохранено.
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
                {"name": "Салат Цезарь", "price": 220, "category": "Салаты"},
                {"name": "Кофе", "price": 120, "category": "Напитки"}
            ]

            # Сохраняем меню
            result = repository.save_menu(test_date, test_dishes)

            # Проверяем, что сохранение успешно
            assert result is True, "save_menu() должен вернуть True при успешном сохранении"

            # Проверяем, что меню действительно сохранено в БД
            session = repository.get_session()
            try:
                from database.models import Menu
                saved_menu = session.query(Menu).filter(
                    Menu.menu_date == test_date
                ).first()

                assert saved_menu is not None, "Меню не найдено в базе данных"
                assert saved_menu.menu_date == test_date
                assert saved_menu.created_at is not None
                assert saved_menu.updated_at is not None

                # Проверяем, что dishes_json содержит корректные данные
                saved_dishes = json.loads(saved_menu.dishes_json)
                assert len(saved_dishes) == 3
                assert saved_dishes[0]["name"] == "Борщ"
                assert saved_dishes[1]["price"] == 220

            finally:
                session.close()

        finally:
            repository.engine.dispose()
            menu_repository.engine.dispose()
            gc.collect()
            time.sleep(0.1)


def test_save_menu_updates_existing(monkeypatch):
    """
    Проверяет обновление существующего меню.

    Сохраняет меню, затем сохраняет другое меню на ту же дату
    и проверяет, что старое меню обновилось.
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
            test_date = date(2026, 7, 8)

            # Первое меню
            first_dishes = [
                {"name": "Борщ", "price": 180, "category": "Супы"}
            ]

            # Сохраняем первое меню
            result1 = repository.save_menu(test_date, first_dishes)
            assert result1 is True

            # Получаем created_at первого меню
            session = repository.get_session()
            try:
                from database.models import Menu
                first_menu = session.query(Menu).filter(
                    Menu.menu_date == test_date
                ).first()
                first_created_at = first_menu.created_at
                first_updated_at = first_menu.updated_at
            finally:
                session.close()

            # Второе меню (обновление)
            second_dishes = [
                {"name": "Щи", "price": 150, "category": "Супы"},
                {"name": "Салат", "price": 200, "category": "Салаты"}
            ]

            # Сохраняем второе меню на ту же дату
            result2 = repository.save_menu(test_date, second_dishes)
            assert result2 is True

            # Проверяем, что меню обновилось
            session = repository.get_session()
            try:
                updated_menu = session.query(Menu).filter(
                    Menu.menu_date == test_date
                ).first()

                assert updated_menu is not None

                # Проверяем, что dishes_json обновился
                saved_dishes = json.loads(updated_menu.dishes_json)
                assert len(saved_dishes) == 2
                assert saved_dishes[0]["name"] == "Щи"

                # Проверяем, что created_at не изменился
                assert updated_menu.created_at == first_created_at

                # Проверяем, что updated_at изменился (или остался тем же, если обновление очень быстрое)
                assert updated_menu.updated_at >= first_updated_at

            finally:
                session.close()

        finally:
            repository.engine.dispose()
            menu_repository.engine.dispose()
            gc.collect()
            time.sleep(0.1)


def test_save_menu_handles_error(monkeypatch):
    """
    Проверяет обработку ошибок при сохранении меню.

    Симулирует ошибку в базе данных и проверяет, что метод
    возвращает False и не ломает репозиторий.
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
            test_date = date(2026, 7, 8)
            test_dishes = [{"name": "Борщ", "price": 180}]

            # Симулируем ошибку через mock
            original_get_session = repository.get_session

            def mock_get_session_with_error():
                session = original_get_session()
                
                def commit_with_error():
                    raise Exception("Simulated database error")

                session.commit = commit_with_error
                return session

            with patch.object(repository, 'get_session', side_effect=mock_get_session_with_error):
                # Пытаемся сохранить меню
                result = repository.save_menu(test_date, test_dishes)

                # Проверяем, что метод вернул False при ошибке
                assert result is False, "save_menu() должен вернуть False при ошибке"

            # Проверяем, что репозиторий продолжает работать после ошибки
            result_after_error = repository.save_menu(test_date, test_dishes)
            assert result_after_error is True, "Репозиторий должен работать после ошибки"

        finally:
            repository.engine.dispose()
            menu_repository.engine.dispose()
            gc.collect()
            time.sleep(0.1)