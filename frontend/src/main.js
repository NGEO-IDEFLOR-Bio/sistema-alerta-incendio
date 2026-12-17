import "maplibre-gl/dist/maplibre-gl.css";
import * as maplibregl from "maplibre-gl";
import maplibreWorkerUrl from "maplibre-gl/dist/maplibre-gl-worker.mjs?worker&url";
import { icone, hidratarIcones } from "./icones.js";
import { GLOSSARIO, ROTULOS } from "./glossario.js";
import {
  carregarSvg,
  sevKey,
  sevRank,
  svgAnelIsolado,
  svgIconeSeveridade,
} from "./simbolos.js";
import {
  OPCOES_ABRANGENCIA,
  OPCOES_FONTE,
  OPCOES_ORDEM,
  OPCOES_SEVERIDADE,
  contarFacetas,
  contarResumo,
  filtrarAlertas,
  filtrarFocos,
  filtrosVazios,
  gerenciasDisponiveis,
  municipiosDisponiveis,
} from "./filtros.js";
import { parsearCoordenada } from "./sonda.js";

hidratarIcones();

// v6 é ESM-only: o worker é carregado por URL própria (setup oficial do Vite).
// Sem isso o navegador procura o worker relativo ao pacote e o mapa não inicia.
maplibregl.setWorkerUrl(maplibreWorkerUrl);

const API = import.meta.env.VITE_API_URL || "/api";

const SEV_META = {
  BAIXA: { ico: "◇", label: "baixa" },
  MEDIA: { ico: "◈", label: "media" },
  ALTA: { ico: "▲", label: "alta" },
  CRITICA: { ico: "◆", label: "critica" },
};

const TIPO_LABEL = {
  FOCO_EM_UC: "Dentro da UC / ZA",
  FOCO_PROXIMO_UC: "Entorno (≤ 5 km)",
  RISCO_ALTO: "Risco alto (ML Frente A)",
  PROPAGACAO: "Avanço previsto (Frente B)",
};

const FONTE_LABEL = {
  FIRMS_VIIRS: "NASA FIRMS (VIIRS 375 m)",
  FIRMS_MODIS: "NASA FIRMS (MODIS 1 km)",
  INPE_QUEIMADAS: "INPE Queimadas",
  GOES_ABI: "NOAA GOES-16 ABI",
};

const FONTE_ATRIBUICAO = {
  FIRMS_VIIRS: "NASA LANCE FIRMS (https://earthdata.nasa.gov/firms)",
  FIRMS_MODIS: "NASA LANCE FIRMS (https://earthdata.nasa.gov/firms)",
  INPE_QUEIMADAS: "INPE Programa Queimadas / BDQueimadas (http://www.inpe.br/queimadas/bdqueimadas)",
  GOES_ABI: "NOAA GOES-R Series ABI L2 FDC",
  NOAA_ABI_FDC: "NOAA GOES-R Series ABI L2 FDC",
};

function atribuicoesFontes(fontes) {
  const itens = [...new Set((fontes || []).map((f) => FONTE_ATRIBUICAO[f]).filter(Boolean))];
  return itens.length > 0 ? itens.join(" | ") : "-";
}

const CONF_LABEL = {
  low: "baixa",
  nominal: "média",
  high: "alta",
  baixa: "baixa",
  media: "média",
  alta: "alta",
};

function labelTipo(t) {
  return TIPO_LABEL[t] || t || "-";
}

function labelFonte(f) {
  return FONTE_LABEL[f] || f || "-";
}

function labelConf(c) {
  if (!c) return "-";
  return CONF_LABEL[String(c).toLowerCase()] || c;
}

function sevMeta(s) {
  return SEV_META[String(s || "").toUpperCase()] || { ico: "○", label: String(s || "-") };
}

function corToken(nome, fallback) {
  const valor = getComputedStyle(document.documentElement).getPropertyValue(nome).trim();
  return valor || fallback;
}

/** Cores da simbologia resolvidas no tema atual (claro/escuro). */
function coresSimbolosMapa() {
  return {
    baixa: corToken("--sev-baixa", "#38bdf8"),
    media: corToken("--sev-media", "#eab308"),
    alta: corToken("--sev-alta", "#fb923c"),
    critica: corToken("--sev-critica", "#ef4444"),
    foco: corToken("--mapa-foco", "#f59e0b"),
    anel: corToken("--mapa-anel", "#cbd5e1"),
    clusterBg: corToken("--mapa-cluster-bg", "rgba(15, 23, 42, 0.88)"),
    clusterFg: corToken("--mapa-cluster-fg", "#f8fafc"),
    acento: corToken("--acento", "#38bdf8"),
    estado: corToken("--mapa-estado", "#6b7f9e"),
    uc: corToken("--mapa-uc", "#10b981"),
    zona: corToken("--mapa-zona", "#94a3b8"),
    cpa: corToken("--mapa-cpa", "#a855f7"),
  };
}

function atualizarSelecaoMapa(id) {
  if (!mapaPronto || !map) return;
  const filtro = ["==", ["get", "id"], id == null ? "" : String(id)];
  for (const camada of ["alertas-selecionado-halo", "alertas-selecionado"]) {
    if (map.getLayer(camada)) map.setFilter(camada, filtro);
  }
}

const FAIXA_RISCO_META = {
  baixo: { ico: "◇", label: "baixo", cor: "var(--sev-baixa)" },
  medio: { ico: "◈", label: "medio", cor: "var(--sev-media)" },
  alto: { ico: "▲", label: "alto", cor: "var(--sev-alta)" },
  critico: { ico: "◆", label: "critico", cor: "var(--sev-critica)" },
};

function faixaRiscoMeta(faixa) {
  return FAIXA_RISCO_META[String(faixa || "").toLowerCase()] || null;
}

function fmtData(iso) {
  if (!iso) return "-";
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) return iso;
  const brt = new Date(d.getTime() - 3 * 3600_000);
  const pad = (n) => String(n).padStart(2, "0");
  return `${pad(brt.getUTCDate())}/${pad(brt.getUTCMonth() + 1)}/${brt.getUTCFullYear()} ${pad(brt.getUTCHours())}:${pad(brt.getUTCMinutes())} BRT`;
}

function fmtDataCurta(iso) {
  if (!iso) return "-";
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) return iso;
  const brt = new Date(d.getTime() - 3 * 3600_000);
  const pad = (n) => String(n).padStart(2, "0");
  return `${pad(brt.getUTCDate())}/${pad(brt.getUTCMonth() + 1)} ${pad(brt.getUTCHours())}:${pad(brt.getUTCMinutes())}`;
}

// Conversao WGS84/SIRGAS2000 para UTM Sul (fusos 21S/22S/23S no Para)
function toUTM(lat, lon) {
  if (lat == null || lon == null) return "-";
  const a = 6378137.0;
  const f = 1 / 298.257222101;
  const e2 = 2 * f - f * f;
  const ep2 = e2 / (1 - e2);
  const k0 = 0.9996;
  const zone = Math.floor((lon + 180) / 6) + 1;
  const lon0 = ((zone - 1) * 6 - 180 + 3) * (Math.PI / 180);
  const phi = lat * (Math.PI / 180);
  const lam = lon * (Math.PI / 180);
  const N = a / Math.sqrt(1 - e2 * Math.sin(phi) ** 2);
  const T = Math.tan(phi) ** 2;
  const C = ep2 * Math.cos(phi) ** 2;
  const A = Math.cos(phi) * (lam - lon0);
  const M =
    a *
    ((1 - e2 / 4 - (3 * e2 ** 2) / 64 - (5 * e2 ** 3) / 256) * phi -
      ((3 * e2) / 8 + (3 * e2 ** 2) / 32 + (45 * e2 ** 3) / 1024) * Math.sin(2 * phi) +
      ((15 * e2 ** 2) / 256 + (45 * e2 ** 3) / 1024) * Math.sin(4 * phi) -
      ((35 * e2 ** 3) / 3072) * Math.sin(6 * phi));
  const easting =
    k0 *
      N *
      (A +
        ((1 - T + C) * A ** 3) / 6 +
        ((5 - 18 * T + T ** 2 + 72 * C - 58 * ep2) * A ** 5) / 120) +
    500000;
  const northing =
    k0 *
      (M +
        N *
          Math.tan(phi) *
          (A ** 2 / 2 +
            ((5 - T + 9 * C + 4 * C ** 2) * A ** 4) / 24 +
            ((61 - 58 * T + T ** 2 + 600 * C - 330 * ep2) * A ** 6) / 720)) +
    (lat < 0 ? 10000000 : 0);
  const hemi = lat < 0 ? "S" : "N";
  return `${zone}${hemi} ${Math.round(easting)}E ${Math.round(northing)}N`;
}

function fmtDecimal(lat, lon) {
  const la = Number(lat);
  const lo = Number(lon);
  if (!Number.isFinite(la) || !Number.isFinite(lo)) return null;
  return `${la.toFixed(5)}, ${lo.toFixed(5)}`;
}

const initialTheme = localStorage.getItem("ngeo-tema") || "dark";

const mapStyle = {
  version: 8,
  glyphs: "https://tiles.openfreemap.org/fonts/{fontstack}/{range}.pbf",
  sources: {
    "basemap-dark": {
      type: "raster",
      tiles: ["https://services.arcgisonline.com/ArcGIS/rest/services/Canvas/World_Dark_Gray_Base/MapServer/tile/{z}/{y}/{x}"],
      tileSize: 256,
      attribution: "Esri, HERE, Garmin, OpenStreetMap",
    },
    "basemap-light": {
      type: "raster",
      tiles: ["https://services.arcgisonline.com/ArcGIS/rest/services/Canvas/World_Light_Gray_Base/MapServer/tile/{z}/{y}/{x}"],
      tileSize: 256,
      attribution: "Esri, HERE, Garmin, OpenStreetMap",
    },
    "basemap-satelite": {
      type: "raster",
      tiles: ["https://services.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}"],
      tileSize: 256,
      attribution: "Esri, Maxar, Earthstar Geographics",
    },
    "basemap-topo": {
      type: "raster",
      tiles: ["https://services.arcgisonline.com/ArcGIS/rest/services/World_Topo_Map/MapServer/tile/{z}/{y}/{x}"],
      tileSize: 256,
      attribution: "Esri, HERE, Garmin, OpenStreetMap",
    },
    "basemap-osm": {
      type: "raster",
      tiles: ["https://tile.openstreetmap.org/{z}/{x}/{y}.png"],
      tileSize: 256,
      attribution: "OpenStreetMap contributors",
    },
  },
  layers: [
    {
      id: "basemap-dark",
      type: "raster",
      source: "basemap-dark",
      layout: { visibility: initialTheme === "dark" ? "visible" : "none" },
    },
    {
      id: "basemap-light",
      type: "raster",
      source: "basemap-light",
      layout: { visibility: initialTheme === "light" ? "visible" : "none" },
    },
    {
      id: "basemap-satelite",
      type: "raster",
      source: "basemap-satelite",
      layout: { visibility: "none" },
    },
    {
      id: "basemap-topo",
      type: "raster",
      source: "basemap-topo",
      layout: { visibility: "none" },
    },
    {
      id: "basemap-osm",
      type: "raster",
      source: "basemap-osm",
      layout: { visibility: "none" },
    },
  ],
};

const map = new maplibregl.Map({
  container: "map",
  style: mapStyle,
  center: [-52.0, -3.5],
  zoom: 5.2,
});

map.addControl(new maplibregl.NavigationControl(), "top-right");
map.addControl(new maplibregl.ScaleControl({ unit: "metric" }), "bottom-right");

const statusEl = document.getElementById("status");
const statusTextoEl = document.getElementById("status-texto");
const listaEl = document.getElementById("lista-alertas");
const contagemEl = document.getElementById("contagem-alertas");
const abrirEsqTxtEl = document.getElementById("abrir-esq-txt");
const resumoRecorteEl = document.getElementById("resumo-recorte");
const filtrosPainelEl = document.getElementById("filtros");
const btnToggleFiltros = document.getElementById("btn-toggle-filtros");
const btnToggleFiltrosTxt = document.getElementById("btn-toggle-filtros-txt");
const btnToggleFiltrosIco = document.getElementById("btn-toggle-filtros-ico");
const gerenciaBtn = document.getElementById("f-gerencia-btn");
const gerenciaValorEl = document.getElementById("f-gerencia-valor");
const gerenciaContagemEl = document.getElementById("f-gerencia-contagem");
const gerenciaPopover = document.getElementById("f-gerencia-popover");
const gerenciaLista = document.getElementById("f-gerencia-lista");
const municipioBtn = document.getElementById("f-municipio-btn");
const municipioValorEl = document.getElementById("f-municipio-valor");
const municipioContagemEl = document.getElementById("f-municipio-contagem");
const municipioPopover = document.getElementById("f-municipio-popover");
const municipioLista = document.getElementById("f-municipio-lista");
const municipioBusca = document.getElementById("f-municipio-busca");
const detalheEl = document.getElementById("detalhe-uc");
const tempoInput = document.getElementById("tempo");
const janelaEl = document.getElementById("janela");
const playBtn = document.getElementById("play");
const buscaInput = document.getElementById("busca-uc");
const sugestoesEl = document.getElementById("busca-uc-sugestoes");
const coordsCursorEl = document.getElementById("coords-cursor");
const timelineSvg = document.getElementById("timeline-svg");
const timelineInfoEl = document.getElementById("timeline-info");

let todosAlertas = [];
let todosFocos = [];
let distribuicaoFocos = null;
let alertasNoMapa = [];
let focosNoMapa = [];
let alertaAtivoId = null;
let ucSelecionadaId = null;
let mapaPronto = false;
let playTimer = null;
let ucsBusca = [];
let ucsBuscaCarregada = false;
let sugestoesUc = [];
let sugestaoAtiva = -1;
let atualizadoEm = null;
let dadosDisponiveis = false;
let facetasAtuais = null;
let gerenciasConhecidas = [];
const estadoFiltros = filtrosVazios();
const ucsGeometrias = new Map();
const cacheFocosGerencia = new Map();

function emptyFC() {
  return { type: "FeatureCollection", features: [] };
}

function horaCurta(date = new Date()) {
  return date.toLocaleTimeString("pt-BR", { hour: "2-digit", minute: "2-digit" });
}

function estadoLista({ titulo, texto, acao }) {
  return `
    <div class="estado-lista">
      <div class="estado-titulo">${titulo}</div>
      ${texto ? `<div class="estado-texto">${texto}</div>` : ""}
      ${acao ? `<button class="btn-tentar" type="button" id="btn-recarregar">${icone("atualizar", 14)}<span>${acao}</span></button>` : ""}
    </div>`;
}

function detalheOcioso() {
  return `
    <div class="ocioso">
      <div class="ocioso-kicker">Cobertura do instrumento</div>
      <div class="ocioso-grid">
        <div class="ocioso-item"><strong>29</strong><span>UCs estaduais</span></div>
        <div class="ocioso-item"><strong>9</strong><span>gerências regionais</span></div>
        <div class="ocioso-item"><strong>4</strong><span>fontes orbitais</span></div>
        <div class="ocioso-item"><strong>6 h</strong><span>janela de fusão</span></div>
      </div>
    </div>`;
}

function definirStatus(texto, estado) {
  if (statusTextoEl) statusTextoEl.textContent = texto;
  statusEl.dataset.estado = estado;
}

map.on("mousemove", (e) => {
  if (!coordsCursorEl) return;
  const { lng, lat } = e.lngLat;
  coordsCursorEl.textContent = `${lat.toFixed(5)}, ${lng.toFixed(5)} | ${toUTM(lat, lng)}`;
});

map.on("mouseout", () => {
  if (!coordsCursorEl) return;
  coordsCursorEl.textContent = "lat/lon: - | UTM: -";
});

async function copiarTexto(texto) {
  try {
    if (navigator.clipboard?.writeText) {
      await navigator.clipboard.writeText(texto);
      return true;
    }
  } catch {
    // usa a alternativa abaixo
  }
  try {
    const campo = document.createElement("textarea");
    campo.value = texto;
    campo.setAttribute("readonly", "");
    campo.style.position = "fixed";
    campo.style.opacity = "0";
    document.body.appendChild(campo);
    campo.select();
    const ok = document.execCommand("copy");
    campo.remove();
    return ok;
  } catch {
    return false;
  }
}

function botaoCopiar(valor) {
  return `<button class="btn-copiar" type="button" data-copiar="${valor}" aria-label="copiar coordenada" title="copiar">${icone("copiar", 14)}</button>`;
}

detalheEl.addEventListener("click", async (e) => {
  const botao = e.target.closest(".btn-copiar");
  if (!botao) return;
  const texto = botao.dataset.copiar || "";
  if (!texto) return;
  const ok = await copiarTexto(texto);
  botao.textContent = ok ? "copiado!" : "falha";
  window.setTimeout(() => {
    if (!botao.isConnected) return;
    botao.innerHTML = icone("copiar", 14);
    botao.setAttribute("aria-label", "copiar coordenada");
  }, 1500);
});

function filtrosAtuais() {
  return { ...estadoFiltros, horas: Number(tempoInput.value) || 168 };
}

// ---------------------------------------------------------------------------
// Filtros como controles de estado (T19)
// Chips single-select (radiogroup) e gerência em listbox/popover com contagem
// facetada. `src/filtros.js` define a semântica; aqui só há DOM.
// ---------------------------------------------------------------------------
const GRUPOS_CHIPS = [
  { id: "f-severidade", dimensao: "severidade", opcoes: OPCOES_SEVERIDADE, contagem: true },
  { id: "f-tipo", dimensao: "tipo", opcoes: OPCOES_ABRANGENCIA, contagem: true },
  { id: "f-fonte", dimensao: "fonte", opcoes: OPCOES_FONTE, contagem: true },
  { id: "f-ordem", dimensao: "ordem", opcoes: OPCOES_ORDEM, contagem: false },
];

function montarChips() {
  GRUPOS_CHIPS.forEach(({ id, dimensao, opcoes, contagem }) => {
    const container = document.getElementById(id);
    if (!container) return;
    container.innerHTML = "";
    const lista = opcoes === OPCOES_ORDEM ? opcoes : [{ valor: "", rotulo: "todas" }, ...opcoes];
    lista.forEach((opcao) => {
      const botao = document.createElement("button");
      botao.type = "button";
      botao.className = "chip";
      botao.dataset.dimensao = dimensao;
      botao.dataset.valor = opcao.valor;
      botao.dataset.rotulo = opcao.rotulo;
      botao.setAttribute("role", "radio");
      botao.setAttribute("aria-checked", "false");
      botao.tabIndex = -1;
      const simbolo = opcao.simbolo
        ? `<span class="chip-simbolo" aria-hidden="true">${opcao.simbolo}</span>`
        : "";
      const contagemHtml = contagem ? '<span class="chip-contagem" data-contagem>—</span>' : "";
      botao.innerHTML = `${simbolo}<span class="chip-rotulo">${opcao.rotulo}</span>${contagemHtml}`;
      botao.addEventListener("click", () => selecionarOpcao(dimensao, opcao.valor));
      botao.addEventListener("keydown", (evento) => tecladoChips(evento, container, dimensao));
      container.appendChild(botao);
    });
  });
}

