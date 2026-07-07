"""
Тесты для проверки файла зависимостей.
RED фаза TDD - тесты пишутся до реализации.
"""

from pathlib import Path


def test_requirements_file_exists():
    """
    Проверяет наличие файла requirements.txt в корне проекта.
    """
    project_root = Path(__file__).parent.parent
    requirements_file = project_root / "requirements.txt"

    assert requirements_file.exists(), "Файл requirements.txt не найден"
    assert requirements_file.is_file(), "requirements.txt не является файлом"