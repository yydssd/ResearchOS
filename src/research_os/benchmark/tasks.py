"""Benchmark task files for P8 (plan §22).

A task is data, not code: the question, the corpus it is allowed to read, the
facts a correct answer must recover, and the claims that must never appear.
Nothing here runs a model or a pipeline; `loader` and `checks` live in
`runner.py` so a malformed task cannot be discovered halfway through a run.

Paths are resolved against the repository root. `data/` is ignored by git on
purpose (fetchable derivatives), so a task file pins content with `sha256`
instead of assuming the file is present: a missing file is `CORPUS_MISSING`,
never a silent zero.
"""

from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path

from pydantic import BaseModel, Field, model_validator

from research_os.sources.normalize import normalize_title, title_similarity

REPO_ROOT = Path(__file__).resolve().parents[3]
TASK_SUFFIX = ".json"

# Identity fields a contradiction-probe fingerprint may name. These are the
# seven slots parsed out of a claim's `identity_key` in `metrics.py`; this
# tuple is the single source of truth so task loading and scoring cannot drift
# onto two different whitelists.
IDENTITY_FIELDS: tuple[str, ...] = (
    "subject",
    "task",
    "dataset",
    "metric",
    "direction",
    "conditions",
    "value_bucket",
)


class SourceSpec(BaseModel):
    """One corpus file a task is allowed to use.

    `key` is the task-local name used by facts and reports; it is deliberately
    not a source identity (doi/arxiv/title) because a benchmark author must be
    able to write a fact before deciding which identifier the loader will find.
    """

    key: str = Field(min_length=1)
    title: str = Field(min_length=1)
    path: str = Field(min_length=1)
    sha256: str | None = None
    doi: str | None = None
    arxiv_id: str | None = None
    source_type: str | None = None

    def resolved(self, root: Path = REPO_ROOT) -> Path:
        path = Path(self.path)
        return path if path.is_absolute() else root / path


_LOOSE_NUMBER = re.compile(r"^\d+(?:\.\d+)?$")


class LooseMatch(BaseModel):
    """Paraphrase-robust coverage spec for one critical fact.

    `numbers` must all appear as whole numeric tokens; `any_of` requires at
    least one anchor term. This is a coverage proxy, not a support judgment.
    """

    numbers: list[str] = Field(default_factory=list)
    any_of: list[str] = Field(default_factory=list)

    @model_validator(mode="after")
    def _validate(self) -> "LooseMatch":
        if not self.numbers and not self.any_of:
            raise ValueError("loose_match needs at least one number or one anchor term")
        for number in self.numbers:
            if not _LOOSE_NUMBER.match(number or ""):
                raise ValueError(
                    f"loose_match number {number!r} must be a plain numeric token "
                    "(no %, dB, unit, or empty spec)"
                )
        return self


class CriticalFact(BaseModel):
    """One fact a correct report must recover.

    `must_match` is a conjunction over normalized whitespace: every phrase has to
    appear in one claim. One phrase per fact would let a report match a word
    without stating the number, which is the failure mode this benchmark exists
    to catch.
    """

    id: str = Field(min_length=1)
    statement: str = Field(min_length=1)
    source_key: str = Field(min_length=1)
    must_match: list[str] = Field(min_length=1)
    loose_match: LooseMatch | None = None


class ContradictionProbe(BaseModel):
    """A known contradiction the run is expected to detect.

    Fingerprints are partial: only the named identity fields participate, so a
    probe can say "same subject and dataset, opposite direction" without
    spelling a metric the paper may not report.
    """

    a: dict[str, str] = Field(default_factory=dict)
    b: dict[str, str] = Field(default_factory=dict)
    relationship: str = "TRUE_CONTRADICTION"

    @model_validator(mode="after")
    def _validate(self) -> "ContradictionProbe":
        if not self.a or not self.b:
            raise ValueError("a contradiction probe needs both fingerprints")
        unknown = sorted(
            {key for side in (self.a, self.b) for key in side if key not in IDENTITY_FIELDS}
        )
        if unknown:
            raise ValueError(
                f"unknown fingerprint key(s) {unknown}; "
                f"allowed identity fields: {', '.join(IDENTITY_FIELDS)}"
            )
        return self


