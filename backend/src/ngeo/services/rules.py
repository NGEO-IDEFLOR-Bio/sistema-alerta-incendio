"""Motor de regras (F3)  -  config-driven por `config_alerta`.

Aqui ficam as **funções puras** de avaliação; a orquestração (DB, alertas)
vem depois. O sistema **nunca descarta** um foco em silêncio (D-010): a regra
decide se há alerta e com qual severidade/confiança, mas não suprime.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from shapely.geometry import Point, shape


@dataclass(frozen=True)
class AvaliacaoFocoUc:
    dentro_uc: bool
    dentro_za: bool
    distancia_m: float
    tipo: str  # 'FOCO_EM_UC' | 'FOCO_PROXIMO_UC' | None


def _geom(geojson: Any):
    if isinstance(geojson, dict) and geojson.get("type"):
        return shape(geojson)
    return geojson


def avaliar_foco_contra_uc(
    lat: float, lon: float, uc_geom: Any, za_geom: Any | None = None, buffer_m: float = 0.0
) -> AvaliacaoFocoUc:
    """Avalia um foco contra a geometria da UC (e da ZA, se houver).

    Distância em metros (aproximação graus→metros via fator 111139 no equador;
    suficiente para regra de proximidade; precisão fina fica para a T3 completa).
    """
    ponto = Point(lon, lat)
    uc = _geom(uc_geom) if uc_geom is not None else None
    za = _geom(za_geom) if za_geom is not None else None

    dentro_uc = bool(uc is not None and uc.contains(ponto))
    dentro_za = bool(za is not None and za.contains(ponto))

    if uc is not None:
        distancia_m = uc.exterior.distance(ponto) * 111139.0
        if dentro_uc:
            distancia_m = 0.0
    else:
        distancia_m = float("inf")

    if dentro_uc or dentro_za:
        tipo = "FOCO_EM_UC"
    elif distancia_m <= buffer_m:
        tipo = "FOCO_PROXIMO_UC"
    else:
        tipo = None  # type: ignore[assignment]

    return AvaliacaoFocoUc(
        dentro_uc=dentro_uc,
        dentro_za=dentro_za,
        distancia_m=distancia_m,
        tipo=tipo,
    )


def severidade_por_n_focos(n: int) -> str:
    if n <= 0:
        return "baixa"
    if n == 1:
        return "media"
    if n < 5:
        return "alta"
    return "critica"


def possivel_falso_positivo(n_focos: int, n_fontes: int, noturno: bool) -> bool:
    if n_focos >= 3 and n_fontes >= 2:
        return False
    if n_focos == 1 and not noturno:
        return True
    return n_fontes < 2


@dataclass(frozen=True)
class RegraConfig:
    buffer_m: float = 5000.0
    min_focos: int = 1
    canais: tuple[str, ...] = ("email",)
    destinatarios: tuple[str, ...] = ()
    ativo: bool = True


def _get_attr(obj: Any, key: str, default: Any = None) -> Any:
    if isinstance(obj, dict):
        return obj.get(key, default)
    return getattr(obj, key, default)


def carregar_regra_config(configs: list[Any], uc_id: int | None = None) -> RegraConfig:
    """Resolve a regra efetiva para uma UC a partir dos registros de `config_alerta`.

    Prioriza configuração específica ativa da UC; se ausente, usa a global (`uc_id is None`).
    """
    especifica = None
    global_cfg = None
    for cfg in configs:
        if not _get_attr(cfg, "ativo", True):
            continue
        cfg_uc_id = _get_attr(cfg, "uc_id", None)
        if uc_id is not None and cfg_uc_id == uc_id:
            especifica = cfg
            break
        if cfg_uc_id is None and global_cfg is None:
            global_cfg = cfg

    escolhida = especifica or global_cfg
    if escolhida is None:
        return RegraConfig()

    canais = tuple(_get_attr(escolhida, "canais", None) or ("email",))
    destinatarios = tuple(_get_attr(escolhida, "destinatarios", None) or ())
    return RegraConfig(
        buffer_m=float(_get_attr(escolhida, "buffer_m", 5000.0) or 5000.0),
        min_focos=int(_get_attr(escolhida, "min_focos", 1) or 1),
        canais=canais,
        destinatarios=destinatarios,
        ativo=bool(_get_attr(escolhida, "ativo", True)),
    )


def deve_disparar_risco_alto(risco_anterior: str | None, risco_atual: str) -> bool:
    """Dispara alerta preditivo apenas na transição para risco alto/crítico."""
    alerta_niveis = {"alto", "critico"}
    return risco_atual in alerta_niveis and risco_anterior not in alerta_niveis
