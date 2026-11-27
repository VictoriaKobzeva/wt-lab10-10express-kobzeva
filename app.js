const express = require("express");
const pool = require("./db");
const { ensureDatabase } = require("./db/init");

const app = express();
const port = process.env.PORT || 3000;

// Middleware разбора JSON должен стоять до маршрутов, использующих req.body.
app.use(express.json());

const PRODUCT_COLUMNS = `
  "Id",
  "Name",
  "Category",
  "Price",
  "IsAvailable",
  "CreatedAt",
  "Description"
`;

// Приводит идентификатор из адреса к числу. null — если он некорректный.
function parseId(raw) {
  const id = Number(raw);
  return Number.isInteger(id) && id > 0 ? id : null;
}

// Проверяет тело запроса на создание/изменение товара.
// Возвращает { value } либо { errors }.
function validateProduct(body = {}) {
  const errors = [];
  const { name, category, price, isAvailable, description } = body;

  if (typeof name !== "string" || name.trim().length === 0) {
    errors.push("Поле name обязательно и должно быть строкой");
  } else if (name.trim().length > 200) {
    errors.push("Поле name не должно превышать 200 символов");
  }

  if (typeof category !== "string" || category.trim().length === 0) {
    errors.push("Поле category обязательно и должно быть строкой");
  } else if (category.trim().length > 100) {
    errors.push("Поле category не должно превышать 100 символов");
  }

  const numericPrice =
    typeof price === "number" || (typeof price === "string" && price.trim() !== "")
      ? Number(price)
      : NaN;

  if (!Number.isFinite(numericPrice) || numericPrice < 0) {
    errors.push("Поле price должно быть неотрицательным числом");
  }

  if (typeof isAvailable !== "boolean") {
    errors.push("Поле isAvailable обязательно и должно быть true или false");
  }

  if (
    description !== undefined &&
    description !== null &&
    typeof description !== "string"
  ) {
    errors.push("Поле description должно быть строкой");
  } else if (typeof description === "string" && description.length > 1000) {
    errors.push("Поле description не должно превышать 1000 символов");
  }

  if (errors.length > 0) {
    return { errors };
  }

  return {
    value: {
      name: name.trim(),
      category: category.trim(),
      price: numericPrice,
      isAvailable,
      description:
        typeof description === "string" ? description.trim() : null
    }
  };
}

// pg возвращает NUMERIC строкой; для JSON удобнее число.
function mapProduct(row) {
  return row ? { ...row, Price: Number(row.Price) } : row;
}

// ---------- Информационные маршруты ----------

app.get("/", (req, res) => {
  res.json({
    application: "WT-10. REST API на Express",
    author: "Кобзева Виктория",
    technology: "Node.js + Express",
    database: "PostgreSQL",
    node: process.version,
    endpoints: [
      "GET /",
      "GET /api/info",
      "GET /api/db-test",
      "GET /api/products",
      "GET /api/products/:id",
      "GET /api/products/search?name=...",
      "POST /api/products",
      "PUT /api/products/:id",
      "DELETE /api/products/:id"
    ]
  });
});

app.get("/api/info", (req, res) => {
  res.json({
    application: "Web Technologies",
    technology: "Node.js + Express",
    database: "PostgreSQL"
  });
});

// Тестовый POST-маршрут: показывает, что express.json() разобрал тело.
app.post("/api/test", (req, res) => {
  res.json({
    message: "Данные получены",
    data: req.body
  });
});

// ---------- Проверка подключения к PostgreSQL ----------

app.get("/api/db-test", async (req, res) => {
  try {
    const result = await pool.query("SELECT NOW() AS current_time");
    res.json(result.rows[0]);
  } catch (error) {
    console.error(error);
    res.status(500).json({
      error: "Ошибка подключения к базе данных"
    });
  }
});

// ---------- CRUD API ----------

// Поиск объявлен до маршрута /api/products/:id,
// иначе строка "search" попала бы в параметр id.
app.get("/api/products/search", async (req, res) => {
  try {
    const name = typeof req.query.name === "string" ? req.query.name.trim() : "";

    if (name.length > 200) {
      return res.status(400).json({
        error: "Слишком длинный поисковый запрос"
      });
    }

    const result = await pool.query(
      `
      SELECT ${PRODUCT_COLUMNS}
      FROM "Products"
      WHERE "Name" ILIKE $1
      ORDER BY "Id"
      `,
      [`%${name}%`]
    );

    res.json(result.rows.map(mapProduct));
  } catch (error) {
    console.error(error);
    res.status(500).json({
      error: "Ошибка поиска"
    });
  }
});

