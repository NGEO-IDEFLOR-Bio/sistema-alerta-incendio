#!/usr/bin/env python3
"""Preflight de instalação do NGEO em servidor Linux.

O ``.env`` não é versionado, então ``git pull`` não reescreve caminhos. Use este
script para:

- validar os caminhos absolutos de ``REFERENCIA_*``, o modelo da Frente A e a
  coerência entre ``DATABASE_URL`` e ``POSTGRES_PORT``;
- corrigir os caminhos uma vez (``--fix``), preservando segredos e comentários.

Exemplos::

    python scripts/preparar_servidor.py --check
    python scripts/preparar_servidor.py --fix --assets /srv/ngeo/assets
    python scripts/preparar_servidor.py --check --require-db

O script nunca imprime a senha do banco e faz backup do ``.env`` antes de
qualquer escrita.
"""

from __future__ import annotations

import argparse
import os
import re
import shutil
import sys
from datetime import datetime
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
ENV_PADRAO = REPO_ROOT / ".env"
MODELO = REPO_ROOT / "backend" / "artifacts" / "frente_a_model_card.json"

#: chave -> nome do arquivo que precisa existir em --assets
ASSETS = {
    "REFERENCIA_UCS": "shapes_de_todas_as_unidades_com_gerencia.geojson",
    "REFERENCIA_ZONAS": "zoneamentos_ucs_estaduais.geojson",
    "REFERENCIA_ESTADO": "estado.geojson",
    "REFERENCIA_MUNICIPIOS": "municipios.geojson",
}

CHAVES_ASSETS = tuple(ASSETS)


def ler_env(caminho: Path) -> dict[str, str]:
    """Lê apenas linhas ``CHAVE=valor`` não comentadas."""
    valores: dict[str, str] = {}
    for linha in caminho.read_text(encoding="utf-8").splitlines():
        limpa = linha.strip()
        if not limpa or limpa.startswith("#") or "=" not in limpa:
            continue
        chave, valor = limpa.split("=", 1)
        valores[chave.strip()] = valor.strip()
    return valores


def mascarar_url(url: str) -> str:
    """Esconde a senha de uma URL de conexão."""
    return re.sub(r"(://[^:/@]+:)[^@]+@", r"\1***@", url)


def partes_da_url(url: str) -> tuple[str, str, str, int, str] | None:
    """Extrai usuário, senha, host, porta e banco de uma URL SQLAlchemy."""
    m = re.match(
        r"^postgresql(?:\+[a-z0-9_]+)?://([^:/@]+):([^@]*)@([^:/]+):(\d+)/([^?]+)",
        url,
    )
    if not m:
        return None
    usuario, senha, host, porta, banco = m.groups()
    return usuario, senha, host, int(porta), banco


def substituir_chave(texto: str, chave: str, valor: str) -> str:
    """Troca ``CHAVE=...`` preservando a posição da linha e os comentários."""
    padrao = re.compile(rf"^{re.escape(chave)}\s*=.*$", re.MULTILINE)
    nova = f"{chave}={valor}"
    if padrao.search(texto):
        return padrao.sub(lambda _: nova, texto, count=1)
    if not texto.endswith("\n"):
        texto += "\n"
    return f"{texto}{nova}\n"


def checar(caminho_env: Path, valores: dict[str, str], require_db: bool) -> list[str]:
    """Devolve a lista de erros; avisos vão para stderr."""
    erros: list[str] = []

    if not caminho_env.exists():
        erros.append(f".env ausente: {caminho_env}")
        return erros

    if os.name == "posix":
        modo = caminho_env.stat().st_mode & 0o777
        if modo & 0o077:
            print(
                f"AVISO: {caminho_env} tem permissão {oct(modo)}; use chmod 600.",
                file=sys.stderr,
            )

    for chave in CHAVES_ASSETS:
        valor = valores.get(chave, "")
        if not valor:
            erros.append(f"{chave} não definida no .env")
            continue
        caminho = Path(valor).expanduser()
        if not caminho.is_absolute():
            erros.append(f"{chave} não é caminho absoluto: {caminho}")
        elif not caminho.exists():
            erros.append(f"{chave} não existe: {caminho}")
        elif not caminho.is_file() or caminho.stat().st_size == 0:
            erros.append(f"{chave} não é arquivo válido: {caminho}")

    if not MODELO.exists() or MODELO.stat().st_size == 0:
        erros.append(f"model card da Frente A ausente: {MODELO}")
    elif MODELO.stat().st_size < 5_000:
        print(f"AVISO: model card suspeito de incompleto: {MODELO}", file=sys.stderr)

    url = valores.get("DATABASE_URL", "")
    partes = partes_da_url(url)
    if not url:
        erros.append("DATABASE_URL não definida")
    elif partes is None:
        erros.append("DATABASE_URL não está no formato postgresql+psycopg2://...")
    else:
        usuario, senha, host, porta, banco = partes
        print(f"banco: {host}:{porta}/{banco}  ({mascarar_url(url)})")
        portas_env = valores.get("POSTGRES_PORT")
        if portas_env and portas_env.isdigit() and int(portas_env) != porta:
            erros.append(
                f"DATABASE_URL usa porta {porta}, mas POSTGRES_PORT={portas_env}. "
                "Alinhe os dois (no compose o bind é POSTGRES_PORT)."
            )
        if host not in {"127.0.0.1", "localhost"}:
            print(
                f"AVISO: DATABASE_URL aponta para {host}; confirme se o PostGIS é local.",
                file=sys.stderr,
            )

        if require_db:
            try:
                import psycopg2

                with (
                    psycopg2.connect(
                        host=host,
                        port=porta,
                        dbname=banco,
                        user=usuario,
                        password=senha,
                        connect_timeout=3,
                        sslmode="disable",
                    ) as conexao,
                    conexao.cursor() as cursor,
                ):
                    cursor.execute("SELECT version_num FROM alembic_version")
                    linha = cursor.fetchone()
                    print(f"banco: conectado; alembic={linha[0] if linha else 'sem versão'}")
            except ImportError:
                print(
                    "AVISO: psycopg2 indisponível; conexão com o banco não testada.",
                    file=sys.stderr,
                )
            except Exception as exc:  # noqa: BLE001 - preflight não deve estourar
                erros.append(f"banco inacessível: {type(exc).__name__}: {exc}")

    if valores.get("DEBUG", "").lower() in {"1", "true", "yes"}:
        print("AVISO: DEBUG=true no .env; use false no servidor.", file=sys.stderr)

    exemplo = REPO_ROOT / ".env.example"
    if exemplo.exists():
        exemplo_valores = ler_env(exemplo)
        criticas = ("DATABASE_URL", "POSTGRES_", "REDIS_", "REFERENCIA_")
        novas = [
            chave
            for chave, valor in exemplo_valores.items()
            if valor and chave not in valores and chave.startswith(criticas)
        ]
        if novas:
            print(
                "AVISO: chaves obrigatórias do .env.example ausentes no .env: "
                + ", ".join(sorted(novas)),
                file=sys.stderr,
            )

    if not valores.get("REDIS_URL"):
        print("AVISO: REDIS_URL ausente; Celery/beat não vão funcionar.", file=sys.stderr)

    return erros


