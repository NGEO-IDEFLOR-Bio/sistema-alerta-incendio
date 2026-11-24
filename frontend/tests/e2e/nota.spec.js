import { expect, test } from "@playwright/test";
import { HORA_FIXA } from "./support/rede.js";

/**
 * Nota metodológica (`/docs.html`): não depende da API nem de rede externa.
 * O índice, as figuras e o layout de impressão são o contrato congelado.
 */

test.beforeEach(async ({ page }) => {
  await page.clock.setFixedTime(HORA_FIXA);
  await page.goto("/docs.html", { waitUntil: "domcontentloaded" });
  await page.evaluate(async () => {
    await document.fonts.ready;
    return true;
  });
});

const figura5 = (page) =>
  page.locator("figure.fig").filter({ hasText: "Cobertura cartográfica dos planos de manejo" });

const figura6 = (page) =>
  page.locator("figure.fig").filter({ hasText: "FATORES EXPLICATIVOS DE RISCO" });

test("índice fixo com link ativo acompanhando o scroll", async ({ page }, testInfo) => {
  test.skip(testInfo.project.name === "mobile-escuro", "sidebar só existe no desktop");

  const sidebar = page.locator(".sidebar");
  await expect(sidebar).toBeVisible();
  expect(["fixed", "sticky"]).toContain(
    await sidebar.evaluate((el) => getComputedStyle(el).position),
  );
  await expect(page.locator(".sidebar-link")).toHaveCount(9);
  await page.evaluate(() => window.dispatchEvent(new Event("scroll")));
  await expect(page.locator('.sidebar-link[href="#sec-1"]')).toHaveClass(/ativo/);

  await page.evaluate(() => {
    document.querySelector("#sec-5").scrollIntoView();
    window.dispatchEvent(new Event("scroll"));
  });
  await expect(page.locator('.sidebar-link[href="#sec-5"]')).toHaveClass(/ativo/);
  await expect(page.locator('.sidebar-link[href="#sec-1"]')).not.toHaveClass(/ativo/);

  await page.evaluate(() => {
    document.querySelector("#sec-9").scrollIntoView();
    window.dispatchEvent(new Event("scroll"));
  });
  await expect(page.locator('.sidebar-link[href="#sec-9"]')).toHaveClass(/ativo/);
});

test("TOC móvel abre e fecha", async ({ page }, testInfo) => {
  test.skip(testInfo.project.name !== "mobile-escuro", "TOC móvel é o recorte de 390 px");

  const toc = page.locator(".toc-mobile");
  await expect(toc).toBeVisible();
  await expect(toc).not.toHaveAttribute("open", "");
  await expect(toc.locator('a[href="#sec-7"]')).toBeHidden();

  await toc.locator("summary").click();
  await expect(toc).toHaveAttribute("open", "");
  await expect(toc.locator('a[href="#sec-7"]')).toBeVisible();

  await toc.locator("summary").click();
  await expect(toc).not.toHaveAttribute("open", "");
  await expect(toc.locator('a[href="#sec-7"]')).toBeHidden();
});

test("figura 5 em HTML preserva os valores de cobertura", async ({ page }) => {
  const fig = figura5(page);
  await expect(fig).toHaveCount(1);
  await expect(fig.locator(".cobertura")).toBeVisible();
  await expect(fig.locator("svg")).toHaveCount(0);
  await expect(fig.locator('[role="img"]')).toHaveCount(2);
  await expect(fig).toContainText("29");
  await expect(fig).toContainText("69%");
  await expect(fig).toContainText("31%");
  await expect(fig).toContainText("252");
  await expect(fig).toContainText("96,4%");
  await expect(fig).toContainText("3,6%");
  await expect(fig).toContainText("243");
  await expect(fig).toContainText("9 zonas");
});

test("figura 6 em HTML preserva valores e explicações do TreeSHAP", async ({ page }) => {
  const fig = figura6(page);
  await expect(fig).toHaveCount(1);
  await expect(fig.locator(".shap-topo")).toBeVisible();
  await expect(fig.locator(".shap-linha")).toHaveCount(11);
  for (const valor of [
    "+1.047",
    "+0.543",
    "+0.534",
    "+0.512",
    "+0.418",
    "+0.373",
    "+0.103",
    "-0.041",
    "+0.031",
    "+0.021",
    "-0.002",
  ]) {
    await expect(fig).toContainText(valor);
  }
  await expect(fig).toContainText("Modelo Frente A v2");
  await expect(fig).toContainText("retrato de 31/08/2026");
  await expect(fig.locator(".shap-barra.shap-neg")).toHaveCount(2);
});

