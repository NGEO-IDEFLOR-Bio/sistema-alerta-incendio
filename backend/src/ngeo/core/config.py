"""Configuração do NGEO.

Lê o ``.env`` da raiz do repo (gitignored). Todo caminho de arquivo de
referência é configurável  -  os arquivos de referência **não** estão no git.
"""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy.engine import make_url

#: Raiz do repo: .../sistema_alerta_incendio
#: (config.py -> core -> ngeo -> src -> backend -> repo)
REPO_ROOT = Path(__file__).resolve().parents[4]


class Settings(BaseSettings):
    """Ajustes da aplicação."""

    model_config = SettingsConfigDict(
        env_file=REPO_ROOT / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    # ---- Banco (PostGIS) -------------------------------------------------
    database_url: str = "postgresql+psycopg2://postgres:postgres@localhost:5433/alerta_fogo"
    postgres_db: str = "alerta_fogo"
    postgres_user: str = "postgres"
    postgres_password: str = "postgres"
    postgres_port: int = 5433

    # ---- Redis (celery broker) -------------------------------------------
    redis_url: str = "redis://localhost:6379/0"
    redis_port: int = 6379

    # ---- Caminhos de referência (fora do git) -----------------------------
    #: Shapes das UCs com gerência (29 UCs, 9 gerências).
    referencia_ucs: Path = REPO_ROOT / "data" / "shapes_de_todas_as_unidades_com_gerencia.geojson"
    #: Zoneamento dos planos de gestão (252 zonas, 16 UCs).
    referencia_zonas: Path = (
        REPO_ROOT.parent / "visualizador" / "data" / "zoneamentos_ucs_estaduais.geojson"
    )
    #: Limites administrativos (visualizador).
    referencia_estado: Path = REPO_ROOT.parent / "visualizador" / "data" / "estado.geojson"
    referencia_municipios: Path = REPO_ROOT.parent / "visualizador" / "data" / "municipios.geojson"
    #: Fallback GeoJSON opcional para CPAs vendidas dissolvidas.
    referencia_cpas: Path = REPO_ROOT / "data" / "cpas_vendidas.geojson"
    #: Artefato versionado da Frente A (D-006).
    frente_a_model_card: Path = REPO_ROOT / "backend" / "artifacts" / "frente_a_model_card.json"

    # ---- Banco externo NGEO (CPAs vendidas) ------------------------------
    cpas_database_url: str = ""

    # ---- Fontes de focos --------------------------------------------------
    firms_api_key: str = ""
    firms_bbox: str = "-58.896,-9.842,-46.063,2.591"

    # ---- Sensoriamento pós-fogo (F8 dNBR / Sentinel / GEE) ---------------
    gee_project_id: str = ""
    gee_credentials_json: Path | None = None
    sentinel_hub_client_id: str = ""
    sentinel_hub_client_secret: str = ""

    # ---- E-mail (canal default) ------------------------------------------
    smtp_host: str = ""
    smtp_port: int = 587
    smtp_user: str = ""
    smtp_password: str = ""
    smtp_from: str = ""
    smtp_use_tls: bool = True

    # ---- Mensageria (Telegram / WhatsApp Meta Cloud API) -----------------
    telegram_bot_token: str = ""
    whatsapp_token: str = ""
    whatsapp_phone_number_id: str = ""

    # ---- Aplicação --------------------------------------------------------
    debug: bool = False
    api_prefix: str = "/api"
    app_name: str = "ngeo-alerta-incendio"

    # ---- Proteção de endpoints (túnel público, #28) -----------------------
    #: Credencial da auditoria no formato ``usuario:senha`` (HTTP Basic).
    #: Protege ``GET /api/inscricoes`` (PII de inscritos). Vazio = endpoint fechado.
    admin_basic_auth: str = ""
    #: Limites de taxa por IP (janela fixa de 60 s). ``0`` desabilita o limite.
    limite_inscricoes_por_minuto: int = 6
    limite_simulacao_por_minuto: int = 12
    limite_dnbr_por_minuto: int = 6

    @property
    def database_target(self) -> dict[str, object]:
        """Alvo do banco **sem senha**  -  para logs e para o ``/api/health``.

        A fonte da verdade é a ``DATABASE_URL`` (é ela que o SQLAlchemy usa).
        ``POSTGRES_PORT``/``POSTGRES_DB`` são apenas fallback para quando a URL
        não traz a informação  -  evita o health mentir quando os dois divergem.
        """
        try:
            url = make_url(self.database_url)
        except Exception:  # noqa: BLE001 - health não pode quebrar por URL inválida
            url = None
        return {
            "host": (url.host if url and url.host else "localhost"),
            "porta": (url.port if url and url.port else self.postgres_port),
            "banco": (url.database if url and url.database else self.postgres_db),
        }


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Settings com cache (leitura do .env uma vez)."""
    return Settings()
