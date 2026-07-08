# Документация по тестированию

Этот документ описывает стратегию тестирования, сценарии и примеры для проекта "Бот-рекомендатор меню столовой".

## 📊 Общая информация

- **Всего тестов:** 88
- **Фреймворк:** pytest
- **Покрытие:** все основные компоненты системы
- **CI/CD:** автоматический запуск тестов через GitHub Actions

## 🧪 Структура тестов

```
tests/
├── test_api_main.py              # 3 теста - FastAPI приложение
├── test_config.py                # 4 теста - конфигурация
├── test_gigachat_client.py       # 5 тестов - клиент GigaChat
├── test_max_bot.py               # 12 тестов - бот MAX
├── test_parser.py                # 17 тестов - парсер меню
├── test_project_structure.py     # 4 теста - структура проекта
├── test_recommend_endpoint.py    # 5 тестов - эндпоинт /recommend
├── test_recommendation_service.py # 9 тестов - сервис рекомендаций
├── test_repository_get.py        # 3 теста - получение меню
├── test_repository_init.py       # 3 теста - инициализация репозитория
├── test_repository_latest.py     # 2 теста - получение последнего меню
├── test_repository_save.py       # 3 теста - сохранение меню
├── test_schemas.py               # 5 тестов - Pydantic схемы
└── test_secrets.py               # 3 теста - безопасность секретов
```

## 🚀 Запуск тестов

### Запуск всех тестов

```bash
pytest -v
```

### Запуск с подробным выводом

```bash
pytest -v -s
```

### Запуск с покрытием кода

```bash
pytest --cov=. --cov-report=html --cov-report=term
```

Отчет о покрытии будет доступен в `htmlcov/index.html`.

### Запуск конкретных тестов

```bash
# Тесты парсера
pytest tests/test_parser.py -v

# Тесты LLM клиента
pytest tests/test_gigachat_client.py -v

# Тесты сервиса рекомендаций
pytest tests/test_recommendation_service.py -v

# Тесты бота
pytest tests/test_max_bot.py -v
```

### Запуск одного теста

```bash
pytest tests/test_parser.py::test_parse_html_extracts_dishes_with_real_structure -v
```

## 📋 Сценарии тестирования

### 1. Тестирование конфигурации

**Цель:** Проверить корректность загрузки настроек из переменных окружения.

**Сценарии:**
- Загрузка значений по умолчанию
- Переопределение через переменные окружения
- Валидация обязательных параметров
- Обработка невалидных значений

**Пример:**
```python
def test_settings_has_defaults():
    """Проверяет значения по умолчанию."""
    assert settings.GIGACHAT_MODEL == "GigaChat"
    assert settings.GIGACHAT_TIMEOUT == 60
    assert settings.DATABASE_URL == "sqlite:///menu.db"
```

### 2. Тестирование парсера меню

**Цель:** Проверить корректность извлечения меню с сайта domstolovaya.ru.

**Сценарии:**
- Инициализация парсера с настройками по умолчанию
- Отправка HTTP GET запроса
- Обработка таймаутов и ошибок сети
- Извлечение блюд из HTML с реальной структурой сайта
- Парсинг цен из различных форматов
- Обработка отсутствующих полей
- Извлечение маппинга категорий через data-section

**Пример запроса к API:**
```http
GET https://domstolovaya.ru/menu/
User-Agent: Mozilla/5.0 (Windows NT 10.0; Win64; x64) MenuRecommenderBot/1.0
Timeout: 30s
```

**Пример ответа (упрощенно):**
```html
<div class="menu">
    <span class="menu__filter-item" data-section="7">Супы</span>
</div>
<div class="assortment__item dishes" data-section="7" data-text="<b>Состав:</b> Овощи">
    <div class="assortment__item-title">
        <div class="assortment__item-title--name">Борщ</div>
        <div class="assortment__item-title--weight">250 г</div>
        <div class="assortment__item-title--calories">180 ккал</div>
        <div class="assortment__item-title--price">180 р.</div>
    </div>
</div>
```

**Ожидаемый результат парсинга:**
```python
{
    "name": "Борщ",
    "price": 180,
    "category": "Супы",
    "description": "Состав: Овощи. Вес: 250 г. Калорийность: 180 ккал"
}
```

### 3. Тестирование клиента GigaChat

**Цель:** Проверить интеграцию с API GigaChat и retry-логику.