def corrigir(texto: str, assets: Path, db_port: int | None) -> str:
    """Atualiza os caminhos e, opcionalmente, a porta do banco."""
    for chave, nome in ASSETS.items():
        texto = substituir_chave(texto, chave, str(assets / nome))

    if db_port is not None:
        texto = substituir_chave(texto, "POSTGRES_PORT", str(db_port))
        url = ler_env_texto(texto).get("DATABASE_URL", "")
        nova = re.sub(r"(://[^@]+@[^:/]+:)\d+(/)", rf"\g<1>{db_port}\g<2>", url)
        if nova and nova != url:
            texto = substituir_chave(texto, "DATABASE_URL", nova)

    return texto


def ler_env_texto(texto: str) -> dict[str, str]:
    """Lê um .env já em memória."""
    valores: dict[str, str] = {}
    for linha in texto.splitlines():
        limpa = linha.strip()
        if not limpa or limpa.startswith("#") or "=" not in limpa:
            continue
        chave, valor = limpa.split("=", 1)
        valores[chave.strip()] = valor.strip()
    return valores


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--env", type=Path, default=ENV_PADRAO, help="caminho do .env")
    parser.add_argument(
        "--assets",
        type=Path,
        default=Path("/srv/ngeo/assets"),
        help="diretório com os 4 GeoJSON de referência",
    )
    parser.add_argument("--fix", action="store_true", help="grava os caminhos no .env")
    parser.add_argument(
        "--check",
        action="store_true",
        help="apenas valida (comportamento padrão; explícito para uso em CI/systemd)",
    )
    parser.add_argument(
        "--db-port",
        type=int,
        default=None,
        help="opcional: alinha POSTGRES_PORT e a porta da DATABASE_URL",
    )
    parser.add_argument(
        "--require-db",
        action="store_true",
        help="falha se o banco não estiver acessível (usa a senha só em memória)",
    )
    args = parser.parse_args(argv)

    if not args.env.exists():
        print(f"ERRO: .env não encontrado: {args.env}", file=sys.stderr)
        return 2

    texto = args.env.read_text(encoding="utf-8")
    valores = ler_env_texto(texto)

    if args.fix:
        faltando = [nome for nome in ASSETS.values() if not (args.assets / nome).is_file()]
        if faltando:
            print(f"ERRO: arquivos ausentes em {args.assets}:", file=sys.stderr)
            for nome in faltando:
                print(f"  - {nome}", file=sys.stderr)
            return 2
        backup = args.env.with_name(f"{args.env.name}.bak-{datetime.now():%Y%m%d-%H%M%S}")
        shutil.copy2(args.env, backup)
        texto = corrigir(texto, args.assets, args.db_port)
        args.env.write_text(texto, encoding="utf-8")
        print(f"backup: {backup}")
        print(f"atualizado: {args.env}")
        valores = ler_env_texto(texto)

    erros = checar(args.env, valores, args.require_db)

    print("\ncaminhos:")
    for chave in CHAVES_ASSETS:
        print(f"  {chave} = {valores.get(chave, '-')}")
    print(f"  modelo = {MODELO}")

    if erros:
        print("\nERROS:", file=sys.stderr)
        for erro in erros:
            print(f"  - {erro}", file=sys.stderr)
        print("\nRode de novo com --fix --assets <dir> se for só caminho.", file=sys.stderr)
        return 1

    print("\nOK: ambiente consistente.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
