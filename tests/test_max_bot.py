"""
Тесты для бота MAX.
RED фаза TDD - тесты пишутся до реализации.
"""

import pytest
from unittest.mock import Mock, patch


# =============================================================================
# Шаг 7.1: Тесты инициализации бота
# =============================================================================

def test_bot_initialization(monkeypatch):
    """
    Проверяет корректность инициализации бота.

    Бот должен использовать URL из settings по умолчанию
    или принимать пользовательский URL.
    """
    monkeypatch.setenv("GIGACHAT_CLIENT_ID", "test_client_id")
    monkeypatch.setenv("GIGACHAT_AUTH_KEY", "test_auth_key")
    monkeypatch.setenv("MAX_BOT_TOKEN", "test_bot_token")

    import importlib
    import config.settings
    importlib.reload(config.settings)

    from bot.max_bot import MaxBot

    # Создаем бота с пользовательским URL
    bot = MaxBot(api_url="http://localhost:8000")

    assert bot.api_url == "http://localhost:8000"
    assert bot.max_client is None


def test_bot_initialization_with_defaults(monkeypatch):
    """
    Проверяет, что бот использует значения из settings по умолчанию.
    """
    monkeypatch.setenv("GIGACHAT_CLIENT_ID", "test_client_id")
    monkeypatch.setenv("GIGACHAT_AUTH_KEY", "test_auth_key")
    monkeypatch.setenv("MAX_BOT_TOKEN", "test_bot_token")
    monkeypatch.setenv("API_HOST", "test-api")
    monkeypatch.setenv("API_PORT", "8000")

    import importlib
    import config.settings
    importlib.reload(config.settings)

    # Перезагружаем модуль бота, чтобы он подхватил новые настройки
    import bot.max_bot
    importlib.reload(bot.max_bot)

    from bot.max_bot import MaxBot

    bot = MaxBot()

    assert bot.api_url == "http://test-api:8000"


# =============================================================================
# Шаг 7.2: Тесты обработки сообщений
# =============================================================================

@patch("bot.max_bot.requests.post")
def test_handle_message_calls_api(mock_post, monkeypatch):
    """
    Проверяет, что _handle_message отправляет запрос к API.
    """
    monkeypatch.setenv("GIGACHAT_CLIENT_ID", "test_client_id")
    monkeypatch.setenv("GIGACHAT_AUTH_KEY", "test_auth_key")
    monkeypatch.setenv("MAX_BOT_TOKEN", "test_bot_token")

    import importlib
    import config.settings
    importlib.reload(config.settings)

    from bot.max_bot import MaxBot

    # Мокаем ответ API
    mock_response = Mock()
    mock_response.status_code = 200
    mock_response.json.return_value = {
        "status": "success",
        "message": "Рекомендую борщ!",
        "dishes": [],
        "total_price": 0,
    }
    mock_response.raise_for_status = Mock()
    mock_post.return_value = mock_response

    bot = MaxBot(api_url="http://localhost:8000")
    result = bot._handle_message("Что посоветуешь?", "user123")

    # Проверяем, что запрос был отправлен
    mock_post.assert_called_once()
    call_args = mock_post.call_args

    assert call_args[0][0] == "http://localhost:8000/recommend"
    assert call_args[1]["json"] == {"query": "Что посоветуешь?"}

    # Проверяем результат
    assert "Рекомендую борщ!" in result


