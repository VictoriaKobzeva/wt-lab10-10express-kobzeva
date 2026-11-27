#!/usr/bin/env python3
"""Сборка отчёта по лабораторной работе WT-10 в формате DOCX."""

import json
from pathlib import Path

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

ROOT = Path(__file__).resolve().parent.parent
IMG = ROOT / "docs" / "img"
OUT = ROOT / "wt-lab10-kobzeva.docx"
DATA = json.loads((ROOT / "docs" / "report_data.json").read_text(encoding="utf-8"))

APP_JS = (ROOT / "app.js").read_text(encoding="utf-8")
DB_JS = (ROOT / "db" / "index.js").read_text(encoding="utf-8")
PKG_JSON = (ROOT / "package.json").read_text(encoding="utf-8")
GITIGNORE = (ROOT / ".gitignore").read_text(encoding="utf-8")

DARK = RGBColor(0x1F, 0x38, 0x64)
MID = RGBColor(0x2E, 0x54, 0x96)
GREY = RGBColor(0x59, 0x59, 0x59)
CODE_BG = "F3F5F8"
HEAD_BG = "DCE6F1"

doc = Document()

# ---------- страница и базовые стили ----------
section = doc.sections[0]
section.page_width = Cm(21)
section.page_height = Cm(29.7)
section.top_margin = Cm(2)
section.bottom_margin = Cm(2)
section.left_margin = Cm(2.5)
section.right_margin = Cm(1.5)

normal = doc.styles["Normal"]
normal.font.name = "Times New Roman"
normal.font.size = Pt(12)
normal.element.rPr.rFonts.set(qn("w:eastAsia"), "Times New Roman")
normal.paragraph_format.line_spacing = 1.15
normal.paragraph_format.space_after = Pt(4)

for name, size, color in (("Heading 1", 16, DARK), ("Heading 2", 13, MID)):
    st = doc.styles[name]
    st.font.name = "Times New Roman"
    st.element.rPr.rFonts.set(qn("w:eastAsia"), "Times New Roman")
    st.font.size = Pt(size)
    st.font.bold = True
    st.font.color.rgb = color
    st.paragraph_format.space_before = Pt(14 if size == 16 else 10)
    st.paragraph_format.space_after = Pt(6)
    st.paragraph_format.keep_with_next = True


def shade(paragraph, fill):
    pPr = paragraph._p.get_or_add_pPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), fill)
    pPr.append(shd)


def borders(paragraph, color="D0D7E2"):
    pPr = paragraph._p.get_or_add_pPr()
    pBdr = OxmlElement("w:pBdr")
    for edge in ("top", "left", "bottom", "right"):
        el = OxmlElement(f"w:{edge}")
        el.set(qn("w:val"), "single")
        el.set(qn("w:sz"), "6")
        el.set(qn("w:space"), "4")
        el.set(qn("w:color"), color)
        pBdr.append(el)
    pPr.append(pBdr)


def code(text, size=8.2):
    p = doc.add_paragraph()
    pf = p.paragraph_format
    pf.space_before = Pt(2)
    pf.space_after = Pt(8)
    pf.left_indent = Cm(0.25)
    pf.right_indent = Cm(0.1)
    pf.line_spacing = 1.0
    shade(p, CODE_BG)
    borders(p)
    run = p.add_run(text.rstrip())
    run.font.name = "Consolas"
    run._element.rPr.rFonts.set(qn("w:eastAsia"), "Consolas")
    run.font.size = Pt(size)
    return p


def para(text="", bold=False, italic=False, align=None, size=None, color=None,
         space_after=None):
    p = doc.add_paragraph()
    if align is not None:
        p.alignment = align
    if space_after is not None:
        p.paragraph_format.space_after = Pt(space_after)
    run = p.add_run(text)
    run.bold = bold
    run.italic = italic
    if size:
        run.font.size = Pt(size)
    if color:
        run.font.color.rgb = color
    return p


def bullets(items):
    for item in items:
        p = doc.add_paragraph(style="List Bullet")
        p.paragraph_format.space_after = Pt(2)
        p.add_run(item)


def caption(text):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(2)
    p.paragraph_format.space_after = Pt(10)
    run = p.add_run(text)
    run.italic = True
    run.font.size = Pt(9.5)
    run.font.color.rgb = GREY


