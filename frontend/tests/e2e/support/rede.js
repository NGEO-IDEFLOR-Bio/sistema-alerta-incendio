import { existsSync, readFileSync } from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { expect } from "@playwright/test";

/**
 * Rede determinística dos testes E2E.
 *
 * - `/api/**` só responde com arquivo de `fixtures/`; rota sem fixture aborta e
 *   deixa o teste falhar no `afterEach` (nada de silêncio).
 * - Tiles de satélite são bloqueados: o mapa recebe um PNG transparente de 1×1.
 *   Nenhum byte sai para ArcGIS, OpenFreeMap ou OpenStreetMap.
 * - `page.clock.setFixedTime` congela `Date` sem parar timers/requestAnimationFrame,
 *   que o MapLibre precisa para carregar.
 */

export const HORA_FIXA = new Date("2026-11-20T15:00:00Z");

const FIXTURES = path.join(path.dirname(fileURLToPath(import.meta.url)), "..", "fixtures");

const PNG_1X1 = Buffer.from(
  "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNk+A8AAQUBAScY42YAAAAASUVORK5CYII=",
  "base64",
);

const ROTAS_API = [
  { chave: "health", re: /^\/api\/health\/?$/, arquivo: () => "health.json" },
  { chave: "frescor", re: /^\/api\/frescor\/?$/, arquivo: () => "frescor.json" },
  { chave: "fontes", re: /^\/api\/fontes\/?$/, arquivo: () => "fontes.json" },
  { chave: "alertas", re: /^\/api\/alertas\/?$/, arquivo: () => "alertas.json" },
  {
    chave: "focos-distribuicao",
    re: /^\/api\/focos\/distribuicao\/?$/,
    arquivo: () => "focos-distribuicao.json",
  },
  { chave: "focos", re: /^\/api\/focos\/?$/, arquivo: () => "focos.json" },
  { chave: "ucs-geojson", re: /^\/api\/ucs\/geojson\/?$/, arquivo: () => "ucs-geojson.json" },
  { chave: "ucs", re: /^\/api\/ucs\/?$/, arquivo: () => "ucs.json" },
  { chave: "estado", re: /^\/api\/estado\/geojson\/?$/, arquivo: () => "estado-geojson.json" },
  { chave: "municipios", re: /^\/api\/municipios\/geojson\/?$/, arquivo: () => "municipios-geojson.json" },
  { chave: "zonas", re: /^\/api\/zonas\/geojson\/?$/, arquivo: () => "zonas-geojson.json" },
  { chave: "cpas-geojson", re: /^\/api\/cpas\/geojson\/?$/, arquivo: () => "cpas-geojson.json" },
  { chave: "cpas", re: /^\/api\/cpas\/?$/, arquivo: () => "cpas.json" },
  {
    chave: "risco",
    re: /^\/api\/risco\/ucs\/(\d+)\/?$/,
    arquivo: (id) => `risco-uc-${id}.json`,
  },
  {
    chave: "propagacao",
    re: /^\/api\/alertas\/[^/]+\/propagacao\/?$/,
    arquivo: () => "propagacao.json",
  },
  {
    chave: "dnbr",
    re: /^\/api\/alertas\/[^/]+\/dnbr\/?$/,
    arquivo: () => "dnbr.json",
  },
  {
    chave: "entregas",
    re: /^\/api\/alertas\/[^/]+\/entregas\/?$/,
    arquivo: () => "entregas.json",
  },
  {
    chave: "proximidade",
    re: /^\/api\/proximidade\/?$/,
    arquivo: () => "proximidade.json",
  },
  {
    chave: "dnbr-resumo",
    re: /^\/api\/dnbr\/resumo\/?$/,
    arquivo: () => "dnbr-resumo.json",
  },
];

const HOSTS_TILES = new Set(["services.arcgisonline.com", "tile.openstreetmap.org"]);
const HOSTS_EXTERNOS_CONHECIDOS = new Set([
  "services.arcgisonline.com",
  "tile.openstreetmap.org",
  "tiles.openfreemap.org",
]);

const ehLocal = (hostname) => hostname === "127.0.0.1" || hostname === "localhost";

