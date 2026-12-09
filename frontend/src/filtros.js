/**
 * Filtros do HUD  -  lógica pura, sem DOM.
 *
 * Uma única definição de filtro alimenta fila, mapa, timeline e contagens
 * (T19). `main.js` só lê o estado dos controles e chama estas funções.
 *
 * # Semântica da contagem facetada
 *
 * Para cada dimensão (gerência, município, severidade, abrangência, fonte), a
 * contagem de
 * uma opção é o número de alertas que ela produziria **se fosse a única escolha
 * daquela dimensão**:
 *
 *   base = alertas que passam em TODOS os outros filtros + janela de horas
 *   contagem(opção) = quantos itens de `base` casam com a opção
 *
 * A própria dimensão é retirada antes de contar  -  por isso o número de
 * "severidade: alta" não encolhe quando "severidade: alta" já está ativa.
 * A chave "" (todas) recebe o tamanho de `base`, isto é, o recorte sem aquela
 * dimensão. As facetas se recalculam em `aplicarFiltros()` (filtro, busca por
 * UC e scrubber de horas).
 *
 * **Multi-fonte:** um alerta com `fontes: ["FIRMS_VIIRS", "INPE_QUEIMADAS"]`
 * conta em VIIRS e em INPE. As contagens de fonte podem somar mais que o total.
 * `GOES_ABI` e `NOAA_ABI_FDC` são a mesma fonte (alias), como no backend.
 *
 * **Janela de horas:** igual ao comportamento anterior do HUD  -  a API já
 * entrega 168 h, então o corte temporal só é aplicado quando `horas < 168`.
 *
 * **Recorte vazio:** devolve 0 em todas as opções. "—" é decisão da interface
 * para dados ausentes/carregando, não desta função.
 */

export const FILTROS_PADRAO = Object.freeze({
  gerencia: "",
  municipio: "",
  severidade: "",
  tipo: "",
  fonte: "",
  ordem: "recentes",
  horas: 168,
});

export const OPCOES_SEVERIDADE = Object.freeze([
  { valor: "baixa", rotulo: "baixa", simbolo: "◇" },
  { valor: "media", rotulo: "media", simbolo: "◈" },
  { valor: "alta", rotulo: "alta", simbolo: "▲" },
  { valor: "critica", rotulo: "critica", simbolo: "◆" },
]);

export const OPCOES_ABRANGENCIA = Object.freeze([
  { valor: "FOCO_EM_UC", rotulo: "dentro da UC / ZA" },
  { valor: "FOCO_PROXIMO_UC", rotulo: "entorno ≤ 5 km" },
]);

export const OPCOES_FONTE = Object.freeze([
  { valor: "FIRMS_VIIRS", rotulo: "VIIRS", aliases: ["FIRMS_VIIRS"] },
  { valor: "FIRMS_MODIS", rotulo: "MODIS", aliases: ["FIRMS_MODIS"] },
  { valor: "INPE_QUEIMADAS", rotulo: "INPE", aliases: ["INPE_QUEIMADAS"] },
  { valor: "GOES_ABI", rotulo: "GOES", aliases: ["GOES_ABI", "NOAA_ABI_FDC"] },
]);

export const OPCOES_ORDEM = Object.freeze([
  { valor: "recentes", rotulo: "recentes" },
  { valor: "severidade", rotulo: "severidade" },
]);

const SEV_PESO = { CRITICA: 4, ALTA: 3, MEDIA: 2, BAIXA: 1 };

function listaSegura(dados) {
  return Array.isArray(dados) ? dados : [];
}

/** Fontes de um alerta, sem nulos. */
export function fontesDoAlerta(alerta) {
  return listaSegura(alerta?.fontes).filter(Boolean);
}

/** Aliases aceitos por uma opção de fonte (GOES_ABI ≙ NOAA_ABI_FDC). */
export function aliasesDaFonte(valor) {
  const opcao = OPCOES_FONTE.find((o) => o.valor === valor);
  return opcao ? opcao.aliases : [valor];
}

function dentroDaJanela(iso, horas, agora) {
  if (!iso || !(horas < 168)) return true;
  const ts = new Date(iso).getTime();
  if (Number.isNaN(ts)) return true;
  return ts >= agora - horas * 3600_000;
}

function normalizarFiltros(filtros) {
  return { ...FILTROS_PADRAO, ...(filtros || {}) };
}

