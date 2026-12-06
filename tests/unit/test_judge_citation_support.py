"""Red tests for P1: citation-support judge packet builder (test-first round).

The frozen contract lives in ``scripts/judge_citation_support.py``, which does not
exist yet, so every test here fails on import/assertion against the current
tree. The script itself must never call an external API: it only turns the
frozen round-3 bench database into judge packets, a deterministic judging
split, error-evidence contrast pairs, and an aggregation report.

Caliber lock (revised): the round-3 bench holds 1,004 claims = 921 SUPPORTED +
83 UNSUPPORTED. ``citation_support`` is claim-level with denominator **921**;
the 1,007 SUPPORTS relations feed only the ``citation_locatability`` subtable
and never enter ``score()``'s n. Judging split is 200 double + 721 single.

Only ``tests/`` is touched in this round; ``src/`` and ``scripts/`` stay
as-is. The bench database is opened read-only everywhere in this file.
"""

from __future__ import annotations

import hashlib
import json
import math
import sqlite3
from pathlib import Path

import pytest
from conftest import require_artifacts  # noqa: E402

REPO_ROOT = Path(__file__).resolve().parents[2]
DB_PATH = REPO_ROOT / "reports" / "bench-p8-round3" / "final2-a" / "bench.db"
SCRIPT_PATH = REPO_ROOT / "scripts" / "judge_citation_support.py"

ANNOTATOR_IDENTITY = "model-annotated, annotator model identity unavailable"
DEFAULT_JUDGE_MODEL = "deepseek-flash"

requires_db = pytest.mark.skipif(
    not DB_PATH.exists(), reason=f"gitignored artifact missing: {DB_PATH}"
)

SUPPORTED_CLAIM_COUNT = 921
UNSUPPORTED_CLAIM_COUNT = 83
RELATION_ROW_COUNT = 1007
DOUBLE_JUDGED = 200
SINGLE_JUDGED = SUPPORTED_CLAIM_COUNT - DOUBLE_JUDGED  # 721

REQUIRED_CLAIM_FIELDS = {
    "run_id",
    "task_id",
    "claim_id",
    "claim_text",
    "evidence_id",
    "evidence_text",
    "source_title",
    "section",
    "char_start",
    "char_end",
    "source_local_path",
    "source_excerpt",
}

LABELS = ("supported", "partial", "unsupported", "unclear")


def _read_only_connection() -> sqlite3.Connection:
    return sqlite3.connect(
        f"file:{DB_PATH.resolve().as_posix()}?mode=ro",
        uri=True,
        check_same_thread=False,
    )


def _build_claim_task_map() -> dict[str, str]:
    """claim_id -> BUILD_CLAIM task id, straight from the frozen database."""
    con = _read_only_connection()
    try:
        rows = con.execute(
            "SELECT id, output_ids FROM tasks WHERE task_type = 'BUILD_CLAIM'"
        ).fetchall()
    finally:
        con.close()
    mapping: dict[str, str] = {}
    for task_id, output_ids in rows:
        for claim_id in json.loads(output_ids or "[]"):
            mapping[claim_id] = task_id
    return mapping


def _claim_ids_by_status(status: str) -> set[str]:
    con = _read_only_connection()
    try:
        return {
            row[0]
            for row in con.execute(
                "SELECT id FROM claims WHERE status = ?", (status,)
            ).fetchall()
        }
    finally:
        con.close()


# --------------------------------------------------------------------------- #
# 1. collect_claims: 921 SUPPORTED rows, full chunk excerpt, stable sort;
#    collect_relations: 1,007-row locatability subtable
# --------------------------------------------------------------------------- #


