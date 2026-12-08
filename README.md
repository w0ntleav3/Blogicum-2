<div align="center">

# Блогикум

### Есть что рассказать.

Личный блог с публичными историями, черновиками и REST API.<br>
От учебной страницы со списком записей — к полноценному Django-приложению.

[![checks](https://github.com/w0ntleav3/Blogicum-2/actions/workflows/ci.yml/badge.svg)](https://github.com/w0ntleav3/Blogicum-2/actions/workflows/ci.yml)
![Python](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)
![Django](https://img.shields.io/badge/Django-5.2_LTS-092E20?logo=django)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-17-4169E1?logo=postgresql&logoColor=white)
![Docker](https://img.shields.io/badge/Docker-Compose-2496ED?logo=docker&logoColor=white)

[Быстрый старт](#быстрый-старт) · [API](#api) · [Проверки](#проверки) · [Архитектура](#архитектура)

</div>

---

## О проекте

Блогикум — место для заметок о жизни, путешествиях и технологиях. Можно написать историю, оставить её в черновиках, назначить время публикации и обсудить с читателями. Адаптивный интерфейс работает без JavaScript: формы, поиск и навигация доступны и на телефоне.

Здесь я развиваю практические навыки backend-разработки: проектирование базы, права доступа, REST API, тестирование и запуск приложения в контейнерах.

**Автор — Карина · [w0ntleav3](https://github.com/w0ntleav3)**

<details>
<summary>Посмотреть интерфейс</summary>

![Главная страница Блогикума](docs/preview.jpg)

</details>

## Возможности

- **Публикации:** создание, редактирование и удаление своих записей, черновики и публикация по времени.
- **Лента:** категории, поиск по заголовку и тексту, пагинация и количество комментариев.
- **Общение:** комментарии с проверкой автора; личное избранное без дубликатов.
- **Аккаунты:** регистрация и вход на сайте через сессии, API через JWT.
- **REST API:** CRUD, фильтрация, поиск, сортировка, Swagger UI и OpenAPI.
- **Администрирование:** поиск, фильтры, управление категориями и модерация.
- **Интеграции:** RSS последних публикаций и readiness endpoint для базы и кеша.

## Стек

| Инструмент | Где используется |
| --- | --- |
| Python 3.12, Django 5.2 LTS | Модели, формы, шаблоны, авторизация и админка |
| Django REST Framework | Версионированный REST API |
| Simple JWT | Access token, ротация и отзыв refresh token |
| drf-spectacular | OpenAPI и Swagger UI |
| PostgreSQL 17, psycopg 3 | Основная база в Docker и CI |
| Redis 7 | Общее хранилище счётчиков ограничения запросов API |
| Gunicorn, WhiteNoise | WSGI-сервер и выдача собранной статики |
| Docker Compose | Приложение, PostgreSQL и Redis в одном окружении |
| pytest, pytest-django, coverage | Проверки поведения и прав доступа |
| Ruff, pip-audit, GitHub Actions | Стиль кода, аудит зависимостей и CI |

SQLite и кеш в памяти позволяют начать без Docker. Контейнерное окружение использует PostgreSQL и Redis. Диапазоны прямых зависимостей находятся в `requirements*.txt`, зафиксированные версии — в `requirements*.lock`.

## Быстрый старт

Нужны **Python 3.12** и Git. Команды выполняются из директории, где лежит README.

```bash
git clone https://github.com/w0ntleav3/Blogicum-2.git
cd Blogicum-2
python -m venv .venv
```

Активация окружения и копирование настроек:

```powershell
# Windows PowerShell
.venv\Scripts\Activate.ps1
Copy-Item .env.example .env
```

```bash
# macOS / Linux
source .venv/bin/activate
cp .env.example .env
```

После активации:

```bash
python -m pip install -r requirements-dev.lock
python blogicum/manage.py migrate
python blogicum/manage.py seed_demo
python blogicum/manage.py createsuperuser
python blogicum/manage.py runserver
```

Открыть **[localhost:8000](http://localhost:8000/)**. Swagger — **[/api/docs/](http://localhost:8000/api/docs/)**, админка — **[/admin/](http://localhost:8000/admin/)**.

`seed_demo` добавляет шесть историй и три категории. Повторный запуск не создаёт дубликаты. У демо-автора нет пароля: создайте свой аккаунт через регистрацию или `createsuperuser`.

## Запуск в Docker

Нужны Docker Engine / Docker Desktop с Linux containers и Compose v2.

Скопируйте `.env.example` в `.env`, затем:

```bash
docker compose build
docker compose run --rm web python manage.py migrate --noinput
docker compose run --rm web python manage.py seed_demo
docker compose run --rm web python manage.py createsuperuser
docker compose up -d --wait
```

Приложение доступно на **[localhost:8000](http://localhost:8000/)**. PostgreSQL и Redis доступны только внутри сети Compose, данные PostgreSQL сохраняются в named volume. Статика собирается при сборке образа. Приложение работает от отдельного пользователя без root.

```bash
docker compose logs -f web
docker compose down
```

Миграции выполняются перед запуском: несколько WSGI workers не должны одновременно менять схему базы.

## API

Базовый адрес: `/api/v1/`. Публичные записи доступны без авторизации. Для изменений используйте `Authorization: Bearer <access>`.

| Метод | Путь | Назначение |
| --- | --- | --- |
| GET / POST | `posts/` | Лента / создание записи |
| GET / PATCH / DELETE | `posts/{id}/` | Просмотр / изменение / удаление |
| POST / DELETE | `posts/{id}/bookmark/` | Добавить / убрать из избранного |
| GET | `posts/saved/` | Личное избранное |
| GET | `categories/`, `categories/{slug}/` | Категории |
| GET / POST | `comments/` | Комментарии / новый комментарий |
| GET / PATCH / DELETE | `comments/{id}/` | Просмотр / изменение / удаление |
| POST | `auth/token/` | Получить пару токенов |
| POST | `auth/refresh/` | Обновить токены |
| POST | `auth/logout/` | Отозвать refresh token |

Примеры для bash:

```bash
curl "http://localhost:8000/api/v1/posts/?search=утро&category__slug=personal&ordering=-pub_date"
curl "http://localhost:8000/api/v1/comments/?post=1"
curl -X POST http://localhost:8000/api/v1/auth/token/ \
  -H "Content-Type: application/json" \
  -d '{"username":"your-name","password":"your-password"}'
```

Список возвращается в формате `{count, next, previous, results}`, по 12 объектов на страницу. Фильтры публикаций: `category__slug`, `author__username`; сортировка: `pub_date`, `created_at`.

Access token действует 15 минут, refresh — один день. После обновления старый refresh становится недействительным. Выход отзывает refresh; уже выданный access остаётся действительным до истечения срока.

Swagger: `/api/docs/` · OpenAPI: `/api/schema/`.

## Архитектура

```mermaid
flowchart LR
    Browser[Браузер · Django templates] --> Django[Django · Gunicorn]
    Client[API-клиент · JWT] --> DRF[REST API v1]
    DRF --> Django
    Django --> DB[(PostgreSQL)]
    Django --> Redis[(Redis · API throttling)]
    Django --> Static[WhiteNoise · CSS]
```

```text
blogicum/
├── blog/
│   ├── models.py          # публикации, категории, комментарии, избранное
│   ├── views.py           # страницы и действия сайта
│   ├── api.py             # сериализаторы, права и viewsets
│   ├── forms.py           # формы публикаций и комментариев
│   ├── feeds.py           # RSS
│   └── management/        # демо-данные
├── blogicum/              # настройки, маршруты, healthcheck
├── pages/                 # информационные страницы
├── templates/             # общий каркас и авторизация
└── static/css/            # адаптивный интерфейс
tests/                     # сценарии сайта, API и моделей
.github/workflows/         # проверки и сборка Docker
```

**Права и видимость.** `Post.objects.published()` исключает черновики, будущие записи и скрытые категории из публичных списков. Автор видит свои записи отдельно. Изменять публикацию или комментарий может только его автор; модерация выполняется через админку. Запрет проверяется на сервере.

**Запросы к базе.** Автор и категория загружаются через `select_related`, число комментариев — SQL-агрегацией. Тесты контролируют количество SQL-запросов к ленте. Индекс помогает выбирать опубликованные записи, ограничение БД защищает избранное от дубликатов.

**Отложенная публикация.** Запись появляется при наступлении `pub_date` за счёт фильтра по текущему времени. Для этого сценария не нужна отдельная очередь задач. Если появятся рассылки или обработка файлов, для них можно добавить Celery.

## Проверки

```bash
ruff check .
ruff format --check .
pytest --cov --cov-report=term-missing
python blogicum/manage.py check
python blogicum/manage.py makemigrations --check --dry-run
python blogicum/manage.py spectacular --validate --fail-on-warn --file schema.yaml
python blogicum/manage.py collectstatic --noinput
pip-audit -r requirements.lock
```

Тесты проверяют права автора, скрытие черновиков, комментарии, избранное, поиск, пагинацию, JWT, CSRF, экранирование HTML, ошибки healthcheck и повторный импорт демо-данных. Порог покрытия в CI — **85%**.

Локальные тесты используют SQLite и кеш в памяти. GitHub Actions запускает те же сценарии на PostgreSQL и Redis, проверяет OpenAPI, миграции, стиль, зависимости и отдельно собирает и запускает Docker Compose.

Старые тесты учебного этапа заменены: они проверяли статический список Python и прежнюю разметку, а теперь приложение работает с базой данных. Исходная версия доступна в истории Git.

## Настройки и развёртывание

Параметры перечислены в [`.env.example`](.env.example). Файл `.env` не попадает в Git.

| Переменная | Для чего |
| --- | --- |
| `DEBUG` | Режим разработки; для сервера `False` |
| `SECRET_KEY` | Секрет приложения; в production нужен отдельный случайный ключ |
| `DATABASE_URL` | PostgreSQL; без значения используется SQLite |
| `REDIS_URL` | Redis; без значения используется кеш процесса |
| `ALLOWED_HOSTS` | Допустимые имена хоста через запятую |
| `CSRF_TRUSTED_ORIGINS` | Доверенные origin с протоколом |
| `SECURE_SSL_REDIRECT` | Перенаправление HTTP на HTTPS |
| `TRUST_PROXY` | Доверие `X-Forwarded-Proto` от настроенного reverse proxy |
| `LOG_LEVEL` | Уровень вывода логов в stdout |

Compose настроен для локального знакомства. Для публичного сервера настройте HTTPS на reverse proxy, задайте `DEBUG=False`, собственные `SECRET_KEY` и пароль PostgreSQL, домен в `ALLOWED_HOSTS` и `CSRF_TRUSTED_ORIGINS`, включите `SECURE_SSL_REDIRECT=True`. Если TLS завершает прокси, включайте `TRUST_PROXY` только когда он перезаписывает входящий `X-Forwarded-Proto`.

```bash
python blogicum/manage.py check --deploy --fail-level WARNING
```

`GET /health/` проверяет БД и кеш: `200 {"status":"ok"}` или `503 {"status":"unavailable"}`. Исключения попадают в серверный лог. Endpoint исключён из HTTPS redirect для внутренних проверок.

Ограничения API: 100 запросов в час для анонимного клиента, 1000 для пользователя и 10 запросов в минуту для выдачи/обновления токенов. Это базовое ограничение нагрузки; защиту от массовых атак следует настраивать на reverse proxy. Вход через HTML использует стандартную Django-аутентификацию.

Регулярно удаляйте истёкшие JWT-записи командой `python manage.py flushexpiredtokens` и делайте резервные копии PostgreSQL. У проекта пока нет восстановления пароля по email, загрузки изображений и автоматического деплоя: CI проверяет код и контейнерный запуск, а размещение на сервере остаётся отдельным шагом.
