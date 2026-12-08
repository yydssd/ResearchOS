"""Repository layer: interfaces + SQLAlchemy implementations.

The database is the single source of truth (invariant 2.4): domain models are
persisted independently, each in its own table.
"""

from __future__ import annotations

import hashlib
from typing import Protocol

from sqlalchemy import delete, or_, select
from sqlalchemy.orm import Session

from research_os.domain.enums import (
    ClaimStatus,
    ClaimType,
    ConfidenceLabel,
    ContradictionType,
    EvidenceRelation,
    EvidenceType,
    EventType,
    FailureType,
    FalsificationVerdict,
    RunStatus,
    SourceTier,
    SourceType,
    TaskStatus,
    TaskType,
)
from research_os.domain.models import (
    Claim,
    ClaimEvidenceRelation,
    ContradictionAssessment,
    DocumentChunk,
    Evidence,
    FalsificationAttempt,
    MethodPoint,
    MethodProfile,
    MethodSetup,
    QuantitativeEvidence,
    ResearchEvent,
    ResearchQuestion,
    ResearchRun,
    ResearchTask,
    ResearchWork,
    SourceCandidate,
    SourceVersion,
)
from research_os.storage import tables as t


# ---------------------------------------------------------------------------
# Interfaces
# ---------------------------------------------------------------------------


class QuestionRepository(Protocol):
    def create(self, q: ResearchQuestion) -> ResearchQuestion: ...

    def get(self, question_id: str) -> ResearchQuestion | None: ...


class WorkRepository(Protocol):
    def create(self, w: ResearchWork) -> ResearchWork: ...

    def get(self, work_id: str) -> ResearchWork | None: ...


class SourceVersionRepository(Protocol):
    def create(self, sv: SourceVersion, run_id: str | None = None) -> SourceVersion: ...

    def get(self, source_version_id: str) -> SourceVersion | None: ...

    def list_by_work(self, work_id: str) -> list[SourceVersion]: ...

    def list_by_run(self, run_id: str) -> list[SourceVersion]: ...

    def list_all(self) -> list[SourceVersion]: ...

    def update(self, sv: SourceVersion) -> SourceVersion: ...


class SourceCandidateRepository(Protocol):
    def create_many(self, candidates: list[SourceCandidate], run_id: str | None = None) -> list[SourceCandidate]: ...

    def list_by_run(self, run_id: str) -> list[SourceCandidate]: ...

    def list_all(self) -> list[SourceCandidate]: ...

    def attach_resolution(self, candidate_id: str, work_id: str, source_version_id: str) -> None: ...


class EvidenceRepository(Protocol):
    def create(self, e: Evidence) -> Evidence: ...

    def get(self, evidence_id: str) -> Evidence | None: ...

    def list_by_source(self, source_version_id: str) -> list[Evidence]: ...

    def list_all(self) -> list[Evidence]: ...


class ChunkRepository(Protocol):
    def create_many(self, chunks: list[DocumentChunk]) -> list[DocumentChunk]: ...

    def get(self, chunk_id: str) -> DocumentChunk | None: ...

    def list_by_source(self, source_version_id: str) -> list[DocumentChunk]: ...


class QuantitativeEvidenceRepository(Protocol):
    def create_many(self, facts: list[QuantitativeEvidence]) -> list[QuantitativeEvidence]: ...

    def list_by_evidence(self, evidence_id: str) -> list[QuantitativeEvidence]: ...

    def list_all(self) -> list[QuantitativeEvidence]: ...


class MethodProfileRepository(Protocol):
    def upsert(self, profile: MethodProfile, run_id: str) -> MethodProfile: ...

    def get(self, run_id: str, source_version_id: str) -> MethodProfile | None: ...

    def list_by_run(self, run_id: str) -> list[MethodProfile]: ...

    def profiles_for(self, run_id: str, source_version_ids: list[str]) -> dict[str, MethodProfile]: ...


class ClaimRepository(Protocol):
    def create(self, c: Claim, run_id: str | None = None) -> Claim: ...

    def get(self, claim_id: str) -> Claim | None: ...

    def list_by_run(self, run_id: str) -> list[Claim]: ...

    def list_all(self) -> list[Claim]: ...


class ClaimEvidenceRelationRepository(Protocol):
    def create(self, r: ClaimEvidenceRelation) -> ClaimEvidenceRelation: ...

    def list_by_claim(self, claim_id: str) -> list[ClaimEvidenceRelation]: ...

    def list_all(self) -> list[ClaimEvidenceRelation]: ...