function selecionarOpcao(dimensao, valor) {
  const mudou = estadoFiltros[dimensao] !== valor;
  estadoFiltros[dimensao] = valor;
  atualizarControlesFiltros();
  if (mudou) aplicarFiltros();
}

/**
 * Setas mudam a opção, Home/End vão ao extremo e Enter/Espaço confirmam.
 * A seleção acompanha o foco (padrão de radiogroup) e o tabindex é móvel.
 */
function tecladoChips(evento, container, dimensao) {
  const botoes = [...container.querySelectorAll(".chip:not(:disabled)")];
  if (botoes.length === 0) return;
  const indice = botoes.indexOf(evento.currentTarget);
  let alvo = null;
  if (evento.key === "ArrowRight" || evento.key === "ArrowDown") {
    alvo = botoes[(indice + 1) % botoes.length];
  } else if (evento.key === "ArrowLeft" || evento.key === "ArrowUp") {
    alvo = botoes[(indice - 1 + botoes.length) % botoes.length];
  } else if (evento.key === "Home") {
    alvo = botoes[0];
  } else if (evento.key === "End") {
    alvo = botoes[botoes.length - 1];
  } else if (evento.key === "Enter" || evento.key === " ") {
    evento.preventDefault();
    selecionarOpcao(dimensao, evento.currentTarget.dataset.valor);
    return;
  } else {
    return;
  }
  evento.preventDefault();
  selecionarOpcao(dimensao, alvo.dataset.valor);
  alvo.focus();
}

function contagemOuTraco(valor) {
  return facetasAtuais ? String(valor ?? 0) : "—";
}

function atualizarControlesFiltros() {
  facetasAtuais = dadosDisponiveis ? contarFacetas(todosAlertas, filtrosAtuais()) : null;
  if (!dadosDisponiveis && contagemEl) contagemEl.textContent = "—";

  GRUPOS_CHIPS.forEach(({ id, dimensao, contagem }) => {
    const container = document.getElementById(id);
    if (!container) return;
    const disponivel = dimensao === "ordem" || dadosDisponiveis;
    container.querySelectorAll(".chip").forEach((botao) => {
      const valor = botao.dataset.valor;
      const ativo = estadoFiltros[dimensao] === valor;
      botao.setAttribute("aria-checked", ativo ? "true" : "false");
      botao.tabIndex = ativo ? 0 : -1;
      botao.disabled = !disponivel;
      if (!contagem) return;
      const numero = facetasAtuais ? facetasAtuais[dimensao]?.[valor] ?? 0 : null;
      const alvo = botao.querySelector("[data-contagem]");
      if (alvo) alvo.textContent = facetasAtuais ? String(numero) : "—";
      const texto = facetasAtuais
        ? `${botao.dataset.rotulo}: ${numero} ${GLOSSARIO.alerta.plural}`
        : `${botao.dataset.rotulo}: contagem indisponível`;
      botao.setAttribute("aria-label", texto);
    });
  });

  if (gerenciaBtn && gerenciaValorEl && gerenciaContagemEl) {
    const ativa = estadoFiltros.gerencia;
    gerenciaValorEl.textContent = ativa || "todas";
    gerenciaBtn.disabled = !dadosDisponiveis;
    const numero = facetasAtuais ? facetasAtuais.gerencia?.[ativa] ?? 0 : null;
    gerenciaContagemEl.textContent = contagemOuTraco(numero);
    gerenciaBtn.setAttribute(
      "aria-label",
      `gerência: ${ativa || "todas"}, ${
        facetasAtuais ? `${numero} ${GLOSSARIO.alerta.plural}` : "contagem indisponível"
      }`,
    );
  }

  if (gerenciaLista) {
    gerenciaLista.querySelectorAll(".filtro-opcao").forEach((botao) => {
      const valor = botao.dataset.valor;
      botao.setAttribute("aria-selected", estadoFiltros.gerencia === valor ? "true" : "false");
      const numero = facetasAtuais ? facetasAtuais.gerencia?.[valor] ?? 0 : null;
      const alvo = botao.querySelector(".filtro-opcao-contagem");
      if (alvo) alvo.textContent = contagemOuTraco(numero);
      botao.setAttribute(
        "aria-label",
        `${valor || "todas"}, ${
          facetasAtuais ? `${numero} ${GLOSSARIO.alerta.plural}` : "contagem indisponível"
        }`,
      );
    });
  }

  if (municipioBtn && municipioValorEl && municipioContagemEl) {
    const ativa = estadoFiltros.municipio;
    municipioValorEl.textContent = ativa || "todos";
    municipioBtn.disabled = !dadosDisponiveis;
    const numero = facetasAtuais ? facetasAtuais.municipio?.[ativa] ?? 0 : null;
    municipioContagemEl.textContent = contagemOuTraco(numero);
    municipioBtn.setAttribute(
      "aria-label",
      `município: ${ativa || "todos"}, ${
        facetasAtuais ? `${numero} ${GLOSSARIO.alerta.plural}` : "contagem indisponível"
      }`,
    );
  }

  if (municipioLista) {
    municipioLista.querySelectorAll(".filtro-opcao").forEach((botao) => {
      const valor = botao.dataset.valor;
      botao.setAttribute("aria-selected", estadoFiltros.municipio === valor ? "true" : "false");
      const numero = facetasAtuais ? facetasAtuais.municipio?.[valor] ?? 0 : null;
      const alvo = botao.querySelector(".filtro-opcao-contagem");
      if (alvo) alvo.textContent = contagemOuTraco(numero);
      botao.setAttribute(
        "aria-label",
        `${valor || "todos"}, ${
          facetasAtuais ? `${numero} ${GLOSSARIO.alerta.plural}` : "contagem indisponível"
        }`,
      );
    });
  }

  const resumo = dadosDisponiveis ? contarResumo(todosAlertas, filtrosAtuais()) : null;
  if (resumoRecorteEl) {
    if (!resumo) {
      resumoRecorteEl.textContent = "— alertas · — focos no recorte";
    } else {
      const rotuloAlerta = resumo.alertas === 1 ? GLOSSARIO.alerta.rotulo : GLOSSARIO.alerta.plural;
      const rotuloFoco = resumo.focos === 1 ? GLOSSARIO.foco.rotulo : GLOSSARIO.foco.plural;
      resumoRecorteEl.textContent = `${resumo.alertas} ${rotuloAlerta} · ${resumo.focos} ${rotuloFoco} no recorte`;
    }
  }
  const loteExportEl = document.getElementById("lote-export");
  if (loteExportEl) {
    loteExportEl.querySelectorAll("button").forEach((b) => {
      b.disabled = !resumo || resumo.alertas === 0;
    });
  }
  atualizarToggleFiltros();
}

function contarFiltrosAtivos() {
  return (
    (estadoFiltros.gerencia ? 1 : 0) +
    (estadoFiltros.municipio ? 1 : 0) +
    (estadoFiltros.severidade ? 1 : 0) +
    (estadoFiltros.tipo ? 1 : 0) +
    (estadoFiltros.fonte ? 1 : 0) +
    (estadoFiltros.ordem && estadoFiltros.ordem !== "recentes" ? 1 : 0)
  );
}

function atualizarToggleFiltros() {
  if (!btnToggleFiltros || !filtrosPainelEl) return;
  const recolhido = filtrosPainelEl.hidden;
  const nAtivos = contarFiltrosAtivos();
  btnToggleFiltros.setAttribute("aria-expanded", String(!recolhido));
  btnToggleFiltros.title = recolhido ? "Expandir filtros" : "Recolher filtros";
  btnToggleFiltros.classList.toggle("tem-ativos", recolhido && nAtivos > 0);
  if (btnToggleFiltrosTxt) {
    btnToggleFiltrosTxt.textContent = recolhido && nAtivos > 0 ? `filtros (${nAtivos})` : "filtros";
  }
  if (btnToggleFiltrosIco) {
    btnToggleFiltrosIco.innerHTML = icone(recolhido ? "chevron-baixo" : "chevron-cima", 14);
  }
}

function definirFiltrosRecolhidos(recolhido) {
  if (!filtrosPainelEl) return;
  filtrosPainelEl.hidden = Boolean(recolhido);
  if (recolhido) {
    fecharGerencia();
    fecharMunicipio();
  }
  localStorage.setItem("ngeo-filtros-recolhidos", recolhido ? "1" : "0");
  atualizarToggleFiltros();
}

definirFiltrosRecolhidos(localStorage.getItem("ngeo-filtros-recolhidos") === "1");
btnToggleFiltros?.addEventListener("click", () => {
  definirFiltrosRecolhidos(!filtrosPainelEl?.hidden);
});

function renderizarListaGerencias() {
  if (!gerenciaLista) return;
  gerenciaLista.innerHTML = "";
  const opcoes = [{ valor: "", rotulo: "todas" }, ...gerenciasConhecidas.map((g) => ({ valor: g, rotulo: g }))];
  opcoes.forEach((opcao) => {
    const botao = document.createElement("button");
    botao.type = "button";
    botao.className = "filtro-opcao";
    botao.dataset.valor = opcao.valor;
    botao.setAttribute("role", "option");
    botao.setAttribute("aria-selected", estadoFiltros.gerencia === opcao.valor ? "true" : "false");
    botao.tabIndex = -1;
    const numero = facetasAtuais ? facetasAtuais.gerencia?.[opcao.valor] ?? 0 : null;
    const nome = document.createElement("span");
    nome.className = "filtro-opcao-nome";
    nome.textContent = opcao.rotulo;
    const contagem = document.createElement("span");
    contagem.className = "filtro-opcao-contagem";
    contagem.textContent = contagemOuTraco(numero);
    botao.append(nome, contagem);
    botao.setAttribute(
      "aria-label",
      `${opcao.rotulo}, ${
        facetasAtuais ? `${numero} ${GLOSSARIO.alerta.plural}` : "contagem indisponível"
      }`,
    );
    botao.addEventListener("click", () => escolherGerencia(opcao.valor));
    botao.addEventListener("keydown", tecladoListaGerencia);
    gerenciaLista.appendChild(botao);
  });
}

function abrirGerencia() {
  if (!gerenciaBtn || !gerenciaPopover || gerenciaBtn.disabled) return;
  renderizarListaGerencias();
  gerenciaPopover.hidden = false;
  gerenciaBtn.setAttribute("aria-expanded", "true");
  const selecionado =
    gerenciaLista?.querySelector('[aria-selected="true"]') || gerenciaLista?.querySelector(".filtro-opcao");
  selecionado?.focus();
}

function fecharGerencia({ focar = false } = {}) {
  if (!gerenciaPopover || gerenciaPopover.hidden) return;
  gerenciaPopover.hidden = true;
  gerenciaBtn?.setAttribute("aria-expanded", "false");
  if (focar) gerenciaBtn?.focus();
}

function escolherGerencia(valor) {
  fecharGerencia({ focar: true });
  definirGerencia(valor, { zoom: true });
}

function tecladoListaGerencia(evento) {
  const opcoes = [...(gerenciaLista?.querySelectorAll(".filtro-opcao") || [])];
  if (opcoes.length === 0) return;
  const indice = opcoes.indexOf(evento.currentTarget);
  let alvo = null;
  if (evento.key === "ArrowDown") {
    alvo = opcoes[(indice + 1) % opcoes.length];
  } else if (evento.key === "ArrowUp") {
    alvo = opcoes[(indice - 1 + opcoes.length) % opcoes.length];
  } else if (evento.key === "Home") {
    alvo = opcoes[0];
  } else if (evento.key === "End") {
    alvo = opcoes[opcoes.length - 1];
  } else if (evento.key === "Enter" || evento.key === " ") {
    evento.preventDefault();
    escolherGerencia(evento.currentTarget.dataset.valor);
    return;
  } else if (evento.key === "Escape") {
    evento.preventDefault();
    fecharGerencia({ focar: true });
    return;
  } else if (evento.key === "Tab") {
    fecharGerencia();
    return;
  } else {
    return;
  }
  evento.preventDefault();
  alvo.focus();
}

// ---------------------------------------------------------------------------
// Município (issue #63): mesmo padrão da gerência, com busca dentro do
// popover  -  são 144 municípios no estado e o recorte de campo é por nome.
// ---------------------------------------------------------------------------
function municipiosFiltrados(busca) {
  const alvo = normalizarBusca(busca);
  const disponiveis = municipiosDisponiveis(todosAlertas);
  if (!alvo) return disponiveis;
  return disponiveis.filter((nome) => normalizarBusca(nome).includes(alvo));
}

function renderizarListaMunicipios() {
  if (!municipioLista) return;
  municipioLista.innerHTML = "";
  const busca = municipioBusca ? municipioBusca.value : "";
  const opcoes = [
    { valor: "", rotulo: "todos" },
    ...municipiosFiltrados(busca).map((m) => ({ valor: m, rotulo: m })),
  ];
  opcoes.forEach((opcao) => {
    const botao = document.createElement("button");
    botao.type = "button";
    botao.className = "filtro-opcao";
    botao.dataset.valor = opcao.valor;
    botao.setAttribute("role", "option");
    botao.setAttribute("aria-selected", estadoFiltros.municipio === opcao.valor ? "true" : "false");
    botao.tabIndex = -1;
    const numero = facetasAtuais ? facetasAtuais.municipio?.[opcao.valor] ?? 0 : null;
    const nome = document.createElement("span");
    nome.className = "filtro-opcao-nome";
    nome.textContent = opcao.rotulo;
    const contagem = document.createElement("span");
    contagem.className = "filtro-opcao-contagem";
    contagem.textContent = contagemOuTraco(numero);
    botao.append(nome, contagem);
    botao.setAttribute(
      "aria-label",
      `${opcao.rotulo}, ${
        facetasAtuais ? `${numero} ${GLOSSARIO.alerta.plural}` : "contagem indisponível"
      }`,
    );
    botao.addEventListener("click", () => escolherMunicipio(opcao.valor));
    botao.addEventListener("keydown", tecladoListaMunicipio);
    municipioLista.appendChild(botao);
  });
  if (opcoes.length === 1 && busca) {
    const vazio = document.createElement("div");
    vazio.className = "filtro-vazio";
    vazio.textContent = "nenhum município no recorte";
    municipioLista.appendChild(vazio);
  }
}

function abrirMunicipio() {
  if (!municipioBtn || !municipioPopover || municipioBtn.disabled) return;
  fecharGerencia();
  renderizarListaMunicipios();
  municipioPopover.hidden = false;
  municipioBtn.setAttribute("aria-expanded", "true");
  municipioBusca?.focus();
}

function fecharMunicipio({ focar = false } = {}) {
  if (!municipioPopover || municipioPopover.hidden) return;
  municipioPopover.hidden = true;
  municipioBtn?.setAttribute("aria-expanded", "false");
  if (municipioBusca) municipioBusca.value = "";
  if (focar) municipioBtn?.focus();
}

function escolherMunicipio(valor) {
  fecharMunicipio({ focar: true });
  selecionarOpcao("municipio", valor);
}

function tecladoListaMunicipio(evento) {
  const opcoes = [...(municipioLista?.querySelectorAll(".filtro-opcao") || [])];
  if (opcoes.length === 0) return;
  const indice = opcoes.indexOf(evento.currentTarget);
  let alvo = null;
  if (evento.key === "ArrowDown") {
    alvo = opcoes[(indice + 1) % opcoes.length];
  } else if (evento.key === "ArrowUp") {
    alvo = opcoes[(indice - 1 + opcoes.length) % opcoes.length];
  } else if (evento.key === "Home") {
    alvo = opcoes[0];
  } else if (evento.key === "End") {
    alvo = opcoes[opcoes.length - 1];
  } else if (evento.key === "Enter" || evento.key === " ") {
    evento.preventDefault();
    escolherMunicipio(evento.currentTarget.dataset.valor);
    return;
  } else if (evento.key === "Escape") {
    evento.preventDefault();
    fecharMunicipio({ focar: true });
    return;
  } else if (evento.key === "Tab") {
    fecharMunicipio();
    return;
  } else {
    return;
  }
  evento.preventDefault();
  alvo.focus();
}

function definirGerencia(valor, { zoom = true } = {}) {
  if (estadoFiltros.gerencia === valor) {
    atualizarControlesFiltros();
    return;
  }
  estadoFiltros.gerencia = valor;
  atualizarPlaceholderBusca();
  if (zoom) zoomParaGerencia(valor);

  if (ucSelecionadaId != null) {
    const ucAtual = ucsBusca.find((u) => String(u.id) === String(ucSelecionadaId));
    if (valor && ucAtual && ucAtual.gerencia_id !== valor) {
      ucSelecionadaId = null;
      if (map.getLayer("ucs-selecionada")) {
        map.setFilter("ucs-selecionada", ["==", ["get", "id"], -1]);
      }
      detalheEl.innerHTML = detalheOcioso();
    }
  }
  fecharSugestoes();
  aplicarFiltros();
}

gerenciaBtn?.addEventListener("click", () => {
  if (gerenciaPopover?.hidden) abrirGerencia();
  else fecharGerencia({ focar: true });
});

gerenciaBtn?.addEventListener("keydown", (evento) => {
  if (evento.key === "ArrowDown" || evento.key === "Enter" || evento.key === " ") {
    evento.preventDefault();
    abrirGerencia();
  } else if (evento.key === "Escape") {
    fecharGerencia({ focar: true });
  }
});

document.addEventListener("pointerdown", (evento) => {
  if (!gerenciaPopover || gerenciaPopover.hidden) return;
  if (evento.target.closest("#filtro-gerencia")) return;
  fecharGerencia();
});

document.addEventListener("keydown", (evento) => {
  if (evento.key === "Escape") fecharGerencia({ focar: true });
});

municipioBtn?.addEventListener("click", () => {
  if (municipioPopover.hidden) abrirMunicipio();
  else fecharMunicipio({ focar: true });
});

