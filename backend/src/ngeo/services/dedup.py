"""Dedup cross-sensor e clustering (D-013, PLANO §5.10).

Critério de dedup: duas leituras são o **mesmo fogo** se
``|Δt| ≤ janela_horas`` **e** ``d ≤ max(raio_pixel_m₁, raio_pixel_m₂)``.
O dedup **agrupa** (não apaga  -  D-010).
"""

from __future__ import annotations

import math
from collections.abc import Sequence

from ngeo.adapters.base import FocoCanonico

EARTH_RADIUS_M = 6_371_000.0


def haversine_m(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Distância em metros entre dois pontos (WGS84 esférico)."""
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlmb = math.radians(lon2 - lon1)
    a = math.sin(dphi / 2) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(dlmb / 2) ** 2
    return 2 * EARTH_RADIUS_M * math.asin(math.sqrt(a))


def mesmo_fogo(a: FocoCanonico, b: FocoCanonico, janela_horas: float = 6.0) -> bool:
    dt = abs((a.acquisition_time - b.acquisition_time).total_seconds()) / 3600.0
    if dt > janela_horas:
        return False
    d = haversine_m(a.lat, a.lon, b.lat, b.lon)
    return d <= max(a.raio_pixel_m, b.raio_pixel_m)


def agrupar_focos(
    focos: Sequence[FocoCanonico], janela_horas: float = 6.0
) -> list[list[FocoCanonico]]:
    """Agrupa leituras do mesmo fogo (união transitiva). Cada grupo = um fogo."""
    n = len(focos)
    parent = list(range(n))

    def find(x: int) -> int:
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    def union(x: int, y: int) -> None:
        rx, ry = find(x), find(y)
        if rx != ry:
            parent[rx] = ry

    for i in range(n):
        for j in range(i + 1, n):
            if mesmo_fogo(focos[i], focos[j], janela_horas=janela_horas):
                union(i, j)

    groups: dict[int, list[FocoCanonico]] = {}
    for idx, foco in enumerate(focos):
        groups.setdefault(find(idx), []).append(foco)
    return list(groups.values())
