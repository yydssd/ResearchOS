"""Score the human blind adjudication of P3 context load-bearing disagreements.

Input is the filled `context_load_bearing_blind_review.md` (12 A/B disagreement
items, no A/B labels shown to the reviewer).  Human verdicts are yes/no/unclear;
a reviewer may also write `partial` in the reason line with no box checked,
which is kept as its own verdict and never folded into yes/no.

This is adjudication of disagreement items only, not an independent blind
sample of all claims; it cannot upgrade `report_citation_support` or the P8
gate.
"""

from __future__ import annotations

import argparse
import json
import re
from collections import Counter
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_DIR = REPO_ROOT / "reports" / "p8-closeout-p3-context" / "context-review"
DEFAULT_REVIEW = DEFAULT_DIR / "context_load_bearing_blind_review.md"
DEFAULT_A = DEFAULT_DIR / "context_labels.json"
DEFAULT_B = DEFAULT_DIR / "context_labels_b.json"
DEFAULT_COMPARE = DEFAULT_DIR / "context_compare.json"
DEFAULT_OUT = DEFAULT_DIR / "context_human_score.json"
VERDICTS = ("yes", "no", "unclear", "partial")

_BLOCK_RE = re.compile(r"^### \d+\. `(?P<cid>[^`]+)`\s*$", re.MULTILINE)
_VERDICT_RE = re.compile(
    r"^- \*\*你的裁决\*\*：(?P<line>.*)$", re.MULTILINE
)
_BOX_RE = re.compile(r"\[(?P<mark>[^\]]*)\]\s*(?P<label>yes|no|unclear)")
_REASON_RE = re.compile(r"^- \*\*理由（可选）\*\*：(?P<reason>.*)$", re.MULTILINE)


def _read_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def _labels_from(path: Path) -> dict[str, dict[str, object]]:
    payload = _read_json(path)
    labels = payload.get("labels")
    if not isinstance(labels, dict):
        raise ValueError(f"{path}: no labels mapping")
    return {str(k): dict(v) for k, v in labels.items()}


def parse_blind_review(text: str) -> list[dict[str, str]]:
    """Extract claim_id/verdict/reason from the filled review markdown."""
    matches = list(_BLOCK_RE.finditer(text))
    if not matches:
        raise ValueError("no review items found")
    rows: list[dict[str, str]] = []
    for i, m in enumerate(matches):
        end = matches[i + 1].start() if i + 1 < len(matches) else len(text)
        block = text[m.start() : end]
        cid = m.group("cid")
        vm = _VERDICT_RE.search(block)
        if vm is None:
            raise ValueError(f"{cid}: missing verdict line")
        checked = [
            box.group("label")
            for box in _BOX_RE.finditer(vm.group("line"))
            if box.group("mark").strip()
        ]
        rm = _REASON_RE.search(block)
        reason = rm.group("reason").strip() if rm else ""
        if len(checked) > 1:
            raise ValueError(f"{cid}: multiple boxes checked: {checked}")
        if checked:
            verdict = checked[0]
        elif re.search(r"\bpartial\b", reason):
            verdict = "partial"
        else:
            raise ValueError(f"{cid}: no verdict (no box checked, no partial reason)")
        rows.append({"claim_id": cid, "verdict": verdict, "reason": reason})
    return rows


def score_human(
    human_rows: list[dict[str, str]],
    labels_a: dict[str, dict[str, object]],
    labels_b: dict[str, dict[str, object]],
    expected_ids: list[str],
    *,
    agreed_yes: int | None = None,
    total_claims: int | None = None,
) -> dict[str, object]:
    human = {row["claim_id"]: row for row in human_rows}
    if len(human) != len(human_rows):
        raise ValueError("duplicate claim id in human rows")
    missing = sorted(set(expected_ids) - set(human))
    extra = sorted(set(human) - set(expected_ids))
    if missing or extra:
        raise ValueError(
            f"human/disagreement id mismatch: missing={missing[:5]} extra={extra[:5]}"
        )
    items = []
    for cid in expected_ids:
        verdict = human[cid]["verdict"]
        if verdict not in VERDICTS:
            raise ValueError(f"{cid}: unknown verdict {verdict!r}")
        la = str(labels_a[cid]["load_bearing"])
        lb = str(labels_b[cid]["load_bearing"])
        items.append(
            {
                "claim_id": cid,
                "A": la,
                "B": lb,
                "human": verdict,
                "reason": human[cid]["reason"],
                "A_matches_human": la == verdict,
                "B_matches_human": lb == verdict,
            }
        )
    n = len(items)
    binary_items = [it for it in items if it["human"] in ("yes", "no")]
    nb = len(binary_items)
    dist = Counter(it["human"] for it in items)
    result: dict[str, object] = {
        "schema": "p3-context-load-bearing-human-v1",
        "n": n,
        "human_distribution": {v: dist.get(v, 0) for v in VERDICTS},
        "A_exact_matches": sum(1 for it in items if it["A_matches_human"]),
        "B_exact_matches": sum(1 for it in items if it["B_matches_human"]),
        "A_exact_agreement": sum(1 for it in items if it["A_matches_human"]) / n
        if n
        else 0.0,
        "B_exact_agreement": sum(1 for it in items if it["B_matches_human"]) / n
        if n
        else 0.0,
        "binary_n": nb,
        "A_binary_matches": sum(1 for it in binary_items if it["A_matches_human"]),
        "B_binary_matches": sum(1 for it in binary_items if it["B_matches_human"]),
        "A_binary_agreement": sum(1 for it in binary_items if it["A_matches_human"]) / nb
        if nb
        else 0.0,
        "B_binary_agreement": sum(1 for it in binary_items if it["B_matches_human"]) / nb
        if nb
        else 0.0,
        "items": items,
        "status": "HUMAN_ADJUDICATED_DISAGREEMENTS_ONLY",
        "note": (
            "Human verdicts cover only the A/B load-bearing disagreement items; "
            "the 22 agreement items were not independently re-reviewed. This is "
            "adjudication, not a full blind human sample, and does not change "
            "report_citation_support or the P8 gate."
        ),
    }
    if agreed_yes is not None and total_claims is not None:
        result["adjudicated_overlay"] = {
            "total_claims": total_claims,
            "agreed_yes": agreed_yes,
            "adjudicated_yes": agreed_yes + dist.get("yes", 0),
            "adjudicated_partial": dist.get("partial", 0),
            "adjudicated_no_or_unclear": total_claims
            - agreed_yes
            - dist.get("yes", 0)
            - dist.get("partial", 0),
            "caveat": (
                "Overlay assumes the A/B-agreed items keep their labels; the "
                "human only adjudicated disagreements. Descriptive only."
            ),
        }
    return result


