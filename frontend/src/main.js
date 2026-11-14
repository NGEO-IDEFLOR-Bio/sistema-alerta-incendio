import "maplibre-gl/dist/maplibre-gl.css";
import maplibregl from "maplibre-gl";

const map = new maplibregl.Map({
  container: "map",
  style: "https://demotiles.maplibre.org/style.json",
  center: [-52.0, -3.0],
  zoom: 5,
});

map.addControl(new maplibregl.NavigationControl(), "top-right");