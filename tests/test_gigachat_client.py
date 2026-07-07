"""
Тесты для клиента GigaChat.
RED фаза TDD - тесты пишутся до реализации.
"""

import pytest
from unittest.mock import patch, Mock


# =============================================================================
# Шаг 4.1: Тесты инициализации клиента
# =============================================================================

def test_gigachat_client_initialization(monkeypatch):
    """
    Проверяет корректность инициализации клиента GigaChat.

    Клиент должен использовать значения из settings для конфигурации.
    """
    # Устанавливаем тестовые значения через monkeypatch
    monkeypatch.setenv("GIGACHAT_CLIENT_ID", "test_client_id")
    monkeypatch.setenv("GIGACHAT_AUTH_KEY", "test_auth_key")
    monkeypatch.setenv("MAX_BOT_TOKEN", "test_bot_token")
    monkeypatch.setenv("GIGACHAT_MODEL", "GigaChat")
    monkeypatch.setenv("GIGACHAT_TIMEOUT", "30")
    monkeypatch.setenv("GIGACHAT_MAX_RETRIES", "2")

    # Патчим исходный класс GigaChat
    with patch("gigachat.GigaChat") as mock_gigachat_class:
        # Перезагружаем модули, чтобы подхватить новые настройки
        import importlib
        import config.settings
        importlib.reload(config.settings)

        import llm.gigachat_client
        importlib.reload(llm.gigachat_client)

        from llm.gigachat_client import GigaChatClient

        # Создаем клиент
        client = GigaChatClient()

        # Проверяем, что GigaChat SDK был вызван
        assert mock_gigachat_class.call_count >= 1

        # Проверяем параметры последнего вызова
        call_kwargs = mock_gigachat_class.call_args[1]
        assert call_kwargs["credentials"] == "test_auth_key"
        assert call_kwargs["model"] == "GigaChat"
        assert call_kwargs["timeout"] == 30

        # Проверяем атрибуты клиента
        assert client.model == "GigaChat"
        assert client.max_retries == 2
        assert client.base_delay == 1.0


# =============================================================================
# Шаг 4.2: Тесты вызова API
# =============================================================================

def test_gigachat_complete_returns_response(monkeypatch):
    """
    Проверяет, что метод complete() возвращает корректный ответ.
    """
    monkeypatch.setenv("GIGACHAT_CLIENT_ID", "test_client_id")
    monkeypatch.setenv("GIGACHAT_AUTH_KEY", "test_auth_key")
    monkeypatch.setenv("MAX_BOT_TOKEN", "test_bot_token")

    with patch("gigachat.GigaChat") as mock_gigachat_class:
        import importlib
        import config.settings
        importlib.reload(config.settings)

        import llm.gigachat_client
        importlib.reload(llm.gigachat_client)

        from llm.gigachat_client import GigaChatClient

        # Мокаем ответ API
        mock_response = Mock()
        mock_response.choices = [Mock()]
        mock_response.choices[0].message.content = "Рекомендую борщ и салат"
        mock_response.usage = Mock()
        mock_response.usage.prompt_tokens = 100
        mock_response.usage.completion_tokens = 50
        mock_response.usage.total_tokens = 150

        mock_client_instance = Mock()
        mock_client_instance.chat.return_value = mock_response
        mock_gigachat_class.return_value = mock_client_instance

        # Создаем клиент и вызываем complete
        client = GigaChatClient()
        result = client.complete(
            system_prompt="Ты помощник в столовой",
            user_prompt="Что посоветуешь?"
        )

        # Проверяем результат
        assert result["content"] == "Рекомендую борщ и салат"
        assert result["model"] == "GigaChat"
        assert result["usage"]["prompt_tokens"] == 100
        assert result["usage"]["completion_tokens"] == 50
        assert result["usage"]["total_tokens"] == 150

        # Проверяем, что chat() был вызван с правильными сообщениями
        assert mock_client_instance.chat.call_count >= 1
        call_kwargs = mock_client_instance.chat.call_args[1]
        messages = call_kwargs["messages"]

        assert len(messages) == 2
        assert messages[0]["role"] == "system"
        assert messages[0]["content"] == "Ты помощник в столовой"
        assert messages[1]["role"] == "user"
        assert messages[1]["content"] == "Что посоветуешь?"