def render_markdown(result: dict[str, object]) -> str:
    dist = result["human_distribution"]
    lines = [
        "# P3 context load-bearing 人工盲裁评分",
        "",
        f"- **样本**：{result['n']} 条 A/B load-bearing 分歧（人工盲裁，不见 A/B 标签）",
        f"- **状态**：**{result['status']}**，只裁决分歧项，不是全量独立人工盲标，也不是 citation support",
        f"- **人工分布**：yes {dist['yes']} / no {dist['no']} / partial {dist['partial']} / unclear {dist['unclear']}",
        f"- **A 与人工完全一致**：{result['A_exact_matches']}/{result['n']}（{result['A_exact_agreement']:.4f}）",
        f"- **B 与人工完全一致**：{result['B_exact_matches']}/{result['n']}（{result['B_exact_agreement']:.4f}）",
        f"- **二分类（剔除 partial/unclear，n={result['binary_n']}）**：A {result['A_binary_matches']}/{result['binary_n']}（{result['A_binary_agreement']:.4f}）、B {result['B_binary_matches']}/{result['binary_n']}（{result['B_binary_agreement']:.4f}）",
        "",
        "## 逐条裁决",
        "",
        "| claim | A | B | 人工 | A=人工 | B=人工 | 理由 |",
        "|---|---|---|---|---|---|---|",
    ]
    for it in result["items"]:
        lines.append(
            f"| `{it['claim_id']}` | {it['A']} | {it['B']} | **{it['human']}** | "
            f"{'✓' if it['A_matches_human'] else '✗'} | "
            f"{'✓' if it['B_matches_human'] else '✗'} | {it['reason'] or '—'} |"
        )
    overlay = result.get("adjudicated_overlay")
    if overlay:
        lines += [
            "",
            "## 裁决回填后的描述性口径（overlay）",
            "",
            f"- 全部 {overlay['total_claims']} 条中：A/B 一致 yes {overlay['agreed_yes']} 条 + 人工裁决 yes {dist['yes']} 条 = **load-bearing yes {overlay['adjudicated_yes']}**；partial {overlay['adjudicated_partial']}；no/unclear {overlay['adjudicated_no_or_unclear']}。",
            f"- {overlay['caveat']}",
        ]
    lines += [
        "",
        "## 边界",
        "",
        "- 人工只盲裁了 12 条分歧；22 条 A/B 一致项未经独立人工复核，overlay 只是描述性回填。",
        "- `partial` 是人工新增的中间裁决，不折算成 yes/no；二分类一致率剔除后仅作敏感性口径。",
        "- 本评分不改变 `report_citation_support`（仍 `NOT_MEASURED`）与 P8 gate（仍 `PARTIAL`）。",
    ]
    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--review", type=Path, default=DEFAULT_REVIEW)
    parser.add_argument("--labels-a", type=Path, default=DEFAULT_A)
    parser.add_argument("--labels-b", type=Path, default=DEFAULT_B)
    parser.add_argument("--compare", type=Path, default=DEFAULT_COMPARE)
    parser.add_argument("--packet", type=Path, default=DEFAULT_DIR / "context_packet.json")
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    args = parser.parse_args(argv)

    rows = parse_blind_review(args.review.read_text(encoding="utf-8"))
    labels_a = _labels_from(args.labels_a)
    labels_b = _labels_from(args.labels_b)
    compare = _read_json(args.compare)
    expected_ids = [str(x) for x in compare["load_bearing_disagreement_ids"]]
    packet = _read_json(args.packet)
    claims = packet["claims"]
    agreed_yes = sum(
        1
        for c in claims
        if str(labels_a[str(c["claim_id"])]["load_bearing"]) == "yes"
        and str(labels_b[str(c["claim_id"])]["load_bearing"]) == "yes"
    )
    result = score_human(
        rows,
        labels_a,
        labels_b,
        expected_ids,
        agreed_yes=agreed_yes,
        total_claims=len(claims),
    )
    args.out.parent.mkdir(parents=True, exist_ok=True)
    labels_path = args.out.parent / "context_human_labels.json"
    labels_path.write_text(
        json.dumps(
            {
                "schema": "p3-context-load-bearing-human-labels-v1",
                "annotator": "user",
                "blind_to_model_labels": True,
                "labels": {row["claim_id"]: row for row in rows},
            },
            ensure_ascii=False,
            indent=2,
            sort_keys=True,
        )
        + "\n",
        encoding="utf-8",
    )
    args.out.write_text(
        json.dumps(result, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    md_path = args.out.with_suffix(".md")
    md_path.write_text(render_markdown(result), encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))
    print(f"wrote {labels_path}, {args.out} and {md_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
