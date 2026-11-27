const { Pool } = require("pg");

// На Render строка подключения приходит из переменной окружения.
// Локально по умолчанию используется база wt_lab8.
const connectionString =
  process.env.DATABASE_URL ||
  "postgresql://postgres:postgres@localhost:5432/wt_lab8";

// Внутренний адрес Render не использует TLS, внешний (с доменом) — требует SSL.
const isRemoteHost = /\./.test(new URL(connectionString).hostname);

const pool = new Pool({
  connectionString,
  ssl: isRemoteHost ? { rejectUnauthorized: false } : false,
  max: 10,
  idleTimeoutMillis: 30000,
  connectionTimeoutMillis: 10000
});

pool.on("error", (error) => {
  console.error("Неожиданная ошибка пула PostgreSQL:", error.message);
});

module.exports = pool;
