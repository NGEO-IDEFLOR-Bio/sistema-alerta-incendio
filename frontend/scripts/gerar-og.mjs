import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { chromium } from "@playwright/test";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const FRONTEND_DIR = path.resolve(__dirname, "..");
const PUBLIC_DIR = path.join(FRONTEND_DIR, "public");
const OUT_PATH = path.join(PUBLIC_DIR, "og-image.png");

function fontBase64(fileName) {
  const buf = fs.readFileSync(path.join(PUBLIC_DIR, "fonts", fileName));
  return buf.toString("base64");
}

function buildParaSvgPath() {
  const geo = JSON.parse(
    fs.readFileSync(path.join(PUBLIC_DIR, "geo", "para-uf.geojson"), "utf8"),
  );
  const ring = geo.features[0].geometry.coordinates[0];
  let minX = Infinity;
  let maxX = -Infinity;
  let minY = Infinity;
  let maxY = -Infinity;
  for (const [lon, lat] of ring) {
    if (lon < minX) minX = lon;
    if (lon > maxX) maxX = lon;
    if (lat < minY) minY = lat;
    if (lat > maxY) maxY = lat;
  }

  const size = 440;
  const pad = 20;
  const spanX = maxX - minX;
  const spanY = maxY - minY;
  const scale = (size - pad * 2) / Math.max(spanX, spanY);
  const offsetX = (size - spanX * scale) / 2;
  const offsetY = (size - spanY * scale) / 2;

  const project = ([lon, lat]) => {
    const x = offsetX + (lon - minX) * scale;
    const y = size - (offsetY + (lat - minY) * scale);
    return [x, y];
  };

  const d =
    ring
      .map((pt, i) => {
        const [x, y] = project(pt);
        return `${i === 0 ? "M" : "L"}${x.toFixed(1)},${y.toFixed(1)}`;
      })
      .join(" ") + " Z";

  // Pontos representativos (em coordenadas aproximadas do Pará) para compor a leitura cartográfica
  const pontos = [
    { lon: -51.8, lat: -1.4, cor: "#ef4444", r: 6.5, anel: 22 },
    { lon: -54.7, lat: -2.6, cor: "#fb923c", r: 5.5, anel: 18 },
    { lon: -50.2, lat: -5.8, cor: "#f59e0b", r: 5, anel: 16 },
    { lon: -52.4, lat: -7.2, cor: "#38bdf8", r: 4.5, anel: 14 },
  ].map((p) => {
    const [cx, cy] = project([p.lon, p.lat]);
    return { ...p, cx: cx.toFixed(1), cy: cy.toFixed(1) };
  });

  return { d, size, pontos };
}

