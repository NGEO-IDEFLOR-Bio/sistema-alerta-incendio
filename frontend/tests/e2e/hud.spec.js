import { expect, test } from "@playwright/test";
import fs from "node:fs";
import {
  esperarFila,
  mapaContagens,
  prepararHud,
  temaDoProjeto,
  verificarRede,
} from "./support/rede.js";

/**
 * Fixture fixa: 6 alertas, 17 focos, 5 focos brutos, 3 gerências.
 *
 * a1 GRCN-I CRITICA dentro   4 focos  VIIRS+INPE   0,5 h
 * a6 GRCN-I CRITICA dentro   5 focos  VIIRS+MODIS  1 h
 * a5 GRA    ALTA    avanço   2 focos  INPE         2 h
 * a2 GRCN-I ALTA    entorno  2 focos  MODIS        5 h
 * a3 GRB    MEDIA   dentro   1 foco   GOES        21 h  (sinal isolado)
 * a4 GRB    BAIXA   entorno  3 focos  VIIRS       48 h
 *
 * Facetas padrão: gerência GRCN-I 3 / GRB 2 / GRA 1;
 * severidade crítica 2 / alta 2 / média 1 / baixa 1;
 * abrangência dentro 3 / entorno 2; fonte VIIRS 3 / MODIS 2 / INPE 2 / GOES 1;
 * município (join espacial IBGE, #63) Alenquer 1 / Oriximiná 1 / Curuçá 1 /
 * Faro 1 / Belém 2.
 */

const chip = (page, dimensao, valor) =>
  page.locator(`#f-${dimensao} .chip[data-valor="${valor}"]`);

async function contagem(page, dimensao, valor) {
  return (await chip(page, dimensao, valor).locator("[data-contagem]").textContent()).trim();
}

const opcaoGerencia = (page, valor) =>
  page.locator(`#f-gerencia-lista .filtro-opcao[data-valor="${valor}"]`);

test.afterEach(async ({ page }) => verificarRede(page));

test("fila carregada: total, resumo, chips e recência", async ({ page }, testInfo) => {
  await prepararHud(page, { tema: temaDoProjeto(testInfo) });

  await esperarFila(page, { alertas: 6, focos: 17 });
  await expect(page.locator("#resumo-recorte")).toHaveText("6 alertas · 17 focos no recorte");
  await expect(page.locator("#status-texto")).toContainText("ok · 6 alertas · 17 focos");
  await expect(page.locator(".badge-recente")).toHaveCount(3);
  await expect(page.locator("#timeline-info")).toHaveText("168h ativas · 5 focos");

  expect(await contagem(page, "severidade", "")).toBe("6");
  expect(await contagem(page, "severidade", "baixa")).toBe("1");
  expect(await contagem(page, "severidade", "media")).toBe("1");
  expect(await contagem(page, "severidade", "alta")).toBe("2");
  expect(await contagem(page, "severidade", "critica")).toBe("2");

  expect(await contagem(page, "tipo", "")).toBe("6");
  expect(await contagem(page, "tipo", "FOCO_EM_UC")).toBe("3");
  expect(await contagem(page, "tipo", "FOCO_PROXIMO_UC")).toBe("2");

  expect(await contagem(page, "fonte", "")).toBe("6");
  expect(await contagem(page, "fonte", "FIRMS_VIIRS")).toBe("3");
  expect(await contagem(page, "fonte", "FIRMS_MODIS")).toBe("2");
  expect(await contagem(page, "fonte", "INPE_QUEIMADAS")).toBe("2");
  expect(await contagem(page, "fonte", "GOES_ABI")).toBe("1");

  await expect(page.locator("#f-gerencia-contagem")).toHaveText("6");
  await expect(chip(page, "ordem", "recentes")).toHaveAttribute("aria-checked", "true");

  await expect.poll(() => mapaContagens(page)).toEqual({ alertas: 6, focos: 5 });
});