class ContradictionRepository(Protocol):
    def create(self, a: ContradictionAssessment) -> ContradictionAssessment: ...

    def list_all(self) -> list[ContradictionAssessment]: ...


class RunRepository(Protocol):
    def create(self, run: ResearchRun) -> ResearchRun: ...

    def get(self, run_id: str) -> ResearchRun | None: ...

    def update(self, run: ResearchRun) -> ResearchRun: ...


class TaskRepository(Protocol):
    def create(self, task: ResearchTask) -> ResearchTask: ...

    def get(self, task_id: str) -> ResearchTask | None: ...

    def list_by_run(self, run_id: str) -> list[ResearchTask]: ...


class EventRepository(Protocol):
    def create(self, event: ResearchEvent) -> ResearchEvent: ...

    def list_by_run(self, run_id: str) -> list[ResearchEvent]: ...


# ---------------------------------------------------------------------------
# SQLAlchemy implementations
# ---------------------------------------------------------------------------


class SqlQuestionRepository:
    def __init__(self, session: Session) -> None:
        self._s = session

    def create(self, q: ResearchQuestion) -> ResearchQuestion:
        self._s.add(
            t.QuestionRow(id=q.id, question=q.question, domain=q.domain, constraints=q.constraints)
        )
        return q

    def get(self, question_id: str) -> ResearchQuestion | None:
        row = self._s.get(t.QuestionRow, question_id)
        if row is None:
            return None
        return ResearchQuestion(id=row.id, question=row.question, domain=row.domain, constraints=row.constraints or [])


class SqlWorkRepository:
    def __init__(self, session: Session) -> None:
        self._s = session

    def create(self, w: ResearchWork) -> ResearchWork:
        self._s.add(t.WorkRow(id=w.id, canonical_title=w.canonical_title, authors=w.authors))
        return w

    def get(self, work_id: str) -> ResearchWork | None:
        row = self._s.get(t.WorkRow, work_id)
        if row is None:
            return None
        return ResearchWork(id=row.id, canonical_title=row.canonical_title, authors=row.authors or [])


class SqlSourceVersionRepository:
    def __init__(self, session: Session) -> None:
        self._s = session

    def create(self, sv: SourceVersion, run_id: str | None = None) -> SourceVersion:
        self._s.add(
            t.SourceVersionRow(
                id=sv.id,
                work_id=sv.work_id,
                run_id=run_id,
                source_type=sv.source_type.value,
                title=sv.title,
                url=sv.url,
                authors=sv.authors,
                year=sv.year,
                venue=sv.venue,
                doi=sv.doi,
                arxiv_id=sv.arxiv_id,
                version=sv.version,
                pdf_url=sv.pdf_url,
                verified=sv.verified,
                verification_notes=sv.verification_notes,
                local_path=sv.local_path,
                preview_path=sv.preview_path,
                source_tier=sv.source_tier.value if sv.source_tier else None,
            )
        )
        return sv

    def _to_domain(self, row: t.SourceVersionRow) -> SourceVersion:
        return SourceVersion(
            id=row.id,
            work_id=row.work_id,
            source_type=SourceType(row.source_type),
            title=row.title,
            url=row.url,
            authors=row.authors or [],
            year=row.year,
            venue=row.venue,
            doi=row.doi,
            arxiv_id=row.arxiv_id,
            version=row.version,
            pdf_url=row.pdf_url,
            verified=row.verified,
            verification_notes=row.verification_notes or [],
            local_path=row.local_path,
            preview_path=row.preview_path,
            source_tier=SourceTier(row.source_tier) if row.source_tier else None,
        )

    def get(self, source_version_id: str) -> SourceVersion | None:
        row = self._s.get(t.SourceVersionRow, source_version_id)
        return self._to_domain(row) if row else None

    def list_by_work(self, work_id: str) -> list[SourceVersion]:
        rows = self._s.scalars(select(t.SourceVersionRow).where(t.SourceVersionRow.work_id == work_id)).all()
        return [self._to_domain(r) for r in rows]

    def list_by_run(self, run_id: str) -> list[SourceVersion]:
        rows = self._s.scalars(select(t.SourceVersionRow).where(t.SourceVersionRow.run_id == run_id)).all()
        return [self._to_domain(r) for r in rows]

    def update(self, sv: SourceVersion) -> SourceVersion:
        """Persist the two paths this method owns: `local_path` and `preview_path`.

        It exists for the deep-read path, which attaches a downloaded file (and
        possibly a preview) to an already-verified version; writing every field
        back would let a stale domain object overwrite the verification state
        discovery just established.
        """
        row = self._s.get(t.SourceVersionRow, sv.id)
        if row is None:
            raise KeyError(f"source version {sv.id} not found")
        row.local_path = sv.local_path
        row.preview_path = sv.preview_path
        return sv

    def list_all(self) -> list[SourceVersion]:
        rows = self._s.scalars(select(t.SourceVersionRow)).all()
        return [self._to_domain(r) for r in rows]