async function main() {
  const brandSvg = fs.readFileSync(path.join(PUBLIC_DIR, "brand-mark.svg"), "utf8");
  const brandDataUri = `data:image/svg+xml;base64,${Buffer.from(brandSvg).toString("base64")}`;
  const { d, size, pontos } = buildParaSvgPath();

  const html = `<!doctype html>
<html lang="pt-BR">
<head>
<meta charset="utf-8" />
<style>
  @font-face {
    font-family: "Rawline";
    src: url("data:font/woff2;base64,${fontBase64("rawline-400.woff2")}") format("woff2");
    font-weight: 400;
  }
  @font-face {
    font-family: "Rawline";
    src: url("data:font/woff2;base64,${fontBase64("rawline-600.woff2")}") format("woff2");
    font-weight: 600;
  }
  @font-face {
    font-family: "Rawline";
    src: url("data:font/woff2;base64,${fontBase64("rawline-700.woff2")}") format("woff2");
    font-weight: 700;
  }
  @font-face {
    font-family: "Rawline";
    src: url("data:font/woff2;base64,${fontBase64("rawline-800.woff2")}") format("woff2");
    font-weight: 800;
  }
  @font-face {
    font-family: "JetBrains Mono";
    src: url("data:font/woff2;base64,${fontBase64("JetBrainsMono-Regular.woff2")}") format("woff2");
    font-weight: 400;
  }
  @font-face {
    font-family: "JetBrains Mono";
    src: url("data:font/woff2;base64,${fontBase64("JetBrainsMono-Bold.woff2")}") format("woff2");
    font-weight: 700;
  }

  * { box-sizing: border-box; margin: 0; padding: 0; }

  body {
    width: 1200px;
    height: 630px;
    overflow: hidden;
    background: #090e1a;
    color: #e8eef7;
    font-family: "Rawline", sans-serif;
    position: relative;
  }

  .canvas {
    width: 1200px;
    height: 630px;
    position: relative;
    display: grid;
    grid-template-columns: 1.18fr 0.82fr;
    align-items: center;
    padding: 64px 72px;
    background:
      radial-gradient(circle at 82% 45%, rgba(16, 185, 129, 0.10) 0%, transparent 52%),
      radial-gradient(circle at 18% 15%, rgba(56, 189, 248, 0.06) 0%, transparent 45%),
      linear-gradient(135deg, #090e1a 0%, #0d1527 100%);
  }

  /* Grade cartográfica sutil */
  .grid-bg {
    position: absolute;
    inset: 0;
    background-image:
      linear-gradient(to right, rgba(148, 163, 184, 0.045) 1px, transparent 1px),
      linear-gradient(to bottom, rgba(148, 163, 184, 0.045) 1px, transparent 1px);
    background-size: 60px 60px;
    mask-image: linear-gradient(to right, rgba(0,0,0,0.35), rgba(0,0,0,0.9));
    pointer-events: none;
  }

  /* Filete superior institucional */
  .top-bar {
    position: absolute;
    top: 0;
    left: 0;
    right: 0;
    height: 5px;
    background: linear-gradient(90deg, #1f9d55 0%, #10b981 55%, #38bdf8 100%);
  }

  .col-texto {
    position: relative;
    z-index: 2;
    display: flex;
    flex-direction: column;
    justify-content: space-between;
    height: 100%;
    padding-right: 28px;
  }

  .lockup {
    display: flex;
    align-items: center;
    gap: 18px;
  }

  .lockup img {
    width: 58px;
    height: 58px;
    border-radius: 14px;
    box-shadow: 0 8px 24px rgba(0, 0, 0, 0.45);
  }

  .lockup-txt {
    display: flex;
    flex-direction: column;
    gap: 3px;
  }

  .lockup-sigla {
    font-size: 22px;
    font-weight: 800;
    letter-spacing: 0.02em;
    color: #e8eef7;
  }

  .lockup-sigla span {
    font-weight: 600;
    color: #8da2c4;
  }

  .lockup-sub {
    font-family: "JetBrains Mono", monospace;
    font-size: 12.5px;
    letter-spacing: 0.08em;
    text-transform: uppercase;
    color: #10b981;
  }

  .hero {
    display: flex;
    flex-direction: column;
    gap: 20px;
  }

  h1 {
    font-size: 54px;
    line-height: 1.08;
    font-weight: 800;
    letter-spacing: -0.02em;
    color: #f8fafc;
  }

  .desc {
    font-size: 21px;
    line-height: 1.48;
    font-weight: 400;
    color: #c6d3e6;
    max-width: 560px;
  }

  .meta-row {
    display: flex;
    align-items: center;
    gap: 14px;
    font-family: "JetBrains Mono", monospace;
    font-size: 13.5px;
    color: #8da2c4;
    padding-top: 18px;
    border-top: 1px solid #1f2b47;
    max-width: 540px;
  }

  .meta-dot {
    width: 7px;
    height: 7px;
    border-radius: 50%;
    background: #10b981;
    box-shadow: 0 0 10px rgba(16, 185, 129, 0.7);
    flex-shrink: 0;
  }

  .meta-sep {
    color: #2f426c;
  }

  .col-mapa {
    position: relative;
    z-index: 2;
    display: flex;
    align-items: center;
    justify-content: center;
    height: 100%;
  }

  .mapa-card {
    position: relative;
    width: 440px;
    height: 440px;
    display: flex;
    align-items: center;
    justify-content: center;
  }

  .coord-tag {
    position: absolute;
    bottom: 6px;
    right: 12px;
    font-family: "JetBrains Mono", monospace;
    font-size: 11.5px;
    color: #6b7f9e;
    letter-spacing: 0.04em;
  }
</style>
</head>
<body>
  <div class="canvas">
    <div class="top-bar"></div>
    <div class="grid-bg"></div>

    <div class="col-texto">
      <div class="lockup">
        <img src="${brandDataUri}" alt="NGEO / IDEFLOR-Bio" />
        <div class="lockup-txt">
          <div class="lockup-sigla">NGEO <span>· IDEFLOR-Bio</span></div>
          <div class="lockup-sub">Monitoramento Geoespacial · Pará</div>
        </div>
      </div>

      <div class="hero">
        <h1>Sistema de Alerta de<br/>Incêndio Florestal</h1>
        <p class="desc">Detecção orbital multi-sensor e roteamento por Gerência Regional nas Unidades de Conservação Estaduais.</p>
      </div>

      <div class="meta-row">
        <span class="meta-dot"></span>
        <span>VIIRS · GOES-16 · INPE</span>
        <span class="meta-sep">|</span>
        <span>29 UCs · 9 Gerências</span>
      </div>
    </div>

    <div class="col-mapa">
      <div class="mapa-card">
        <svg width="${size}" height="${size}" viewBox="0 0 ${size} ${size}" xmlns="http://www.w3.org/2000/svg">
          <defs>
            <linearGradient id="paraFill" x1="0%" y1="0%" x2="100%" y2="100%">
              <stop offset="0%" stop-color="#10b981" stop-opacity="0.14" />
              <stop offset="100%" stop-color="#064e3b" stop-opacity="0.06" />
            </linearGradient>
            <filter id="glow" x="-50%" y="-50%" width="200%" height="200%">
              <feGaussianBlur stdDeviation="4" result="blur" />
              <feMerge>
                <feMergeNode in="blur" />
                <feMergeNode in="SourceGraphic" />
              </feMerge>
            </filter>
          </defs>

          <!-- Retículo sutil -->
          <circle cx="${size / 2}" cy="${size / 2}" r="196" fill="none" stroke="#1f2b47" stroke-width="1" stroke-dasharray="3 6" />

          <!-- Contorno do Pará -->
          <path d="${d}" fill="url(#paraFill)" stroke="#10b981" stroke-opacity="0.55" stroke-width="1.8" stroke-linejoin="round" />

          <!-- Pontos de foco com anel de incerteza do pixel -->
          ${pontos
            .map(
              (p) => `
            <circle cx="${p.cx}" cy="${p.cy}" r="${p.anel}" fill="${p.cor}" fill-opacity="0.08" stroke="${p.cor}" stroke-opacity="0.45" stroke-width="1.2" stroke-dasharray="3 3" />
            <circle cx="${p.cx}" cy="${p.cy}" r="${p.r}" fill="${p.cor}" stroke="#090e1a" stroke-width="1.6" filter="url(#glow)" />
          `,
            )
            .join("")}
        </svg>
        <div class="coord-tag">SIRGAS 2000 · PA</div>
      </div>
    </div>
  </div>
</body>
</html>`;

  const browser = await chromium.launch();
  try {
    const page = await browser.newPage({
      viewport: { width: 1200, height: 630 },
      deviceScaleFactor: 1,
    });
    await page.setContent(html, { waitUntil: "load" });
    await page.evaluate(() => document.fonts.ready);
    const buf = await page.screenshot({ type: "png" });
    fs.writeFileSync(OUT_PATH, buf);
  } finally {
    await browser.close();
  }

  const stat = fs.statSync(OUT_PATH);
  console.log(`OG image generated: ${OUT_PATH} (${Math.round(stat.size / 1024)} KB)`);
}

main().catch((err) => {
  console.error(err);
  process.exit(1);
});
