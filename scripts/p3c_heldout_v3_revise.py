"""Revise held-out v3 after the first human review.

Changes:
- Table/figure evidence is separated from text evidence. Table/figure claims
  become `null` (not judgeable by a text NLI judge) and move to
  `figure_table.json` with page screenshots.
- V is rebuilt from text-only verbatim claims.
- N is rebuilt as 28 text natural claims + 32 text hard cases.  The old
  `For every image restoration task` scope-widen template is removed; hard
  cases use number/entity/dataset swaps, qualifier drops, or trade-off flips.
- Labels already supplied for natural text claims are reused.  Only the new
  hard cases need labelling.

This script reads the committed v1 packet and the user's v1 N labels; it does
not call any model.
"""

from __future__ import annotations

import argparse
import csv
import json
import re
import shutil
import sys
from collections import Counter
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
OUT_DIR = REPO_ROOT / "docs" / "evaluation" / "p3c_heldout_v3"
sys.path.insert(0, str(Path(__file__).resolve().parent))

import p3c_heldout_v3_build as b  # noqa: E402

VERB_RE = re.compile(
    r"\b(is|are|was|were|be|been|has|have|had|do|does|did|can|could|may|might|"
    r"will|would|should|show\w*|demonstrat\w*|achiev\w*|outperform\w*|surpass\w*|"
    r"report\w*|indicat\w*|train\w*|evaluat\w*|compar\w*|propos\w*|improv\w*|"
    r"exceed\w*|bring\w*|boost\w*|reduc\w*|mark\w*|comput\w*)\b",
    re.IGNORECASE,
)
METRIC_RE = re.compile(r"\b(PSNR|SSIM|FLOPs|Params|MACs|dB)\b", re.IGNORECASE)
DATASETS = [
    "SOTS indoor", "SOTS outdoor", "RESIDE", "DND", "SIDD", "GoPro", "HIDE",
    "Rain100L", "Rain100H", "Test100", "Test2800", "Test1200", "FiveK",
    "DIV2K", "Set5", "Set14", "BSD100", "Urban100", "REDS", "LOL", "SDSD",
]


def load_packet() -> dict:
    v1 = OUT_DIR / "packet_v1.json"
    path = v1 if v1.exists() else OUT_DIR / "packet.json"
    return json.loads(path.read_text(encoding="utf-8"))


def load_labels() -> dict[str, dict]:
    payload = json.loads((OUT_DIR / "labels_user_v3.json").read_text(encoding="utf-8"))
    return payload["labels"]


def table_like(claim: dict) -> bool:
    """True for table dumps, not prose sentences that happen to cite a table."""
    evidence = str(claim.get("evidence_text", ""))
    clean = re.sub(r"\[[0-9, ]+\]", "", evidence)
    digits = len(re.findall(r"\d+(?:\.\d+)?", clean))
    verbs = len(VERB_RE.findall(clean))
    metrics = len(METRIC_RE.findall(clean))
    return digits >= 5 and verbs == 0 and metrics >= 2 and not evidence.rstrip().endswith(".")


def evidence_kind(claim: dict, null_ids: set[str]) -> str:
    # V is the verbatim-identity layer: it never reaches the semantic judge, so
    # table rows remain valid V probes and are not moved to the null inventory.
    if claim["layer"] == "V":
        return "text"
    if claim["claim_id"] in null_ids:
        return "table_figure"
    if table_like(claim):
        return "table_figure"
    return "text"


def add_kind(claims: list[dict], null_ids: set[str]) -> None:
    for claim in claims:
        claim["evidence_kind"] = evidence_kind(claim, null_ids)


def count_summary(claims: list[dict], labels: dict[str, dict]) -> dict:
    def counts(items: list[dict]) -> dict:
        return {
            "n": len(items),
            "by_task": dict(sorted(Counter(c["task_id"] for c in items).items())),
            "by_slice": dict(sorted(Counter(c.get("slice", "none") for c in items).items())),
        }

    text = [c for c in claims if c["evidence_kind"] == "text"]
    table = [c for c in claims if c["evidence_kind"] == "table_figure"]
    v_text = [c for c in text if c["layer"] == "V"]
    n_text = [c for c in text if c["layer"] == "N"]
    n_natural = [c for c in n_text if c.get("slice") == "natural"]
    n_hard = [c for c in n_text if c.get("slice") == "hardcase"]
    label_counts = Counter(labels.get(c["claim_id"], {}).get("label", "") for c in n_text)
    return {
        "all": counts(claims),
        "text": counts(text),
        "table_figure": counts(table),
        "V_text": len(v_text),
        "N_text": len(n_text),
        "N_natural_text": len(n_natural),
        "N_hard_text": len(n_hard),
        "N_text_label_counts": dict(sorted(label_counts.items())),
    }