**Сценарии:**
- Инициализация клиента с настройками
- Вызов API с системным и пользовательским промптом
- Обработка таймаутов
- Retry-логика с экспоненциальной задержкой
- Соблюдение максимального количества попыток

**Пример запроса к GigaChat:**
```python
messages = [
    {"role": "system", "content": "Ты помощник в столовой..."},
    {"role": "user", "content": "Что посоветуешь на обед?"}
]
response = client.chat(messages=messages)
```

**Пример ответа:**
```python
{
    "content": "Рекомендую борщ и салат Цезарь!",
    "model": "GigaChat",
    "usage": {
        "prompt_tokens": 150,
        "completion_tokens": 80,
        "total_tokens": 230
    }
}
```

**Сценарий retry-логики:**
```
Попытка 1 → Ошибка → Ждем 1 секунду
Попытка 2 → Ошибка → Ждем 2 секунды
Попытка 3 → Успех → Возвращаем результат
```

### 4. Тестирование сервиса рекомендаций

**Цель:** Проверить координацию работы компонентов и кеширование.

**Сценарии:**
- Инициализация сервиса с зависимостями
- Cache hit: возврат меню из БД без вызова парсера
- Cache miss: вызов парсера и сохранение в БД
- Успешная обработка запроса через LLM
- Fallback при ошибке LLM
- Обработка ошибок загрузки меню

**Сценарий cache hit:**
```
1. Запрос меню на 2026-07-08
2. Проверка БД → меню найдено
3. Возврат меню из БД
4. Парсер НЕ вызывается
```

**Сценарий cache miss:**
```
1. Запрос меню на 2026-07-08
2. Проверка БД → меню не найдено
3. Вызов парсера → получение 86 блюд
4. Сохранение в БД
5. Возврат меню
```

**Сценарий fallback:**
```
1. Запрос пользователя
2. Получение меню (cache hit/miss)
3. Вызов LLM → Ошибка
4. Активация fallback
5. Возврат первых 5 блюд с общей стоимостью
```

### 5. Тестирование HTTP API

**Цель:** Проверить эндпоинты и валидацию данных.

**Сценарии:**
- Создание FastAPI приложения
- Работа корневого эндпоинта `/`
- Работа health check `/health`
- Валидация входных данных `/recommend`
- Обработка ошибок сервиса

**Пример запроса:**
```http
POST /recommend
Content-Type: application/json

{
  "query": "Что посоветуешь на обед?"
}
```

**Пример успешного ответа (200 OK):**
```json
{
  "status": "success",
  "dishes": [],
  "total_price": 0,
  "message": "На обед рекомендую борщ украинский (180 руб.) и котлету по-киевски (250 руб.)."
}
```

**Пример fallback-ответа (200 OK):**
```json
{
  "status": "fallback",
  "dishes": [
    {"name": "Борщ", "price": 180, "category": "Супы"},
    {"name": "Салат", "price": 120, "category": "Салаты"}
  ],
  "total_price": 300,
  "message": "Сервис временно недоступен. Вот несколько блюд..."
}
```

**Пример ошибки валидации (422 Unprocessable Entity):**
```json
{
  "detail": [
    {
      "loc": ["body", "query"],
      "msg": "ensure this value has at least 1 characters",
      "type": "value_error.any_str.min_length"
    }
  ]
}
```

### 6. Тестирование бота MAX

**Цель:** Проверить обработку сообщений и команд.

**Сценарии:**
- Инициализация бота
- Обработка входящих сообщений
- Вызов FastAPI API
- Форматирование ответов
- Обработка команд /start, /help, /menu
- Обработка ошибок сети

**Пример команды /start:**
```
Пользователь: /start
Бот: Привет! Я бот-помощник столовой 'Домостоловая'.
     Я могу помочь тебе выбрать блюда из меню...
```

**Пример обработки сообщения:**
```
Пользователь: Что посоветуешь на обед?
Бот: 
  1. Борщ — 180 руб. (Супы)
     Состав: Капуста, свекла, мясо. Вес: 250 г.
  
  2. Салат Цезарь — 220 руб. (Салаты)
     Состав: Курица, салат, соус. Вес: 200 г.
  
  💰 Общая стоимость: 400 руб.
  💡 Приятного аппетита!
```

### 7. Тестирование репозитория

**Цель:** Проверить CRUD операции с базой данных.

**Сценарии:**
- Инициализация репозитория
- Создание таблиц
- Сохранение нового меню
- Обновление существующего меню
- Получение меню по дате (cache hit/miss)
- Получение последнего меню
- Обработка ошибок БД