def test_gigachat_complete_handles_timeout(monkeypatch):
    """
    Проверяет обработку таймаута при вызове API.
    """
    monkeypatch.setenv("GIGACHAT_CLIENT_ID", "test_client_id")
    monkeypatch.setenv("GIGACHAT_AUTH_KEY", "test_auth_key")
    monkeypatch.setenv("MAX_BOT_TOKEN", "test_bot_token")
    monkeypatch.setenv("GIGACHAT_MAX_RETRIES", "1")  # Только 1 попытка

    with patch("gigachat.GigaChat") as mock_gigachat_class:
        import importlib
        import config.settings
        importlib.reload(config.settings)

        import llm.gigachat_client
        importlib.reload(llm.gigachat_client)

        from llm.gigachat_client import GigaChatClient

        # Мокаем таймаут
        mock_client_instance = Mock()
        mock_client_instance.chat.side_effect = TimeoutError("API timeout")
        mock_gigachat_class.return_value = mock_client_instance

        client = GigaChatClient()

        # Должно быть поднято исключение
        with pytest.raises(TimeoutError):
            client.complete(
                system_prompt="Ты помощник",
                user_prompt="Что посоветуешь?"
            )


# =============================================================================
# Шаг 4.4: Тесты retry-логики
# =============================================================================

def test_gigachat_retry_on_failure(monkeypatch):
    """
    Проверяет, что при ошибке клиент повторяет попытку.
    """
    monkeypatch.setenv("GIGACHAT_CLIENT_ID", "test_client_id")
    monkeypatch.setenv("GIGACHAT_AUTH_KEY", "test_auth_key")
    monkeypatch.setenv("MAX_BOT_TOKEN", "test_bot_token")
    monkeypatch.setenv("GIGACHAT_MAX_RETRIES", "3")

    with patch("gigachat.GigaChat") as mock_gigachat_class:
        with patch("llm.gigachat_client.time.sleep") as mock_sleep:
            import importlib
            import config.settings
            importlib.reload(config.settings)

            import llm.gigachat_client
            importlib.reload(llm.gigachat_client)

            from llm.gigachat_client import GigaChatClient

            # Мокаем ответ: первые 2 попытки - ошибка, 3-я - успех
            mock_response = Mock()
            mock_response.choices = [Mock()]
            mock_response.choices[0].message.content = "Успешный ответ"
            mock_response.usage = Mock()
            mock_response.usage.prompt_tokens = 50
            mock_response.usage.completion_tokens = 30
            mock_response.usage.total_tokens = 80

            mock_client_instance = Mock()
            mock_client_instance.chat.side_effect = [
                Exception("Ошибка 1"),
                Exception("Ошибка 2"),
                mock_response,  # Успех на 3-й попытке
            ]
            mock_gigachat_class.return_value = mock_client_instance

            client = GigaChatClient()
            result = client.complete(
                system_prompt="Ты помощник",
                user_prompt="Что посоветуешь?"
            )

            # Проверяем, что получили успешный ответ
            assert result["content"] == "Успешный ответ"

            # Проверяем, что chat() был вызван 3 раза
            assert mock_client_instance.chat.call_count == 3

            # Проверяем, что sleep() был вызван 2 раза (между попытками)
            assert mock_sleep.call_count == 2

            # Проверяем экспоненциальную задержку: 1с, 2с
            sleep_calls = [call[0][0] for call in mock_sleep.call_args_list]
            assert sleep_calls[0] == 1.0  # 1 * 2^0 = 1
            assert sleep_calls[1] == 2.0  # 1 * 2^1 = 2


def test_gigachat_max_retries_respected(monkeypatch):
    """
    Проверяет, что клиент не превышает максимальное количество попыток.
    """
    monkeypatch.setenv("GIGACHAT_CLIENT_ID", "test_client_id")
    monkeypatch.setenv("GIGACHAT_AUTH_KEY", "test_auth_key")
    monkeypatch.setenv("MAX_BOT_TOKEN", "test_bot_token")
    monkeypatch.setenv("GIGACHAT_MAX_RETRIES", "2")

    with patch("gigachat.GigaChat") as mock_gigachat_class:
        with patch("llm.gigachat_client.time.sleep") as mock_sleep:
            import importlib
            import config.settings
            importlib.reload(config.settings)

            import llm.gigachat_client
            importlib.reload(llm.gigachat_client)

            from llm.gigachat_client import GigaChatClient

            # Мокаем постоянные ошибки
            mock_client_instance = Mock()
            mock_client_instance.chat.side_effect = Exception("Постоянная ошибка")
            mock_gigachat_class.return_value = mock_client_instance

            client = GigaChatClient()

            # Должно быть поднято исключение после исчерпания попыток
            with pytest.raises(Exception) as exc_info:
                client.complete(
                    system_prompt="Ты помощник",
                    user_prompt="Что посоветуешь?"
                )

            assert "Постоянная ошибка" in str(exc_info.value)

            # Проверяем, что chat() был вызван ровно 2 раза (max_retries = 2)
            assert mock_client_instance.chat.call_count == 2

            # Проверяем, что sleep() был вызван 1 раз (между 1-й и 2-й попыткой)
            assert mock_sleep.call_count == 1