import { loadEnvConfig } from "@next/env";
import { defineConfig, devices } from "@playwright/test";
import path from "node:path";

// Reads apps/web/.env.local into process.env for Clerk's test helpers. Nothing is printed.
loadEnvConfig(process.cwd());

const WEB_PORT = 3100;
const API_PORT = 8100;
const apiDir = path.resolve(__dirname, "../api");
const python =
  process.platform === "win32"
    ? path.join(apiDir, ".venv", "Scripts", "python.exe")
    : path.join(apiDir, ".venv", "bin", "python");

// The API under test uses a throwaway SQLite file, never the Neon or Docker database.
// Real environment variables beat the .env files, so this cannot leak to another database.
const sqlite = "sqlite:///e2e-test.db";
const apiEnv = {
  DATABASE_URL: sqlite,
  DATABASE_URL_UNPOOLED: sqlite,
  FRONTEND_URL: `http://localhost:${WEB_PORT}`,
  RATE_LIMIT_ENABLED: "true",
};

export default defineConfig({
  testDir: "./e2e",
  // One browser, so names carry only the operating system: overview-360-linux.png.
  snapshotPathTemplate: "{testDir}/{testFilePath}-snapshots/{arg}-{platform}{ext}",
  globalSetup: "./e2e/global-setup.ts",
  fullyParallel: false,
  workers: 1,
  retries: 0,
  reporter: [["list"]],
  use: {
    baseURL: `http://localhost:${WEB_PORT}`,
    trace: "retain-on-failure",
  },
  projects: [{ name: "chromium", use: { ...devices["Desktop Chrome"] } }],
  webServer: [
    {
      // Start from an empty database every run: delete the file, migrate, then serve.
      command: `"${python}" -c "import os; os.path.exists('e2e-test.db') and os.remove('e2e-test.db')" && "${python}" -m alembic upgrade head && "${python}" -m app.seed && "${python}" -m uvicorn app.main:app --port ${API_PORT}`,
      cwd: apiDir,
      env: apiEnv,
      url: `http://localhost:${API_PORT}/health`,
      reuseExistingServer: false,
      timeout: 120_000,
    },
    {
      command: `npm run dev -- -p ${WEB_PORT}`,
      env: { NEXT_PUBLIC_API_URL: `http://localhost:${API_PORT}`, NEXT_DIST_DIR: ".next-e2e" },
      url: `http://localhost:${WEB_PORT}/sign-in`,
      reuseExistingServer: false,
      timeout: 180_000,
    },
  ],
});
