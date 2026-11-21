"""P3c T7: judge-A prompt profiles (baseline / strict-a), output routing and
raw-record contract for ``scripts/run_citation_judge_api.py``.

Offline only: every model call goes through a stubbed ``httpx.Client`` (or a
replaced ``_call_model``); no request leaves the machine and no API key is
read from the environment or a key file.  Frozen evaluation packets under
``docs/`` are never touched: all fixtures are built under ``tmp_path``.

Contract under test (parallel implementation lands in the script):
- ``PROMPT_PROFILES["baseline"]`` is byte-identical to the legacy
  ``SYSTEM_PROMPT``; the default payload path resolves to baseline.
- ``PROMPT_PROFILES["strict-a"]`` (a.k.a. ``STRICT_A_PROMPT``) carries the
  four-element entity/quantity/qualifier/comparison checklist, the
  "compare before labelling" rule, the verbatim-is-not-supported rule, the
  excerpt/footnote check, and the worked partial / unsupported examples.
- Default label file: baseline -> ``judge_A_labels.json``;
  strict-a -> ``judge_A_labels.strict.json``.
- ``--labels-out`` overrides the destination; a missing parent is auto-created
  (same behavior as ``--raw-out``).
- The response parser stays strict: missing id, duplicate id, invalid label,
  non-JSON all raise ``RuntimeError`` and write no label file.
- ``--raw-out`` appends one JSON record per successful group; the record must
  carry the declared keys and must never embed a credential.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

import pytest

IDS = ["c1", "c2", "c3"]
STUB_KEY = "stub-key-SECRET"

# Frozen strict-a lock: 5,698 chars, pinned sha256 (verbatim, must not drift).
STRICT_A_LEN = 5698
STRICT_A_SHA256 = "ef61880c42ce3a69ea954701bbf8b85ef962aaed934bca65c2d73ee6db2b4dc2"
# Holdout drops Example 1 (826) + Example 2 (893) = 1,719 chars; keeps the
# shared body (3,014) + "## Examples\n\n" header (13) + Example 3 (952) = 3,979.
HOLDOUT_LEN = 3979
HOLDOUT_REMOVED_CHARS = 1719
BODY_PREFIX_LEN = 3014
EXAMPLES_HEADER = "## Examples\n\n"

# V2: body = strict-a body + qualifier-scope amendment; the same three worked
# examples attach to the full V2, and the holdout again drops Ex1 + Ex2.
V2_LEN = 7509
V2_HOLDOUT_LEN = 5790
V2_REMOVED_CHARS = 1719
V2_BODY_EXTRA_CHARS = 1811

# Amendment rule strings that must survive verbatim in the V2 prompts.
V2_RULE_TEXTS = (
    "Neighbouring sentences belong to the evidence",
    "Normalise typography before any absence check",
    "Background: ",
    "Load-bearing: ",
    "would a reader who saw only the claim draw a stronger or different conclusion",
    "qualifier = dropped by the claim",
)

# Pre-V2 rules that must not regress in V2.
V2_GUARD_TEXTS = (
    "footnote invalidating the cited numbers",
    "NOT automatically supported",
    "## Three labels",
    "## Four elements to compare",
)

# V3: V2 verbatim + a trade-off / qualifier amendment appended after the full
# V2 prompt. The V2 body and examples are untouched; the only delta is the
# amendment string.
V3_LEN = 9879
V3_AMENDMENT_LEN = 2368
V3_SHA256 = (
    "cbbd1565023f0c695206833c013c9d57821168b48c94692d060f42d9f8df8b72"
)

# V3 amendment rule strings that must survive verbatim.
V3_RULE_TEXTS = (
    "Trade-off or cost frame",
    "Load-bearing operating condition",
    "Do not over-flag missing settings",
    "Would a reader who saw only the claim draw a stronger or different conclusion",
    "Repeated or contained sentence",
    "overrides the V2 near-verbatim auto-downgrade",
    "A rephrase that keeps the evidence's framing",
    "dropping that framing is decided by the trade-off rule above",
    "An anaphoric reference to the framing",
    "the trade-off rule above decides",
    "Footnote exception stands",
    "qualifier = dropped by the claim",
)

# Claim ids / id fragments and distinctive dev-packet tokens that must never
# appear in the V3 amendment (and must not be newly introduced into V3 vs V2).
V3_LEAK_ID_LITERALS = (
    "003:04",
    "001:03",
    "002:11",
    "004:03",
    "005:01",
    "003:10",
    "aioir",
)
V3_LEAK_TOKENS = (
    "0.22",
    "0.36",
    "1.01",
    "MoCE-IR",
    "1.13",
    "WeatherDiff",
    "256",
    "41-42",
    "AnyIR",
    "σ",
)

# Already present in the frozen V2 Example 1; forbidden only inside the new
# amendment portion, not in V3 as a whole.
V3_AMENDMENT_ONLY_TOKENS = ("24.75", "at the cost of")

# Smoke-set claim ids whose frozen claim/evidence text must not leak into V3.
V3_SMOKE_IDS = (
    "x2:report:aioir_003:04",
    "exp:offline:aioir_001:03",
    "exp:ledger:aioir_002:11",
    "x2:report:aioir_004:03",
    "exp:ledger:aioir_004:03",
    "x2:report:aioir_005:01",
    "exp:ledger:aioir_003:10",
    "x2:report:aioir_002:02",
    "x2:report:aioir_002:04",
    "x2:report:aioir_004:08",
)

# Few-shot leaks that must be absent from every holdout profile.
HOLDOUT_LEAK_TEXTS = (
    "24.75",
    "DeepUPE5",
    "Slightly degraded performance accompanies the approach",
    "MIRNet outperforms KinD by 3.27 dB",
    "However, this comes at the cost",
    "Notably, when compared",
)

# Ex1 / Ex2 strings that the full V2 (and strict-a) must still carry.
FULL_PARTIAL_EXAMPLE_TEXTS = (
    "24.75",
    "reducing the number of diffusion steps",
    "DeepUPE5",
    "[100] are incorrect",
)

# Frozen baseline lock: the legacy judge prompt must not drift.
BASELINE_LEN = 1329
BASELINE_SHA256 = (
    "665d5a9e3823b48f87eaf7f72b16bf972f8ef3bcb42707b0b08f6dac44066047"
)

# B strict-footnote profile: baseline body + footnote amendment before the
# JSON output block. 2,260 chars; pinned sha256 (verbatim).
B_FOOTNOTE_LEN = 2260
B_FOOTNOTE_SHA256 = (
    "afa9e49df01668d2d2f2be8f25b1ca08cad4002a8be98999df27f2e27d474581"
)
B_OUTPUT_MARKER = "Return JSON only, with this shape:"

# Footnote amendment rules that must survive verbatim in the B profile.
B_RULE_TEXTS = (
    "footnote",
    "incorrect, erroneous, retracted, superseded or otherwise invalid",
    "return `partial`",
    "If no footnote, correction or caveat follows the cited sentence, label exactly as before",
    "A note that only explains a definition",
)

# The 004:03 partial answer must not be pre-loaded into the B prompt.
B_LEAK_TEXTS = (
    "MIRNet",
    "KinD",
    "Kind",
    "DeepUPE5",
    "3.27",
    "0.69",
    "Adobe-Fivek",
    "LoL",
    "[100]",
    "[124]",
)

# V2-specific strings must not be cloned into the B footnote profile.
B_V2_CLONE_TEXTS = (
    "Neighbouring sentences belong to the evidence",
    "Background: ",
    "Load-bearing: ",
    "Separate background setting from a load-bearing operating point",
    "## Four elements to compare",
)

# Baseline B lenient body that the amendment must preserve.
B_KEEP_TEXTS = (
    "supported: the evidence directly entails",
    "partial:",
    "unsupported:",
    "unclear:",
    'not automatically "supported"',
)

RAW_REQUIRED_KEYS = {
    "judge",
    "profile",
    "group",
    "n",
    "claim_ids",
    "model",
    "temperature",
    "prompt_sha256",
    "response_content",
    "usage",
}


# --------------------------------------------------------------------------- #
# fixtures / stubs
# --------------------------------------------------------------------------- #


def _write_packet_dir(root: Path, claim_ids: list[str]) -> Path:
    packet_dir = root / "packets"
    packet_dir.mkdir(parents=True, exist_ok=True)
    claims = [
        {
            "claim_id": cid,
            "task_id": "t1",
            "run_id": "r1",
            "claim_text": f"Claim statement about {cid}.",
            "evidence_text": f"Evidence sentence supporting {cid}.",
            "source_title": "Source Title",
            "section": "Section 2",
            "source_excerpt": f"Full source chunk containing the evidence for {cid}.",
        }
        for cid in claim_ids
    ]
    (packet_dir / "judge_A.json").write_text(
        json.dumps({"claims": claims}, ensure_ascii=False), encoding="utf-8"
    )
    (packet_dir / "judge_split.json").write_text(
        json.dumps({"double": [], "single": claim_ids}), encoding="utf-8"
    )
    (packet_dir / "contrast_pairs.json").write_text(
        json.dumps({"pairs": []}), encoding="utf-8"
    )
    return packet_dir


def _valid_content(ids: list[str], label: str = "supported") -> str:
    return json.dumps(
        {
            "labels": [
                {"claim_id": cid, "label": label, "reason": "stub reason"}
                for cid in ids
            ]
        },
        ensure_ascii=False,
    )


class _FakeResponse:
    def __init__(self, content: str, status: int = 200) -> None:
        self.status_code = status
        self.text = content
        self._content = content

    def json(self) -> dict[str, Any]:
        return {
            "choices": [{"message": {"content": self._content}}],
            "usage": {"prompt_tokens": 11, "completion_tokens": 7},
            "model": "deepseek-flash",
        }


class _FakeClient:
    def __init__(self, captured: list[dict[str, Any]], response: _FakeResponse) -> None:
        self._captured = captured
        self._response = response

    def __enter__(self) -> "_FakeClient":
        return self

    def __exit__(self, *exc: object) -> bool:
        return False

    def post(self, url: str, json: Any = None, headers: Any = None) -> _FakeResponse:
        self._captured.append({"url": url, "payload": json, "headers": headers})
        return self._response


def _install_stub_client(
    monkeypatch: pytest.MonkeyPatch,
    script: Any,
    captured: list[dict[str, Any]],
    response: _FakeResponse,
) -> None:
    def factory(**_kwargs: object) -> _FakeClient:
        return _FakeClient(captured, response)

    monkeypatch.setattr(script.httpx, "Client", factory)
    # The parser retries with backoff on failure; tests must not sleep.
    monkeypatch.setattr(script.time, "sleep", lambda *_: None)


def _stub_call_model(script: Any, monkeypatch: pytest.MonkeyPatch, ids: list[str]) -> None:
    labels = {cid: "supported" for cid in ids}
    reasons = {cid: "stub reason" for cid in ids}
    usage = {"prompt_tokens": 11, "completion_tokens": 7}
    meta = {"response_content": _valid_content(ids), "usage_raw": dict(usage)}

    def fake_call(
        items: list[dict[str, Any]], **_kwargs: object
    ) -> tuple[dict[str, str], dict[str, str], dict[str, Any], dict[str, Any]]:
        return dict(labels), dict(reasons), dict(usage), dict(meta)

    monkeypatch.setattr(script, "_call_model", fake_call)


def _load_script() -> Any:
    from scripts import run_citation_judge_api as script

    return script


# --------------------------------------------------------------------------- #
# 1. baseline zero regression
# --------------------------------------------------------------------------- #


def test_baseline_profile_equals_system_prompt_and_default_payload(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    script = _load_script()

    assert hasattr(script, "PROMPT_PROFILES"), "PROMPT_PROFILES must be exposed"
    profiles = script.PROMPT_PROFILES
    assert "baseline" in profiles
    assert "strict-a" in profiles
    # Zero regression: the baseline profile is the legacy prompt verbatim.
    assert profiles["baseline"] == script.SYSTEM_PROMPT

    packet_dir = _write_packet_dir(tmp_path, IDS)
    claims = json.loads((packet_dir / "judge_A.json").read_text(encoding="utf-8"))["claims"]
    items = script._claim_items(claims)

    captured: list[dict[str, Any]] = []
    _install_stub_client(monkeypatch, script, captured, _FakeResponse(_valid_content(IDS)))

    script._call_model(
        items,
        key=STUB_KEY,
        base_url="https://example.invalid",
        model="deepseek-flash",
        timeout=1.0,
        profile="baseline",
    )

    assert captured, "stub client must have recorded the POST payload"
    payload = captured[0]["payload"]
    system_content = payload["messages"][0]["content"]
    # Default (baseline) payload keeps the legacy system prompt verbatim.
    assert system_content == script.SYSTEM_PROMPT

    # The strict-a profile selects its own prompt in the payload as well.
    captured.clear()
    script._call_model(
        items,
        key=STUB_KEY,
        base_url="https://example.invalid",
        model="deepseek-flash",
        timeout=1.0,
        profile="strict-a",
    )
    strict_payload = captured[0]["payload"]
    assert strict_payload["messages"][0]["content"] == script.STRICT_A_PROMPT


# --------------------------------------------------------------------------- #
# 2. strict-a content constraints
# --------------------------------------------------------------------------- #


def test_strict_a_prompt_contains_required_constraints() -> None:
    script = _load_script()

    strict = getattr(script, "STRICT_A_PROMPT", None)
    if strict is None:
        strict = script.PROMPT_PROFILES["strict-a"]
    assert strict, "strict-a prompt must be exposed"
    assert strict != script.SYSTEM_PROMPT, "strict-a must differ from baseline"

    # Three label names with boundary descriptions on their own prefix lines.
    for prefix in ("supported:", "partial:", "unsupported:"):
        assert prefix in strict, f"missing label prefix {prefix!r}"

    lowered = strict.lower()
    # Four-element checklist.
    for keyword in ("entity", "quantity", "qualifier", "comparison"):
        assert keyword in lowered, f"missing four-element keyword {keyword!r}"

    # Compare the evidence against the claim before issuing a label.
    assert "before labelling" in lowered or "before labeling" in lowered, (
        "missing 'BEFORE labelling' comparison-first rule"
    )
    # A verbatim excerpt is not automatically supported.
    assert "not automatically supported" in lowered
    # Excerpt / footnote grounding check.
    assert "source_excerpt" in strict
    assert "footnote" in lowered
    # Worked examples: two real partial cases and one unsupported case.
    assert "24.75" in strict
    assert "DeepUPE5" in strict
    assert "SASFormer" in strict


def test_strict_a_prompt_is_verbatim_frozen() -> None:
    """The strict-a prompt is byte-locked: length and sha256 must not drift."""
    script = _load_script()
    strict = script.STRICT_A_PROMPT
    assert len(strict) == STRICT_A_LEN
    assert hashlib.sha256(strict.encode("utf-8")).hexdigest() == STRICT_A_SHA256


def test_baseline_prompt_is_verbatim_frozen() -> None:
    """The legacy baseline prompt is byte-locked: length and sha256 must not
    drift when new profiles are added."""
    script = _load_script()
    baseline = script.SYSTEM_PROMPT
    assert len(baseline) == BASELINE_LEN
    assert hashlib.sha256(baseline.encode("utf-8")).hexdigest() == BASELINE_SHA256


def test_strict_a_holdout_drops_partial_few_shots_keeps_ex3() -> None:
    """Holdout removes Example 1 (24.75 dB / UniUIR) and Example 2 (DeepUPE5
    footnote) few-shots, but keeps Example 3 and every general rule."""
    script = _load_script()
    profiles = script.PROMPT_PROFILES
    assert "strict-a-holdout" in profiles, "holdout profile must be registered"
    holdout = profiles["strict-a-holdout"]

    # --- Leak elimination: removed Example 1 / Example 2 content ---
    assert "24.75" not in holdout
    assert "DeepUPE5" not in holdout
    assert "Slightly degraded performance accompanies the approach" not in holdout
    assert "MIRNet outperforms KinD by 3.27 dB" not in holdout
    # Evidence sentences of the two dropped examples must not survive either.
    assert "However, this comes at the cost of slightly degraded performance" not in holdout
    assert "Notably, when compared to the recent best methods" not in holdout

    # --- Retained: Example 3 unsupported case and the general checklist ---
    assert "SASFormer" in holdout
    assert "### Example 3" in holdout, "Example 3 keeps its original heading"
    assert "## Mandatory checks" in holdout
    assert "NOT automatically supported" in holdout
    assert "footnote" in holdout.lower()
    for keyword in ("entity", "quantity", "qualifier", "comparison"):
        assert keyword in holdout.lower(), f"missing retained element {keyword!r}"


def test_strict_a_holdout_is_body_header_ex3_composition() -> None:
    """Holdout = shared body + Examples header + Example 3; strict-a = body +
    header + Ex1 + Ex2 + Ex3. Only Ex1/Ex2 are removed."""
    script = _load_script()
    strict = script.STRICT_A_PROMPT
    holdout = script.PROMPT_PROFILES["strict-a-holdout"]

    assert len(strict) - len(holdout) == HOLDOUT_REMOVED_CHARS
    assert len(holdout) == HOLDOUT_LEN
    # Shared body prefix is verbatim across the two prompts.
    assert strict.startswith(holdout[:BODY_PREFIX_LEN])

    # Segment constants, if the implementation discloses them by name.
    head = (
        getattr(script, "STRICT_A_BODY", None)
        or getattr(script, "STRICT_A_HEAD", None)
        or getattr(script, "_STRICT_BODY", None)
        or getattr(script, "STRICT_BODY", None)
    )
    header = getattr(script, "_STRICT_EXAMPLES_HEADER", None) or EXAMPLES_HEADER
    ex3 = getattr(script, "_STRICT_EX3", None) or getattr(script, "STRICT_EX3", None)
    if head is not None and ex3 is not None:
        # Header may be merged into the disclosed body constant.
        if head.endswith(header):
            assert holdout == head + ex3
            ex1 = getattr(script, "_STRICT_EX1", None)
            ex2 = getattr(script, "_STRICT_EX2", None)
            if ex1 is not None and ex2 is not None:
                assert strict == head + ex1 + ex2 + ex3
        else:
            assert holdout == head + header + ex3
            ex1 = getattr(script, "_STRICT_EX1", None)
            ex2 = getattr(script, "_STRICT_EX2", None)
            if ex1 is not None and ex2 is not None:
                assert strict == head + header + ex1 + ex2 + ex3


# --------------------------------------------------------------------------- #
# 2b. V2 profiles: qualifier-scope amendment, structure and leak guards
# --------------------------------------------------------------------------- #


def test_strict_a_v2_body_composition_and_lengths() -> None:
    """V2 body = strict-a body + amendment; V2 full = v2 body + header +
    Ex1 + Ex2 + Ex3; V2 holdout = v2 body + header + Ex3."""
    script = _load_script()
    body = script.STRICT_A_BODY
    v2_body = script.STRICT_A_V2_BODY
    amendment = script._STRICT_V2_AMENDMENT
    header = script._STRICT_EXAMPLES_HEADER
    ex1, ex2, ex3 = script._STRICT_EX1, script._STRICT_EX2, script._STRICT_EX3
    v2 = script.STRICT_A_V2_PROMPT
    v2_holdout = script.STRICT_A_V2_HOLDOUT_PROMPT

    # The amendment is the only delta between the strict-a and V2 bodies.
    assert len(v2_body) == len(body) + len(amendment)
    assert len(amendment) == V2_BODY_EXTRA_CHARS

    assert v2 == v2_body + header + ex1 + ex2 + ex3
    assert v2_holdout == v2_body + header + ex3
    # The amended body keeps a single Output block.
    assert v2.count("## Output") == 1

    assert len(v2) == V2_LEN
    assert len(v2_holdout) == V2_HOLDOUT_LEN
    assert len(v2) - len(v2_holdout) == V2_REMOVED_CHARS


def test_strict_a_v2_rules_text_present_and_guards_kept() -> None:
    """The six V2 amendment rules survive verbatim; the pre-V2 guards must
    not regress, and the amendment also ships in the V2 holdout."""
    script = _load_script()
    v2 = script.STRICT_A_V2_PROMPT
    v2_holdout = script.STRICT_A_V2_HOLDOUT_PROMPT

    for text in V2_RULE_TEXTS:
        assert text in v2, f"V2 amendment missing rule text: {text!r}"
        assert text in v2_holdout, f"V2 holdout dropped amendment text: {text!r}"
    for text in V2_GUARD_TEXTS:
        assert text in v2, f"V2 regressed on guard text: {text!r}"


def test_strict_a_v2_full_keeps_partial_examples() -> None:
    """Only the holdout strips Ex1/Ex2; the full V2 keeps both partial
    few-shots (plus their distinctive strings)."""
    script = _load_script()
    v2 = script.STRICT_A_V2_PROMPT
    for text in FULL_PARTIAL_EXAMPLE_TEXTS:
        assert text in v2, f"full V2 dropped few-shot string: {text!r}"


def test_strict_a_v2_holdout_drops_examples_keeps_amendment() -> None:
    """V2 holdout removes Ex1/Ex2 content but keeps the amendment and Ex3."""
    script = _load_script()
    v2_holdout = script.STRICT_A_V2_HOLDOUT_PROMPT

    for leak in HOLDOUT_LEAK_TEXTS:
        assert leak not in v2_holdout, f"V2 holdout leaked few-shot: {leak!r}"

    assert "## Qualifier scope" in v2_holdout
    assert "### Example 3" in v2_holdout, "Example 3 keeps its original heading"
    assert "SASFormer" in v2_holdout


# --------------------------------------------------------------------------- #
# 2d. V3 profile: V2 verbatim + trade-off/qualifier amendment, leak guards
# --------------------------------------------------------------------------- #


def _dev_packet_claims() -> dict[str, dict[str, str]]:
    repo = Path(__file__).resolve().parents[2]
    claims = json.loads(
        (repo / "docs" / "evaluation" / "p3c_expand" / "judge_A.json").read_text(
            encoding="utf-8"
        )
    )["claims"]
    return {c["claim_id"]: c for c in claims}


def _claim_fragments(text: str) -> list[str]:
    """Whole text plus >=40-char sentence fragments for substring leak checks."""
    out = [text]
    for piece in text.replace("?", ".").split(". "):
        piece = piece.strip()
        if len(piece) >= 40:
            out.append(piece)
    return out


def test_strict_a_v3_composition_length_hash_and_registration() -> None:
    """V3 = V2 verbatim + "\\n\\n" + amendment; no body or example changes."""
    script = _load_script()
    v2 = script.STRICT_A_V2_PROMPT
    v3 = script.STRICT_A_V3_PROMPT
    amendment = script._STRICT_V3_AMENDMENT

    assert v3 == v2 + "\n\n" + amendment
    assert v3.startswith(v2)
    assert v3[: len(v2)] == v2, "V2 body and examples must stay byte-identical"
    assert len(amendment) == V3_AMENDMENT_LEN
    assert len(v3) == V3_LEN
    assert hashlib.sha256(v3.encode("utf-8")).hexdigest() == V3_SHA256

    assert v3.count("## Output") == 1
    assert '"labels":[' in v3, "JSON output contract must be preserved"

    assert script.PROMPT_PROFILES["strict-a-v3"] == v3
    assert script.PROFILE_SUFFIXES["strict-a-v3"] == ".strict-v3"


def test_strict_a_v3_rule_texts_present_and_v2_guards_kept() -> None:
    script = _load_script()
    v3 = script.STRICT_A_V3_PROMPT
    for text in V3_RULE_TEXTS:
        assert text in v3, f"V3 amendment missing rule text: {text!r}"
    for text in V2_GUARD_TEXTS:
        assert text in v3, f"V3 regressed on V2 guard text: {text!r}"


def test_strict_a_v3_has_no_dev_packet_leak() -> None:
    """No target/control claim, evidence, id literal or distinctive token may
    enter the V3 amendment; nothing new may appear in V3 that V2 did not carry."""
    script = _load_script()
    v2 = script.STRICT_A_V2_PROMPT
    v3 = script.STRICT_A_V3_PROMPT
    amendment = script._STRICT_V3_AMENDMENT
    by = _dev_packet_claims()

    for cid in V3_SMOKE_IDS:
        claim = by[cid]
        for field in ("claim_text", "evidence_text"):
            text = claim[field]
            for frag in _claim_fragments(text):
                assert frag not in amendment, f"amendment leaked {cid}:{field}"
                if frag not in v2:
                    assert frag not in v3, f"V3 newly leaked {cid}:{field}: {frag[:50]!r}"

    for lit in V3_LEAK_ID_LITERALS:
        assert lit not in amendment, f"amendment leaked id literal {lit!r}"
        if lit not in v2:
            assert lit not in v3, f"V3 newly leaked id literal {lit!r}"

    for tok in V3_LEAK_TOKENS:
        assert tok not in amendment, f"amendment leaked token {tok!r}"
        if tok not in v2:
            assert tok not in v3, f"V3 newly leaked token {tok!r}"

    for tok in V3_AMENDMENT_ONLY_TOKENS:
        assert tok not in amendment, f"amendment leaked inherited token {tok!r}"


def test_v3_profile_directory_creation_labels_and_raw(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Directory auto-creation holds under V3: both --labels-out and --raw-out
    create their missing parent trees, and the raw record tags strict-a-v3."""
    script = _load_script()
    monkeypatch.setenv("RESEARCHOS_LLM_API_KEY", STUB_KEY)

    packet_dir = _write_packet_dir(tmp_path / "p", IDS)
    labels_path = tmp_path / "nested" / "deep" / "v3_labels.json"
    raw_path = tmp_path / "deep" / "nested" / "v3.raw.jsonl"
    assert not labels_path.parent.exists()
    assert not raw_path.parent.exists()

    captured: list[dict[str, Any]] = []
    _install_stub_client(monkeypatch, script, captured, _FakeResponse(_valid_content(IDS)))

    code = script.main(
        [
            "--judge", "A",
            "--packet-dir", str(packet_dir),
            "--prompt-profile", "strict-a-v3",
            "--labels-out", str(labels_path),
            "--raw-out", str(raw_path),
            "--model", "deepseek-flash",
        ]
    )
    assert code == 0
    assert labels_path.parent.exists(), "v3 labels-out parent tree must be created"
    assert labels_path.exists()
    assert raw_path.parent.exists(), "v3 raw-out parent tree must be created"
    assert raw_path.exists()

    lines = [ln for ln in raw_path.read_text(encoding="utf-8").splitlines() if ln.strip()]
    assert lines
    record = json.loads(lines[0])
    assert record["profile"] == "strict-a-v3"
    assert RAW_REQUIRED_KEYS <= set(record.keys())


