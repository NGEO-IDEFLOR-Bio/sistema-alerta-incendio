"""Dedup cross-sensor e clustering (D-013, PLANO §5.10).

Critério de dedup: duas leituras são o **mesmo fogo** se
``|Δt| ≤ janela_horas`` **e** ``d ≤ max(raio_pixel_m₁, raio_pixel_m₂)``.
O dedup **agrupa** (não apaga  -  D-010).

`agrupar_focos` é indexado por célula espacial (~0,02°) × fatia temporal
(= janela) e compara só vizinhos (#55). `agrupar_focos_bruto` compara todos
os pares  -  mesma partição, servindo de referência nos testes de paridade.
"""

from __future__ import annotations

import math
from collections.abc import Iterator, Sequence
from datetime import UTC, datetime

from ngeo.adapters.base import FocoCanonico

EARTH_RADIUS_M = 6_371_000.0

#: Lado da célula espacial do índice, em graus (≈ 2,2 km no Pará).
CELULA_GRAUS = 0.02

#: Época de referência para fatiar o tempo (UTC).
_EPOCA = datetime(1970, 1, 1, tzinfo=UTC)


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


def _fatias(
    focos: Sequence[FocoCanonico], janela_horas: float
) -> Iterator[tuple[int, tuple[int, int, int]]]:
    """Para cada foco, as células candidatas: ``(índice, (cx, cy, fatia))``.

    Espaço: célula de `CELULA_GRAUS` com vizinhança `k` que cobre o maior
    raio do lote (metros por grau calculado no pior |lat| do lote).
    Tempo: fatias de `janela_horas`; ``|Δt| ≤ janela`` implica diferença de
    no máximo 1 fatia, então varre {-1, 0, +1}.
    """
    n = len(focos)
    if n == 0:
        return
    lat_max = max(abs(f.lat) for f in focos)
    cos_lat = math.cos(math.radians(min(lat_max, 89.0)))
    metros_por_grau = 111_320.0 * cos_lat
    if metros_por_grau <= 0:  # degenerado (lat ≈ ±90): índice único, compara tudo
        for i in range(n):
            yield (i, (0, 0, 0))
        return
    lado_m = CELULA_GRAUS * metros_por_grau
    raio_max = max(f.raio_pixel_m for f in focos)
    k = math.ceil(raio_max / lado_m) if raio_max > 0 else 0
    fatia_seg = janela_horas * 3600.0
    for i, f in enumerate(focos):
        cx = math.floor(f.lon / CELULA_GRAUS)
        cy = math.floor(f.lat / CELULA_GRAUS)
        t = f.acquisition_time
        if t.tzinfo is None:
            t = t.replace(tzinfo=UTC)
        tb = math.floor((t - _EPOCA).total_seconds() / fatia_seg)
        for dx in range(-k, k + 1):
            for dy in range(-k, k + 1):
                for dt in (-1, 0, 1):
                    yield (i, (cx + dx, cy + dy, tb + dt))


def agrupar_focos(
    focos: Sequence[FocoCanonico], janela_horas: float = 6.0
) -> list[list[FocoCanonico]]:
    """Agrupa leituras do mesmo fogo (união transitiva). Cada grupo = um fogo.

    Indexado: cada par só é avaliado se as duas leituras compartilharem
    célula vizinha no espaço e fatia adjacente no tempo  -  o critério
    de D-013 (`mesmo_fogo`) permanece idêntico ao do algoritmo bruto.
    """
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

    if n > 1:
        indice: dict[tuple[int, int, int], list[int]] = {}
        for i, chave in _fatias(focos, janela_horas):
            indice.setdefault(chave, []).append(i)

        vistos: set[tuple[int, int]] = set()
        for i, chave in _fatias(focos, janela_horas):
            for j in indice.get(chave, ()):
                if j == i or (i, j) in vistos or (j, i) in vistos:
                    continue
                vistos.add((i, j))
                if mesmo_fogo(focos[i], focos[j], janela_horas=janela_horas):
                    union(i, j)

    grupos: dict[int, list[FocoCanonico]] = {}
    for idx, foco in enumerate(focos):
        grupos.setdefault(find(idx), []).append(foco)
    return list(grupos.values())


def agrupar_focos_bruto(
    focos: Sequence[FocoCanonico], janela_horas: float = 6.0
) -> list[list[FocoCanonico]]:
    """Versão O(n²) de referência: compara todos os pares (testes de paridade)."""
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

    grupos: dict[int, list[FocoCanonico]] = {}
    for idx, foco in enumerate(focos):
        grupos.setdefault(find(idx), []).append(foco)
    return list(grupos.values())


__all__ = [
    "CELULA_GRAUS",
    "EARTH_RADIUS_M",
    "agrupar_focos",
    "agrupar_focos_bruto",
    "haversine_m",
    "mesmo_fogo",
]