def test_collect_claims_returns_921_supported_rows_with_full_chunk_and_sorted() -> None:
    require_artifacts(DB_PATH)
    from scripts.judge_citation_support import collect_claims, collect_relations

    claims = collect_claims(DB_PATH)

    supported_ids = _claim_ids_by_status("SUPPORTED")
    unsupported_ids = _claim_ids_by_status("UNSUPPORTED")
    assert len(supported_ids) == SUPPORTED_CLAIM_COUNT
    assert len(unsupported_ids) == UNSUPPORTED_CLAIM_COUNT

    assert len(claims) == SUPPORTED_CLAIM_COUNT

    task_map = _build_claim_task_map()
    packet_ids: set[str] = set()
    for claim in claims:
        missing = REQUIRED_CLAIM_FIELDS - set(claim)
        assert not missing, f"{claim.get('claim_id')}: missing {missing}"
        # Every packet row is a SUPPORTED claim; UNSUPPORTED claims must not
        # enter the judge packet.
        assert claim["status"] == "SUPPORTED", claim["claim_id"]
        assert claim["claim_id"] in supported_ids
        assert claim["claim_id"] not in unsupported_ids
        assert claim["run_id"]
        assert claim["task_id"] == task_map[claim["claim_id"]]
        assert claim["claim_text"]
        packet_ids.add(claim["claim_id"])

    # Packet set equals the SUPPORTED set exactly: no loss, no leak.
    assert packet_ids == supported_ids
    assert packet_ids.isdisjoint(unsupported_ids)

    keys = [(c["run_id"], c["claim_id"]) for c in claims]
    assert keys == sorted(keys), "claims must be sorted by (run_id, claim_id)"

    # All 921 rows are grounded: source_excerpt is the complete chunk, not a
    # truncated window around the evidence span; the evidence text is embedded.
    for claim in claims:
        excerpt = claim["source_excerpt"]
        assert excerpt, claim["claim_id"]
        assert len(excerpt) >= len(claim["evidence_text"]), claim["claim_id"]
        assert claim["evidence_text"] in excerpt, claim["claim_id"]

    # Locatability subtable: 1,007 SUPPORTS rows, 1,007 distinct evidence ids.
    # It is a side table for citation_locatability only; its 1,007 relations
    # must not widen the claim-level denominator used by score().
    relations = collect_relations(DB_PATH)
    assert len(relations) == RELATION_ROW_COUNT
    assert all(r["relation"] == "SUPPORTS" for r in relations)
    assert len({r["evidence_id"] for r in relations}) == RELATION_ROW_COUNT
    assert {r["claim_id"] for r in relations} <= supported_ids


# --------------------------------------------------------------------------- #
# 2. main_evidence: smallest evidence id per claim, stable across calls
# --------------------------------------------------------------------------- #


@requires_db
def test_main_evidence_picks_smallest_evidence_id_and_is_stable() -> None:
    from scripts.judge_citation_support import collect_claims, main_evidence

    claims = collect_claims(DB_PATH)
    by_id = {c["claim_id"]: c for c in claims}

    con = _read_only_connection()
    try:
        multi = con.execute(
            """
            SELECT claim_id, evidence_id
            FROM claim_evidence_relations
            WHERE claim_id = (
                SELECT claim_id FROM claim_evidence_relations
                GROUP BY claim_id HAVING COUNT(*) > 1
                ORDER BY COUNT(*) DESC LIMIT 1
            )
            """
        ).fetchall()
    finally:
        con.close()

    assert multi, "the frozen bench has a claim with several SUPPORTS evidence"
    claim_id, _ = multi[0]
    expected = min(evidence_id for _, evidence_id in multi)

    claim = by_id[claim_id]
    first = main_evidence(claim)
    second = main_evidence(claim)

    assert isinstance(first, str)
    assert first == expected, "main evidence must be the smallest evidence id"
    assert second == first, "main_evidence must be deterministic per claim"


# --------------------------------------------------------------------------- #
# 3. build_batches: batch_001.json..., <=100 each, 921 no loss, deterministic
# --------------------------------------------------------------------------- #


@requires_db
def test_build_batches_writes_deterministic_batches_with_no_loss(
    tmp_path: Path,
) -> None:
    from scripts.judge_citation_support import build_batches

    out_first = tmp_path / "batches_first"
    out_second = tmp_path / "batches_second"

    files_first = build_batches(DB_PATH, out_first, batch_size=100)
    files_second = build_batches(DB_PATH, out_second, batch_size=100)

    assert files_first, "no batch files were written"
    assert [p.name for p in files_first] == [
        f"batch_{i:03d}.json" for i in range(1, len(files_first) + 1)
    ]

    supported_ids = _claim_ids_by_status("SUPPORTED")
    unsupported_ids = _claim_ids_by_status("UNSUPPORTED")
    all_claim_ids: list[str] = []
    packets = []
    for path in files_first:
        packet = json.loads(path.read_text(encoding="utf-8"))
        packets.append(packet)
        items = packet["claims"]
        assert len(items) <= 100, path.name
        for item in items:
            assert item["claim_id"] in supported_ids
            assert item["claim_id"] not in unsupported_ids
        all_claim_ids.extend(item["claim_id"] for item in items)

    assert len(all_claim_ids) == SUPPORTED_CLAIM_COUNT
    assert len(set(all_claim_ids)) == SUPPORTED_CLAIM_COUNT
    assert set(all_claim_ids) == supported_ids

    # Determinism: two back-to-back runs produce byte-identical packets.
    assert sorted(p.name for p in files_first) == sorted(
        p.name for p in files_second
    )
    for name in {p.name for p in files_first}:
        digest_first = hashlib.sha256(
            (out_first / name).read_bytes()
        ).hexdigest()
        digest_second = hashlib.sha256(
            (out_second / name).read_bytes()
        ).hexdigest()
        assert digest_first == digest_second, f"batch {name} is not deterministic"

    # Packet header: annotator identity and the default model label field.
    for packet in packets:
        assert packet["annotator"] == ANNOTATOR_IDENTITY
        assert packet["judge_model"] == DEFAULT_JUDGE_MODEL