app.get("/api/products", async (req, res) => {
  try {
    const result = await pool.query(
      `
      SELECT ${PRODUCT_COLUMNS}
      FROM "Products"
      ORDER BY "Id"
      `
    );

    res.json(result.rows.map(mapProduct));
  } catch (error) {
    console.error(error);
    res.status(500).json({
      error: "Ошибка получения товаров"
    });
  }
});

app.get("/api/products/:id", async (req, res) => {
  try {
    const id = parseId(req.params.id);

    if (id === null) {
      return res.status(400).json({
        error: "Некорректный идентификатор товара"
      });
    }

    const result = await pool.query(
      `
      SELECT ${PRODUCT_COLUMNS}
      FROM "Products"
      WHERE "Id" = $1
      `,
      [id]
    );

    if (result.rows.length === 0) {
      return res.status(404).json({
        error: "Товар не найден"
      });
    }

    res.json(mapProduct(result.rows[0]));
  } catch (error) {
    console.error(error);
    res.status(500).json({
      error: "Ошибка получения товара"
    });
  }
});

app.post("/api/products", async (req, res) => {
  const { value, errors } = validateProduct(req.body);

  if (errors) {
    return res.status(400).json({
      error: "Некорректные данные товара",
      details: errors
    });
  }

  try {
    const result = await pool.query(
      `
      INSERT INTO "Products"
      ("Name", "Category", "Price", "IsAvailable", "Description")
      VALUES ($1, $2, $3, $4, $5)
      RETURNING ${PRODUCT_COLUMNS}
      `,
      [
        value.name,
        value.category,
        value.price,
        value.isAvailable,
        value.description
      ]
    );

    res.status(201).json(mapProduct(result.rows[0]));
  } catch (error) {
    console.error(error);
    res.status(500).json({
      error: "Ошибка создания товара"
    });
  }
});

app.put("/api/products/:id", async (req, res) => {
  const id = parseId(req.params.id);

  if (id === null) {
    return res.status(400).json({
      error: "Некорректный идентификатор товара"
    });
  }

  const { value, errors } = validateProduct(req.body);

  if (errors) {
    return res.status(400).json({
      error: "Некорректные данные товара",
      details: errors
    });
  }

  try {
    const result = await pool.query(
      `
      UPDATE "Products"
      SET
        "Name" = $1,
        "Category" = $2,
        "Price" = $3,
        "IsAvailable" = $4,
        "Description" = $5
      WHERE "Id" = $6
      RETURNING ${PRODUCT_COLUMNS}
      `,
      [
        value.name,
        value.category,
        value.price,
        value.isAvailable,
        value.description,
        id
      ]
    );

    if (result.rows.length === 0) {
      return res.status(404).json({
        error: "Товар не найден"
      });
    }

    res.json(mapProduct(result.rows[0]));
  } catch (error) {
    console.error(error);
    res.status(500).json({
      error: "Ошибка изменения товара"
    });
  }
});

app.delete("/api/products/:id", async (req, res) => {
  try {
    const id = parseId(req.params.id);

    if (id === null) {
      return res.status(400).json({
        error: "Некорректный идентификатор товара"
      });
    }

    const result = await pool.query(
      `
      DELETE FROM "Products"
      WHERE "Id" = $1
      RETURNING ${PRODUCT_COLUMNS}
      `,
      [id]
    );

    if (result.rows.length === 0) {
      return res.status(404).json({
        error: "Товар не найден"
      });
    }

    res.json({
      message: "Товар удалён",
      product: mapProduct(result.rows[0])
    });
  } catch (error) {
    console.error(error);
    res.status(500).json({
      error: "Ошибка удаления товара"
    });
  }
});

// ---------- Обработка ошибок ----------

// Неизвестный маршрут.
app.use((req, res) => {
  res.status(404).json({
    error: "Маршрут не найден"
  });
});

// Некорректный JSON и прочие необработанные ошибки.
app.use((error, req, res, next) => {
  if (error.type === "entity.parse.failed") {
    return res.status(400).json({
      error: "Некорректный JSON в теле запроса"
    });
  }

  console.error(error);
  res.status(500).json({
    error: "Внутренняя ошибка сервера"
  });
});

// Таблица создаётся до старта сервера, чтобы первый запрос не упал.
ensureDatabase()
  .then(() => {
    app.listen(port, "0.0.0.0", () => {
      console.log(`Server started on port ${port}`);
    });
  })
  .catch((error) => {
    console.error("Не удалось подготовить базу данных:", error.message);
    process.exit(1);
  });

module.exports = app;
