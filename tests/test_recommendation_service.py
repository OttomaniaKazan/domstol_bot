"""
Тесты для сервиса рекомендаций.
RED фаза TDD - тесты пишутся до реализации.
"""

import pytest
from unittest.mock import Mock, patch
from datetime import date


# =============================================================================
# Шаг 5.1: Тесты инициализации сервиса
# =============================================================================

def test_recommendation_service_initialization(monkeypatch):
    """
    Проверяет корректность инициализации сервиса.

    Сервис должен принимать зависимости через конструктор
    и использовать их для работы.
    """
    # Устанавливаем обязательные переменные окружения
    monkeypatch.setenv("GIGACHAT_CLIENT_ID", "test_client_id")
    monkeypatch.setenv("GIGACHAT_AUTH_KEY", "test_auth_key")
    monkeypatch.setenv("MAX_BOT_TOKEN", "test_bot_token")

    # Перезагружаем модули
    import importlib
    import config.settings
    importlib.reload(config.settings)

    # Мокаем зависимости
    mock_repository = Mock()
    mock_parser = Mock()
    mock_llm = Mock()

    # Импортируем сервис
    from services.recommendation_service import RecommendationService

    # Создаем сервис с моками
    service = RecommendationService(
        repository=mock_repository,
        parser=mock_parser,
        llm=mock_llm,
    )

    # Проверяем, что зависимости сохранены
    assert service.repository is mock_repository
    assert service.parser is mock_parser
    assert service.llm_client is mock_llm


# =============================================================================
# Шаг 5.2: Тесты проверки актуальности меню
# =============================================================================

def test_ensure_menu_uses_cache(monkeypatch):
    """
    Проверяет, что сервис использует кеш при наличии меню в БД.

    Если меню на текущую дату есть в базе данных,
    сервис должен вернуть его без вызова парсера.
    """
    monkeypatch.setenv("GIGACHAT_CLIENT_ID", "test_client_id")
    monkeypatch.setenv("GIGACHAT_AUTH_KEY", "test_auth_key")
    monkeypatch.setenv("MAX_BOT_TOKEN", "test_bot_token")

    import importlib
    import config.settings
    importlib.reload(config.settings)

    from services.recommendation_service import RecommendationService

    # Мокаем зависимости
    mock_repository = Mock()
    mock_parser = Mock()
    mock_llm = Mock()

    # Настраиваем mock: меню есть в кеше
    cached_menu = {
        "date": date.today().isoformat(),
        "dishes": [
            {"name": "Борщ", "price": 180, "category": "Супы", "description": "С мясом"}
        ],
        "created_at": "2026-07-08T10:00:00",
        "updated_at": "2026-07-08T10:00:00",
    }
    mock_repository.get_menu_by_date.return_value = cached_menu

    # Создаем сервис
    service = RecommendationService(
        repository=mock_repository,
        parser=mock_parser,
        llm=mock_llm,
    )

    # Вызываем метод
    result = service._ensure_menu_is_actual()

    # Проверяем, что меню получено из кеша
    assert result == cached_menu
    assert result["dishes"][0]["name"] == "Борщ"

    # Проверяем, что get_menu_by_date был вызван
    mock_repository.get_menu_by_date.assert_called_once()

    # Проверяем, что парсер НЕ вызывался (cache hit)
    mock_parser.parse_menu.assert_not_called()


def test_ensure_menu_runs_parser_on_miss(monkeypatch):
    """
    Проверяет, что сервис вызывает парсер при отсутствии меню в кеше.

    Если меню на текущую дату нет в базе данных,
    сервис должен вызвать парсер и сохранить результат.
    """
    monkeypatch.setenv("GIGACHAT_CLIENT_ID", "test_client_id")
    monkeypatch.setenv("GIGACHAT_AUTH_KEY", "test_auth_key")
    monkeypatch.setenv("MAX_BOT_TOKEN", "test_bot_token")

    import importlib
    import config.settings
    importlib.reload(config.settings)

    from services.recommendation_service import RecommendationService

    # Мокаем зависимости
    mock_repository = Mock()
    mock_parser = Mock()
    mock_llm = Mock()

    # Настраиваем mock: меню нет в кеше
    mock_repository.get_menu_by_date.return_value = None

    # Настраиваем mock парсера
    parsed_dishes = [
        {"name": "Щи", "price": 150, "category": "Супы", "description": "С капустой"},
        {"name": "Салат", "price": 120, "category": "Салаты", "description": "Овощной"}
    ]
    mock_parser.parse_menu.return_value = parsed_dishes

    # Настраиваем mock сохранения
    mock_repository.save_menu.return_value = True

    # Создаем сервис
    service = RecommendationService(
        repository=mock_repository,
        parser=mock_parser,
        llm=mock_llm,
    )

    # Вызываем метод
    result = service._ensure_menu_is_actual()

    # Проверяем, что парсер был вызван
    mock_parser.parse_menu.assert_called_once()

    # Проверяем, что результат сохранен
    mock_repository.save_menu.assert_called_once()
    call_args = mock_repository.save_menu.call_args
    assert call_args[0][0] == date.today()  # Дата
    assert call_args[0][1] == parsed_dishes  # Блюда

    # Проверяем, что результат содержит блюда из парсера
    assert result["dishes"] == parsed_dishes
    assert len(result["dishes"]) == 2