# --------------------------------------------------------------------------- #
# 2c. B strict-footnote profile: structure, rules, leak guards, retained body
# --------------------------------------------------------------------------- #


def test_b_strict_footnote_structure_length_and_hash() -> None:
    """B footnote = baseline head + amendment + JSON output marker + baseline
    tail; the output block appears exactly once."""
    script = _load_script()
    head = script._B_FOOTNOTE_HEAD
    tail = script._B_FOOTNOTE_TAIL
    amendment = script._B_FOOTNOTE_AMENDMENT
    prompt = script.B_STRICT_FOOTNOTE_PROMPT

    assert prompt == head + amendment + B_OUTPUT_MARKER + tail
    # The baseline prefix (everything before the output block) is preserved.
    assert prompt.startswith(head)
    assert len(prompt) == B_FOOTNOTE_LEN
    assert prompt.count(B_OUTPUT_MARKER) == 1
    assert hashlib.sha256(prompt.encode("utf-8")).hexdigest() == B_FOOTNOTE_SHA256


def test_b_strict_footnote_rule_texts_present() -> None:
    script = _load_script()
    prompt = script.B_STRICT_FOOTNOTE_PROMPT
    for text in B_RULE_TEXTS:
        assert text in prompt, f"B footnote missing rule text: {text!r}"


