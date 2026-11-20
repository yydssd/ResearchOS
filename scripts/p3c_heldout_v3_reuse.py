"""v3.2: reuse the 24 already-labelled text hard cases from the first pass.

The user's first-pass md has 60 N labels, not just the 29 natural ones.  This
script keeps the 24 text hard cases whose labels exist, drops only the 6 table
hard cases (now `null`), and adds 7 fresh text hard cases to reach N=60.
Only the 7 fresh cases need new labels.
"""

from __future__ import annotations

import csv
import hashlib
import json
from collections import Counter
from pathlib import Path

OUT = Path("D:/ResearchOS/docs/evaluation/p3c_heldout_v3")


def load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def write_sheet(claims: list[dict], path: Path) -> None:
    with path.open("w", encoding="utf-8", newline="") as fh:
        writer = csv.writer(fh, lineterminator="\n")
        writer.writerow(
            [
                "claim_id", "layer", "mode", "claim_text", "source_title",
                "evidence_text", "context_before", "context_sentence",
                "context_after", "risk_tags", "label", "notes",
            ]
        )
        for c in claims:
            writer.writerow(
                [
                    c["claim_id"], c["layer"], c["report_mode"], c["claim_text"],
                    c["source_title"], c["evidence_text"],
                    c.get("context_before", ""), c.get("context_sentence", ""),
                    c.get("context_after", ""), ",".join(c.get("risk_tags", [])),
                    c.get("user_label", ""), c.get("user_notes", ""),
                ]
            )


def write_md(claims: list[dict], path: Path, title: str) -> None:
    lines = [f"# {title}", "", "标签：`supported` / `partial` / `unsupported` / `unclear`", ""]
    for c in claims:
        lines.extend(
            [
                f"## {c['claim_id']}",
                "",
                f"- source: {c['source_title']}",
                f"- claim: {c['claim_text']}",
                f"- evidence: {c['evidence_text']}",
                f"- label: {c.get('user_label', '') or '待标'}",
                f"- notes: {c.get('user_notes', '')}",
                "",
                "---",
                "",
            ]
        )
    path.write_text("\n".join(lines), encoding="utf-8")