test("figuras 1-4 mantêm aria-label descritivo no SVG", async ({ page }) => {
  for (const numero of [1, 2, 3, 4]) {
    const regiao = page.locator(`.fig-rolagem[aria-label^="Figura ${numero}"]`);
    await expect(regiao).toHaveCount(1);
    const svg = regiao.locator('svg[role="img"]');
    const rotulo = await svg.getAttribute("aria-label");
    expect(rotulo, `aria-label da figura ${numero}`).toBeTruthy();
    expect(rotulo.length).toBeGreaterThan(40);
  }
});

test("simbologia separa leitura, evento e alerta com os mesmos glifos do HUD", async ({ page }) => {
  await expect(page.locator("h2#sec-6")).toContainText("Simbologia");

  const niveis = page.locator("h2#sec-6 ~ table").first();
  for (const termo of ["Leitura / foco", "Grupo", "Evento", "Alerta", "Entrega", "Sinal isolado"]) {
    await expect(niveis).toContainText(termo);
  }

  const glifos = { critica: "◆", alta: "▲", media: "◈", baixa: "◇" };
  for (const [nome, glifo] of Object.entries(glifos)) {
    await expect(page.locator(`.simbolo-${nome}`)).toHaveText(glifo);
  }
  await expect(page.locator(".anel-simbolo")).toBeVisible();
  await expect(page.locator(".circulo-simbolo")).toBeVisible();
  await expect(page.locator(".etiqueta-simbolo").first()).toHaveText("recente");
  await expect(page.locator("main#conteudo")).toContainText("possivel_falso_positivo");
});

test("fontes declaram o papel de cada provedor", async ({ page }) => {
  await expect(page.locator("h2#sec-3")).toContainText("Fontes Orbitais");
  await expect(page.getByRole("heading", { name: "3.1 Papel de cada fonte no sistema" })).toBeVisible();

  const tabela = page.locator("h2#sec-3 ~ table").first();
  for (const fonte of ["FIRMS VIIRS", "FIRMS MODIS", "GOES-16 ABI", "INPE Queimadas"]) {
    await expect(tabela).toContainText(fonte);
  }
  await expect(tabela).toContainText("Detecção primária");
  await expect(tabela).toContainText("Confirmação de persistência");
  await expect(tabela).toContainText("Recência");
  await expect(tabela).toContainText("Salvaguarda independente");
  await expect(page.locator("main#conteudo")).toContainText("não é 100% independente");
});

test("impressão: chrome oculto, conteúdo visível e figuras inteiras", async ({ page }, testInfo) => {
  await page.emulateMedia({ media: "print" });

  for (const seletor of [".topo-fixo", ".sidebar", ".toc-mobile", ".topo-botoes .btn"]) {
    await expect(page.locator(seletor).first()).toBeHidden();
  }

  await expect(page.locator("#conteudo")).toBeVisible();
  await expect(page.locator("body")).toHaveCSS("background-color", "rgb(255, 255, 255)");
  await expect(page.locator("#sec-7")).toBeVisible();
  await expect(figura6(page)).toBeVisible();

  const estilos = await page.locator("figure.fig").evaluateAll((figuras) =>
    figuras.map((fig) => ({
      breakInside: getComputedStyle(fig).breakInside,
      display: getComputedStyle(fig).display,
    })),
  );
  expect(estilos.length).toBeGreaterThanOrEqual(5);
  for (const estilo of estilos) {
    expect(estilo.display).not.toBe("none");
    expect(estilo.breakInside).toBe("avoid");
  }

  const rolagem = await page.locator(".fig-rolagem").first().evaluate((el) => getComputedStyle(el).overflowX);
  expect(rolagem).toBe("visible");

  await testInfo.attach("nota-impressao.png", {
    body: await page.screenshot(),
    contentType: "image/png",
  });
});
