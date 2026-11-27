import "server-only";
import { Pool, type QueryResultRow } from "pg";

// Một pool cho mỗi instance serverless. Trên Vercel nên dùng connection string "-pooler" của Neon.
const globalForPool = globalThis as unknown as { pgPool?: Pool };

function pool(): Pool {
  if (!process.env.DATABASE_URL) {
    throw new Error("Chưa cấu hình DATABASE_URL");
  }
  if (!globalForPool.pgPool) {
    globalForPool.pgPool = new Pool({
      connectionString: process.env.DATABASE_URL,
      max: 3,
      idleTimeoutMillis: 10_000,
      connectionTimeoutMillis: 10_000,
    });
  }
  return globalForPool.pgPool;
}

export async function query<T extends QueryResultRow>(sql: string, params: unknown[] = []): Promise<T[]> {
  const res = await pool().query<T>(sql, params);
  return res.rows;
}
