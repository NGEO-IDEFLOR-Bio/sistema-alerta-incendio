import test from "node:test";
import assert from "node:assert/strict";

import {
  FILTROS_PADRAO,
  OPCOES_ABRANGENCIA,
  OPCOES_FONTE,
  OPCOES_ORDEM,
  OPCOES_SEVERIDADE,
  contarFacetas,
  contarResumo,
  filtrarAlertas,
  filtrarFocos,
  gerenciasDisponiveis,
  municipiosDisponiveis,
} from "../src/filtros.js";

const AGORA = Date.parse("2026-11-22T12:00:00Z");
const horasAtras = (h) => new Date(AGORA - h * 3600_000).toISOString();

const ALERTAS = [
  {
    id: "a1",
    gerencia_id: "GRA",
    severidade: "ALTA",
    tipo: "FOCO_EM_UC",
    fontes: ["FIRMS_VIIRS", "INPE_QUEIMADAS"],
    n_focos: 3,
    gerado_em: horasAtras(1),
  },
  {
    id: "a2",
    gerencia_id: "GRA",
    severidade: "BAIXA",
    tipo: "FOCO_PROXIMO_UC",
    fontes: ["FIRMS_MODIS"],
    n_focos: 1,
    gerado_em: horasAtras(2),
  },
  {
    id: "a3",
    gerencia_id: "GRB",
    severidade: "CRITICA",
    tipo: "FOCO_EM_UC",
    fontes: ["GOES_ABI"],
    n_focos: 4,
    gerado_em: horasAtras(5),
  },
  {
    id: "a4",
    gerencia_id: "GRB",
    severidade: "MEDIA",
    tipo: "FOCO_EM_UC",
    fontes: ["NOAA_ABI_FDC", "FIRMS_VIIRS"],
    n_focos: 2,
    gerado_em: horasAtras(30),
  },
];

const ids = (lista) => lista.map((a) => a.id);

test("constantes de opções são a fonte única dos filtros", () => {
  assert.deepEqual(
    OPCOES_SEVERIDADE.map((o) => o.valor),
    ["baixa", "media", "alta", "critica"],
  );
  assert.deepEqual(
    OPCOES_ABRANGENCIA.map((o) => o.valor),
    ["FOCO_EM_UC", "FOCO_PROXIMO_UC"],
  );
  assert.deepEqual(
    OPCOES_FONTE.map((o) => o.valor),
    ["FIRMS_VIIRS", "FIRMS_MODIS", "INPE_QUEIMADAS", "GOES_ABI"],
  );
  assert.deepEqual(
    OPCOES_ORDEM.map((o) => o.valor),
    ["recentes", "severidade"],
  );
  assert.equal(FILTROS_PADRAO.horas, 168);
  assert.equal(FILTROS_PADRAO.ordem, "recentes");
});

test("filtra por gerência, severidade e abrangência em conjunto", () => {
  const lista = filtrarAlertas(
    ALERTAS,
    { gerencia: "GRA", severidade: "baixa", tipo: "FOCO_PROXIMO_UC" },
    AGORA,
  );
  assert.deepEqual(ids(lista), ["a2"]);
});

test("fonte é multi-fonte e aceita o alias GOES_ABI / NOAA_ABI_FDC", () => {
  assert.deepEqual(ids(filtrarAlertas(ALERTAS, { fonte: "FIRMS_VIIRS" }, AGORA)), ["a1", "a4"]);
  assert.deepEqual(ids(filtrarAlertas(ALERTAS, { fonte: "INPE_QUEIMADAS" }, AGORA)), ["a1"]);
  assert.deepEqual(ids(filtrarAlertas(ALERTAS, { fonte: "GOES_ABI" }, AGORA)), ["a3", "a4"]);
});

test("janela de horas corta alertas antigos", () => {
  assert.deepEqual(ids(filtrarAlertas(ALERTAS, { horas: 6 }, AGORA)), ["a1", "a2", "a3"]);
  assert.deepEqual(ids(filtrarAlertas(ALERTAS, { horas: 168 }, AGORA)), ["a1", "a2", "a3", "a4"]);
});

test("contagem facetada não aplica a própria dimensão", () => {
  const f = contarFacetas(ALERTAS, { severidade: "alta" }, AGORA);
  assert.deepEqual(f.severidade, { "": 4, baixa: 1, media: 1, alta: 1, critica: 1 });
  // Na fonte, a severidade alta continua aplicada: só a1 passa.
  assert.equal(f.fonte.FIRMS_VIIRS, 1);
  assert.equal(f.fonte[""], 1);
});

test("contagem facetada aplica todos os outros filtros", () => {
  const f = contarFacetas(ALERTAS, { gerencia: "GRA" }, AGORA);
  assert.deepEqual(f.severidade, { "": 2, baixa: 1, media: 0, alta: 1, critica: 0 });
  assert.deepEqual(f.tipo, { "": 2, FOCO_EM_UC: 1, FOCO_PROXIMO_UC: 1 });
  assert.deepEqual(f.fonte, {
    "": 2,
    FIRMS_VIIRS: 1,
    FIRMS_MODIS: 1,
    INPE_QUEIMADAS: 1,
    GOES_ABI: 0,
  });
});

test("contagem de gerência tem opção todas e respeita os demais filtros", () => {
  const f = contarFacetas(ALERTAS, { severidade: "alta" }, AGORA);
  assert.deepEqual(f.gerencia, { "": 1, GRA: 1, GRB: 0 });
});

