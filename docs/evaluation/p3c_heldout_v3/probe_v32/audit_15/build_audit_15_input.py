"""Build the blind 15-claim audit input for the v3.2 gold re-audit.

Blindness rules (annotation_spec_v2 §7.1): the audit packet may contain only
claim_id, claim_text, evidence_text, source_excerpt, source_title, labels_allowed.
It must NOT carry current gold labels, candidate/proposed labels, issue types,
slice membership, hardcase_type, judge outputs or score products.

Run: python docs/evaluation/p3c_heldout_v3/probe_v32/audit_15/build_audit_15_input.py
"""
from __future__ import annotations

import json
import random
from pathlib import Path

PROBE = Path(__file__).resolve().parent.parent
OUT_DIR = Path(__file__).resolve().parent
PACKET_DIR = PROBE.parent
PACKET = PACKET_DIR / "packet.json"
CANDIDATES = PROBE / "gold_audit_v32.json"

SEED = 20261120
FIELDS = ("claim_id", "source_title", "claim_text", "evidence_text", "source_excerpt")


def main() -> int:
    packet = json.loads(PACKET.read_text(encoding="utf-8"))
    cand = json.loads(CANDIDATES.read_text(encoding="utf-8"))
    ids = [c["claim_id"] for c in cand["candidates"]]
    assert len(ids) == 15 and len(set(ids)) == 15

    by_id = {c["claim_id"]: c for c in packet["claims"]}
    rows = []
    for cid in ids:
        rec = by_id[cid]
        assert rec["layer"] == "N"
        assert rec["claim_text"].strip() and rec["evidence_text"].strip()
        rows.append({k: rec[k] for k in FIELDS})

    random.Random(SEED).shuffle(rows)

    payload = {
        "schema": "p3c-v32-audit15-blind-input-v1",
        "labels_allowed": ["supported", "partial", "unsupported"],
        "unclear_allowed_only_if": "evidence itself is truncated/unreadable; a clear "
                                   "evidence you disagree with must still be supported/partial/unsupported",
        "rule": "Judge only claim_text vs evidence_text (+ source_excerpt window). "
                "No paper common sense, no external knowledge, no inference from the "
                "topic of the paper. annotation_spec_v2 §1-§6 is the only rubric.",
        "n": len(rows),
        "claims": rows,
    }
    (OUT_DIR / "audit_15_blind.json").write_text(
        json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    lines = [
        "# P3c v3.2 — 15 条 blind audit input",
        "",
        "只读本节列出的 15 条，逐条判 `supported` / `partial` / `unsupported`。",
        "判定只看 `claim_text` 与 `evidence_text`（`source_excerpt` 是前句+当前句+后句窗口，可用于核对工作点、对比对象与脚注）。",
        "",
        "- 不得使用论文常识、外部知识、领域先验补全 evidence 没有写的事实。",
        "- `claim_text` / `evidence_text` / `source_excerpt` 一律原样引用，不得改写、不得翻译。",
        "- `unclear` 只在证据本身残缺/截断到无法核对时使用；证据清楚但不认同结论时不得用它兜底。",
        "- 判定顺序（annotation_spec_v2 §1.5）：实体/主题是否匹配（不匹配→unsupported）→ 证据是否可读（不可读→unclear）→ 条件/权衡/失效是否被覆盖（未覆盖→partial）→ 全部命中→supported。",
        "- 全称量词（all / every / any / always）在 claim 中出现而 evidence 没有同 scope 的全称 → 属于 claim 追加未被证据覆盖的范围 → `partial`。",
        "- claim 中出现的具体数值（dB、%、超参、operating point）若 evidence 与 excerpt 都没有，且无法从证据唯一对应 → 主干数值缺失 → `unsupported`。",
        "- 方法名/实体被替换（claim 写 A，evidence 写 B）→ 主干实体错位 → `unsupported`。",
        "- evidence 只是图注/表注「展示了什么」，而 claim 断言「更好/超过/有增益」→ 结果不在 evidence → `unsupported`。",
        "",
    ]
    for i, row in enumerate(rows, 1):
        lines += [
            f"## {i}. `{row['claim_id']}`",
            "",
            f"source_title: {row['source_title']}",
            "",
            "claim_text:",
            "```text",
            row["claim_text"],
            "```",
            "",
            "evidence_text:",
            "```text",
            row["evidence_text"],
            "```",
            "",
            "source_excerpt:",
            "```text",
            row["source_excerpt"],
            "```",
            "",
        ]
    (OUT_DIR / "audit_15_blind.md").write_text("\n".join(lines), encoding="utf-8")
    print(json.dumps({"n": len(rows), "ids": [r["claim_id"] for r in rows]},
                     ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