municipioBtn?.addEventListener("keydown", (evento) => {
  if (evento.key === "ArrowDown" || evento.key === "Enter" || evento.key === " ") {
    evento.preventDefault();
    abrirMunicipio();
  } else if (evento.key === "Escape") {
    fecharMunicipio({ focar: true });
  }
});

municipioBusca?.addEventListener("input", () => renderizarListaMunicipios());
municipioBusca?.addEventListener("keydown", (evento) => {
  if (evento.key === "Escape") {
    evento.preventDefault();
    fecharMunicipio({ focar: true });
    return;
  }
  if (evento.key === "ArrowDown") {
    evento.preventDefault();
    const primeira = municipioLista?.querySelector(".filtro-opcao");
    primeira?.focus();
  }
});

document.addEventListener("pointerdown", (evento) => {
  if (!municipioPopover || municipioPopover.hidden) return;
  if (evento.target.closest("#filtro-municipio")) return;
  fecharMunicipio();
});

document.addEventListener("keydown", (evento) => {
  if (evento.key === "Escape") fecharMunicipio({ focar: true });
});

montarChips();

// ---------------------------------------------------------------------------
// Busca de UC, geometria de referencia e navegacao por teclado
// ---------------------------------------------------------------------------
function normalizarBusca(valor) {
  return String(valor ?? "")
    .normalize("NFD")
    .replace(/[\u0300-\u036f]/g, "")
    .toLowerCase()
    .trim();
}

function bboxGeometria(geometry) {
  if (!geometry || !geometry.coordinates) return null;
  let minLon = Infinity;
  let minLat = Infinity;
  let maxLon = -Infinity;
  let maxLat = -Infinity;
  const visitar = (arr) => {
    if (!Array.isArray(arr)) return;
    if (typeof arr[0] === "number" && typeof arr[1] === "number") {
      const [lon, lat] = arr;
      if (Number.isFinite(lon) && Number.isFinite(lat)) {
        minLon = Math.min(minLon, lon);
        minLat = Math.min(minLat, lat);
        maxLon = Math.max(maxLon, lon);
        maxLat = Math.max(maxLat, lat);
      }
      return;
    }
    for (let i = 0; i < arr.length; i++) {
      visitar(arr[i]);
    }
  };
  visitar(geometry.coordinates);
  if (!Number.isFinite(minLon) || !Number.isFinite(minLat)) return null;
  return [
    [minLon, minLat],
    [maxLon, maxLat],
  ];
}

function indexarUcsGeo(data) {
  ucsGeometrias.clear();
  cacheFocosGerencia.clear();
  const features = Array.isArray(data?.features) ? data.features : [];
  features.forEach((feature) => {
    const id = feature?.properties?.id;
    if (id == null) return;
    ucsGeometrias.set(String(id), {
      feature,
      bbox: bboxGeometria(feature.geometry),
    });
  });
}

const ucsGeoPromise = fetch(`${API}/ucs/geojson`)
  .then((r) => (r.ok ? r.json() : emptyFC()))
  .then((data) => {
    indexarUcsGeo(data);
    renderizarLinhaTemporal();
    return data;
  })
  .catch(() => emptyFC());

const ucsListaPromise = fetch(`${API}/ucs`)
  .then((r) => (r.ok ? r.json() : []))
  .then((data) => {
    ucsBusca = (Array.isArray(data) ? data : [])
      .slice()
      .sort((a, b) => String(a.nome).localeCompare(String(b.nome), "pt-BR"));
    cacheFocosGerencia.clear();
    popularGerencias();
    atualizarPlaceholderBusca();
    renderizarLinhaTemporal();
    return ucsBusca;
  })
  .catch(() => [])
  .finally(() => {
    ucsBuscaCarregada = true;
    if (buscaInput && document.activeElement === buscaInput) {
      renderizarSugestoes(buscaInput.value);
    }
  });

function popularGerencias() {
  gerenciasConhecidas = gerenciasDisponiveis(todosAlertas, ucsBusca);
  if (estadoFiltros.gerencia && !gerenciasConhecidas.includes(estadoFiltros.gerencia)) {
    estadoFiltros.gerencia = "";
    atualizarPlaceholderBusca();
  }
  renderizarListaGerencias();
}

function atualizarPlaceholderBusca() {
  if (!buscaInput) return;
  const g = estadoFiltros.gerencia;
  buscaInput.placeholder = g
    ? `buscar UC em ${g}...`
    : "buscar UC (ex: Utinga, Combu)...";
}

function bboxDaGerencia(gerencia) {
  let minLon = Infinity;
  let minLat = Infinity;
  let maxLon = -Infinity;
  let maxLat = -Infinity;
  const lista = gerencia
    ? ucsBusca.filter((u) => u.gerencia_id === gerencia)
    : ucsBusca;

  lista.forEach((u) => {
    const item = ucsGeometrias.get(String(u.id));
    if (item?.bbox) {
      minLon = Math.min(minLon, item.bbox[0][0]);
      minLat = Math.min(minLat, item.bbox[0][1]);
      maxLon = Math.max(maxLon, item.bbox[1][0]);
      maxLat = Math.max(maxLat, item.bbox[1][1]);
    }
  });

  if (!Number.isFinite(minLon) || !Number.isFinite(minLat)) return null;
  return [
    [minLon, minLat],
    [maxLon, maxLat],
  ];
}

async function zoomParaGerencia(gerencia) {
  await Promise.all([ucsGeoPromise, ucsListaPromise]);
  const mover = () => {
    const bbox = bboxDaGerencia(gerencia);
    if (!bbox) return;
    map.fitBounds(bbox, {
      padding: gerencia ? 50 : 35,
      maxZoom: gerencia ? 11 : 7.5,
      duration: 1200,
    });
  };
  if (!mapaPronto) map.once("load", mover);
  else mover();
}

function renderizarSugestoes(termo) {
  if (!sugestoesEl || !buscaInput) return;
  // "lat, lon" não é busca de UC: sem sugestões; a sonda roda no Enter (#66).
  if (parsearCoordenada(termo)) {
    fecharSugestoes();
    return;
  }
  const gerenciaAtiva = estadoFiltros.gerencia || "";
  const listaBase = gerenciaAtiva
    ? ucsBusca.filter((uc) => uc.gerencia_id === gerenciaAtiva)
    : ucsBusca;

  const chave = normalizarBusca(termo);
  sugestoesUc = chave
    ? listaBase.filter(
        (uc) =>
          normalizarBusca(uc.nome).includes(chave) ||
          normalizarBusca(uc.gerencia_id).includes(chave) ||
          normalizarBusca(uc.categoria).includes(chave)
      )
    : listaBase.slice();

  sugestoesEl.innerHTML = "";
  if (sugestoesUc.length === 0) {
    sugestaoAtiva = -1;
    const vazio = document.createElement("div");
    vazio.className = "busca-uc-vazio";
    const msgVazio = gerenciaAtiva
      ? `nenhuma UC na gerência ${gerenciaAtiva}`
      : (ucsBuscaCarregada ? "nenhuma UC" : "carregando UCs...");
    vazio.textContent = msgVazio;
    sugestoesEl.appendChild(vazio);
    sugestoesEl.hidden = false;
    buscaInput.setAttribute("aria-expanded", "true");
    return;
  }

  sugestaoAtiva = 0;
  sugestoesUc.forEach((uc, i) => {
    const item = document.createElement("button");
    item.type = "button";
    item.className = `busca-uc-item${i === sugestaoAtiva ? " ativo" : ""}`;
    item.dataset.ucId = String(uc.id);
    item.setAttribute("role", "option");

    const nome = document.createElement("span");
    nome.className = "busca-uc-nome";
    nome.textContent = uc.nome;

    const meta = document.createElement("span");
    meta.className = "busca-uc-meta";
    meta.textContent = [uc.gerencia_id, uc.categoria].filter(Boolean).join(" · ");

    item.append(nome, meta);
    sugestoesEl.appendChild(item);
  });

  sugestoesEl.hidden = false;
  buscaInput.setAttribute("aria-expanded", "true");
}

function fecharSugestoes(limpar = false) {
  if (!sugestoesEl) return;
  sugestoesEl.hidden = true;
  sugestoesEl.innerHTML = "";
  sugestoesUc = [];
  sugestaoAtiva = -1;
  buscaInput?.setAttribute("aria-expanded", "false");
  if (limpar && buscaInput) buscaInput.value = "";
}

function marcarSugestaoAtiva(indice) {
  const itens = [...sugestoesEl.querySelectorAll(".busca-uc-item")];
  if (itens.length === 0) {
    sugestaoAtiva = -1;
    return;
  }
  sugestaoAtiva = ((indice % itens.length) + itens.length) % itens.length;
  itens.forEach((item, i) => item.classList.toggle("ativo", i === sugestaoAtiva));
  itens[sugestaoAtiva].scrollIntoView({ block: "nearest" });
}

function centroUc(ucId) {
  const pontos = todosAlertas.filter(
    (a) =>
      String(a.uc_id) === String(ucId) &&
      Number.isFinite(Number(a.lat)) &&
      Number.isFinite(Number(a.lon))
  );
  if (pontos.length === 0) return null;
  const soma = pontos.reduce(
    (acc, a) => ({ lon: acc.lon + Number(a.lon), lat: acc.lat + Number(a.lat) }),
    { lon: 0, lat: 0 }
  );
  return [soma.lon / pontos.length, soma.lat / pontos.length];
}

async function selecionarUc(uc) {
  if (!uc) return;
  mostrarDetalheUc({ id: uc.id, nome: uc.nome, gerencia: uc.gerencia_id });
  await ucsGeoPromise;
  const mover = () => {
    const item = ucsGeometrias.get(String(uc.id));
    if (item?.bbox) {
      map.fitBounds(item.bbox, { padding: 40, maxZoom: 13, duration: 1200 });
      return;
    }
    const centro = centroUc(uc.id);
    if (centro) map.flyTo({ center: centro, zoom: 11, duration: 1200 });
  };
  if (!mapaPronto) map.once("load", mover);
  else mover();
}

function escolherSugestao(ucId) {
  const uc = ucsBusca.find((u) => String(u.id) === String(ucId));
  if (!uc) return;
  if (buscaInput) buscaInput.value = "";
  fecharSugestoes();
  buscaInput?.blur();

  if (uc.gerencia_id && estadoFiltros.gerencia !== uc.gerencia_id) {
    definirGerencia(uc.gerencia_id, { zoom: false });
  }

  selecionarUc(uc);
}

function focarBuscaUc() {
  if (!buscaInput) return;
  const layout = document.getElementById("layout");
  const reabriu = Boolean(layout?.classList.contains("esq-fechada"));
  if (reabriu) abrirPainelEsq();
  const focar = () => {
    buscaInput.focus({ preventScroll: true });
    buscaInput.select();
    renderizarSugestoes(buscaInput.value);
  };
  if (reabriu) window.requestAnimationFrame(focar);
  else focar();
}

function emCampoDigitavel(alvo) {
  if (!(alvo instanceof Element)) return false;
  const tag = alvo.tagName;
  return tag === "INPUT" || tag === "SELECT" || tag === "TEXTAREA" || alvo.isContentEditable;
}

function navegarFila(direcao) {
  const filtrados = filtrarAlertas(todosAlertas, filtrosAtuais());
  if (filtrados.length === 0) return;
  const indice = filtrados.findIndex((a) => String(a.id) === String(alertaAtivoId));
  let alvo;
  if (indice === -1) alvo = direcao > 0 ? 0 : filtrados.length - 1;
  else alvo = Math.min(filtrados.length - 1, Math.max(0, indice + direcao));
  if (alvo === indice) return;

  const proximo = filtrados[alvo];
  mostrarDetalheAlerta(proximo, {
    zoom: Math.max(map.getZoom(), 11),
    duration: 800,
  });
  const item = [...listaEl.querySelectorAll(".alerta-item")].find(
    (el) => el.dataset.alertaId === String(proximo.id)
  );
  item?.scrollIntoView({ block: "nearest", behavior: "smooth" });
}

if (buscaInput) {
  buscaInput.addEventListener("focus", () => renderizarSugestoes(buscaInput.value));
  buscaInput.addEventListener("input", () => renderizarSugestoes(buscaInput.value));
  buscaInput.addEventListener("blur", () => {
    window.setTimeout(() => {
      if (!sugestoesEl.contains(document.activeElement)) fecharSugestoes();
    }, 120);
  });
  buscaInput.addEventListener("keydown", (e) => {
    if (e.key === "ArrowDown" || e.key === "ArrowUp") {
      e.preventDefault();
      const abriu = sugestoesEl.hidden;
      if (abriu) {
        renderizarSugestoes(buscaInput.value);
        if (sugestoesUc.length > 0) {
          marcarSugestaoAtiva(e.key === "ArrowDown" ? 0 : sugestoesUc.length - 1);
        }
      } else {
        marcarSugestaoAtiva(sugestaoAtiva + (e.key === "ArrowDown" ? 1 : -1));
      }
      return;
    }
    if (e.key === "Enter") {
      const coordenada = parsearCoordenada(buscaInput.value);
      if (coordenada) {
        e.preventDefault();
        fecharSugestoes();
        rodarSonda(coordenada);
        return;
      }
      const uc = sugestoesUc[sugestaoAtiva] ?? sugestoesUc[0];
      if (uc) {
        e.preventDefault();
        escolherSugestao(uc.id);
      }
      return;
    }
    if (e.key === "Escape") {
      e.preventDefault();
      e.stopPropagation();
      fecharSugestoes(true);
      buscaInput.blur();
    }
  });
}

if (sugestoesEl) {
  sugestoesEl.addEventListener("pointerdown", (e) => {
    const item = e.target.closest(".busca-uc-item");
    if (!item) return;
    e.preventDefault();
    escolherSugestao(item.dataset.ucId);
  });
}

// ---------------------------------------------------------------------------
// Linha temporal de focos (168h / 28 buckets de 6h)
// ---------------------------------------------------------------------------
const TIMELINE_HORAS = 168;
const TIMELINE_BUCKETS = 28;
const TIMELINE_BUCKET_H = TIMELINE_HORAS / TIMELINE_BUCKETS;

function dentroBBox(lon, lat, bbox) {
  return lon >= bbox[0][0] && lon <= bbox[1][0] && lat >= bbox[0][1] && lat <= bbox[1][1];
}

function pontoEmAnel(lon, lat, anel) {
  let dentro = false;
  for (let i = 0, j = anel.length - 1; i < anel.length; j = i++) {
    const xi = Number(anel[i]?.[0]);
    const yi = Number(anel[i]?.[1]);
    const xj = Number(anel[j]?.[0]);
    const yj = Number(anel[j]?.[1]);
    if (![xi, yi, xj, yj].every(Number.isFinite)) continue;
    const cruza = yi > lat !== yj > lat && lon < ((xj - xi) * (lat - yi)) / (yj - yi) + xi;
    if (cruza) dentro = !dentro;
  }
  return dentro;
}

function pontoEmPoligono(lon, lat, aneis) {
  if (!Array.isArray(aneis) || aneis.length === 0) return false;
  if (!pontoEmAnel(lon, lat, aneis[0])) return false;
  for (let i = 1; i < aneis.length; i += 1) {
    if (pontoEmAnel(lon, lat, aneis[i])) return false;
  }
  return true;
}

function featureContemPonto(feature, lon, lat) {
  const geometry = feature?.geometry;
  if (!geometry) return false;
  if (geometry.type === "Polygon") return pontoEmPoligono(lon, lat, geometry.coordinates);
  if (geometry.type === "MultiPolygon") {
    return geometry.coordinates.some((poligono) => pontoEmPoligono(lon, lat, poligono));
  }
  return false;
}

function focosDaGerencia(gerencia, base) {
  const idsUcs = new Set(
    ucsBusca.filter((u) => u.gerencia_id === gerencia).map((u) => String(u.id))
  );
  if (idsUcs.size === 0) return base;
  const areas = [...idsUcs]
    .map((id) => ucsGeometrias.get(id))
    .filter((item) => item?.bbox);
  if (areas.length === 0) return base;

  let membros = cacheFocosGerencia.get(gerencia);
  if (!membros) {
    membros = new Set();
    todosFocos.forEach((f) => {
      const lon = Number(f.lon);
      const lat = Number(f.lat);
      if (!Number.isFinite(lon) || !Number.isFinite(lat)) return;
      if (
        areas.some(
          ({ feature, bbox }) => dentroBBox(lon, lat, bbox) && featureContemPonto(feature, lon, lat)
        )
      ) {
        membros.add(f);
      }
    });
    cacheFocosGerencia.set(gerencia, membros);
  }
  return base.filter((f) => membros.has(f));
}