export function arquivoDaApi(pathname) {
  for (const rota of ROTAS_API) {
    const casou = pathname.match(rota.re);
    if (casou) return { chave: rota.chave, nome: rota.arquivo(...casou.slice(1)) };
  }
  return null;
}

export async function prepararHud(page, opcoes = {}) {
  const falhar = new Set(opcoes.falhar || []);
  const substituir = opcoes.substituir || {};
  const tema = opcoes.tema ?? "dark";
  const registros = { apiNaoMapeadas: [], externosNaoEsperados: [], tiles: [] };
  page.__rede = registros;

  await page.clock.setFixedTime(HORA_FIXA);
  await page.addInitScript((valor) => {
    if (!localStorage.getItem("ngeo-tema")) localStorage.setItem("ngeo-tema", valor);
  }, tema);

  await page.route("**/*", async (route) => {
    const url = new URL(route.request().url());

    if (ehLocal(url.hostname)) {
      if (!url.pathname.startsWith("/api/")) return route.continue();

      const rota = arquivoDaApi(url.pathname);
      if (!rota) {
        registros.apiNaoMapeadas.push(url.pathname);
        return route.abort("failed");
      }
      if (falhar.has(rota.chave)) return route.abort("failed");

      const nome = substituir[rota.chave] || rota.nome;
      const arquivo = path.join(FIXTURES, nome);
      if (!existsSync(arquivo)) {
        registros.apiNaoMapeadas.push(`${url.pathname} (${nome})`);
        return route.abort("failed");
      }
      return route.fulfill({
        status: 200,
        contentType: "application/json; charset=utf-8",
        body: readFileSync(arquivo),
      });
    }

    registros.tiles.push(url.hostname + url.pathname);
    if (!HOSTS_EXTERNOS_CONHECIDOS.has(url.hostname)) {
      registros.externosNaoEsperados.push(url.href);
      return route.abort("blockedbyclient");
    }
    if (HOSTS_TILES.has(url.hostname)) {
      return route.fulfill({ status: 200, contentType: "image/png", body: PNG_1X1 });
    }
    // Glyphs do OpenFreeMap: a camada de símbolos é complementar (halo continua).
    return route.abort("blockedbyclient");
  });

  await page.goto("/", { waitUntil: "domcontentloaded" });
  await esperarFontes(page);
  await esperarMapa(page);
  // Em 390 px os painéis começam recolhidos; a fila é o objeto da tarefa.
  if (await page.locator("#layout").evaluate((el) => el.classList.contains("esq-fechada"))) {
    await page.locator("#abrir-esq").click();
  }
  return registros;
}

export async function esperarFontes(page) {
  await page.evaluate(async () => {
    await document.fonts.ready;
    return true;
  });
}

export function temaDoProjeto(testInfo) {
  return testInfo.project.name.includes("claro") ? "light" : "dark";
}

export async function esperarMapa(page) {
  await page.waitForFunction(() => window.__ngeoTeste?.mapaPronto() === true, null, {
    timeout: 30_000,
  });
}

/** Mantém a fila, o mapa e a timeline coerentes entre si. */
export async function esperarFila(page, { alertas, focos }) {
  const resumo = new RegExp(`^${alertas} alertas? · ${focos} focos? no recorte$`);
  await expect(page.locator("#resumo-recorte")).toHaveText(resumo);
  await expect(page.locator("#contagem-alertas")).toHaveText(String(alertas));
  await expect(page.locator(".alerta-item")).toHaveCount(alertas);
}

export async function mapaContagens(page) {
  return page.evaluate(() => ({
    alertas: window.__ngeoTeste.alertasNoMapa(),
    focos: window.__ngeoTeste.focosNoMapa(),
  }));
}

export function verificarRede(page) {
  const registros = page.__rede;
  if (!registros) return;
  expect(registros.apiNaoMapeadas, "rotas /api sem fixture (abortadas)").toEqual([]);
  expect(registros.externosNaoEsperados, "hosts externos não previstos").toEqual([]);
  expect(registros.tiles.length, "tiles externos bloqueados").toBeGreaterThan(0);
}
