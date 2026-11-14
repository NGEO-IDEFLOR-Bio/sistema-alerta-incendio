"""Adapter INPE Programa Queimadas / BDQueimadas (CSV aberto, sem chave).

Dados em https://dataserver-coids.inpe.br/queimadas/queimadas/focos/csv/.
Aqui usamos o arquivo **diário** (``focos_diario_br_YYYYMMDD.csv``), que cobre
o Brasil inteiro; o adapter filtra pelo bbox do Pará.
"""

from __future__ import annotations

import csv
import io
import urllib.request
from datetime import UTC, datetime

from ngeo.adapters.base import AdapterError, FocoCanonico

INPE_BASE = "https://dataserver-coids.inpe.br/queimadas/queimadas/focos/csv"
# bbox do Pará (lon_min, lat_min, lon_max, lat_max)
PARA_BBOX = (-58.896, -9.842, -46.063, 2.591)

# raio do pixel por satélite (metros)  -  aproximação pela resolução nominal
RAIO_POR_SATELITE = {
    "AQUA_M-T": 1000.0,
    "AQUA_M-M": 1000.0,
    "TERRA_M-T": 1000.0,
    "TERRA_M-M": 1000.0,
    "NPP-375": 375.0,
    "NPP-375D": 375.0,
    "NOAA-20": 375.0,
    "NOAA-21": 375.0,
    "GOES-19": 2000.0,
    "GOES-16": 2000.0,
    "MSG-03": 3000.0,
    "METOP-B": 1000.0,
    "METOP-C": 1000.0,
}

SATELITE_CANONICO = {
    "AQUA_M-T": "Aqua",
    "AQUA_M-M": "Aqua",
    "TERRA_M-T": "Terra",
    "TERRA_M-M": "Terra",
    "NPP-375": "Suomi-NPP",
    "NPP-375D": "Suomi-NPP",
    "NOAA-20": "NOAA-20",
    "NOAA-21": "NOAA-21",
    "GOES-19": "GOES-19",
    "GOES-16": "GOES-16",
    "MSG-03": "MSG-3",
    "METOP-B": "MetOp-B",
    "METOP-C": "MetOp-C",
}


def _to_float(value) -> float | None:
    if value is None:
        return None
    s = str(value).strip()
    if not s:
        return None
    try:
        return float(s)
    except ValueError:
        return None


def _raio(satelite: str) -> float:
    return RAIO_POR_SATELITE.get(satelite.strip().upper(), 1000.0)


class InpeAdapter:
    def __init__(self, *, date: str, timeout: int = 120) -> None:
        self.date = date
        self.timeout = timeout
        self.fonte = "INPE_QUEIMADAS"

    @property
    def produto(self) -> str:
        return "FOCOS_DIARIO"

    def build_url(self) -> str:
        ymd = self.date.replace("-", "")
        return f"{INPE_BASE}/diario/Brasil/focos_diario_br_{ymd}.csv"

    def fetch(self) -> list[FocoCanonico]:
        url = self.build_url()
        try:
            request = urllib.request.Request(url, headers={"User-Agent": "ngeo-adapter/1.0"})
            with urllib.request.urlopen(request, timeout=self.timeout) as response:
                payload = response.read()
        except Exception as exc:  # noqa: BLE001
            raise AdapterError(f"Falha ao baixar INPE: {exc}") from exc

        text = _decode(payload)
        reader = csv.DictReader(io.StringIO(text))
        columns = list(reader.fieldnames or [])
        if not columns:
            raise AdapterError("CSV do INPE sem cabeçalho")
        rows = list(reader)

        focos: list[FocoCanonico] = []
        for row in rows:
            lat = _to_float(row.get("lat") or row.get("latitude"))
            lon = _to_float(row.get("lon") or row.get("longitude"))
            if lat is None or lon is None:
                continue
            if not _in_bbox(lat, lon, PARA_BBOX):
                continue
            sat_raw = (row.get("satelite") or row.get("satellite") or "").strip()
            satelite = SATELITE_CANONICO.get(sat_raw.upper(), sat_raw or None)
            data_hora = (row.get("data_hora_gmt") or row.get("datahora") or "").strip()
            try:
                acquisition_time = datetime.strptime(data_hora, "%Y-%m-%d %H:%M:%S").replace(
                    tzinfo=UTC
                )
            except ValueError:
                try:
                    acquisition_time = datetime.strptime(data_hora, "%Y/%m/%d %H:%M:%S").replace(
                        tzinfo=UTC
                    )
                except ValueError as exc:
                    raise AdapterError(f"data/hora inválida no INPE: {data_hora!r}") from exc

            frp = _to_float(row.get("frp"))
            focos.append(
                FocoCanonico(
                    fonte=self.fonte,
                    produto=self.produto,
                    sensor=None,
                    satelite=satelite,
                    satelite_codigo=sat_raw or None,
                    versao_produto=None,
                    acquisition_time=acquisition_time,
                    lat=lat,
                    lon=lon,
                    frp_mw=frp,
                    raio_pixel_m=_raio(sat_raw),
                    posicao_terreno_corrigida=True,
                    raw=dict(row.items()),
                )
            )
        return focos

    def parse_payload(self, payload: bytes) -> list[FocoCanonico]:
        # reusa fetch com payload injetado não é trivial; reimplementa parse
        text = _decode(payload)
        reader = csv.DictReader(io.StringIO(text))
        rows = list(reader)
        focos: list[FocoCanonico] = []
        for row in rows:
            lat = _to_float(row.get("lat") or row.get("latitude"))
            lon = _to_float(row.get("lon") or row.get("longitude"))
            if lat is None or lon is None or not _in_bbox(lat, lon, PARA_BBOX):
                continue
            sat_raw = (row.get("satelite") or row.get("satellite") or "").strip()
            satelite = SATELITE_CANONICO.get(sat_raw.upper(), sat_raw or None)
            data_hora = (row.get("data_hora_gmt") or row.get("datahora") or "").strip()
            try:
                acquisition_time = datetime.strptime(data_hora, "%Y-%m-%d %H:%M:%S").replace(
                    tzinfo=UTC
                )
            except ValueError:
                acquisition_time = datetime.strptime(data_hora, "%Y/%m/%d %H:%M:%S").replace(
                    tzinfo=UTC
                )
            focos.append(
                FocoCanonico(
                    fonte=self.fonte,
                    produto=self.produto,
                    sensor=None,
                    satelite=satelite,
                    satelite_codigo=sat_raw or None,
                    versao_produto=None,
                    acquisition_time=acquisition_time,
                    lat=lat,
                    lon=lon,
                    frp_mw=_to_float(row.get("frp")),
                    raio_pixel_m=_raio(sat_raw),
                    posicao_terreno_corrigida=True,
                    raw=dict(row.items()),
                )
            )
        return focos


def _decode(payload: bytes) -> str:
    for enc in ("utf-8-sig", "latin-1"):
        try:
            return payload.decode(enc)
        except UnicodeDecodeError:
            continue
    return payload.decode("utf-8", "replace")


def _in_bbox(lat: float, lon: float, bbox: tuple[float, float, float, float]) -> bool:
    lon_min, lat_min, lon_max, lat_max = bbox
    return lon_min <= lon <= lon_max and lat_min <= lat <= lat_max