test("filtro de severidade atualiza lista, mapa, timeline e facetas", async ({ page }, testInfo) => {
  await prepararHud(page, { tema: temaDoProjeto(testInfo) });

  await chip(page, "severidade", "critica").click();
  await esperarFila(page, { alertas: 2, focos: 9 });
  await expect(chip(page, "severidade", "critica")).toHaveAttribute("aria-checked", "true");
  await expect.poll(() => mapaContagens(page)).toEqual({ alertas: 2, focos: 5 });

  // A timeline respeita fonte, gerência e janela  -  não severidade (comportamento atual).
  await expect(page.locator("#timeline-info")).toHaveText("168h ativas · 5 focos");

  // A dimensão ativa não encolhe a própria contagem.
  expect(await contagem(page, "severidade", "")).toBe("6");
  expect(await contagem(page, "severidade", "critica")).toBe("2");
  expect(await contagem(page, "tipo", "FOCO_EM_UC")).toBe("2");
  expect(await contagem(page, "tipo", "FOCO_PROXIMO_UC")).toBe("0");
  expect(await contagem(page, "fonte", "FIRMS_VIIRS")).toBe("2");
  expect(await contagem(page, "fonte", "FIRMS_MODIS")).toBe("1");
  expect(await contagem(page, "fonte", "INPE_QUEIMADAS")).toBe("1");
  expect(await contagem(page, "fonte", "GOES_ABI")).toBe("0");
  await expect(page.locator("#f-gerencia-contagem")).toHaveText("2");

  await page.locator("#f-gerencia-btn").click();
  await expect(opcaoGerencia(page, "GRCN-I").locator(".filtro-opcao-contagem")).toHaveText("2");
  await expect(opcaoGerencia(page, "GRB").locator(".filtro-opcao-contagem")).toHaveText("0");
  await expect(opcaoGerencia(page, "GRA").locator(".filtro-opcao-contagem")).toHaveText("0");
});

test("filtro de abrangência muda fila e mapa", async ({ page }, testInfo) => {
  await prepararHud(page, { tema: temaDoProjeto(testInfo) });

  await chip(page, "tipo", "FOCO_PROXIMO_UC").click();
  await esperarFila(page, { alertas: 2, focos: 5 });
  await expect(chip(page, "tipo", "FOCO_PROXIMO_UC")).toHaveAttribute("aria-checked", "true");
  await expect.poll(() => mapaContagens(page)).toEqual({ alertas: 2, focos: 5 });

  expect(await contagem(page, "severidade", "critica")).toBe("0");
  expect(await contagem(page, "severidade", "alta")).toBe("1");
  expect(await contagem(page, "severidade", "media")).toBe("0");
  expect(await contagem(page, "severidade", "baixa")).toBe("1");
});

test("filtro de fonte muda fila, mapa e timeline", async ({ page }, testInfo) => {
  await prepararHud(page, { tema: temaDoProjeto(testInfo) });

  await chip(page, "fonte", "FIRMS_VIIRS").click();
  await esperarFila(page, { alertas: 3, focos: 12 });
  await expect(chip(page, "fonte", "FIRMS_VIIRS")).toHaveAttribute("aria-checked", "true");
  await expect.poll(() => mapaContagens(page)).toEqual({ alertas: 3, focos: 2 });
  await expect(page.locator("#timeline-info")).toHaveText("168h ativas · 2 focos");

  expect(await contagem(page, "fonte", "")).toBe("6");
  expect(await contagem(page, "severidade", "critica")).toBe("2");
});

test("ordem por severidade reordena a fila", async ({ page }, testInfo) => {
  await prepararHud(page, { tema: temaDoProjeto(testInfo) });

  await expect(page.locator(".alerta-item").first()).toHaveAttribute("data-alerta-id", "a1");
  await chip(page, "ordem", "severidade").click();

  const itens = page.locator(".alerta-item");
  await expect(itens.first()).toHaveAttribute("data-alerta-id", "a6");
  await expect(itens.nth(1)).toHaveAttribute("data-alerta-id", "a1");
  await expect(itens.last()).toHaveAttribute("data-alerta-id", "a4");
  await expect(chip(page, "ordem", "severidade")).toHaveAttribute("aria-checked", "true");
  await expect(chip(page, "ordem", "severidade").locator("[data-contagem]")).toHaveCount(0);
});