class SqlSourceCandidateRepository:
    """Persists discovery candidates separately from evidence (plan §14).

    A candidate carries unverified text (title/abstract) for triage only; keeping
    it in its own table is what structurally prevents snippets from becoming
    evidence by accident.
    """

    def __init__(self, session: Session) -> None:
        self._s = session

    def create_many(self, candidates: list[SourceCandidate], run_id: str | None = None) -> list[SourceCandidate]:
        for c in candidates:
            self._s.add(
                t.SourceCandidateRow(
                    id=c.id,
                    run_id=run_id,
                    provider=c.provider,
                    provider_rank=c.provider_rank,
                    title=c.title,
                    authors=c.authors,
                    year=c.year,
                    venue=c.venue,
                    doi=c.doi,
                    arxiv_id=c.arxiv_id,
                    arxiv_version=c.arxiv_version,
                    url=c.url,
                    pdf_url=c.pdf_url,
                    abstract=c.abstract,
                    source_type=c.source_type.value,
                    raw=c.raw,
                    resolved_work_id=c.resolved_work_id,
                    resolved_source_version_id=c.resolved_source_version_id,
                )
            )
        return candidates

    def _to_domain(self, row: t.SourceCandidateRow) -> SourceCandidate:
        return SourceCandidate(
            id=row.id,
            provider=row.provider,
            provider_rank=row.provider_rank,
            title=row.title,
            authors=row.authors or [],
            year=row.year,
            venue=row.venue,
            doi=row.doi,
            arxiv_id=row.arxiv_id,
            arxiv_version=row.arxiv_version,
            url=row.url,
            pdf_url=row.pdf_url,
            abstract=row.abstract,
            source_type=SourceType(row.source_type),
            raw=row.raw or {},
            resolved_work_id=row.resolved_work_id,
            resolved_source_version_id=row.resolved_source_version_id,
        )

    def list_by_run(self, run_id: str) -> list[SourceCandidate]:
        rows = self._s.scalars(select(t.SourceCandidateRow).where(t.SourceCandidateRow.run_id == run_id)).all()
        return [self._to_domain(r) for r in rows]

    def list_all(self) -> list[SourceCandidate]:
        rows = self._s.scalars(select(t.SourceCandidateRow)).all()
        return [self._to_domain(r) for r in rows]

    def attach_resolution(self, candidate_id: str, work_id: str, source_version_id: str) -> None:
        """Record which work/version a candidate was resolved into (audit trail)."""
        row = self._s.get(t.SourceCandidateRow, candidate_id)
        if row is None:
            raise KeyError(f"candidate {candidate_id} not found")
        row.resolved_work_id = work_id
        row.resolved_source_version_id = source_version_id


class SqlChunkRepository:
    """Persists provenance-bearing document chunks (plan §15)."""

    def __init__(self, session: Session) -> None:
        self._s = session

    def create_many(self, chunks: list[DocumentChunk]) -> list[DocumentChunk]:
        for chunk in chunks:
            self._s.add(
                t.ChunkRow(
                    id=chunk.id,
                    source_version_id=chunk.source_version_id,
                    page_index=chunk.page_index,
                    page_label=chunk.page_label,
                    section=chunk.section,
                    chunk_index=chunk.chunk_index,
                    text=chunk.text,
                    content_hash=chunk.content_hash,
                )
            )
        return chunks

    def _to_domain(self, row: t.ChunkRow) -> DocumentChunk:
        return DocumentChunk(
            id=row.id,
            source_version_id=row.source_version_id,
            page_index=row.page_index,
            page_label=row.page_label,
            section=row.section,
            chunk_index=row.chunk_index,
            text=row.text,
            content_hash=row.content_hash,
        )

    def get(self, chunk_id: str) -> DocumentChunk | None:
        row = self._s.get(t.ChunkRow, chunk_id)
        return self._to_domain(row) if row else None

    def list_by_source(self, source_version_id: str) -> list[DocumentChunk]:
        rows = self._s.scalars(select(t.ChunkRow).where(t.ChunkRow.source_version_id == source_version_id)).all()
        return [self._to_domain(r) for r in rows]


