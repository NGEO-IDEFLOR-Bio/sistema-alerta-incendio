"""Municípios (malha IBGE)  -  recorte operacional de campo.

O relato de campo de 09/12/2026 (GRM/Marajó) mostrou que o gestor localiza o
fogo por **município** ("Cachoeira do Arari", "ao lado da fazenda Natal"), não
por UC. Este módulo carrega a malha oficial do Pará (IBGE) no PostGIS e
expõe a resolução **espacial** do município de uma posição: um fato do mapa,
não uma atribuição de responsabilidade (D-011).

Fonte: malha municipal do IBGE (144 municípios do Pará), já usada como camada
do mapa via `/api/municipios/geojson`. O caminho vem de
`settings.referencia_municipios`.
"""

from __future__ import annotations

import json
import logging
from pathlib import Path
from typing import Any

from shapely import force_2d
from shapely.geometry import shape
from sqlalchemy import func, select, text
from sqlalchemy.orm import Session

from ngeo.db.orm import Municipio

logger = logging.getLogger(__name__)

#: Nome oficial no arquivo do IBGE ("Município [-]") e código (`CD_MUN`).
CAMPO_NOME = "Município [-]"
CAMPO_CODIGO = "CD_MUN"

#: Malha oficial do IBGE para o estado do Pará (data de acesso 09/12/2026).
N_ESPERADO = 144


def carregar_municipios_geojson(path: Path) -> list[dict[str, Any]]:
    """Lê o GeoJSON da malha IBGE e devolve features normalizadas.

    Levanta `FileNotFoundError`/`ValueError` com mensagem direta: a carga é
    operacional e não pode mascarar o problema.
    """
    if not path.exists():
        raise FileNotFoundError(f"malha de municipios nao encontrada: {path}")
    with path.open(encoding="utf-8") as fh:
        fc = json.load(fh)
    features = fc.get("features")
    if not isinstance(features, list):
        raise ValueError(f"geojson sem features: {path}")

    municipios: list[dict[str, Any]] = []
    for feature in features:
        props = feature.get("properties") or {}
        codigo = str(props.get(CAMPO_CODIGO) or "").strip()
        nome = str(props.get(CAMPO_NOME) or "").strip()
        geom = feature.get("geometry")
        if not codigo or not nome or geom is None:
            raise ValueError(
                f"feature de municipio incompleta (CD_MUN/Município/geometry): {props}"
            )
        municipios.append(
            {
                "codigo_ibge": codigo,
                "nome": nome,
                "geom": geom,
            }
        )
    return municipios


def seed_municipios(session: Session, path: Path) -> dict[str, Any]:
    """Carga (idempotente) dos municípios por `codigo_ibge`.

    A malha é uma partição oficial do estado: um município que mudou de
    geometria é **atualizado**, não duplicado. Nada é descartado em silêncio
    (D-010): geometria ausente interrompe a carga (verificado em
    `carregar_municipios_geojson`).
    """
    municipios = carregar_municipios_geojson(path)
    existentes = {
        m.codigo_ibge: m
        for m in session.query(Municipio).all()  # type: ignore[union-attr]
    }
    criados = 0
    atualizados = 0
    for ref in municipios:
        wkt = force_2d(shape(ref["geom"])).wkt
        existente = existentes.get(ref["codigo_ibge"])
        if existente is None:
            session.execute(
                text(
                    """
                    INSERT INTO municipios (codigo_ibge, nome, uf, geom)
                    VALUES (:codigo, :nome, 'PA', ST_MakeValid(ST_GeomFromText(:wkt, 4326)))
                    """
                ),
                {"codigo": ref["codigo_ibge"], "nome": ref["nome"], "wkt": wkt},
            )
            criados += 1
        else:
            session.execute(
                text(
                    """
                    UPDATE municipios SET nome = :nome, uf = 'PA',
                                           geom = ST_MakeValid(ST_GeomFromText(:wkt, 4326))
                    WHERE codigo_ibge = :codigo
                    """
                ),
                {"codigo": ref["codigo_ibge"], "nome": ref["nome"], "wkt": wkt},
            )
            atualizados += 1
    session.flush()
    return {
        "municipios_criados": criados,
        "municipios_atualizados": atualizados,
        "municipios_total": len(municipios),
    }


def verificar_carga_municipios(session: Session) -> dict[str, Any]:
    """Falha (lista de problemas) se a carga divergir da malha oficial."""
    total = session.query(Municipio).count()  # type: ignore[union-attr]
    problemas: list[str] = []
    if total != N_ESPERADO:
        problemas.append(f"municipios: {total} (esperado {N_ESPERADO}, malha IBGE do Pará)")
    sem_geometria = (
        session.query(Municipio).filter(Municipio.geom.is_(None)).count()  # type: ignore[union-attr]
    )
    if sem_geometria:
        problemas.append(f"municipios sem geometria: {sem_geometria}")
    return {"contagens": {"municipios": total}, "problemas": problemas}


def nome_municipio_da_geom(session: Session, geom: Any) -> str | None:
    """Município (malha IBGE) que contém o ponto, por ``ST_Contains``.

    Fato do mapa (D-011): a malha é partição do estado; ponto fora do Pará
    devolve ``None``. Sessão sem ``execute`` (testes sem PostGIS) também
    devolve ``None`` - ausência declarada, nunca erro no caminho da entrega.
    """
    if geom is None or not hasattr(session, "execute"):
        return None
    try:
        return session.execute(
            select(Municipio.nome).where(func.ST_Contains(Municipio.geom, geom)).limit(1)
        ).scalar()
    except Exception:  # noqa: BLE001 - consulta espacial não pode quebrar a entrega
        return None
