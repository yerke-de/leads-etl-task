# Leads ETL Pipeline

ETL-пайплайн для загрузки лидов из REST API в PostgreSQL с оркестрацией через Apache Airflow.

## Задание

Обратиться к эндпоинту, перевести вложенный JSON в плоский формат и сохранить в базу данных. Приложить SQL для создания таблиц в аналитическом хранилище (DWH) и DAG для Airflow.

## Архитектура

```
REST API → Python (requests) → flatten JSON → PostgreSQL → Airflow (оркестрация)
```

## Решение

### Структура данных

Исходный JSON содержит вложенные массивы `PHONE` и `EMAIL` — у одного лида может быть несколько контактов. Поэтому данные разбиты на две таблицы с отношением 1:N.

**Таблица `leads`** — основные поля лида:

```sql
CREATE TABLE IF NOT EXISTS leads (
    lead_id         INTEGER PRIMARY KEY,
    title           TEXT,
    first_name      TEXT,
    last_name       TEXT,
    status_id       TEXT,
    source_id       TEXT,
    client_type     TEXT,
    contact_method  TEXT
);
```

**Таблица `lead_contacts`** — телефоны и email лида:

```sql
CREATE TABLE IF NOT EXISTS lead_contacts (
    id              SERIAL PRIMARY KEY,
    lead_id         INTEGER REFERENCES leads(lead_id),
    contact_type    TEXT,   -- PHONE или EMAIL
    value_type      TEXT,   -- MOBILE, WORK, HOME...
    contact_value   TEXT    -- номер или адрес
);
```

### Аргументация названий колонок

| Исходное | В БД | Причина |
|---|---|---|
| `ID` | `lead_id` | Понятно к чему относится без контекста таблицы |
| `NAME` | `first_name` | Стандартное название, `NAME` двусмысленно |
| `LAST_NAME` | `last_name` | snake_case — стандарт PostgreSQL и DWH |
| `UF_CLIENT_TYPE` | `client_type` | Убран технический префикс Битрикс24 `UF_` |
| `UF_CONTACT_METHOD` | `contact_method` | То же самое |

Все названия в `snake_case` — стандарт для PostgreSQL и аналитических хранилищ.

## Стек

- **Python** — requests, psycopg2
- **PostgreSQL** — хранилище данных
- **Apache Airflow** — оркестрация, запуск по расписанию
- **Docker / docker-compose** — локальная инфраструктура

## Структура проекта

```
leads-etl-task/
├── dags/
│   └── leads_dag.py       # Airflow DAG
├── src/
│   └── leads_etl.py       # ETL-логика
├── .env.example            # шаблон переменных окружения
├── docker-compose.yml      # PostgreSQL + Airflow
└── README.md
```

## Запуск

**1. Клонируй репозиторий**
```bash
git clone <url>
cd leads-etl-task
```

**2. Создай `.env` файл**
```bash
cp .env.example .env
```
Заполни своими значениями:
```
POSTGRES_USER=myuser
POSTGRES_PASSWORD=mypassword
POSTGRES_DB=leads
POSTGRES_HOST=postgres-data
POSTGRES_PORT=5432
```

**3. Запусти инфраструктуру**
```bash
docker-compose up airflow-init   # один раз — инициализация
docker-compose up -d             # запуск всех сервисов
```

**4. Открой Airflow UI**

Перейди на `http://localhost:8080` (логин: `admin`, пароль: `admin`)

Найди DAG `leads_to_postgres` и запусти вручную или дождись автозапуска в 09:00.

## Повторный запуск

Безопасен — дубликаты не создаются (`ON CONFLICT DO NOTHING` для лидов, `DELETE + INSERT` для контактов).