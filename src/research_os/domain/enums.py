"""Domain enums for ResearchOS.

All enum values follow the implementation plan (ResearchOS-Implementation-Plan.md).
"""

from enum import StrEnum


class SourceType(StrEnum):
    PDF = "pdf"
    HTML = "html"
    MARKDOWN = "markdown"
    README = "readme"
    ARXIV = "arxiv"
    CONFERENCE = "conference"
    REPOSITORY = "repository"
    WEB = "web"


class SourceTier(StrEnum):
    """Discovery metadata describing how authoritative a version looks (plan §8).

    Deliberately NOT a global ranking: authority depends on the claim being
    evaluated (proceedings prove publication status, a repository proves
    implementation details). Use it to pick a canonical version, never to decide
    whether a claim is true.
    """

    OFFICIAL_PUBLICATION = "OFFICIAL_PUBLICATION"
    PREPRINT = "PREPRINT"
    REPOSITORY = "REPOSITORY"
    WEB = "WEB"
    UNKNOWN = "UNKNOWN"


class EvidenceType(StrEnum):
    TEXT = "text"
    QUANTITATIVE = "quantitative"
    TABLE = "table"
    FIGURE = "figure"


class ClaimStatus(StrEnum):
    SUPPORTED = "SUPPORTED"
    PARTIALLY_SUPPORTED = "PARTIALLY_SUPPORTED"
    DISPUTED = "DISPUTED"
    UNSUPPORTED = "UNSUPPORTED"
    REJECTED = "REJECTED"
    UNKNOWN = "UNKNOWN"


class ConfidenceLabel(StrEnum):
    HIGH = "HIGH"
    MEDIUM = "MEDIUM"
    LOW = "LOW"
    DISPUTED = "DISPUTED"


class ClaimType(StrEnum):
    FACTUAL = "factual"
    COMPARATIVE = "comparative"
    CAUSAL = "causal"
    MECHANISTIC = "mechanistic"
    METHODOLOGICAL = "methodological"


class EvidenceRelation(StrEnum):
    SUPPORTS = "SUPPORTS"
    CONTRADICTS = "CONTRADICTS"
    QUALIFIES = "QUALIFIES"
    BACKGROUND = "BACKGROUND"
    UNRELATED = "UNRELATED"


class ContradictionType(StrEnum):
    TRUE_CONTRADICTION = "TRUE_CONTRADICTION"
    SCOPE_DIFFERENCE = "SCOPE_DIFFERENCE"
    EXPERIMENTAL_INCOMPATIBILITY = "EXPERIMENTAL_INCOMPATIBILITY"
    COMPLEMENTARY = "COMPLEMENTARY"
    INSUFFICIENT_EVIDENCE = "INSUFFICIENT_EVIDENCE"


class TaskType(StrEnum):
    DECOMPOSE_QUESTION = "DECOMPOSE_QUESTION"
    DISCOVER_SOURCES = "DISCOVER_SOURCES"
    VERIFY_SOURCE = "VERIFY_SOURCE"
    READ_SOURCE = "READ_SOURCE"
    EXTRACT_EVIDENCE = "EXTRACT_EVIDENCE"
    EXTRACT_METHOD = "EXTRACT_METHOD"
    BUILD_CLAIM = "BUILD_CLAIM"
    CHECK_CONTRADICTION = "CHECK_CONTRADICTION"
    SEARCH_COUNTEREVIDENCE = "SEARCH_COUNTEREVIDENCE"
    REVIEW_FINDING = "REVIEW_FINDING"


class TaskStatus(StrEnum):
    PENDING = "PENDING"
    RUNNING = "RUNNING"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"


class RunStatus(StrEnum):
    CREATED = "CREATED"
    PLANNING = "PLANNING"
    RESEARCHING = "RESEARCHING"
    SYNTHESIZING = "SYNTHESIZING"
    REVIEWING = "REVIEWING"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"
    PAUSED = "PAUSED"


