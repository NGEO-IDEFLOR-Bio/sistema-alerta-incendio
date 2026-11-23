import { expect, test } from "@playwright/test";
import {
  HORA_FIXA,
  esperarFontes,
  prepararHud,
  temaDoProjeto,
  verificarRede,
} from "./support/rede.js";

/**
 * Baselines visuais (8 no total, versionadas em `tests/e2e/__screenshots__/`):
 *
 *   desktop-escuro/hud-carregado      desktop-claro/hud-carregado
 *   mobile-escuro/hud-carregado       desktop-escuro/hud-offline
 *   desktop-escuro/nota-topo          desktop-claro/nota-topo
 *   desktop-escuro/nota-figura-5      desktop-escuro/nota-figura-6
 *
 * O `#map` é mascarado (WebGL/tiles) e todo texto com hora relativa também.
 * `maxDiffPixelRatio` fica em 0,01 no playwright.config.js.
 */

const corMascara = (tema) => (tema === "light" ? "#f1f5f9" : "#090e1a");

const mascaraHud = (page) => [
  page.locator("#status"),
  page.locator(".badge-recente"),
  page.locator(".estado-texto"),
];

/**
 * No mobile o `#map` ocupa a largura toda e fica **atrás** do painel; mascarar
 * o retângulo do mapa apagaria a fila. Ali o mapa é escondido por CSS (mesmo
 * efeito de determinismo) e o painel continua visível no baseline.
 */
async function prepararCenaHud(page, testInfo, opcoes = {}) {
  const tema = temaDoProjeto(testInfo);
  await prepararHud(page, { ...opcoes, tema });
  const mobile = testInfo.project.name === "mobile-escuro";
  if (mobile) {
    await page.addStyleTag({
      content: ".mapa-wrap #map, .mapa-wrap .mapa-legenda { display: none !important; }",
    });
  }
  return { tema, mask: mobile ? mascaraHud(page) : [page.locator("#map"), ...mascaraHud(page)] };
}

test.afterEach(async ({ page }) => verificarRede(page));

test("HUD com fila carregada", async ({ page }, testInfo) => {
  const { tema, mask } = await prepararCenaHud(page, testInfo);
  await expect(page.locator("#resumo-recorte")).toHaveText("6 alertas · 17 focos no recorte");
  await expect(page.locator("#timeline-info")).toHaveText("168h ativas · 5 focos");
  await expect(page).toHaveScreenshot("hud-carregado.png", {
    mask,
    maskColor: corMascara(tema),
  });
});

test("HUD offline", async ({ page }, testInfo) => {
  test.skip(testInfo.project.name !== "desktop-escuro", "baseline única em 1600×900 escuro");
  const { mask } = await prepararCenaHud(page, testInfo, { falhar: ["alertas"] });
  await expect(page.locator("#lista-alertas")).toContainText("Fila indisponível");
  await expect(page).toHaveScreenshot("hud-offline.png", {
    mask,
    maskColor: corMascara("dark"),
  });
});

test("nota: topo da página", async ({ page }, testInfo) => {
  test.skip(testInfo.project.name === "mobile-escuro", "baseline desktop; TOC móvel é funcional");
  const tema = temaDoProjeto(testInfo);
  await page.clock.setFixedTime(HORA_FIXA);
  await page.addInitScript((valor) => localStorage.setItem("ngeo-tema", valor), tema);
  await page.goto("/docs.html", { waitUntil: "domcontentloaded" });
  await esperarFontes(page);
  await expect(page.locator(".topo-fixo")).toBeVisible();
  await expect(page.locator("h1")).toBeVisible();
  await expect(page).toHaveScreenshot("nota-topo.png");
});

test("nota: figuras 4, 5 e 6", async ({ page }, testInfo) => {
  test.skip(testInfo.project.name !== "desktop-escuro", "baseline única em 1600×900 escuro");
  await page.clock.setFixedTime(HORA_FIXA);
  await page.goto("/docs.html", { waitUntil: "domcontentloaded" });
  await esperarFontes(page);

  const figura4 = page.locator("figure.fig").filter({ hasText: "Da leitura bruta ao alerta" });
  const figura5 = page.locator("figure.fig").filter({ hasText: "Cobertura cartográfica dos planos de manejo" });
  const figura6 = page.locator("figure.fig").filter({ hasText: "FATORES EXPLICATIVOS DE RISCO" });

  await expect(figura4).toHaveScreenshot("nota-figura-4.png");
  await expect(figura5).toHaveScreenshot("nota-figura-5.png");
  await expect(figura6).toHaveScreenshot("nota-figura-6.png");
});
