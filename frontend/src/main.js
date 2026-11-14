import "maplibre-gl/dist/maplibre-gl.css";
import maplibregl from "maplibre-gl";

const API = "http://localhost:8000/api";

const map = new maplibregl.Map({
  container: "map",
  style: "https://demotiles.maplibre.org/style.json",
  center: [-52.0, -3.0],
  zoom: 5,
});

map.addControl(new maplibregl.NavigationControl(), "top-right");

map.on("load", () => {
  fetch(`${API}/estado/geojson`)
    .then((r) => r.json())
    .then((data) => {
      map.addSource("estado", { type: "geojson", data });
      map.addLayer({
        id: "estado-line",
        type: "line",
        source: "estado",
        paint: { "line-color": "#8aa0c2", "line-width": 2 },
      });
    })
    .catch(() => {});

  fetch(`${API}/municipios/geojson`)
    .then((r) => r.json())
    .then((data) => {
      map.addSource("municipios", { type: "geojson", data });
      map.addLayer({
        id: "municipios-line",
        type: "line",
        source: "municipios",
        paint: { "line-color": "#5a6b85", "line-width": 0.6, "line-opacity": 0.6 },
      });
    })
    .catch(() => {});

  fetch(`${API}/ucs/geojson`)
    .then((r) => r.json())
    .then((data) => {
      map.addSource("ucs", { type: "geojson", data });
      map.addLayer({
        id: "ucs-fill",
        type: "fill",
        source: "ucs",
        paint: { "fill-color": "#1f6feb", "fill-opacity": 0.12 },
      });
      map.addLayer({
        id: "ucs-line",
        type: "line",
        source: "ucs",
        paint: { "line-color": "#1f6feb", "line-width": 1.5 },
      });
    })
    .catch(() => {});

  fetch(`${API}/zonas/geojson`)
    .then((r) => r.json())
    .then((data) => {
      map.addSource("zonas", { type: "geojson", data });
      map.addLayer({
        id: "zonas-fill",
        type: "fill",
        source: "zonas",
        paint: { "fill-color": "#ff6b35", "fill-opacity": 0.18 },
      });
      map.addLayer({
        id: "zonas-line",
        type: "line",
        source: "zonas",
        paint: { "line-color": "#ff6b35", "line-width": 1, "line-dasharray": [2, 2] },
      });
    })
    .catch(() => {});
});

const status = document.getElementById("status");
fetch(`${API}/health`)
  .then((r) => r.json())
  .then((d) => {
    status.textContent = `backend: ${d.status ?? "ok"} · alertas ${d.contagens?.alertas ?? 0}`;
  })
  .catch(() => {
    status.textContent = "backend: offline";
  });

const lista = document.getElementById("lista-alertas");
const detalhe = document.getElementById("detalhe-uc");

function severidadeCor(s) {
  const m = { BAIXA: "#7fb069", MEDIA: "#f2c14e", ALTA: "#ff6b35", CRITICA: "#d62828" };
  return m[String(s).toUpperCase()] || "#8aa0c2";
}

fetch(`${API}/focos?limite=2000`)
  .then((r) => r.json())
  .then((focos) => {
    if (!Array.isArray(focos)) return;
    focos.forEach((f) => {
      if (f.lat == null || f.lon == null) return;
      const tamanho = Math.max(6, Math.min(14, (f.raio_pixel_m || 375) / 30));
      const elFoco = document.createElement("div");
      elFoco.className = "foco-marker";
      elFoco.style.width = `${tamanho}px`;
      elFoco.style.height = `${tamanho}px`;
      elFoco.title = `${f.fonte} · ${f.confianca ?? ""}`;
      new maplibregl.Marker({ element: elFoco, anchor: "center" })
        .setLngLat([f.lon, f.lat])
        .addTo(map);
    });
  })
  .catch(() => {});

fetch(`${API}/alertas?horas=168`)
  .then((r) => r.json())
  .then((alertas) => {
    if (!Array.isArray(alertas) || alertas.length === 0) {
      lista.textContent = "sem alertas";
      return;
    }
    lista.innerHTML = "";
    alertas.forEach((a) => {
      const el = document.createElement("div");
      el.className = "alerta-item";
      el.style.borderLeft = `3px solid ${severidadeCor(a.severidade)}`;
      el.innerHTML = `<strong>${a.uc_nome ?? "UC"}</strong><br><small>${a.severidade} · ${a.n_focos} focos · ${a.gerencia_id}</small>`;
      el.addEventListener("click", () => {
        detalhe.innerHTML = `<strong>${a.uc_nome}</strong><br>Severidade: ${a.severidade}<br>Confiança: ${a.confianca}<br>Focos: ${a.n_focos}<br>Fontes: ${(a.fontes || []).join(", ")}<br>Zona: ${a.zona_sigla ?? "-"} ${a.zona_texto ?? ""}`;
        if (a.lat != null && a.lon != null) map.flyTo({ center: [a.lon, a.lat], zoom: 8 });
      });
      lista.appendChild(el);

      if (a.lat != null && a.lon != null) {
        const tamanho = Math.max(10, Math.min(28, (a.raio_pixel_m || 375) / 20));
        const elMarker = document.createElement("div");
        elMarker.className = "fogo-marker";
        elMarker.style.width = `${tamanho}px`;
        elMarker.style.height = `${tamanho}px`;
        elMarker.style.background = severidadeCor(a.severidade);
        elMarker.title = `${a.severidade} · ${a.n_focos} focos`;
        elMarker.addEventListener("click", () => el.click());
        new maplibregl.Marker({ element: elMarker, anchor: "center" })
          .setLngLat([a.lon, a.lat])
          .addTo(map);
      }
    });
  })
  .catch(() => {
    lista.textContent = "falha ao carregar alertas";
  });

const tempo = document.getElementById("tempo");
const janela = document.getElementById("janela");
tempo.addEventListener("input", () => {
  janela.textContent = `${tempo.value}h`;
});

const temaBtn = document.getElementById("tema");
const aplicarTema = (t) => {
  document.documentElement.dataset.theme = t;
  temaBtn.textContent = t === "light" ? "☾" : "◐";
  localStorage.setItem("ngeo-tema", t);
};
aplicarTema(localStorage.getItem("ngeo-tema") || "dark");
temaBtn.addEventListener("click", () => {
  aplicarTema(document.documentElement.dataset.theme === "dark" ? "light" : "dark");
});