def image(name, width=15.4, cap=None):
    path = IMG / name
    if not path.exists():
        para(f"[Скриншот {name} не найден]", italic=True, color=GREY)
        return False
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(4)
    p.paragraph_format.space_after = Pt(10)
    p.paragraph_format.keep_together = True
    p.add_run().add_picture(str(path), width=Cm(width))
    if cap:
        p.add_run().add_break()
        run = p.add_run(cap)
        run.italic = True
        run.font.size = Pt(9.5)
        run.font.color.rgb = GREY
    return True


def table(headers, rows, widths=None, font=10):
    t = doc.add_table(rows=1, cols=len(headers))
    t.style = "Table Grid"
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    hdr = t.rows[0].cells
    for i, h in enumerate(headers):
        hdr[i].text = ""
        p = hdr[i].paragraphs[0]
        run = p.add_run(h)
        run.bold = True
        run.font.size = Pt(font)
        shade(p, HEAD_BG)
    for row in rows:
        cells = t.add_row().cells
        for i, value in enumerate(row):
            cells[i].text = ""
            p = cells[i].paragraphs[0]
            run = p.add_run(str(value))
            run.font.size = Pt(font)
    if widths:
        for row in t.rows:
            for i, w in enumerate(widths):
                row.cells[i].width = Cm(w)
    doc.add_paragraph().paragraph_format.space_after = Pt(2)
    return t


def add_page_numbers():
    footer = doc.sections[0].footer
    p = footer.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run()
    fld = OxmlElement("w:fldSimple")
    fld.set(qn("w:instr"), "PAGE")
    run._r.addnext(fld)


def pretty(raw):
    """Переформатирует JSON-строку для вывода в отчёте."""
    return json.dumps(json.loads(raw), ensure_ascii=False, indent=2)


# ---------- титульная страница ----------
for _ in range(4):
    doc.add_paragraph()

para("Лабораторная работа WT-10", bold=True, align=WD_ALIGN_PARAGRAPH.CENTER,
     size=16, color=MID, space_after=12)
para("Разработка REST API на Express\nс подключением PostgreSQL", bold=True,
     align=WD_ALIGN_PARAGRAPH.CENTER, size=24, color=DARK, space_after=24)
para("Дисциплина: Web-технологии", align=WD_ALIGN_PARAGRAPH.CENTER,
     size=13, space_after=2)
para("Проект: wt-lab10-10express-kobzeva", align=WD_ALIGN_PARAGRAPH.CENTER,
     size=13, space_after=2)
para("Выполнила: Кобзева Виктория, группа УИР-1", align=WD_ALIGN_PARAGRAPH.CENTER,
     size=13, space_after=2)
para("Дата: 27 ноября 2026 г.", align=WD_ALIGN_PARAGRAPH.CENTER,
     size=13, space_after=2)
para("GitHub: github.com/VictoriaKobzeva/wt-lab10-10express-kobzeva",
     align=WD_ALIGN_PARAGRAPH.CENTER, size=12, color=MID, space_after=2)
para("Демо: wt-lab10-10express-kobzeva.onrender.com",
     align=WD_ALIGN_PARAGRAPH.CENTER, size=12, color=MID)

doc.add_page_break()

# ---------- 1. Цель ----------
doc.add_heading("1. Цель работы", level=1)
para("Освоить разработку серверного приложения на Node.js с использованием "
     "Express и PostgreSQL.")
bullets([
    "установить и настроить Express, создать Express-приложение;",
    "организовать маршрутизацию и использовать middleware;",
    "подключить PostgreSQL через пакет pg и пул соединений;",
    "выполнять параметризованные SQL-запросы из Node.js;",
    "реализовать CRUD-операции, поиск, валидацию и обработку ошибок;",
    "использовать существующую базу данных предыдущих лабораторных;",
    "опубликовать приложение на GitHub и Render и подключить его к PostgreSQL.",
])

doc.add_heading("2. Версия Node.js и инструменты", level=1)
para("Приложение разработано и проверено на следующих версиях:")
table(
    ["Компонент", "Версия"],
    [
        ["Node.js", "v22.23.5"],
        ["npm", "10.9.9"],
        ["Express", "4.21.2"],
        ["pg", "8.13.1"],
        ["PostgreSQL", "16"],
        ["ОС разработки", "macOS 26.6.2 (Apple Silicon)"],
    ],
    widths=[7, 8],
)

