const pool = require("./index");

// Таблица Products должна существовать в базе из предыдущих лабораторных.
// Здесь она создаётся безопасно (IF NOT EXISTS) и заполняется демо-данными,
// если таблица пустая, — чтобы API сразу возвращало осмысленный список.
async function ensureDatabase() {
  await pool.query(`
    CREATE TABLE IF NOT EXISTS "Products" (
      "Id"          SERIAL PRIMARY KEY,
      "Name"        VARCHAR(200)   NOT NULL,
      "Category"    VARCHAR(100)   NOT NULL,
      "Price"       NUMERIC(12, 2) NOT NULL CHECK ("Price" >= 0),
      "IsAvailable" BOOLEAN        NOT NULL DEFAULT TRUE,
      "CreatedAt"   TIMESTAMPTZ    NOT NULL DEFAULT NOW(),
      "Description" TEXT
    )
  `);

  const { rows } = await pool.query(
    'SELECT COUNT(*)::int AS count FROM "Products"'
  );

  if (rows[0].count === 0) {
    await pool.query(
      `
      INSERT INTO "Products" ("Name", "Category", "Price", "IsAvailable", "Description")
      VALUES
        ('Ноутбук Lenovo IdeaPad', 'Электроника', 2499.00, TRUE,  'Ноутбук для учёбы и работы, 16 ГБ ОЗУ'),
        ('Мышь Logitech M185',    'Аксессуары',   49.90,  TRUE,  'Беспроводная мышь с USB-приёмником'),
        ('Клавиатура A4Tech',     'Аксессуары',   129.00, FALSE, 'Мембранная клавиатура, раскладка RU'),
        ('Монитор Dell 24"',      'Электроника', 899.00, TRUE,  'IPS-монитор Full HD с HDMI')
      `
    );
  }
}

module.exports = { ensureDatabase };
