"""
Тесты для проверки структуры проекта.
RED фаза TDD - тесты пишутся до реализации.
"""

import os
from pathlib import Path


def test_project_structure_exists():
    """
    Проверяет наличие всех необходимых директорий в проекте.
    
    Ожидаемая структура:
    - api/ - HTTP API слой
    - services/ - бизнес-логика
    - llm/ - модуль работы с нейросетью
    - parser/ - парсер сайта
    - database/ - работа с базой данных
    - bot/ - бот для мессенджера
    - config/ - конфигурация
    - tests/ - тесты
    - logs/ - логи
    """
    # Получаем корневую директорию проекта
    project_root = Path(__file__).parent.parent
    
    # Список обязательных директорий
    required_directories = [
        "api",
        "services", 
        "llm",
        "parser",
        "database",
        "bot",
        "config",
        "tests",
        "logs"
    ]
    
    # Проверяем наличие каждой директории
    for directory in required_directories:
        dir_path = project_root / directory
        assert dir_path.exists(), f"Директория {directory} не найдена"
        assert dir_path.is_dir(), f"{directory} не является директорией"


def test_init_files_exist():
    """
    Проверяет наличие __init__.py файлов во всех Python-пакетах.
    
    __init__.py необходим для того, чтобы Python распознавал директорию как пакет.
    """
    project_root = Path(__file__).parent.parent
    
    # Директории, которые должны быть Python-пакетами
    python_packages = [
        "api",
        "services",
        "llm", 
        "parser",
        "database",
        "bot",
        "config",
        "tests"
    ]
    
    # Проверяем наличие __init__.py в каждом пакете
    for package in python_packages:
        init_file = project_root / package / "__init__.py"
        assert init_file.exists(), f"Файл __init__.py не найден в {package}/"
        assert init_file.is_file(), f"{package}/__init__.py не является файлом"


def test_logs_directory_is_empty():
    """
    Проверяет, что директория logs существует и пуста при инициализации.
    
    Логи будут создаваться во время работы приложения.
    """
    project_root = Path(__file__).parent.parent
    logs_dir = project_root / "logs"
    
    assert logs_dir.exists(), "Директория logs не найдена"
    assert logs_dir.is_dir(), "logs не является директорией"
    
    # Проверяем, что директория пуста (или содержит только .gitkeep)
    log_files = list(logs_dir.iterdir())
    # Фильтруем .gitkeep если он есть
    log_files = [f for f in log_files if f.name != ".gitkeep"]
    
    assert len(log_files) == 0, f"Директория logs не пуста: {log_files}"