class SqlQuantitativeEvidenceRepository:
    """Persists structured numbers, one row per (evidence, metric) pair."""

    def __init__(self, session: Session) -> None:
        self._s = session

    def create_many(self, facts: list[QuantitativeEvidence]) -> list[QuantitativeEvidence]:
        for fact in facts:
            self._s.add(
                t.QuantitativeEvidenceRow(
                    id=f"{fact.evidence_id}#{fact.seq}",
                    evidence_id=fact.evidence_id,
                    seq=fact.seq,
                    dataset=fact.dataset,
                    metric=fact.metric,
                    method=fact.method,
                    value=fact.value,
                    comparator=fact.comparator,
                    comparator_value=fact.comparator_value,
                    protocol=fact.protocol,
                    unit=fact.unit,
                    delta=fact.delta,
                    noise_sigma=fact.noise_sigma,
                    train_dataset=fact.train_dataset,
                    table_label=fact.table,
                    row=fact.row,
                    column=fact.column,
                    row_index=fact.row_index,
                    col_index=fact.col_index,
                    marker=fact.marker,
                    footnote=fact.footnote,
                )
            )
        return facts

    def _to_domain(self, row: t.QuantitativeEvidenceRow) -> QuantitativeEvidence:
        return QuantitativeEvidence(
            id=row.id,
            evidence_id=row.evidence_id,
            seq=row.seq,
            dataset=row.dataset,
            metric=row.metric,
            method=row.method,
            value=row.value,
            comparator=row.comparator,
            comparator_value=row.comparator_value,
            protocol=row.protocol,
            unit=row.unit,
            delta=row.delta,
            noise_sigma=row.noise_sigma,
            train_dataset=row.train_dataset,
            table=row.table_label,
            row=row.row,
            column=row.column,
            row_index=row.row_index,
            col_index=row.col_index,
            marker=row.marker,
            footnote=row.footnote,
        )

    def list_by_evidence(self, evidence_id: str) -> list[QuantitativeEvidence]:
        rows = self._s.scalars(
            select(t.QuantitativeEvidenceRow)
            .where(t.QuantitativeEvidenceRow.evidence_id == evidence_id)
            .order_by(t.QuantitativeEvidenceRow.seq)
        ).all()
        return [self._to_domain(r) for r in rows]

    def list_all(self) -> list[QuantitativeEvidence]:
        rows = self._s.scalars(select(t.QuantitativeEvidenceRow)).all()
        return [self._to_domain(r) for r in rows]


class SqlEvidenceRepository:

    def __init__(self, session: Session) -> None:
        self._s = session

    def create(self, e: Evidence) -> Evidence:
        self._s.add(
            t.EvidenceRow(
                id=e.id,
                source_version_id=e.source_version_id,
                evidence_type=e.evidence_type.value,
                text=e.text,
                section=e.section,
                page_index=e.page_index,
                page_label=e.page_label,
                table=e.table,
                figure=e.figure,
                chunk_id=e.chunk_id,
                char_start=e.char_start,
                char_end=e.char_end,
                content_hash=e.content_hash,
            )
        )
        return e

    def _to_domain(self, row: t.EvidenceRow) -> Evidence:
        return Evidence(
            id=row.id,
            source_version_id=row.source_version_id,
            evidence_type=EvidenceType(row.evidence_type),
            text=row.text,
            section=row.section,
            page_index=row.page_index,
            page_label=row.page_label,
            table=row.table,
            figure=row.figure,
            chunk_id=row.chunk_id,
            char_start=row.char_start,
            char_end=row.char_end,
            content_hash=row.content_hash,
        )

    def get(self, evidence_id: str) -> Evidence | None:
        row = self._s.get(t.EvidenceRow, evidence_id)
        return self._to_domain(row) if row else None

    def list_by_source(self, source_version_id: str) -> list[Evidence]:
        rows = self._s.scalars(
            select(t.EvidenceRow).where(t.EvidenceRow.source_version_id == source_version_id)
        ).all()
        return [self._to_domain(r) for r in rows]

    def list_all(self) -> list[Evidence]:
        rows = self._s.scalars(select(t.EvidenceRow)).all()
        return [self._to_domain(r) for r in rows]


