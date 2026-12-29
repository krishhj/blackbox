import { defineConfig } from "@playwright/test";
export default defineConfig({
  testDir: "../e2e",
  workers: 1,
  timeout: process.env.BASE_URL ? 240000 : 100000,
  use: {
    baseURL: process.env.BASE_URL || "http://127.0.0.1:8000",
    channel: process.env.CHROME_CHANNEL || "chrome",
    actionTimeout: process.env.BASE_URL ? 90000 : 9000,
  },
  expect: { timeout: process.env.BASE_URL ? 30000 : 8500 },
});