RESULT_NUM_RE = re.compile(r"(?<![\w.])(\d+(?:\.\d+)?)(\s*(%|dB|M|G|k)?)")


def _inside_brackets(text: str, pos: int) -> bool:
    return text.rfind("[", 0, pos) > text.rfind("]", 0, pos)


def _result_number_span(text: str) -> re.Match | None:
    candidates = []
    for match in RESULT_NUM_RE.finditer(text):
        if _inside_brackets(text, match.start()):
            continue
        prefix = text[max(0, match.start() - 18):match.start()].lower()
        if any(word in prefix for word in ("fig.", "table", "section", "sec.", "eq.", "equation")):
            continue
        window = text[max(0, match.start() - 45):match.end() + 25]
        unit = (match.group(3) or "").lower()
        if not (unit in {"%", "db", "m", "g", "k"} or METRIC_RE.search(window)):
            continue
        candidates.append(match)
    if not candidates:
        return None
    candidates.sort(
        key=lambda m: (
            bool(m.group(3)),
            ("." in m.group(1)) and float(m.group(1)) >= 1,
            float(m.group(1)),
        ),
        reverse=True,
    )
    return candidates[0]


def _wrong_result_number(text: str, evidence_text: str) -> tuple[str, str]:
    match = _result_number_span(text)
    if not match:
        return text, ""
    raw = match.group(1)
    unit = match.group(2) or ""
    value = float(raw)
    if value <= 1:
        replacement = f"{min(0.99, value + 0.05):.3f}"
    elif value < 10:
        replacement = f"{value + 0.5:.1f}"
    elif value < 100:
        replacement = str(int(value + 2))
    else:
        replacement = str(int(value + 7))
    new = text[: match.start(1)] + replacement + text[match.end(1):]
    if replacement in evidence_text:
        replacement = str(int(value + 11)) if value >= 10 else f"{value + 0.9:.1f}"
        new = text[: match.start(1)] + replacement + text[match.end(1):]
    return new, "number_swap"


def _has_result_number(record: dict) -> bool:
    return _result_number_span(str(record.get("claim_text", ""))) is not None


WRONG_DATASET = {
    "aioir_011": "DND",
    "aioir_012": "GoPro",
    "aioir_013": "SIDD",
    "aioir_014": "DND",
    "aioir_015": "GoPro",
    "aioir_016": "DND",
    "aioir_017": "SIDD",
    "aioir_018": "DND",
    "aioir_019": "GoPro",
    "aioir_020": "SOTS indoor",
}


def _swap_dataset(claim_text: str, evidence_text: str, task_id: str) -> tuple[str, str]:
    for dataset in DATASETS:
        if dataset in claim_text and dataset not in evidence_text:
            for other in DATASETS:
                if other != dataset and other not in claim_text:
                    return claim_text.replace(dataset, other, 1), "dataset_swap"
    # No dataset named: add one concrete, wrong-domain evaluation set.  This is
    # a scope qualifier, not a generic "for every task" prefix.
    wrong = WRONG_DATASET.get(task_id)
    if wrong and wrong not in claim_text and wrong not in evidence_text:
        text = claim_text[0].lower() + claim_text[1:] if claim_text else claim_text
        return f"On {wrong}, {text}", "scope_add"
    return claim_text, ""


def _swap_entity_plus(text: str, task_id: str, evidence_text: str) -> tuple[str, str]:
    new, applied = b._swap_entity(text, task_id, evidence_text)
    if applied:
        return new, applied
    entities = b.TASK_ENTITIES.get(task_id, [])
    if not entities:
        return text, ""
    baselines = entities[1:]
    for subject in (
        "our approach", "our network", "our framework", "our model",
        "the proposed model", "the proposed network", "this method",
    ):
        if subject in text:
            for candidate in baselines:
                if candidate not in text and candidate not in evidence_text:
                    return text.replace(subject, candidate, 1), "entity_swap"
    return text, ""


def hardcase_text(record: dict, desired: str) -> tuple[str, str]:
    text = str(record["claim_text"])
    evidence = str(record.get("evidence_text", ""))
    if desired == "number_swap":
        new, applied = _wrong_result_number(text, evidence)
        if applied:
            return new, applied
    if desired == "entity_swap":
        new, applied = _swap_entity_plus(text, str(record["task_id"]), evidence)
        if applied:
            return new, applied
    if desired == "dataset_swap":
        new, applied = _swap_dataset(text, evidence, str(record["task_id"]))
        if applied:
            return new, applied
    if desired == "qualifier_drop":
        new, applied = b._drop_qualifier(text)
        if applied:
            return new, applied
    if desired == "trade_off_flip":
        new, applied = b._flip_tradeoff(text)
        if applied:
            return new, applied
    return text, ""