function renderizarLinhaTemporal() {
  if (!timelineSvg || !timelineInfoEl) return;
  const janelaH = Math.min(
    TIMELINE_HORAS,
    Math.max(6, Number(tempoInput.value) || TIMELINE_HORAS)
  );
  const { fonte, gerencia } = filtrosAtuais();
  let contagens = new Array(TIMELINE_BUCKETS).fill(0);
  let total = 0;
  let totalJanela = 0;

  if (!gerencia && distribuicaoFocos && Array.isArray(distribuicaoFocos.contagens)) {
    const serie = fonte
      ? distribuicaoFocos.por_fonte?.[fonte] || new Array(TIMELINE_BUCKETS).fill(0)
      : distribuicaoFocos.contagens;
    contagens = serie.slice(0, TIMELINE_BUCKETS);
    while (contagens.length < TIMELINE_BUCKETS) contagens.unshift(0);
    total = contagens.reduce((acc, v) => acc + Number(v || 0), 0);
    const nBucketsJanela = Math.min(
      TIMELINE_BUCKETS,
      Math.max(1, Math.round(janelaH / TIMELINE_BUCKET_H))
    );
    totalJanela = contagens
      .slice(TIMELINE_BUCKETS - nBucketsJanela)
      .reduce((acc, v) => acc + Number(v || 0), 0);
  } else {
    let base = todosFocos.filter((f) => !fonte || f.fonte === fonte);
    if (gerencia) base = focosDaGerencia(gerencia, base);

    const agora = Date.now();
    base.forEach((f) => {
      if (!f.acquisition_time) return;
      const ts = new Date(f.acquisition_time).getTime();
      if (Number.isNaN(ts)) return;
      const horas = (agora - ts) / 3600_000;
      if (horas < 0 || horas > TIMELINE_HORAS) return;
      const indiceRecente = Math.min(
        TIMELINE_BUCKETS - 1,
        Math.floor(horas / TIMELINE_BUCKET_H)
      );
      contagens[TIMELINE_BUCKETS - 1 - indiceRecente] += 1;
      total += 1;
      if (horas <= janelaH) totalJanela += 1;
    });
  }

  const maximo = Math.max(1, ...contagens);
  const largura = 400;
  const altura = 40;
  const baseY = 37;
  const topoY = 5;
  const passo = largura / TIMELINE_BUCKETS;
  const pontos = contagens.map((valor, i) => {
    const x = (i + 0.5) * passo;
    const y = baseY - (valor / maximo) * (baseY - topoY);
    return [x, y];
  });
  const linha = pontos.map(([x, y]) => `${x.toFixed(2)},${y.toFixed(2)}`).join(" ");
  const area = `0,${altura} ${linha} ${largura},${altura}`;
  const corteX = Math.min(
    largura - 0.5,
    Math.max(0.5, ((TIMELINE_HORAS - janelaH) / TIMELINE_HORAS) * largura)
  );
  const xJanela = Math.max(0, Math.min(largura, largura - (janelaH / TIMELINE_HORAS) * largura));

  timelineSvg.innerHTML = `
    <defs>
      <linearGradient id="timeline-grad" x1="0" y1="0" x2="0" y2="1">
        <stop offset="0%" class="timeline-grad-topo"/>
        <stop offset="100%" class="timeline-grad-base"/>
      </linearGradient>
      <clipPath id="timeline-clip-janela">
        <rect x="${xJanela}" y="0" width="${largura - xJanela}" height="${altura}"/>
      </clipPath>
    </defs>
    <rect x="0" y="0" width="${xJanela}" height="${altura}" class="timeline-fora"/>
    <rect x="${xJanela}" y="0" width="${largura - xJanela}" height="${altura}" class="timeline-janela"/>
    <line x1="0" y1="${baseY}" x2="${largura}" y2="${baseY}" class="timeline-base"/>
    <polygon points="${area}" class="timeline-area timeline-area-contexto"/>
    <polyline points="${linha}" class="timeline-linha timeline-linha-contexto"/>
    <g clip-path="url(#timeline-clip-janela)">
      <polygon points="${area}" class="timeline-area"/>
      <polyline points="${linha}" class="timeline-linha"/>
    </g>
    <line x1="${corteX}" y1="2" x2="${corteX}" y2="${altura}" class="timeline-corte"/>
  `;
  timelineSvg.setAttribute(
    "aria-label",
    `Distribuição de focos nas últimas ${TIMELINE_HORAS} horas; janela ativa de ${janelaH} horas com ${totalJanela} focos de ${total}`
  );
  timelineInfoEl.textContent = `${janelaH}h ativas · ${totalJanela} ${GLOSSARIO.foco.plural}`;
}

if (timelineSvg) {
  timelineSvg.addEventListener("click", (e) => {
    const rect = timelineSvg.getBoundingClientRect();
    if (rect.width <= 0) return;
    const fracao = Math.min(1, Math.max(0, (e.clientX - rect.left) / rect.width));
    const horas = Math.round(((1 - fracao) * TIMELINE_HORAS) / 6) * 6;
    const janela = Math.min(TIMELINE_HORAS, Math.max(6, horas));
    tempoInput.value = String(janela);
    janelaEl.textContent = `${janela}h`;
    aplicarFiltros();
  });
}

function alertasToGeoJSON(items) {
  return {
    type: "FeatureCollection",
    features: items
      .filter((a) => a.lat != null && a.lon != null)
      .map((a) => ({
        type: "Feature",
        geometry: { type: "Point", coordinates: [a.lon, a.lat] },
        properties: {
          id: a.id,
          uc_id: a.uc_id,
          uc_nome: a.uc_nome || "UC",
          gerencia_id: a.gerencia_id || "-",
          tipo: a.tipo,
          severidade: String(a.severidade || "").toUpperCase(),
          sev_rank: sevRank(a.severidade),
          confianca: a.confianca || "-",
          n_focos: a.n_focos || 0,
          possivel_falso_positivo: Boolean(a.possivel_falso_positivo),
          gerado_em: a.gerado_em,
        },
      })),
  };
}

function focosToGeoJSON(items) {
  return {
    type: "FeatureCollection",
    features: items
      .filter((f) => f.lat != null && f.lon != null)
      .map((f) => ({
        type: "Feature",
        geometry: { type: "Point", coordinates: [f.lon, f.lat] },
        properties: {
          id: f.id,
          fonte: f.fonte,
          confianca: f.confianca || "-",
          frp_mw: f.frp_mw ?? 0,
          raio_pixel_m: f.raio_pixel_m ?? 375,
          acquisition_time: f.acquisition_time,
        },
      })),
  };
}

function miniSerieSVG(ucId, ucNome) {
  const alertasUc = todosAlertas.filter((a) => (ucId ? a.uc_id === ucId : a.uc_nome === ucNome));
  const buckets = [0, 0, 0, 0, 0, 0, 0];
  const agora = Date.now();
  alertasUc.forEach((a) => {
    if (!a.gerado_em) return;
    const dias = Math.floor((agora - new Date(a.gerado_em).getTime()) / 86400_000);
    if (dias >= 0 && dias < 7) buckets[6 - dias] += a.n_focos || 1;
  });
  const max = Math.max(1, ...buckets);
  const bars = buckets
    .map((v, i) => {
      const h = Math.max(2, Math.round((v / max) * 28));
      const x = i * 36 + 6;
      const y = 40 - h;
      const lbl = v > 0 ? `<text x="${x + 12}" y="${y - 3}" text-anchor="middle" font-size="8.5" font-weight="700" fill="var(--texto)">${v}</text>` : "";
      return `${lbl}<rect x="${x}" y="${y}" width="24" height="${h}" rx="2" fill="var(--acento)" opacity="${v > 0 ? 0.9 : 0.2}"/>
              <text x="${x + 12}" y="52" text-anchor="middle" font-size="8" fill="var(--mudo)">-${6 - i}d</text>`;
    })
    .join("");
  return `<div class="serie-box">
    <div class="serie-titulo">Focos em alertas por dia (7d)</div>
    <svg viewBox="0 0 264 56" width="100%" height="56">${bars}</svg>
  </div>`;
}

function baixarArquivo(nome, conteudo, mime) {
  const blob = new Blob([conteudo], { type: mime });
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = nome;
  a.click();
  URL.revokeObjectURL(url);
}

function zonaDeAlerta(a) {
  return a.zona_disponivel === false
    ? "sem zoneamento cartografado"
    : `${a.zona_sigla ?? "-"} ${a.zona_texto ?? ""}`.trim();
}

// ---------------------------------------------------------------------------
// Sonda por coordenada (#66): "lat, lon" colado na busca -> onde caiu + o que
// está perto. A posição dos focos é pixel de sensor (raio_pixel_m); a incerteza
// é declarada junto da distância, nunca escondida (D-010).
// ---------------------------------------------------------------------------

const SONDA_RAIO_KM = 5;
const SONDA_HORAS = 168;

function marcarSonda(lat, lon) {
  if (!mapaPronto) return;
  const dados = {
    type: "FeatureCollection",
    features: [
      { type: "Feature", geometry: { type: "Point", coordinates: [lon, lat] }, properties: {} },
    ],
  };
  if (!map.getSource("sonda")) {
    map.addSource("sonda", { type: "geojson", data: dados });
    map.addLayer({
      id: "sonda-anel",
      type: "circle",
      source: "sonda",
      paint: {
        "circle-radius": 9,
        "circle-color": "transparent",
        "circle-stroke-color": "#0ea5e9",
        "circle-stroke-width": 2,
        "circle-stroke-opacity": 0.95,
      },
    });
    map.addLayer({
      id: "sonda-ponto",
      type: "circle",
      source: "sonda",
      paint: {
        "circle-radius": 3.5,
        "circle-color": "#0ea5e9",
        "circle-stroke-color": "#ffffff",
        "circle-stroke-width": 1.5,
      },
    });
  } else {
    map.getSource("sonda").setData(dados);
  }
}

function linhaOndeCaiu(dados) {
  const partes = [];
  partes.push(
    `<div class="entrega-item"><span>Município</span><span>${dados.municipio ?? "-"}</span></div>`,
  );
  if (dados.uc) {
    const posicao = dados.uc.contida
      ? dados.uc.nome
      : `${dados.uc.nome} · ${fmtDistancia(dados.uc.distancia_m)}`;
    partes.push(`<div class="entrega-item"><span>UC</span><span>${posicao}</span></div>`);
    if (dados.uc.gerencia_id) {
      partes.push(`<div class="entrega-item"><span>Gerência</span><span>${dados.uc.gerencia_id}</span></div>`);
    }
  }
  for (const z of dados.zonas ?? []) {
    const texto = `${z.sigla ?? ""} ${z.zona ?? ""}`.trim();
    partes.push(
      `<div class="entrega-item" title="${z.unidade_origem ?? ""}"><span>Zona</span><span>${texto || "-"}</span></div>`,
    );
  }
  return partes.join("");
}

function linhaFocoSonda(f) {
  const hora = fmtData(f.acquisition_time);
  const incerteza = f.raio_pixel_m != null ? ` · ±${Math.round(f.raio_pixel_m)} m` : "";
  const satelite = [f.fonte, f.satelite_codigo].filter(Boolean).join(" ");
  return `<div class="entrega-item"><span>${satelite} · ${f.dia_noite ?? ""}</span><span>${fmtDistancia(f.distancia_m)}${incerteza} · ${hora}</span></div>`;
}

function mostrarSonda(dados) {
  const { lat, lon } = dados.coordenada;
  const fichaCoord = `${lat.toFixed(6)}, ${lon.toFixed(6)}`;
  const utm = toUTM(lat, lon);
  const focos = dados.focos ?? [];
  const alertas = dados.alertas ?? [];

  const focosBloco =
    focos.length === 0
      ? `<div class="entrega-item"><span>janela ${dados.horas}h · raio ${dados.raio_km} km</span><span>nenhum foco</span></div>`
      : focos.map(linhaFocoSonda).join("");
  const alertasBloco =
    alertas.length === 0
      ? `<div class="entrega-item"><span>janela ${dados.horas}h</span><span>nenhum alerta</span></div>`
      : alertas
          .map((a) => {
            const meta = SEV_META[a.severidade];
            return `<button class="entrega-item sonda-alerta" type="button" data-alerta-id="${a.id}" aria-label="${a.uc_nome ?? ""}, ${meta?.label ?? a.severidade ?? ""}, a ${fmtDistancia(a.distancia_m)}"><span>${meta?.ico ?? ""} ${a.uc_nome ?? a.id} · ${a.n_focos ?? 0} ${a.n_focos === 1 ? "foco" : "focos"}</span><span>${fmtDistancia(a.distancia_m)} · ${fmtData(a.gerado_em)}</span></button>`;
          })
          .join("");

  detalheEl.innerHTML = `
    <div class="detalhe-cabecalho">
      <div class="detalhe-titulo">Coordenada</div>
      <div class="detalhe-sub" id="sonda-coordenada">${fichaCoord} · ${utm}</div>
    </div>
    <div class="serie-box"><div class="serie-titulo">Onde caiu</div>${linhaOndeCaiu(dados)}</div>
    <div class="serie-box">
      <div class="serie-titulo">Focos próximos</div>
      <div class="lote-export sonda-export" id="sonda-export" ${focos.length === 0 ? "hidden" : ""}>
        <button class="btn-lote" id="sonda-export-txt" type="button" aria-label="Exportar focos próximos em lote, ficha txt" title="Lote (.txt)">txt</button>
        <button class="btn-lote" id="sonda-export-geojson" type="button" aria-label="Exportar focos próximos em lote, GeoJSON" title="Lote (GeoJSON)">geojson</button>
        <button class="btn-lote" id="sonda-export-kml" type="button" aria-label="Exportar focos próximos em lote, KML" title="Lote (KML)">kml</button>
      </div>
      ${focosBloco}
    </div>
    <div class="serie-box"><div class="serie-titulo">Alertas próximos</div>${alertasBloco}</div>
  `;

  detalheEl.querySelectorAll(".sonda-alerta").forEach((botao) => {
    botao.addEventListener("click", () => {
      const alvo = todosAlertas.find((a) => a.id === botao.dataset.alertaId);
      if (alvo) mostrarDetalheAlerta(alvo, { zoom: 11 });
    });
  });
  if (focos.length > 0) {
    for (const ext of ["txt", "geojson", "kml"]) {
      document.getElementById(`sonda-export-${ext}`)?.addEventListener("click", () => exportarFocosSonda(dados, ext));
    }
  }
}

async function rodarSonda(coord) {
  if (window.innerWidth <= 980) abrirPainelDir();
  detalheEl.innerHTML = `
    <div class="detalhe-cabecalho">
      <div class="detalhe-titulo">Coordenada</div>
      <div class="vazio">buscando proximidade...</div>
    </div>`;
  try {
    const resposta = await fetch(
      `${API}/proximidade?lat=${coord.lat}&lon=${coord.lon}&raio_km=${SONDA_RAIO_KM}&horas=${SONDA_HORAS}`,
    );
    if (!resposta.ok) throw new Error(`status ${resposta.status}`);
    const dados = await resposta.json();
    marcarSonda(coord.lat, coord.lon);
    if (mapaPronto) map.flyTo({ center: [coord.lon, coord.lat], zoom: 10.5, duration: 800 });
    mostrarSonda(dados);
  } catch {
    detalheEl.innerHTML = `
      <div class="detalhe-cabecalho">
        <div class="detalhe-titulo">Coordenada</div>
        <div class="vazio">análise de proximidade indisponível</div>
      </div>`;
  }
}

function fmtDistancia(metros) {
  if (metros == null) return "-";
  return metros < 1000 ? `${Math.round(metros)} m` : `${(metros / 1000).toFixed(1)} km`;
}

function slugSonda(dados) {
  const { lat, lon } = dados.coordenada;
  return `${lat.toFixed(6)}_${lon.toFixed(6)}`;
}

function linhaFocoExport(f) {
  return [
    `NGEO / IDEFLOR-Bio - FOCO (SONDA)`,
    `FONTE: ${f.fonte}${f.satelite_codigo ? ` (${f.satelite_codigo})` : ""}`,
    `DATA/HORA: ${fmtData(f.acquisition_time)}`,
    `DIA/NOITE: ${f.dia_noite ?? "-"}`,
    `CONFIANCA: ${f.confianca ?? "-"} (crua: ${f.confianca_crua ?? "-"})`,
    `DECIMAL: ${f.lat}, ${f.lon}`,
    `UTM SIRGAS 2000: ${toUTM(f.lat, f.lon)}`,
    `POSICAO: pixel de sensor ±${Math.round(f.raio_pixel_m ?? 0)} m`,
    `DISTANCIA DA REFERENCIA: ${fmtDistancia(f.distancia_m)}`,
  ].join("\n");
}

function exportarFocosSonda(dados, ext) {
  const focos = dados.focos ?? [];
  if (focos.length === 0) return;
  const nome = `focos_proximos_${slugSonda(dados)}`;
  if (ext === "txt") {
    const cabecalho = [
      `NGEO / IDEFLOR-Bio - FOCOS PROXIMOS DA COORDENADA`,
      `REFERENCIA: ${dados.coordenada.lat}, ${dados.coordenada.lon}`,
      `RAIO: ${dados.raio_km} km · JANELA: ${dados.horas} h · ${focos.length} focos`,
    ].join("\n");
    const sep = "-".repeat(28);
    baixarArquivo(`${nome}.txt`, `${cabecalho}\n\n${focos.map(linhaFocoExport).join(`\n\n${sep}\n\n`)}`, "text/plain;charset=utf-8");
  } else if (ext === "geojson") {
    const fc = {
      type: "FeatureCollection",
      features: focos.map((f) => ({
        type: "Feature",
        geometry: { type: "Point", coordinates: [f.lon, f.lat] },
        properties: { ...f, distancia_m: f.distancia_m, raio_pixel_m: f.raio_pixel_m },
      })),
    };
    baixarArquivo(`${nome}.geojson`, JSON.stringify(fc, null, 2), "application/geo+json");
  } else if (ext === "kml") {
    const placemarks = focos
      .map((f) => {
        const desc = [
          `Fonte: ${f.fonte}${f.satelite_codigo ? ` (${f.satelite_codigo})` : ""}`,
          `Data/hora: ${fmtData(f.acquisition_time)}`,
          `Dia/noite: ${f.dia_noite ?? "-"}`,
          `Confiança: ${f.confianca ?? "-"} (crua: ${f.confianca_crua ?? "-"})`,
          `Posição: pixel de sensor ±${Math.round(f.raio_pixel_m ?? 0)} m`,
          `Decimal: ${f.lat}, ${f.lon}`,
          `UTM SIRGAS 2000: ${toUTM(f.lat, f.lon)}`,
          `Distância da referência: ${fmtDistancia(f.distancia_m)}`,
        ].join("\n");
        return `<Placemark>
      <name>${escXml(`${f.fonte}${f.satelite_codigo ? ` ${f.satelite_codigo}` : ""}`)}</name>
      <description>${escXml(desc)}</description>
      <Point><coordinates>${f.lon},${f.lat},0</coordinates></Point>
    </Placemark>`;
      })
      .join("\n    ");
    const kml = `<?xml version="1.0" encoding="UTF-8"?>
<kml xmlns="http://www.opengis.net/kml/2.2">
  <Document>
    <name>${escXml(`Focos próximos - ${slugSonda(dados)}`)}</name>
    ${placemarks}
  </Document>
</kml>`;
    baixarArquivo(`${nome}.kml`, kml, "application/vnd.google-earth.kml+xml");
  }
}

function linhaDnbrFicha(dnbr) {
  const s = dnbr?.severidade ?? (dnbr?.total_queimado_ha != null ? dnbr : null);
  if (!s) return "AREA QUEIMADA (dNBR): sem avaliacao";
  const origem =
    dnbr.origem === "simulado"
      ? "estimativa analitica"
      : `GEE (${dnbr.satelite ?? "Sentinel-2"})`;
  return [
    `AREA QUEIMADA (dNBR): ${s.total_queimado_ha} ha · pred. ${s.severidade_predominante} (max ${s.dnbr_max}) · alta ${s.alta_ha} ha / mod-alta ${s.moderada_alta_ha} ha`,
    `ORIGEM dNBR: ${origem}`,
  ].join("\n");
}