# ---------- 3. Структура ----------
doc.add_heading("3. Структура проекта", level=1)
code(
    """wt-lab10-10express-kobzeva/
├── db/
│   ├── index.js      # пул подключений pg
│   └── init.js       # создание таблицы Products и демо-данные
├── docs/
│   ├── build_report.py
│   ├── report_data.json
│   └── img/
├── app.js            # маршруты Express
├── package.json
├── package-lock.json
├── render.yaml
├── .env.example
└── .gitignore"""
)

para("Файл .env с реальной строкой подключения в Git не попадает: в репозитории "
     "есть только .env.example. На Render строка подключения хранится "
     "в переменной окружения DATABASE_URL.")

doc.add_page_break()

# ---------- 4. package.json ----------
doc.add_heading("4. package.json", level=1)
code(PKG_JSON)

# ---------- 5. db/index.js ----------
doc.add_heading("5. Подключение к PostgreSQL: db/index.js", level=1)
para("Для доступа к базе используется пул соединений pg.Pool: он переиспользует "
     "открытые соединения и ограничивает их количество (max: 10). Строка "
     "подключения берётся из DATABASE_URL; локально по умолчанию используется "
     "база wt_lab8.")
code(DB_JS)
para("Для внешнего хоста Render (в адресе есть точка) включается SSL, для "
     "внутреннего адреса — нет. Параметры пула задают тайм-ауты простоя и "
     "подключения, а обработчик pool.on(\"error\") не даёт упасть процессу при "
     "разрыве соединения.")
para("Модуль db/init.js при старте выполняет CREATE TABLE IF NOT EXISTS "
     "\"Products\" и добавляет четыре демонстрационных товара, если таблица "
     "пустая. Это нужно, чтобы API сразу возвращало данные и на Render, где нет "
     "интерактивного доступа к консоли PostgreSQL.")

doc.add_page_break()

# ---------- 6. app.js ----------
doc.add_heading("6. Основная часть app.js", level=1)
para("Маршруты объявлены в следующем порядке: информационные, проверка БД, "
     "поиск, CRUD и обработчики ошибок. Поиск расположен до /api/products/:id, "
     "иначе слово search попало бы в параметр id.")
para("Полный исходный код файла app.js:")
code(APP_JS)

doc.add_page_break()

# ---------- 7. .gitignore ----------
doc.add_heading("7. .gitignore", level=1)
code(GITIGNORE)
para("В Git не попадают node_modules, файл .env с паролями и строками "
     "подключения, журналы и служебные файлы macOS.")

# ---------- 8. Проверка API ----------
doc.add_heading("8. Проверка API", level=1)
para("Все запросы ниже выполнены к опубликованному приложению на Render.")
table(
    ["Метод", "URL", "Результат"],
    [
        ["GET", "/", "Информация о сервере"],
        ["GET", "/api/info", "Информация о приложении"],
        ["GET", "/api/db-test", "Проверка подключения к БД"],
        ["GET", "/api/products", "Список товаров"],
        ["GET", "/api/products/1", "Один товар"],
        ["GET", "/api/products/search?name=клавиатура", "Результат поиска"],
        ["POST", "/api/products", "Создание товара (201)"],
        ["PUT", "/api/products/:id", "Изменение товара"],
        ["DELETE", "/api/products/:id", "Удаление товара"],
        ["GET", "/test", "404 — маршрут не найден"],
    ],
    widths=[2.2, 8.2, 5.2],
)

doc.add_heading("8.1. GET /api/info", level=2)
image("live-api-info.png", 14, "Рис. 1. Ответ GET /api/info")
code(pretty(DATA["info"]))

doc.add_heading("8.2. GET /api/db-test", level=2)
para("Маршрут выполняет SELECT NOW() и подтверждает, что пул соединений "
     "действительно подключён к PostgreSQL.")
image("live-api-db-test.png", 14, "Рис. 2. Ответ GET /api/db-test")
code(pretty(DATA["db_test"]))

doc.add_page_break()

doc.add_heading("8.3. GET /api/products", level=2)
image("live-api-products.png", 13, "Рис. 3. Список товаров из PostgreSQL")

doc.add_heading("8.4. GET /api/products/:id", level=2)
para("Запрос GET /api/products/1 возвращает один товар:")
code(pretty(DATA["product_one"]))

