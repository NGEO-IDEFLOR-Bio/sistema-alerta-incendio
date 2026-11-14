"""Adapter FIRMS (NASA LANCE)  -  API ``/api/area/csv``.

Implementa a ordem D-012: VIIRS primeiro (já provado por coleta real), MODIS depois.
O schema é lido do **payload real**, não da documentação (regra 6 de §6 / R10):
``acq_time`` é HHMM sem zero à esquerda, ``confidence`` vem como ``l``/``n``/``h``,
VIIRS traz ``bright_ti4``/``bright_ti5`` (não ``brightness``/``bright_t31``).
"""

from __future__ import annotations

import csv
import io
import urllib.error
import urllib.request
from datetime import UTC, datetime
from typing import Any

from ngeo.adapters.base import AdapterError, FocoCanonico

FIRMS_BASE = "https://firms.modaps.eosdis.nasa.gov"
AREA_API_PATH = "/api/area/csv"

# raio do pixel por sensor (metros). Posição do foco = centro do pixel.
RAIO_PIXEL_M = {"VIIRS": 375.0, "MODIS": 1000.0}

# mapeamento de código de satélite cru -> nome canônico
SATELITE_CANONICO = {
    "N20": "NOAA-20",
    "N21": "NOAA-21",
    "SNPP": "Suomi-NPP",
    "AQUA": "Aqua",
    "TERRA": "Terra",
}

CONFIDENCE_MAP = {"l": "low", "n": "nominal", "h": "high"}


def _to_float(value: Any) -> float | None:
    if value is None or value == "":
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def _to_int_time(value: str) -> str:
    """Normaliza ``acq_time`` (HHMM sem padding) para ``HH:MM`` UTC."""
    raw = (value or "").strip()
    if not raw.isdigit() or len(raw) > 4:
        raise AdapterError(f"acq_time fora do formato esperado: {value!r}")
    padded = raw.zfill(4)
    hh, mm = int(padded[:2]), int(padded[2:])
    if not (0 <= hh <= 23 and 0 <= mm <= 59):
        raise AdapterError(f"acq_time fora da faixa horária: {value!r}")
    return f"{padded[:2]}:{padded[2:]}"


def _acquisition_time(acq_date: str, acq_time: str) -> datetime:
    date_part = (acq_date or "").strip()
    if len(date_part) != 10:
        raise AdapterError(f"acq_date fora do formato esperado: {acq_date!r}")
    time_norm = _to_int_time(acq_time)
    try:
        dt = datetime.strptime(f"{date_part} {time_norm}", "%Y-%m-%d %H:%M")
    except ValueError as exc:
        raise AdapterError(f"data/hora inválida: {acq_date} {acq_time}") from exc
    return dt.replace(tzinfo=UTC)


def _normalize_confidence(value: str | None) -> str | None:
    """Normaliza a confiança.

    VIIRS entrega ``l``/``n``/``h``; MODIS entrega 0..100 (%). Mapeia para
    o canônico ``low``/``nominal``/``high``.
    """
    if value is None:
        return None
    raw = value.strip()
    if not raw:
        return None
    lowered = raw.lower()
    if lowered in CONFIDENCE_MAP:
        return CONFIDENCE_MAP[lowered]
    try:
        score = float(raw)
    except ValueError:
        return lowered
    if score >= 80:
        return "high"
    if score >= 30:
        return "nominal"
    return "low"


def _sensor_do_produto(produto: str) -> str:
    produto_up = produto.upper()
    if "VIIRS" in produto_up:
        return "VIIRS"
    if "MODIS" in produto_up:
        return "MODIS"
    return "VIIRS" if "VIIRS" in produto_up else "MODIS"


