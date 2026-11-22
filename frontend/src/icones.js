/**
 * Conjunto único de ícones do instrumento  -  docs/DESIGN.md §6.
 *
 * Regras:
 * - caixa 24×24, traço 1,5, uso em 14/16/20 px; `currentColor` herda o papel de cor.
 * - navegação e ação usam estes ícones; símbolos de severidade (◇ ◈ ▲ ◆) são DADO,
 *   continuam em texto e sempre aparecem com rótulo.
 * - nenhum glifo Unicode solto (‹ › ↺ ▾ ▶ ×) no chrome do HUD ou da nota.
 */

const SVG = (corpo, tamanho, preenchido) =>
  `<svg class="ico" width="${tamanho}" height="${tamanho}" viewBox="0 0 24 24" ` +
  `fill="${preenchido ? "currentColor" : "none"}" stroke="${preenchido ? "none" : "currentColor"}" ` +
  `stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round" ` +
  `aria-hidden="true" focusable="false">${corpo}</svg>`;

const ICONES = {
  camadas: {
    corpo:
      '<path d="M12 3 3 7.5l9 4.5 9-4.5L12 3Z"/><path d="m3 12.5 9 4.5 9-4.5"/><path d="m3 17 9 4.5 9-4.5"/>',
  },
  "chevron-esq": { corpo: '<path d="m14.5 6-6 6 6 6"/>' },
  "chevron-dir": { corpo: '<path d="m9.5 6 6 6-6 6"/>' },
  "chevron-baixo": { corpo: '<path d="m6 9.5 6 6 6-6"/>' },
  "chevron-cima": { corpo: '<path d="m6 14.5 6-6 6 6"/>' },
  atualizar: {
    corpo: '<path d="M21 12a9 9 0 1 1-9-9c2.5 0 4.9 1 6.7 2.7L21 8"/><path d="M21 3v5h-5"/>',
  },
  copiar: {
    corpo: '<rect x="9" y="9" width="11" height="11" rx="2"/><path d="M5 15V6a2 2 0 0 1 2-2h9"/>',
  },
  fechar: { corpo: '<path d="M6 6 18 18"/><path d="M18 6 6 18"/>' },
  externo: { corpo: '<path d="M8 16 16 8"/><path d="M9 8h7v7"/>' },
  buscar: {
    corpo: '<circle cx="11" cy="11" r="6.5"/><path d="m16 16 4 4"/>',
  },
  reproduzir: { corpo: '<path d="M8.5 5.2v13.6L19 12 8.5 5.2Z"/>', preenchido: true },
  pausar: {
    corpo:
      '<rect x="7" y="5" width="3.6" height="14" rx="1"/><rect x="13.4" y="5" width="3.6" height="14" rx="1"/>',
    preenchido: true,
  },
  sol: {
    corpo:
      '<circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4M2 12h2M20 12h2M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4"/>',
  },
  lua: { corpo: '<path d="M20.5 13.5A8.5 8.5 0 1 1 10.5 3.5a7 7 0 0 0 10 10Z"/>' },
  mais: { corpo: '<path d="M12 6v12M6 12h12"/>' },
  menos: { corpo: '<path d="M6 12h12"/>' },
};

/** Devolve o SVG de um ícone do conjunto. `nome` inexistente devolve string vazia. */
export function icone(nome, tamanho = 16) {
  const def = ICONES[nome];
  if (!def) return "";
  return SVG(def.corpo, tamanho, Boolean(def.preenchido));
}

/** Injeta o SVG nos elementos `data-icone="nome"` (HTML estático do HUD e da nota). */
export function hidratarIcones(raiz = document) {
  raiz.querySelectorAll("[data-icone]").forEach((el) => {
    const tamanho = Number(el.dataset.tamanho) || 16;
    const svg = icone(el.dataset.icone, tamanho);
    if (svg) el.innerHTML = svg;
  });
}

export { ICONES };