test("gerência em listbox aplica recorte e volta para todas", async ({ page }, testInfo) => {
  await prepararHud(page, { tema: temaDoProjeto(testInfo) });

  await page.locator("#f-gerencia-btn").click();
  await opcaoGerencia(page, "GRCN-I").click();
  await expect(page.locator("#f-gerencia-popover")).toBeHidden();
  await expect(page.locator("#f-gerencia-valor")).toHaveText("GRCN-I");
  await esperarFila(page, { alertas: 3, focos: 11 });
  // O mapa de alertas respeita a gerência; o de focos só fonte e janela (comportamento atual).
  await expect.poll(() => mapaContagens(page)).toEqual({ alertas: 3, focos: 5 });
  await expect(page.locator("#timeline-info")).toHaveText("168h ativas · 3 focos");

  expect(await contagem(page, "severidade", "critica")).toBe("2");
  expect(await contagem(page, "severidade", "alta")).toBe("1");
  expect(await contagem(page, "severidade", "media")).toBe("0");
  expect(await contagem(page, "tipo", "FOCO_EM_UC")).toBe("2");
  expect(await contagem(page, "fonte", "FIRMS_VIIRS")).toBe("2");

  await page.locator("#f-gerencia-btn").click();
  await opcaoGerencia(page, "").click();
  await expect(page.locator("#f-gerencia-valor")).toHaveText("todas");
  await esperarFila(page, { alertas: 6, focos: 17 });
});

test("sonda por coordenada: painel de proximidade e marcação no mapa", async ({ page }, testInfo) => {
  await prepararHud(page, { tema: temaDoProjeto(testInfo) });
  await esperarFila(page, { alertas: 6, focos: 17 });

  const busca = page.locator("#busca-uc");
  await busca.fill("-1.017863, -55.362177");
  // "lat, lon" não abre sugestão de UC.
  await expect(page.locator("#busca-uc-sugestoes")).toBeHidden();
  await busca.press("Enter");

  await expect(page.locator("#sonda-coordenada")).toContainText("-1.017863, -55.362177");
  await expect(page.locator("#detalhe-uc")).toContainText("Onde caiu");
  await expect(page.locator("#detalhe-uc")).toContainText("Belém");
  await expect(page.locator("#detalhe-uc")).toContainText("Área de Proteção Ambiental do Combu");
  // Zona verbatim (D-009), com o texto como o plano escreveu.
  await expect(page.locator("#detalhe-uc")).toContainText("Zona de Amortecimento APA Combu");

  // Focos próximos com distância e incerteza do pixel declaradas (D-010).
  await expect(page.locator("#detalhe-uc")).toContainText("280 m · ±375 m");
  await expect(page.locator("#detalhe-uc")).toContainText("1.4 km · ±750 m");

  // Exportação dos focos da sonda: txt/geojson/kml com os 2 focos do fixture.
  const baixarSonda = (fmt) =>
    Promise.all([page.waitForEvent("download"), page.locator(`#sonda-export-${fmt}`).click()]).then(
      ([download]) => download,
    );

  const txtSonda = await baixarSonda("txt");
  expect(txtSonda.suggestedFilename()).toBe("focos_proximos_-1.017863_-55.362177.txt");
  const textoSonda = await fs.promises.readFile(await txtSonda.path(), "utf8");
  expect(textoSonda).toContain("FOCOS PROXIMOS DA COORDENADA");
  expect(textoSonda.match(/FOCO \(SONDA\)/g)).toHaveLength(2);
  expect(textoSonda).toContain("±375 m");

  const geoSonda = await baixarSonda("geojson");
  expect(geoSonda.suggestedFilename()).toBe("focos_proximos_-1.017863_-55.362177.geojson");
  const fcSonda = JSON.parse(await fs.promises.readFile(await geoSonda.path(), "utf8"));
  expect(fcSonda.features).toHaveLength(2);
  expect(fcSonda.features[0].properties.raio_pixel_m).toBe(375.0);

  const kmlSonda = await baixarSonda("kml");
  expect(kmlSonda.suggestedFilename()).toBe("focos_proximos_-1.017863_-55.362177.kml");
  const docSonda = await fs.promises.readFile(await kmlSonda.path(), "utf8");
  expect(docSonda.match(/<Placemark>/g)).toHaveLength(2);
  expect(docSonda).toContain("FIRMS_VIIRS");

  // Alerta próximo clicável: abre a ficha do alerta.
  const alerta = page.locator('.sonda-alerta[data-alerta-id="a3"]');
  await expect(alerta).toContainText("Combu");
  await alerta.click();
  await expect(page.locator("#detalhe-uc")).toContainText("Entregas registradas");

  // Sonda ficará marcada no mapa para a próxima leitura.
  await expect.poll(() => mapaContagens(page)).toEqual({ alertas: 6, focos: 5 });
});