class SqlClaimRepository:
    def __init__(self, session: Session) -> None:
        self._s = session

    def create(self, c: Claim, run_id: str | None = None) -> Claim:
        self._s.add(
            t.ClaimRow(
                id=c.id,
                run_id=run_id,
                text=c.text,
                claim_type=c.claim_type.value,
                scope=c.scope,
                conditions=c.conditions,
                status=c.status.value,
                confidence_label=c.confidence_label.value,
                identity_key=c.identity_key,
            )
        )
        return c

    def _to_domain(self, row: t.ClaimRow) -> Claim:
        return Claim(
            id=row.id,
            text=row.text,
            claim_type=ClaimType(row.claim_type),
            scope=row.scope,
            conditions=row.conditions or [],
            status=ClaimStatus(row.status),
            confidence_label=ConfidenceLabel(row.confidence_label),
            identity_key=row.identity_key,
        )

    def get(self, claim_id: str) -> Claim | None:
        row = self._s.get(t.ClaimRow, claim_id)
        return self._to_domain(row) if row else None

    def list_all(self) -> list[Claim]:
        rows = self._s.scalars(select(t.ClaimRow)).all()
        return [self._to_domain(r) for r in rows]

    def list_by_run(self, run_id: str) -> list[Claim]:
        rows = self._s.scalars(select(t.ClaimRow).where(t.ClaimRow.run_id == run_id)).all()
        return [self._to_domain(r) for r in rows]


class SqlClaimEvidenceRelationRepository:
    def __init__(self, session: Session) -> None:
        self._s = session

    def create(self, r: ClaimEvidenceRelation) -> ClaimEvidenceRelation:
        self._s.add(
            t.ClaimEvidenceRelationRow(
                id=f"rel_{r.claim_id[:10]}_{r.evidence_id[:10]}",
                claim_id=r.claim_id,
                evidence_id=r.evidence_id,
                relation=r.relation.value,
                rationale=r.rationale,
            )
        )
        return r

    def _to_domain(self, row: t.ClaimEvidenceRelationRow) -> ClaimEvidenceRelation:
        return ClaimEvidenceRelation(
            claim_id=row.claim_id,
            evidence_id=row.evidence_id,
            relation=EvidenceRelation(row.relation),
            rationale=row.rationale,
        )

    def list_by_claim(self, claim_id: str) -> list[ClaimEvidenceRelation]:
        rows = self._s.scalars(
            select(t.ClaimEvidenceRelationRow).where(t.ClaimEvidenceRelationRow.claim_id == claim_id)
        ).all()
        return [self._to_domain(r) for r in rows]

    def list_all(self) -> list[ClaimEvidenceRelation]:
        rows = self._s.scalars(select(t.ClaimEvidenceRelationRow)).all()
        return [self._to_domain(r) for r in rows]


class CrossRunPairError(ValueError):
    """A pair whose two claims belong to different runs.

    Its own type, not a bare ValueError: pydantic's ValidationError inherits from
    ValueError, so catching the base class here would relabel a schema error as a
    cross-run rejection and discard the batch.
    """

    def __init__(self, claim_a_id: str, claim_b_id: str) -> None:
        super().__init__(f"cross_run_pair: {claim_a_id} / {claim_b_id}")
        self.claim_a_id = claim_a_id
        self.claim_b_id = claim_b_id


def _assessment_id(claim_a_id: str, claim_b_id: str) -> str:
    """Full-fidelity id for a claim pair.

    The previous scheme truncated each id to ten characters, so two different
    pairs could collide on the primary key and the second was rejected before the
    column-level unique index could tell them apart. Old rows keep their ids: the
    field is a key, not part of any identity or trace.
    """
    digest = hashlib.sha1(f"{claim_a_id}|{claim_b_id}".encode("utf-8")).hexdigest()
    return f"con_{digest[:16]}"