**Пример сохранения меню:**
```python
dishes = [
    {"name": "Борщ", "price": 180, "category": "Супы"},
    {"name": "Салат", "price": 120, "category": "Салаты"}
]
success = repository.save_menu(date.today(), dishes)
assert success is True
```

**Пример получения меню:**
```python
menu = repository.get_menu_by_date(date.today())
assert menu is not None
assert menu["date"] == "2026-07-08"
assert len(menu["dishes"]) == 2
```

### 8. Тестирование безопасности

**Цель:** Проверить, что секреты не попадают в репозиторий.

**Сценарии:**
- Файл `.env` не коммитится
- `.env.example` существует
- `.gitignore` содержит `.env`
- Структура проекта корректна

### 9. Тестирование структуры проекта

**Цель:** Проверить наличие всех необходимых директорий и файлов.

**Сценарии:**
- Наличие директорий: api, bot, config, database, llm, parser, services, tests, logs
- Наличие файлов: README.md, requirements.txt, .env.example
- Наличие `__init__.py` в пакетах

## 🔧 Mock-объекты в тестах

Для изоляции тестов от внешних зависимостей используются mock-объекты:

### Mock GigaChat API
```python
@patch("llm.gigachat_client.GigaChat")
def test_gigachat_complete_returns_response(mock_gigachat_class):
    mock_response = Mock()
    mock_response.choices = [Mock()]
    mock_response.choices[0].message.content = "Рекомендую борщ!"
    mock_gigachat_class.return_value.chat.return_value = mock_response
```

### Mock HTTP запросов
```python
@patch("parser.domstolovaya_parser.requests.get")
def test_parse_menu_makes_request(mock_get):
    mock_response = Mock()
    mock_response.status_code = 200
    mock_response.text = "<html>...</html>"
    mock_get.return_value = mock_response
```

### Mock базы данных
```python
def test_ensure_menu_uses_cache(monkeypatch):
    mock_repository = Mock()
    mock_repository.get_menu_by_date.return_value = {
        "date": "2026-07-08",
        "dishes": [...]
    }
```

## 📈 Покрытие кода

Для проверки покрытия кода тестами:

```bash
# Установка плагина
pip install pytest-cov

# Запуск с отчетом
pytest --cov=. --cov-report=term-missing

# HTML отчет
pytest --cov=. --cov-report=html
```

**Целевое покрытие:** 80%+ для всех модулей.

## 🔄 CI/CD тестирование

Тесты автоматически запускаются через GitHub Actions при:
- Push в ветки `main` и `develop`
- Pull request в ветку `main`

**Файл конфигурации:** `.github/workflows/ci.yml`

**Шаги CI:**
1. Checkout кода
2. Установка Python 3.14
3. Установка зависимостей
4. Запуск flake8 (линтер)
5. Установка переменных окружения
6. Запуск pytest

## 🐛 Отладка тестов

### Запуск теста с выводом print
```bash
pytest tests/test_parser.py -v -s
```

### Запуск теста с отладчиком
```bash
pytest tests/test_parser.py::test_name --pdb
```

### Запуск только упавших тестов
```bash
pytest --lf  # last failed
pytest --ff  # failed first
```

### Запуск тестов параллельно
```bash
pip install pytest-xdist
pytest -n auto
```

## 📝 Лучшие практики тестирования

1. **Изоляция тестов** - каждый тест должен быть независимым
2. **Использование mock** - для внешних зависимостей (API, БД)
3. **Тестовые данные** - использование временных файлов и баз данных
4. **Читаемые имена** - тесты должны описывать сценарий
5. **One assert per test** - один тест проверяет одну вещь
6. **Arrange-Act-Assert** - подготовка, действие, проверка
7. **Граничные значения** - тестирование крайних случаев
8. **Обработка ошибок** - тестирование негативных сценариев

## 📚 Дополнительные ресурсы

- [pytest документация](https://docs.pytest.org/)
- [pytest-mock документация](https://pytest-mock.readthedocs.io/)
- [FastAPI тестирование](https://fastapi.tiangolo.com/tutorial/testing/)
- [SQLAlchemy тестирование](https://docs.sqlalchemy.org/en/20/orm/extensions/asyncio.html)

---

**Последнее обновление:** Июль 2026  
**Количество тестов:** 88  
**Статус:** ✅ Все тесты проходят