test("busca por coordenada inválida não chama a API", async ({ page }, testInfo) => {
  await prepararHud(page, { tema: temaDoProjeto(testInfo) });
  await esperarFila(page, { alertas: 6, focos: 17 });

  const busca = page.locator("#busca-uc");
  await busca.fill("ponta de pedras");
  await busca.press("Enter");

  const chamadas = page.__rede.apiNaoMapeadas ?? [];
  expect(chamadas).toHaveLength(0);
});

test("exportação em lote segue o recorte: filtra município e baixa txt/geojson/kml", async ({ page }, testInfo) => {
  await prepararHud(page, { tema: temaDoProjeto(testInfo) });
  await esperarFila(page, { alertas: 6, focos: 17 });
  await expect(page.locator("#btn-lote-txt")).toBeEnabled();

  await page.locator("#f-municipio-btn").click();
  await page.locator("#f-municipio-busca").fill("belé");
  await page.locator('#f-municipio-lista .filtro-opcao[data-valor="Belém"]').click();
  await esperarFila(page, { alertas: 2, focos: 4 });

  const baixar = (fmt) =>
    Promise.all([page.waitForEvent("download"), page.locator(`#btn-lote-${fmt}`).click()]).then(
      ([download]) => download,
    );

  const txt = await baixar("txt");
  expect(txt.suggestedFilename()).toBe("alertas_belem.txt");
  const fichas = await fs.promises.readFile(await txt.path(), "utf8");
  expect(fichas.match(/FICHA DE ALERTA/g)).toHaveLength(2);
  expect(fichas).toContain("----------------------------");
  // Área queimada no lote, com a origem declarada (a3 avaliado, a4 sem avaliação).
  expect(fichas).toContain("AREA QUEIMADA (dNBR): 45 ha · pred. baixa (max 0.72)");
  expect(fichas).toContain("ORIGEM dNBR: GEE (Sentinel-2 MSI Harmonized)");
  expect(fichas.match(/sem avaliacao/g)).toHaveLength(1);

  const geojson = await baixar("geojson");
  expect(geojson.suggestedFilename()).toBe("alertas_belem.geojson");
  const fc = JSON.parse(await fs.promises.readFile(await geojson.path(), "utf8"));
  expect(fc.type).toBe("FeatureCollection");
  expect(fc.features).toHaveLength(2);
  expect(fc.features[0].properties.dnbr?.total_queimado_ha).toBe(45);

  const kml = await baixar("kml");
  expect(kml.suggestedFilename()).toBe("alertas_belem.kml");
  const doc = await fs.promises.readFile(await kml.path(), "utf8");
  expect(doc.match(/<Placemark>/g)).toHaveLength(2);
  expect(doc).toContain("Área queimada dNBR: 45 ha");
  expect(doc).toContain("Área queimada dNBR: sem avaliação");
});

test("lote desabilitado sem dados e com recorte vazio, habilita ao zerar", async ({ page }, testInfo) => {
  await prepararHud(page, { tema: temaDoProjeto(testInfo), falhar: ["alertas"] });
  await expect(page.locator("#btn-lote-txt")).toBeDisabled();
  await expect(page.locator("#btn-lote-geojson")).toBeDisabled();
  await expect(page.locator("#btn-lote-kml")).toBeDisabled();

  await prepararHud(page, { tema: temaDoProjeto(testInfo) });
  await esperarFila(page, { alertas: 6, focos: 17 });
  await expect(page.locator("#btn-lote-txt")).toBeEnabled();

  await chip(page, "severidade", "alta").click();
  await chip(page, "tipo", "FOCO_PROXIMO_UC").click();
  await page.locator("#f-gerencia-btn").click();
  await opcaoGerencia(page, "GRB").click();
  await esperarFila(page, { alertas: 0, focos: 0 });
  await expect(page.locator("#btn-lote-txt")).toBeDisabled();

  await page.locator("#btn-zerar-filtros").click();
  await esperarFila(page, { alertas: 6, focos: 17 });
  await expect(page.locator("#btn-lote-txt")).toBeEnabled();
});

