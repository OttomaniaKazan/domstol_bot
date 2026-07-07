"""
Тесты для инициализации репозитория базы данных.
RED фаза TDD - тесты пишутся до реализации.
"""

import gc
import tempfile
import time
from pathlib import Path

from sqlalchemy import inspect, text
from sqlalchemy.orm import Session


def test_repository_initialization(monkeypatch):
    """
    Проверяет корректность инициализации репозитория.

    Создает репозиторий с временной базой данных и проверяет,
    что все необходимые атрибуты инициализированы.
    """
    with tempfile.TemporaryDirectory() as tmp_dir:
        db_path = Path(tmp_dir) / "test.db"
        db_url = f"sqlite:///{db_path}"

        # Устанавливаем DATABASE_URL через переменную окружения
        monkeypatch.setenv("DATABASE_URL", db_url)

        # Импортируем после установки переменной окружения
        import importlib
        import config.settings
        importlib.reload(config.settings)
        
        import database.repository
        importlib.reload(database.repository)
        
        from database.repository import MenuRepository, menu_repository

        # Создаем репозиторий
        repository = MenuRepository()

        # Проверяем наличие атрибутов
        assert hasattr(repository, "database_url")
        assert hasattr(repository, "engine")
        assert hasattr(repository, "SessionLocal")

        # Проверяем, что database_url сохранен корректно
        assert repository.database_url == db_url

        # Проверяем, что engine создан
        assert repository.engine is not None

        # Проверяем, что SessionLocal - это фабрика сессий
        assert repository.SessionLocal is not None

        # Закрываем engine репозитория перед удалением временного каталога
        repository.engine.dispose()
        
        # Закрываем engine глобального menu_repository
        menu_repository.engine.dispose()
        
        # Принудительная сборка мусора для освобождения файлов
        gc.collect()
        time.sleep(0.1)


def test_create_tables(monkeypatch):
    """
    Проверяет, что таблицы создаются автоматически при инициализации.

    После создания репозитория в базе данных должна существовать
    таблица menu с правильными колонками.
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

        # Создаем репозиторий
        repository = MenuRepository()

        # Используем inspector для проверки структуры БД
        inspector = inspect(repository.engine)

        # Проверяем, что таблица menu существует
        tables = inspector.get_table_names()
        assert "menu" in tables, f"Таблица menu не найдена. Доступные таблицы: {tables}"

        # Проверяем колонки таблицы menu
        columns = inspector.get_columns("menu")
        column_names = {col["name"] for col in columns}

        expected_columns = {"id", "menu_date", "dishes_json", "created_at", "updated_at"}
        assert column_names == expected_columns, (
            f"Ожидаемые колонки: {expected_columns}, получено: {column_names}"
        )

        # Закрываем engine репозитория перед удалением временного каталога
        repository.engine.dispose()
        
        # Закрываем engine глобального menu_repository
        menu_repository.engine.dispose()
        
        # Принудительная сборка мусора
        gc.collect()
        time.sleep(0.1)


def test_get_session(monkeypatch):
    """
    Проверяет, что метод get_session возвращает рабочую сессию.

    Сессия должна быть экземпляром SQLAlchemy Session и позволять
    выполнять запросы к базе данных.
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

        # Получаем сессию
        session = repository.get_session()

        try:
            # Проверяем, что это сессия SQLAlchemy
            assert isinstance(session, Session), (
                f"get_session() должен возвращать Session, получено: {type(session)}"
            )

            # Проверяем, что сессия активна и может выполнять запросы
            result = session.execute(text("SELECT 1"))
            assert result is not None

            # Проверяем, что результат корректный
            value = result.scalar()
            assert value == 1

        finally:
            # Закрываем сессию
            session.close()
            # Закрываем engine репозитория перед удалением временного каталога
            repository.engine.dispose()
            
            # Закрываем engine глобального menu_repository
            menu_repository.engine.dispose()
            
            # Принудительная сборка мусора
            gc.collect()
            time.sleep(0.1)