"""FastAPI application with the minimal v1 API (plan §28).

P0 acceptance: `uvicorn research_os.main:app` starts and `/health` responds.
"""

from __future__ import annotations

import secrets
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import Depends, FastAPI, Header, HTTPException
from pydantic import BaseModel, Field

from research_os.config import settings
from research_os.storage.database import init_db, session_scope
from research_os.storage.repositories import (
    SqlClaimRepository,
    SqlRunRepository,
)
from research_os.llm.factory import build_describer
from research_os.orchestration.supervisor import Supervisor


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    yield


app = FastAPI(title=settings.app_name, version="0.1.0", lifespan=lifespan)


def require_api_key(x_api_key: str | None = Header(default=None, alias="X-API-Key")) -> None:
    """Require the configured API key, if any.

    The server remains usable without a key for trusted local CLI/API use; as
    soon as `RESEARCHOS_API_KEY` is set, every research route is gated. Health
    is deliberately excluded so a container probe does not need the secret.
    """
    expected = settings.api_key
    if not expected:
        return
    if not x_api_key or not secrets.compare_digest(x_api_key, expected):
        raise HTTPException(status_code=401, detail="invalid API key")


def _safe_source_path(raw: str) -> str:
    """Keep API-supplied paths inside the configured read root.

    Unset `RESEARCHOS_SOURCE_ROOT` preserves the existing trusted-local
    behavior. When set, absolute paths outside the root and `..` traversal are
    rejected before a run is created.
    """
    if not settings.source_root:
        return raw
    root = Path(settings.source_root).expanduser().resolve()
    candidate = Path(raw).expanduser()
    if not candidate.is_absolute():
        candidate = root / candidate
    try:
        resolved = candidate.resolve()
        resolved.relative_to(root)
    except (OSError, ValueError):
        raise HTTPException(status_code=403, detail="source path is outside the allowed root") from None
    return str(resolved)


PROTECTED = [Depends(require_api_key)]


class HealthResponse(BaseModel):
    status: str
    app: str
    database: str


@app.get("/health", response_model=HealthResponse)
def health() -> HealthResponse:
    """Liveness check.

    The response deliberately says only *whether* a database is configured. A
    full connection URL can carry a password, and a health endpoint is the one
    route that is routinely reachable without any credential at all.
    """
    return HealthResponse(
        status="ok", app=settings.app_name, database="configured" if settings.database_url else "unset"
    )


class SourceSpecIn(BaseModel):
    path: str
    title: str = ""
    source_type: str = "auto"


class ResearchRequest(BaseModel):
    question: str = Field(min_length=3)
    domain: str | None = None
    sources: list[SourceSpecIn] = []


class RunCreated(BaseModel):
    run_id: str
    status: str


@app.post("/research", response_model=RunCreated, dependencies=PROTECTED)
def create_research(req: ResearchRequest) -> RunCreated:
    """Create a research run; when local sources are provided, executes the
    Week-1 vertical slice synchronously (question -> evidence -> claims -> memo).

    The status returned is the one the slice ended at, not the `CREATED` state
    the run had before the call. Returning CREATED for a run that already
    finished made the POST body and the follow-up GET disagree.
    """
    sources = [(s.path, s.title or None, s.source_type) for s in req.sources]
    safe_sources = [(_safe_source_path(path), title, source_type) for path, title, source_type in sources]
    with session_scope() as session:
        supervisor = Supervisor(session, method_describer=build_describer(settings))
        run = supervisor.create_run(question_text=req.question, domain=req.domain)
        status = run.status.value
        if safe_sources:
            result = supervisor.run_vertical_slice(
                run_id=run.id,
                sources=safe_sources,
            )
            status = result["status"]
        return RunCreated(run_id=run.id, status=status)


@app.get("/research/{run_id}", dependencies=PROTECTED)
def get_run(run_id: str):
    """Return the lightweight run state (status, phase, warnings)."""
    with session_scope() as session:
        run = SqlRunRepository(session).get(run_id)
        if run is None:
            raise HTTPException(status_code=404, detail="run not found")
        return {"run_id": run.id, "status": run.status.value, "phase": run.current_phase, "warnings": run.warnings}


@app.get("/research/{run_id}/report", dependencies=PROTECTED)
def get_report(run_id: str):
    """Return the Markdown research memo for a run."""
    from research_os.reporting.memo import build_memo_from_run

    with session_scope() as session:
        memo = build_memo_from_run(session, run_id)
        if memo is None:
            raise HTTPException(status_code=404, detail="run not found")
        return memo


@app.get("/research/{run_id}/sources", dependencies=PROTECTED)
def get_sources(run_id: str):
    """Return discovered works and their versions, with verification state.

    Inspection-only: candidates and versions are discovery metadata; they never
    appear as evidence (plan §14).
    """
    from research_os.storage.repositories import SqlSourceVersionRepository, SqlWorkRepository

    with session_scope() as session:
        if SqlRunRepository(session).get(run_id) is None:
            raise HTTPException(status_code=404, detail="run not found")
        versions = SqlSourceVersionRepository(session).list_by_run(run_id)
        if not versions:
            return {"run_id": run_id, "works": []}
        work_repo = SqlWorkRepository(session)
        grouped: dict[str, list] = {}
        for version in versions:
            grouped.setdefault(version.work_id, []).append(version)
        works = []
        for work_id, group in grouped.items():
            work = work_repo.get(work_id)
            works.append(
                {
                    "work_id": work_id,
                    "canonical_title": work.canonical_title if work else None,
                    "versions": [
                        {
                            "id": v.id,
                            "title": v.title,
                            "source_type": v.source_type.value,
                            "source_tier": v.source_tier.value if v.source_tier else None,
                            "verified": v.verified,
                            "verification_notes": v.verification_notes,
                            "doi": v.doi,
                            "arxiv_id": v.arxiv_id,
                            "version": v.version,
                            "year": v.year,
                            "venue": v.venue,
                            "url": v.url,
                        }
                        for v in group
                    ],
                }
            )
        return {"run_id": run_id, "works": works}


@app.get("/research/{run_id}/claims", dependencies=PROTECTED)
def get_claims(run_id: str):
    """Return the claims scoped to this run."""
    with session_scope() as session:
        claims = SqlClaimRepository(session).list_by_run(run_id)
        if not claims:
            raise HTTPException(status_code=404, detail="run not found or has no claims")
        return [c.model_dump() for c in claims]