test("município em listbox com busca aplica recorte e volta para todos", async ({ page }, testInfo) => {
  await prepararHud(page, { tema: temaDoProjeto(testInfo) });

  await expect(page.locator("#f-municipio-contagem")).toHaveText("6");

  // Abrir o popover coloca o foco na busca; digitar filtra as opções.
  await page.locator("#f-municipio-btn").click();
  await expect(page.locator("#f-municipio-popover")).toBeVisible();
  await expect(page.locator("#f-municipio-busca")).toBeFocused();

  await page.locator("#f-municipio-busca").fill("belé");
  const opcaoBelem = page.locator('#f-municipio-lista .filtro-opcao[data-valor="Belém"]');
  await expect(opcaoBelem).toHaveCount(1);
  await expect(opcaoBelem.locator(".filtro-opcao-contagem")).toHaveText("2");

  await opcaoBelem.click();
  await expect(page.locator("#f-municipio-popover")).toBeHidden();
  await expect(page.locator("#f-municipio-valor")).toHaveText("Belém");
  await esperarFila(page, { alertas: 2, focos: 4 });
  await expect(page.locator("#resumo-recorte")).toHaveText("2 alertas · 4 focos no recorte");
  // O mapa de alertas respeita o município; o de focos só fonte e janela
  // (comportamento atual, como na gerência).
  await expect.poll(() => mapaContagens(page)).toEqual({ alertas: 2, focos: 5 });

  // Com o município ativo, a busca sem resultado desenha o estado vazio.
  await page.locator("#f-municipio-btn").click();
  await page.locator("#f-municipio-busca").fill("zaragoza");
  await expect(page.locator("#f-municipio-lista .filtro-vazio")).toHaveText(
    "nenhum município no recorte",
  );

  await page.locator("#f-municipio-busca").fill("");
  await page.locator('#f-municipio-lista .filtro-opcao[data-valor=""]').click();
  await expect(page.locator("#f-municipio-valor")).toHaveText("todos");
  await esperarFila(page, { alertas: 6, focos: 17 });
});

test("scrubber de horas recalcula fila, facetas e timeline", async ({ page }, testInfo) => {
  await prepararHud(page, { tema: temaDoProjeto(testInfo) });

  await page.locator("#tempo").evaluate((el) => {
    el.value = "24";
    el.dispatchEvent(new Event("input", { bubbles: true }));
  });

  await expect(page.locator("#janela")).toHaveText("24h");
  await esperarFila(page, { alertas: 5, focos: 14 });
  await expect(page.locator("#timeline-info")).toHaveText("24h ativas · 3 focos");

  expect(await contagem(page, "severidade", "baixa")).toBe("0");
  expect(await contagem(page, "severidade", "critica")).toBe("2");
  expect(await contagem(page, "severidade", "alta")).toBe("2");
  expect(await contagem(page, "severidade", "media")).toBe("1");

  await page.locator("#f-gerencia-btn").click();
  await expect(opcaoGerencia(page, "GRCN-I").locator(".filtro-opcao-contagem")).toHaveText("3");
  await expect(opcaoGerencia(page, "GRB").locator(".filtro-opcao-contagem")).toHaveText("1");
  await expect(opcaoGerencia(page, "GRA").locator(".filtro-opcao-contagem")).toHaveText("1");
});

test("zerar devolve o recorte completo e o estado padrão", async ({ page }, testInfo) => {
  await prepararHud(page, { tema: temaDoProjeto(testInfo) });

  await chip(page, "severidade", "alta").click();
  await chip(page, "tipo", "FOCO_PROXIMO_UC").click();
  await page.locator("#f-gerencia-btn").click();
  await opcaoGerencia(page, "GRB").click();
  await esperarFila(page, { alertas: 0, focos: 0 });

  await page.locator("#btn-zerar-filtros").click();
  await esperarFila(page, { alertas: 6, focos: 17 });
  await expect(page.locator(".alerta-item").first()).toHaveAttribute("data-alerta-id", "a1");
  await expect(chip(page, "severidade", "")).toHaveAttribute("aria-checked", "true");
  await expect(chip(page, "tipo", "")).toHaveAttribute("aria-checked", "true");
  await expect(chip(page, "fonte", "")).toHaveAttribute("aria-checked", "true");
  await expect(chip(page, "ordem", "recentes")).toHaveAttribute("aria-checked", "true");
  await expect(page.locator("#f-gerencia-valor")).toHaveText("todas");
  await expect(page.locator("#janela")).toHaveText("168h");
});