class FirmsAdapter:
    """Adapter para um produto FIRMS (ex.: ``VIIRS_NOAA20_NRT``).

    ``map_key`` é a MAP_KEY do FIRMS (cadastro gratuito). Se não for passada,
    o adapter tenta lê-la do ambiente via ``FIRMS_API_KEY``/``FIRMS_MAP_KEY``.
    """

    def __init__(
        self,
        *,
        map_key: str | None = None,
        source: str = "VIIRS_NOAA20_NRT",
        bbox: str = "-58.896,-9.842,-46.063,2.591",
        day_range: int = 1,
        date: str | None = None,
        timeout: int = 120,
    ) -> None:
        import os

        resolved = (
            map_key or os.environ.get("FIRMS_API_KEY") or os.environ.get("FIRMS_MAP_KEY") or ""
        ).strip()
        if not resolved:
            raise AdapterError("MAP_KEY do FIRMS ausente (FIRMS_API_KEY/FIRMS_MAP_KEY).")
        self.map_key = resolved
        self.source = source
        self.bbox = bbox
        self.day_range = day_range
        self.date = date
        self.timeout = timeout
        self.fonte = "FIRMS_VIIRS" if "VIIRS" in source.upper() else "FIRMS_MODIS"

    @property
    def sensor(self) -> str:
        return _sensor_do_produto(self.source)

    @property
    def raio_pixel_m(self) -> float:
        return RAIO_PIXEL_M.get(self.sensor, 375.0)

    def build_url(self) -> str:
        if not (1 <= self.day_range <= 5):
            raise AdapterError(f"day_range fora do permitido (1..5): {self.day_range}")
        url = (
            f"{FIRMS_BASE}{AREA_API_PATH}/{self.map_key}/{self.source}/{self.bbox}/{self.day_range}"
        )
        if self.date:
            url = f"{url}/{self.date}"
        return url

    def fetch(self) -> list[FocoCanonico]:
        url = self.build_url()
        try:
            request = urllib.request.Request(url, headers={"User-Agent": "ngeo-adapter/1.0"})
            with urllib.request.urlopen(request, timeout=self.timeout) as response:
                payload = response.read()
        except urllib.error.HTTPError as exc:
            body = exc.read().decode("utf-8", "replace")[:300]
            raise AdapterError(f"HTTP {exc.code} da API FIRMS: {body}") from exc
        except urllib.error.URLError as exc:
            raise AdapterError(f"Falha de rede na API FIRMS: {exc.reason}") from exc

        error = _detect_error(payload)
        if error:
            raise AdapterError(f"API FIRMS recusou a requisição: {error}")

        columns, rows = _parse_csv(payload)
        return [self._to_canonico(row, columns) for row in rows]

    def parse_payload(self, payload: bytes) -> list[FocoCanonico]:
        """Normaliza um payload já obtido (útil para testes com fixture, sem rede)."""
        error = _detect_error(payload)
        if error:
            raise AdapterError(f"API FIRMS recusou a requisição: {error}")
        columns, rows = _parse_csv(payload)
        return [self._to_canonico(row, columns) for row in rows]

    def _to_canonico(self, row: dict[str, str], columns: list[str]) -> FocoCanonico:
        by_name = {c.lower(): c for c in columns}

        def get(name: str) -> str | None:
            col = by_name.get(name.lower())
            if col is None:
                return None
            val = row.get(col)
            return val if val not in (None, "") else None

        lat = _to_float(get("latitude"))
        lon = _to_float(get("longitude"))
        if lat is None or lon is None:
            raise AdapterError(f"linha sem lat/lon: {row!r}")

        sat_code = (get("satellite") or "").strip() or None
        satelite = SATELITE_CANONICO.get(sat_code or "", sat_code)

        conf_crua = (get("confidence") or "").strip() or None
        confianca = _normalize_confidence(conf_crua)

        bright_ti = _to_float(get("bright_ti4"))
        bright_ti2 = _to_float(get("bright_ti5"))

        # MODIS usa brightness/bright_t31  -  aceita se presentes no payload
        if bright_ti is None:
            bright_ti = _to_float(get("brightness"))
        # se veio bright_t31, trata como canal secundário
        bright_t31 = _to_float(get("bright_t31"))
        if bright_ti2 is None and bright_t31 is not None:
            bright_ti2 = bright_t31
            bright_ti2_banda = "T31"
        else:
            bright_ti2_banda = "TI5" if bright_ti2 is not None else None

        bright_ti_banda = (
            "TI4"
            if get("bright_ti4") is not None
            else ("MIR" if get("brightness") is not None else None)
        )

        dia_noite = (get("daynight") or "").strip().upper() or None
        if dia_noite not in (None, "D", "N"):
            dia_noite = None

        acq_date = get("acq_date") or ""
        acq_time = get("acq_time") or ""
        acquisition_time = _acquisition_time(acq_date, acq_time)

        scan = _to_float(get("scan"))
        track = _to_float(get("track"))

        raw = dict(row.items())

        return FocoCanonico(
            fonte=self.fonte,
            produto=self.source,
            sensor=self.sensor,
            satelite=satelite,
            satelite_codigo=sat_code,
            versao_produto=get("version"),
            acquisition_time=acquisition_time,
            lat=lat,
            lon=lon,
            bright_ti_k=bright_ti,
            bright_ti_banda=bright_ti_banda,
            bright_ti2_k=bright_ti2,
            bright_ti2_banda=bright_ti2_banda,
            frp_mw=_to_float(get("frp")),
            confianca=confianca,
            confianca_crua=conf_crua,
            dia_noite=dia_noite,
            scan_angle=scan,
            track_angle=track,
            raio_pixel_m=self.raio_pixel_m,
            posicao_terreno_corrigida=True,
            raw=raw,
        )


def _detect_error(payload: bytes) -> str | None:
    text = payload[:2048].decode("utf-8", "replace").strip().lower()
    if not text:
        return "resposta vazia"
    if text.startswith("<"):
        return "resposta HTML (provável redirecionamento para login Earthdata)"
    if "\n" in text or "," in text:
        return None
    markers = ("invalid map_key", "map key", "transaction limit", "exceed", "no data", "error")
    if any(m in text for m in markers):
        return text.splitlines()[0][:300]
    return None


def _parse_csv(payload: bytes) -> tuple[list[str], list[dict[str, str]]]:
    if not payload.strip():
        raise AdapterError("payload vazio")
    text = payload.decode("utf-8-sig", "replace")
    reader = csv.DictReader(io.StringIO(text))
    columns = list(reader.fieldnames or [])
    if not columns:
        raise AdapterError("CSV sem cabeçalho")
    rows = [dict(r) for r in reader]
    return columns, rows
