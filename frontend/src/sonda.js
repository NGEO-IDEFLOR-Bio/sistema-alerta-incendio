/**
 * Sonda por coordenada (#66): o gestor cola "lat, lon" na busca e o sistema
 * mostra onde a coordenada cai e o que está perto.
 *
 * Módulo puro (sem DOM) para poder ser testado com `node --test`.
 */

export function parsearCoordenada(texto) {
  if (typeof texto !== "string") return null;
  const t = texto.replace(/\u2212/g, "-").trim();
  if (!t) return null;

  // Decimal com ponto: "-1.017863, -55.362177" / "−1.017863; -55.362177"
  let m = t.match(/^([+-]?\d+(?:\.\d+)?)\s*[,;]\s*([+-]?\d+(?:\.\d+)?)$/);
  if (m) return validar(Number(m[1]), Number(m[2]));

  // Decimal com vírgula: "-1,017863, -55,362177"
  m = t.match(/^([+-]?\d+),(\d+)\s*[,;]\s*([+-]?\d+),(\d+)$/);
  if (m) return validar(Number(`${m[1]}.${m[2]}`), Number(`${m[3]}.${m[4]}`));

  return null;
}

function validar(lat, lon) {
  if (!Number.isFinite(lat) || !Number.isFinite(lon)) return null;
  if (lat < -90 || lat > 90 || lon < -180 || lon > 180) return null;
  return { lat, lon };
}
