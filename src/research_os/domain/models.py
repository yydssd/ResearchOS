"""Domain models for ResearchOS (Pydantic v2).

Seven core objects from the implementation plan §7, plus the supporting
models needed by orchestration, events, budget, and document loading.
Evidence and claims are deliberately distinct objects (invariant 2.1).
"""

from __future__ import annotations

import hashlib
import uuid
from datetime import datetime, timezone

from typing import Literal

from pydantic import BaseModel, Field, field_validator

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


def new_id(prefix: str) -> str:
    return f"{prefix}_{uuid.uuid4().hex[:12]}"


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class ResearchQuestion(BaseModel):
    id: str = Field(default_factory=lambda: new_id("q"))
    question: str = Field(min_length=3)
    domain: str | None = None
    constraints: list[str] = []

    @field_validator("question")
    @classmethod
    def _question_not_blank(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("question must not be blank")
        return v.strip()


class ResearchWork(BaseModel):
    """One logical work, separate from its publication versions."""

    id: str = Field(default_factory=lambda: new_id("w"))
    canonical_title: str = Field(min_length=1)
    authors: list[str] = []


class SourceVersion(BaseModel):
    """A specific version of a work; carries verification state and identifiers."""

    id: str = Field(default_factory=lambda: new_id("sv"))
    work_id: str
    source_type: SourceType
    title: str
    url: str | None = None
    authors: list[str] = []
    year: int | None = None
    venue: str | None = None
    doi: str | None = None
    arxiv_id: str | None = None
    version: str | None = None
    # Direct full-text address, when the provider knows one (OpenAlex location
    # `pdf_url`, Crossref `link`, arXiv's /pdf route). An address, never an
    # identity: `url` stays the landing page and `doi`/`arxiv_id` stay identity.
    pdf_url: str | None = None
    verified: bool = False
    verification_notes: list[str] = []
    local_path: str | None = None
    # A lightweight preview (arXiv HTML text) is not a read. It exists so a run can
    # say something about a source it could not afford to download; nothing here
    # may become chunks or evidence, which is why it is a separate field.
    preview_path: str | None = None
    # Discovery metadata only (plan §8) — never a truth judgment.
    source_tier: SourceTier | None = None


class SourceCandidate(BaseModel):
    """A search result believed to reference a work (plan §14).

    Candidates are a third kind of object, distinct from both sources and
    evidence: they may contain text (titles, abstracts) that was never verified
    against a real document. Such text must NEVER be promoted into `Evidence`.
    """

    id: str = Field(default_factory=lambda: new_id("cand"))
    provider: str
    provider_rank: int = 0
    title: str
    authors: list[str] = []
    year: int | None = None
    venue: str | None = None
    doi: str | None = None
    arxiv_id: str | None = None
    arxiv_version: str | None = None
    url: str | None = None
    pdf_url: str | None = None
    # discovery-only text (triage / deep-read hints); never becomes Evidence
    abstract: str | None = None
    source_type: SourceType = SourceType.WEB
    raw: dict = Field(default_factory=dict)
    # filled in after work resolution
    resolved_work_id: str | None = None
    resolved_source_version_id: str | None = None


class Evidence(BaseModel):
    """Must point to an identifiable location — never an LLM summary alone."""

    id: str = Field(default_factory=lambda: new_id("e"))
    source_version_id: str
    evidence_type: EvidenceType = EvidenceType.TEXT
    text: str = Field(min_length=1)
    section: str | None = None
    page_index: int | None = None
    page_label: str | None = None
    table: str | None = None
    figure: str | None = None
    chunk_id: str | None = None
    char_start: int | None = None
    char_end: int | None = None
    content_hash: str | None = None

    @field_validator("text")
    @classmethod
    def _text_not_blank(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("evidence text must not be blank")
        return v.strip()


class QuantitativeEvidence(BaseModel):
    """Structured experimental evidence, kept separate to avoid invalid
    cross-paper comparisons (plan §15).

    `seq` exists because one sentence often reports several metrics
    ("PSNR by 0.42 dB and SSIM by 0.013"); it makes (evidence_id, seq) unique.
    """

    id: str = Field(default_factory=lambda: new_id("qev"))
    evidence_id: str
    seq: int = 0
    dataset: str | None = None
    metric: str | None = None
    method: str | None = None
    value: float | None = None
    comparator: str | None = None
    comparator_value: float | None = None
    # Evaluation protocol ("zero-shot"), as plan §15 intends. Constant None from
    # ADR-033 until S4 extracts one; an empty value here is expected, not a
    # failed extraction, and it no longer stands in for the unit.
    protocol: str | None = None
    # The unit attached to this value ("dB"/"percent"). Plan §15 gives `protocol`
    # to the evaluation protocol ("zero-shot"), so a field named protocol holding
    # "dB" made every delta bucket read `dB:0.44` while claiming to be a protocol
    # (`_buckets` does not lowercase). Writer and readers now both use this field;
    # `protocol` stays empty until an evaluation protocol is actually extracted.
    unit: str | None = None
    # A gain stated without naming a metric ("+0.44 dB", "a 0.11 dB improvement").
    # 78% of value-bearing sentences look like this, so without `delta` they would
    # carry no structured fact at all (P4 spec §7).
    delta: float | None = None
    # Explicit noise standard deviation from a uniquely bound table column.
    noise_sigma: float | None = Field(default=None, ge=0, allow_inf_nan=False)
    # Training data is a separate scope, not an alias for the evaluation dataset.
    train_dataset: str | None = None
    # Table facts keep the coordinates a flattened sentence loses. All None for
    # prose facts, so a reader can tell "not from a table" from "table unknown".
    table: str | None = None
    row: str | None = None
    column: str | None = None
    row_index: int | None = None
    col_index: int | None = None
    # The footnote marker attached to this cell ("†") and the note it points at,
    # when the note could be parsed. A marker with no text is still recorded: the
    # number is conditional on a note we could not read, which is not nothing.
    marker: str | None = None
    footnote: str | None = None


class MethodPoint(BaseModel):
    """One structured statement about the method, with its source location.

    Structured points rather than free prose (design §4.1/§0): a statement with
    no locatable quote is exactly what plan §7.4 forbids storing.
    """

    id: str = Field(default_factory=lambda: new_id("mpoint"))
    aspect: Literal["goal", "mechanism", "why_it_works", "io"]
    statement: str = Field(min_length=1, max_length=200)
    quote: str = Field(min_length=1)
    chunk_id: str
    section: str | None = None
    # Where the quote sits in its chunk's raw text. Stored because "locatable"
    # without an offset only holds for the chunk object in memory: after the run
    # neither we nor a reader can find the sentence again (measured 2026-11-16:
    # 183 of 183 points could carry an offset, 0 did).
    char_start: int | None = None
    char_end: int | None = None
    # The link to the full text, captured when the point is written. A point is
    # long-lived data while a source version is not: joining back to the version
    # at render time would lose the link as soon as that version is pruned, so
    # the URL is stored beside the offset. None means the source offered neither
    # a URL nor a local path - it is never a fabricated link.
    source_url: str | None = None


class MethodSetup(BaseModel):
    """Paper-level reproducible setup (plan §15 protocol slot, P4 model scale).

    `scale` and `protocol` are normalised ("8xa100", "zero-shot") and stay out of
    `identity_key` until S4; `hyperparameters` never enters identity because the
    seven P4 dimensions have no hyperparameter slot (design §8.3).
    """

    scale: str | None = None
    protocol: str | None = None
    hyperparameters: list[str] = []
    repository: str | None = None


class MethodProfile(BaseModel):
    """What one paper says about its own method (design §4.1).

    Identity is `(run_id, source_version_id)` at the storage layer: a profile is
    never merged across papers, and the method name deliberately does not enter
    `ClaimIdentity` (design §0).
    """

    id: str = Field(default_factory=lambda: new_id("mp"))
    source_version_id: str
    name: str | None = None
    aliases: list[str] = []
    # A name without a location is not evidence (plan §2.2): both are written or
    # neither is, and the extractor drops the name when either is missing.
    name_quote: str | None = None
    name_chunk_id: str | None = None
    components: list[str] = []
    setup: MethodSetup = Field(default_factory=MethodSetup)
    points: list[MethodPoint] = []
    # Subset of {"L1","L2","L3","L4"}: the layers this paper did NOT yield. An
    # empty list means "everything was obtained", which must stay distinguishable
    # from "nothing was attempted" (design §4.1).
    missing_layers: list[str] = []


class Claim(BaseModel):
    """Status (6 values) + confidence label (4 values); no arbitrary decimal confidence."""

    id: str = Field(default_factory=lambda: new_id("c"))
    text: str = Field(min_length=1)
    claim_type: ClaimType = ClaimType.FACTUAL
    scope: str | None = None
    conditions: list[str] = []
    status: ClaimStatus
    confidence_label: ConfidenceLabel = ConfidenceLabel.LOW
    # Scope identity used for de-duplication (P4). Two claims merge only when this
    # key matches AND the merge gate passes; wording similarity never merges.
    identity_key: str | None = None

    @field_validator("text")
    @classmethod
    def _text_not_blank(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("claim text must not be blank")
        return v.strip()


class FalsificationAttempt(BaseModel):
    """One counter-search performed against one claim (P7).

    `leads` are keyword matches in a candidate's metadata — never a judgment
    about the claim. The field exists so a person can read the leads; nothing
    here may change `Claim.status`, and nothing here becomes Evidence.
    """

    id: str = Field(default_factory=lambda: new_id("fa"))
    run_id: str
    claim_id: str
    query: str
    verdict: FalsificationVerdict
    # New candidates only: identity-deduped and with known sources removed. A
    # count of raw provider hits would make `ALL_KNOWN` indistinguishable from
    # "the search returned nothing".
    candidates_seen: int = 0
    leads: list[dict] = []


class ClaimEvidenceRelation(BaseModel):
    claim_id: str
    evidence_id: str
    relation: EvidenceRelation
    rationale: str = ""


class ContradictionAssessment(BaseModel):
    claim_a_id: str
    claim_b_id: str
    relationship: ContradictionType
    explanation: str = ""
    confidence_label: ConfidenceLabel = ConfidenceLabel.LOW


class ResearchBudget(BaseModel):
    max_llm_calls: int = 80
    max_search_calls: int = 40
    max_sources_discovered: int = 100
    max_sources_deep_read: int = 20
    max_cost_usd: float = 5.0
    # usage counters
    llm_calls: int = 0
    search_calls: int = 0
    sources_discovered: int = 0
    sources_deep_read: int = 0
    cost_usd: float = 0.0
    # A zero `cost_usd` is ambiguous unless a price table was actually applied.
    # This flag distinguishes "measured zero" from "no price configured"; the
    # benchmark scorecard reports the latter as NOT_APPLICABLE, never 0.0.
    cost_price_configured: bool = False
    # Usage token counters. None means "the provider did not report usage for
    # this run" - it must never be conflated with a measured zero (design §7.3).
    llm_input_tokens: int | None = None
    llm_output_tokens: int | None = None
    # Whether every counted LLM call reported both token counts. None = legacy
    # row / not yet decided; False is sticky once set (a later complete call must
    # not erase a known gap); True means all calls were usage-complete.
    llm_token_usage_complete: bool | None = None

    def exceeded(self) -> bool:
        return (
            self.llm_calls >= self.max_llm_calls
            or self.search_calls >= self.max_search_calls
            or self.sources_discovered >= self.max_sources_discovered
            or self.sources_deep_read >= self.max_sources_deep_read
            or self.cost_usd >= self.max_cost_usd
        )


class ResearchRun(BaseModel):
    """Lightweight run state — the database remains the source of truth."""

    id: str = Field(default_factory=lambda: new_id("run"))
    question_id: str
    status: RunStatus = RunStatus.CREATED
    current_phase: str = "created"
    warnings: list[str] = []
    budget: ResearchBudget = Field(default_factory=ResearchBudget)


class ResearchTask(BaseModel):
    id: str = Field(default_factory=lambda: new_id("t"))
    run_id: str
    task_type: TaskType
    status: TaskStatus = TaskStatus.PENDING
    input_ids: list[str] = []
    output_ids: list[str] = []
    priority: int = 0


class ResearchContextView(BaseModel):
    """Controlled context view handed to LLM components (invariant 2.4)."""

    question: ResearchQuestion
    task: ResearchTask
    relevant_sources: list[SourceVersion] = []
    relevant_evidence: list[Evidence] = []
    relevant_claims: list[Claim] = []


class ResearchEvent(BaseModel):
    """Structured, persisted event — failures are never silently swallowed."""

    id: str = Field(default_factory=lambda: new_id("ev"))
    run_id: str
    event_type: EventType
    message: str = ""
    payload: dict = Field(default_factory=dict)
    failure_type: FailureType | None = None
    created_at: datetime = Field(default_factory=utcnow)


class TableValue(BaseModel):
    """One number inside a cell, with the metric it belongs to.

    A LaTeXML cell often holds several metrics at once: "3.46/8.32/11.42" is
    parameters/MACs/runtime and "31.11/0.90" is PSNR-Y/SSIM. Keeping only the
    first number silently attached 3.46 to the wrong metric.
    """

    label: str
    value: float
    unit: str | None = None


class TableCell(BaseModel):
    """One cell of an HTML table, with the number and footnote marker it carries.

    `text` is the cell as written (minus a trailing marker); `value` is only set
    when the cell holds a single number, because a range or a dash is not a
    measurement and must not become one.
    """

    text: str = ""
    value: float | None = None
    unit: str | None = None
    marker: str | None = None
    colspan: int = 1
    values: list[TableValue] = []


class TableColumn(BaseModel):
    """A metric column: its display label, its unit, and the header as written.

    `dataset` is set when a multi-dataset table names the dataset in a spanning
    header ("SIDD" over two PSNR/SSIM columns). The caption often names only one
    of several datasets, so the column is the authoritative place for this.
    """

    label: str
    unit: str | None = None
    raw: str = ""
    dataset: str | None = None
    train_dataset: str | None = None
    noise_sigma: float | None = Field(default=None, ge=0, allow_inf_nan=False)


class TableRow(BaseModel):
    """A data row: the method (or condition) and one cell per metric column."""

    label: str
    cells: list[TableCell] = []
    marker: str | None = None


class TableBlock(BaseModel):
    """A parsed HTML table: caption, columns, rows and footnotes.

    Stored on the chunk so the numbers keep their row/column identity. Flattening
    a table into prose destroys exactly the relation the answer needs ("11.42 is
    faster than 58.64 *on the same row*").
    """

    label: str
    caption: str = ""
    section: str | None = None
    columns: list[TableColumn] = []
    rows: list[TableRow] = []
    footnotes: dict[str, str] = {}
    parse_notes: list[str] = []

    def row_line(self, row: TableRow) -> str:
        """The row exactly as it appears in this table's chunk text."""
        parts = []
        for column, cell in zip(self.columns, row.cells):
            if not cell.text:
                continue
            rendered = f"{column.label} {cell.text}"
            if column.unit and not cell.text.strip().endswith(column.unit):
                rendered = f"{column.label} {cell.text} {column.unit}"
            parts.append(rendered)
        body = " | ".join(parts) if parts else "(no cell)"
        return f"{row.label} | {body}."

    def to_text(self) -> str:
        """Canonical, deterministic rendering used as the table's chunk text."""
        header = [column.raw or column.label for column in self.columns]
        lines = [f"{self.label}: {self.caption}".rstrip(), " | ".join(header)]
        if self.rows:
            lines.extend(self.row_line(row) for row in self.rows)
        else:
            lines.append("(no parsed rows)")
        lines.extend(f"{marker} {text}".strip() for marker, text in self.footnotes.items())
        return "\n".join(lines)


class DocumentChunk(BaseModel):
    """A provenance-preserving chunk of a source document (plan §15)."""

    id: str = Field(default_factory=lambda: new_id("chunk"))
    source_version_id: str
    page_index: int | None = None
    page_label: str | None = None
    section: str | None = None
    chunk_index: int
    text: str
    content_hash: str = ""
    # Set only for a table chunk. The text is `TableBlock.to_text()` and this
    # keeps the row/column structure that the flattened text cannot express.
    table_block: TableBlock | None = None

    def compute_hash(self) -> str:
        return hashlib.sha256(self.text.encode("utf-8")).hexdigest()