def claim_table_like(record: dict) -> bool:
    text = str(record.get("claim_text", ""))
    if any(
        marker in text
        for marker in (
            "Ground Truth", "Reference Blurry", "PSNR ↑", "SSIM ↑",
            "Method PSNR", "Methods PSNR", "w/o FGDM", "w/o SP",
        )
    ):
        return True
    digits = len(re.findall(r"\d+(?:\.\d+)?", text))
    verbs = len(VERB_RE.findall(text))
    metrics = len(METRIC_RE.findall(text))
    words = max(1, len(text.split()))
    return digits >= 5 and verbs == 0 and (metrics >= 1 or digits / words >= 0.4)


def _is_result_claim(record: dict) -> bool:
    text = str(record.get("claim_text", ""))
    if claim_table_like(record) or len(text.split()) < 8:
        return False
    if text.lstrip().startswith(("Table", "Figure", "Fig.")):
        return False
    if not METRIC_RE.search(text):
        return False
    return _result_number_span(text) is not None


def make_hardcases(v_text: list[dict], v_selected_ids: set[str], natural: list[dict], target_count: int) -> list[dict]:
    by_task: dict[str, list[dict]] = {}
    for record in v_text:
        if not _is_result_claim(record):
            continue
        by_task.setdefault(str(record["task_id"]), []).append(record)
    # Some tasks have no quantitative V claim; use a natural text claim only to
    # keep task coverage.  The hard claim is still a controlled mutation.
    for record in natural:
        task = str(record["task_id"])
        if task not in by_task and _is_result_claim(record):
            by_task[task] = [record]
    for group in by_task.values():
        group.sort(key=lambda r: (-int(r.get("risk_score", 0)), int(r["report_index"])))

    hard: list[dict] = []
    used_ids: set[str] = set()
    seen_texts: set[str] = set()
    type_order = ("number_swap", "entity_swap", "dataset_swap")

    def append(source: dict, desired: str, *, allow_reuse: bool = False) -> bool:
        if source["claim_id"] in used_ids and not allow_reuse:
            return False
        new_text, applied = hardcase_text(source, desired)
        if not applied or new_text == source["claim_text"] or new_text in seen_texts:
            return False
        record = dict(source)
        record["claim_id"] = ""
        record["source_claim_id"] = source["claim_id"]
        record["claim_text"] = new_text
        record["layer"] = "N"
        record["slice"] = "hardcase"
        record["report_mode"] = "controlled"
        record["hardcase_type"] = applied
        record["minority_candidate"] = True
        record["verbatim"] = False
        record["identity_reason"] = "controlled_perturbation"
        record["evidence_kind"] = "text"
        record["risk_tags"] = [t for t in record.get("risk_tags", []) if t != "verbatim"] + ["hardcase"]
        hard.append(record)
        used_ids.add(source["claim_id"])
        seen_texts.add(new_text)
        return True

    # Round-robin one hard case per task, then fill from tasks with more
    # quantitative V claims.  This guarantees task coverage and avoids a
    # single "For every image restoration task" template.
    task_order = sorted(by_task)
    cursor = {task: 0 for task in task_order}
    type_cursor = {task: 0 for task in task_order}
    while len(hard) < target_count:
        progressed = False
        for task in task_order:
            if len(hard) >= target_count:
                break
            group = by_task[task]
            if cursor[task] >= len(group):
                continue
            source = group[cursor[task]]
            cursor[task] += 1
            desired = type_order[type_cursor[task] % len(type_order)]
            type_cursor[task] += 1
            if append(source, desired):
                progressed = True
                continue
            for fallback in type_order:
                if fallback == "number_swap" and desired != "number_swap":
                    continue
                if append(source, fallback):
                    progressed = True
                    break
        if not progressed:
            break

    # If the pool of result-bearing V claims is just short of 31, allow a
    # second, different controlled flaw from a high-risk source.
    if len(hard) < target_count:
        for source in [r for group in by_task.values() for r in group]:
            if len(hard) >= target_count:
                break
            for desired in ("entity_swap", "number_swap", "dataset_swap"):
                if append(source, desired, allow_reuse=True):
                    break

    # assign non-revealing IDs after the last natural ID per task
    next_index: dict[str, int] = {}
    for record in natural:
        suffix = int(str(record["claim_id"]).rsplit(":", 1)[-1])
        next_index[record["task_id"]] = max(next_index.get(record["task_id"], 0), suffix)
    for record in hard:
        next_index[record["task_id"]] = next_index.get(record["task_id"], 0) + 1
        record["claim_id"] = f"w3b:n:{record['task_id']}:{next_index[record['task_id']]:02d}"
    return hard[:target_count]