# =============================================================================
# Шаг 5.3: Тесты обработки запроса
# =============================================================================

def test_process_request_returns_result(monkeypatch):
    """
    Проверяет, что process_request возвращает корректный результат.
    """
    monkeypatch.setenv("GIGACHAT_CLIENT_ID", "test_client_id")
    monkeypatch.setenv("GIGACHAT_AUTH_KEY", "test_auth_key")
    monkeypatch.setenv("MAX_BOT_TOKEN", "test_bot_token")

    import importlib
    import config.settings
    importlib.reload(config.settings)

    from services.recommendation_service import RecommendationService

    # Мокаем зависимости
    mock_repository = Mock()
    mock_parser = Mock()
    mock_llm = Mock()

    # Настраиваем mock меню
    mock_repository.get_menu_by_date.return_value = {
        "date": date.today().isoformat(),
        "dishes": [
            {"name": "Борщ", "price": 180, "category": "Супы", "description": "С мясом"}
        ],
        "created_at": "",
        "updated_at": "",
    }

    # Настраиваем mock LLM
    mock_llm.complete.return_value = {
        "content": "Рекомендую борщ!",
        "model": "GigaChat",
        "usage": {"total_tokens": 100}
    }

    # Создаем сервис
    service = RecommendationService(
        repository=mock_repository,
        parser=mock_parser,
        llm=mock_llm,
    )

    # Вызываем метод
    result = service.process_request("Что посоветуешь?")

    # Проверяем результат
    assert result["success"] is True
    assert result["message"] == "Рекомендую борщ!"
    assert result["source"] == "llm"


def test_process_request_calls_llm(monkeypatch):
    """
    Проверяет, что process_request вызывает LLM с правильными параметрами.
    """
    monkeypatch.setenv("GIGACHAT_CLIENT_ID", "test_client_id")
    monkeypatch.setenv("GIGACHAT_AUTH_KEY", "test_auth_key")
    monkeypatch.setenv("MAX_BOT_TOKEN", "test_bot_token")

    import importlib
    import config.settings
    importlib.reload(config.settings)

    from services.recommendation_service import RecommendationService

    # Мокаем зависимости
    mock_repository = Mock()
    mock_parser = Mock()
    mock_llm = Mock()

    # Настраиваем mock меню
    mock_repository.get_menu_by_date.return_value = {
        "date": date.today().isoformat(),
        "dishes": [
            {"name": "Борщ", "price": 180, "category": "Супы", "description": "С мясом"}
        ],
        "created_at": "",
        "updated_at": "",
    }

    # Настраиваем mock LLM
    mock_llm.complete.return_value = {
        "content": "Ответ",
        "model": "GigaChat",
        "usage": {"total_tokens": 50}
    }

    # Создаем сервис
    service = RecommendationService(
        repository=mock_repository,
        parser=mock_parser,
        llm=mock_llm,
    )

    # Вызываем метод
    service.process_request("Что посоветуешь?")

    # Проверяем, что LLM был вызван
    mock_llm.complete.assert_called_once()

    # Проверяем параметры вызова
    call_kwargs = mock_llm.complete.call_args[1]
    assert "system_prompt" in call_kwargs
    assert "user_prompt" in call_kwargs
    assert "Борщ" in call_kwargs["user_prompt"]  # Меню включено в промпт
    assert "Что посоветуешь?" in call_kwargs["user_prompt"]  # Запрос включен


# =============================================================================
# Шаг 5.4: Тесты fallback-ответа
# =============================================================================

def test_fallback_returns_dishes(monkeypatch):
    """
    Проверяет, что fallback возвращает список блюд.
    """
    monkeypatch.setenv("GIGACHAT_CLIENT_ID", "test_client_id")
    monkeypatch.setenv("GIGACHAT_AUTH_KEY", "test_auth_key")
    monkeypatch.setenv("MAX_BOT_TOKEN", "test_bot_token")

    import importlib
    import config.settings
    importlib.reload(config.settings)

    from services.recommendation_service import RecommendationService

    # Мокаем зависимости
    mock_repository = Mock()
    mock_parser = Mock()
    mock_llm = Mock()

    # Создаем сервис
    service = RecommendationService(
        repository=mock_repository,
        parser=mock_parser,
        llm=mock_llm,
    )

    # Тестовое меню
    menu = {
        "date": date.today().isoformat(),
        "dishes": [
            {"name": "Борщ", "price": 180, "category": "Супы", "description": ""},
            {"name": "Салат", "price": 120, "category": "Салаты", "description": ""},
            {"name": "Котлета", "price": 200, "category": "Горячее", "description": ""},
        ],
        "created_at": "",
        "updated_at": "",
    }

    # Вызываем fallback
    result = service._get_fallback(menu)

    # Проверяем, что блюда возвращены
    assert result["success"] is False
    assert result["source"] == "fallback"
    assert len(result["dishes"]) == 3
    assert result["dishes"][0]["name"] == "Борщ"


