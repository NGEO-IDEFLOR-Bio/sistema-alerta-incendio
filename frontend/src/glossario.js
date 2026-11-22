/**
 * Glossário vinculante do instrumento  -  docs/DESIGN.md §7.
 *
 * Um conceito, um nome. O HUD não troca foco por evento nem evento por alerta.
 * Não é texto de ajuda (D-011): são os rótulos canônicos que aparecem na tela.
 * O contrato é verificado por `tests/test_glossario_hud.py`  -  mudar um rótulo
 * aqui exige mudar o HTML e o teste no mesmo commit.
 */

export const GLOSSARIO = {
  foco: {
    rotulo: "foco",
    plural: "focos",
    definicao: "leitura bruta de um sensor",
  },
  evento: {
    rotulo: "evento",
    plural: "eventos",
    definicao: "focos consolidados no espaço e no tempo (grupo)",
  },
  alerta: {
    rotulo: "alerta",
    plural: "alertas",
    definicao: "notificação emitida à Gerência Regional",
  },
  sinal_isolado: {
    rotulo: "sinal isolado",
    definicao: "foco único diurno sem confirmação cruzada; anel tracejado no mapa",
  },
  incerteza: {
    rotulo: "incerteza",
    definicao: "raio real do pixel do sensor (375 m a 2 km)",
  },
  severidade: {
    rotulo: "severidade",
    definicao: "porte do evento (baixa / média / alta / crítica)",
  },
  confianca: {
    rotulo: "confiança",
    definicao: "grau de concordância entre sensores",
  },
  abrangencia: {
    rotulo: "abrangência",
    definicao: "relação do evento com a UC: dentro ou entorno",
  },
};

/** Rótulos compostos usados pelo HUD. */
export const ROTULOS = {
  fila: `Fila de ${GLOSSARIO.alerta.plural}`,
  detalhe: `UC / ${GLOSSARIO.evento.rotulo}`,
  sinalIsolado: GLOSSARIO.sinal_isolado.rotulo,
  abrangencia: GLOSSARIO.abrangencia.rotulo,
  semAlertas: `Sem ${GLOSSARIO.alerta.plural} no recorte`,
  carregando: `Carregando ${GLOSSARIO.alerta.plural}`,
};