def main() -> int:
    v1 = load(OUT / "packet_v1.json")
    v3 = load(OUT / "packet.json")
    old = load(OUT / "labels_user_v3.json")["labels"]

    old_n = [c for c in v1["claims"] if c["layer"] == "N"]
    natural = [
        dict(c) for c in old_n
        if c.get("slice") == "natural"
        and old.get(c["claim_id"], {}).get("label") != "null"
    ]
    old_h = [
        dict(c) for c in old_n
        if c.get("slice") == "hardcase"
        and old.get(c["claim_id"], {}).get("label") != "null"
    ]
    print("natural", len(natural), "old_text_hard", len(old_h))
    print("old_hard_labels", dict(sorted(Counter(old[c["claim_id"]]["label"] for c in old_h).items())))

    for c in natural + old_h:
        label = old.get(c["claim_id"], {})
        c["user_label"] = label.get("label", "")
        c["user_notes"] = label.get("notes", "")

    # Fresh hard cases: use the v3.1 pool, but avoid evidence already used by
    # the retained old hard cases and avoid duplicate claim text.
    old_evidence = {c["evidence_id"] for c in old_h}
    old_text = {" ".join(str(c["claim_text"]).split()).lower() for c in old_h}
    pool = [
        c for c in v3["claims"]
        if c["layer"] == "N" and c.get("slice") == "hardcase"
        and c["evidence_id"] not in old_evidence
        and " ".join(str(c["claim_text"]).split()).lower() not in old_text
    ]
    print("fresh pool", len(pool), dict(sorted(Counter(c["task_id"] for c in pool).items())))

    # Prefer one fresh case per task, then fill; keep number/entity/scope mix.
    fresh: list[dict] = []
    for task in sorted({c["task_id"] for c in pool}):
        candidates = [c for c in pool if c["task_id"] == task]
        candidates.sort(key=lambda c: (-int(c.get("risk_score", 0)), c["claim_id"]))
        fresh.append(dict(candidates[0]))
    for c in sorted(pool, key=lambda c: (-int(c.get("risk_score", 0)), c["claim_id"])):
        if len(fresh) >= 7:
            break
        if all(c["claim_id"] != x["claim_id"] for x in fresh):
            fresh.append(dict(c))
    fresh = fresh[:7]
    if len(fresh) != 7:
        raise SystemExit(f"fresh hard cases must be 7, got {len(fresh)}")

    # Renumber fresh cases after the highest retained N id per task.
    max_suffix: dict[str, int] = {}
    for c in natural + old_h:
        task = c["task_id"]
        suffix = int(str(c["claim_id"]).rsplit(":", 1)[-1])
        max_suffix[task] = max(max_suffix.get(task, 0), suffix)
    for c in fresh:
        task = c["task_id"]
        max_suffix[task] = max_suffix.get(task, 0) + 1
        c["claim_id"] = f"w3b:n:{task}:{max_suffix[task]:02d}"
        c["user_label"] = ""
        c["user_notes"] = ""

    n_claims = natural + old_h + fresh
    if len(n_claims) != 60:
        raise SystemExit(f"N must be 60, got {len(n_claims)}")

    v_claims = [dict(c) for c in v3["claims"] if c["layer"] == "V"]
    table_claims = [dict(c) for c in v3.get("figure_table", [])]
    for c in table_claims:
        c["label"] = "null"
        c["slice"] = "table_figure"

    packet_claims = [
        {k: v for k, v in c.items() if k not in {"user_label", "user_notes"}}
        for c in v_claims + n_claims
    ]
    payload = {
        "schema": "report-citation-support-heldout-v3.2",
        "scope": (
            "text-supported report-level claim vs printed evidence; table/figure "
            "claims are null and inventoried separately with page screenshots"
        ),
        "target": {"V": 100, "N": 60, "N_natural": 29, "N_reused_hardcase": 24, "N_fresh_hardcase": 7},
        "claims": sorted(packet_claims, key=lambda c: (c["layer"], c["task_id"], c["claim_id"])),
        "figure_table": sorted(table_claims, key=lambda c: c["claim_id"]),
    }
    (OUT / "packet.json").write_text(
        json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )

    write_sheet(n_claims, OUT / "annotation_sheet_n_v3.csv")
    write_sheet(fresh, OUT / "annotation_sheet_new7.csv")
    write_md(fresh, OUT / "annotation_sheet_new7.md", "P3c v3.2：7 条新增 hard case")
    write_md(n_claims, OUT / "annotation_review_v3.md", "P3c v3.2 N 层复核表（53 条已复用，7 条待标）")

    summary = {
        "schema": "p3c-heldout-v3.2-build",
        "packet_sha256": hashlib.sha256((OUT / "packet.json").read_bytes()).hexdigest(),
        "selected": {
            "V": len(v_claims),
            "N": len(n_claims),
            "N_natural": len(natural),
            "N_reused_hardcase": len(old_h),
            "N_fresh_hardcase": len(fresh),
            "table_figure": len(table_claims),
        },
        "n_labels": dict(sorted(Counter(c.get("user_label", "") for c in n_claims).items())),
        "reused_hardcase_labels": dict(sorted(Counter(c.get("user_label", "") for c in old_h).items())),
        "fresh_hardcase_types": dict(sorted(Counter(c.get("hardcase_type", "") for c in fresh).items())),
    }
    (OUT / "build_summary_v3.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    (OUT / "labels_user_v3_reused_all.json").write_text(
        json.dumps(
            {
                "source": "labels_user_v3.json",
                "labels": {
                    c["claim_id"]: {
                        "label": c.get("user_label", ""),
                        "notes": c.get("user_notes", ""),
                        "slice": c.get("slice", ""),
                    }
                    for c in natural + old_h
                },
            },
            ensure_ascii=False,
            indent=2,
            sort_keys=True,
        )
        + "\n",
        encoding="utf-8",
    )
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
