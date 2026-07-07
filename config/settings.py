"""
Модуль конфигурации приложения.

Использует pydantic-settings для загрузки настроек из переменных окружения.
Все секреты и настройки вынесены в .env файл.
"""

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """
    Класс настроек приложения.

    Загружает значения из переменных окружения.
    Для обязательных полей значения должны быть заданы в .env файле.
    """

    # =========================================================================
    # GigaChat LLM настройки
    # =========================================================================
    GIGACHAT_CLIENT_ID: str = Field(
        ...,
        description="Client ID для авторизации в GigaChat API",
    )
    GIGACHAT_AUTH_KEY: str = Field(
        ...,
        description="Auth key для авторизации в GigaChat API",
    )
    GIGACHAT_MODEL: str = Field(
        default="GigaChat",
        description="Название модели GigaChat",
    )
    GIGACHAT_TIMEOUT: int = Field(
        default=30,
        description="Таймаут вызова GigaChat API в секундах",
    )
    GIGACHAT_MAX_RETRIES: int = Field(
        default=2,
        description="Максимальное количество повторных попыток вызова GigaChat",
    )

    # =========================================================================
    # Парсер меню
    # =========================================================================
    PARSER_URL: str = Field(
        default="https://domstolovaya.ru/menu/",
        description="URL страницы меню столовой для парсинга",
    )
    PARSER_REQUEST_TIMEOUT: int = Field(
        default=15,
        description="Таймаут HTTP-запроса парсера в секундах",
    )

    # =========================================================================
    # База данных
    # =========================================================================
    DATABASE_URL: str = Field(
        default="sqlite:///menu.db",
        description="Строка подключения к базе данных SQLite",
    )

    # =========================================================================
    # FastAPI сервер
    # =========================================================================
    API_HOST: str = Field(
        default="0.0.0.0",
        description="Хост для запуска FastAPI сервера",
    )
    API_PORT: int = Field(
        default=8000,
        description="Порт для запуска FastAPI сервера",
    )

    # =========================================================================
    # Бот MAX
    # =========================================================================
    MAX_BOT_TOKEN: str = Field(
        ...,
        description="Токен бота для мессенджера MAX",
    )
    MAX_API_BASE_URL: str = Field(
        default="https://botapi.max.ru",
        description="Базовый URL API мессенджера MAX",
    )

    # =========================================================================
    # Логирование и окружение
    # =========================================================================
    LOG_LEVEL: str = Field(
        default="INFO",
        description="Уровень логирования (DEBUG, INFO, WARNING, ERROR)",
    )
    ENV: str = Field(
        default="dev",
        description="Окружение (dev/prod)",
    )

    # Конфигурация pydantic-settings
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore",
    )


# Глобальный экземпляр настроек для использования в других модулях
settings = Settings()