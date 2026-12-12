import { defineConfig } from "@playwright/test";
import { mkdtempSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
export default defineConfig({
  testDir: "e2e",
  workers: 1,
  timeout: 45000,
  use: {
    baseURL: "http://127.0.0.1:8766",
    launchOptions: { executablePath: process.env.CHROMIUM_BIN },
  },
  webServer: {
    command: "python -m uvicorn apps.api.main:app --port 8766",
    cwd: "../..",
    env: { CINEFORGE_HOME: mkdtempSync(join(tmpdir(), "cineforge-")) },
    url: "http://127.0.0.1:8766/api/projects",
    timeout: 60000,
  },
});
