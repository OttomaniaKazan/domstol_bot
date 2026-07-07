"""
Тесты для проверки безопасной работы с секретами.
RED фаза TDD - тесты пишутся до реализации.
"""

from pathlib import Path


def test_env_example_exists():
    """
    Проверяет наличие файла .env.example в корне проекта.

    .env.example должен содержать шаблон всех переменных окружения
    без реальных значений и коммититься в репозиторий.
    """
    project_root = Path(__file__).parent.parent
    env_example_file = project_root / ".env.example"

    assert env_example_file.exists(), "Файл .env.example не найден"
    assert env_example_file.is_file(), ".env.example не является файлом"

    # Проверяем, что файл не пустой
    content = env_example_file.read_text(encoding="utf-8")
    assert len(content) > 0, "Файл .env.example пустой"

    # Проверяем наличие обязательных переменных в шаблоне
    required_vars = [
        "GIGACHAT_CLIENT_ID",
        "GIGACHAT_AUTH_KEY",
        "MAX_BOT_TOKEN",
    ]

    for var in required_vars:
        assert var in content, f"Переменная {var} не найдена в .env.example"


def test_gitignore_excludes_env():
    """
    Проверяет, что файл .gitignore исключает .env из репозитория.

    Это критически важно для безопасности - реальные секреты не должны
    попадать в систему контроля версий.
    """
    project_root = Path(__file__).parent.parent
    gitignore_file = project_root / ".gitignore"

    assert gitignore_file.exists(), "Файл .gitignore не найден"
    assert gitignore_file.is_file(), ".gitignore не является файлом"

    # Читаем содержимое .gitignore
    content = gitignore_file.read_text(encoding="utf-8")

    # Проверяем, что .env исключен
    # Ищем строку ".env" (может быть с комментариями или без)
    lines = [line.strip() for line in content.split("\n")]

    # Проверяем наличие правила исключения .env
    env_excluded = any(
        line == ".env" or line.startswith(".env ") or line.startswith(".env\t")
        for line in lines
        if line and not line.startswith("#")
    )

    assert env_excluded, "Правило исключения .env не найдено в .gitignore"


def test_env_file_not_committed():
    """
    Проверяет, что файл .env существует для локальной разработки,
    но при этом .gitignore правильно настроен.
    """
    project_root = Path(__file__).parent.parent
    env_file = project_root / ".env"

    # .env должен существовать для локальной разработки
    assert env_file.exists(), "Файл .env не найден (нужен для локальной разработки)"
    assert env_file.is_file(), ".env не является файлом"

    # Проверяем, что .gitignore исключает .env
    gitignore_file = project_root / ".gitignore"
    content = gitignore_file.read_text(encoding="utf-8")
    lines = [line.strip() for line in content.split("\n")]

    env_excluded = any(
        line == ".env" or line.startswith(".env ") or line.startswith(".env\t")
        for line in lines
        if line and not line.startswith("#")
    )

    assert env_excluded, ".env должен быть исключен из git через .gitignore"