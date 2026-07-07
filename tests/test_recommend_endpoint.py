"""
Тесты для эндпоинта /recommend.
RED фаза TDD - тесты пишутся до реализации.
"""

import pytest
from unittest.mock import Mock, patch
from fastapi.testclient import TestClient


def test_recommend_endpoint_returns_200(monkeypatch):
    """
    Проверяет, что эндпоинт /recommend возвращает HTTP 200.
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

    # Мокаем сервис
    with patch("api.main.RecommendationService") as mock_service_class:
        mock_service = Mock()
        mock_service.process_request.return_value = {
            "success": True,
            "message": "Рекомендую борщ!",
            "dishes": [],
            "total_price": 0,
            "source": "llm",
        }
        mock_service_class.return_value = mock_service

        # Перезагружаем приложение с моком
        importlib.reload(api.main)
        from api.main import app, recommendation_service
        
        # Устанавливаем мок как глобальный сервис
        api.main.recommendation_service = mock_service

        client = TestClient(app)
        response = client.post("/recommend", json={"query": "Что посоветуешь?"})

        assert response.status_code == 200


def test_recommend_endpoint_returns_dishes(monkeypatch):
    """
    Проверяет, что эндпоинт возвращает блюда в ответе.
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

    # Мокаем сервис с fallback-ответом
    with patch("api.main.RecommendationService") as mock_service_class:
        mock_service = Mock()
        mock_service.process_request.return_value = {
            "success": False,
            "message": "Сервис временно недоступен",
            "dishes": [
                {"name": "Борщ", "price": 180, "category": "Супы", "description": ""},
                {"name": "Салат", "price": 120, "category": "Салаты", "description": ""},
            ],
            "total_price": 300,
            "source": "fallback",
        }
        mock_service_class.return_value = mock_service

        importlib.reload(api.main)
        from api.main import app
        
        api.main.recommendation_service = mock_service

        client = TestClient(app)
        response = client.post("/recommend", json={"query": "Что посоветуешь?"})

        assert response.status_code == 200
        data = response.json()
        
        assert data["status"] == "fallback"
        assert len(data["dishes"]) == 2
        assert data["dishes"][0]["name"] == "Борщ"
        assert data["total_price"] == 300
        assert "недоступен" in data["message"].lower()


def test_recommend_endpoint_validates_input(monkeypatch):
    """
    Проверяет валидацию входных данных.

    Пустой запрос должен возвращать HTTP 422.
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
    
    # Пустой запрос
    response = client.post("/recommend", json={"query": ""})
    assert response.status_code == 422

    # Слишком длинный запрос
    long_query = "А" * 501
    response = client.post("/recommend", json={"query": long_query})
    assert response.status_code == 422

    # Отсутствие поля query
    response = client.post("/recommend", json={})
    assert response.status_code == 422


def test_recommend_endpoint_handles_service_error(monkeypatch):
    """
    Проверяет обработку ошибок сервиса.

    При ошибке сервиса должен возвращаться HTTP 500.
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

    # Мокаем сервис с ошибкой
    with patch("api.main.RecommendationService") as mock_service_class:
        mock_service = Mock()
        mock_service.process_request.side_effect = Exception("Service error")
        mock_service_class.return_value = mock_service

        importlib.reload(api.main)
        from api.main import app
        
        api.main.recommendation_service = mock_service

        client = TestClient(app)
        response = client.post("/recommend", json={"query": "Что посоветуешь?"})

        assert response.status_code == 500
        data = response.json()
        assert "detail" in data


def test_recommend_endpoint_calls_service(monkeypatch):
    """
    Проверяет, что эндпоинт вызывает сервис с правильным запросом.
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

    # Мокаем сервис
    with patch("api.main.RecommendationService") as mock_service_class:
        mock_service = Mock()
        mock_service.process_request.return_value = {
            "success": True,
            "message": "Ответ",
            "dishes": [],
            "total_price": 0,
            "source": "llm",
        }
        mock_service_class.return_value = mock_service

        importlib.reload(api.main)
        from api.main import app
        
        api.main.recommendation_service = mock_service

        client = TestClient(app)
        response = client.post("/recommend", json={"query": "Что посоветуешь на обед?"})

        # Проверяем, что сервис был вызван с правильным запросом
        mock_service.process_request.assert_called_once_with("Что посоветуешь на обед?")