function fichaAlerta(a, dnbr) {
  return [
    `NGEO / IDEFLOR-Bio - FICHA DE ALERTA`,
    `ID: ${a.id}`,
    `DATA/HORA: ${fmtData(a.gerado_em)}`,
    `GERENCIA: ${a.gerencia_id ?? "-"}`,
    `UC: ${a.uc_nome ?? "-"}`,
    `MUNICIPIO: ${a.municipio ?? "-"} (IBGE)`,
    `ZONA (VERBATIM): ${zonaDeAlerta(a)}`,
    `TIPO: ${a.tipo ?? "-"}`,
    `SEVERIDADE: ${a.severidade ?? "-"}`,
    `CONFIANCA: ${a.confianca ?? "-"} (possivel_falso_positivo=${Boolean(a.possivel_falso_positivo)})`,
    `FOCOS: ${a.n_focos ?? 0}`,
    `FONTES: ${(a.fontes || []).map(labelFonte).join(", ") || "-"}`,
    `ATRIBUICAO: ${atribuicoesFontes(a.fontes)}`,
    `DECIMAL: ${fmtDecimal(a.lat, a.lon) ?? "-"}`,
    `UTM SIRGAS 2000: ${a.lat != null && a.lon != null ? toUTM(Number(a.lat), Number(a.lon)) : "-"}`,
    linhaDnbrFicha(dnbr),
  ].join("\n");
}