class FalsificationVerdict(StrEnum):
    """Two states, not three (P7 review P1-07).

    A title/abstract keyword match is a lead, not a verdict. Calling it
    `SUSPECT` would read as "this claim is suspect", which the system cannot
    support: measured on 582 real titles, every negative phrase scored 0, and
    `degrad` scored 57% by matching the field's own topic words.
    """

    ALL_KNOWN = "ALL_KNOWN"
    NEW_SOURCES = "NEW_SOURCES"


class EventType(StrEnum):
    RUN_CREATED = "RUN_CREATED"
    RUN_STATE_CHANGED = "RUN_STATE_CHANGED"
    TASK_STARTED = "TASK_STARTED"
    TASK_COMPLETED = "TASK_COMPLETED"
    TASK_FAILED = "TASK_FAILED"
    SOURCE_DISCOVERED = "SOURCE_DISCOVERED"
    SOURCE_VERIFIED = "SOURCE_VERIFIED"
    # Ordinary event: a source was read, not a thing that broke — same reasoning
    # as the METHOD_* events below.
    SOURCE_FETCHED = "SOURCE_FETCHED"
    # A preview is not a read (HD-022-E): the lightweight text was obtained, but it
    # never enters chunks or evidence. Separate event so "read" stays countable.
    SOURCE_PREVIEWED = "SOURCE_PREVIEWED"
    EVIDENCE_EXTRACTED = "EVIDENCE_EXTRACTED"
    CLAIM_BUILT = "CLAIM_BUILT"
    CONTRADICTION_ASSESSED = "CONTRADICTION_ASSESSED"
    # P7: a counter-search was attempted; whether anything came of it is in the
    # payload. Ordinary event — "we searched" is not a thing that broke.
    FALSIFICATION_SEARCHED = "FALSIFICATION_SEARCHED"
    # Ordinary events, not failures: design §7.5 keeps them out of `FailureType`
    # so the failure count stays a count of things that broke.
    METHOD_NAME_AMBIGUOUS = "METHOD_NAME_AMBIGUOUS"
    METHOD_MULTI_NAME = "METHOD_MULTI_NAME"
    FAILURE = "FAILURE"
    BUDGET_WARNING = "BUDGET_WARNING"
    BUDGET_EXCEEDED = "BUDGET_EXCEEDED"
    # P4 sidecar: conclusion prose -> claim basis, recorded once at run closeout.
    CONCLUSION_BASIS = "CONCLUSION_BASIS"


class FailureType(StrEnum):
    NETWORK_ERROR = "NETWORK_ERROR"
    SOURCE_UNAVAILABLE = "SOURCE_UNAVAILABLE"
    SOURCE_IDENTITY_AMBIGUOUS = "SOURCE_IDENTITY_AMBIGUOUS"
    PDF_PARSE_ERROR = "PDF_PARSE_ERROR"
    MODEL_SCHEMA_ERROR = "MODEL_SCHEMA_ERROR"
    CITATION_LOCATION_MISSING = "CITATION_LOCATION_MISSING"
    # A table was present but no row/column structure could be recovered. Distinct
    # from "the paper has no table": the answer is missing facts that exist on
    # the page, so the memo must say so instead of reporting zero numbers.
    TABLE_UNPARSEABLE = "TABLE_UNPARSEABLE"
    INSUFFICIENT_EVIDENCE = "INSUFFICIENT_EVIDENCE"
    SEARCH_STAGNATION = "SEARCH_STAGNATION"
    BUDGET_EXCEEDED = "BUDGET_EXCEEDED"
    CONTRADICTION_UNRESOLVED = "CONTRADICTION_UNRESOLVED"
    CROSS_RUN_PAIR = "CROSS_RUN_PAIR"
    # L3 (design §7.5). All four are failures in the sense that a paper that
    # should have a description did not get one; the message and payload say
    # which step refused it.
    METHOD_POINT_UNLOCATABLE = "METHOD_POINT_UNLOCATABLE"
    METHOD_STATEMENT_UNSUPPORTED = "METHOD_STATEMENT_UNSUPPORTED"
    METHOD_DESCRIPTION_REJECTED = "METHOD_DESCRIPTION_REJECTED"
    METHOD_DESCRIPTION_SKIPPED = "METHOD_DESCRIPTION_SKIPPED"
