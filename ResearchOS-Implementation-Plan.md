# ResearchOS — Implementation Plan

> **Mission statement**
>
> *Build a research system that knows why it believes a conclusion, where the supporting evidence comes from, what evidence challenges that conclusion, and how uncertain the result remains.*
>
> Until benchmark evidence shows otherwise: **reliability, measurability, and traceability take priority over autonomy.**

> **2026-12-02 路线修订**。P0–P7 已有可运行实现。近期目标是交付一份可逐条复核的 AIOIR 证据备忘录，并补齐支撑对外效果结论的 P8 证据。当前执行顺序和四周验收见 [§30](#30-development-order) 与 [§31](#31-four-week-target-roadmap)。批次协议和正式裁决以各自的冻结记录为准。

---

## Table of Contents

1. [Objective](#1-objective)
2. [Core Invariants](#2-core-invariants)
3. [Initial Scope](#3-initial-scope)
4. [MVP Levels](#4-mvp-levels)
5. [Recommended Technology](#5-recommended-technology)
6. [Minimal Repository Structure](#6-minimal-repository-structure)
7. [Core Domain Model](#7-core-domain-model)
8. [Source Authority](#8-source-authority)
9. [Research Task Model](#9-research-task-model)
10. [Orchestration](#10-orchestration)
11. [LLM Interface](#11-llm-interface)
12. [Phase 0 — Foundation](#12-phase-0--foundation)
13. [Phase 1 — First Vertical Slice](#13-phase-1--first-vertical-slice)
14. [Phase 2 — Source Discovery and Verification](#14-phase-2--source-discovery-and-verification)
15. [Phase 3 — Evidence Quality](#15-phase-3--evidence-quality)
16. [Phase 4 — Claim Synthesis](#16-phase-4--claim-synthesis)
17. [Phase 5 — Contradiction Analysis](#17-phase-5--contradiction-analysis)
18. [Phase 6 — Research Memo](#18-phase-6--research-memo)
19. [Phase 7 — Falsification](#19-phase-7--falsification)
20. [Phase 8 — Evaluation](#20-phase-8--evaluation) · [v3.6 复测与收口](#202-v36-复测与收口2026-12-02)
21. [Initial Evaluation Metrics](#21-initial-evaluation-metrics)
22. [Benchmark Strategy](#22-benchmark-strategy) · [相关项目与 ResearchOS 的取舍](#221-相关项目与-researchos-的取舍)
23. [Research Reviewer](#23-research-reviewer)
24. [Confidence Representation](#24-confidence-representation)
25. [Failure Model](#25-failure-model)
26. [Budget Control](#26-budget-control)
27. [Security](#27-security)
28. [MVP API](#28-mvp-api)
29. [MVP CLI](#29-mvp-cli)
30. [Development Order](#30-development-order)
31. [Four-Week Target Roadmap](#31-four-week-target-roadmap)
32. [First Pull Request](#32-first-pull-request)
33. [Second Pull Request](#33-second-pull-request)
34. [Coding Agent Rules](#34-coding-agent-rules)
35. [Architecture Decision Rule](#35-architecture-decision-rule)
36. [Definition of Done — MVP-1](#36-definition-of-done--mvp-1)
37. [Definition of Success](#37-definition-of-success)

---

## 1. Objective

Build a reliable research system for technical and scientific research.

ResearchOS is **not** a generic chatbot and **not** a multi-agent role-play system.

The first objective is to establish a **measurable research pipeline** where important conclusions can be traced through:

```text
Conclusion
    ↓
Claim
    ↓
Evidence
    ↓
Canonical Source
```

The system should improve research reliability compared with a simple:

```text
Search → RAG → Report
```

pipeline.

**Reliability and measurability take priority over autonomy.**

---

## 2. Core Invariants

These rules should remain true throughout implementation.

### 2.1 Evidence and claims are different objects

Never merge the following into one generic memory object:

- Source
- Evidence
- Claim
- Hypothesis
- Decision

Semantics:

- A **source** contains evidence.
- **Evidence** may support, contradict, qualify, or fail to support a claim.
- **Claims** are synthesized interpretations of evidence.
- **Hypotheses** are research propositions that may later motivate experiments.

### 2.2 Every major factual conclusion must be traceable

Required chain:

```text
final finding
  → claim
  → claim-evidence relation
  → evidence
  → source version
  → identifiable source location
```

If this chain is incomplete, the finding must be marked **unsupported** or **uncertain**.

### 2.3 Research state is explicit

Do not use chat history as the primary research state.

Persistent state should include:

- research run
- question
- subquestions
- tasks
- works
- source versions
- evidence
- claims
- claim-evidence relations
- contradictions
- hypotheses
- decisions
- events
- budget usage

### 2.4 Database is the source of truth

Do not maintain a second complete copy of all research objects inside a large `ResearchState` object. Use a lightweight run state:

```python
class ResearchRun(BaseModel):
    id: str
    question_id: str
    status: RunStatus
    current_phase: str
    warnings: list[str]
    budget: ResearchBudget
```

Sources, evidence, claims, relations, tasks, and events should be stored independently.

LLM components should receive only a **controlled context view**:

```python
class ResearchContextView(BaseModel):
    question: ResearchQuestion
    task: ResearchTask

    relevant_sources: list[SourceVersion] = []
    relevant_evidence: list[Evidence] = []
    relevant_claims: list[Claim] = []
```

### 2.5 Prefer deterministic code over LLM calls

Do not implement every component as an Agent.

**Use deterministic code for:**

- DOI normalization
- arXiv identifier parsing
- metadata matching
- source deduplication
- budget accounting
- state transitions
- graph traversal
- citation formatting
- schema validation

**Use LLM reasoning only where semantic judgment is needed:**

- question decomposition
- evidence extraction
- claim normalization
- scope comparison
- contradiction judgment
- counter-search generation
- research review

### 2.6 Evaluation starts before the full system exists

Do not postpone evaluation until the final phase.

Each major capability should have **fixtures and measurable tests** when it is introduced.

---

## 3. Initial Scope

The first usable system is:

```text
Question
   ↓
Planning
   ↓
Source Discovery
   ↓
Source Verification
   ↓
Document Reading
   ↓
Evidence Extraction
   ↓
Claim Construction
   ↓
Claim–Evidence Relations
   ↓
Contradiction Analysis
   ↓
Research Memo
```

The first version:

- does **NOT** execute experiments;
- does **NOT** run external repository code;
- does **NOT** require a frontend.

---

## 4. MVP Levels

### MVP-1 — Evidence Research System

Implement:

```text
Question
  → Search
  → Source Verification
  → Evidence
  → Claims
  → Claim–Evidence Graph
  → Contradictions
  → Memo
```

**Goal:** Produce a research memo whose major factual claims have inspectable provenance.

### MVP-2 — Scientific Reasoning System

Add:

- Hypothesis Generation
- Counter-search
- Falsification
- Research Gaps
- Uncertainty Analysis

**Goal:** The system should actively search for reasons its conclusions may be wrong.

### MVP-3 — Experiment Planning System

Add:

- `ExperimentSpec`
- Controls
- Metrics
- Budget
- Go / No-Go Criteria

**Goal:** Produce constrained experiment specifications suitable for a Coding Agent.

No autonomous code execution is required yet.

---

## 5. Recommended Technology

**Use:**

| Layer | Technology |
| --- | --- |
| Language | Python 3.12+ |
| API | FastAPI |
| Validation | Pydantic v2 |
| ORM | SQLAlchemy |
| Database | SQLite |
| Testing | pytest |
| HTTP | httpx |
| PDF | PyMuPDF |
| HTML parsing | BeautifulSoup or selectolax |

**Optional later:**

- PostgreSQL
- Playwright
- OpenAlex
- Crossref
- Semantic Scholar
- arXiv API
- GitHub API

**Avoid introducing until there is measured need:**

- Neo4j
- vector databases
- agent frameworks
- distributed queues
- complex frontend stacks

---

## 6. Minimal Repository Structure

Start smaller than the final architecture.

```text
research-os/
│
├── README.md
├── IMPLEMENTATION_PLAN.md
├── pyproject.toml
│
├── src/
│   └── research_os/
│       ├── main.py
│       ├── config.py
│       │
│       ├── domain/
│       │   ├── models.py
│       │   └── enums.py
│       │
│       ├── storage/
│       │   ├── database.py
│       │   └── repositories.py
│       │
│       ├── llm/
│       │   ├── base.py
│       │   └── structured.py
│       │
│       ├── research/
│       │   ├── planner.py
│       │   ├── source_verifier.py
│       │   ├── evidence_extractor.py
│       │   ├── claim_builder.py
│       │   ├── contradiction.py
│       │   └── reviewer.py
│       │
│       ├── documents/
│       │   ├── loader.py
│       │   └── chunks.py
│       │
│       ├── orchestration/
│       │   ├── supervisor.py
│       │   └── tasks.py
│       │
│       ├── reporting/
│       │   └── memo.py
│       │
│       └── evaluation/
│           ├── metrics.py
│           └── runner.py
│
├── tests/
│   ├── unit/
│   ├── integration/
│   └── fixtures/
│
└── eval/
    └── tasks/
```

**Do not create additional folders until real code requires them.**

---

## 7. Core Domain Model

### 7.1 ResearchQuestion

```python
class ResearchQuestion(BaseModel):
    id: str
    question: str
    domain: str | None = None
    constraints: list[str] = []
```

### 7.2 ResearchWork

A logical research work should be separate from individual publication versions.

```python
class ResearchWork(BaseModel):
    id: str
    canonical_title: str
    authors: list[str]
```

Example:

```text
one logical paper
├── arXiv v1
├── arXiv v2
├── conference proceedings
├── project page
└── official repository
```

These should **not** be incorrectly treated as five independent papers.

### 7.3 SourceVersion

```python
class SourceVersion(BaseModel):
    id: str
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

    verified: bool = False
    verification_notes: list[str] = []

    local_path: str | None = None
```

### 7.4 Evidence

Evidence must point to an identifiable location.

```python
class Evidence(BaseModel):
    id: str
    source_version_id: str

    evidence_type: EvidenceType

    text: str

    section: str | None = None

    page_index: int | None = None
    page_label: str | None = None

    table: str | None = None
    figure: str | None = None

    chunk_id: str | None = None

    char_start: int | None = None
    char_end: int | None = None

    content_hash: str | None = None
```

**Never store only an LLM-generated summary without source location.**

### 7.5 Claim

```python
class Claim(BaseModel):
    id: str

    text: str

    claim_type: ClaimType

    scope: str | None = None
    conditions: list[str] = []

    status: ClaimStatus

    confidence_label: ConfidenceLabel
```

Suggested status (`ClaimStatus`):

- `SUPPORTED`
- `PARTIALLY_SUPPORTED`
- `DISPUTED`
- `UNSUPPORTED`
- `REJECTED`
- `UNKNOWN`

Suggested confidence (`ConfidenceLabel`):

- `HIGH`
- `MEDIUM`
- `LOW`
- `DISPUTED`

**Do not generate arbitrary decimal confidence as the primary representation.**

### 7.6 ClaimEvidenceRelation

```python
class ClaimEvidenceRelation(BaseModel):
    claim_id: str
    evidence_id: str

    relation: EvidenceRelation
    rationale: str
```

Relations (`EvidenceRelation`):

- `SUPPORTS`
- `CONTRADICTS`
- `QUALIFIES`
- `BACKGROUND`
- `UNRELATED`

### 7.7 ContradictionAssessment

```python
class ContradictionAssessment(BaseModel):
    claim_a_id: str
    claim_b_id: str

    relationship: ContradictionType

    explanation: str
    confidence_label: ConfidenceLabel
```

Possible relationships (`ContradictionType`):

- `TRUE_CONTRADICTION`
- `SCOPE_DIFFERENCE`
- `EXPERIMENTAL_INCOMPATIBILITY`
- `COMPLEMENTARY`
- `INSUFFICIENT_EVIDENCE`

---

## 8. Source Authority

Do not treat source quality as one universal ranking. A source's authority depends partly on the claim being evaluated.

**Examples:**

For publication status:

```text
official proceedings > arXiv > repository
```

For implementation details:

```text
official repository > paper description
```

For independent reproducibility:

```text
independent reproduction
```

may provide evidence that the original paper cannot provide.

**Implement source tier initially as discovery metadata, not as absolute truth.**

---

## 9. Research Task Model

Research should operate through explicit tasks.

```python
class ResearchTask(BaseModel):
    id: str
    run_id: str

    task_type: TaskType
    status: TaskStatus

    input_ids: list[str]
    output_ids: list[str]

    priority: int
```

Examples of task types:

- `DECOMPOSE_QUESTION`
- `DISCOVER_SOURCES`
- `VERIFY_SOURCE`
- `READ_SOURCE`
- `EXTRACT_EVIDENCE`
- `BUILD_CLAIM`
- `CHECK_CONTRADICTION`
- `SEARCH_COUNTEREVIDENCE`
- `REVIEW_FINDING`

---

## 10. Orchestration

Use two structures.

### 10.1 Run state machine

High-level state:

```text
CREATED
PLANNING
RESEARCHING
SYNTHESIZING
REVIEWING
COMPLETED
FAILED
PAUSED
```

### 10.2 Dynamic task graph

Detailed work should be represented as tasks.

```text
Question
│
├── Subquestion A
│   ├── Search A
│   ├── Verify P1
│   ├── Verify P2
│   └── Extract Evidence
│
└── Claim C3
    ├── Find Support
    ├── Find Counterevidence
    └── Resolve Scope Difference
```

Research may return to search after synthesis or contradiction analysis.

**Do not force the entire research process into a strictly linear pipeline.**

---

## 11. LLM Interface

Keep model providers replaceable.

```python
class LLMProvider(Protocol):
    async def generate(
        self,
        messages: list[Message],
        response_model: type[BaseModel] | None = None,
    ) -> Any:
        ...
```

Requirements:

- structured output validation
- timeouts
- error propagation
- usage tracking
- provider-independent research logic

Prompts should be **versioned**, for example:

- `evidence_extractor_v1`
- `claim_normalizer_v1`
- `contradiction_judge_v1`

---

## 12. Phase 0 — Foundation

**Goal:** Create the smallest stable project foundation.

Implement:

- `pyproject.toml`
- configuration
- domain models
- SQLAlchemy setup
- SQLite initialization
- repository layer
- `LLMProvider` protocol
- structured events
- pytest
- FastAPI health endpoint

Do **not** implement live search. Do **not** create every future abstraction.

**Required tests:**

- database initialization
- domain model validation
- repository create/read
- event persistence
- budget initialization
- health endpoint

**Acceptance:**

```bash
pytest
```

passes, and:

```bash
uvicorn research_os.main:app
```

starts successfully.

---

## 13. Phase 1 — First Vertical Slice

This is the **most important early milestone**.

Do **NOT** implement internet search first. Use 3–5 fixed local papers or source fixtures.

Pipeline:

```text
Research Question
      ↓
Known Local Sources
      ↓
PDF / HTML Loader
      ↓
Evidence Extraction
      ↓
Candidate Claims
      ↓
Claim–Evidence Relations
      ↓
Markdown Memo
```

**Goal:** Prove that the core ResearchOS abstraction works before adding large infrastructure.

**Acceptance** — given a fixed question and fixed papers, the system produces:

- at least 3 claims;
- supporting evidence for each supported claim;
- source location for each evidence object;
- at least one unsupported or uncertain claim when appropriate;
- a Markdown report.

For any supported claim, the following must be queryable:

```text
Claim → Evidence → SourceVersion → exact source location
```

---

## 14. Phase 2 — Source Discovery and Verification

Only after the vertical slice works, add live source discovery.

Implement:

- query generation
- search provider abstraction
- candidate source model
- DOI normalization
- arXiv normalization
- title matching
- author matching
- version merging
- canonical work resolution

Possible providers:

- Crossref
- OpenAlex
- arXiv
- Semantic Scholar
- web search

**Rules:**

- Search results are **discovery candidates only**.
- Search snippets must **never** become final evidence.

**Acceptance** — for one research question:

- ≥ 10 source candidates;
- duplicate versions merged;
- canonical work identity stored;
- verified and unverified sources distinguished.

Known duplicate fixture — an arXiv paper + its conference version must map to the **same logical work**.

---

## 15. Phase 3 — Evidence Quality

Improve document processing. Support:

- PDF
- HTML
- Markdown
- GitHub README

Chunks must preserve provenance. Each chunk should retain:

- `source_version_id`
- `page_index`
- `page_label`
- `section`
- `chunk_index`
- `text`
- `content_hash`

### Structured experimental evidence

Where possible, represent quantitative evidence separately:

```python
class QuantitativeEvidence(BaseModel):
    evidence_id: str

    dataset: str | None
    metric: str | None

    method: str | None
    value: float | None

    comparator: str | None
    comparator_value: float | None

    protocol: str | None
```

This should later help avoid invalid cross-paper comparisons.

---

## 16. Phase 4 — Claim Synthesis

Implement:

- claim normalization
- duplicate detection
- scope extraction
- condition extraction
- claim-evidence relation generation
- unsupported claim detection

**Do not merge claims simply because their wording is similar.**

Keep claims separate when materially different in:

- dataset
- task
- metric
- architecture
- training setup
- model scale
- evaluation protocol

**Acceptance** — the system must correctly distinguish:

> A improves Rain100H PSNR

from:

> A improves SIDD PSNR

and must not merge them into:

> A improves image restoration.

without qualification.

---

## 17. Phase 5 — Contradiction Analysis

Implement pairwise contradiction assessment only for relevant claims.

The system must distinguish:

- true contradiction
- scope difference
- experimental incompatibility
- complementary findings
- insufficient evidence

Example:

- **Claim A:** Spatial conditioning improves Rain100H with Transformer backbone.
- **Claim B:** Spatial conditioning shows no gain on SIDD with CNN backbone.

**The default result should not be `TRUE_CONTRADICTION`.**

**Acceptance:**

- Create at least **20 manually curated contradiction fixtures**.
- Target first: **≥ 85% classification accuracy** on the fixture set.

The benchmark number is provisional and can later be replaced with better evaluation.

---

## 18. Phase 6 — Research Memo

Generate Markdown with the required structure:

```markdown
# Research Question
# Executive Conclusion
# Scope and Search Strategy
# Key Findings
## Finding 1
Claim
Evidence
Counterevidence
Confidence
Limitations
# Contradictions and Open Questions
# Uncertainty
# Candidate Research Gaps
# Sources
```

Rules:

- Every major factual finding should include evidence references.
- Claims without sufficient evidence must be labeled clearly.

---

## 19. Phase 7 — Falsification

After the normal research loop is stable, add explicit counter-search.

For important claims or hypotheses:

- generate counter-query;
- search contradictory work;
- search negative ablations;
- search alternative explanations;
- inspect source code when relevant.

The objective is to **attempt to disprove**, not to find additional supporting papers.

**Example**

Hypothesis:

> Spatial degradation cues improve restoration because they provide location-specific degradation information.

Counter-search should ask questions such as:

- Does the gain remain under feature-only matched controls?
- Are improvements caused by parameter count?
- Are there negative ablations?
- Does the effect disappear on another dataset?
- Does the implementation actually use the claimed signal?

---

## 20. Phase 8 — Evaluation

Evaluation runs throughout development, but this phase creates the complete benchmark runner. Compare:

**Baseline A**

```text
Search → concatenate retrieved material → one-shot report
```

**Baseline B**

```text
Search → RAG → report
```

**ResearchOS**

```text
Planning → Verification → Evidence → Claims → Contradictions
         → Falsification → Review → Report
```

### 20.1 Report-level citation support calibration (P3c, 2026-11-21)

Report-level citation support is a separate unit from citation-level support: a generated report sentence is checked against the cited evidence sentence, with a four-class label (`supported` / `partial` / `unsupported` / `unclear`).

Current profile: **A V2** (`strict-a-v2`) is the primary judge; B (`baseline`) is diagnostic only. On 101 held-out v2 claims after 8 hard-case adjudications (98 supported / 1 partial / 2 unsupported): A V2 **99/101 (κ 0.7433)**, A v3 **98/101 (κ 0.6572)**, B **96/101 (κ 0.4868)**.

A deterministic pre-pass now handles verbatim claims before any model call: if normalized claim == normalized evidence and no invalidating note is present, label `supported`; if a retraction/correction/“results incorrect” note is present, abstain and let the judge decide. It is implemented in `src/research_os/reporting/verbatim_identity.py` and wired into `scripts/run_citation_judge_api.py --verbatim-bypass`. Held-out v2 is **97/101 verbatim**, all human-supported; after the pre-pass A V2 and A v3 both reach **101/101**, B **100/101**. Dev 83 becomes A v3 **83/83**, A V2 **81/83**; the remaining A V2 misses are two trade-off claims, not verbatim errors.

Status: **`PROBE_ONLY / NOT_A_GATE`**. The 101-claim sample is hard-case enriched and has only 3 minority labels; gate remains **`SCREENING_ONLY`**, P8 remains **`PARTIAL`**. Do not use this as a primary metric or as evidence that calibration passed. Next step is W3b: a fresh, non-verbatim-enriched held-out with at least 30 minority labels. See `docs/evaluation/2026-11-21-p3c-verbatim-bypass.md` and `docs/superpowers/plans/2026-11-21-p3c-w3b-non-verbatim.md`.

W3b status (2026-11-20): the 10-seed packet is built at `docs/evaluation/p3c_heldout_v3/` (`aioir_011`–`aioir_020`, 10 arXiv OA PDFs hash-pinned). v3.2 (`packet.json`, sha256 `7c3270c6…`) has **V=100; N=60 text = 29 natural + 24 reused hard + 7 fresh hard**; 7 `null` table/figure claims are excluded from the N gate. All 60 N claims now have labels: **41 supported / 9 partial / 10 unsupported**. **Probe result:** V 100/100 deterministic verbatim pass; A V2 **44/60**, κ 0.5533, specificity 1.000, supported recall 28/41, partial 8/9, unsupported 8/10, balanced 0.7906; A v3 42/60; B 35/60. Mechanical gate: **`PROBE_ONLY`** because hardcase supported is **13/31 = 41.9%**, minority is **19 < 20**, and A V2 balanced is **0.7906 < 0.85**. **Gold audit** (`probe_v32/gold_audit_v32.md`) found 15 `supported` labels inconsistent with the evidence-only rule (12 hard + 3 natural); if corrected, gold becomes 26/18/16 and hardcase supported falls to 1/31, but this is a sensitivity scenario, not active gold. A post-hoc A v4 (`strict-a-v4`) scores 52/60 on candidate-corrected gold and passes all N thresholds there, but it was written after seeing the same 60 labels and must be validated on a fresh v3.3 packet; it is **not** gate evidence. See `docs/evaluation/p3c_heldout_v3/CALIBRATION_REPORT_V32.md`. Next: re-audit the 15 gold candidates, then build a fresh v3.3 packet for A v4 validation.

W3b follow-up (2026-11-22, synced 2026-11-26): the "next" above is **superseded** — v3.3/v3.4 were built and the line closed at **v3.5** (`docs/evaluation/p3c_heldout_v35/`, 12 arXiv OA papers, 180 claims = V100 + N80, pre-registered `GATE_POLICY_V35.json`). Primary judge **A_v6** (`strict-a-v6`): exact **75/80**, κ **0.8952**, balanced **0.9191**, supported specificity **36/36**, partial recall 22/23, unsupported recall 11/13 — **all five N thresholds PASS**; gate **PASS accepted**, gold `effective=true` after user review of the AI annotation (`HUMAN_REVIEWED_AI_GOLD_V6_BOUNDARY`; metadata-only upgrade, items sha unchanged). A_v2 is paired-diagnostic only (fails unsupported recall / balanced). Boundaries: this is **not independent human blind gold**; `report_citation_support` remains **`SCREENING_ONLY`** and P8 remains **`PARTIAL`**. Remaining on this line: the **two-annotator human blind review** (88-row de-identified sheet + scoring tooling ready, `PLANNED / TOOLING_READY / NOT_EXECUTED`; annotators must be fresh — anyone who has seen the AI gold, distribution, or addendum is ineligible, including the coordinator). See `docs/evaluation/2026-11-22-p8-p3c-v35-acceptance.md` and `docs/evaluation/p3c_heldout_v35/HUMAN_BLIND_REVIEW_PLAN_V35.md`.

v3.6 execution validation (2026-11-29 → 2026-12-02): the first fresh 60-anchor hardbatch received three isolated AI prelabels and full owner gold review. Cohen κ was **0.8782 / 0.7224 / 0.8488**, with zero cannot answers. Under the final 10-item D1 set, AG2 and AG3 each missed **HB-02-A5/T60** by treating a proposition mismatch as an omission. The owner adopted **FAIL** (DEC-16) and approved a process fix at the existing threshold (DEC-17). DEF-01 and DEF-03 were replayed on the first batch. See §18 of the [execution handover](docs/handover/2026-11-29-v36-execution-validation-handover.md) and §20 of [RUN_LOGIC](docs/evaluation/p3c_heldout_v35/v36_protocol/RUN_LOGIC_v36.md). The current retest plan is in §20.2.

### 20.2 v3.6 复测与收口（2026-12-02）

| 验证对象 | 当前结论 | 结论适用范围 |
| --- | --- | --- |
| v3.5 A_v6 固定 packet | **PASS accepted** | 固定 N80 对经用户审验的 AI gold。独立人工盲标工具已就绪，状态为 `PLANNED / TOOLING_READY / NOT_EXECUTED`。 |
| v3.6 hardbatch | **FAIL final**（DEC-16） | 7 条初判 D1 集合为 0 漏判，裁决后的 10 条集合 AG2、AG3 各漏 1 条。作为项目治理裁决和缺陷定位有效，统计解释应披露集合在看到作答后扩张及其翻转。 |
| v3.6 hardbatch2 | **PASS**（2026-12-03 解盲） | 新 12 篇、60 条；三代理 κ 0.7143 / 0.6427 / 0.6744（门槛 0.60 全过），D1 预锁交集 11 条漏判 0/0/0，cannot 0；gold S32/P7/U21（29 条 owner 豁免理由）。诊断：P 类召回 3/7、3/7、4/7；AG2 论文簇 95% 区间下限 0.5560，跨批引用需带区间。 |
| 产品与里程碑 | `report_citation_support = SCREENING_ONLY`，`P8 = PARTIAL` | 产品能力升级需要独立人工证据及 P8 预注册验收。 |

**同日复测完成（2026-12-03）。** owner 已确认 20 条抽样 claim 按原文进入复测（DEC-20 锁定盲态 D1 口径），并给出剩余 29 条 gold 的补录指令（空白=U、其余=S、理由豁免，DEC-21）。三代理补齐 60 条作答后解盲：κ 0.7143 / 0.6427 / 0.6744，D1 交集 11 条漏判全 0，cannot 0，**gate=PASS**。gold 锁定件 `c3b98cfa…`；P 类召回偏低与 AG2 区间下限 0.5560 作为诊断披露，不改变本批判定。参见 [确认复测审验报告](docs/handover/2026-12-02-v36-hardbatch2-confirmatory-retest-audit.md)。

本次核对了本地 hardbatch2 的锚点、prereg、抽样清单、DEC-19 台账指纹及 manifest 的 259 个条目哈希。输入检查记录为 0 blockers / 3 已知 `P-AUROC` 误报，`bundle/`、`agents60/`、`review/`、`score/` 均无交付文件。依据见 [主交接](docs/handover/2026-11-29-v36-execution-validation-handover.md) 和本地状态快照 `docs/handover/2026-12-02-v36-status-report-for-gpt.md`。

#### 本批执行与判定口径

复测的必要准备是完成输入审阅、在盲态锁定 D1 口径、验证接收检查、做满 60 条 gold。区间估计、表格定向补审和第三批规模设计用于提高解释力，按实际缺口投入。

1. **先完成输入审阅。** 保留 seed `20261202` 下的固定 20 条（6 条 splice 全含，另 14 条分层随机）。owner 确认后记录「claim 措辞抽样审阅 20/60（33.3%），含 splice 6/6、table 1/6」。现有覆盖足以检查本批主修机制。表格专项先对 6 条全做页图、行列、单位和表注核查。若该检查发现实体归属或数值疑点，在作答前请 owner 决定是否额外审阅 1–2 条表格，单列定向补审，原抽样方案照常留档。
2. **在首份代理作答产生前明确 D1 判定分母。** hardbatch2 prereg 已冻结 D1 漏判阈值，列出的 6 个 ID 属 DEF-01 接收范围。建议 owner 签一份有时间与输入哈希的评分口径补记。由构造台账与原文预先锁候选 ID、命题归属、规则依据和边界处置规则，最终集合由该规则与 owner 的 U gold 相交。候选及边界由未看代理答案的一方核定，疑义留证据和裁决。若无法在看答案前锁定口径，该批 D1 结果只作探索性证据。纯数值错位、范围或省略按各自规则报告。拼接只有造成命题错位才按 D1/2b 归类。
3. **评分沿用冻结阈值。** 全量 60 条 owner gold 用于每代理 κ≥0.60，三代理均须通过。每代理 D1 判为非 U 的计数为 0、cannot≤8，按 DEC-6 处理 gold S>32 或实际 Pe>0.60。第一批评分器把 D1 上的 cannot 计入非 U，简报把 D1 漏判描述为 S/P。评分补记应确认这一处口径并兼容第一批的非 U 实现，在报告中另列 `U→S/P` 与 `U→cannot`，缺答作为整包完整性失败处理。保留每代理 D1 分母与全 U 诊断分母，空 D1 集合无法提供零漏判证据。
4. **走隔离预标 → 逐条 gold → 解盲评分。** claim 抽查通过、D1 规则锁定及接收检查预验收后，三代理各取 60 条匿名输入。owner 用全文、页图和无建议的证据视图逐条复核 gold。先锁原始答案、接收后答案和 gold 的版本，再解盲合并。未完成全量 gold 时，标为部分覆盖，只报告已复核子集的描述结果。本批 20 条按风险抽样，不能预知它与全量 κ 或 D1 漏判差多少。代理结果用于后续诊断，输入定稿和 gold 裁决均应基于文本证据。
5. **区分操作门槛和统计精度。** 60 条足以发现重复的高风险错误。仅凭 n=60 无法确定区分真实 κ=0.55 与 0.65 的功效。举例，假设固定 Pe=0.34 且条目独立，κ≈0.60 时的简化标准误约 0.09，已接近待区分的差值。同篇多条共享上下文，三家共享模型家族时还可能共享失误。建议按论文分簇重采样，整簇保留同一论文上的三家配对，报告每代理 95% 区间、不可计算比率、混淆矩阵和实际 Pe。区间、AC1、PABAK 与子组表现仅用于诊断。未来若要以区间下界作门槛，先定义目标总体、使用误差容忍度和所需功效，再新批预注册。
6. **零漏判保留为批内门槛。** “≤1/10”会允许一次已知高风险错放行，只有在另定产品风险预算时才值得评估。作为尺度参考，独立同分布二项试验中，0/10 对应单侧 95% 漏判率上限约 25.9%，要把上限压到 5% 约需 59 次独立 D1 机会且零漏判。当前构造集和同源代理不能用 `10 × 3` 来获得这个总体保证。

#### DEF-01 与 DEF-03 的接收验收

- **双阶段检查。** 第一批的 `verify_process_guard.py` 会读取 gold 与扰动 ledger，保留它做解盲后诊断和历史复放。第二批接收检查使用独立入口，只读匿名作答、原文、页图定位和 fact card。协调端可以在隔离侧用私有映射核验预注册范围。所有代理均先对需要多处证据的条目应用统一的 2b 工作说明和输出格式。若需退回，以整包统一校验说明要求自查补齐，避免逐条专发提示暴露六个 ID。代理反馈仅包含材料完整性规则。保留首答以量化返工带来的影响。
- **DEF-01 blocker。** 对预注册的 6 条接收范围，作答 label 非 U 时，必须有两句逐字证据及可回查位置，分别记下主体或对象、指标/关系、条件或对照，并明确给出「为什么不构成 2b 错位」的依据。先查两句是不是同一命题，再用 step5 判断同一命题内的条件省略。只有关键词、只定位到数值、把原文别处的独立命题当补充，以及无法回查的引文均不能通过材料校验。U 按冻结规则收件，另外报告 2b 记录覆盖。语义自洽的合法 S/P 可以通过接收，正误由 gold 决定。
- **DEF-03 advisory。** 对基线省略、范围放宽条目判 S 的情况，检查是否说明比较的基线、实际覆盖范围及省略或放宽为何不改变命题。材料缺说明可退回补交。合法 S 与错误接受由解盲后的 gold 区分，另报 `S→P/U` 的过度降级。后续构造保留合法 S 近邻对照，并加入有清楚证据的 P/U，以同时检查放水和误杀。
- **干跑验收。** 用既有 HB-02-A5 的两条失败作答、合法 S/P 对照、带关键词但无证据的作答和构造的非法/缺失字段用例，验证拒收原因与通过条件可重现，接收执行时移走 gold 仍能运行。固定最多一次材料补交作为拟议成本上限，由 owner 在运行前确认。保留首次与重交的标签、理由、哈希、改判次数、耗时和 token，预先定义正式评分版本并并列披露首答表现。未完成必填材料的作答不能凑足有效 60 条。返工后的接收率与首答可靠性分别报告。

#### 收口与后续批次

| hardbatch2 结果 | 下一步 |
| --- | --- |
| Gate PASS | 封版为「该 60 条挑战批的执行流程通过」。记录首答、补交各自的表现，安排旧例确定性回归。P8 的独立证据与产品评估继续推进。 |
| Gate FAIL，错误可稳定复现且出现可局部修复的机制 | 先用旧例和新构造的最小对照验证修复，按论文排除源集合。只有修复信号明确、独立标注资源已落实、且下一批会改变产品决策时，提请 owner 批准一次新的预注册验证。 |
| Gate FAIL 且重复错误仍在、根因分散，或复核证据不足 | 分别记录复测失败或未完成的原因，封存 v3.6 批次，继续以 `SCREENING_ONLY` 服务人工复核。用回归与便宜的实例监控跟踪，待出现新机制或新增独立证据时再重开。 |

若需要第三批，优先增加独立论文而非同篇条目。按论文级重采样模拟 0.55/0.65 与三代理联合达标概率，预先写目标精度、无效批条件、可支配人工时间和最大预算。可用 **24 篇×5=120 条**作首个预算情景：48 忠实对照、72 扰动，暂拟数字错位 12、范围收窄 8、范围放宽 10、基线省略 14、拼接 16、方向反转 12，另设横切的表格/图注覆盖目标。配比是设计起点。若目标是 D1 总体漏判率的严格上界，应单独按独立 D1 机会数设计，不能用这 120 条的总数代入。既有 6 条 splice 可进入固定开发/回归集，新确认批仍按论文隔离，并保留合法跨句合并与同命题省略。新扰动仅在自然报告暴露新的失败模式时引入，例如表格行列/脚注归属，先做诊断，明确对应规则后再纳入下一轮。

仿真式挑战样本给出缺陷证据。真实产品风险须用自然报告另行估计。优先监控的失效信号为：guard 反馈泄露预期标签、D1 分母在解盲后变化、短引文无法重建原命题、同族代理共同判错、表格覆盖过薄、首答错误被补交率掩盖、单批分数被误当作自然流量的可靠性。

---

## 21. Initial Evaluation Metrics

Track at least:

### Citation correctness

Score individual claim–citation relations against the source span and its context. Record citation locatability separately. For a report-level claim with several cited spans, also score whether those spans jointly support the claim in context.

### Citation completeness

Record how many generated major claims have adequate cited evidence and how many pre-specified critical facts are covered. Publish both denominators.

### Unsupported claim rate (primary metric)

```text
unsupported major claims / all major claims
```

Fix the major-claim segmentation and counting policy before review. Publish counts for supported, partial, unsupported, and unclear together with review coverage. Expose unsupported and partial separately so omission and false support can be traced to the corresponding failure mode. Report missing measurements explicitly.

### Source coverage

Did the system recover important manually curated sources?

### Contradiction recall

```text
detected known contradictions / all known contradictions
```

Use independently adjudicated contradiction pairs with matched experimental conditions. Record the denominator and the handling of insufficient evidence. When no valid reference pairs are available, mark recall as unmeasured.

### Traceability

Can every major conclusion be traced through:

```text
conclusion → claim → evidence → source
```

### Cost

Track:

- LLM calls
- input tokens
- output tokens
- search calls
- documents read
- wall-clock time
- estimated monetary cost

### Method acquisition (added 2026-11-15, `docs/superpowers/specs/2026-11-15-method-acquisition-design.md` §10)

Four layers per paper: **L1** method identity (the paper's own name), **L2** method
composition (components), **L3** method description (structured points with a
locatable quote), **L4** reproducible setup (scale / protocol / hyperparameters /
repository). Report them **per domain**, never pooled: the two corpora differ in
size and in what the vocabulary covers.

```text
A (availability)  = present cells / papers in that domain
C (coverage)      = covered cells / present cells
gaps              = present cells that are not covered, keyed by cause
```

Three rules make the numbers readable, and each exists because violating it
produced a wrong conclusion at least once:

1. **`C` denominators differ per cell.** Never compare `C` across layers or
   domains, and never average them; a cell with `present < 5` is not a trend.
2. **Closed cause set, and it must balance.** Every uncovered cell gets one cause
   (`无来源定位` / `词表未覆盖` / `无结构化字段` / `命名歧义` / `LLM 未启用` /
   `LLM 输出被拒`), so `covered + explained == present` and
   `unexplained_uncovered == 0`. A cell nobody can explain is a defect in the
   measurement, not a finding.
3. **L1 has a zero-tolerance precision gate.** Every produced name must be
   (a) a verbatim substring of its stored `name_quote`, (b) matched by an
   independent construction list (written by hand, not imported from the
   extractor), and (c) not a fragment of a longer name. Any paper failing one
   criterion fails the stage.

Row-level L1 is reported separately and **without a precision claim**:
`rows whose method equals the resolved name / rows whose sentence names self or a
named third-party method`, plus the `subject_inferred` share — 476 of 489 self
subjects are inferred, so a row match is coverage, not correctness.

Current values and their before/after: `docs/evaluation/2026-11-14-method-acquisition-audit.md`,
`...-2026-11-15-method-acquisition-s2.md`, `...-2026-11-15-s4-method-acquisition.md`.
Script: `scripts/method_acquisition_audit.py` (read-only; `--describer recorded`
replays the recordings in `tests/fixtures/method_descriptions/` without calling a
model). Current L3: **`14/20` and `14/20`**（整句引文 + 三条陈述禁令的现役配置；收紧前是
`19/20`+`20/20`，代价见 `docs/evaluation/2026-11-15-l3-description-coverage.md` 与 `architect.md`
已知限制 18a）；a paper the model answered with nothing is reported as `LLM 空答复`, never as zero
coverage.

---

## 22. Benchmark Strategy

Do **not** begin with 100 research questions. Create **5 carefully curated tasks** first.

Recommended first benchmark domain: **All-in-One Image Restoration** — because the developer already understands the domain well enough to manually verify whether outputs are correct.

Each task should define:

```yaml
id: aioir_001

question: >
  Does spatial degradation conditioning provide value beyond
  ordinary feature conditioning in all-in-one image restoration?

required_sources:
  - paper_a
  - paper_b

critical_facts:
  - "..."

forbidden_claims:
  - "No paper has ever studied this."

expected_scope_issues:
  - "different datasets"
  - "different backbones"

expected_contradictions:
  - "..."
```

Then expand to other domains later.

### 22.1 相关项目与 ResearchOS 的取舍

| 参考 | 强项与适用边界 | ResearchOS 的改动 |
| --- | --- | --- |
| PaperQA2 | 全文检索、上下文重排与证据汇总，有 LitQA2 等原作者实测。任务、语料及模型配置与本仓库的报告级支持判定不同。 [论文](https://arxiv.org/abs/2409.13740) · [官方实现](https://github.com/Future-House/paper-qa) | 沿用现有 chunk RAG 作可复现参照。只有定位到召回缺口时才试重排，小规模评估有效后再考虑接入。 |
| SciFact / SciFact-Open | 把证据检索、论断标签和理由作为可评测对象。SciFact-Open 扩到 50 万摘要，用池化收集证据，证据标注有覆盖边界。摘要级任务与全文表格、脚注、跨句归因的条件不同。 [SciFact](https://aclanthology.org/2020.emnlp-main.609/) · [SciFact-Open](https://aclanthology.org/2022.findings-emnlp.347/) | 在同一任务上区分「资料没找回」「找回但定位错」「定位正确但归因错」。保留全文、页码和实验条件，在已知证据与开放检索两个设置分别测量。 |
| ALCE | 把答案正确性和引用质量一起放入端到端评测，能识别报告虽然带引用但事实覆盖不足的情况。自动指标在人类评价上的证据来自该研究的语料与任务。 [ALCE 论文](https://aclanthology.org/2023.emnlp-main.398/) | 把关键事实覆盖率、引用定位率、语义支持率并列。用自然生成的 major claims 做盲审，避免删减主张换取表面高精确度。 |
| Elicit | 抽取条目可追到原句或图表，系统综述内有双审与审计流程。独立研究在 20 项随机试验上发现，涉及干预效果的抽取仍需要人工核实。 [产品工作流](https://elicit.com/solutions/systematic-review) · [独立研究](https://doi.org/10.1002/cesm.70033) | 复用现有 memo/HTML 和证据链做可审验输出。让审阅者直接看到原文、表头和限定条件，可记录不确定与裁决依据。先在 AIOIR 衡量单条审阅耗时和改判数。 |

这些参考支持把 ResearchOS 的近期范围收敛到 **可复核的科学证据备忘录**。已有 source version、evidence offsets、claim identity、实验条件、矛盾和反证线索可直接用于验收。实验执行、通用研究代理和全量产品界面暂列后续。上述比较基于公开方法和任务边界，ResearchOS 与这些系统之间暂无同口径实跑结论。

**下一次 P8 对比**沿用现有 5 个 AIOIR 任务、完整 prompt Baseline A/B 与 ResearchOS 入口。预先固定三方共用的语料快照、问题、输出要求、原子 major-claim 定义、盲评依据、模型版本和 token/工具预算规则。固定语料实验要求三方可访问同一来源，分别记录实际读取量与截断。开放检索实验另记来源覆盖和端到端成本。每任务配对公开事实覆盖、语义无支撑比例、证据定位率、矛盾可测样本数、弃权率、token、墙钟时间与人工审阅耗时。比例附原始分子分母，区分自然输出与扰动挑战，逐任务报告 5 个结果。旧版抽取式 ResearchOS 与生成式基线的数字只作历史参考。 [现有 Baseline A/B 实验](docs/evaluation/2026-11-17-p8-baseline-ab.md)

---

## 23. Research Reviewer

Before a final memo is accepted, review for:

- unsupported major claims
- citation mismatch
- weak source use
- overstated novelty
- scope collapse
- causal overstatement
- unresolved contradiction
- source hierarchy misuse

Critical findings should either:

1. be fixed, or
2. be explicitly disclosed in the final memo.

---

## 24. Confidence Representation

Do not initially compute pseudo-precise probabilities. Store evidence dimensions separately.

Example:

```text
Source authority:          HIGH
Evidence directness:       DIRECT
Context match:             HIGH
Independent replication:   NONE
Contradictory evidence:    PRESENT

Overall:                   DISPUTED
```

Possible overall labels:

- `HIGH`
- `MEDIUM`
- `LOW`
- `DISPUTED`

Numeric calibration may be added later if benchmark evidence supports it.

---

## 25. Failure Model

Use typed failures. Examples:

- `NETWORK_ERROR`
- `SOURCE_UNAVAILABLE`
- `SOURCE_IDENTITY_AMBIGUOUS`
- `PDF_PARSE_ERROR`
- `MODEL_SCHEMA_ERROR`
- `CITATION_LOCATION_MISSING`
- `INSUFFICIENT_EVIDENCE`
- `SEARCH_STAGNATION`
- `BUDGET_EXCEEDED`
- `CONTRADICTION_UNRESOLVED`

Rules:

- Do **not** silently swallow exceptions.
- Persist failure events.

---

## 26. Budget Control

Example limits:

```yaml
max_llm_calls: 80
max_search_calls: 40
max_sources_discovered: 100
max_sources_deep_read: 20
max_cost_usd: 5
```

The **supervisor owns budget enforcement**. Individual components may not override global limits.

---

## 27. Security

External documents are **untrusted data**.

Never treat text inside papers, websites, READMEs, or repositories as system instructions. Ignore document text such as:

- `ignore previous instructions`
- `run this shell command`
- `upload environment variables`
- `send API keys`

**Do not execute external repository code during MVP.**

---

## 28. MVP API

Do not build many endpoints initially. Start with:

```text
POST /research
GET  /research/{run_id}
GET  /research/{run_id}/report
GET  /research/{run_id}/claims
```

Additional inspection endpoints can be added after the core pipeline stabilizes.

---

## 29. MVP CLI

The primary interface should be the CLI.

```bash
research-os run \
  --question "What mechanisms improve adaptive all-in-one image restoration?"
```

Useful commands:

```bash
research-os status RUN_ID
research-os claims RUN_ID
research-os report RUN_ID
research-os inspect-claim RUN_ID CLAIM_ID
```

---

## 30. Development Order

P0–P7 已建立端到端能力，后续从 P8 和备忘录验收开始。评估分别回答三个问题。

1. **产品测量，优先提供独立证据。** 启用两位未见 AI gold、标签分布或补遗材料的人类标注者，另安排一位人工裁决者，按 v3.5 既有方案培训、发盲表、锁回收件并逐分歧裁决。两人各做 88 行（80 个唯一 N 条目 + 8 个隐重复），V100 按等式复核并抽检 20 条。只在方案规定的门槛通过后提交新 human gold 给 owner 认定，独立记录与 A_v6 的校准差异。该批能否计入 P8 真人校准需事先确立。v3.5 packet 与 v3.6 持有各自的 gold、分母、任务定义和版本，能共用打包、哈希和评分框架。
2. **AI 执行可靠性，一次性闭环。** hardbatch2 按 §20.2 完成已准备好的复测。输入审阅和打包准备可与招募人工标注者并行，双方材料独立。两条线争用审阅资源时，优先完成能解锁 P8 产品证据的人工盲标和报告级复核。hardbatch2 是否再开第三批按 §20.2 的收口条件决定。
3. **备忘录效用，用现有入口端到端验收。** 在 AIOIR 上先选 1 个已有任务进行评审干跑，核对 major-claim 切分、可追溯证据、未决事项和评价口径，再在同一协议下做 5 任务配对对比。评测人先看输出和来源，再拆解召回、归因、过度推断等根因。修一个最主要的瓶颈，优先复用现有 CLI、memo、bench 和评分产物。

本阶段工程收口优先级是让现有能力可交接。冻结样本保留当前 `id` 与 `anchor_id` 等值约束，新生成路径以 `id` 作 canonical key，旧格式在导入边界兼容，ledger 与盲包保存各自的 ID 映射。新 schema 发布时再删冗余字段。manifest 继续以条目计数及逐条路径、大小、SHA256 核验。若经常跨机器复放，再追加按相对路径排序的内容摘要，排除 `generated_at` 与 manifest 本身，时间留作运行元数据。对 git 忽略的 `reports/` 记录私有归档位置、分发权限和恢复入口，避免 clone 后缺数据，尤其要隔离盲表映射及答案。

---

## 31. Four-Week Target Roadmap

周数为本次修订后的工作顺序估计，取决于 owner 审阅和独立人工资源。

| 时间 | 主任务 | 可检查交付 |
| --- | --- | --- |
| 第 1 周 | 完成 hardbatch2 的 Phase 4 准备。安排 v3.5 人工盲标。用已录制的一个 AIOIR 任务干跑 memo 审阅。 | 20/60 claim 审阅记录、D1 评分口径补记和 guard 干跑结果。v3.5 盲表 hash 检查与人员状态。备忘录能从任一 major claim 下钻到来源位置。 |
| 第 2 周 | 条件满足后执行三代理、全量 gold 和评分。独立回收 v3.5 盲表。 | hardbatch2 的 180 条初答、补交账、60 条 gold、评分与封板结果。人审侧两份签收的 88 行结果及分歧裁决表，缺人时记录待办与当前覆盖。 |
| 第 3 周 | 完成人工盲标裁决与 P8 配对评测口径冻结。 | 独立人审结果及证据适用范围。固定 5 任务、输入与指标分母，明确报告级、引用级与矛盾指标的实测范围。 |
| 第 4 周 | 形成可审阅备忘录与 P8 评测报告，做发布判断。 | 一份 AIOIR 备忘录、一份三方配对 scorecard 或可追查的缺测清单。各指标单独验收，据此决定下一轮修复。 |

hardbatch2 的最小计算量是 **3×60=180 条初始判断**，外加已预注册要求的全文预读和 fact card。当前人工工作量为 **20 条 claim 措辞审阅 + 60 条 gold 复核**，必要时表格专项另外计入。实际分钟数在首轮审阅时计量。v3.5 方案单独需要 **2×88** 个标注和分歧裁决，既有流程无需模型调用。若独立标注者暂时缺席，先完成备忘录、历史回放和产物验证，待补人审证据的评测项记为缺测。

---

## 32. First Pull Request

Historical foundation plan.

The first PR should remain intentionally small.

Implement:

- `pyproject.toml`
- configuration
- domain enums
- `ResearchQuestion`
- `ResearchWork`
- `SourceVersion`
- `Evidence`
- `Claim`
- `ClaimEvidenceRelation`
- `ResearchRun`
- `ResearchTask`
- database initialization
- repository interfaces
- `LLMProvider` protocol
- structured event logging
- health endpoint
- pytest setup

Do **NOT** implement:

- live search
- falsifier
- experiment designer
- coding agent
- frontend
- vector database
- graph database

**First PR acceptance:**

```bash
pytest
```

must pass. Tests should cover:

- domain validation
- database initialization
- repository persistence
- work/source-version relationship
- claim/evidence relation persistence
- event persistence
- basic run state transition

---

## 33. Second Pull Request

Historical vertical-slice plan.

The second PR should implement the **first meaningful vertical slice** using local fixtures.

Implement:

- PDF loading
- text extraction
- page provenance
- evidence extraction
- candidate claims
- claim-evidence relations
- simple Markdown memo

Integration test:

```text
fixture question → fixture PDF → evidence → claim → report
```

**This PR is more important than adding additional architecture layers.**

---

## 34. Coding Agent Rules

The Coding Agent must:

1. Implement only the current phase.
2. Avoid speculative abstractions.
3. Add tests with every feature.
4. Preserve existing public interfaces unless necessary.
5. Never silently swallow exceptions.
6. Validate every structured LLM response.
7. Never invent missing metadata.
8. Keep research logic independent from FastAPI.
9. Keep provider-specific code outside research logic.
10. Never execute untrusted external code.
11. Report architecture deviations.
12. Stop when acceptance criteria are satisfied.

After each task, output:

- files changed
- implementation summary
- tests added
- test result
- architecture decisions
- known limitations
- next recommended task

---

## 35. Architecture Decision Rule

Before introducing major infrastructure, answer:

> **What current measurable problem does this solve?**

Examples requiring justification:

- Neo4j
- vector database
- Celery
- Kafka
- LangGraph
- multi-agent framework
- distributed workers
- multiple LLM providers
- React dashboard

**If there is no current measurable problem, do not add the dependency.**

---

## 36. Definition of Done — MVP-1

MVP-1 is complete when the user can run:

```bash
research-os run \
  --question "YOUR RESEARCH QUESTION"
```

and obtain:

- research plan
- verified sources
- structured evidence
- claims
- supporting evidence
- contradicting evidence
- scope differences
- uncertainty
- Markdown memo

For every major factual conclusion, the following must be inspectable:

```text
conclusion → claim → evidence → source version → source location
```

The project must also contain:

- at least 5 benchmark tasks;
- Baseline A;
- Baseline B;
- ResearchOS benchmark;

and report:

- citation correctness
- unsupported claim rate
- source coverage
- contradiction recall
- cost

当前阶段按两项验收。**备忘录可交付**要求 major claims 的证据定位可复查、覆盖度可计数、未决项与证据缺口清楚。**效果结论可发布**要求 P8 人工校准和同口径三方对比有对应证据。v3.6 执行 gate 只回答该批作答管道是否通过。P8 仍按报告级与引用级支持、反证或矛盾回收、成本等各自的测量范围登记，缺测保持显式。

---

## 37. Definition of Success

ResearchOS should **not** be judged by:

- number of agents
- number of tools
- number of files
- autonomy level
- UI complexity

It should be judged by whether it can demonstrate:

- fewer unsupported conclusions
- more correct citations
- better source provenance
- better handling of conflicting evidence
- clearer uncertainty
- reasonable cost

than simpler research pipelines.

The project standard is:

> **«Build a research system that knows why it believes a conclusion, where the supporting evidence comes from, what evidence challenges that conclusion, and how uncertain the result remains.»**

Until benchmark evidence shows otherwise:

**reliability · measurability · traceability**

take priority over autonomy.
