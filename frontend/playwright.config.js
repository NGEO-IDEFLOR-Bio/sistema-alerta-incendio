import { defineConfig } from "@playwright/test";

/**
 * Regressão funcional e visual do HUD e da nota metodológica.
 *
 * - Nenhuma dependência de DB, API real ou rede externa: `tests/e2e/support/rede.js`
 *   serve os fixtures locais em `/api/**` e bloqueia tiles/glyphs externos.
 * - Relógio fixo (20/11/2026 15:00 UTC) para recência, timeline e status.
 * - Chromium apenas; baselines em `tests/e2e/__screenshots__/`.
 */
export default defineConfig({
  testDir: "./tests/e2e",
  outputDir: "test-results",
  snapshotPathTemplate: "{testDir}/__screenshots__/{projectName}-{arg}{ext}",
  fullyParallel: false,
  workers: 1,
  forbidOnly: Boolean(process.env.CI),
  retries: 0,
  timeout: 60_000,
  expect: {
    timeout: 10_000,
    toHaveScreenshot: {
      maxDiffPixelRatio: 0.01,
      animations: "disabled",
      caret: "hide",
    },
  },
  reporter: [
    ["list"],
    ["html", { open: "never", outputFolder: "playwright-report" }],
  ],
  use: {
    baseURL: "http://127.0.0.1:5174",
    locale: "pt-BR",
    timezoneId: "America/Belem",
    reducedMotion: "reduce",
    trace: "retain-on-failure",
    screenshot: "only-on-failure",
  },
  projects: [
    { name: "desktop-escuro", use: { viewport: { width: 1600, height: 900 }, colorScheme: "dark" } },
    { name: "desktop-claro", use: { viewport: { width: 1600, height: 900 }, colorScheme: "light" } },
    { name: "mobile-escuro", use: { viewport: { width: 390, height: 844 }, colorScheme: "dark" } },
  ],
  webServer: {
    command: "npm run dev",
    url: "http://127.0.0.1:5174",
    reuseExistingServer: true,
    timeout: 120_000,
  },
});
