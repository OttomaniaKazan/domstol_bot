# Бот-рекомендатор меню столовой "Домашняя столовая"

Интеллектуальный бот для мессенджера MAX, который помогает пользователям выбирать блюда из меню столовой на основе их предпочтений, используя LLM GigaChat.

## 🎯 Возможности

- 🤖 **Интеллектуальные рекомендации** - бот анализирует запрос пользователя и рекомендует подходящие блюда из актуального меню
- 🔄 **Автоматический парсинг меню** - ежедневное обновление меню с сайта domstolovaya.ru
- 💾 **Кеширование** - меню сохраняется в базе данных для быстрого доступа
- 🛡️ **Fallback-механизм** - при недоступности LLM бот предлагает простые рекомендации
- 🌐 **HTTP API** - возможность интеграции с другими сервисами
- ✅ **Полное покрытие тестами** - 88 тестов для всех компонентов

## 🏗️ Архитектура

```
┌─────────────────┐
│  MAX мессенджер │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│    MaxBot       │
│  (bot/max_bot)  │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│   FastAPI       │
│  (api/main)     │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│ Recommendation  │
│    Service      │
└────────┬────────┘
         │
    ┌────┴────┐
    │         │
    ▼         ▼
┌────────┐ ┌────────┐
│ Парсер │ │ GigaChat│
│  меню  │ │  LLM   │
└────┬───┘ └────────┘
     │
     ▼
┌─────────────────┐
│  База данных    │
│   (SQLite)      │
└─────────────────┘
```

### Компоненты системы

1. **MaxBot** (`bot/max_bot.py`) - бот для мессенджера MAX
   - Прием сообщений от пользователей
   - Отправка запросов к FastAPI
   - Форматирование ответов
   - Обработка команд (/start, /help, /menu)

2. **FastAPI** (`api/main.py`) - HTTP API
   - Эндпоинт `/recommend` для получения рекомендаций
   - Эндпоинт `/health` для мониторинга
   - Валидация входных данных через Pydantic

3. **RecommendationService** (`services/recommendation_service.py`) - центральный сервис
   - Координация работы компонентов
   - Проверка актуальности меню (cache hit/miss)
   - Вызов LLM для генерации рекомендаций
   - Fallback при ошибках

4. **DomstolovayaParser** (`parser/domstolovaya_parser.py`) - парсер меню
   - Извлечение меню с сайта domstolovaya.ru
   - Парсинг HTML с помощью BeautifulSoup
   - Извлечение названий, цен, категорий, описаний

5. **GigaChatClient** (`llm/gigachat_client.py`) - клиент LLM
   - Интеграция с API GigaChat
   - Retry-логика с экспоненциальной задержкой
   - Обработка ошибок

6. **MenuRepository** (`database/repository.py`) - репозиторий
   - CRUD операции с меню
   - Кеширование в SQLite
   - Получение меню по дате

## 📋 Требования

- Python 3.14+
- pip
- Git

## 🚀 Установка

### 1. Клонирование репозитория

```bash
git clone https://github.com/your-username/domstol_bot.git
cd domstol_bot
```

### 2. Создание виртуального окружения

```bash
python -m venv venv
source venv/bin/activate  # Linux/Mac
# или
venv\Scripts\activate  # Windows
```

### 3. Установка зависимостей

```bash
pip install -r requirements.txt
```

### 4. Настройка переменных окружения

Создай файл `.env` на основе `.env.example`:

```bash
cp .env.example .env
```

Отредактируй `.env` и заполни необходимые значения:

```env
# GigaChat API
GIGACHAT_CLIENT_ID=your_client_id
GIGACHAT_AUTH_KEY=your_auth_key
GIGACHAT_MODEL=GigaChat
GIGACHAT_TIMEOUT=60
GIGACHAT_MAX_RETRIES=3

# MAX Bot
MAX_BOT_TOKEN=your_bot_token

# Database
DATABASE_URL=sqlite:///menu.db

# API
API_HOST=0.0.0.0
API_PORT=8000

# Parser
PARSER_URL=https://domstolovaya.ru/menu/
PARSER_REQUEST_TIMEOUT=30

# Logging
LOG_LEVEL=INFO
```

## 🏃 Запуск

### Запуск FastAPI сервера

```bash
uvicorn api.main:app --host 0.0.0.0 --port 8000 --reload
```

Сервер будет доступен по адресу: `http://localhost:8000`

Документация API: `http://localhost:8000/docs`

### Запуск бота

```bash
python bot/max_bot.py
```

## 📝 Примеры использования

### Через HTTP API

**Запрос:**
```bash
curl -X POST http://localhost:8000/recommend \
  -H "Content-Type: application/json" \
  -d '{"query": "Что посоветуешь на обед?"}'
```

