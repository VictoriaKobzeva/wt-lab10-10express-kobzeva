# Лабораторная работа WT-10. REST API на Express с подключением PostgreSQL

Проект: **wt-lab10-10express-kobzeva**

REST API для предметной области «Товары»: Node.js, Express, PostgreSQL,
пул соединений `pg`, CRUD, поиск, валидация и обработка ошибок.

- **GitHub:** <https://github.com/VictoriaKobzeva/wt-lab10-10express-kobzeva>
- **Демо на Render:** <https://wt-lab10-10express-kobzeva.onrender.com>
- **Отчёт:** `wt-lab10-kobzeva.docx` (исходник — `docs/build_report.py`)
- **Node.js:** 22.23.5

## Структура проекта

```text
wt-lab10-10express-kobzeva/
├── db/
│   ├── index.js      # пул подключений pg
│   └── init.js       # создание таблицы Products и демо-данные
├── docs/
│   ├── build_report.py
│   └── img/
├── app.js            # маршруты Express
├── package.json
├── package-lock.json
├── render.yaml
├── .env.example
└── .gitignore
```

## Итоговое API

| Метод | URL | Назначение |
|---|---|---|
| GET | `/` | Информация о сервере и список маршрутов |
| GET | `/api/info` | Информация о приложении |
| POST | `/api/test` | Проверка разбора JSON (`req.body`) |
| GET | `/api/db-test` | Проверка подключения к PostgreSQL |
| GET | `/api/products` | Список товаров |
| GET | `/api/products/:id` | Товар по идентификатору |
| GET | `/api/products/search?name=...` | Поиск по названию (ILIKE) |
| POST | `/api/products` | Создание товара (201) |
| PUT | `/api/products/:id` | Изменение товара |
| DELETE | `/api/products/:id` | Удаление товара |

Пример создания:

```json
{
  "name": "Клавиатура",
  "category": "Аксессуары",
  "price": 150,
  "isAvailable": true,
  "description": "Механическая клавиатура"
}
```

Коды ответов: `200` — успех, `201` — создано, `400` — некорректные данные,
`404` — товар или маршрут не найден, `500` — ошибка БД.

## База данных

Используется PostgreSQL из предыдущих лабораторных (локально — база `wt_lab8`).
Приложение при старте выполняет `CREATE TABLE IF NOT EXISTS "Products"` и, если
таблица пустая, добавляет четыре демонстрационных товара. Это делает запуск
воспроизводимым и на Render, где нет доступа к консоли PostgreSQL.

Структура таблицы:

| Поле | Тип |
|---|---|
| `Id` | `SERIAL PRIMARY KEY` |
| `Name` | `VARCHAR(200) NOT NULL` |
| `Category` | `VARCHAR(100) NOT NULL` |
| `Price` | `NUMERIC(12,2) NOT NULL CHECK (>= 0)` |
| `IsAvailable` | `BOOLEAN NOT NULL DEFAULT TRUE` |
| `CreatedAt` | `TIMESTAMPTZ NOT NULL DEFAULT NOW()` |
| `Description` | `TEXT` |

Все SQL-запросы параметризованы (`$1`, `$2`, ...), конкатенация значений в SQL
не используется.

## Локальный запуск

```bash
npm install
export DATABASE_URL="postgresql://postgres:postgres@localhost:5432/wt_lab8"
npm start
```

Проверка: <http://localhost:3000/api/products>

Переменные окружения:

| Переменная | Назначение |
|---|---|
| `DATABASE_URL` | строка подключения к PostgreSQL |
| `PORT` | порт (по умолчанию 3000) |

## Публикация на Render

Web Service (Runtime: Node):

- Build Command: `npm install`
- Start Command: `npm start`
- Health Check Path: `/api/info`
- Переменная `DATABASE_URL` — внутренняя строка подключения PostgreSQL на Render
- Приложение слушает `0.0.0.0` и порт из `process.env.PORT`
