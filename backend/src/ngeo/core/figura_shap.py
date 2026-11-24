"""Gera a Figura 6 (SHAP local por UC) a partir do model card.

A figura publicada na nota era escrita à mão e divergiu do modelo. Este módulo
lê ``shap.por_uc_completo`` do card e monta o bloco HTML/SVG completo, com
todas as features (não só o top-5 do painel), incluindo atenuantes.

O script ``scripts/gerar_figura_shap.py`` injeta o bloco entre os marcadores
``figura-shap-uc8``; o teste de paridade reprova a build quando a nota diverge.
"""

from __future__ import annotations

import math
from typing import Any

from ngeo.core.features_frente_a import FEATURES_FRENTE_A

MARCADOR_INICIO = "<!-- GERADO:INICIO figura-shap-uc8 -->"
MARCADOR_FIM = "<!-- GERADO:FIM figura-shap-uc8 -->"

_ESQUERDA = 10.0
_DIREITA = 85.0
_PASSO = 0.3


def _meta(chave: str):
    for feature in FEATURES_FRENTE_A:
        if feature.chave == chave:
            return feature
    raise KeyError(f"feature sem dicionário: {chave}")


def _fonte_curta(fonte: str) -> str:
    """Abrevia a fonte canônica para a etiqueta da figura."""
    return fonte.split(" (")[0].split(",")[0].split(" / ")[0]


def _data_br(iso: str | None) -> str:
    if not iso:
        return "-"
    ano, mes, dia = str(iso)[:10].split("-")
    return f"{dia}/{mes}/{ano}"


def _valor(valor: float) -> str:
    return f"{valor:+.3f}"


def _eixo(valor_min: float, valor_max: float) -> tuple[list[float], float, float]:
    minimo = math.floor(valor_min / _PASSO) * _PASSO
    maximo = math.ceil(valor_max / _PASSO) * _PASSO
    if math.isclose(minimo, maximo):
        maximo = minimo + _PASSO
    ticks = []
    tick = minimo
    while tick <= maximo + 1e-9:
        ticks.append(round(tick, 10))
        tick += _PASSO
    escala = (_DIREITA - _ESQUERDA) / (maximo - minimo)
    zero = _ESQUERDA + (0.0 - minimo) * escala
    return ticks, escala, zero


def _texto_eixo(tick: float) -> str:
    if math.isclose(tick, 0.0, abs_tol=1e-9):
        return "0.0"
    return f"{tick:+.1f}"


