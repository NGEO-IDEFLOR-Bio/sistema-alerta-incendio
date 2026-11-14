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

const status = document.getElementById("status");
const lista = document.getElementById("lista-alertas");
const detalhe = document.getElementById("detalhe-uc");

let todosAlertas = [];
let todosFocos = [];

function severidadeCor(s) {
  const m = { BAIXA: "#7fb069", MEDIA: "#f2c14e", ALTA: "#ff6b35", CRITICA: "#d62828" };
  return m[String(s).toUpperCase()] || "#8aa0c2";
}

function mostrarDetalheAlerta(a) {
  detalhe.innerHTML = `
    <strong>${a.uc_nome ?? "UC"}</strong><br>
    Gerência: ${a.gerencia_id ?? "-"}<br>
    Severidade: ${a.severidade}<br>
    Confiança: ${a.confianca}<br>
    Focos: ${a.n_focos}<br>
    Fontes: ${(a.fontes || []).join(", ") || "-"}<br>
    Zona: ${a.zona_sigla ?? "-"} ${a.zona_texto ?? ""}<br>
    Posição: ${a.lat != null ? a.lat.toFixed(5) + ", " + a.lon.toFixed(5) : "-"}
  `;
  if (a.lat != null && a.lon != null) map.flyTo({ center: [a.lon, a.lat], zoom: 8 });
}

function fmtData(iso) {
  if (!iso) return "-";
  try {
    const d = new Date(iso);
    const pad = (n) => String(n).padStart(2, "0");
    return `${pad(d.getUTCDate())}/${pad(d.getUTCMonth() + 1)}/${d.getUTCFullYear()} ${pad(d.getUTCHours())}:${pad(d.getUTCMinutes())} UTC`;
  } catch {
    return iso;
  }
}

function mostrarDetalheFoco(f) {
  detalhe.innerHTML = `
    <div class="detalhe-titulo">Foco</div>
    <div class="detalhe-linha"><span>Fonte</span><strong>${f.fonte}</strong></div>
    <div class="detalhe-linha"><span>Satélite</span><strong>${f.satelite ?? "-"}</strong></div>
    <div class="detalhe-linha"><span>Confiança</span><strong>${f.confianca ?? "-"}</strong></div>
    <div class="detalhe-linha"><span>FRP</span><strong>${f.frp_mw ?? "-"} MW</strong></div>
    <div class="detalhe-linha"><span>Raio</span><strong>${f.raio_pixel_m ?? "-"} m</strong></div>
    <div class="detalhe-linha"><span>Aquisição</span><strong>${fmtData(f.acquisition_time)}</strong></div>
    <div class="detalhe-linha"><span>Posição</span><strong>${f.lat.toFixed(5)}, ${f.lon.toFixed(5)}</strong></div>
  `;
  if (f.lat != null && f.lon != null) map.flyTo({ center: [f.lon, f.lat], zoom: 9 });
}

function renderLista() {
  const g = document.getElementById("f-gerencia").value;
  const s = document.getElementById("f-severidade").value;
  const t = document.getElementById("f-tipo").value;
  const filtrados = todosAlertas.filter((a) =>
    (!g || a.gerencia_id === g) &&
    (!s || String(a.severidade).toLowerCase() === s) &&
    (!t || a.tipo === t)
  );

  lista.innerHTML = "";
  if (filtrados.length === 0) {
    lista.textContent = "sem alertas";
    return;
  }
  filtrados.forEach((a) => {
    const el = document.createElement("div");
    el.className = "alerta-item";
    el.style.borderLeft = `3px solid ${severidadeCor(a.severidade)}`;
    el.innerHTML = `<strong>${a.uc_nome ?? "UC"}</strong><br><small>${a.severidade} · ${a.n_focos} focos · ${a.gerencia_id}</small>`;
    el.addEventListener("click", () => mostrarDetalheAlerta(a));
    lista.appendChild(el);
  });
}

fetch(`${API}/health`)
  .then((r) => r.json())
  .then((d) => {
    status.textContent = `backend: ${d.status ?? "ok"} · alertas ${d.contagens?.alertas ?? 0} · focos ${d.contagens?.focos ?? 0}`;
  })
  .catch(() => {
    status.textContent = "backend: offline";
  });