test("estado vazio mostra 0 real, não contagem indisponível", async ({ page }, testInfo) => {
  await prepararHud(page, {
    tema: temaDoProjeto(testInfo),
    substituir: { alertas: "alertas-vazio.json" },
  });

  await esperarFila(page, { alertas: 0, focos: 0 });
  await expect(page.locator(".estado-titulo")).toHaveText("Sem alertas no recorte");
  await expect(page.locator("#resumo-recorte")).toHaveText("0 alertas · 0 focos no recorte");
  expect(await contagem(page, "severidade", "")).toBe("0");
  expect(await contagem(page, "fonte", "")).toBe("0");
  await expect(page.locator("#f-gerencia-contagem")).toHaveText("0");
  await expect.poll(() => mapaContagens(page)).toEqual({ alertas: 0, focos: 5 });
});

test("offline: fila indisponível, grupos desabilitados e contagens em travessão", async ({
  page,
}, testInfo) => {
  await prepararHud(page, { tema: temaDoProjeto(testInfo), falhar: ["alertas"] });

  await expect(page.locator("#lista-alertas")).toContainText("Fila indisponível");
  await expect(page.locator("#btn-recarregar")).toBeVisible();
  await expect(page.locator("#contagem-alertas")).toHaveText("—");
  await expect(page.locator("#resumo-recorte")).toHaveText("— alertas · — focos no recorte");
  await expect(page.locator("#f-gerencia-contagem")).toHaveText("—");
  await expect(page.locator("#f-gerencia-btn")).toBeDisabled();

  for (const dimensao of ["severidade", "tipo", "fonte"]) {
    await expect(page.locator(`#f-${dimensao} [data-contagem]`).first()).toHaveText("—");
    await expect(chip(page, dimensao, "")).toBeDisabled();
  }
  // Ordem não depende de dados e segue utilizável.
  await expect(chip(page, "ordem", "recentes")).toBeEnabled();
  await expect(page.locator("#timeline-info")).toHaveText("168h ativas · 5 focos");
});

test("teclado dos chips: Tab, setas, Home/End, Espaço e Enter", async ({ page }, testInfo) => {
  await prepararHud(page, { tema: temaDoProjeto(testInfo) });

  await page.locator("#btn-zerar-filtros").focus();
  await page.keyboard.press("Tab");
  await expect(chip(page, "severidade", "")).toBeFocused();

  await page.keyboard.press("ArrowRight");
  await expect(chip(page, "severidade", "baixa")).toBeFocused();
  await expect(chip(page, "severidade", "baixa")).toHaveAttribute("aria-checked", "true");
  await esperarFila(page, { alertas: 1, focos: 3 });

  await page.keyboard.press("End");
  await expect(chip(page, "severidade", "critica")).toBeFocused();
  await expect(chip(page, "severidade", "critica")).toHaveAttribute("aria-checked", "true");
  await esperarFila(page, { alertas: 2, focos: 9 });

  await page.keyboard.press("Home");
  await expect(chip(page, "severidade", "")).toBeFocused();
  await esperarFila(page, { alertas: 6, focos: 17 });

  await page.keyboard.press("ArrowLeft");
  await expect(chip(page, "severidade", "critica")).toBeFocused();
  await page.keyboard.press("Space");
  await expect(chip(page, "severidade", "critica")).toHaveAttribute("aria-checked", "true");
  await esperarFila(page, { alertas: 2, focos: 9 });

  await page.keyboard.press("Home");
  await page.keyboard.press("ArrowDown");
  await expect(chip(page, "severidade", "baixa")).toBeFocused();
  await page.keyboard.press("Enter");
  await esperarFila(page, { alertas: 1, focos: 3 });
});