**Ответ:**
```json
{
  "status": "success",
  "dishes": [],
  "total_price": 0,
  "message": "На обед рекомендую попробовать борщ украинский (180 руб.) — это сытный и наваристый суп с говядиной и овощами. В качестве второго блюда отлично подойдет котлета по-киевски (250 руб.) с нежным куриным филе и сливочным маслом."
}
```

### Через бота MAX

Отправь боту сообщение:
```
Что посоветуешь на обед?
```

Бот ответит с рекомендациями на основе актуального меню.
[![Пример работы MAX бота](docs/example_bot_chat.jpg)](docs/example_bot_chat.jpg)

### Команды бота

- `/start` - начало работы с ботом
- `/help` - список доступных команд
- `/menu` - получить рекомендации из меню

## 🧪 Тестирование

### Запуск всех тестов

```bash
pytest -v
```

### Запуск тестов с покрытием

```bash
pytest --cov=. --cov-report=html
```

### Запуск конкретных тестов

```bash
pytest tests/test_parser.py -v
pytest tests/test_gigachat_client.py -v
pytest tests/test_recommendation_service.py -v
```

Подробнее о тестировании см. [TESTING.md](TESTING.md)

## 📁 Структура проекта

```
domstol_bot/
├── api/                    # FastAPI приложение
│   ├── main.py            # Эндпоинты
│   └── schemas.py         # Pydantic схемы
├── bot/                    # Бот для MAX
│   └── max_bot.py         # Класс MaxBot
├── config/                 # Конфигурация
│   └── settings.py        # Настройки приложения
├── database/               # Работа с БД
│   ├── models.py          # SQLAlchemy модели
│   └── repository.py      # Репозиторий
├── llm/                    # Интеграция с LLM
│   ├── gigachat_client.py # Клиент GigaChat
│   └── prompts.py         # Шаблоны промптов
├── parser/                 # Парсер меню
│   └── domstolovaya_parser.py
├── services/               # Бизнес-логика
│   └── recommendation_service.py
├── tests/                  # Тесты
│   ├── test_api_main.py
│   ├── test_config.py
│   ├── test_gigachat_client.py
│   ├── test_max_bot.py
│   ├── test_parser.py
│   ├── test_project_structure.py
│   ├── test_recommend_endpoint.py
│   ├── test_recommendation_service.py
│   ├── test_repository_*.py
│   ├── test_schemas.py
│   └── test_secrets.py
├── logs/                   # Логи приложения
├── .github/workflows/      # CI/CD
│   └── ci.yml             # GitHub Actions
├── .env.example            # Пример переменных окружения
├── .gitignore              # Игнорируемые файлы
├── requirements.txt        # Зависимости Python
├── README.md               # Документация
└── TESTING.md              # Документация по тестированию
```

## 🔒 Безопасность

- Все секреты хранятся в переменных окружения
- Файл `.env` добавлен в `.gitignore`
- Используются тестовые credentials в CI
- SSL сертификаты проверяются (кроме тестовой среды)

## 🔄 CI/CD

Проект использует GitHub Actions для автоматической проверки:

- ✅ Линтер flake8
- ✅ Тесты pytest (88 тестов)
- ✅ Проверка структуры проекта
- ✅ Проверка секретов

CI запускается автоматически при:
- Push в ветки `main` и `develop`
- Pull request в ветку `main`

## 📊 Мониторинг

### Health check

```bash
curl http://localhost:8000/health
```

Ответ:
```json
{
  "status": "healthy",
  "service": "menu_recommender"
}
```

### Логи

Логи записываются в директорию `logs/` и выводятся в консоль.

Уровень логирования настраивается через переменную `LOG_LEVEL`.

## 🐛 Отладка

### Проверка подключения к GigaChat

```python
from llm.gigachat_client import gigachat_client
result = gigachat_client.complete("Тест", "Привет")
print(result)
```

### Проверка парсера

```python
from parser.domstolovaya_parser import menu_parser
dishes = menu_parser.parse_menu()
print(f"Найдено {len(dishes)} блюд")
```

### Проверка базы данных

```python
from database.repository import menu_repository
from datetime import date
menu = menu_repository.get_menu_by_date(date.today())
print(menu)
```

## 📚 Технологии

- **Python 3.14** - язык программирования
- **FastAPI** - веб-фреймворк для API
- **SQLAlchemy** - ORM для работы с БД
- **Pydantic** - валидация данных
- **BeautifulSoup4** - парсинг HTML
- **GigaChat SDK** - интеграция с LLM
- **pytest** - тестирование
- **GitHub Actions** - CI/CD

## 🤝 Вклад

Приветствуются pull request'ы и issues!

## 📄 Лицензия

MIT License

## 📞 Контакты

Если у вас есть вопросы или предложения, создайте issue в репозитории.

---

**Примечание:** Этот проект создан в образовательных целях для курса "Full-stack разработчик на Python" в Нетологии.