fetch(`${API}/alertas?horas=168`)
  .then((r) => r.json())
  .then((alertas) => {
    todosAlertas = Array.isArray(alertas) ? alertas : [];
    // popular select de gerências
    const sel = document.getElementById("f-gerencia");
    const gerencias = [...new Set(todosAlertas.map((a) => a.gerencia_id).filter(Boolean))];
    gerencias.forEach((g) => {
      const opt = document.createElement("option");
      opt.value = g;
      opt.textContent = g;
      sel.appendChild(opt);
    });
    renderLista();

    todosAlertas.forEach((a) => {
      if (a.lat == null || a.lon == null) return;
      const tamanho = Math.max(10, Math.min(28, 14));
      const elMarker = document.createElement("div");
      elMarker.className = "fogo-marker";
      elMarker.style.width = `${tamanho}px`;
      elMarker.style.height = `${tamanho}px`;
      elMarker.style.background = severidadeCor(a.severidade);
      elMarker.title = `${a.severidade} · ${a.n_focos} focos`;
      elMarker.addEventListener("click", (e) => {
        e.stopPropagation();
        mostrarDetalheAlerta(a);
        new maplibregl.Popup({ closeOnClick: true, offset: 10 })
          .setLngLat([a.lon, a.lat])
          .setHTML(`<strong>${a.uc_nome ?? "UC"}</strong><br>${a.severidade} · ${a.n_focos} focos`)
          .addTo(map);
      });
      new maplibregl.Marker({ element: elMarker, anchor: "center" })
        .setLngLat([a.lon, a.lat])
        .addTo(map);
    });
  })
  .catch(() => {
    lista.textContent = "falha ao carregar alertas";
  });

fetch(`${API}/focos?limite=2000`)
  .then((r) => r.json())
  .then((focos) => {
    todosFocos = Array.isArray(focos) ? focos : [];
    todosFocos.forEach((f) => {
      if (f.lat == null || f.lon == null) return;
      const tamanho = Math.max(6, Math.min(14, (f.raio_pixel_m || 375) / 30));
      const elFoco = document.createElement("div");
      elFoco.className = "foco-marker";
      elFoco.style.width = `${tamanho}px`;
      elFoco.style.height = `${tamanho}px`;
      elFoco.title = `${f.fonte} · ${f.confianca ?? ""}`;
      elFoco.addEventListener("click", (e) => {
        e.stopPropagation();
        mostrarDetalheFoco(f);
        new maplibregl.Popup({ closeOnClick: true, offset: 8 })
          .setLngLat([f.lon, f.lat])
          .setHTML(`<strong>Foco</strong><br>${f.fonte}<br>conf: ${f.confianca ?? "-"}<br>FRP: ${f.frp_mw ?? "-"} MW<br>${fmtData(f.acquisition_time)}`)
          .addTo(map);
      });
      new maplibregl.Marker({ element: elFoco, anchor: "center" })
        .setLngLat([f.lon, f.lat])
        .addTo(map);
    });
  })
  .catch(() => {});

["f-gerencia", "f-severidade", "f-tipo"].forEach((id) => {
  document.getElementById(id).addEventListener("change", renderLista);
});

map.on("load", () => {
  fetch(`${API}/estado/geojson`)
    .then((r) => r.json())
    .then((data) => {
      map.addSource("estado", { type: "geojson", data });
      map.addLayer({ id: "estado-line", type: "line", source: "estado", paint: { "line-color": "#8aa0c2", "line-width": 2 } });
    })
    .catch(() => {});

  fetch(`${API}/municipios/geojson`)
    .then((r) => r.json())
    .then((data) => {
      map.addSource("municipios", { type: "geojson", data });
      map.addLayer({ id: "municipios-line", type: "line", source: "municipios", paint: { "line-color": "#5a6b85", "line-width": 0.6, "line-opacity": 0.6 } });
    })
    .catch(() => {});

  fetch(`${API}/ucs/geojson`)
    .then((r) => r.json())
    .then((data) => {
      map.addSource("ucs", { type: "geojson", data });
      map.addLayer({ id: "ucs-fill", type: "fill", source: "ucs", paint: { "fill-color": "#1f6feb", "fill-opacity": 0.12 } });
      map.addLayer({ id: "ucs-line", type: "line", source: "ucs", paint: { "line-color": "#1f6feb", "line-width": 1.5 } });

      map.on("click", "ucs-fill", (e) => {
        const p = e.features?.[0]?.properties || {};
        detalhe.innerHTML = `
          <div class="detalhe-titulo">Unidade de Conservação</div>
          <div class="detalhe-linha"><span>Nome</span><strong>${p.nome ?? p.nome_ ?? "-"}</strong></div>
          <div class="detalhe-linha"><span>ID</span><strong>${p.id ?? "-"}</strong></div>
          <div class="detalhe-linha"><span>Gerência</span><strong>${p.gerencia ?? p.GERENCIA ?? "-"}</strong></div>
        `;
      });
      map.on("mouseenter", "ucs-fill", () => { map.getCanvas().style.cursor = "pointer"; });
      map.on("mouseleave", "ucs-fill", () => { map.getCanvas().style.cursor = ""; });
    })
    .catch(() => {});

  fetch(`${API}/zonas/geojson`)
    .then((r) => r.json())
    .then((data) => {
      map.addSource("zonas", { type: "geojson", data });
      map.addLayer({ id: "zonas-fill", type: "fill", source: "zonas", paint: { "fill-color": "#ff6b35", "fill-opacity": 0.18 } });
      map.addLayer({ id: "zonas-line", type: "line", source: "zonas", paint: { "line-color": "#ff6b35", "line-width": 1, "line-dasharray": [2, 2] } });
    })
    .catch(() => {});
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