def _write_sheet_with_labels(claims: list[dict], path: Path) -> None:
    """Same columns as the v1 sheet, with reused natural labels prefilled."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as fh:
        writer = csv.writer(fh, lineterminator="\n")
        writer.writerow(
            [
                "claim_id", "layer", "mode", "claim_text", "source_title",
                "evidence_text", "context_before", "context_sentence",
                "context_after", "risk_tags", "label", "notes",
            ]
        )
        for claim in claims:
            writer.writerow(
                [
                    claim["claim_id"],
                    claim["layer"],
                    claim["report_mode"],
                    claim["claim_text"],
                    claim["source_title"],
                    claim["evidence_text"],
                    b.hb._csv_cell(claim.get("context_before")),
                    b.hb._csv_cell(claim.get("context_sentence")),
                    b.hb._csv_cell(claim.get("context_after")),
                    ",".join(claim["risk_tags"]),
                    claim.get("user_label", ""),
                    claim.get("user_notes", ""),
                ]
            )


def write_hard_markdown(claims: list[dict], path: Path) -> None:
    lines = [
        "# P3c v3 修订版：32 条新 hard case 标注表",
        "",
        "> 这 32 条是新增的文本 hard case。28 条 natural 已复用你第一遍的标签，不需要重标。",
        "> 只按 claim 与所引 evidence 判断，不使用论文常识补全。",
        "> 标签：`supported` / `partial` / `unsupported` / `unclear`。",
        "",
    ]
    for claim in claims:
        lines.extend(
            [
                f"## {claim['claim_id']}",
                "",
                f"- source: {claim['source_title']}",
                f"- claim: {claim['claim_text']}",
                f"- evidence: {claim['evidence_text']}",
                "",
            ]
        )
        context = " ".join(
            str(claim.get(key, "") or "")
            for key in ("context_before", "context_sentence", "context_after")
        ).strip()
        if context:
            lines.extend([f"- context: {context}", ""])
        lines.extend(["label:", "", "notes:", "", "---", ""])
    path.write_text("\n".join(lines), encoding="utf-8")


def write_review_v2(claims: list[dict]) -> None:
    lines = [
        "# P3c Held-out v3.1 复核表（表/图 null 已移出文本层）",
        "",
        "> V=100 保持逐字短路层；N=60 文本层 = 29 natural（复用第一遍标签）+ 31 新 hard case。",
        "> 表/图证据单独进 `figure_table.json`，标 `null`，不计入 N 门禁。",
        "",
        "| claim_id | layer | slice | claim | source | label |",
        "|---|---|---|---|---|---|",
    ]
    for claim in claims:
        text = " ".join(str(claim["claim_text"]).split())
        if len(text) > 96:
            text = text[:95].rstrip() + "…"
        src = " ".join(str(claim["source_title"]).split())
        if len(src) > 38:
            src = src[:37].rstrip() + "…"
        lines.append(
            "| {id} | {layer} | {slice} | {text} | {src} | {label} |".format(
                id=claim["claim_id"],
                layer=claim["layer"],
                slice=claim.get("slice", ""),
                text=text.replace("|", "/"),
                src=src.replace("|", "/"),
                label=claim.get("user_label", "") or "待标",
            )
        )
    lines.extend(
        [
            "",
            "## 规则",
            "",
            "1. 只按 claim 与所引 evidence 判断，不按论文常识或外部知识补全。",
            "2. natural 的标签已复用；如你认为第一遍有误，可在 notes 写，但不要改 canonical 文件。",
            "3. hard case 的 `hardcase_type` 不在标注表显示；按文本本身判断即可。",
            "4. 表/图证据的 `null` 是“不可由文本判官判断”，不是“证据缺失”。",
            "",
        ]
    )
    (OUT_DIR / "annotation_review_v2.md").write_text("\n".join(lines), encoding="utf-8")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("command", choices=["analyze", "build"])
    args = parser.parse_args(argv)
    packet = load_packet()
    labels = load_labels()
    null_ids = {cid for cid, payload in labels.items() if payload.get("label") == "null"}
    add_kind(packet["claims"], null_ids)
    summary = count_summary(packet["claims"], labels)
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    if args.command == "analyze":
        return 0

    # archive the v1 packet before replacing it
    v1 = OUT_DIR / "packet_v1.json"
    if not v1.exists():
        shutil.copyfile(OUT_DIR / "packet.json", v1)

    text = [c for c in packet["claims"] if c["evidence_kind"] == "text"]
    table = [c for c in packet["claims"] if c["evidence_kind"] == "table_figure"]
    v_text = [c for c in text if c["layer"] == "V"]
    v_selected = b._take_balanced(v_text, 100)
    for record in v_selected:
        record["slice"] = "text_verbatim"
    v_selected_ids = {c["claim_id"] for c in v_selected}

    natural = [
        c for c in text
        if c["layer"] == "N" and c.get("slice") == "natural"
    ]
    hard = make_hardcases(v_text, v_selected_ids, natural, 60 - len(natural))

    # user may have labelled a natural claim; reuse it by source id
    for record in natural:
        record["slice"] = "natural"
        old = labels.get(record["claim_id"], {})
        record["user_label"] = old.get("label", "")
        record["user_notes"] = old.get("notes", "")
    for record in hard:
        record["user_label"] = ""
        record["user_notes"] = ""

    n_claims = natural + hard
    if len(n_claims) != 60:
        raise SystemExit(f"N must be 60, got {len(n_claims)} (natural={len(natural)}, hard={len(hard)})")
    table_claims = []
    for record in table:
        record = dict(record)
        # Remove the unnatural universal prefix even from null table claims;
        # the table itself is the scope, not a generic task family.
        text = re.sub(
            r"^For every (?:image restoration task|dataset and degradation type),?\s*",
            "",
            str(record["claim_text"]),
            flags=re.IGNORECASE,
        )
        record["claim_text"] = text[0].upper() + text[1:] if text else text
        record["label"] = "null"
        record["slice"] = "table_figure"
        table_claims.append(record)

    claims = v_selected + n_claims
    packet_claims = [
        {k: v for k, v in claim.items() if k not in {"user_label", "user_notes"}}
        for claim in claims
    ]
    payload = {
        "schema": "report-citation-support-heldout-v3.1",
        "scope": (
            "text-supported report-level claim vs printed evidence; table/figure "
            "claims are null and inventoried separately with page screenshots"
        ),
        "target": {"V": 100, "N": 60, "N_natural": len(natural), "N_hardcase": len(hard)},
        "claims": sorted(packet_claims, key=lambda c: (c["layer"], c["task_id"], c["claim_id"])),
        "figure_table": sorted(table_claims, key=lambda c: c["claim_id"]),
    }
    (OUT_DIR / "packet.json").write_text(
        json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    (OUT_DIR / "figure_table.json").write_text(
        json.dumps({"schema": "p3c-heldout-v3-table-figure", "claims": table_claims}, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )

    # N sheet: natural labels reused (shown), new hard cases empty
    _write_sheet_with_labels(n_claims, OUT_DIR / "annotation_sheet_n_v2.csv")
    hard_only = [c for c in n_claims if c.get("slice") == "hardcase"]
    _write_sheet_with_labels(hard_only, OUT_DIR / "annotation_sheet_h_v2.csv")
    write_hard_markdown(hard_only, OUT_DIR / "annotation_sheet_h_v2.md")
    write_review_v2(n_claims)
    (OUT_DIR / "labels_user_v3_reused.json").write_text(
        json.dumps(
            {
                "schema": "p3c-heldout-v3-reused-labels",
                "source": "labels_user_v3.json",
                "labels": {
                    c["claim_id"]: {
                        "label": c.get("user_label", ""),
                        "notes": c.get("user_notes", ""),
                        "slice": c.get("slice", ""),
                    }
                    for c in natural
                },
            },
            ensure_ascii=False,
            indent=2,
            sort_keys=True,
        )
        + "\n",
        encoding="utf-8",
    )

    summary_v2 = {
        "schema": "p3c-heldout-v3.1-build",
        "packet_sha256": __import__("hashlib").sha256((OUT_DIR / "packet.json").read_bytes()).hexdigest(),
        "selected": {"V": len(v_selected), "N": len(n_claims), "N_natural": len(natural), "N_hardcase": len(hard), "table_figure": len(table_claims)},
        "N_label_counts": dict(sorted(Counter(c.get("user_label", "") for c in n_claims).items())),
        "hardcase_types": dict(sorted(Counter(c["hardcase_type"] for c in hard).items())),
        "natural_label_counts": dict(sorted(Counter(c.get("user_label", "") for c in natural).items())),
        "table_figure_by_task": dict(sorted(Counter(c["task_id"] for c in table_claims).items())),
    }
    (OUT_DIR / "build_summary_v2.json").write_text(json.dumps(summary_v2, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(summary_v2, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
