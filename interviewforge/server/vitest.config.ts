import { defineConfig } from "vitest/config";
export default defineConfig({ test: { include: ["test/**/*.test.ts"], testTimeout: 30000, env: { JWT_SECRET: "test-secret-test-secret-test-secret", DATA_ENCRYPTION_KEY: "0".repeat(64), AI_PROVIDER: "anthropic", ANTHROPIC_API_KEY: "" } } });
