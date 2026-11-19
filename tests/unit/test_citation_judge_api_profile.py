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


def test_three_profile_default_output_paths(tmp_path: Path) -> None:
    """Resolver maps each profile to its default label filename."""
    script = _load_script()
    packet_dir = _write_packet_dir(tmp_path, IDS)
    expected = {
        "baseline": "judge_A_labels.json",
        "strict-a": "judge_A_labels.strict.json",
        "strict-a-holdout": "judge_A_labels.strict-holdout.json",
    }
    for profile, name in expected.items():
        resolved = script._resolve_labels_path(
            mode="judge", judge="A", packet_dir=packet_dir, profile=profile, labels_out=None
        )
        assert resolved == packet_dir / name, profile


def test_profile_choices_include_three_and_default_is_baseline(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    script = _load_script()
    assert set(script.PROMPT_PROFILES) == {"baseline", "strict-a", "strict-a-holdout"}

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
