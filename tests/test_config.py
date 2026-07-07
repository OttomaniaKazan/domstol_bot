"""
Тесты для модуля конфигурации.
RED фаза TDD - тесты пишутся до реализации.
"""

import os
from pathlib import Path

import pytest
from pydantic import ValidationError


def test_settings_loads_from_env(monkeypatch):
    """
    Проверяет, что настройки загружаются из переменных окружения.

    Устанавливает тестовые значения через monkeypatch и проверяет,
    что они корректно загружаются в объект Settings.
    """
    # Устанавливаем обязательные переменные окружения
    monkeypatch.setenv("GIGACHAT_CLIENT_ID", "test_client_id")
    monkeypatch.setenv("GIGACHAT_AUTH_KEY", "test_auth_key")
    monkeypatch.setenv("MAX_BOT_TOKEN", "test_bot_token")

    # Устанавливаем переменную с нестандартным значением
    monkeypatch.setenv("GIGACHAT_TIMEOUT", "60")
    monkeypatch.setenv("API_PORT", "9000")

    # Импортируем после установки переменных окружения
    from config.settings import Settings

    settings = Settings()

    # Проверяем, что значения загружены из окружения
    assert settings.GIGACHAT_CLIENT_ID == "test_client_id"
    assert settings.GIGACHAT_AUTH_KEY == "test_auth_key"
    assert settings.MAX_BOT_TOKEN == "test_bot_token"
    assert settings.GIGACHAT_TIMEOUT == 60
    assert settings.API_PORT == 9000


def test_settings_has_defaults(monkeypatch):
    """
    Проверяет, что настройки имеют корректные значения по умолчанию.

    Устанавливает только обязательные переменные и проверяет,
    что остальные поля получают значения по умолчанию.
    """
    # Устанавливаем только обязательные переменные
    monkeypatch.setenv("GIGACHAT_CLIENT_ID", "test_client_id")
    monkeypatch.setenv("GIGACHAT_AUTH_KEY", "test_auth_key")
    monkeypatch.setenv("MAX_BOT_TOKEN", "test_bot_token")

    from config.settings import Settings

    settings = Settings()

    # Проверяем значения по умолчанию
    assert settings.GIGACHAT_MODEL == "GigaChat"
    assert settings.GIGACHAT_TIMEOUT == 30
    assert settings.GIGACHAT_MAX_RETRIES == 2
    assert settings.PARSER_URL == "https://domstolovaya.ru/menu/"
    assert settings.PARSER_REQUEST_TIMEOUT == 15
    assert settings.DATABASE_URL == "sqlite:///menu.db"
    assert settings.API_HOST == "0.0.0.0"
    assert settings.API_PORT == 8000
    assert settings.MAX_API_BASE_URL == "https://botapi.max.ru"
    assert settings.LOG_LEVEL == "INFO"
    assert settings.ENV == "dev"


def test_settings_validates_types(monkeypatch):
    """
    Проверяет валидацию типов данных.

    Пытается создать Settings с некорректными типами и проверяет,
    что возникает ошибка валидации.
    """
    # Устанавливаем обязательные переменные
    monkeypatch.setenv("GIGACHAT_CLIENT_ID", "test_client_id")
    monkeypatch.setenv("GIGACHAT_AUTH_KEY", "test_auth_key")
    monkeypatch.setenv("MAX_BOT_TOKEN", "test_bot_token")

    # Устанавливаем некорректный тип для числового поля
    monkeypatch.setenv("GIGACHAT_TIMEOUT", "not_a_number")

    from config.settings import Settings

    # Должна возникнуть ошибка валидации
    with pytest.raises(ValidationError):
        Settings()


def test_settings_requires_mandatory_fields():
    """
    Проверяет, что обязательные поля действительно обязательны.

    Удаляет все переменные окружения и проверяет, что создание
    Settings без обязательных полей вызывает ошибку.
    """
    # Сохраняем текущие значения и удаляем обязательные переменные
    old_client_id = os.environ.pop("GIGACHAT_CLIENT_ID", None)
    old_auth_key = os.environ.pop("GIGACHAT_AUTH_KEY", None)
    old_bot_token = os.environ.pop("MAX_BOT_TOKEN", None)

    try:
        from config.settings import Settings

        # Должна возникнуть ошибка валидации
        with pytest.raises(ValidationError):
            Settings()
    finally:
        # Восстанавливаем переменные окружения
        if old_client_id is not None:
            os.environ["GIGACHAT_CLIENT_ID"] = old_client_id
        if old_auth_key is not None:
            os.environ["GIGACHAT_AUTH_KEY"] = old_auth_key
        if old_bot_token is not None:
            os.environ["MAX_BOT_TOKEN"] = old_bot_token