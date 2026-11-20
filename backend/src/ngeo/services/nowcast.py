"""Frente B  -  Nowcast de propagação de fogo ativo (F7).

Implementa o modelo em degrau 1 de PLANO_ARQUITETURA.md §11:
- Elipse de propagação (formulação clássica Huygens / Van Wagner / Alexander) dirigida por
  vetor de vento e taxa de avanço estimada.
- Projeção em horizontes operacionais (6 h, 12 h, 24 h).
- Avaliação de interceptação espacial contra limites de UCs ("vai atingir em ~N horas").
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np
from pyproj import Transformer
from shapely.geometry import MultiPolygon, Point, Polygon, mapping, shape

CRS_WGS84 = "EPSG:4326"
CRS_METRIC = "EPSG:5880"  # SIRGAS 2000 / Brazil Polyconic


def _transformar_geom(geom: Any, transformer: Any) -> Polygon | MultiPolygon | None:
    """Transforma geometria WGS84 para métrico (suporta Polygon e MultiPolygon)."""
    if geom is None:
        return None
    try:
        if hasattr(geom, "geoms"):
            polys = [
                Polygon([transformer(x, y) for x, y in p.exterior.coords])
                for p in geom.geoms
                if hasattr(p, "exterior")
            ]
            return MultiPolygon(polys) if polys else None
        if hasattr(geom, "exterior"):
            return Polygon([transformer(x, y) for x, y in geom.exterior.coords])
    except Exception:
        return None
    return None


@dataclass(frozen=True)
class ParametrosPropagacao:
    """Parâmetros físicos e meteorológicos para projeção."""

    vento_ms: float = 3.5  # Velocidade média em m/s
    vento_origem_deg: float = 90.0  # Direção de onde o vento sopra (90 = leste)
    taxa_base_kmh: float = 0.25  # Taxa de avanço sem vento (R0) em km/h
    frp_mw: float | None = None  # Potência radiativa do foco para modular intensidade

    @property
    def azimute_propagacao_deg(self) -> float:
        """Direção para onde o fogo se propaga (a favor do vento)."""
        return (self.vento_origem_deg + 180.0) % 360.0


@dataclass
class HorizontePropagacao:
    """Resultado geométrico e métrico de um horizonte temporal."""

    horas: int
    dist_frontal_km: float
    dist_traseira_km: float
    largura_max_km: float
    area_ha: float
    poligono_wgs84: Polygon
    atinge_uc: bool = False
    uc_id: int | None = None
    uc_nome: str | None = None


def _calcular_razoes_elipse(vento_ms: float) -> tuple[float, float]:
    """Calcula a razão comprimento/largura (L/W) e fator de aceleração pelo vento."""
    # Relação canônica de Alexander / Van Wagner
    lw = 1.0 + 0.25 * max(0.0, vento_ms)
    # Fator de aceleração frontal: vento de 10 m/s acelera avanço
    phi_w = 0.15 * (max(0.0, vento_ms) ** 1.35)
    return lw, phi_w


def gerar_elipse_propagacao(
    x0_m: float,
    y0_m: float,
    horas: float,
    params: ParametrosPropagacao,
    n_pontos: int = 36,
) -> tuple[Polygon, float, float, float, float]:
    """Gera o polígono elíptico de propagação no plano métrico (EPSG:5880).

    Retorna (polígono, dist_frontal_km, dist_traseira_km, largura_max_km, area_ha).
    """
    lw, phi_w = _calcular_razoes_elipse(params.vento_ms)

    # Modulação de intensidade por FRP se fornecida
    fator_frp = 1.0
    if params.frp_mw is not None and params.frp_mw > 0:
        fator_frp = 1.0 + min(1.5, math.log10(max(1.0, params.frp_mw)) * 0.2)

    # Taxa frontal (km/h) e traseira (backing)
    r_f = params.taxa_base_kmh * (1.0 + phi_w) * fator_frp
    # Taxa traseira diminui com vento forte
    r_b = r_f / (lw * 1.8)

    d_f_m = r_f * horas * 1000.0
    d_b_m = r_b * horas * 1000.0

    # Semi-eixos maior e menor
    a_m = (d_f_m + d_b_m) / 2.0
    b_m = a_m / lw

    # Deslocamento do centro da elipse a partir da ignição
    c_m = a_m - d_b_m

    # Ângulo do avanço em radianos (azimute 0 = norte, horário)
    ang_rad = math.radians(params.azimute_propagacao_deg)
    sin_a = math.sin(ang_rad)
    cos_a = math.cos(ang_rad)

    # Coordenadas do centro da elipse
    cx = x0_m + c_m * sin_a
    cy = y0_m + c_m * cos_a

    # Geração dos vértices no sistema local rotacionado
    coords: list[tuple[float, float]] = []
    thetas = np.linspace(0, 2 * np.pi, n_pontos, endpoint=False)
    for th in thetas:
        # Ponto na elipse canônica alinhada
        dx = b_m * math.cos(th)
        dy = a_m * math.sin(th)
        # Rotação pelo azimute de propagação
        rx = dx * cos_a + dy * sin_a
        ry = -dx * sin_a + dy * cos_a
        coords.append((cx + rx, cy + ry))

    coords.append(coords[0])  # fecha anel
    poly = Polygon(coords)
    area_ha = (math.pi * a_m * b_m) / 10000.0
    return poly, (d_f_m / 1000.0), (d_b_m / 1000.0), (2.0 * b_m / 1000.0), area_ha


def projetar_propagacao(
    lat: float,
    lon: float,
    horizontes_horas: list[int] | tuple[int, ...] = (6, 12, 24),
    params: ParametrosPropagacao | None = None,
    ucs_geoms: list[dict[str, Any]] | None = None,
) -> list[HorizontePropagacao]:
    """Projeta os polígonos de propagação nos horizontes temporais informados."""
    if params is None:
        params = ParametrosPropagacao()

    to_metric = Transformer.from_crs(CRS_WGS84, CRS_METRIC, always_xy=True).transform
    to_wgs84 = Transformer.from_crs(CRS_METRIC, CRS_WGS84, always_xy=True).transform

    x0_m, y0_m = to_metric(lon, lat)

    # Converte geometrias de UCs para métrico se fornecidas
    ucs_metric: list[dict[str, Any]] = []
    if ucs_geoms:
        for u in ucs_geoms:
            raw_g = u.get("geom")
            if raw_g:
                try:
                    g_wgs = shape(raw_g) if isinstance(raw_g, dict) else raw_g
                    g_m = _transformar_geom(g_wgs, to_metric)
                    if g_m is not None:
                        ucs_metric.append(
                            {
                                "id": u.get("id"),
                                "nome": u.get("nome"),
                                "geom_m": g_m,
                            }
                        )
                except Exception:
                    continue

    resultados: list[HorizontePropagacao] = []
    for h in sorted(horizontes_horas):
        poly_m, d_f, d_b, w_max, area_ha = gerar_elipse_propagacao(x0_m, y0_m, float(h), params)

        # Transforma vértices de volta para EPSG:4326
        wgs_coords = [to_wgs84(x, y) for x, y in poly_m.exterior.coords]
        poly_wgs = Polygon(wgs_coords)

        atinge = False
        hit_id = None
        hit_nome = None

        for u in ucs_metric:
            if poly_m.intersects(u["geom_m"]):
                atinge = True
                hit_id = u["id"]
                hit_nome = u["nome"]
                break

        resultados.append(
            HorizontePropagacao(
                horas=int(h),
                dist_frontal_km=round(d_f, 2),
                dist_traseira_km=round(d_b, 2),
                largura_max_km=round(w_max, 2),
                area_ha=round(area_ha, 1),
                poligono_wgs84=poly_wgs,
                atinge_uc=atinge,
                uc_id=hit_id,
                uc_nome=hit_nome,
            )
        )

    return resultados


def horizontes_para_geojson(
    horizontes: list[HorizontePropagacao],
    params: ParametrosPropagacao,
    origem_lat: float,
    origem_lon: float,
) -> dict[str, Any]:
    """Serializa os horizontes em um FeatureCollection GeoJSON."""
    features: list[dict[str, Any]] = [
        {
            "type": "Feature",
            "geometry": mapping(Point(origem_lon, origem_lat)),
            "properties": {
                "tipo": "origem_ignicao",
                "vento_ms": params.vento_ms,
                "vento_origem_deg": params.vento_origem_deg,
                "azimute_propagacao_deg": params.azimute_propagacao_deg,
            },
        }
    ]

    for h in horizontes:
        features.append(
            {
                "type": "Feature",
                "geometry": mapping(h.poligono_wgs84),
                "properties": {
                    "tipo": "horizonte_propagacao",
                    "horas": h.horas,
                    "dist_frontal_km": h.dist_frontal_km,
                    "dist_traseira_km": h.dist_traseira_km,
                    "largura_max_km": h.largura_max_km,
                    "area_ha": h.area_ha,
                    "atinge_uc": h.atinge_uc,
                    "uc_id": h.uc_id,
                    "uc_nome": h.uc_nome,
                },
            }
        )

    return {
        "type": "FeatureCollection",
        "features": features,
    }


def carregar_ucs_referencia(path: str | Path | None = None) -> list[dict[str, Any]]:
    """Carrega geometrias de UCs de referência a partir do GeoJSON."""
    from ngeo.core.config import get_settings

    if path is None:
        path = get_settings().referencia_ucs
    p = Path(path)
    if not p.exists():
        return []
    import json

    with p.open(encoding="utf-8") as fh:
        data = json.load(fh)
    ucs = []
    for f in data.get("features", []):
        props = f.get("properties", {})
        ucs.append(
            {
                "id": props.get("id"),
                "nome": props.get("nome_") or props.get("name") or f"UC-{props.get('id')}",
                "geom": f.get("geometry"),
            }
        )
    return ucs


def avaliar_alerta_propagacao(
    lat: float,
    lon: float,
    ucs_geoms: list[dict[str, Any]],
    params: ParametrosPropagacao | None = None,
) -> dict[str, Any] | None:
    """Verifica se há impacto em UC nos horizontes 6h, 12h ou 24h para foco externo."""
    horizontes = projetar_propagacao(
        lat=lat,
        lon=lon,
        horizontes_horas=(6, 12, 24),
        params=params,
        ucs_geoms=ucs_geoms,
    )

    impactos = [h for h in horizontes if h.atinge_uc]
    if not impactos:
        return None

    primeiro_impacto = min(impactos, key=lambda x: x.horas)
    if primeiro_impacto.horas <= 6:
        severidade = "critica"
    elif primeiro_impacto.horas <= 12:
        severidade = "alta"
    else:
        severidade = "media"

    return {
        "tipo": "PROPAGACAO",
        "severidade": severidade,
        "confianca": "media",
        "tempo_impacto_horas": primeiro_impacto.horas,
        "uc_id": primeiro_impacto.uc_id,
        "uc_nome": primeiro_impacto.uc_nome,
        "area_estimada_ha": primeiro_impacto.area_ha,
        "azimute_propagacao_deg": (params or ParametrosPropagacao()).azimute_propagacao_deg,
        "horizontes": [
            {
                "horas": h.horas,
                "area_ha": h.area_ha,
                "atinge_uc": h.atinge_uc,
            }
            for h in horizontes
        ],
    }


def estimar_parametros_locais(
    lat: float,
    lon: float,
    frp_mw: float | None = None,
) -> ParametrosPropagacao:
    """Estima parâmetros de vento e propagação predominantes na Amazônia paraense."""
    # Na Amazônia oriental/central (Pará), ventos alísios sopram de leste/sudeste (70° a 110°)
    # com velocidade média típica de 3.5 a 4.5 m/s durante a estiagem
    return ParametrosPropagacao(
        vento_ms=4.0,
        vento_origem_deg=90.0,
        taxa_base_kmh=0.25,
        frp_mw=frp_mw,
    )