# --------------------------------------------------------------------------- #
# 4. split_judging: 200 double / 721 single, disjoint, union = 921
# --------------------------------------------------------------------------- #


@requires_db
def test_split_judging_partitions_into_200_double_and_721_single() -> None:
    from scripts.judge_citation_support import collect_claims, split_judging

    claims = collect_claims(DB_PATH)

    double, single = split_judging(claims, double_n=DOUBLE_JUDGED)

    assert len(double) == DOUBLE_JUDGED
    assert len(single) == SINGLE_JUDGED

    double_ids = {c["claim_id"] for c in double}
    single_ids = {c["claim_id"] for c in single}
    assert double_ids.isdisjoint(single_ids)
    assert double_ids | single_ids == {c["claim_id"] for c in claims}
    assert len(double_ids | single_ids) == SUPPORTED_CLAIM_COUNT

    # Deterministic membership and order.
    double_again, single_again = split_judging(claims, double_n=DOUBLE_JUDGED)
    assert [c["claim_id"] for c in double] == [
        c["claim_id"] for c in double_again
    ]
    assert [c["claim_id"] for c in single] == [
        c["claim_id"] for c in single_again
    ]


# --------------------------------------------------------------------------- #
# 5. build_contrast_pairs: 50 pairs, wrong evidence from another source
# --------------------------------------------------------------------------- #


@requires_db
def test_contrast_pairs_pair_wrong_evidence_from_another_source(
    tmp_path: Path,
) -> None:
    from scripts.judge_citation_support import build_contrast_pairs

    out_first = tmp_path / "pairs_first"
    out_second = tmp_path / "pairs_second"

    pairs_first = build_contrast_pairs(DB_PATH, out_first, n=50)
    pairs_second = build_contrast_pairs(DB_PATH, out_second, n=50)

    assert len(pairs_first) == 50
    assert list(out_first.glob("*.json")), "contrast pairs must be persisted"

    for pair in pairs_first:
        assert pair["expected"] == "unsupported"
        claimed = pair["claimed_evidence"]
        wrong = pair["wrong_evidence"]
        assert claimed["evidence_id"]
        assert wrong["evidence_id"]
        assert wrong["evidence_id"] != claimed["evidence_id"]
        # Same task, but a different source (source key / title / local path).
        assert wrong["task_id"] == claimed["task_id"]
        assert (
            wrong["source_local_path"] != claimed["source_local_path"]
            or wrong["source_title"] != claimed["source_title"]
        )

    # Determinism: the same pairs in the same order on a second run.
    serialized_first = [json.dumps(p, sort_keys=True) for p in pairs_first]
    serialized_second = [json.dumps(p, sort_keys=True) for p in pairs_second]
    assert serialized_first == serialized_second


# --------------------------------------------------------------------------- #
# 6. score: strict/lenient over the 921 denominator, Wilson 95% CI, 4-class
#    kappa, strata, prevalence warning below 200; relations do not inflate n
# --------------------------------------------------------------------------- #