class SqlContradictionRepository:
    def __init__(self, session: Session) -> None:
        self._s = session

    def create(self, a: ContradictionAssessment) -> ContradictionAssessment:
        self._s.add(
            t.ContradictionAssessmentRow(
                id=_assessment_id(a.claim_a_id, a.claim_b_id),
                claim_a_id=a.claim_a_id,
                claim_b_id=a.claim_b_id,
                relationship=a.relationship.value,
                explanation=a.explanation,
                confidence_label=a.confidence_label.value,
            )
        )
        return a

    def _to_domain(self, row: t.ContradictionAssessmentRow) -> ContradictionAssessment:
        return ContradictionAssessment(
            claim_a_id=row.claim_a_id,
            claim_b_id=row.claim_b_id,
            relationship=ContradictionType(row.relationship),
            explanation=row.explanation,
            confidence_label=ConfidenceLabel(row.confidence_label),
        )

    def list_all(self) -> list[ContradictionAssessment]:
        rows = self._s.scalars(select(t.ContradictionAssessmentRow)).all()
        return [self._to_domain(r) for r in rows]

    def list_by_run(self, run_id: str) -> list[ContradictionAssessment]:
        """Run-scoped read (ADR-019): a trace output must never leak across runs.

        Both endpoints are checked. Anchoring only on `claim_a_id` would let a
        row whose `claim_b_id` belongs to another run appear in this run's memo,
        where `_claim_location` cannot resolve it and the audit trail breaks.
        `replace_for_run` refuses to write such rows, but `create()` is public
        and pre-P5 rows can predate that check.
        """
        own_claims = select(t.ClaimRow.id).where(t.ClaimRow.run_id == run_id)
        rows = (
            self._s.execute(
                select(t.ContradictionAssessmentRow)
                .where(t.ContradictionAssessmentRow.claim_a_id.in_(own_claims))
                .where(t.ContradictionAssessmentRow.claim_b_id.in_(own_claims))
                .order_by(
                    t.ContradictionAssessmentRow.claim_a_id,
                    t.ContradictionAssessmentRow.claim_b_id,
                )
            )
            .scalars()
            .all()
        )
        return [self._to_domain(row) for row in rows]

    def replace_for_run(self, run_id: str, items: list[ContradictionAssessment]) -> int:
        """Delete this run's assessments, then write the new ones.

        Rerunning a run must produce the same rows, not a second copy; the unique
        index alone would raise instead of converging. A pair whose claims belong
        to different runs is rejected rather than stored: it would make the audit
        chain ambiguous.
        """
        claim_rows = {
            row.id: row.run_id
            for row in self._s.execute(select(t.ClaimRow.id, t.ClaimRow.run_id)).all()
        }
        for item in items:
            if claim_rows.get(item.claim_a_id) != run_id or claim_rows.get(item.claim_b_id) != run_id:
                raise CrossRunPairError(item.claim_a_id, item.claim_b_id)

        claim_ids = select(t.ClaimRow.id).where(t.ClaimRow.run_id == run_id)
        # Either endpoint may carry a stale cross-run row. Cleaning only rows
        # anchored on this run's claim_a would leave a mixed-run row pointing at
        # this run forever, and no rerun would ever remove it.
        deleted = self._s.execute(
            delete(t.ContradictionAssessmentRow).where(
                or_(
                    t.ContradictionAssessmentRow.claim_a_id.in_(claim_ids),
                    t.ContradictionAssessmentRow.claim_b_id.in_(claim_ids),
                )
            )
        ).rowcount or 0
        for item in items:
            self.create(item)
        return deleted


class SqlFalsificationAttemptRepository:
    """Counter-search records (P7). Append-only: attempts are evidence of "we tried"."""

    def __init__(self, session: Session) -> None:
        self._s = session

    def create(self, attempt: FalsificationAttempt) -> FalsificationAttempt:
        self._s.add(
            t.FalsificationAttemptRow(
                id=attempt.id,
                run_id=attempt.run_id,
                claim_id=attempt.claim_id,
                query=attempt.query,
                verdict=attempt.verdict.value,
                candidates_seen=attempt.candidates_seen,
                leads_json=attempt.leads,
            )
        )
        return attempt

    def list_by_run(self, run_id: str) -> list[FalsificationAttempt]:
        rows = (
            self._s.execute(
                select(t.FalsificationAttemptRow)
                .where(t.FalsificationAttemptRow.run_id == run_id)
                .order_by(t.FalsificationAttemptRow.id)
            )
            .scalars()
            .all()
        )
        return [self._to_domain(row) for row in rows]

    def _to_domain(self, row: t.FalsificationAttemptRow) -> FalsificationAttempt:
        return FalsificationAttempt(
            id=row.id,
            run_id=row.run_id,
            claim_id=row.claim_id,
            query=row.query,
            verdict=FalsificationVerdict(row.verdict),
            candidates_seen=row.candidates_seen,
            leads=row.leads_json or [],
        )