@patch("bot.max_bot.requests.post")
def test_handle_message_returns_formatted_response(mock_post, monkeypatch):
    """
    Проверяет, что _handle_message возвращает отформатированный ответ.
    """
    monkeypatch.setenv("GIGACHAT_CLIENT_ID", "test_client_id")
    monkeypatch.setenv("GIGACHAT_AUTH_KEY", "test_auth_key")
    monkeypatch.setenv("MAX_BOT_TOKEN", "test_bot_token")

    import importlib
    import config.settings
    importlib.reload(config.settings)

    from bot.max_bot import MaxBot

    # Мокаем ответ API с fallback
    mock_response = Mock()
    mock_response.status_code = 200
    mock_response.json.return_value = {
        "status": "fallback",
        "message": "Сервис временно недоступен",
        "dishes": [
            {"name": "Борщ", "price": 180, "category": "Супы", "description": "С мясом"},
        ],
        "total_price": 180,
    }
    mock_response.raise_for_status = Mock()
    mock_post.return_value = mock_response

    bot = MaxBot(api_url="http://localhost:8000")
    result = bot._handle_message("Что посоветуешь?", "user123")

    # Проверяем, что ответ содержит блюдо
    assert "Борщ" in result
    assert "180" in result


@patch("bot.max_bot.requests.post")
def test_handle_message_handles_timeout(mock_post, monkeypatch):
    """
    Проверяет обработку таймаута при запросе к API.
    """
    monkeypatch.setenv("GIGACHAT_CLIENT_ID", "test_client_id")
    monkeypatch.setenv("GIGACHAT_AUTH_KEY", "test_auth_key")
    monkeypatch.setenv("MAX_BOT_TOKEN", "test_bot_token")

    import importlib
    import config.settings
    importlib.reload(config.settings)

    import requests
    from bot.max_bot import MaxBot

    # Мокаем таймаут
    mock_post.side_effect = requests.exceptions.Timeout("Timeout")

    bot = MaxBot(api_url="http://localhost:8000")
    result = bot._handle_message("Что посоветуешь?", "user123")

    # Проверяем, что вернулось сообщение об ошибке
    assert "недоступен" in result.lower() or "попробуйте" in result.lower()


# =============================================================================
# Шаг 7.3: Тесты форматирования ответа
# =============================================================================

def test_format_response_includes_dishes(monkeypatch):
    """
    Проверяет, что форматированный ответ содержит блюда.
    """
    monkeypatch.setenv("GIGACHAT_CLIENT_ID", "test_client_id")
    monkeypatch.setenv("GIGACHAT_AUTH_KEY", "test_auth_key")
    monkeypatch.setenv("MAX_BOT_TOKEN", "test_bot_token")

    import importlib
    import config.settings
    importlib.reload(config.settings)

    from bot.max_bot import MaxBot

    bot = MaxBot()

    data = {
        "status": "fallback",
        "dishes": [
            {"name": "Борщ", "price": 180, "category": "Супы", "description": "С мясом"},
            {"name": "Салат", "price": 120, "category": "Салаты", "description": "Овощной"},
        ],
        "total_price": 300,
        "message": "",
    }

    result = bot._format_response(data)

    # Проверяем, что блюда включены
    assert "Борщ" in result
    assert "Салат" in result
    assert "180" in result
    assert "120" in result
    assert "Супы" in result
    assert "Салаты" in result


def test_format_response_includes_total_price(monkeypatch):
    """
    Проверяет, что форматированный ответ содержит итоговую стоимость.
    """
    monkeypatch.setenv("GIGACHAT_CLIENT_ID", "test_client_id")
    monkeypatch.setenv("GIGACHAT_AUTH_KEY", "test_auth_key")
    monkeypatch.setenv("MAX_BOT_TOKEN", "test_bot_token")

    import importlib
    import config.settings
    importlib.reload(config.settings)

    from bot.max_bot import MaxBot

    bot = MaxBot()

    data = {
        "status": "fallback",
        "dishes": [
            {"name": "Блюдо 1", "price": 100, "category": "Тест", "description": ""},
            {"name": "Блюдо 2", "price": 200, "category": "Тест", "description": ""},
        ],
        "total_price": 300,
        "message": "",
    }

    result = bot._format_response(data)

    # Проверяем, что итоговая стоимость включена
    assert "300" in result
    assert "руб" in result.lower()