def render_figura(
    card: dict[str, Any],
    *,
    uc_id: int = 8,
    titulo_uc: str = "APA TRIUNFO DO XINGU",
) -> str:
    """Monta o bloco ``<figure>`` com todas as features da UC."""
    shap = card.get("shap") or {}
    completo = (shap.get("por_uc_completo") or {}).get(str(uc_id))
    if not completo:
        raise ValueError(f"card sem shap.por_uc_completo para a UC {uc_id}")

    dados = sorted(completo, key=lambda d: abs(float(d["mean_shap"])), reverse=True)
    valores = [float(d["mean_shap"]) for d in dados]
    ticks, escala, zero = _eixo(min(0.0, min(valores)), max(0.0, max(valores)))
    grade = "\n".join(
        f'                  <line class="shap-grade{" shap-zero" if math.isclose(t, 0.0, abs_tol=1e-9) else ""}" '
        f'x1="{_ESQUERDA + (t - ticks[0]) * escala:.2f}%" y1="0" '
        f'x2="{_ESQUERDA + (t - ticks[0]) * escala:.2f}%" y2="40"/>'
        for t in ticks
    )

    linhas: list[str] = []
    for item in dados:
        valor = float(item["mean_shap"])
        meta = _meta(str(item["feature"]))
        if valor >= 0:
            x = zero
            largura = max(valor * escala, 0.25)
            classe = "shap-pos"
            texto_x = x + largura + 1.0
            ancora = "start"
            sentido = "mais"
        else:
            largura = max(abs(valor) * escala, 0.25)
            x = zero - largura
            classe = "shap-neg"
            texto_x = x - 1.0
            ancora = "end"
            sentido = "menos"
        linhas.extend(
            [
                '            <li class="shap-linha">',
                f'              <div class="shap-fator">{meta.nome_social} '
                f'<span class="shap-fonte">[{_fonte_curta(meta.fonte)}]</span></div>',
                '              <div class="shap-trilho">',
                f'                <svg class="shap-svg" height="40" role="img" '
                f'aria-label="{meta.nome_social}: contribuição de {sentido} {abs(valor):.3f} no risco.">',
                grade,
                f'                  <rect class="shap-barra {classe}" x="{x:.2f}%" y="9" '
                f'width="{largura:.2f}%" height="22" rx="3"/>',
                f'                  <text class="shap-valor {classe}" x="{texto_x:.2f}%" y="25" '
                f'font-size="13" text-anchor="{ancora}">{_valor(valor)}</text>',
                "                </svg>",
                "              </div>",
                "            </li>",
            ]
        )

    ticks_svg = "\n".join(
        f'              <line class="shap-eixo-tick{" shap-eixo-zero" if math.isclose(t, 0.0, abs_tol=1e-9) else ""}" '
        f'x1="{_ESQUERDA + (t - ticks[0]) * escala:.2f}%" y1="1" '
        f'x2="{_ESQUERDA + (t - ticks[0]) * escala:.2f}%" '
        f'y2="{"9" if math.isclose(t, 0.0, abs_tol=1e-9) else "7"}"/>'
        for t in ticks
    )
    rotulos_svg = "\n".join(
        f'              <text class="shap-eixo-texto{" shap-eixo-zero-texto" if math.isclose(t, 0.0, abs_tol=1e-9) else ""}" '
        f'x="{_ESQUERDA + (t - ticks[0]) * escala:.2f}%" y="24" text-anchor="middle" '
        f'font-size="13">{_texto_eixo(t)}</text>'
        for t in ticks
    )

    local = (shap.get("local_por_uc") or {}).get(str(uc_id)) or {}
    uc_nome = local.get("uc_nome") or titulo_uc
    versao = card.get("versao_modelo") or card.get("versao") or "v2"
    ref = _data_br(card.get("ref_date"))
    validade = _data_br(card.get("validade_ate"))

    return f"""        <figure class="fig">
          <div class="shap-topo">
            <div class="shap-titulos">
              <p class="shap-titulo">FATORES EXPLICATIVOS DE RISCO · {titulo_uc}</p>
              <p class="shap-subtitulo">Modelo Frente A {versao} · retrato de {ref}</p>
            </div>
            <div class="shap-badges">
              <span class="shap-badge shap-badge-base">{len(dados)} variáveis do modelo</span>
            </div>
          </div>

          <ol class="shap-linhas">
{chr(10).join(linhas)}
          </ol>

          <div class="shap-eixo">
            <svg class="shap-eixo-svg" height="36" aria-hidden="true" focusable="false">
              <line class="shap-eixo-linha" x1="{_ESQUERDA:.2f}%" y1="1" x2="{_DIREITA:.2f}%" y2="1"/>
{ticks_svg}
{rotulos_svg}
            </svg>
          </div>
          <p class="shap-sentido">← Reduz o risco │ Aumenta o risco →</p>

          <figcaption class="caption">
            <strong>Figura 6.</strong> Como o risco foi calculado na {uc_nome} no retrato de {ref} (validade {validade}): as {len(dados)} variáveis do modelo {versao}, ordenadas pela importância no risco. Barras em carmim aumentam o risco; em azul, reduzem. O modelo explica a previsão, não a causa.
          </figcaption>
        </figure>"""


def substituir_bloco(texto: str, bloco: str) -> str:
    """Troca o bloco entre os marcadores ``figura-shap-uc8``."""
    inicio = texto.find(MARCADOR_INICIO)
    fim = texto.find(MARCADOR_FIM)
    if inicio == -1 or fim == -1 or fim < inicio:
        raise ValueError("marcadores figura-shap-uc8 ausentes ou fora de ordem")
    return f"{texto[:inicio]}{MARCADOR_INICIO}\n{bloco}\n{MARCADOR_FIM}{texto[fim + len(MARCADOR_FIM) :]}"