class SqlRunRepository:
    def __init__(self, session: Session) -> None:
        self._s = session

    def create(self, run: ResearchRun) -> ResearchRun:
        self._s.add(
            t.RunRow(
                id=run.id,
                question_id=run.question_id,
                status=run.status.value,
                current_phase=run.current_phase,
                warnings=run.warnings,
                budget=run.budget.model_dump(),
            )
        )
        return run

    def get(self, run_id: str) -> ResearchRun | None:
        row = self._s.get(t.RunRow, run_id)
        if row is None:
            return None
        from research_os.domain.models import ResearchBudget

        return ResearchRun(
            id=row.id,
            question_id=row.question_id,
            status=RunStatus(row.status),
            current_phase=row.current_phase,
            warnings=row.warnings or [],
            budget=ResearchBudget(**row.budget) if row.budget else ResearchBudget(),
        )

    def update(self, run: ResearchRun) -> ResearchRun:
        row = self._s.get(t.RunRow, run.id)
        if row is None:
            raise KeyError(f"run {run.id} not found")
        row.status = run.status.value
        row.current_phase = run.current_phase
        row.warnings = run.warnings
        row.budget = run.budget.model_dump()
        return run


class SqlTaskRepository:
    def __init__(self, session: Session) -> None:
        self._s = session

    def create(self, task: ResearchTask) -> ResearchTask:
        self._s.add(
            t.TaskRow(
                id=task.id,
                run_id=task.run_id,
                task_type=task.task_type.value,
                status=task.status.value,
                input_ids=task.input_ids,
                output_ids=task.output_ids,
                priority=task.priority,
            )
        )
        return task

    def get(self, task_id: str) -> ResearchTask | None:
        row = self._s.get(t.TaskRow, task_id)
        if row is None:
            return None
        return ResearchTask(
            id=row.id,
            run_id=row.run_id,
            task_type=TaskType(row.task_type),
            status=TaskStatus(row.status),
            input_ids=row.input_ids or [],
            output_ids=row.output_ids or [],
            priority=row.priority,
        )

    def list_by_run(self, run_id: str) -> list[ResearchTask]:
        rows = self._s.scalars(select(t.TaskRow).where(t.TaskRow.run_id == run_id)).all()
        return [
            ResearchTask(
                id=r.id,
                run_id=r.run_id,
                task_type=TaskType(r.task_type),
                status=TaskStatus(r.status),
                input_ids=r.input_ids or [],
                output_ids=r.output_ids or [],
                priority=r.priority,
            )
            for r in rows
        ]


class SqlEventRepository:
    def __init__(self, session: Session) -> None:
        self._s = session

    def create(self, event: ResearchEvent) -> ResearchEvent:
        self._s.add(
            t.EventRow(
                id=event.id,
                run_id=event.run_id,
                event_type=event.event_type.value,
                message=event.message,
                payload=event.payload,
                failure_type=event.failure_type.value if event.failure_type else None,
                created_at=event.created_at,
            )
        )
        return event

    def _to_domain(self, row: t.EventRow) -> ResearchEvent:
        return ResearchEvent(
            id=row.id,
            run_id=row.run_id,
            event_type=EventType(row.event_type),
            message=row.message,
            payload=row.payload or {},
            failure_type=FailureType(row.failure_type) if row.failure_type else None,
            created_at=row.created_at,
        )

    def list_by_run(self, run_id: str) -> list[ResearchEvent]:
        rows = self._s.scalars(select(t.EventRow).where(t.EventRow.run_id == run_id)).all()
        return [self._to_domain(r) for r in rows]


def _profile_id(run_id: str, source_version_id: str) -> str:
    """Deterministic id for the (run, source) pair.

    Digest rather than a truncated pair: ADR-030 recorded two different claim
    pairs colliding after `[:10]` truncation, and this table has the same shape.
    """
    digest = hashlib.sha1(f"{run_id}|{source_version_id}".encode("utf-8")).hexdigest()[:16]
    return f"mp_{digest}"