def test_format_response_success_with_message(monkeypatch):
    """
    Проверяет, что при status=success используется message от LLM.
    """
    monkeypatch.setenv("GIGACHAT_CLIENT_ID", "test_client_id")
    monkeypatch.setenv("GIGACHAT_AUTH_KEY", "test_auth_key")
    monkeypatch.setenv("MAX_BOT_TOKEN", "test_bot_token")

    import importlib
    import config.settings
    importlib.reload(config.settings)

    from bot.max_bot import MaxBot

    bot = MaxBot()

    data = {
        "status": "success",
        "dishes": [],
        "total_price": 0,
        "message": "Рекомендую борщ и салат!",
    }

    result = bot._format_response(data)

    # Проверяем, что используется message от LLM
    assert result == "Рекомендую борщ и салат!"


# =============================================================================
# Шаг 7.5: Тесты команд бота
# =============================================================================

def test_handle_command_start(monkeypatch):
    """
    Проверяет обработку команды /start.
    """
    monkeypatch.setenv("GIGACHAT_CLIENT_ID", "test_client_id")
    monkeypatch.setenv("GIGACHAT_AUTH_KEY", "test_auth_key")
    monkeypatch.setenv("MAX_BOT_TOKEN", "test_bot_token")

    import importlib
    import config.settings
    importlib.reload(config.settings)

    from bot.max_bot import MaxBot

    bot = MaxBot()
    result = bot.handle_command("/start", "user123")

    assert "Привет" in result or "помощник" in result.lower()
    assert "столов" in result.lower()


def test_handle_command_help(monkeypatch):
    """
    Проверяет обработку команды /help.
    """
    monkeypatch.setenv("GIGACHAT_CLIENT_ID", "test_client_id")
    monkeypatch.setenv("GIGACHAT_AUTH_KEY", "test_auth_key")
    monkeypatch.setenv("MAX_BOT_TOKEN", "test_bot_token")

    import importlib
    import config.settings
    importlib.reload(config.settings)

    from bot.max_bot import MaxBot

    bot = MaxBot()
    result = bot.handle_command("/help", "user123")

    assert "/start" in result
    assert "/help" in result
    assert "/menu" in result


@patch("bot.max_bot.requests.post")
def test_handle_command_menu(mock_post, monkeypatch):
    """
    Проверяет обработку команды /menu.
    """
    monkeypatch.setenv("GIGACHAT_CLIENT_ID", "test_client_id")
    monkeypatch.setenv("GIGACHAT_AUTH_KEY", "test_auth_key")
    monkeypatch.setenv("MAX_BOT_TOKEN", "test_bot_token")

    import importlib
    import config.settings
    importlib.reload(config.settings)

    from bot.max_bot import MaxBot

    # Мокаем ответ API
    mock_response = Mock()
    mock_response.status_code = 200
    mock_response.json.return_value = {
        "status": "success",
        "message": "Вот рекомендации из меню",
        "dishes": [],
        "total_price": 0,
    }
    mock_response.raise_for_status = Mock()
    mock_post.return_value = mock_response

    bot = MaxBot(api_url="http://localhost:8000")
    result = bot.handle_command("/menu", "user123")

    # Проверяем, что был вызван API
    mock_post.assert_called_once()
    assert "рекомендации" in result.lower() or "меню" in result.lower()


def test_handle_command_unknown(monkeypatch):
    """
    Проверяет обработку неизвестной команды.
    """
    monkeypatch.setenv("GIGACHAT_CLIENT_ID", "test_client_id")
    monkeypatch.setenv("GIGACHAT_AUTH_KEY", "test_auth_key")
    monkeypatch.setenv("MAX_BOT_TOKEN", "test_bot_token")

    import importlib
    import config.settings
    importlib.reload(config.settings)

    from bot.max_bot import MaxBot

    bot = MaxBot()
    result = bot.handle_command("/unknown", "user123")

    assert "неизвестная" in result.lower() or "/help" in result