def test_b_strict_footnote_does_not_clone_v2() -> None:
    """The B amendment must not pull in V2 qualifier-scope machinery."""
    script = _load_script()
    prompt = script.B_STRICT_FOOTNOTE_PROMPT
    for text in B_V2_CLONE_TEXTS:
        assert text not in prompt, f"B footnote cloned V2 string: {text!r}"


def test_b_strict_footnote_keeps_baseline_lenient_body() -> None:
    script = _load_script()
    prompt = script.B_STRICT_FOOTNOTE_PROMPT
    for text in B_KEEP_TEXTS:
        assert text in prompt, f"B footnote dropped baseline body: {text!r}"


def test_b_strict_footnote_no_004_03_answer_leak() -> None:
    """The 004:03 partial answer (MIRNet/KinD/DeepUPE5 footnote case) must
    not be pre-loaded into the B prompt."""
    script = _load_script()
    prompt = script.B_STRICT_FOOTNOTE_PROMPT

    for text in B_LEAK_TEXTS:
        assert text not in prompt, f"B footnote leaked answer token: {text!r}"

    repo = Path(script.__file__).resolve().parents[1]
    judge_b = json.loads(
        (repo / "docs" / "evaluation" / "report-support-full" / "judge_B.json").read_text(
            encoding="utf-8"
        )
    )
    target = [c for c in judge_b["claims"] if c["claim_id"].endswith("004:03")]
    assert target, "frozen judge_B.json must carry the 004:03 claim"
    claim = target[0]
    assert claim["claim_text"] not in prompt
    assert claim["evidence_text"] not in prompt


