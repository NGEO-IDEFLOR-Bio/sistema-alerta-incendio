"""Calibracao empirica da janela temporal/espacial de deduplicacao (T2 #32)."""

from __future__ import annotations

import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend" / "src"))

from ngeo.adapters.base import FocoCanonico
from ngeo.db.base import build_engine, build_session_factory
from ngeo.services.dedup import agrupar_focos, haversine_m
from sqlalchemy import text


def _percentis(vals: list[float]) -> dict[str, float]:
    if not vals:
        return {"n": 0}
    s = sorted(vals)
    n = len(s)

    def q(p: float) -> float:
        idx = min(n - 1, max(0, int(round(p * (n - 1)))))
        return round(s[idx], 2)

    return {"n": n, "p25": q(0.25), "p50": q(0.50), "p75": q(0.75), "p90": q(0.90), "max": q(1.0)}


def main() -> None:
    engine = build_engine()
    session = build_session_factory(engine)()
    try:
        rows = session.execute(
            text(
                "SELECT fonte, produto, sensor, satelite, acquisition_time, lat, lon, "
                "COALESCE(raio_pixel_m, 375.0) AS raio "
                "FROM focos ORDER BY acquisition_time"
            )
        ).all()
    finally:
        session.close()

    focos = [
        FocoCanonico(
            fonte=r[0],
            produto=r[1] or "",
            sensor=r[2] or "",
            satelite=r[3] or "",
            acquisition_time=r[4],
            lat=float(r[5]),
            lon=float(r[6]),
            raio_pixel_m=float(r[7]),
        )
        for r in rows
    ]
    print(f"Total focos no banco: {len(focos)}")
    print("Por fonte:", dict(Counter(f.fonte for f in focos)))

    # Indexa por celula ~0.03 deg (~3.3 km) para encontrar pares cross-sensor rapidamente
    grid: dict[tuple[int, int], list[FocoCanonico]] = {}
    for f in focos:
        key = (int(f.lat / 0.03), int(f.lon / 0.03))
        grid.setdefault(key, []).append(f)

    deltas_h: list[float] = []
    dists_m: list[float] = []
    for i, f1 in enumerate(focos):
        gx, gy = int(f1.lat / 0.03), int(f1.lon / 0.03)
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                for f2 in grid.get((gx + dx, gy + dy), ()):
                    if id(f1) >= id(f2) or f1.fonte == f2.fonte:
                        continue
                    dt_h = abs((f1.acquisition_time - f2.acquisition_time).total_seconds()) / 3600.0
                    if dt_h > 24.0:
                        continue
                    d_m = haversine_m(f1.lat, f1.lon, f2.lat, f2.lon)
                    if d_m <= 2500.0:
                        deltas_h.append(dt_h)
                        dists_m.append(d_m)
        if i % 2000 == 0 and i > 0:
            pass

    print("Pares cross-sensor (<= 2.5 km, <= 24h) |delta_t| (h):", _percentis(deltas_h))
    print("Pares cross-sensor (<= 2.5 km, <= 24h) distancia (m):", _percentis(dists_m))

    print("\nCurva de janelas (agrupar_focos):")
    for w in (1.0, 2.0, 3.0, 6.0, 12.0):
        grupos = agrupar_focos(focos, janela_horas=w)
        multi = sum(1 for g in grupos if len({f.fonte for f in g}) >= 2)
        pct = round(100.0 * multi / len(grupos), 1) if grupos else 0.0
        print(f"  janela={w:4.1f}h -> grupos={len(grupos):4d} | multi_fonte={multi:4d} ({pct}%)")


if __name__ == "__main__":
    main()