function escXml(v) {
  return String(v ?? "").replace(/[<>&'"]/g, (c) => ({ "<": "&lt;", ">": "&gt;", "&": "&amp;", "'": "&apos;", '"': "&quot;" }[c]));
}

function kmlPlacemark(a, linhaDnbrExtra = "") {
  const coords = a.lat != null && a.lon != null ? `${a.lon},${a.lat},0` : "";
  const desc = [
    `Gerência: ${a.gerencia_id ?? "-"}`,
    `Município: ${a.municipio ?? "-"}`,
    `Posição: ${labelTipo(a.tipo)}`,
    `Severidade: ${a.severidade ?? "-"}`,
    `Confiança: ${labelConf(a.confianca)}`,
    `Focos: ${a.n_focos ?? 0}`,
    `Fontes: ${(a.fontes || []).map(labelFonte).join(", ") || "-"}`,
    `Zona: ${zonaDeAlerta(a)}`,
    linhaDnbrExtra || "Área queimada dNBR: sem avaliação",
    `Detectado: ${fmtData(a.gerado_em)}`,
    `UTM: ${toUTM(a.lat, a.lon)}`,
  ].join("\n");
  return `<Placemark>
      <name>${escXml(`${a.uc_nome ?? "UC"} (${a.severidade ?? "-"})`)}</name>
      <description>${escXml(desc)}</description>
      ${coords ? `<Point><coordinates>${coords}</coordinates></Point>` : ""}
    </Placemark>`;
}

function featureAlerta(a) {
  return {
    type: "Feature",
    geometry:
      a.lat != null && a.lon != null
        ? { type: "Point", coordinates: [a.lon, a.lat] }
        : null,
    properties: a,
  };
}

function slugRecorte() {
  const partes = [estadoFiltros.municipio, estadoFiltros.gerencia, estadoFiltros.severidade, estadoFiltros.tipo, estadoFiltros.fonte]
    .filter(Boolean)
    .map((p) =>
      String(p)
        .normalize("NFD")
        .replace(/[\u0300-\u036f]/g, "")
        .toLowerCase()
        .replace(/[^a-z0-9]+/g, "-")
        .replace(/^-+|-+$/g, ""),
    );
  return partes.length ? partes.join("-") : "recorte";
}

async function carregarDnbrLote(alertas) {
  const ids = alertas.slice(0, 50).map((a) => a.id);
  if (ids.length === 0) return {};
  try {
    const resposta = await fetch(`${API}/dnbr/resumo?ids=${encodeURIComponent(ids.join(","))}`);
    if (!resposta.ok) return {};
    const linhas = await resposta.json();
    return Object.fromEntries(
      (Array.isArray(linhas) ? linhas : []).filter((x) => x?.dnbr).map((x) => [x.alerta_id, x.dnbr]),
    );
  } catch {
    return {};
  }
}

function linhaDnbrKml(dnbr) {
  const s = dnbr?.severidade ?? (dnbr?.total_queimado_ha != null ? dnbr : null);
  if (!s) return "Área queimada dNBR: sem avaliação";
  const origem =
    dnbr.origem === "simulado" ? "estimativa analítica" : `GEE (${dnbr.satelite ?? "Sentinel-2"})`;
  return `Área queimada dNBR: ${s.total_queimado_ha} ha · pred. ${s.severidade_predominante} (máx ${s.dnbr_max}) · alta ${s.alta_ha} ha / mod-alta ${s.moderada_alta_ha} ha · origem: ${origem}`;
}

async function exportarLote(ext) {
  const alertas = filtrarAlertas(todosAlertas, filtrosAtuais());
  if (alertas.length === 0) return;
  const dnbrPorId = await carregarDnbrLote(alertas);
  const nome = `alertas_${slugRecorte()}`;
  if (ext === "txt") {
    const sep = "-".repeat(28);
    baixarArquivo(
      `${nome}.txt`,
      alertas.map((a) => fichaAlerta(a, dnbrPorId[a.id])).join(`\n\n${sep}\n\n`),
      "text/plain;charset=utf-8",
    );
  } else if (ext === "geojson") {
    const fc = {
      type: "FeatureCollection",
      features: alertas
        .map((a) => ({ ...featureAlerta(a), properties: { ...a, dnbr: dnbrPorId[a.id] ?? null } }))
        .filter((f) => f.geometry != null),
    };
    baixarArquivo(`${nome}.geojson`, JSON.stringify(fc, null, 2), "application/geo+json");
  } else if (ext === "kml") {
    const kml = `<?xml version="1.0" encoding="UTF-8"?>
<kml xmlns="http://www.opengis.net/kml/2.2">
  <Document>
    <name>${escXml(`Alertas NGEO - ${slugRecorte()}`)}</name>
    ${alertas.map((a) => kmlPlacemark(a, linhaDnbrKml(dnbrPorId[a.id]))).join("\n    ")}
  </Document>
</kml>`;
    baixarArquivo(`${nome}.kml`, kml, "application/vnd.google-earth.kml+xml");
  }
}

const NOMES_SOCIAIS_FEATURES = {
  chuva_30d_mm: "Déficit de Chuva",
  dist_concessao_m: "Proximidade de Concessões",
  lst_dia_c: "Temperatura da Superfície",
  dist_borda_uc_m: "Proximidade da Borda",
  frac_floresta: "Cobertura Florestal Nativa",
  vpd_kpa: "Secura do Ar (VPD)",
  declividade_deg: "Declividade do Terreno",
  frac_pastagem_arbustiva: "Pastagem / Veg. Fina",
  nuvem_fracao_30d: "Cobertura de Nuvens",
  dist_deter_60d_m: "Desmatamento Recente (DETER)",
  dist_pastagem_m: "Proximidade de Pastagem",
  dist_estradas_m: "Proximidade de Estradas e Ramais",
  tempo_desde_fogo_anos: "Tempo desde a Última Queima",
  frac_sobreposicao_car: "Sobreposição com Imóveis Rurais (CAR)",
};

function formatarShapRows(drivers) {
  if (!drivers || drivers.length === 0) return "";
  const maxShap = Math.max(...drivers.map((d) => Math.abs(Number(d.mean_shap) || 0)), 0.5);
  return drivers
    .map((d) => {
      const val = Number(d.mean_shap) || 0;
      const pct = Math.min(100, Math.max(8, Math.round((Math.abs(val) / maxShap) * 100)));
      const sinal = val >= 0 ? "+" : "";
      const rotuloAmigavel = NOMES_SOCIAIS_FEATURES[d.feature] || d.feature;
      return `
        <div class="shap-driver-row">
          <div class="shap-driver-header">
            <span class="shap-feat-nome" title="${d.feature} (código técnico)">${rotuloAmigavel}</span>
            <span class="shap-feat-val">${sinal}${val.toFixed(3)}</span>
          </div>
          <div class="shap-bar-bg"><div class="shap-bar-fill" style="width: ${pct}%"></div></div>
        </div>`;
    })
    .join("");
}

function rotuloValidadeRisco(data) {
  const ate = data?.validade_ate;
  if (!ate) return "";
  const isoAte = String(ate).slice(0, 10);
  const formatar = (iso) => {
    const [ano, mes, dia] = String(iso).slice(0, 10).split("-");
    return dia && mes && ano ? `${dia}/${mes}/${ano}` : String(iso);
  };
  const [ano, mes, dia] = isoAte.split("-").map(Number);
  const fimDoDia = new Date(ano, (mes || 1) - 1, dia || 1, 23, 59, 59);
  const vencido =
    data?.validade_status != null
      ? data.validade_status === "vencido"
      : Date.now() > fimDoDia.getTime();
  const referencia = data?.ref_date ? `Retrato de ${formatar(data.ref_date)}` : "Retrato do modelo";
  return vencido
    ? `<div class="risco-validade vencida">${referencia} · validade vencida em ${formatar(isoAte)}</div>`
    : `<div class="risco-validade">${referencia} · válido até ${formatar(isoAte)}</div>`;
}

function mostrarDetalheAlerta(a, opcoes = {}) {
  alertaAtivoId = a.id;
  if (window.innerWidth <= 980) abrirPainelDir();
  if (mapaPronto) atualizarSelecaoMapa(a.id);
  if (mapaPronto && map.getLayer("ucs-selecionada")) {
    map.setFilter("ucs-selecionada", ["==", ["get", "id"], -1]);
  }
  ucSelecionadaId = null;
  if (mapaPronto) {
    if (map.getSource("propagacao")) map.getSource("propagacao").setData(emptyFC());
    if (map.getSource("dnbr")) map.getSource("dnbr").setData(emptyFC());
  }
  renderLista();
  const m = sevMeta(a.severidade);
  const zonaTexto = a.zona_disponivel === false
    ? "sem zoneamento cartografado"
    : `${a.zona_sigla ?? "-"} ${a.zona_texto ?? ""}`.trim();
  const fpTag = a.possivel_falso_positivo ? `<span class="badge-fp">${ROTULOS.sinalIsolado}</span>` : "";
  const decimal = fmtDecimal(a.lat, a.lon);
  const utm = decimal ? toUTM(Number(a.lat), Number(a.lon)) : null;

  detalheEl.innerHTML = `
    <div class="detalhe-titulo">${a.uc_nome ?? "UC"}</div>
    <div class="detalhe-grid">
      <div class="kpi">
        <div class="kpi-lbl">Severidade</div>
        <div class="kpi-val" data-sev="${sevKey(a.severidade)}">${m.ico} ${m.label}</div>
      </div>
      <div class="kpi">
        <div class="kpi-lbl">Focos</div>
        <div class="kpi-val">${a.n_focos ?? 0}</div>
      </div>
    </div>
    <div class="detalhe-linha"><span>Gerência</span><strong>${a.gerencia_id ?? "-"}</strong></div>
    <div class="detalhe-linha"><span>Município</span><strong>${a.municipio ?? "-"}</strong></div>
    <div class="detalhe-linha"><span>Posição</span><strong>${labelTipo(a.tipo)}</strong></div>
    <div class="detalhe-linha"><span>Confiança</span><strong>${labelConf(a.confianca)} ${fpTag}</strong></div>
    <div class="detalhe-linha"><span>Fontes</span><strong>${(a.fontes || []).map(labelFonte).join(", ") || "-"}</strong></div>
    <div class="detalhe-linha"><span>Atribuição</span><strong>${atribuicoesFontes(a.fontes)}</strong></div>
    <div class="detalhe-linha"><span>Zona</span><strong>${zonaTexto}</strong></div>
    <div class="detalhe-linha"><span>Detectado em</span><strong>${fmtData(a.gerado_em)}</strong></div>
    <div class="detalhe-linha"><span>Decimal</span><strong>${decimal ?? "-"}${decimal ? ` ${botaoCopiar(decimal)}` : ""}</strong></div>
    <div class="detalhe-linha"><span>UTM</span><strong>${utm ?? "-"}${utm ? ` ${botaoCopiar(utm)}` : ""}</strong></div>
    ${miniSerieSVG(a.uc_id, a.uc_nome)}
    <div class="entregas-box" id="risco-shap-box">
      <div class="serie-titulo">Risco ignição (SHAP local)</div>
      <div class="vazio">carregando...</div>
    </div>
    <div class="entregas-box" id="propagacao-box">
      <div class="serie-titulo">Nowcast propagação (Frente B)</div>
      <div class="vazio">carregando...</div>
    </div>
    <div class="entregas-box" id="dnbr-box">
      <div class="serie-titulo">Área queimada dNBR (Fase F8)</div>
      <div class="vazio">carregando...</div>
    </div>
    <div class="entregas-box" id="entregas-box">
      <div class="serie-titulo">Entregas registradas</div>
      <div class="vazio">carregando...</div>
    </div>
    ${a.lat != null && a.lon != null ? `<button class="btn-foco" id="btn-centralizar" type="button">Centralizar no mapa</button>` : ""}
    <div class="acoes-export">
      <button class="btn-foco" id="btn-export-txt" type="button">Ficha (.txt)</button>
      <button class="btn-foco" id="btn-export-geojson" type="button">GeoJSON</button>
      <button class="btn-foco" id="btn-export-kml" type="button">KML</button>
      <button class="btn-foco" id="btn-export-dnbr" type="button">Laudo dNBR</button>
    </div>
  `;

  const shapBox = document.getElementById("risco-shap-box");
  if (a.uc_id != null) {
    fetch(`${API}/risco/ucs/${a.uc_id}`)
      .then((r) => (r.ok ? r.json() : null))
      .then((data) => {
        const drivers = data?.top_drivers || [];
        if (drivers.length === 0) {
          shapBox.innerHTML = `<div class="serie-titulo">Risco ignição (SHAP local)</div><div class="vazio">indisponível</div>`;
          return;
        }
        shapBox.innerHTML =
          `<div class="serie-titulo">Risco ignição (SHAP · ${data.versao_modelo ?? "v1"})</div>` +
          rotuloValidadeRisco(data) +
          formatarShapRows(drivers);
      })
      .catch(() => {
        shapBox.innerHTML = `<div class="serie-titulo">Risco ignição (SHAP local)</div><div class="vazio">indisponível</div>`;
      });
  } else {
    shapBox.innerHTML = `<div class="serie-titulo">Risco ignição (SHAP local)</div><div class="vazio">-</div>`;
  }

  const propBox = document.getElementById("propagacao-box");
  if (a.lat != null && a.lon != null) {
    fetch(`${API}/alertas/${a.id}/propagacao`)
      .then((r) => (r.ok ? r.json() : null))
      .then((data) => {
        if (!data || !data.horizontes || data.horizontes.length === 0) {
          propBox.innerHTML = `<div class="serie-titulo">Nowcast propagação (Frente B)</div><div class="vazio">indisponível</div>`;
          return;
        }
        if (mapaPronto && map.getSource("propagacao")) {
          map.getSource("propagacao").setData(data.geojson || emptyFC());
        }
        const v = data.vento || {};
        propBox.innerHTML =
          `<div class="serie-titulo">Projeção 6–24 h (${v.velocidade_ms ?? 3.5} m/s · az ${v.azimute_propagacao_deg ?? 270}°)</div>` +
          data.horizontes
            .map((h) => {
              const tagUc = h.atinge_uc ? ` · <span style="color:#ef4444;font-weight:600">atinge ${h.uc_nome || "UC"}</span>` : "";
              return `<div class="entrega-item"><span>${h.horas} h (+${h.dist_frontal_km} km)</span><span>${h.area_ha} ha${tagUc}</span></div>`;
            })
            .join("");
      })
      .catch(() => {
        propBox.innerHTML = `<div class="serie-titulo">Nowcast propagação (Frente B)</div><div class="vazio">indisponível</div>`;
      });
  } else {
    propBox.innerHTML = `<div class="serie-titulo">Nowcast propagação (Frente B)</div><div class="vazio">sem coordenadas</div>`;
  }

  const dnbrBox = document.getElementById("dnbr-box");
  let dnbrRelatorioTexto = "";
  let dnbrAtual = null;
  if (a.lat != null && a.lon != null) {
    fetch(`${API}/alertas/${a.id}/dnbr`)
      .then((r) => (r.ok ? r.json() : null))
      .then((data) => {
        if (!data || !data.severidade) {
          dnbrBox.innerHTML = `<div class="serie-titulo">Área queimada dNBR (Fase F8)</div><div class="vazio">indisponível</div>`;
          return;
        }
        dnbrAtual = data;
        dnbrRelatorioTexto = data.relatorio_texto || "";
        if (mapaPronto && map.getSource("dnbr") && data.geojson_cicatriz) {
          map.getSource("dnbr").setData(data.geojson_cicatriz);
        }
        const s = data.severidade;
        const rotuloDnbr =
          data.origem === "simulado" ? "estimativa analítica" : (data.satelite ?? "Sentinel-2");
        dnbrBox.innerHTML =
          `<div class="serie-titulo">Área queimada dNBR (${rotuloDnbr})</div>` +
          `<div class="entrega-item"><span>Total queimado</span><strong style="color:#ef4444">${s.total_queimado_ha} ha</strong></div>` +
          `<div class="entrega-item"><span>Severidade pred.</span><span>${s.severidade_predominante} (máx ${s.dnbr_max})</span></div>` +
          `<div class="entrega-item"><span>Alta / Mod-alta</span><span>${s.alta_ha} ha / ${s.moderada_alta_ha} ha</span></div>`;
      })
      .catch(() => {
        dnbrBox.innerHTML = `<div class="serie-titulo">Área queimada dNBR (Fase F8)</div><div class="vazio">indisponível</div>`;
      });
  } else {
    dnbrBox.innerHTML = `<div class="serie-titulo">Área queimada dNBR (Fase F8)</div><div class="vazio">sem coordenadas</div>`;
  }

  fetch(`${API}/alertas/${a.id}/entregas`)
    .then((r) => r.json())
    .then((rows) => {
      const box = document.getElementById("entregas-box");
      if (!box) return;
      if (!Array.isArray(rows) || rows.length === 0) {
        box.innerHTML = `<div class="serie-titulo">Entregas registradas</div><div class="vazio">nenhuma entrega registrada</div>`;
        return;
      }
      const itens = rows
        .map((e) => `<div class="entrega-item"><span>${e.canal} (${e.status})</span><span>${fmtData(e.enviado_em)}</span></div>`)
        .join("");
      box.innerHTML = `<div class="serie-titulo">Entregas registradas</div>${itens}`;
    })
    .catch(() => {
      const box = document.getElementById("entregas-box");
      if (box) box.innerHTML = `<div class="serie-titulo">Entregas registradas</div><div class="vazio">indisponível</div>`;
    });

  const btn = document.getElementById("btn-centralizar");
  if (btn) {
    btn.addEventListener("click", () => map.flyTo({ center: [a.lon, a.lat], zoom: 10 }));
  }

  document.getElementById("btn-export-txt").addEventListener("click", () => {
    baixarArquivo(`alerta_${a.id}.txt`, fichaAlerta(a, dnbrAtual), "text/plain;charset=utf-8");
  });

  document.getElementById("btn-export-geojson").addEventListener("click", () => {
    const fc = {
      type: "FeatureCollection",
      features: a.lat != null && a.lon != null ? [featureAlerta(a)] : [],
    };
    baixarArquivo(`alerta_${a.id}.geojson`, JSON.stringify(fc, null, 2), "application/geo+json");
  });

  document.getElementById("btn-export-kml").addEventListener("click", () => {
    const kml = `<?xml version="1.0" encoding="UTF-8"?>
<kml xmlns="http://www.opengis.net/kml/2.2">
  <Document>
    <name>${escXml(a.uc_nome ?? "Alerta NGEO")}</name>
    ${kmlPlacemark(a)}
  </Document>
</kml>`;
    baixarArquivo(`alerta_${a.id}.kml`, kml, "application/vnd.google-earth.kml+xml");
  });

  const btnExportDnbr = document.getElementById("btn-export-dnbr");
  if (btnExportDnbr) {
    btnExportDnbr.addEventListener("click", () => {
      if (dnbrRelatorioTexto) {
        baixarArquivo(`laudo_dnbr_${a.id}.txt`, dnbrRelatorioTexto, "text/plain;charset=utf-8");
      } else {
        fetch(`${API}/alertas/${a.id}/dnbr/relatorio`)
          .then((r) => (r.ok ? r.text() : Promise.reject(new Error("status " + r.status))))
          .then((txt) => baixarArquivo(`laudo_dnbr_${a.id}.txt`, txt, "text/plain;charset=utf-8"))
          .catch(() => alert("Relatório dNBR não disponível"));
      }
    });
  }

  if (a.lat != null && a.lon != null) {
    map.flyTo({
      center: [a.lon, a.lat],
      zoom: opcoes.zoom ?? 9,
      duration: opcoes.duration ?? 1000,
    });
  }
}

function mostrarDetalheFoco(f) {
  if (window.innerWidth <= 980) abrirPainelDir();
  const lat = f.lat != null ? Number(f.lat) : null;
  const lon = f.lon != null ? Number(f.lon) : null;
  const frp = f.frp_mw != null && Number(f.frp_mw) > 0 ? `${Number(f.frp_mw).toFixed(1)} MW` : "-";
  const decimal = fmtDecimal(lat, lon);
  const utm = decimal ? toUTM(lat, lon) : null;
  detalheEl.innerHTML = `
    <div class="detalhe-titulo">Foco de calor</div>
    <div class="detalhe-grid">
      <div class="kpi">
        <div class="kpi-lbl">FRP</div>
        <div class="kpi-val">${frp}</div>
      </div>
      <div class="kpi">
        <div class="kpi-lbl">Incerteza</div>
        <div class="kpi-val">±${Math.round(Number(f.raio_pixel_m) || 375)} m</div>
      </div>
    </div>
    <div class="detalhe-linha"><span>Fonte</span><strong>${labelFonte(f.fonte)}</strong></div>
    <div class="detalhe-linha"><span>Confiança</span><strong>${labelConf(f.confianca)}</strong></div>
    <div class="detalhe-linha"><span>Data / Hora</span><strong>${fmtData(f.acquisition_time)}</strong></div>
    <div class="detalhe-linha"><span>Decimal</span><strong>${decimal ?? "-"}${decimal ? ` ${botaoCopiar(decimal)}` : ""}</strong></div>
    <div class="detalhe-linha"><span>UTM</span><strong>${utm ?? "-"}${utm ? ` ${botaoCopiar(utm)}` : ""}</strong></div>
  `;
}

function mostrarDetalheUc({ id, nome, gerencia }) {
  if (window.innerWidth <= 980) abrirPainelDir();
  const janelaH = Number(tempoInput.value) || 168;
  const alertasUc = todosAlertas.filter((a) =>
    id != null ? String(a.uc_id) === String(id) : a.uc_nome === nome
  );
  const focos24h = alertasUc
    .filter((a) => a.gerado_em && Date.now() - new Date(a.gerado_em).getTime() <= 86400_000)
    .reduce((acc, a) => acc + (a.n_focos || 0), 0);

  alertaAtivoId = null;
  ucSelecionadaId = id != null ? Number(id) : null;
  if (mapaPronto && map.getLayer("ucs-selecionada")) {
    map.setFilter("ucs-selecionada", ["==", ["get", "id"], id != null ? Number(id) : -1]);
  }
  if (mapaPronto) atualizarSelecaoMapa("");
  renderLista();

  const statusPreservada =
    alertasUc.length === 0
      ? `<div class="uc-status-preservada">Sem focos ativos nas últimas ${janelaH}h</div>`
      : "";

  detalheEl.innerHTML = `
    <div class="detalhe-titulo">${nome ?? "UC"}</div>
    ${statusPreservada}
    <div class="detalhe-grid">
      <div class="kpi"><div class="kpi-lbl">Alertas (7d)</div><div class="kpi-val">${alertasUc.length}</div></div>
      <div class="kpi"><div class="kpi-lbl">Focos (24h)</div><div class="kpi-val">${focos24h}</div></div>
    </div>
    <div class="detalhe-linha"><span>ID</span><strong>${id ?? "-"}</strong></div>
    <div class="detalhe-linha"><span>Gerência</span><strong>${gerencia ?? "-"}</strong></div>
    ${miniSerieSVG(id, nome)}
    <div class="entregas-box" id="uc-risco-shap-box">
      <div class="serie-titulo">Risco ignição preventivo (SHAP local)</div>
      <div class="vazio">carregando...</div>
    </div>
  `;

  const riscoBox = document.getElementById("uc-risco-shap-box");
  if (id == null) {
    riscoBox.innerHTML =
      `<div class="serie-titulo">Risco ignição preventivo (SHAP local)</div>` +
      `<div class="vazio">perfil preventivo não modelado para esta unidade</div>`;
    return;
  }

  const renderizarRisco = (data) => {
    const box = document.getElementById("uc-risco-shap-box");
    if (!box) return;
    const drivers = data?.top_drivers || [];
    const faixa = faixaRiscoMeta(data?.faixa_atual);
    const faixaHtml = faixa
      ? `<div class="risco-faixa" style="color:${faixa.cor}"><i class="risco-ico">${faixa.ico}</i> ${faixa.label}</div>`
      : "";
    const titulo = `<div class="serie-titulo">Risco ignição preventivo (SHAP local)</div>`;
    if (drivers.length === 0) {
      box.innerHTML =
        titulo + faixaHtml + rotuloValidadeRisco(data) +
        `<div class="vazio">perfil preventivo não modelado para esta unidade</div>`;
      return;
    }
    box.innerHTML = titulo + faixaHtml + rotuloValidadeRisco(data) + formatarShapRows(drivers);
  };

  fetch(`${API}/risco/ucs/${id}`)
    .then((r) => (r.ok ? r.json() : null))
    .then(renderizarRisco)
    .catch(() => renderizarRisco(null));
}

function renderLista() {
  const filtrados = filtrarAlertas(todosAlertas, filtrosAtuais());
  contagemEl.textContent = String(filtrados.length);
  if (abrirEsqTxtEl) abrirEsqTxtEl.textContent = `Alertas (${filtrados.length})`;

  listaEl.innerHTML = "";
  if (filtrados.length === 0) {
    const quando = atualizadoEm ? `atualizado ${horaCurta(atualizadoEm)}` : "aguardando resposta da API";
    listaEl.innerHTML = estadoLista({ titulo: ROTULOS.semAlertas, texto: `${filtrosAtuais().horas}h · ${quando}` });
    return;
  }
  filtrados.forEach((a) => {
    const m = sevMeta(a.severidade);
    const horasAtras = a.gerado_em
      ? (Date.now() - new Date(a.gerado_em).getTime()) / 3600_000
      : Infinity;
    const recente = Number.isFinite(horasAtras) && horasAtras >= 0 && horasAtras <= 3;
    const el = document.createElement("div");
    el.className = `alerta-item${a.id === alertaAtivoId ? " ativo" : ""}${recente ? " alerta-recente" : ""}`;
    el.dataset.alertaId = String(a.id);
    el.dataset.sev = sevKey(a.severidade);
    el.innerHTML = `
      <div class="alerta-cab">
        <span class="badge-sev" data-sev="${sevKey(a.severidade)}">${m.ico} ${m.label}</span>
        <span class="alerta-tags">
          ${recente ? `<span class="badge-recente">recente</span>` : ""}
          ${a.tipo === "PROPAGACAO" ? `<span class="badge-propagacao">avanço previsto</span>` : ""}
          ${a.possivel_falso_positivo ? `<span class="badge-fp">${ROTULOS.sinalIsolado}</span>` : ""}
        </span>
      </div>
      <div class="alerta-uc">${a.uc_nome ?? "UC"}</div>
      <div class="alerta-meta">
        <span>${a.gerencia_id ?? "-"}</span>
        <span>${a.n_focos ?? 0} ${GLOSSARIO.foco.plural}</span>
        <span>${labelTipo(a.tipo)}</span>
        <span>${fmtDataCurta(a.gerado_em)}</span>
      </div>
    `;
    el.addEventListener("click", () => mostrarDetalheAlerta(a));
    listaEl.appendChild(el);
  });
}

function atualizarMapaDados() {
  if (!mapaPronto) return;
  const srcAlertas = map.getSource("alertas");
  const srcFocos = map.getSource("focos");
  alertasNoMapa = filtrarAlertas(todosAlertas, filtrosAtuais());
  focosNoMapa = filtrarFocos(todosFocos, filtrosAtuais());
  if (srcAlertas) srcAlertas.setData(alertasToGeoJSON(alertasNoMapa));
  if (srcFocos) srcFocos.setData(focosToGeoJSON(focosNoMapa));
}

function aplicarFiltros() {
  renderLista();
  atualizarMapaDados();
  renderizarLinhaTemporal();
  atualizarControlesFiltros();
}

// Ponte de observação para a regressão E2E (Playwright). Só existe em dev;
// o build de produção elimina o bloco inteiro.
if (import.meta.env.DEV) {
  window.__ngeoTeste = {
    mapaPronto: () => mapaPronto,
    alertasNoMapa: () => alertasNoMapa.length,
    focosNoMapa: () => focosNoMapa.length,
    baseVisivel: () =>
      ["basemap-dark", "basemap-light", "basemap-satelite", "basemap-topo", "basemap-osm"].filter(
        (id) => map.getLayoutProperty(id, "visibility") !== "none",
      ),
  };
}

function fmtIdade(iso) {
  if (!iso) return "-";
  const mins = Math.max(0, Math.round((Date.now() - new Date(iso).getTime()) / 60000));
  if (mins < 60) return `${mins}m`;
  const hrs = Math.round(mins / 60);
  return `${hrs}h`;
}

function carregarStatus() {
  Promise.all([
    fetch(`${API}/health`).then((r) => r.json()),
    fetch(`${API}/frescor`).then((r) => r.json()).catch(() => []),
    fetch(`${API}/fontes`).then((r) => r.json()).catch(() => []),
  ])
    .then(([d, frescor, fontesMeta]) => {
      if (Array.isArray(fontesMeta)) {
        fontesMeta.forEach((fm) => {
          if (fm.fonte && fm.atribuicao_requerida) {
            FONTE_ATRIBUICAO[fm.fonte] = fm.atribuicao_requerida;
            if (fm.fonte === "NOAA_ABI_FDC") FONTE_ATRIBUICAO.GOES_ABI = fm.atribuicao_requerida;
          }
        });
      }
      const curto = { FIRMS_VIIRS: "VIIRS", FIRMS_MODIS: "MODIS", INPE_QUEIMADAS: "INPE", GOES_ABI: "GOES" };
      const fStr = Array.isArray(frescor) && frescor.length > 0
        ? " · " + frescor.map((f) => `${curto[f.fonte] || f.fonte}:${fmtIdade(f.ultima_aquisicao)}`).join(" ")
        : "";
      definirStatus(
        `${d.status ?? "ok"} · ${d.contagens?.alertas ?? 0} ${GLOSSARIO.alerta.plural} · ${d.contagens?.focos ?? 0} ${GLOSSARIO.foco.plural}${fStr}`,
        "ok",
      );
    })
    .catch(() => {
      definirStatus(`offline · ${horaCurta()}`, "offline");
    });
}

function carregarAlertas() {
  if (listaEl.querySelector(".estado-lista") === null) {
    listaEl.innerHTML = estadoLista({ titulo: ROTULOS.carregando, texto: "aguardando resposta da API" });
  }
  dadosDisponiveis = false;
  atualizarControlesFiltros();
  fetch(`${API}/alertas?horas=168`)
    .then((r) => r.json())
    .then((alertas) => {
      todosAlertas = Array.isArray(alertas) ? alertas : [];
      atualizadoEm = new Date();
      dadosDisponiveis = true;
      popularGerencias();
      aplicarFiltros();
    })
    .catch(() => {
      dadosDisponiveis = false;
      facetasAtuais = null;
      atualizarControlesFiltros();
      listaEl.innerHTML = estadoLista({
        titulo: "Fila indisponível",
        texto: `sem resposta da API · ${horaCurta()}`,
        acao: "tentar novamente",
      });
    });
}

listaEl.addEventListener("click", (e) => {
  if (e.target.closest("#btn-recarregar")) {
    carregarAlertas();
    carregarStatus();
  }
});

carregarStatus();
carregarAlertas();

fetch(`${API}/focos?limite=10000&horas=168`)
  .then((r) => r.json())
  .then((focos) => {
    todosFocos = Array.isArray(focos) ? focos : [];
    cacheFocosGerencia.clear();
    atualizarMapaDados();
    renderizarLinhaTemporal();
  })
  .catch(() => {});

fetch(`${API}/focos/distribuicao?horas=${TIMELINE_HORAS}&buckets=${TIMELINE_BUCKETS}`)
  .then((r) => (r.ok ? r.json() : null))
  .then((dist) => {
    if (dist && Array.isArray(dist.contagens) && dist.contagens.length === TIMELINE_BUCKETS) {
      distribuicaoFocos = dist;
      renderizarLinhaTemporal();
    }
  })
  .catch(() => {});

const btnZerarFiltros = document.getElementById("btn-zerar-filtros");
for (const fmt of ["txt", "geojson", "kml"]) {
  document.getElementById(`btn-lote-${fmt}`)?.addEventListener("click", () => exportarLote(fmt));
}
btnZerarFiltros?.addEventListener("click", () => {
  Object.assign(estadoFiltros, filtrosVazios());
  fecharGerencia();
  if (buscaInput) buscaInput.value = "";
  fecharSugestoes();
  atualizarPlaceholderBusca();

  alertaAtivoId = null;
  ucSelecionadaId = null;
  if (mapaPronto) {
    if (map.getLayer("ucs-selecionada")) map.setFilter("ucs-selecionada", ["==", ["get", "id"], -1]);
    atualizarSelecaoMapa("");
    if (map.getSource("propagacao")) map.getSource("propagacao").setData(emptyFC());
    if (map.getSource("dnbr")) map.getSource("dnbr").setData(emptyFC());
  }
  detalheEl.innerHTML = detalheOcioso();

  zoomParaGerencia("");
  aplicarFiltros();
});

tempoInput.addEventListener("input", () => {
  janelaEl.textContent = `${tempoInput.value}h`;
  aplicarFiltros();
});

playBtn.addEventListener("click", () => {
  if (playTimer) {
    clearInterval(playTimer);
    playTimer = null;
    playBtn.innerHTML = icone("reproduzir");
    playBtn.setAttribute("aria-label", "Reproduzir janela");
    return;
  }
  playBtn.innerHTML = icone("pausar");
  playBtn.setAttribute("aria-label", "Pausar reprodução");
  if (Number(tempoInput.value) >= 168) tempoInput.value = "6";
  playTimer = setInterval(() => {
    const prox = Number(tempoInput.value) + 6;
    if (prox > 168) {
      clearInterval(playTimer);
      playTimer = null;
      playBtn.innerHTML = icone("reproduzir");
      playBtn.setAttribute("aria-label", "Reproduzir janela");
      return;
    }
    tempoInput.value = String(prox);
    janelaEl.textContent = `${prox}h`;
    aplicarFiltros();
  }, 450);
});

map.on("load", async () => {
  mapaPronto = true;

  // Enquadramento inicial no Pará  -  o instrumento nunca abre desorientado
  const paraBounds = [
    [-58.9, -10.0],
    [-45.9, 2.3],
  ];
  const enquadrarPara = () => map.fitBounds(paraBounds, { padding: 24, duration: 0 });
  enquadrarPara();
  requestAnimationFrame(() => {
    map.resize();
    enquadrarPara();
  });

  const adicionarContornoEstado = (data, atribuicao = "") => {
    if (map.getSource("estado")) return;
    map.addSource("estado", { type: "geojson", data, attribution: atribuicao });
    const antesDe = ["focos-circle", "alertas-fp-ring", "alertas-selecionado", "alertas-simbolo"]
      .find((id) => map.getLayer(id));
    map.addLayer({
      id: "estado-line",
      type: "line",
      source: "estado",
      paint: {
        "line-color": coresSimbolosMapa().estado,
        "line-width": 1.6,
        "line-opacity": 0.9,
      },
    }, antesDe);
  };

  fetch(`${API}/estado/geojson`)
    .then((r) => r.json())
    .then((data) => adicionarContornoEstado(data))
    .catch(() =>
      fetch("/geo/para-uf.geojson")
        .then((r) => r.json())
        .then((data) => {
          adicionarContornoEstado(data, "IBGE · malha 2022");
          if (!document.querySelector(".mapa-uf-rotulo")) {
            const rotulo = document.createElement("div");
            rotulo.className = "mapa-uf-rotulo";
            rotulo.textContent = "Pará";
            new maplibregl.Marker({ element: rotulo, anchor: "center" })
              .setLngLat([-52.6, -4.4])
              .addTo(map);
          }
        })
        .catch(() => {}),
    );

  fetch(`${API}/municipios/geojson`)
    .then((r) => r.json())
    .then((data) => {
      map.addSource("municipios", { type: "geojson", data });
      map.addLayer({
        id: "municipios-line",
        type: "line",
        source: "municipios",
        paint: { "line-color": "#475569", "line-width": 0.5, "line-opacity": 0.45 },
      });
    })
    .catch(() => {});

  function primeiraCamadaSuperior() {
    const ordem = [
      "propagacao-fill",
      "propagacao-line",
      "dnbr-fill",
      "dnbr-line",
      "focos-heat",
      "focos-circle",
      "alertas-fp-ring",
      "alertas-selecionado",
      "alertas-simbolo",
    ];
    for (const id of ordem) {
      if (map.getLayer(id)) return id;
    }
    return undefined;
  }

  ucsGeoPromise
    .then((data) => {
      const c = coresSimbolosMapa();
      map.addSource("ucs", { type: "geojson", data });
      const antesDe = primeiraCamadaSuperior();
      map.addLayer({
        id: "ucs-fill",
        type: "fill",
        source: "ucs",
        paint: { "fill-color": c.uc, "fill-opacity": 0.03 },
      }, antesDe);
      map.addLayer({
        id: "ucs-line",
        type: "line",
        source: "ucs",
        paint: { "line-color": c.uc, "line-width": 1.4, "line-opacity": 0.85 },
      }, antesDe);
      map.addLayer({
        id: "ucs-selecionada",
        type: "line",
        source: "ucs",
        filter: ["==", ["get", "id"], -1],
        paint: {
          "line-color": c.acento,
          "line-width": 3,
          "line-opacity": 0.95,
        },
      }, antesDe);
      if (ucSelecionadaId != null) {
        map.setFilter("ucs-selecionada", ["==", ["get", "id"], ucSelecionadaId]);
      }
    })
    .catch(() => {});

  fetch(`${API}/zonas/geojson`)
    .then((r) => r.json())
    .then((data) => {
      const c = coresSimbolosMapa();
      map.addSource("zonas", { type: "geojson", data });
      const antesDe = primeiraCamadaSuperior();
      const visZonas = document.getElementById("lyr-zonas")?.checked ? "visible" : "none";
      map.addLayer({
        id: "zonas-fill",
        type: "fill",
        source: "zonas",
        layout: { visibility: visZonas },
        paint: { "fill-color": c.zona, "fill-opacity": 0.08 },
      }, antesDe);
      map.addLayer({
        id: "zonas-line",
        type: "line",
        source: "zonas",
        layout: { visibility: visZonas },
        paint: { "line-color": c.zona, "line-width": 1, "line-dasharray": [2, 2] },
      }, antesDe);
    })
    .catch(() => {});

  fetch(`${API}/cpas/geojson`)
    .then((r) => r.json())
    .then((data) => {
      const c = coresSimbolosMapa();
      map.addSource("cpas", { type: "geojson", data });
      const antesDe = primeiraCamadaSuperior();
      const visCpas = document.getElementById("lyr-cpas")?.checked ? "visible" : "none";
      map.addLayer({
        id: "cpas-fill",
        type: "fill",
        source: "cpas",
        layout: { visibility: visCpas },
        paint: { "fill-color": c.cpa, "fill-opacity": 0.22 },
      }, antesDe);
      map.addLayer({
        id: "cpas-line",
        type: "line",
        source: "cpas",
        layout: { visibility: visCpas },
        paint: { "line-color": c.cpa, "line-width": 1.3, "line-opacity": 0.9 },
      }, antesDe);
    })
    .catch(() => {});

  // Fontes nativas de focos, alertas, propagação nowcast (Frente B) e dNBR (Fase F8)
  const CORES_MAPA = coresSimbolosMapa();
  const TAMANHO_ICONE_ALERTA = [
    "interpolate",
    ["linear"],
    ["zoom"],
    5, [
      "match", ["get", "severidade"],
      "BAIXA", 0.644,
      "MEDIA", 0.672,
      "ALTA", 0.70,
      "CRITICA", 0.756,
      0.70,
    ],
    9, [
      "match", ["get", "severidade"],
      "BAIXA", 0.828,
      "MEDIA", 0.864,
      "ALTA", 0.90,
      "CRITICA", 0.972,
      0.90,
    ],
    13, [
      "match", ["get", "severidade"],
      "BAIXA", 0.966,
      "MEDIA", 1.008,
      "ALTA", 1.05,
      "CRITICA", 1.134,
      1.05,
    ],
  ];
  map.addSource("focos", { type: "geojson", data: emptyFC() });
  map.addSource("alertas", {
    type: "geojson",
    data: emptyFC(),
    cluster: true,
    clusterRadius: 44,
    clusterMaxZoom: 8,
    clusterProperties: { sev_max: ["max", ["get", "sev_rank"]] },
  });
  map.addSource("propagacao", { type: "geojson", data: emptyFC() });
  map.addSource("dnbr", { type: "geojson", data: emptyFC() });

  // Polígonos de propagação projetada (6 h, 12 h, 24 h)
  map.addLayer({
    id: "propagacao-fill",
    type: "fill",
    source: "propagacao",
    filter: ["==", "$type", "Polygon"],
    paint: {
      "fill-color": [
        "match",
        ["get", "horas"],
        6, "#ef4444",
        12, "#f97316",
        24, "#eab308",
        "#f97316",
      ],
      "fill-opacity": [
        "match",
        ["get", "horas"],
        6, 0.35,
        12, 0.22,
        24, 0.12,
        0.2,
      ],
    },
  });

  map.addLayer({
    id: "propagacao-line",
    type: "line",
    source: "propagacao",
    filter: ["==", "$type", "Polygon"],
    paint: {
      "line-color": [
        "match",
        ["get", "horas"],
        6, "#b91c1c",
        12, "#c2410c",
        24, "#a16207",
        "#c2410c",
      ],
      "line-width": 1.5,
      "line-dasharray": [2, 2],
    },
  });

  // Cicatriz de queima dNBR (Fase F8)
  map.addLayer({
    id: "dnbr-fill",
    type: "fill",
    source: "dnbr",
    filter: ["==", "$type", "Polygon"],
    paint: {
      "fill-color": [
        "match",
        ["get", "severidade_predominante"],
        "alta", "#991b1b",
        "moderada_alta", "#dc2626",
        "moderada_baixa", "#ea580c",
        "baixa", "#d97706",
        "#ea580c",
      ],
      "fill-opacity": 0.45,
    },
  });

  map.addLayer({
    id: "dnbr-line",
    type: "line",
    source: "dnbr",
    filter: ["==", "$type", "Polygon"],
    paint: {
      "line-color": "#7f1d1d",
      "line-width": 2,
    },
  });

  // Rampa perceptual adaptada ao basemap (Inferno no escuro/satélite; YlOrRd no claro)
  map.addLayer({
    id: "focos-heat",
    type: "heatmap",
    source: "focos",
    maxzoom: 12,
    paint: {
      "heatmap-weight": ["interpolate", ["linear"], ["coalesce", ["get", "frp_mw"], 5], 0, 0.2, 50, 0.7, 150, 1],
      "heatmap-intensity": ["interpolate", ["linear"], ["zoom"], 4, 0.7, 10, 1.8],
      "heatmap-color": expressaoHeatmapCor(basemapEhClaro()),
      "heatmap-radius": ["interpolate", ["linear"], ["zoom"], 4, 10, 9, 22, 12, 30],
      "heatmap-opacity": ["interpolate", ["linear"], ["zoom"], 9, 0.8, 12, 0],
    },
  });

  // Incerteza posicional: anel de leitura sob o ponto de localização (escala intermediária/local).
  map.addLayer({
    id: "focos-incerteza",
    type: "circle",
    source: "focos",
    minzoom: 7,
    paint: {
      "circle-radius": [
        "interpolate",
        ["exponential", 2],
        ["zoom"],
        7, 4,
        10, ["max", 5, ["/", ["coalesce", ["get", "raio_pixel_m"], 375], 70]],
        14, ["max", 8, ["/", ["coalesce", ["get", "raio_pixel_m"], 375], 6]],
      ],
      "circle-color": "transparent",
      "circle-stroke-color": CORES_MAPA.foco,
      "circle-stroke-width": 1.2,
      "circle-stroke-opacity": [
        "interpolate",
        ["linear"],
        ["zoom"],
        7, 0.15,
        9, 0.28,
        12, 0.42,
      ],
    },
  });

  // Ponto de localização do foco: aparece a partir do zoom 7 para não competir com heatmap/clusters.
  map.addLayer({
    id: "focos-circle",
    type: "circle",
    source: "focos",
    minzoom: 7,
    paint: {
      "circle-radius": ["interpolate", ["linear"], ["zoom"], 7, 3.2, 10, 4.5, 14, 5.5],
      "circle-color": CORES_MAPA.foco,
      "circle-opacity": 0.7,
    },
  });

  if (map.getLayer("estado-line")) {
    map.moveLayer("estado-line", "focos-circle");
  }

  // Agrupamento de alertas: tamanho proporcional por faixas e aro da pior severidade.
  map.addLayer({
    id: "alertas-cluster",
    type: "circle",
    source: "alertas",
    filter: ["has", "point_count"],
    paint: {
      "circle-color": CORES_MAPA.clusterBg,
      "circle-radius": ["step", ["get", "point_count"], 14, 5, 17, 20, 20, 100, 24, 500, 28],
      "circle-stroke-color": [
        "match",
        ["get", "sev_max"],
        1, CORES_MAPA.baixa,
        2, CORES_MAPA.media,
        3, CORES_MAPA.alta,
        4, CORES_MAPA.critica,
        CORES_MAPA.critica,
      ],
      "circle-stroke-width": 2.2,
      "circle-opacity": 0.95,
    },
  });

  map.addLayer({
    id: "alertas-cluster-count",
    type: "symbol",
    source: "alertas",
    filter: ["has", "point_count"],
    layout: {
      "text-field": ["get", "point_count_abbreviated"],
      "text-font": ["Noto Sans Regular"],
      "text-size": 11,
      "text-allow-overlap": true,
      "text-ignore-placement": true,
    },
    paint: { "text-color": CORES_MAPA.clusterFg },
  });

  // Sinal isolado: um anel tracejado neutro, não um segundo símbolo.
  map.addLayer({
    id: "alertas-fp-ring",
    type: "symbol",
    source: "alertas",
    filter: [
      "all",
      ["==", ["get", "possivel_falso_positivo"], true],
      ["!", ["has", "point_count"]],
    ],
    layout: {
      "icon-image": "anel-isolado",
      "icon-size": TAMANHO_ICONE_ALERTA,
      "icon-allow-overlap": true,
      "icon-ignore-placement": true,
    },
  });

  map.addLayer({
    id: "alertas-selecionado-halo",
    type: "circle",
    source: "alertas",
    filter: ["==", ["get", "id"], ""],
    paint: {
      "circle-radius": ["interpolate", ["linear"], ["zoom"], 5, 13, 10, 19, 13, 22],
      "circle-color": "transparent",
      "circle-stroke-color": corToken("--mapa-casing", "#ffffff"),
      "circle-stroke-width": 4.4,
      "circle-stroke-opacity": 0.9,
    },
  });

  map.addLayer({
    id: "alertas-selecionado",
    type: "circle",
    source: "alertas",
    filter: ["==", ["get", "id"], ""],
    paint: {
      "circle-radius": ["interpolate", ["linear"], ["zoom"], 5, 13, 10, 19, 13, 22],
      "circle-color": "transparent",
      "circle-stroke-color": CORES_MAPA.acento,
      "circle-stroke-width": 2.2,
    },
  });

  map.addLayer({
    id: "alertas-simbolo",
    type: "symbol",
    source: "alertas",
    filter: ["!", ["has", "point_count"]],
    layout: {
      "icon-image": [
        "match",
        ["get", "severidade"],
        "CRITICA", "sev-critica",
        "ALTA", "sev-alta",
        "MEDIA", "sev-media",
        "BAIXA", "sev-baixa",
        "sev-baixa",
      ],
      "icon-size": TAMANHO_ICONE_ALERTA,
      "icon-allow-overlap": true,
      "icon-ignore-placement": true,
    },
  });

  map.on("click", (e) => {
    const layers = ["focos-circle", "alertas-simbolo", "ucs-fill"].filter((id) => map.getLayer(id));
    if (layers.length === 0) return;

    const clusterHit = map.getLayer("alertas-cluster")
      ? map.queryRenderedFeatures(e.point, { layers: ["alertas-cluster"] })
      : [];
    if (clusterHit.length > 0) {
      const feat = clusterHit[0];
      const clusterId = feat.properties?.cluster_id;
      const fonte = map.getSource("alertas");
      if (fonte && clusterId != null) {
        fonte
          .getClusterExpansionZoom(clusterId)
          .then((zoom) => map.easeTo({ center: feat.geometry.coordinates, zoom }))
          .catch(() => {});
      }
      return;
    }

    const bbox = [
      [e.point.x - 5, e.point.y - 5],
      [e.point.x + 5, e.point.y + 5],
    ];
    const focosExact = map.getLayer("focos-circle")
      ? map.queryRenderedFeatures(e.point, { layers: ["focos-circle"] })
      : [];
    const alertasHit = map.queryRenderedFeatures(bbox, {
      layers: ["alertas-circle", "alertas-simbolo"].filter((id) => map.getLayer(id)),
    });
    const focosHit = focosExact.length
      ? focosExact
      : map.getLayer("focos-circle")
        ? map.queryRenderedFeatures(bbox, { layers: ["focos-circle"] })
        : [];

    if (focosHit.length > 0 && (focosExact.length > 0 || alertasHit.length === 0)) {
      const feat = focosHit[0];
      const p = feat.properties || {};
      const coords = feat.geometry?.coordinates;
      if (!coords) return;
      const focoObj = { ...p, lon: coords[0], lat: coords[1] };
      mostrarDetalheFoco(focoObj);
      new maplibregl.Popup({ closeOnClick: true, offset: 8 })
        .setLngLat([coords[0], coords[1]])
        .setHTML(
          `<strong>${labelFonte(p.fonte)}</strong><br>` +
          `${fmtData(p.acquisition_time)}<br>` +
          `FRP: ${p.frp_mw != null && Number(p.frp_mw) > 0 ? `${Number(p.frp_mw).toFixed(1)} MW` : "-"} · ` +
          `conf: ${labelConf(p.confianca)}<br>` +
          `${coords[1].toFixed(5)}, ${coords[0].toFixed(5)}`
        )
        .addTo(map);
      return;
    }

    if (alertasHit.length > 0) {
      const id = alertasHit[0].properties?.id;
      const encontrado = todosAlertas.find((a) => String(a.id) === String(id));
      if (encontrado) {
        mostrarDetalheAlerta(encontrado);
        new maplibregl.Popup({ closeOnClick: true, offset: 10 })
          .setLngLat([encontrado.lon, encontrado.lat])
          .setHTML(
            `<strong>${encontrado.uc_nome ?? "UC"}</strong><br>` +
            `${encontrado.municipio ? `${encontrado.municipio}<br>` : ""}` +
            `${encontrado.severidade} · ${encontrado.n_focos} focos`,
          )
          .addTo(map);
      }
      return;
    }

    const ucHit = map.getLayer("ucs-fill")
      ? map.queryRenderedFeatures(e.point, { layers: ["ucs-fill"] })
      : [];
    if (ucHit.length > 0) {
      const p = ucHit[0].properties || {};
      const ucId = p.id ?? null;
      const ucNome = p.nome ?? p.nome_ ?? "-";
      const uc = ucsBusca.find((u) => String(u.id) === String(ucId));
      mostrarDetalheUc({
        id: ucId,
        nome: ucNome,
        gerencia: uc?.gerencia_id ?? p.gerencia ?? p.GERENCIA ?? "-",
      });
    }
  });

  ["focos-circle", "alertas-simbolo", "alertas-cluster", "ucs-fill"].forEach((layer) => {
    map.on("mouseenter", layer, () => { map.getCanvas().style.cursor = "pointer"; });
    map.on("mouseleave", layer, () => { map.getCanvas().style.cursor = ""; });
  });

  await aplicarCoresMapa();
  atualizarMapaDados();
});

// Toggles de camadas
const layerMap = {
  "lyr-heat": ["focos-heat"],
  "lyr-focos": ["focos-incerteza", "focos-circle"],
  "lyr-alertas": [
    "alertas-cluster",
    "alertas-cluster-count",
    "alertas-fp-ring",
    "alertas-selecionado-halo",
    "alertas-selecionado",
    "alertas-simbolo",
  ],
  "lyr-ucs": ["ucs-fill", "ucs-line", "ucs-selecionada"],
  "lyr-zonas": ["zonas-fill", "zonas-line"],
  "lyr-cpas": ["cpas-fill", "cpas-line"],
};

function sincronizarLegenda() {
  const ativa = (chave) => document.getElementById(`lyr-${chave}`)?.checked !== false;
  document.querySelectorAll("[data-leg-camada]").forEach((el) => {
    el.hidden = !ativa(el.dataset.legCamada);
  });
  const grpAlertas = document.querySelector('[data-leg-grupo="alertas"]');
  if (grpAlertas) grpAlertas.hidden = !ativa("alertas");
  const grpDensidade = document.querySelector('[data-leg-grupo="densidade"]');
  if (grpDensidade) grpDensidade.hidden = !ativa("heat") && !ativa("focos");
  const grpCamadas = document.querySelector('[data-leg-grupo="camadas"]');
  if (grpCamadas) {
    const algumVisivel = Array.from(grpCamadas.querySelectorAll("[data-leg-camada]")).some((el) => !el.hidden);
    grpCamadas.hidden = !algumVisivel;
  }
}

Object.entries(layerMap).forEach(([inputId, layers]) => {
  const cb = document.getElementById(inputId);
  cb.addEventListener("change", () => {
    const vis = cb.checked ? "visible" : "none";
    layers.forEach((lid) => {
      if (map.getLayer(lid)) map.setLayoutProperty(lid, "visibility", vis);
    });
    sincronizarLegenda();
  });
});
sincronizarLegenda();

// Paineis retrateis e responsivo
const layoutEl = document.getElementById("layout");
const abrirEsq = document.getElementById("abrir-esq");
const abrirDir = document.getElementById("abrir-dir");
const btnCamadas = document.getElementById("btn-camadas");
const camadasBarra = document.getElementById("camadas-barra");

function fecharEsq() {
  layoutEl.classList.add("esq-fechada");
  abrirEsq.hidden = false;
  map.resize();
}
function abrirPainelEsq() {
  if (window.innerWidth <= 980) fecharDir();
  layoutEl.classList.remove("esq-fechada");
  abrirEsq.hidden = true;
  map.resize();
}
function fecharDir() {
  layoutEl.classList.add("dir-fechada");
  abrirDir.hidden = false;
  map.resize();
}
function abrirPainelDir() {
  if (window.innerWidth <= 980) fecharEsq();
  layoutEl.classList.remove("dir-fechada");
  abrirDir.hidden = true;
  map.resize();
}

document.getElementById("toggle-esq").addEventListener("click", fecharEsq);
abrirEsq.addEventListener("click", abrirPainelEsq);
document.getElementById("toggle-dir").addEventListener("click", fecharDir);
abrirDir.addEventListener("click", abrirPainelDir);

if (window.innerWidth <= 980) {
  fecharEsq();
  fecharDir();
}

document.addEventListener("keydown", (e) => {
  if (e.defaultPrevented || e.ctrlKey || e.metaKey || e.altKey) return;
  const modalCadastroEl = document.getElementById("modal-cadastro");
  if (modalCadastroEl && !modalCadastroEl.classList.contains("modal-oculto")) return;

  if (e.key === "/" && !emCampoDigitavel(e.target)) {
    e.preventDefault();
    focarBuscaUc();
    return;
  }

  if ((e.key === "ArrowDown" || e.key === "ArrowUp") && !emCampoDigitavel(e.target)) {
    e.preventDefault();
    navegarFila(e.key === "ArrowDown" ? 1 : -1);
  }
});

const camadasWrap = document.getElementById("camadas-wrap");
btnCamadas.addEventListener("click", (e) => {
  e.stopPropagation();
  const aberta = camadasBarra.classList.toggle("aberta");
  btnCamadas.setAttribute("aria-expanded", String(aberta));
});
document.addEventListener("click", (e) => {
  if (camadasBarra.classList.contains("aberta") && !camadasWrap.contains(e.target)) {
    camadasBarra.classList.remove("aberta");
    btnCamadas.setAttribute("aria-expanded", "false");
  }
});

// Tema claro / escuro sincronizado com basemap
const temaBtn = document.getElementById("tema");
const basemapSel = document.getElementById("basemap");

function basemapEhClaro() {
  const tema = document.documentElement.dataset.theme || "dark";
  const modo = basemapSel.value;
  if (modo === "light" || modo === "topo" || modo === "osm") return true;
  if (modo === "dark" || modo === "satelite") return false;
  return tema === "light";
}

function expressaoHeatmapCor(claro) {
  if (claro) {
    return [
      "interpolate",
      ["linear"],
      ["heatmap-density"],
      0, "rgba(255,255,178,0)",
      0.15, "#ffffb2",
      0.35, "#fecc5c",
      0.6, "#fd8d3c",
      0.8, "#f03b20",
      1, "#bd0026",
    ];
  }
  return [
    "interpolate",
    ["linear"],
    ["heatmap-density"],
    0, "rgba(13,8,135,0)",
    0.2, "#46039f",
    0.4, "#9c179e",
    0.6, "#d8576b",
    0.8, "#fb9f3a",
    1, "#f0f921",
  ];
}

function atualizarBasemap() {
  const claro = basemapEhClaro();
  const legBar = document.getElementById("leg-heat-bar");
  if (legBar) legBar.classList.toggle("claro", claro);
  if (!mapaPronto) return;
  const tema = document.documentElement.dataset.theme || "dark";
  const modo = basemapSel.value;
  const ativo = modo === "auto" ? (tema === "dark" ? "basemap-dark" : "basemap-light") : `basemap-${modo}`;
  ["basemap-dark", "basemap-light", "basemap-satelite", "basemap-topo", "basemap-osm"].forEach((lid) => {
    if (map.getLayer(lid)) map.setLayoutProperty(lid, "visibility", lid === ativo ? "visible" : "none");
  });
  if (map.getLayer("focos-heat")) {
    map.setPaintProperty("focos-heat", "heatmap-color", expressaoHeatmapCor(claro));
  }
}

let versaoSimbolosMapa = 0;

async function atualizarImagensSimbolos() {
  if (!map || !mapaPronto) return;
  const cores = coresSimbolosMapa();
  const versao = ++versaoSimbolosMapa;
  const entradas = [
    ["sev-baixa", svgIconeSeveridade("BAIXA", cores.baixa)],
    ["sev-media", svgIconeSeveridade("MEDIA", cores.media)],
    ["sev-alta", svgIconeSeveridade("ALTA", cores.alta)],
    ["sev-critica", svgIconeSeveridade("CRITICA", cores.critica)],
    ["anel-isolado", svgAnelIsolado(cores.anel)],
  ];
  for (const [id, svg] of entradas) {
    let imagem;
    try {
      imagem = await carregarSvg(svg);
    } catch {
      return;
    }
    if (versao !== versaoSimbolosMapa || !mapaPronto) return;
    if (map.hasImage(id)) map.updateImage(id, imagem);
    else map.addImage(id, imagem, { pixelRatio: 2 });
  }
}

function expressaoCorCluster(cores) {
  return [
    "match",
    ["get", "sev_max"],
    1, cores.baixa,
    2, cores.media,
    3, cores.alta,
    4, cores.critica,
    cores.critica,
  ];
}

async function aplicarCoresMapa() {
  if (!map || !mapaPronto) return;
  const c = coresSimbolosMapa();
  if (map.getLayer("focos-incerteza")) {
    map.setPaintProperty("focos-incerteza", "circle-stroke-color", c.foco);
  }
  if (map.getLayer("focos-circle")) {
    map.setPaintProperty("focos-circle", "circle-color", c.foco);
  }
  if (map.getLayer("alertas-selecionado")) {
    map.setPaintProperty("alertas-selecionado", "circle-stroke-color", c.acento);
  }
  if (map.getLayer("alertas-cluster")) {
    map.setPaintProperty("alertas-cluster", "circle-color", c.clusterBg);
    map.setPaintProperty("alertas-cluster", "circle-stroke-color", expressaoCorCluster(c));
  }
  if (map.getLayer("alertas-cluster-count")) {
    map.setPaintProperty("alertas-cluster-count", "text-color", c.clusterFg);
  }
  if (map.getLayer("estado-line")) {
    map.setPaintProperty("estado-line", "line-color", c.estado);
  }
  if (map.getLayer("ucs-fill")) {
    map.setPaintProperty("ucs-fill", "fill-color", c.uc);
  }
  if (map.getLayer("ucs-line")) {
    map.setPaintProperty("ucs-line", "line-color", c.uc);
  }
  if (map.getLayer("ucs-selecionada")) {
    map.setPaintProperty("ucs-selecionada", "line-color", c.acento);
  }
  if (map.getLayer("zonas-fill")) {
    map.setPaintProperty("zonas-fill", "fill-color", c.zona);
  }
  if (map.getLayer("zonas-line")) {
    map.setPaintProperty("zonas-line", "line-color", c.zona);
  }
  if (map.getLayer("cpas-fill")) {
    map.setPaintProperty("cpas-fill", "fill-color", c.cpa);
  }
  if (map.getLayer("cpas-line")) {
    map.setPaintProperty("cpas-line", "line-color", c.cpa);
  }
  await atualizarImagensSimbolos();
}

function aplicarTema(t) {
  document.documentElement.dataset.theme = t;
  const rotulo = t === "light" ? "Escuro" : "Claro";
  temaBtn.innerHTML = `${icone(t === "light" ? "lua" : "sol", 14)}<span class="tema-txt">${rotulo}</span>`;
  temaBtn.setAttribute("aria-label", `Alternar para tema ${t === "light" ? "escuro" : "claro"}`);
  localStorage.setItem("ngeo-tema", t);
  atualizarBasemap();
  aplicarCoresMapa();
}

aplicarTema(initialTheme);
temaBtn.addEventListener("click", () => {
  aplicarTema(document.documentElement.dataset.theme === "dark" ? "light" : "dark");
});
basemapSel.addEventListener("change", atualizarBasemap);

// Legenda do mapa: recolhível, estado lembrado na sessão
const legendaEl = document.getElementById("mapa-legenda");
const legendaBtn = document.getElementById("mapa-legenda-btn");
if (legendaEl && legendaBtn) {
  const setLegenda = (aberta) => {
    legendaEl.dataset.aberta = String(aberta);
    legendaBtn.setAttribute("aria-expanded", String(aberta));
    const seta = legendaBtn.querySelector(".mapa-legenda-seta");
    if (seta) seta.innerHTML = icone(aberta ? "chevron-cima" : "chevron-baixo", 14);
  };
  setLegenda(sessionStorage.getItem("ngeo-legenda") !== "fechada");
  legendaBtn.addEventListener("click", () => {
    const aberta = legendaEl.dataset.aberta !== "false";
    setLegenda(!aberta);
    sessionStorage.setItem("ngeo-legenda", aberta ? "fechada" : "aberta");
  });
}

// ---------------------------------------------------------------------------
// Auto-cadastro de destinatários de alerta (por UC + simulação WhatsApp)
// ---------------------------------------------------------------------------
const modalCadastro = document.getElementById("modal-cadastro");
const btnCadastro = document.getElementById("btn-cadastro-alerta");
const fecharCadastro = document.getElementById("fechar-cadastro");
const formCadastro = document.getElementById("form-cadastro");
const listaUcsEl = document.getElementById("uc-lista");
const listaCpasEl = document.getElementById("cpa-lista");
const cadContato = document.getElementById("cad-contato");
const cadContatoLabel = document.getElementById("cad-contato-label");
const cadCanal = document.getElementById("cad-canal");
const cadErro = document.getElementById("cad-erro");
const cadSucesso = document.getElementById("cadastro-sucesso");
const sucessoTexto = document.getElementById("sucesso-texto");
const btnTestarWhats = document.getElementById("btn-testar-whatsapp");
const btnSalvar = formCadastro?.querySelector("button[type=submit]");

let ucsCadastro = null;
let cpasCadastro = null;

const CANAL_CAMPO = {
  whatsapp: { label: "Número com DDD", tipo: "tel", placeholder: "(91) 99999-9999", auto: "tel" },
  email: { label: "E-mail", tipo: "email", placeholder: "nome@instituicao.gov.br", auto: "email" },
  telegram: { label: "Chat ID ou @usuário", tipo: "text", placeholder: "@usuario", auto: "off" },
};

function atualizarCampoContato() {
  const meta = CANAL_CAMPO[cadCanal.value] || CANAL_CAMPO.whatsapp;
  cadContatoLabel.textContent = meta.label;
  cadContato.type = meta.tipo;
  cadContato.placeholder = meta.placeholder;
  cadContato.autocomplete = meta.auto;
}

function abrirModalCadastro() {
  modalCadastro.classList.remove("modal-oculto");
  cadErro.hidden = true;
  carregarUcsCadastro();
  carregarCpasCadastro();
  setTimeout(() => document.getElementById("cad-nome")?.focus(), 30);
}

function fecharModalCadastro() {
  modalCadastro.classList.add("modal-oculto");
}

async function carregarUcsCadastro() {
  if (Array.isArray(ucsCadastro)) return;
  listaUcsEl.textContent = "carregando…";
  try {
    const resposta = await fetch(`${API}/ucs`);
    if (!resposta.ok) throw new Error(`HTTP ${resposta.status}`);
    const dados = await resposta.json();
    if (!Array.isArray(dados)) throw new Error("resposta invalida");
    ucsCadastro = dados;
    renderizarUcsCadastro();
  } catch {
    ucsCadastro = null;
    listaUcsEl.textContent = "falha ao carregar UCs";
  }
}

function renderizarUcsCadastro() {
  const grupos = new Map();
  ucsCadastro.forEach((uc) => {
    const g = uc.gerencia_id || "sem gerência";
    if (!grupos.has(g)) grupos.set(g, []);
    grupos.get(g).push(uc);
  });

  listaUcsEl.innerHTML = "";
  [...grupos.keys()].sort().forEach((gerencia) => {
    const grupo = document.createElement("div");
    grupo.className = "uc-grupo";

    const topo = document.createElement("div");
    topo.className = "uc-grupo-topo";
    const titulo = document.createElement("strong");
    titulo.textContent = gerencia;
    const btnRegional = document.createElement("button");
    btnRegional.type = "button";
    btnRegional.className = "btn-marcar-regional";
    btnRegional.textContent = "Marcar todas da Regional";
    btnRegional.addEventListener("click", () => {
      const caixas = [...grupo.querySelectorAll("input[type=checkbox]")];
      const marcar = caixas.some((c) => !c.checked);
      caixas.forEach((c) => { c.checked = marcar; });
    });
    topo.append(titulo, btnRegional);
    grupo.appendChild(topo);

    grupos.get(gerencia)
      .slice()
      .sort((a, b) => String(a.nome).localeCompare(String(b.nome), "pt-BR"))
      .forEach((uc) => {
        const opcao = document.createElement("label");
        opcao.className = "uc-opcao";
        const caixa = document.createElement("input");
        caixa.type = "checkbox";
        caixa.name = "uc";
        caixa.value = String(uc.id);
        const nome = document.createElement("span");
        nome.textContent = uc.nome;
        opcao.append(caixa, nome);
        grupo.appendChild(opcao);
      });

    listaUcsEl.appendChild(grupo);
  });
}

async function carregarCpasCadastro() {
  if (!listaCpasEl || Array.isArray(cpasCadastro)) return;
  listaCpasEl.textContent = "carregando…";
  try {
    const resposta = await fetch(`${API}/cpas`);
    if (!resposta.ok) throw new Error(`HTTP ${resposta.status}`);
    const dados = await resposta.json();
    if (!Array.isArray(dados)) throw new Error("resposta invalida");
    cpasCadastro = dados;
    renderizarCpasCadastro();
  } catch {
    cpasCadastro = null;
    listaCpasEl.textContent = "falha ao carregar CPAs";
  }
}

function renderizarCpasCadastro() {
  if (!listaCpasEl) return;
  listaCpasEl.innerHTML = "";
  if (!cpasCadastro || cpasCadastro.length === 0) {
    listaCpasEl.textContent = "nenhuma área de CPA sincronizada";
    return;
  }

  const grupo = document.createElement("div");
  grupo.className = "uc-grupo";

  const topo = document.createElement("div");
  topo.className = "uc-grupo-topo";
  const titulo = document.createElement("strong");
  titulo.textContent = "Áreas com CPAs vendidas";
  const btnTodas = document.createElement("button");
  btnTodas.type = "button";
  btnTodas.className = "btn-marcar-regional";
  btnTodas.textContent = "Marcar todas as CPAs";
  btnTodas.addEventListener("click", () => {
    const caixas = [...grupo.querySelectorAll("input[type=checkbox]")];
    const marcar = caixas.some((c) => !c.checked);
    caixas.forEach((c) => { c.checked = marcar; });
  });
  topo.append(titulo, btnTodas);
  grupo.appendChild(topo);

  cpasCadastro
    .slice()
    .sort((a, b) => String(a.uc).localeCompare(String(b.uc), "pt-BR"))
    .forEach((cpa) => {
      const opcao = document.createElement("label");
      opcao.className = "uc-opcao";
      const caixa = document.createElement("input");
      caixa.type = "checkbox";
      caixa.name = "cpa";
      caixa.value = String(cpa.id);
      const nome = document.createElement("span");
      const nCotas = Number(cpa.n_cotas || 0).toLocaleString("pt-BR");
      nome.textContent = `${cpa.uc} (${nCotas} cotas)`;
      opcao.append(caixa, nome);
      grupo.appendChild(opcao);
    });

  listaCpasEl.appendChild(grupo);
}

function mensagemErro(resposta) {
  if (!resposta) return "não foi possível registrar a inscrição";
  const detalhe = resposta.detail;
  if (typeof detalhe === "string") return detalhe;
  if (Array.isArray(detalhe) && detalhe.length > 0) {
    return detalhe.map((d) => d.msg || JSON.stringify(d)).join("; ");
  }
  if (detalhe && typeof detalhe === "object") return JSON.stringify(detalhe);
  return "não foi possível registrar a inscrição";
}

btnCadastro?.addEventListener("click", abrirModalCadastro);
fecharCadastro?.addEventListener("click", fecharModalCadastro);
modalCadastro?.addEventListener("click", (e) => {
  if (e.target === modalCadastro) fecharModalCadastro();
});
document.addEventListener("keydown", (e) => {
  if (e.key === "Escape" && !modalCadastro.classList.contains("modal-oculto")) {
    fecharModalCadastro();
  }
});
cadCanal?.addEventListener("change", atualizarCampoContato);
atualizarCampoContato();

formCadastro?.addEventListener("submit", async (evento) => {
  evento.preventDefault();
  cadErro.hidden = true;
  cadSucesso.hidden = true;

  const ucsIds = [...listaUcsEl.querySelectorAll("input[type=checkbox]:checked")]
    .map((c) => Number(c.value))
    .filter((n) => Number.isInteger(n));
  const cpasIds = listaCpasEl
    ? [...listaCpasEl.querySelectorAll("input[type=checkbox]:checked")]
        .map((c) => Number(c.value))
        .filter((n) => Number.isInteger(n))
    : [];

  if (ucsIds.length === 0 && cpasIds.length === 0) {
    cadErro.textContent = "selecione ao menos uma unidade de conservação ou área de CPA";
    cadErro.hidden = false;
    return;
  }

  const payload = {
    nome: document.getElementById("cad-nome").value,
    contato: cadContato.value,
    canal: cadCanal.value,
    severidade_min: document.getElementById("cad-severidade").value,
    ucs_ids: ucsIds,
    cpas_ids: cpasIds,
  };

  btnSalvar.disabled = true;
  try {
    const resposta = await fetch(`${API}/inscricoes`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    const dados = await resposta.json().catch(() => null);
    if (!resposta.ok) {
      cadErro.textContent = mensagemErro(dados);
      cadErro.hidden = false;
      return;
    }

    const partes = [];
    if (dados.ucs_ids?.length) partes.push(`${dados.ucs_ids.length} UCs`);
    if (dados.cpas_ids?.length) partes.push(`${dados.cpas_ids.length} áreas de CPA`);
    sucessoTexto.textContent = `Inscrição confirmada para ${partes.join(" e ")}.`;
    cadSucesso.hidden = false;
    btnTestarWhats.hidden = true;

    if (dados.canal === "whatsapp") {
      const sim = await fetch(`${API}/inscricoes/simular-whatsapp`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ contato: dados.contato }),
      });
      if (sim.ok) {
        const link = await sim.json();
        btnTestarWhats.href = link.wa_link;
        btnTestarWhats.hidden = false;
      }
    }
  } catch {
    cadErro.textContent = "falha de comunicação com a API";
    cadErro.hidden = false;
  } finally {
    btnSalvar.disabled = false;
  }
});