test("teclado do listbox de gerência: setas, Home/End, Enter e Esc", async ({ page }, testInfo) => {
  await prepararHud(page, { tema: temaDoProjeto(testInfo) });

  const botao = page.locator("#f-gerencia-btn");
  const popover = page.locator("#f-gerencia-popover");
  await botao.focus();
  await page.keyboard.press("Enter");
  await expect(popover).toBeVisible();
  await expect(opcaoGerencia(page, "")).toBeFocused();

  await page.keyboard.press("ArrowDown");
  await expect(opcaoGerencia(page, "GRA")).toBeFocused();
  await page.keyboard.press("End");
  await expect(opcaoGerencia(page, "GRCN-I")).toBeFocused();
  await page.keyboard.press("Home");
  await expect(opcaoGerencia(page, "")).toBeFocused();

  await page.keyboard.press("End");
  await page.keyboard.press("Enter");
  await expect(popover).toBeHidden();
  await expect(botao).toBeFocused();
  await expect(page.locator("#f-gerencia-valor")).toHaveText("GRCN-I");
  await esperarFila(page, { alertas: 3, focos: 11 });

  await page.keyboard.press("Enter");
  await expect(popover).toBeVisible();
  await page.keyboard.press("Escape");
  await expect(popover).toBeHidden();
  await expect(botao).toBeFocused();
  await expect(page.locator("#f-gerencia-valor")).toHaveText("GRCN-I");
});

test("tema persiste em localStorage e troca a base do mapa", async ({ page }, testInfo) => {
  test.skip(testInfo.project.name === "mobile-escuro", "tema e base ficam ocultos em ≤ 720 px");
  const tema = temaDoProjeto(testInfo);
  await prepararHud(page, { tema });

  const baseEsperada = (t) => (t === "light" ? "basemap-light" : "basemap-dark");
  await expect(page.locator("html")).toHaveAttribute("data-theme", tema);
  expect(await page.evaluate(() => window.__ngeoTeste.baseVisivel())).toEqual([baseEsperada(tema)]);

  await page.locator("#tema").click();
  const outro = tema === "light" ? "dark" : "light";
  await expect(page.locator("html")).toHaveAttribute("data-theme", outro);
  expect(await page.evaluate(() => localStorage.getItem("ngeo-tema"))).toBe(outro);
  expect(await page.evaluate(() => window.__ngeoTeste.baseVisivel())).toEqual([baseEsperada(outro)]);

  await page.reload({ waitUntil: "domcontentloaded" });
  await page.waitForFunction(() => window.__ngeoTeste?.mapaPronto() === true);
  await expect(page.locator("html")).toHaveAttribute("data-theme", outro);
  expect(await page.evaluate(() => localStorage.getItem("ngeo-tema"))).toBe(outro);

  await page.selectOption("#basemap", "satelite");
  expect(await page.evaluate(() => window.__ngeoTeste.baseVisivel())).toEqual(["basemap-satelite"]);
});

test("risco SHAP mostra a validade vencida do retrato", async ({ page }, testInfo) => {
  await prepararHud(page, { tema: temaDoProjeto(testInfo) });

  await page.locator('.alerta-item[data-alerta-id="a1"]').click();
  const validade = page.locator("#risco-shap-box .risco-validade");
  await expect(validade).toHaveClass(/vencida/);
  await expect(validade).toContainText("Retrato de 31/08/2026");
  await expect(validade).toContainText("validade vencida em 30/09/2026");
});

test("filtros recolhem para expandir a fila de alertas e persistem", async ({ page }, testInfo) => {
  await prepararHud(page, { tema: temaDoProjeto(testInfo) });
  await esperarFila(page, { alertas: 6, focos: 17 });

  const filtros = page.locator("#filtros");
  const lista = page.locator("#lista-alertas");
  const toggle = page.locator("#btn-toggle-filtros");

  await expect(filtros).toBeVisible();
  const antes = await lista.boundingBox();

  await page.locator('#f-severidade button[data-valor="alta"]').click();
  await toggle.click();

  await expect(filtros).toBeHidden();
  await expect(toggle).toHaveAttribute("aria-expanded", "false");
  await expect(toggle).toContainText("filtros (1)");

  const depois = await lista.boundingBox();
  expect(depois.y).toBeLessThan(antes.y);
  expect(depois.height).toBeGreaterThan(antes.height);

  await page.reload({ waitUntil: "domcontentloaded" });
  await esperarFila(page, { alertas: 6, focos: 17 });
  const abrirEsq = page.locator("#abrir-esq");
  if (await abrirEsq.isVisible()) await abrirEsq.click();
  await expect(filtros).toBeHidden();

  await toggle.click();
  await expect(filtros).toBeVisible();
  await expect(toggle).toHaveAttribute("aria-expanded", "true");
});