def test_fallback_calculates_total_price(monkeypatch):
    """
    Проверяет, что fallback правильно считает общую стоимость.
    """
    monkeypatch.setenv("GIGACHAT_CLIENT_ID", "test_client_id")
    monkeypatch.setenv("GIGACHAT_AUTH_KEY", "test_auth_key")
    monkeypatch.setenv("MAX_BOT_TOKEN", "test_bot_token")

    import importlib
    import config.settings
    importlib.reload(config.settings)

    from services.recommendation_service import RecommendationService

    # Мокаем зависимости
    mock_repository = Mock()
    mock_parser = Mock()
    mock_llm = Mock()

    # Создаем сервис
    service = RecommendationService(
        repository=mock_repository,
        parser=mock_parser,
        llm=mock_llm,
    )

    # Тестовое меню
    menu = {
        "date": date.today().isoformat(),
        "dishes": [
            {"name": "Блюдо 1", "price": 100, "category": "Тест", "description": ""},
            {"name": "Блюдо 2", "price": 200, "category": "Тест", "description": ""},
            {"name": "Блюдо 3", "price": 300, "category": "Тест", "description": ""},
        ],
        "created_at": "",
        "updated_at": "",
    }

    # Вызываем fallback
    result = service._get_fallback(menu)

    # Проверяем расчет стоимости
    assert result["total_price"] == 600  # 100 + 200 + 300

    # Проверяем, что сообщение содержит общую стоимость
    assert "600" in result["message"]


# =============================================================================
# Шаг 5.5: Тесты обработки ошибок
# =============================================================================

def test_process_request_handles_llm_error(monkeypatch):
    """
    Проверяет, что process_request обрабатывает ошибки LLM.
    """
    monkeypatch.setenv("GIGACHAT_CLIENT_ID", "test_client_id")
    monkeypatch.setenv("GIGACHAT_AUTH_KEY", "test_auth_key")
    monkeypatch.setenv("MAX_BOT_TOKEN", "test_bot_token")

    import importlib
    import config.settings
    importlib.reload(config.settings)

    from services.recommendation_service import RecommendationService

    # Мокаем зависимости
    mock_repository = Mock()
    mock_parser = Mock()
    mock_llm = Mock()

    # Настраиваем mock меню
    mock_repository.get_menu_by_date.return_value = {
        "date": date.today().isoformat(),
        "dishes": [
            {"name": "Борщ", "price": 180, "category": "Супы", "description": ""}
        ],
        "created_at": "",
        "updated_at": "",
    }

    # Настраиваем mock LLM: ошибка
    mock_llm.complete.side_effect = Exception("LLM error")

    # Создаем сервис
    service = RecommendationService(
        repository=mock_repository,
        parser=mock_parser,
        llm=mock_llm,
    )

    # Вызываем метод - не должно упасть
    result = service.process_request("Что посоветуешь?")

    # Проверяем, что вернулось сообщение об ошибке
    assert result["success"] is False
    assert result["source"] == "fallback"


def test_process_request_uses_fallback_on_error(monkeypatch):
    """
    Проверяет, что при ошибке LLM активируется fallback.
    """
    monkeypatch.setenv("GIGACHAT_CLIENT_ID", "test_client_id")
    monkeypatch.setenv("GIGACHAT_AUTH_KEY", "test_auth_key")
    monkeypatch.setenv("MAX_BOT_TOKEN", "test_bot_token")

    import importlib
    import config.settings
    importlib.reload(config.settings)

    from services.recommendation_service import RecommendationService

    # Мокаем зависимости
    mock_repository = Mock()
    mock_parser = Mock()
    mock_llm = Mock()

    # Настраиваем mock меню
    test_dishes = [
        {"name": "Борщ", "price": 180, "category": "Супы", "description": ""},
        {"name": "Салат", "price": 120, "category": "Салаты", "description": ""},
    ]
    mock_repository.get_menu_by_date.return_value = {
        "date": date.today().isoformat(),
        "dishes": test_dishes,
        "created_at": "",
        "updated_at": "",
    }

    # Настраиваем mock LLM: ошибка
    mock_llm.complete.side_effect = Exception("API timeout")

    # Создаем сервис
    service = RecommendationService(
        repository=mock_repository,
        parser=mock_parser,
        llm=mock_llm,
    )

    # Вызываем метод
    result = service.process_request("Что посоветуешь?")

    # Проверяем, что активировался fallback
    assert result["success"] is False
    assert result["source"] == "fallback"
    assert len(result["dishes"]) > 0
    assert result["total_price"] > 0

    # Проверяем, что сообщение содержит информацию о недоступности
    assert "недоступен" in result["message"].lower() or "попробуйте" in result["message"].lower()