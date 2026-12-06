"""Application configuration (pydantic-settings)."""

from __future__ import annotations

from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="RESEARCHOS_", env_file=".env", extra="ignore")

    app_name: str = "ResearchOS"
    database_url: str = "sqlite:///./research_os.db"
    # Optional HTTP API key. When set, every /research route requires
    # `X-API-Key`; /health stays open for liveness probes.
    api_key: str | None = None
    # Optional controlled read root for API-supplied local source paths.
    # Unset preserves the trusted-local CLI/API behavior.
    source_root: str | None = None
    # Budget defaults (plan §26); the supervisor owns enforcement.
    max_llm_calls: int = 80
    max_search_calls: int = 40
    max_sources_discovered: int = 100
    max_sources_deep_read: int = 20
    max_cost_usd: float = 5.0
    # Comma-separated search providers used by source discovery (plan §14).
    # Order is load-bearing: discovery stops once the candidate cap is reached,
    # so providers that expose direct PDF routes (arXiv, OpenAlex) must run
    # before metadata-first Crossref, or DOI-only records can consume the cap.
    search_providers: str = "arxiv,openalex,crossref"
    # L3 describer (design §7.2). `none` means no describer is assembled at all -
    # not "assembled but broken" - so a run without a key does zero LLM calls and
    # reports L3 as "LLM 未启用" instead of an extraction failure.
    llm_provider: str = "none"  # none | recorded | <provider name>
    llm_model: str | None = None
    llm_api_key: str | None = None
    # Base URL for the OpenAI-compatible endpoint (design: one client, many
    # vendors). Kept as configuration rather than a constant so the same code
    # can point at a gateway, a proxy, or a local server.
    llm_base_url: str = "https://api.openai.com/v1"
    # Replay directory for `llm_provider="recorded"` (design §7.6).
    llm_fixture_dir: str = "tests/fixtures/method_descriptions"

    @property
    def provider_names(self) -> list[str]:
        """Provider names in configured order, ignoring blanks."""
        return [name.strip() for name in self.search_providers.split(",") if name.strip()]

    @property
    def sqlite_path(self) -> Path | None:
        if self.database_url.startswith("sqlite:///"):
            raw = self.database_url[len("sqlite:///") :]
            if raw and raw != ":memory:":
                return Path(raw)
        return None


settings = Settings()
