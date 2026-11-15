from __future__ import annotations

import datetime as dt

from ngeo.adapters.base import AdapterError, FocoCanonico
from ngeo.services import pipeline as pipeline_mod
from ngeo.workers import tasks
from ngeo.workers.celery_app import celery_app


def _foco_exemplo() -> FocoCanonico:
    return FocoCanonico(
        fonte="FIRMS_VIIRS_NOAA20_NRT",
        produto="VNP14IMGTDL",
        sensor="VIIRS",
        satelite="NOAA-20",
        acquisition_time=dt.datetime(2026, 11, 15, 12, 0, tzinfo=dt.UTC),
        lat=-3.5,
        lon=-52.0,
        raio_pixel_m=375.0,
    )


def test_celery_beat_configurado():
    schedule = celery_app.conf.beat_schedule
    assert "pipeline-incendio-5min" in schedule
    assert schedule["pipeline-incendio-5min"]["task"] == "ngeo.workers.tasks.executar_pipeline"


def test_task_isolada_nao_quebra_em_adapter_error(monkeypatch):
    def falha():
        raise AdapterError("HTTP 503")

    monkeypatch.setattr(tasks, "coletar_inpe", falha)
    res = tasks.coletar_inpe_task()
    assert res["fonte"] == "INPE Queimadas"
    assert res["status"] == "erro"
    assert res["n_focos"] == 0
    assert "HTTP 503" in res["erro"]


def test_coletar_fontes_isola_falha_entre_adapters(monkeypatch):
    monkeypatch.setattr(pipeline_mod, "coletar_firms_viirs", lambda: [_foco_exemplo()])
    monkeypatch.setattr(
        pipeline_mod,
        "coletar_firms_modis",
        lambda: (_ for _ in ()).throw(AdapterError("timeout")),
    )
    monkeypatch.setattr(pipeline_mod, "coletar_inpe", lambda: [])
    monkeypatch.setattr(pipeline_mod, "coletar_goes", lambda: [])

    focos, status = pipeline_mod.coletar_fontes(incluir_goes=True)
    assert len(focos) == 1
    assert status["FIRMS VIIRS"] == 1
    assert str(status["FIRMS MODIS"]).startswith("erro:")
    assert status["INPE Queimadas"] == 0
    assert status["GOES-16 ABI"] == 0


def test_executar_pipeline_task_orquestra(monkeypatch):
    monkeypatch.setattr(
        tasks,
        "coletar_fontes",
        lambda incluir_goes=True: ([_foco_exemplo()], {"FIRMS VIIRS": 1}),
    )
    chamado = {}

    def fake_persistir(focos, entregar=True, limpar_anterior=False):
        chamado["n"] = len(focos)
        chamado["entregar"] = entregar
        chamado["limpar"] = limpar_anterior
        return {"leituras_recebidas": len(focos), "alertas_criados": 0}

    monkeypatch.setattr(tasks, "persistir_pipeline", fake_persistir)
    out = tasks.executar_pipeline(incluir_goes=False, entregar=True)
    assert out["fontes"] == {"FIRMS VIIRS": 1}
    assert out["resumo"]["leituras_recebidas"] == 1
    assert chamado == {"n": 1, "entregar": True, "limpar": False}