# --------------------------------------------------------------------------- #
# 3. default output paths
# --------------------------------------------------------------------------- #


def test_default_output_path_baseline_and_strict_a(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    script = _load_script()
    monkeypatch.setenv("RESEARCHOS_LLM_API_KEY", STUB_KEY)

    # Path resolver returns the profile-derived filename strings directly.
    dir_b = _write_packet_dir(tmp_path / "b", IDS)
    baseline_path = script._resolve_labels_path(
        mode="judge", judge="A", packet_dir=dir_b, profile="baseline", labels_out=None
    )
    assert baseline_path == dir_b / "judge_A_labels.json"
    strict_path = script._resolve_labels_path(
        mode="judge", judge="A", packet_dir=dir_b, profile="strict-a", labels_out=None
    )
    assert strict_path == dir_b / "judge_A_labels.strict.json"

    _stub_call_model(script, monkeypatch, IDS)
    code = script.main(
        ["--judge", "A", "--packet-dir", str(dir_b), "--model", "deepseek-flash"]
    )
    assert code == 0
    assert (dir_b / "judge_A_labels.json").exists()
    assert not (dir_b / "judge_A_labels.strict.json").exists()

    dir_s = _write_packet_dir(tmp_path / "s", IDS)
    _stub_call_model(script, monkeypatch, IDS)
    code = script.main(
        [
            "--judge", "A",
            "--packet-dir", str(dir_s),
            "--prompt-profile", "strict-a",
            "--model", "deepseek-flash",
        ]
    )
    assert code == 0
    assert (dir_s / "judge_A_labels.strict.json").exists()
    assert not (dir_s / "judge_A_labels.json").exists()


ALL_PROFILE_SUFFIXES = {
    "baseline": "",
    "strict-a": ".strict",
    "strict-a-holdout": ".strict-holdout",
    "strict-a-v2": ".strict-v2",
    "strict-a-v2-holdout": ".strict-v2-holdout",
    "strict-a-v3": ".strict-v3",
    "strict-a-v4": ".strict-v4",
    "strict-a-v5": ".strict-v5",
    "strict-a-v6": ".strict-v6",
    "b-strict-footnote": ".strict-footnote",
}


def test_all_profile_default_output_paths(tmp_path: Path) -> None:
    """Resolver maps each registered profile to its default label filename,
    identically for the judge and contrast modes."""
    script = _load_script()
    packet_dir = _write_packet_dir(tmp_path, IDS)
    assert set(script.PROFILE_SUFFIXES) == set(ALL_PROFILE_SUFFIXES)

    for mode in ("judge", "contrast"):
        for profile, suffix in ALL_PROFILE_SUFFIXES.items():
            resolved = script._resolve_labels_path(
                mode=mode, judge="A", packet_dir=packet_dir, profile=profile, labels_out=None
            )
            expected = packet_dir / f"{mode}_A_labels{suffix}.json"
            assert resolved == expected, (mode, profile)

    # The B footnote profile routes to the B label files in both modes.
    for mode in ("judge", "contrast"):
        resolved = script._resolve_labels_path(
            mode=mode, judge="B", packet_dir=packet_dir,
            profile="b-strict-footnote", labels_out=None,
        )
        assert resolved == packet_dir / f"{mode}_B_labels.strict-footnote.json", mode


def test_profile_choices_match_suffix_map_and_default_is_baseline(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    script = _load_script()
    assert set(script.PROMPT_PROFILES) == set(ALL_PROFILE_SUFFIXES)
    assert "strict-a-v5" in script.PROMPT_PROFILES

    packet_dir = _write_packet_dir(tmp_path, IDS)
    claims = json.loads((packet_dir / "judge_A.json").read_text(encoding="utf-8"))["claims"]
    items = script._claim_items(claims)
    captured: list[dict[str, Any]] = []
    _install_stub_client(monkeypatch, script, captured, _FakeResponse(_valid_content(IDS)))

    # No profile argument: the default path must resolve to the baseline prompt.
    script._call_model(
        items,
        key=STUB_KEY,
        base_url="https://example.invalid",
        model="deepseek-flash",
        timeout=1.0,
    )
    assert captured[0]["payload"]["messages"][0]["content"] == script.SYSTEM_PROMPT


def test_unknown_profile_is_rejected_by_argparse(tmp_path: Path) -> None:
    """An illegal profile choice fails argument parsing with exit code 2,
    before any model call or credential lookup."""
    script = _load_script()
    packet_dir = _write_packet_dir(tmp_path, IDS)

    with pytest.raises(SystemExit) as exc:
        script.main(
            [
                "--judge", "A",
                "--packet-dir", str(packet_dir),
                "--prompt-profile", "not-a-profile",
            ]
        )
    assert exc.value.code == 2


# --------------------------------------------------------------------------- #
# 4. --labels-out override; parent tree auto-created
# --------------------------------------------------------------------------- #


def test_labels_out_overrides_default_path(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    script = _load_script()
    monkeypatch.setenv("RESEARCHOS_LLM_API_KEY", STUB_KEY)

    packet_dir = _write_packet_dir(tmp_path / "p", IDS)
    custom_dir = tmp_path / "custom"
    custom_dir.mkdir()
    custom_path = custom_dir / "custom_labels.json"
    _stub_call_model(script, monkeypatch, IDS)

    code = script.main(
        [
            "--judge", "A",
            "--packet-dir", str(packet_dir),
            "--labels-out", str(custom_path),
            "--model", "deepseek-flash",
        ]
    )
    assert code == 0
    assert custom_path.exists()
    written = json.loads(custom_path.read_text(encoding="utf-8"))
    assert written["labels"] == {cid: "supported" for cid in IDS}
    # The default packet-dir label file must not be created.
    assert not (packet_dir / "judge_A_labels.json").exists()


def test_labels_out_missing_parent_is_created_and_written(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Unified directory behavior: ``--labels-out`` auto-creates the parent
    tree (``mkdir(parents=True, exist_ok=True)``) instead of exiting non-zero."""
    script = _load_script()
    monkeypatch.setenv("RESEARCHOS_LLM_API_KEY", STUB_KEY)

    packet_dir = _write_packet_dir(tmp_path / "p", IDS)
    out_path = tmp_path / "nested" / "deep" / "labels.json"
    assert not out_path.parent.exists()
    _stub_call_model(script, monkeypatch, IDS)

    code = script.main(
        [
            "--judge", "A",
            "--packet-dir", str(packet_dir),
            "--labels-out", str(out_path),
            "--model", "deepseek-flash",
        ]
    )
    assert code == 0
    assert out_path.parent.exists(), "labels-out parent tree must be created"
    assert out_path.exists()
    written = json.loads(out_path.read_text(encoding="utf-8"))
    assert written["labels"] == {cid: "supported" for cid in IDS}
    # The default packet-dir label file must not be created.
    assert not (packet_dir / "judge_A_labels.json").exists()


# --------------------------------------------------------------------------- #
# 5. parser stays strict: four bad outputs raise, no label file written
# --------------------------------------------------------------------------- #


BAD_PAYLOADS: list[tuple[str, dict[str, Any]]] = [
    (
        "missing_id",
        {"labels": [{"claim_id": "c2", "label": "supported", "reason": "r"}]},
    ),
    (
        "duplicate_id",
        {
            "labels": [
                {"claim_id": "c1", "label": "supported", "reason": "r"},
                {"claim_id": "c1", "label": "supported", "reason": "r"},
            ]
        },
    ),
    (
        "invalid_label",
        {
            "labels": [
                {"claim_id": "c1", "label": "maybe", "reason": "r"},
                {"claim_id": "c2", "label": "supported", "reason": "r"},
                {"claim_id": "c3", "label": "supported", "reason": "r"},
            ]
        },
    ),
]


@pytest.mark.parametrize("case,payload", BAD_PAYLOADS)
def test_parser_rejects_missing_duplicate_invalid(
    case: str, payload: dict[str, Any], tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    script = _load_script()
    packet_dir = _write_packet_dir(tmp_path / case, IDS)
    captured: list[dict[str, Any]] = []
    _install_stub_client(
        monkeypatch, script, captured, _FakeResponse(json.dumps(payload, ensure_ascii=False))
    )
    claims = json.loads((packet_dir / "judge_A.json").read_text(encoding="utf-8"))["claims"]
    items = script._claim_items(claims)

    with pytest.raises(RuntimeError):
        script._call_model(
            items,
            key=STUB_KEY,
            base_url="https://example.invalid",
            model="deepseek-flash",
            timeout=1.0,
            profile="baseline",
        )

    assert list(packet_dir.glob("judge_*_labels*.json")) == []


def test_verbatim_bypass_skips_model_for_verbatim_claims_and_keeps_note_cases(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The flag labels exact claim/evidence copies without a model call, but
    still sends a verbatim claim with an invalidating correction note."""
    script = _load_script()
    packet_dir = tmp_path / "verbatim_packet"
    packet_dir.mkdir()
    claims = [
        {
            "claim_id": "c1",
            "task_id": "t1",
            "run_id": "r1",
            "claim_text": "The model obtains a 3.27 dB gain.",
            "evidence_text": "The model obtains a 3.27 dB gain.",
            "source_title": "Source Title",
            "section": "Section 2",
            "source_excerpt": "The model obtains a 3.27 dB gain.",
        },
        {
            "claim_id": "c2",
            "task_id": "t1",
            "run_id": "r1",
            "claim_text": "The model obtains a 3.29 dB gain.",
            "evidence_text": "The model obtains a 3.27 dB gain.",
            "source_title": "Source Title",
            "section": "Section 2",
            "source_excerpt": "The model obtains a 3.27 dB gain.",
        },
        {
            "claim_id": "c3",
            "task_id": "t1",
            "run_id": "r1",
            "claim_text": "The model obtains a 3.27 dB gain.",
            "evidence_text": "The model obtains a 3.27 dB gain.",
            "source_title": "Source Title",
            "section": "Section 2",
            "source_excerpt": "Note that the quantitative results reported in [100] are incorrect.",
        },
    ]
    (packet_dir / "judge_A.json").write_text(
        json.dumps({"claims": claims}, ensure_ascii=False), encoding="utf-8"
    )
    (packet_dir / "judge_split.json").write_text(
        json.dumps({"double": [], "single": ["c1", "c2", "c3"]}), encoding="utf-8"
    )
    (packet_dir / "contrast_pairs.json").write_text(json.dumps({"pairs": []}), encoding="utf-8")

    seen: list[str] = []

    def fake_call(items: list[dict[str, Any]], **_kwargs: object) -> tuple[dict[str, str], dict[str, str], dict[str, Any], dict[str, Any]]:
        seen.extend(str(item["claim_id"]) for item in items)
        labels = {str(item["claim_id"]): "partial" for item in items}
        reasons = {str(item["claim_id"]): "stub reason" for item in items}
        return labels, reasons, {"prompt_tokens": 11, "completion_tokens": 7}, {"response_content": "", "usage_raw": {}}

    monkeypatch.setattr(script, "_call_model", fake_call)
    labels_out = packet_dir / "labels.json"
    script._run_claims(
        judge="A",
        packet_dir=packet_dir,
        model="deepseek-flash",
        base_url="https://example.invalid",
        key=STUB_KEY,
        group_size=40,
        limit=None,
        profile="baseline",
        labels_out=labels_out,
        raw_out=None,
        verbatim_bypass=True,
    )

    payload = json.loads(labels_out.read_text(encoding="utf-8"))
    assert seen == ["c2", "c3"]
    assert payload["labels"] == {"c1": "supported", "c2": "partial", "c3": "partial"}
    assert payload["reasons"]["c1"] == "verbatim_identity"
    assert payload["verbatim_bypass"] is True
    assert payload["verbatim_bypass_labels"] == 1


def test_failed_group_writes_no_label_file_end_to_end(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A bad group response propagates out of ``_run_claims`` and leaves the
    packet dir without any label file on disk."""
    script = _load_script()
    monkeypatch.setenv("RESEARCHOS_LLM_API_KEY", STUB_KEY)
    packet_dir = _write_packet_dir(tmp_path / "e2e", IDS)
    captured: list[dict[str, Any]] = []
    bad = {"labels": [{"claim_id": "c2", "label": "supported", "reason": "r"}]}
    _install_stub_client(
        monkeypatch, script, captured, _FakeResponse(json.dumps(bad, ensure_ascii=False))
    )

    with pytest.raises(RuntimeError):
        script._run_claims(
            judge="A",
            packet_dir=packet_dir,
            model="deepseek-flash",
            base_url="https://example.invalid",
            key=STUB_KEY,
            group_size=40,
            limit=None,
            profile="baseline",
            labels_out=None,
            raw_out=None,
        )

    assert list(packet_dir.glob("judge_*_labels*.json")) == []


def test_parser_rejects_non_json_body(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    script = _load_script()
    packet_dir = _write_packet_dir(tmp_path / "non_json", IDS)
    captured: list[dict[str, Any]] = []
    _install_stub_client(monkeypatch, script, captured, _FakeResponse("this is not json at all"))
    claims = json.loads((packet_dir / "judge_A.json").read_text(encoding="utf-8"))["claims"]
    items = script._claim_items(claims)

    with pytest.raises(RuntimeError):
        script._call_model(
            items,
            key=STUB_KEY,
            base_url="https://example.invalid",
            model="deepseek-flash",
            timeout=1.0,
            profile="baseline",
        )

    assert list(packet_dir.glob("judge_*_labels*.json")) == []


# --------------------------------------------------------------------------- #
# 6. --raw-out record format; no credential embedded
# --------------------------------------------------------------------------- #


def test_raw_out_writes_json_records_without_credentials(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    script = _load_script()
    monkeypatch.setenv("RESEARCHOS_LLM_API_KEY", STUB_KEY)

    packet_dir = _write_packet_dir(tmp_path / "p", IDS)
    raw_path = tmp_path / "judge_A.raw.jsonl"

    captured: list[dict[str, Any]] = []
    _install_stub_client(monkeypatch, script, captured, _FakeResponse(_valid_content(IDS)))

    code = script.main(
        [
            "--judge", "A",
            "--packet-dir", str(packet_dir),
            "--raw-out", str(raw_path),
            "--model", "deepseek-flash",
        ]
    )
    assert code == 0
    assert raw_path.exists()

    lines = [ln for ln in raw_path.read_text(encoding="utf-8").splitlines() if ln.strip()]
    assert lines, "--raw-out must append at least one record per successful group"

    for line in lines:
        record = json.loads(line)
        assert RAW_REQUIRED_KEYS <= set(record.keys()), (
            f"raw record missing keys: {RAW_REQUIRED_KEYS - set(record.keys())}"
        )
        assert record["judge"] == "A"
        assert record["profile"] == "baseline"
        assert record["n"] == len(IDS)
        assert record["claim_ids"] == IDS
        # No credential, header scheme, or key fragment may persist on disk.
        for forbidden in ("Bearer", "sk-", "Authorization", STUB_KEY):
            assert forbidden not in line, f"{forbidden!r} leaked into raw record"


def test_raw_out_missing_parent_is_created(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Unified directory behavior: ``--raw-out`` auto-creates the parent tree,
    matching ``--labels-out``."""
    script = _load_script()
    monkeypatch.setenv("RESEARCHOS_LLM_API_KEY", STUB_KEY)

    packet_dir = _write_packet_dir(tmp_path / "p", IDS)
    raw_path = tmp_path / "deep" / "nested" / "judge_A.raw.jsonl"
    assert not raw_path.parent.exists()

    captured: list[dict[str, Any]] = []
    _install_stub_client(monkeypatch, script, captured, _FakeResponse(_valid_content(IDS)))

    code = script.main(
        [
            "--judge", "A",
            "--packet-dir", str(packet_dir),
            "--raw-out", str(raw_path),
            "--model", "deepseek-flash",
        ]
    )
    assert code == 0
    assert raw_path.parent.exists(), "raw-out parent tree must be created"
    assert raw_path.exists()
    lines = [ln for ln in raw_path.read_text(encoding="utf-8").splitlines() if ln.strip()]
    assert lines
    record = json.loads(lines[0])
    assert RAW_REQUIRED_KEYS <= set(record.keys())


def test_v2_profile_directory_creation_labels_and_raw(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Directory auto-creation holds under a V2 profile: both --labels-out and
    --raw-out create their missing parent trees, and the raw record tags the
    v2 profile."""
    script = _load_script()
    monkeypatch.setenv("RESEARCHOS_LLM_API_KEY", STUB_KEY)

    packet_dir = _write_packet_dir(tmp_path / "p", IDS)
    labels_path = tmp_path / "nested" / "deep" / "v2_labels.json"
    raw_path = tmp_path / "deep" / "nested" / "v2.raw.jsonl"
    assert not labels_path.parent.exists()
    assert not raw_path.parent.exists()

    captured: list[dict[str, Any]] = []
    _install_stub_client(monkeypatch, script, captured, _FakeResponse(_valid_content(IDS)))

    code = script.main(
        [
            "--judge", "A",
            "--packet-dir", str(packet_dir),
            "--prompt-profile", "strict-a-v2",
            "--labels-out", str(labels_path),
            "--raw-out", str(raw_path),
            "--model", "deepseek-flash",
        ]
    )
    assert code == 0
    assert labels_path.parent.exists(), "v2 labels-out parent tree must be created"
    assert labels_path.exists()
    assert raw_path.parent.exists(), "v2 raw-out parent tree must be created"
    assert raw_path.exists()

    lines = [ln for ln in raw_path.read_text(encoding="utf-8").splitlines() if ln.strip()]
    assert lines
    record = json.loads(lines[0])
    assert record["profile"] == "strict-a-v2"
    assert RAW_REQUIRED_KEYS <= set(record.keys())


def test_b_strict_footnote_directory_creation_labels_and_raw(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Directory auto-creation holds under the B footnote profile: both
    --labels-out and --raw-out create their missing parent trees, and the raw
    record tags the b-strict-footnote profile."""
    script = _load_script()
    monkeypatch.setenv("RESEARCHOS_LLM_API_KEY", STUB_KEY)

    packet_dir = _write_packet_dir(tmp_path / "p", IDS)
    labels_path = tmp_path / "nested" / "deep" / "b_labels.json"
    raw_path = tmp_path / "deep" / "nested" / "b.raw.jsonl"
    assert not labels_path.parent.exists()
    assert not raw_path.parent.exists()

    captured: list[dict[str, Any]] = []
    _install_stub_client(monkeypatch, script, captured, _FakeResponse(_valid_content(IDS)))

    code = script.main(
        [
            "--judge", "A",
            "--packet-dir", str(packet_dir),
            "--prompt-profile", "b-strict-footnote",
            "--labels-out", str(labels_path),
            "--raw-out", str(raw_path),
            "--model", "deepseek-flash",
        ]
    )
    assert code == 0
    assert labels_path.parent.exists(), "b-footnote labels-out parent tree must be created"
    assert labels_path.exists()
    assert raw_path.parent.exists(), "b-footnote raw-out parent tree must be created"
    assert raw_path.exists()

    lines = [ln for ln in raw_path.read_text(encoding="utf-8").splitlines() if ln.strip()]
    assert lines
    record = json.loads(lines[0])
    assert record["profile"] == "b-strict-footnote"
    assert RAW_REQUIRED_KEYS <= set(record.keys())


def test_api_key_file_reads_first_nonempty_line_only(tmp_path: Path) -> None:
    """The key file may contain trailing notes; only the first non-empty line
    may become the credential (``D:\\whale.txt`` exposed this regression)."""
    script = _load_script()

    key_file = tmp_path / "key.txt"
    key_file.write_text("\n  sk-first-line  \nsecond-line\nthird-line\n", encoding="utf-8")
    assert script._read_api_key_file(key_file) == "sk-first-line"

    empty_file = tmp_path / "empty.txt"
    empty_file.write_text("\n\n", encoding="utf-8")
    assert script._read_api_key_file(empty_file) == ""
