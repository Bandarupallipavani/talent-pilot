import { migrate, pool } from "../db";

await migrate();
await pool.end();
console.log("[migrate] done");
process.exit(0);
