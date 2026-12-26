import { defineConfig } from "@playwright/test";

const external = process.env.SKILLVERSE_E2E_URL;

export default defineConfig({
  testDir: "./tests/e2e",
  timeout: 60000,
  workers: 1,
  use: {
    baseURL: external || "http://127.0.0.1:3000",
    channel: process.env.SKILLVERSE_BROWSER,
    trace: "retain-on-failure",
  },
  webServer: external ? undefined : {
    command: "pnpm dev --hostname 127.0.0.1",
    url: "http://127.0.0.1:3000",
    reuseExistingServer: !process.env.CI,
    timeout: 120000,
  },
});