/** Filtra alertas por gerência, município, severidade, abrangência, fonte e janela. */
export function filtrarAlertas(dados, filtros = {}, agora = Date.now()) {
  const f = normalizarFiltros(filtros);
  const horas = Number(f.horas) || 168;
  const aliases = f.fonte ? aliasesDaFonte(f.fonte) : null;

  const lista = listaSegura(dados).filter((a) => {
    if (f.gerencia && a?.gerencia_id !== f.gerencia) return false;
    if (f.municipio && a?.municipio !== f.municipio) return false;
    if (f.severidade && String(a?.severidade || "").toLowerCase() !== f.severidade) return false;
    if (f.tipo && a?.tipo !== f.tipo) return false;
    if (aliases && !fontesDoAlerta(a).some((fonte) => aliases.includes(fonte))) return false;
    if (!dentroDaJanela(a?.gerado_em, horas, agora)) return false;
    return true;
  });

  if (f.ordem === "severidade") {
    lista.sort((a, b) => {
      const pa = SEV_PESO[String(a?.severidade || "").toUpperCase()] || 0;
      const pb = SEV_PESO[String(b?.severidade || "").toUpperCase()] || 0;
      if (pb !== pa) return pb - pa;
      return (Number(b?.n_focos) || 0) - (Number(a?.n_focos) || 0);
    });
  }
  return lista;
}

/** Filtra focos (mapa) por fonte e janela. Sem severidade/abrangência. */
export function filtrarFocos(dados, filtros = {}, agora = Date.now()) {
  const f = normalizarFiltros(filtros);
  const horas = Number(f.horas) || 168;
  const aliases = f.fonte ? aliasesDaFonte(f.fonte) : null;

  return listaSegura(dados).filter((foco) => {
    if (aliases && !aliases.includes(foco?.fonte)) return false;
    return dentroDaJanela(foco?.acquisition_time, horas, agora);
  });
}

/**
 * Contagens facetadas. Retorna { dimensao: { "": total, [valor]: n } }.
 * Cada dimensão é contada com todas as outras aplicadas e a própria removida.
 */
export function contarFacetas(dados, filtros = {}, agora = Date.now()) {
  const alertas = listaSegura(dados);
  const f = normalizarFiltros(filtros);

  const contar = (dimensao, opcoes, combina) => {
    const base = filtrarAlertas(alertas, { ...f, [dimensao]: "", ordem: "recentes" }, agora);
    const mapa = { "": base.length };
    for (const opcao of opcoes) {
      mapa[opcao.valor] = base.filter((a) => combina(a, opcao)).length;
    }
    return mapa;
  };

  const gerencias = gerenciasDisponiveis(alertas);
  return {
    gerencia: contar(
      "gerencia",
      gerencias.map((g) => ({ valor: g })),
      (a, opcao) => a?.gerencia_id === opcao.valor,
    ),
    municipio: contar(
      "municipio",
      municipiosDisponiveis(alertas).map((m) => ({ valor: m })),
      (a, opcao) => a?.municipio === opcao.valor,
    ),
    severidade: contar(
      "severidade",
      OPCOES_SEVERIDADE,
      (a, opcao) => String(a?.severidade || "").toLowerCase() === opcao.valor,
    ),
    tipo: contar(
      "tipo",
      OPCOES_ABRANGENCIA,
      (a, opcao) => a?.tipo === opcao.valor,
    ),
    fonte: contar("fonte", OPCOES_FONTE, (a, opcao) =>
      fontesDoAlerta(a).some((fonte) => opcao.aliases.includes(fonte)),
    ),
  };
}

/** Linha factual do recorte: nº de alertas e soma de `n_focos` desses alertas. */
export function contarResumo(dados, filtros = {}, agora = Date.now()) {
  const lista = filtrarAlertas(dados, filtros, agora);
  return {
    alertas: lista.length,
    focos: lista.reduce((soma, a) => soma + (Number(a?.n_focos) || 0), 0),
  };
}

/** Gerências conhecidas: vêm das UCs e/ou dos alertas, ordenadas. */
export function gerenciasDisponiveis(alertas = [], ucs = []) {
  return [
    ...new Set(
      [...listaSegura(ucs).map((u) => u?.gerencia_id), ...listaSegura(alertas).map((a) => a?.gerencia_id)].filter(
        Boolean,
      ),
    ),
  ].sort();
}

/** Municípios com alerta no recorte, ordenados (join espacial IBGE, #63). */
export function municipiosDisponiveis(alertas = []) {
  return [
    ...new Set(listaSegura(alertas).map((a) => a?.municipio).filter(Boolean)),
  ].sort((x, y) => x.localeCompare(y, "pt-BR"));
}

/** Cópia mutável do estado padrão (o módulo nunca compartilha o objeto). */
export function filtrosVazios() {
  return { ...FILTROS_PADRAO };
}