@requires_db
def test_score_reports_strict_lenient_wilson_kappa_strata_and_warning() -> None:
    from scripts.judge_citation_support import collect_claims, score

    # Small synthetic scenario: formula checks plus the n<200 prevalence note.
    # c1: double, agree; c2: double, disagree -> A's label kept, divergence
    # recorded; c3/c4: single, only the unique label applies.
    labels = [
        {"claim_id": "c1", "task_id": "t1", "run_id": "r1", "judging": "double"},
        {"claim_id": "c2", "task_id": "t1", "run_id": "r1", "judging": "double"},
        {"claim_id": "c3", "task_id": "t2", "run_id": "r2", "judging": "single"},
        {"claim_id": "c4", "task_id": "t2", "run_id": "r2", "judging": "single"},
    ]
    judge_a = {
        "c1": "supported",
        "c2": "supported",
        "c3": "unsupported",
        "c4": "partial",
    }
    judge_b = {"c1": "supported", "c2": "partial"}

    report = score(judge_a, judge_b, labels)

    n = len(labels)
    assert report["n"] == n
    assert report["strict"] == pytest.approx(2 / n)
    assert report["lenient"] == pytest.approx(3 / n)

    # Wilson 95% CI with z = 1.96 around the strict proportion.
    p = report["strict"]
    z = 1.96
    denom = 1 + z * z / n
    center = (p + z * z / (2 * n)) / denom
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / denom
    wilson = report["wilson_ci"]
    assert wilson["low"] == pytest.approx(center - half)
    assert wilson["high"] == pytest.approx(center + half)

    assert -1.0 <= report["kappa"] <= 1.0
    assert report["per_task"], "per-task decomposition is required"
    assert report["per_run"], "per-run decomposition is required"

    # n < 200: the prevalence warning must be present in the note.
    assert "prevalence" in report["note"].lower()

    rows = {row["claim_id"]: row for row in report["rows"]}
    # Double disagreement: A's label wins, the divergence is recorded.
    assert rows["c2"]["label"] == "supported"
    assert rows["c2"]["agree"] is False
    # Single-judged rows carry the unique label directly.
    assert rows["c3"]["label"] == "unsupported"
    assert rows["c4"]["label"] == "partial"

    # Perfect agreement on a double pair yields kappa = 1.0.
    perfect = score(
        {"x": "supported"},
        {"x": "supported"},
        [{"claim_id": "x", "task_id": "t", "run_id": "r", "judging": "double"}],
    )
    assert perfect["kappa"] == 1.0
    assert "prevalence" in perfect["note"].lower()

    # Full claim-level denominator: 921 claims (200 double + 721 single).
    # The 1,007 relation rows must not inflate score()'s n.
    claims = collect_claims(DB_PATH)
    full_labels = [
        {
            "claim_id": c["claim_id"],
            "task_id": c["task_id"],
            "run_id": c["run_id"],
            "judging": "double" if index < DOUBLE_JUDGED else "single",
        }
        for index, c in enumerate(claims)
    ]
    judge_a_full = {c["claim_id"]: "supported" for c in claims}
    judge_b_full = {
        c["claim_id"]: "supported" for c in claims[:DOUBLE_JUDGED]
    }
    # One partial among the singles to expose the denominator explicitly.
    judge_a_full[claims[-1]["claim_id"]] = "partial"

    full_report = score(judge_a_full, judge_b_full, full_labels)
    assert full_report["n"] == SUPPORTED_CLAIM_COUNT
    assert full_report["n"] != RELATION_ROW_COUNT
    assert full_report["strict"] == pytest.approx(
        (SUPPORTED_CLAIM_COUNT - 1) / SUPPORTED_CLAIM_COUNT
    )
    assert full_report["lenient"] == pytest.approx(1.0)


# --------------------------------------------------------------------------- #
# 7. No external calls; annotator identity locked, no "human" anywhere
# --------------------------------------------------------------------------- #


def test_script_has_no_network_calls_and_declares_model_annotator() -> None:
    assert SCRIPT_PATH.exists(), "scripts/judge_citation_support.py must exist"
    source = SCRIPT_PATH.read_text(encoding="utf-8")
    lowered = source.lower()

    for forbidden in ("openai", "requests", "httpx", "api_key", "sk-"):
        assert forbidden not in lowered, f"forbidden token {forbidden!r} in script"

    # No key read from the environment; the script must be pure local I/O.
    assert "os.environ" not in lowered
    assert "os.getenv" not in lowered

    # The frozen bench database is opened read-only.
    assert "mode=ro" in source

    # Identity lock: model-annotated only; the word "human" must not appear.
    assert ANNOTATOR_IDENTITY in source
    assert "human" not in lowered
    assert DEFAULT_JUDGE_MODEL in source