class BenchmarkTask(BaseModel):
    id: str = Field(min_length=1)
    question: str = Field(min_length=3)
    domain: str | None = None
    notes: str = ""
    sources: list[SourceSpec] = Field(min_length=1)
    required_source_keys: list[str] = Field(default_factory=list)
    critical_facts: list[CriticalFact] = Field(default_factory=list)
    forbidden_claims: list[str] = Field(default_factory=list)
    expected_scope_issues: list[str] = Field(default_factory=list)
    expected_contradictions: list[ContradictionProbe] = Field(default_factory=list)

    @model_validator(mode="after")
    def _consistent(self) -> "BenchmarkTask":
        keys = [source.key for source in self.sources]
        if len(keys) != len(set(keys)):
            raise ValueError(f"{self.id}: duplicate source key")
        facts = [fact.id for fact in self.critical_facts]
        if len(facts) != len(set(facts)):
            raise ValueError(f"{self.id}: duplicate critical-fact id")
        available = set(keys)
        unknown_required = [key for key in self.required_source_keys if key not in available]
        if unknown_required:
            raise ValueError(f"{self.id}: required source key not in sources: {unknown_required}")
        unknown_fact_sources = [
            fact.source_key for fact in self.critical_facts if fact.source_key not in available
        ]
        if unknown_fact_sources:
            raise ValueError(
                f"{self.id}: critical fact names unknown source: {unknown_fact_sources}"
            )
        return self

    def source(self, key: str) -> SourceSpec:
        for source in self.sources:
            if source.key == key:
                return source
        raise KeyError(f"{self.id}: unknown source key {key}")


class CorpusIssue(BaseModel):
    source_key: str
    path: str
    reason: str


def load_task(
    path: str | Path,
    *,
    root: Path = REPO_ROOT,
    check_corpus: bool = False,
) -> BenchmarkTask:
    """Read one task file; structure is validated, corpus is optional.

    `check_corpus=False` is the default because the runner wants to *report*
    `CORPUS_MISSING` per task instead of aborting a five-task batch on the first
    absent derivative.
    """
    task_path = Path(path)
    data = json.loads(task_path.read_text(encoding="utf-8"))
    task = BenchmarkTask.model_validate(data)
    if check_corpus:
        issues = corpus_issues(task, root=root)
        if issues:
            raise ValueError(
                f"{task.id}: corpus not usable: "
                + "; ".join(f"{issue.source_key}:{issue.reason}" for issue in issues)
            )
        # Lazy import: metrics.py imports tasks.py, so a top-level import here
        # would be circular.
        from research_os.benchmark.metrics import loose_match_issues

        loose_issues = loose_match_issues(task, root=root)
        if loose_issues:
            raise ValueError(
                f"{task.id}: corpus not usable: " + "; ".join(loose_issues)
            )
    return task


def load_tasks(
    directory: str | Path,
    *,
    root: Path = REPO_ROOT,
    check_corpus: bool = False,
) -> list[BenchmarkTask]:
    paths = sorted(Path(directory).glob(f"*{TASK_SUFFIX}"))
    tasks = [load_task(path, root=root, check_corpus=check_corpus) for path in paths]
    ids = [task.id for task in tasks]
    if len(ids) != len(set(ids)):
        raise ValueError(f"duplicate task id in {directory}")
    return tasks


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def corpus_issues(task: BenchmarkTask, *, root: Path = REPO_ROOT) -> list[CorpusIssue]:
    """Missing files and hash mismatches, one entry per unusable source."""
    issues: list[CorpusIssue] = []
    for source in task.sources:
        path = source.resolved(root)
        if not path.exists():
            issues.append(CorpusIssue(source_key=source.key, path=str(path), reason="missing"))
            continue
        if source.sha256 and _sha256(path) != source.sha256.lower():
            issues.append(
                CorpusIssue(source_key=source.key, path=str(path), reason="sha256 mismatch")
            )
    return issues


def source_matches(spec: SourceSpec, version: object) -> bool:
    """Identity match, in the same doi > arxiv > normalized-title order.

    A conflict on an identifier kind both sides carry is decisive even when the
    title looks similar: two versions of the same title with different DOIs are
    different works (the resolver refuses that merge for the same reason).
    """
    spec_doi = (spec.doi or "").strip().lower()
    version_doi = (getattr(version, "doi", None) or "").strip().lower()
    if spec_doi and version_doi:
        return spec_doi == version_doi
    spec_arxiv = (spec.arxiv_id or "").strip().lower()
    version_arxiv = (getattr(version, "arxiv_id", None) or "").strip().lower()
    if spec_arxiv and version_arxiv:
        return spec_arxiv == version_arxiv
    title = getattr(version, "title", None) or ""
    if not title:
        return False
    if normalize_title(spec.title) == normalize_title(title):
        return True
    return title_similarity(spec.title, title) >= 0.92
