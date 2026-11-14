from __future__ import annotations

from ngeo.adapters.inpe import InpeAdapter


def test_parse_payload_inpe():
    csv = (
        "id,lat,lon,data_hora_gmt,satelite,municipio,estado,pais,frp\n"
        "1,-3.0,-47.0,2026-11-10 12:00:00,NOAA-20,X,Para,Brasil,5.5\n"
        "2,-20.0,-40.0,2026-11-10 12:00:00,NOAA-20,Y,Rio de Janeiro,Brasil,1.0\n"
    )
    adapter = InpeAdapter(date="2026-11-10")
    focos = adapter.parse_payload(csv.encode())
    assert len(focos) == 1
    f = focos[0]
    assert f.fonte == "INPE_QUEIMADAS"
    assert f.satelite_codigo == "NOAA-20"
    assert f.raio_pixel_m == 375.0
    assert f.frp_mw == 5.5