class SqlMethodProfileRepository:
    """Per-run method profiles with their points (design §6.5)."""

    def __init__(self, session: Session) -> None:
        self._s = session

    def upsert(self, profile: MethodProfile, run_id: str) -> MethodProfile:
        profile_id = _profile_id(run_id, profile.source_version_id)
        # The stored id is the pair digest, so the object the caller holds must
        # carry it too - otherwise the value returned here and the value `get()`
        # reads back disagree, and a second write would look like a new row.
        profile.id = profile_id
        row = self._s.get(t.MethodProfileRow, profile_id)
        if row is None:
            row = t.MethodProfileRow(
                id=profile_id, run_id=run_id, source_version_id=profile.source_version_id
            )
            self._s.add(row)
        row.name = profile.name
        row.name_quote = profile.name_quote
        row.name_chunk_id = profile.name_chunk_id
        row.aliases_json = list(profile.aliases)
        row.components_json = list(profile.components)
        row.setup_json = profile.setup.model_dump()
        row.missing_layers_json = list(profile.missing_layers)

        # Points are replaced, never appended: a re-run must converge on one copy
        # (the same reason `replace_for_run` exists for assessments).
        self._s.execute(delete(t.MethodPointRow).where(t.MethodPointRow.profile_id == profile_id))
        self._s.flush()
        for index, point in enumerate(profile.points):
            self._s.add(
                t.MethodPointRow(
                    id=f"{profile_id}#{index}",
                    profile_id=profile_id,
                    aspect=point.aspect,
                    statement=point.statement,
                    quote=point.quote,
                    chunk_id=point.chunk_id,
                    section=point.section,
                    source_url=point.source_url,
                    char_start=point.char_start,
                    char_end=point.char_end,
                )
            )
        self._s.flush()
        return profile

    def upsert_many(self, profiles: list[MethodProfile], run_id: str) -> list[MethodProfile]:
        for profile in profiles:
            self.upsert(profile, run_id)
        return profiles

    def _to_domain(self, row: t.MethodProfileRow) -> MethodProfile:
        points = self._s.scalars(
            select(t.MethodPointRow)
            .where(t.MethodPointRow.profile_id == row.id)
            .order_by(t.MethodPointRow.id)
        ).all()
        return MethodProfile(
            id=row.id,
            source_version_id=row.source_version_id,
            name=row.name,
            name_quote=row.name_quote,
            name_chunk_id=row.name_chunk_id,
            aliases=list(row.aliases_json or []),
            components=list(row.components_json or []),
            setup=MethodSetup(**(row.setup_json or {})),
            points=[
                MethodPoint(
                    id=point.id,
                    aspect=point.aspect,
                    statement=point.statement,
                    quote=point.quote,
                    chunk_id=point.chunk_id,
                    section=point.section,
                    source_url=point.source_url,
                    char_start=point.char_start,
                    char_end=point.char_end,
                )
                for point in points
            ],
            missing_layers=list(row.missing_layers_json or []),
        )

    def get(self, run_id: str, source_version_id: str) -> MethodProfile | None:
        row = self._s.get(t.MethodProfileRow, _profile_id(run_id, source_version_id))
        return self._to_domain(row) if row else None

    def list_by_run(self, run_id: str) -> list[MethodProfile]:
        # Ordered, unlike `SqlEventRepository.list_by_run`: the memo renders one
        # section per profile and its output must not depend on rowid.
        rows = self._s.scalars(
            select(t.MethodProfileRow)
            .where(t.MethodProfileRow.run_id == run_id)
            .order_by(t.MethodProfileRow.source_version_id)
        ).all()
        return [self._to_domain(row) for row in rows]

    def profiles_for(self, run_id: str, source_version_ids: list[str]) -> dict[str, MethodProfile]:
        """One query for all profiles (design §6.5: no loop over ids).

        `_to_domain` reads the points of each profile it materialises, so the
        result costs one query plus one per profile; that is the shape the
        attribution path needs (a handful of papers), not a per-id round trip.
        """
        if not source_version_ids:
            return {}
        rows = self._s.scalars(
            select(t.MethodProfileRow).where(
                t.MethodProfileRow.run_id == run_id,
                t.MethodProfileRow.source_version_id.in_(source_version_ids),
            )
        ).all()
        return {row.source_version_id: self._to_domain(row) for row in rows}
