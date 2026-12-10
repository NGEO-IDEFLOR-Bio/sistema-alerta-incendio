"""Fio da tabela ``parametros_dedup`` (D-013: configuráveis e versionados).

- ``_janela_dedup`` (pipeline): lê ``janela_horas`` da tabela; vazia/ilegível
  devolve o padrão 6,0 h.
- ``seed_parametros_dedup``: carga idempotente da calibração #32.

Sem Postgres: sessões de mentira.
"""

from __future__ import annotations

from ngeo.db.orm import ParametroDedup
from ngeo.services.pipeline import _janela_dedup
from ngeo.services.seed import seed_parametros_dedup


class _SessaoLinha:
    """Session de mentira: query(...).filter(...).first() devolve o valor fixado."""

    def __init__(self, valor: float | None = None, erro: Exception | None = None):
        self._valor = valor
        self._erro = erro

    def query(self, *args: object, **kwargs: object):
        return _Consulta(self._valor, self._erro)


class _Consulta:
    def __init__(self, valor: float | None, erro: Exception | None):
        self._valor = valor
        self._erro = erro

    def filter(self, *args: object, **kwargs: object):
        return self

    def first(self):
        if self._erro is not None:
            raise self._erro
        return None if self._valor is None else (self._valor,)


def test_janela_dedup_le_da_tabela():
    assert _janela_dedup(_SessaoLinha(8.0)) == 8.0


def test_janela_dedup_tabela_vazia_usa_padrao():
    assert _janela_dedup(_SessaoLinha(None)) == 6.0


def test_janela_dedup_erro_usa_padrao():
    assert _janela_dedup(_SessaoLinha(erro=RuntimeError("db fora"))) == 6.0


# --------------------------------------------------------------------------- #
# Seed idempotente
# --------------------------------------------------------------------------- #


class _SessaoSeed:
    def __init__(self, existentes: list[ParametroDedup] | None = None):
        self._existentes = existentes or []
        self.adicionados: list[ParametroDedup] = []
        self.flushes = 0

    def query(self, *args: object, **kwargs: object):
        return _ConsultaSeed(list(self._existentes))

    def add(self, obj: object) -> None:
        self.adicionados.append(obj)  # type: ignore[arg-type]

    def flush(self) -> None:
        self.flushes += 1


class _ConsultaSeed:
    def __init__(self, existentes: list[ParametroDedup]):
        self._existentes = existentes

    def all(self) -> list[ParametroDedup]:
        return list(self._existentes)


def _parametro(chave: str = "janela_horas", valor: float = 5.0) -> ParametroDedup:
    return ParametroDedup(chave=chave, valor=valor)


def test_seed_cria_quando_tabela_vazia():
    sessao = _SessaoSeed()
    resumo = seed_parametros_dedup(sessao)
    assert resumo["parametros_criados"] == 1
    assert resumo["parametros_atualizados"] == 0
    assert len(sessao.adicionados) == 1
    criado = sessao.adicionados[0]
    assert criado.chave == "janela_horas"
    assert float(criado.valor) == 6.0
    assert "D-013" in (criado.justificativa or "")


def test_seed_atualiza_existente_sem_duplicar():
    sessao = _SessaoSeed([_parametro(valor=5.0)])
    resumo = seed_parametros_dedup(sessao)
    assert resumo["parametros_criados"] == 0
    assert resumo["parametros_atualizados"] == 1
    assert sessao.adicionados == []
    assert float(sessao._existentes[0].valor) == 6.0


def test_seed_segunda_rodada_nao_altera_nada():
    sessao = _SessaoSeed([_parametro(valor=6.0)])
    resumo = seed_parametros_dedup(sessao)
    assert resumo["parametros_criados"] == 0
    assert resumo["parametros_atualizados"] == 1
