from __future__ import annotations

import datetime as dt

import netCDF4 as nc
import numpy as np
from ngeo.adapters.goes_abi import GoesAbiAdapter
from pyproj import Transformer


def _criar_nc_sintetico(path: str) -> None:
    h = 35786023.0
    lon0 = -75.0
    a = 6378137.0
    b = 6356752.31414

    fwd = Transformer.from_proj(
        "EPSG:4326",
        f"+proj=geos +lon_0={lon0} +h={h} +a={a} +b={b} +units=m +sweep=x",
        always_xy=True,
    )
    # Ponto 0: dentro do Pará (-52.0, -3.5)
    # Ponto 1: fora do Pará (-40.0, -20.0)
    gx_in, gy_in = fwd.transform(-52.0, -3.5)
    gx_out, gy_out = fwd.transform(-40.0, -20.0)

    x_vals = np.array([gx_in / h, gx_out / h], dtype="f8")
    y_vals = np.array([gy_in / h, gy_out / h], dtype="f8")

    with nc.Dataset(path, "w") as ds:
        ds.createDimension("y", 2)
        ds.createDimension("x", 2)

        proj = ds.createVariable("goes_imager_projection", "i4")
        proj.perspective_point_height = h
        proj.longitude_of_projection_origin = lon0
        proj.semi_major_axis = a
        proj.semi_minor_axis = b

        vx = ds.createVariable("x", "f8", ("x",))
        vx.scale_factor = 1.0
        vx.add_offset = 0.0
        vx[:] = x_vals

        vy = ds.createVariable("y", "f8", ("y",))
        vy.scale_factor = 1.0
        vy.add_offset = 0.0
        vy[:] = y_vals

        mask = ds.createVariable("Mask", "i2", ("y", "x"))
        mask[:, :] = np.array([[10, 0], [0, 10]], dtype="i2")

        power = ds.createVariable("Power", "f4", ("y", "x"))
        power[:, :] = np.array([[42.5, 0.0], [0.0, 99.0]], dtype="f4")

        temp = ds.createVariable("Temp", "f4", ("y", "x"))
        temp[:, :] = np.array([[100.0, 0.0], [0.0, 100.0]], dtype="f4")

        area = ds.createVariable("Area", "f4", ("y", "x"))
        area[:, :] = np.array([[10.0, 0.0], [0.0, 10.0]], dtype="f4")

        t = ds.createVariable("t", "f8")
        t[...] = 1_000_000.0


def test_goes_abi_parse_file_projecao_e_bbox(tmp_path):
    nc_path = tmp_path / "OR_ABI-L2-FDCF-M6_G16_s2026319.nc"
    _criar_nc_sintetico(str(nc_path))

    adapter = GoesAbiAdapter(date=dt.date(2026, 11, 15))
    focos = adapter._parse_file(str(nc_path), "https://example.com/G16_test.nc")

    assert len(focos) == 1
    foco = focos[0]
    assert foco.fonte == "NOAA_ABI_FDC"
    assert foco.produto == "ABI-L2-FDC"
    assert foco.satelite == "GOES-16"
    assert foco.satelite_codigo == "G16"
    assert abs(foco.lat - (-3.5)) < 1e-4
    assert abs(foco.lon - (-52.0)) < 1e-4
    assert foco.frp_mw == 42.5
    assert foco.raio_pixel_m == 2000.0
    assert foco.posicao_terreno_corrigida is False
