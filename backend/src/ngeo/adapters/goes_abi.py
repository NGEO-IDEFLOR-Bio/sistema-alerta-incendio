"""Adapter NOAA GOES-R ABI L2 FDC (Fire/Hot Spot Characterization).

Dados em S3 público (bucket ``noaa-goes19``, região us-east-1), formato NetCDF.
O produto é um raster de máscara de fogo; extraímos os pixels de fogo e
convertemos a grade fixa geostacionária para lat/lon.
"""

from __future__ import annotations

import contextlib
import datetime as dt
import tempfile
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path

import netCDF4 as nc
import numpy as np
from pyproj import Transformer

from ngeo.adapters.base import AdapterError, FocoCanonico

GOES_EPOCH = dt.datetime(2000, 1, 1, 12, 0, 0, tzinfo=dt.UTC)
S3_BUCKET = "noaa-goes19"
S3_BASE = f"https://{S3_BUCKET}.s3.amazonaws.com"
# valores da máscara que indicam fogo (good/filtered)
FIRE_MASK_VALUES = {10, 11, 12, 13, 14, 15, 30, 31, 32, 33, 34, 35}
PARA_BBOX = (-58.896, -9.842, -46.063, 2.591)


def _list_keys(prefix: str) -> list[str]:
    url = f"{S3_BASE}/?list-type=2&prefix={prefix}&max-keys=10"
    try:
        with urllib.request.urlopen(url, timeout=60) as resp:
            xml = resp.read()
    except Exception as exc:  # noqa: BLE001
        raise AdapterError(f"Falha ao listar S3: {exc}") from exc
    root = ET.fromstring(xml)
    ns = {"s3": "http://s3.amazonaws.com/doc/2006-03-01/"}
    return [k.text for k in root.findall(".//s3:Key", ns) if k.text]


def _doy(date: str) -> tuple[str, str, str]:
    d = dt.date.fromisoformat(date)
    return str(d.year), f"{d.timetuple().tm_yday:03d}", f"{d.hour:02d}" if False else None


class GoesAbiAdapter:
    def __init__(
        self,
        *,
        date: str,
        hour: str | None = None,
        url: str | None = None,
        timeout: int = 300,
    ) -> None:
        self.date = date
        self.hour = hour
        self.url = url
        self.timeout = timeout
        self.fonte = "NOAA_ABI_FDC"

    @property
    def produto(self) -> str:
        return "ABI-L2-FDC"

    def _resolve_url(self) -> str:
        if self.url:
            return self.url
        year, doy, _ = _doy(self.date)
        hour = self.hour if self.hour is not None else dt.datetime.now(dt.UTC).strftime("%H")
        hour = f"{int(hour):02d}"
        prefix = f"ABI-L2-FDCF/{year}/{doy}/{hour}/"
        keys = _list_keys(prefix)
        if not keys:
            raise AdapterError(f"Nenhum arquivo GOES para {prefix}")
        return f"{S3_BASE}/{keys[0]}"

    def fetch(self) -> list[FocoCanonico]:
        url = self._resolve_url()
        try:
            with urllib.request.urlopen(url, timeout=self.timeout) as resp:
                payload = resp.read()
        except Exception as exc:  # noqa: BLE001
            raise AdapterError(f"Falha ao baixar GOES: {exc}") from exc

        with tempfile.NamedTemporaryFile(suffix=".nc", delete=False) as tmp:
            tmp.write(payload)
            tmp_path = tmp.name
        try:
            return self._parse_file(tmp_path, url)
        finally:
            with contextlib.suppress(OSError):
                Path(tmp_path).unlink()

    def _parse_file(self, path: str, url: str) -> list[FocoCanonico]:
        ds = nc.Dataset(path)
        try:
            proj = ds.variables["goes_imager_projection"]
            h = float(proj.perspective_point_height)
            lon0 = float(proj.longitude_of_projection_origin)
            a = float(proj.semi_major_axis)
            b = float(proj.semi_minor_axis)
            transformer = Transformer.from_proj(
                f"+proj=geos +lon_0={lon0} +h={h} +a={a} +b={b} +units=m +sweep=x",
                "EPSG:4326",
                always_xy=True,
            )

            x = ds.variables["x"][:] * float(ds.variables["x"].scale_factor) + float(
                ds.variables["x"].add_offset
            )
            y = ds.variables["y"][:] * float(ds.variables["y"].scale_factor) + float(
                ds.variables["y"].add_offset
            )
            mask = ds.variables["Mask"][:]
            power = ds.variables["Power"][:]
            temp = ds.variables["Temp"][:]
            area = ds.variables["Area"][:]
            t = float(ds.variables["t"][:])
            # GOES epoch
            acq_time = GOES_EPOCH + dt.timedelta(seconds=t)
            sat = "GOES-19" if "G19" in url else "GOES-16"

            fire_vals = FIRE_MASK_VALUES
            yy, xx = np.where(np.isin(mask, list(fire_vals)))
            if len(yy) == 0:
                return []

            xs = x[xx] * h
            ys = y[yy] * h
            lons, lats = transformer.transform(xs, ys)
            lons = np.asarray(lons)
            lats = np.asarray(lats)

            power = np.asarray(power)[yy, xx]
            temp = np.asarray(temp)[yy, xx] * 0.05493667 + 400.0
            area = np.asarray(area)[yy, xx] * 60.98 + 4000.0

            focos: list[FocoCanonico] = []
            for i in range(len(yy)):
                lat = float(lats[i])
                lon = float(lons[i])
                in_lat = PARA_BBOX[1] <= lat <= PARA_BBOX[3]
                in_lon = PARA_BBOX[0] <= lon <= PARA_BBOX[2]
                if not (in_lat and in_lon):
                    continue
                if not (np.isfinite(lat) and np.isfinite(lon)):
                    continue
                frp = float(power[i]) if power[i] != -9.0 else None
                focos.append(
                    FocoCanonico(
                        fonte=self.fonte,
                        produto=self.produto,
                        sensor="ABI",
                        satelite=sat,
                        satelite_codigo=sat.replace("GOES-", "G"),
                        versao_produto=None,
                        acquisition_time=acq_time,
                        lat=lat,
                        lon=lon,
                        bright_ti_k=float(temp[i]),
                        bright_ti_banda="CH7",
                        frp_mw=frp,
                        raio_pixel_m=2000.0,
                        posicao_terreno_corrigida=False,
                        dia_noite="D",
                        raw={"mask": int(mask[yy[i], xx[i]])},
                    )
                )
            return focos
        finally:
            ds.close()
