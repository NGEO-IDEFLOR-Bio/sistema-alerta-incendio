/**
 * Simbologia vetorial de severidade (mapa).
 *
 * Os quatro símbolos continuam sendo dados — não ícones de navegação — mas o
 * mapa deixa de depender de glifos de fonte. Cada símbolo é um SVG com casing
 * branco de 1,5 px, desenhado no mesmo grid de 24×24 e colorido pelo token do
 * tema. A nota e os chips mantêm o glifo equivalente com rótulo.
 */

export const SEV_RANK = Object.freeze({
  BAIXA: 1,
  MEDIA: 2,
  ALTA: 3,
  CRITICA: 4,
});

export const SEV_KEY = Object.freeze({
  BAIXA: "baixa",
  MEDIA: "media",
  ALTA: "alta",
  CRITICA: "critica",
});

export function sevRank(severidade) {
  return SEV_RANK[String(severidade || "").toUpperCase()] || 0;
}

export function sevKey(severidade) {
  return SEV_KEY[String(severidade || "").toUpperCase()] || "baixa";
}

const DIAMANTE = "M12 2.2 21.8 12 12 21.8 2.2 12Z";
const DIAMANTE_INTERNO = "M12 7.2 16.8 12 12 16.8 7.2 12Z";
const TRIANGULO = "M12 2.4 22 20.6H2Z";

const CORPO = {
  BAIXA: (cor) =>
    `<path d="${DIAMANTE}" fill="none" stroke="#fff" stroke-width="3.4" stroke-linejoin="round"/>` +
    `<path d="${DIAMANTE}" fill="none" stroke="${cor}" stroke-width="1.5" stroke-linejoin="round"/>`,
  MEDIA: (cor) =>
    `<path d="${DIAMANTE}" fill="none" stroke="#fff" stroke-width="3.4" stroke-linejoin="round"/>` +
    `<path d="${DIAMANTE}" fill="none" stroke="${cor}" stroke-width="1.5" stroke-linejoin="round"/>` +
    `<path d="${DIAMANTE_INTERNO}" fill="${cor}"/>`,
  ALTA: (cor) =>
    `<path d="${TRIANGULO}" fill="#fff" stroke="#fff" stroke-width="3.2" stroke-linejoin="round"/>` +
    `<path d="${TRIANGULO}" fill="${cor}" stroke="${cor}" stroke-width="1" stroke-linejoin="round"/>`,
  CRITICA: (cor) =>
    `<path d="${DIAMANTE}" fill="#fff" stroke="#fff" stroke-width="3.2" stroke-linejoin="round"/>` +
    `<path d="${DIAMANTE}" fill="${cor}"/>`,
};

/** SVG 48×48 (24 CSS px com pixelRatio 2) do símbolo de severidade. */
export function svgIconeSeveridade(severidade, cor) {
  const chave = String(severidade || "").toUpperCase();
  const corpo = CORPO[chave] || CORPO.BAIXA;
  return (
    `<svg xmlns="http://www.w3.org/2000/svg" width="48" height="48" viewBox="0 0 24 24">` +
    `${corpo(cor)}</svg>`
  );
}

/** SVG 64×64 (32 CSS px) do anel tracejado de sinal isolado. */
export function svgAnelIsolado(cor) {
  return (
    `<svg xmlns="http://www.w3.org/2000/svg" width="64" height="64" viewBox="0 0 32 32">` +
    `<circle cx="16" cy="16" r="15" fill="none" stroke="${cor}" ` +
    `stroke-width="1.2" stroke-dasharray="3 3"/></svg>`
  );
}

/** Decodifica um SVG em HTMLImageElement para `map.addImage`. */
export function carregarSvg(svg) {
  return new Promise((resolve, reject) => {
    const img = new Image();
    img.onload = () => resolve(img);
    img.onerror = () => reject(new Error("não foi possível carregar o SVG da simbologia"));
    img.src = `data:image/svg+xml;charset=utf-8,${encodeURIComponent(svg)}`;
  });
}
