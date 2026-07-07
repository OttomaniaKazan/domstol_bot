"""
Тесты для FastAPI приложения.
RED фаза TDD - тесты пишутся до реализации.
"""

import pytest
from fastapi.testclient import TestClient


def test_app_creation(monkeypatch):
    """
    Проверяет создание FastAPI приложения.

    Приложение должно быть создано с правильными метаданными.
    """
    # Устанавливаем обязательные переменные окружения
    monkeypatch.setenv("GIGACHAT_CLIENT_ID", "test_client_id")
    monkeypatch.setenv("GIGACHAT_AUTH_KEY", "test_auth_key")
    monkeypatch.setenv("MAX_BOT_TOKEN", "test_bot_token")

    # Перезагружаем модули
    import importlib
    import config.settings
    importlib.reload(config.settings)

    import api.main
    importlib.reload(api.main)

    from api.main import app

    # Проверяем, что приложение создано
    assert app is not None

    # Проверяем метаданные
    assert app.title == "Menu Recommender API"
    assert app.version == "1.0.0"


def test_root_endpoint(monkeypatch):
    """
    Проверяет работу корневого эндпоинта.
    """
    monkeypatch.setenv("GIGACHAT_CLIENT_ID", "test_client_id")
    monkeypatch.setenv("GIGACHAT_AUTH_KEY", "test_auth_key")
    monkeypatch.setenv("MAX_BOT_TOKEN", "test_bot_token")

    import importlib
    import config.settings
    importlib.reload(config.settings)

    import api.main
    importlib.reload(api.main)

    from api.main import app

    client = TestClient(app)
    response = client.get("/")

    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ok"
    assert "Menu Recommender API" in data["message"]


def test_health_endpoint(monkeypatch):
    """
    Проверяет работу health check эндпоинта.
    """
    monkeypatch.setenv("GIGACHAT_CLIENT_ID", "test_client_id")
    monkeypatch.setenv("GIGACHAT_AUTH_KEY", "test_auth_key")
    monkeypatch.setenv("MAX_BOT_TOKEN", "test_bot_token")

    import importlib
    import config.settings
    importlib.reload(config.settings)

    import api.main
    importlib.reload(api.main)

    from api.main import app

    client = TestClient(app)
    response = client.get("/health")

    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "healthy"
    assert data["service"] == "menu_recommender"