doc.add_heading("8.5. POST /api/products", level=2)
para("Тело запроса:")
code('''{
  "name": "Клавиатура",
  "category": "Аксессуары",
  "price": 150,
  "isAvailable": true,
  "description": "Механическая клавиатура"
}''')
para(f"Ответ: HTTP {DATA['create_status']} Created")
code(pretty(DATA["create"]))

doc.add_heading("8.6. PUT /api/products/:id", level=2)
para("Тело запроса:")
code('''{
  "name": "Клавиатура Pro",
  "category": "Аксессуары",
  "price": 220,
  "isAvailable": true,
  "description": "Обновлённое описание"
}''')
para(f"Ответ: HTTP {DATA['update_status']} OK")
code(pretty(DATA["update"]))

doc.add_heading("8.7. DELETE /api/products/:id", level=2)
para(f"Ответ: HTTP {DATA['delete_status']} OK")
code(pretty(DATA["delete"]))

doc.add_heading("8.8. Поиск: GET /api/products/search?name=клавиатура", level=2)
para("Поиск использует ILIKE и параметр $1; значение передаётся как шаблон "
     "%значение%, поэтому SQL-инъекция через строку поиска невозможна.")
image("live-api-search.png", 14, "Рис. 4. Результат поиска")

doc.add_heading("8.9. Обработка ошибок", level=2)
para("Неизвестный маршрут GET /test:")
code('''HTTP 404
''' + pretty(DATA["not_found_route"]))
para("Некорректные данные POST /api/products (пустое имя и отрицательная цена):")
code(f"HTTP {DATA['invalid_status']}\n" + pretty(DATA["invalid"]))
para("Повторный GET удалённого товара:")
code(f"HTTP {DATA['deleted_get_status']}\n" + pretty(DATA["deleted_get"]))

doc.add_page_break()

# ---------- 9. PostgreSQL ----------
doc.add_heading("9. Проверка данных в PostgreSQL", level=1)
para("После CRUD-операций данные проверены напрямую в PostgreSQL:")
image("psql-products.png", 15, "Рис. 5. Данные таблицы Products в PostgreSQL")
para("Цепочка обработки запроса: HTTP-запрос → Express → параметризованный SQL → "
     "PostgreSQL → результат SQL → JSON → HTTP-ответ. Созданный через POST товар "
     "появляется в таблице, после PUT его поля меняются, после DELETE запись "
     "исчезает.")

# ---------- 10. GitHub и Render ----------
doc.add_heading("10. Публикация на GitHub и Render", level=1)
table(
    ["Параметр", "Значение"],
    [
        ["GitHub", "github.com/VictoriaKobzeva/wt-lab10-10express-kobzeva"],
        ["Render", "wt-lab10-10express-kobzeva.onrender.com"],
        ["Тип сервиса", "Web Service, Runtime: Node"],
        ["Build Command", "npm install"],
        ["Start Command", "npm start"],
        ["Health Check Path", "/api/info"],
        ["Переменная окружения", "DATABASE_URL (Internal Database URL)"],
        ["База данных", "PostgreSQL из предыдущих лабораторных"],
    ],
    widths=[5.4, 10.2],
)
para("Приложение слушает 0.0.0.0 и порт из process.env.PORT — это требование "
     "Render. Строка подключения не хранится в репозитории: она задана в "
     "настройках сервиса и читается из DATABASE_URL.")

# ---------- 11. Проверка после публикации ----------
doc.add_heading("11. Проверка API после публикации", level=1)
para("После деплоя проверены GET /api/info, GET /api/db-test, GET /api/products, "
     "GET /api/products/1, поиск, POST, PUT, DELETE, а также ответы 400 и 404. "
     "Ниже — ответ корневого маршрута опубликованного приложения:")
code(pretty(DATA["root"]))
para("Все ответы совпадают с локальными, данные сохраняются в PostgreSQL на "
     "Render: созданный товар получил Id = 5, после PUT изменилось название и "
     "цена, после DELETE запись исчезла, а повторный GET вернул 404.")

# ---------- 12. Выводы ----------
doc.add_heading("12. Выводы", level=1)
para("В ходе работы создано Express-приложение с маршрутизацией и middleware, "
     "подключён PostgreSQL через пул pg, реализованы полный CRUD, поиск, "
     "валидация входных данных и обработка ошибок. Все SQL-запросы "
     "параметризованы. Приложение опубликовано на GitHub и Render и работает с "
     "облачной базой PostgreSQL.")

add_page_numbers()
doc.save(OUT)
print(f"Отчёт сохранён: {OUT}")