test("contagem de fonte soma multi-fonte em cada fonte", () => {
  const f = contarFacetas(ALERTAS, {}, AGORA);
  assert.deepEqual(f.fonte, {
    "": 4,
    FIRMS_VIIRS: 2,
    FIRMS_MODIS: 1,
    INPE_QUEIMADAS: 1,
    GOES_ABI: 2,
  });
});

test("contagem facetada acompanha a janela de horas", () => {
  const f = contarFacetas(ALERTAS, { horas: 6 }, AGORA);
  assert.deepEqual(f.severidade, { "": 3, baixa: 1, media: 0, alta: 1, critica: 1 });
  assert.deepEqual(f.gerencia, { "": 3, GRA: 2, GRB: 1 });
  assert.equal(f.fonte.FIRMS_VIIRS, 1);
});

test("recorte vazio devolve zero em todas as opções", () => {
  const f = contarFacetas([], {}, AGORA);
  assert.deepEqual(f.severidade, { "": 0, baixa: 0, media: 0, alta: 0, critica: 0 });
  assert.deepEqual(f.tipo, { "": 0, FOCO_EM_UC: 0, FOCO_PROXIMO_UC: 0 });
  assert.deepEqual(f.fonte, {
    "": 0,
    FIRMS_VIIRS: 0,
    FIRMS_MODIS: 0,
    INPE_QUEIMADAS: 0,
    GOES_ABI: 0,
  });
  assert.deepEqual(f.gerencia, { "": 0 });
});

test("resumo conta alertas e soma n_focos do recorte", () => {
  assert.deepEqual(contarResumo(ALERTAS, {}, AGORA), { alertas: 4, focos: 10 });
  assert.deepEqual(contarResumo(ALERTAS, { fonte: "GOES_ABI" }, AGORA), { alertas: 2, focos: 6 });
  assert.deepEqual(contarResumo(ALERTAS, { gerencia: "GRX" }, AGORA), { alertas: 0, focos: 0 });
});

test("ordem severidade vai da crítica à baixa e desempata por focos", () => {
  assert.deepEqual(ids(filtrarAlertas(ALERTAS, { ordem: "severidade" }, AGORA)), [
    "a3",
    "a1",
    "a4",
    "a2",
  ]);
});

test("filtro de focos usa fonte, alias e janela", () => {
  const focos = [
    { id: "f1", fonte: "FIRMS_VIIRS", acquisition_time: horasAtras(1) },
    { id: "f2", fonte: "NOAA_ABI_FDC", acquisition_time: horasAtras(2) },
    { id: "f3", fonte: "FIRMS_MODIS", acquisition_time: horasAtras(40) },
  ];
  assert.deepEqual(ids(filtrarFocos(focos, { fonte: "GOES_ABI" }, AGORA)), ["f2"]);
  assert.deepEqual(ids(filtrarFocos(focos, { horas: 6 }, AGORA)), ["f1", "f2"]);
});

test("gerências disponíveis unem UCs e alertas, sem repetir", () => {
  const ucs = [{ gerencia_id: "GRTUC" }, { gerencia_id: "GRA" }];
  assert.deepEqual(gerenciasDisponiveis(ALERTAS, ucs), ["GRA", "GRB", "GRTUC"]);
});

// ---------------------------------------------------------------------------
// Município (issue #63): join espacial IBGE vira dimensão de filtro facetada.
// ---------------------------------------------------------------------------

const ALERTAS_MUNICIPIO = [
  { id: "m1", municipio: "Belém", gerado_em: horasAtras(1), n_focos: 2 },
  { id: "m2", municipio: "belém", gerado_em: horasAtras(2), n_focos: 1 },
  { id: "m3", municipio: "Faro", gerado_em: horasAtras(3), n_focos: 3 },
  { id: "m4", municipio: null, gerado_em: horasAtras(4), n_focos: 1 },
];

test("filtro por município recorta a fila e aceita recorte completo", () => {
  assert.deepEqual(ids(filtrarAlertas(ALERTAS_MUNICIPIO, { municipio: "Belém" }, AGORA)), [
    "m1",
  ]);
  assert.deepEqual(ids(filtrarAlertas(ALERTAS_MUNICIPIO, { municipio: "" }, AGORA)), [
    "m1",
    "m2",
    "m3",
    "m4",
  ]);
  // Sem município resolvido o alerta não some: só não entra no recorte daquele município.
  assert.deepEqual(ids(filtrarAlertas(ALERTAS_MUNICIPIO, { municipio: "Faro" }, AGORA)), ["m3"]);
});

test("faceta de município conta com os outros filtros aplicados", () => {
  const f = contarFacetas(ALERTAS_MUNICIPIO, { fonte: "" }, AGORA);
  assert.deepEqual(f.municipio, {
    "": 4,
    Belém: 1,
    belém: 1,
    Faro: 1,
  });
});

test("municípios disponíveis são únicos, ordenados e ignoram nulos", () => {
  // pt-BR: ordem alfabética sem sensibilidade a maiúscula ("belém" antes de
  // "Belém"). A API entrega nomes oficiais do IBGE; o teste documenta a ordem.
  assert.deepEqual(municipiosDisponiveis(ALERTAS_MUNICIPIO), ["belém", "Belém", "Faro"]);
  assert.deepEqual(municipiosDisponiveis([]), []);
});
