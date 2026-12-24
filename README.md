# Library Management — единый проект по практикам № 1–5

Учебная система управления библиотекой на Python. Все пять этапов объединены в одном приложении: доменная модель, БД и репозитории, REST API, аутентификация/авторизация и автоматические тесты.

> Методические указания описывают Spring Boot / Spring Data JPA / Spring Security, но общие требования курса разрешают любой объектно-ориентированный язык, включая Python. Поэтому реализованы функциональные аналоги на FastAPI, SQLAlchemy и механизме bearer-сессий. Это не Spring Boot-проект и не заявляется как реализация Spring-классов.

## 1. Требования

- Python 3.10 или новее (проверено на Python 3.13).
- SQLite используется по умолчанию; PostgreSQL — опционально.
- Git для ведения истории изменений.

## 2. Установка в Windows

Откройте PowerShell в корневой папке `library_management`:

```powershell
py -3 -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -e ".[test]"
```

Если PowerShell запрещает активацию скрипта, для текущего окна выполните `Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass`, затем повторите активацию.

## 3. Установка в Linux / macOS

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -e ".[test]"
```

## 4. Конфигурация и база данных

Скопируйте `.env.example` в `.env` при необходимости и измените `DATABASE_URL`. Файл `.env` автоматически загружается при старте приложения. Для стандартного запуска ничего настраивать не требуется: SQLite-файл `library.db` создаётся автоматически в текущей рабочей директории.

Для PostgreSQL:

1. Создайте БД `library_db` и пользователя с правами на неё.
2. Установите драйвер: `pip install "psycopg[binary]>=3.1"`.
3. Установите переменную окружения, например:
   `DATABASE_URL=postgresql+psycopg://library_user:password@localhost:5432/library_db`
4. Запускайте приложение из корня проекта.

Таблицы создаются при запуске через SQLAlchemy metadata. Для промышленной эксплуатации следует добавить Alembic-миграции и вынести секреты из переменных окружения в секрет-хранилище.

## 5. Запуск

```bash
python -m library_management
```

Приложение доступно на `http://127.0.0.1:8000`. Интерактивная документация Swagger UI: `http://127.0.0.1:8000/docs`; OpenAPI: `http://127.0.0.1:8000/openapi.json`.

## 6. Первое использование

1. Зарегистрируйте пользователя через `POST /api/auth/register`:
   `{"email":"reader@example.com","password":"password123","first_name":"Иван","last_name":"Иванов"}`.
2. Войдите через `POST /api/auth/login` с теми же email и password.
3. Скопируйте `access_token` из ответа.
4. В Swagger нажмите **Authorize** и укажите `Bearer <access_token>` (либо добавляйте заголовок `Authorization: Bearer <access_token>` к запросам).
5. Создайте автора и категорию, затем книгу. Для выдачи создайте запись `/api/loans`; возврат оформляется через `/api/loans/{id}/return`.

Пароли хранятся как PBKDF2-HMAC-SHA256 хеши, поле пароля не включается в DTO ответа. Токен действует 8 часов. Учебные сессии хранятся в памяти процесса и сбрасываются после перезапуска приложения; для многопроцессной/боевой эксплуатации нужен общий серверный store сессий.

## 7. API

- `POST /api/auth/register`, `POST /api/auth/login`, `POST /api/auth/logout`, `GET /api/auth/me`.
- `GET/POST/PUT/DELETE /api/authors` и `GET/PUT/DELETE /api/authors/{id}`.
- Аналогичные CRUD-маршруты для `/api/categories` и `/api/books`.
- `GET /api/books/search?title=...` — поиск по названию.
- `GET /api/users`, `GET/PUT/DELETE /api/users/{id}` — безопасное чтение и изменение профиля; создание выполняется через регистрацию, удаление запрещено при наличии истории выдач.
- `GET/POST /api/loans`, `GET/PUT/DELETE /api/loans/{id}`, `POST /api/loans/{id}/return`.

Операции с библиотечными данными защищены bearer-аутентификацией, в том числе возврат книги. Создание выдачи атомарно проверяет наличие экземпляра и уменьшает остаток; повторный возврат не увеличивает его второй раз. Для статуса выдачи предусмотрены значения `ACTIVE`, `RETURNED` и `OVERDUE`. Удаление связанных авторов, категорий и книг блокируется; изменение остатка книги блокируется, пока есть невозвращённые выдачи. Конфликты уникальности и внешних ключей возвращаются как HTTP 409.

## 8. Тестирование

```bash
pytest -v
```

Тесты используют отдельную временную SQLite-базу и проверяют регистрацию/вход, защиту API, CRUD книг, поиск, жизненный цикл выдачи, повторный возврат, изменение остатков, связанные записи, просрочку и некорректные хеши паролей. Текущая проверка: 17 тестов пройдены.

## 9. Структура проекта

```text
library_management/
├── .env.example
├── README.md
├── pyproject.toml
├── requirements-dev.txt
├── docs/
│   ├── uml_classes.dot
│   ├── uml_classes.png
│   ├── database_relations.dot
│   ├── database_relations.png
├── src/library_management/
│   ├── main.py                 # создание FastAPI-приложения
│   ├── __main__.py             # запуск Uvicorn
│   ├── entity/models.py        # Author, Book, User, Category, Loan
│   ├── dto/schemas.py          # входные и выходные DTO
│   ├── repository/             # слой доступа к данным
│   ├── service/                # бизнес-логика и безопасность
│   ├── controller/api.py       # REST-маршруты
│   └── config/database.py      # подключение и сессии БД
└── tests/
    ├── conftest.py
    ├── test_api.py
    ├── test_repository.py
    └── test_security.py
```

## 10. Git

```bash
git init
git add .
git commit -m "Implement library management practices 1-5"
```

После создания пустого репозитория GitHub подключите его через `git remote add origin <URL>` и отправьте ветку `main` командой `git push -u origin main`.
