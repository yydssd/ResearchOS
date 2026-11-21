"""Assemble the P3c held-out v3.3 packet from per-author JSONL drafts.

Inputs:  docs/evaluation/p3c_heldout_v33/work/author_{a,b,c}_claims.jsonl
         docs/evaluation/p3c_heldout_v33/work/author_{a,b,c}_figure_table.json
         docs/evaluation/p3c_heldout_v33/seeds_v33.json
Outputs: packet.json, build_summary_v33.json, annotation_sheet_n_v33.csv,
         annotation_sheet_v33.md

The script refuses to write a packet whose layer counts or hardcase quotas are
off contract; it does not repair draft content.
"""

from __future__ import annotations

import csv
import hashlib
import json
import random
import re
import string
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[1]
V33 = REPO_ROOT / "docs" / "evaluation" / "p3c_heldout_v33"
WORK = V33 / "work"

QUOTA = {
    "V": 100,
    "N": 80,
    "natural": 40,
    "hardcase": 40,
    "scope_widen": 10,
    "alias_swap": 6,
    "alias_control": 4,
    "number_swap": 8,
    "caption_or_mechanism": 6,
    "trade_off_or_condition": 6,
}

BLIND_COLUMNS = [
    "claim_id",
    "layer",
    "mode",
    "claim_text",
    "source_title",
    "evidence_text",
    "context_before",
    "context_sentence",
    "context_after",
    "risk_tags",
    "label",
    "notes",
]

_PUNCT = str.maketrans("", "", string.punctuation + "，。、；：！？“”‘’（）【】《》…—·")


def normalize(text: str) -> str:
    return re.sub(r"\s+", " ", str(text).lower().translate(_PUNCT)).strip()


def sha12(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:12]


def load_claims() -> list[dict[str, Any]]:
    claims: list[dict[str, Any]] = []
    for tag in ("a", "b", "c"):
        path = WORK / f"author_{tag}_claims.jsonl"
        if not path.exists():
            raise SystemExit(f"missing author draft: {path}")
        for lineno, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            line = line.strip()
            if not line:
                continue
            try:
                claims.append(json.loads(line))
            except json.JSONDecodeError as exc:
                raise SystemExit(f"{path}:{lineno} bad json: {exc}") from exc
    return claims


def load_figure_table() -> list[dict[str, Any]]:
    items: list[dict[str, Any]] = []
    for tag in ("a", "b", "c"):
        path = WORK / f"author_{tag}_figure_table.json"
        if not path.exists():
            raise SystemExit(f"missing figure table draft: {path}")
        data = json.loads(path.read_text(encoding="utf-8"))
        if isinstance(data, dict):
            data = data.get("items") or data.get("figure_table") or []
        for item in data:
            item.setdefault("claim_text", None)
            items.append(item)
    return items


def check_quota(claims: list[dict[str, Any]]) -> dict[str, Any]:
    layers = Counter(c.get("layer") for c in claims)
    slices = Counter(c.get("slice") for c in claims if c.get("layer") == "N")
    htypes = Counter(c.get("hardcase_type") for c in claims if c.get("slice") == "hardcase")
    got = {
        "V": layers.get("V", 0),
        "N": layers.get("N", 0),
        "natural": slices.get("natural", 0),
        "hardcase": sum(htypes.values()),
        **{k: htypes.get(k, 0) for k in QUOTA if k not in {"V", "N", "natural", "hardcase"}},
    }
    bad = {k: (got.get(k), want) for k, want in QUOTA.items() if got.get(k) != want}
    if bad:
        raise SystemExit(f"quota mismatch {bad}")
    return got


def main() -> None:
    seeds_doc = json.loads((V33 / "seeds_v33.json").read_text(encoding="utf-8"))
    seeds = seeds_doc["seeds"] if isinstance(seeds_doc, dict) else seeds_doc
    slug_order = [s["slug"] for s in seeds]

    claims = load_claims()
    fig = load_figure_table()
    check_quota(claims)

    # deterministic order: by seed order, layer V, natural, hardcase, then index
    def sort_key(c: dict[str, Any]) -> tuple:
        slug = str(c.get("task_id"))
        s_idx = slug_order.index(slug) if slug in slug_order else 99
        layer_rank = {"V": 0, "N": 1}.get(str(c.get("layer")), 2)
        slice_rank = {"text_verbatim": 0, "natural": 1, "hardcase": 2}.get(str(c.get("slice")), 3)
        return (s_idx, layer_rank, slice_rank, int(c.get("report_index", 0)), str(c.get("claim_id")))

    claims.sort(key=sort_key)

    # claim ids must be unique and evidence ids unique
    ids = [c["claim_id"] for c in claims]
    if len(set(ids)) != len(ids):
        dup = [k for k, v in Counter(ids).items() if v > 1]
        raise SystemExit(f"duplicate claim_id: {dup[:5]}")
    eids = [c["evidence_id"] for c in claims]
    if len(set(eids)) != len(eids):
        dup = [k for k, v in Counter(eids).items() if v > 1]
        raise SystemExit(f"duplicate evidence_id: {dup[:5]}")

    # cross-packet dedup
    old_paths = {
        "dev83": REPO_ROOT / "docs" / "evaluation" / "p3c_expand" / "packet.json",
        "v2": REPO_ROOT / "docs" / "evaluation" / "p3c_heldout_v2" / "packet.json",
        "v32": REPO_ROOT / "docs" / "evaluation" / "p3c_heldout_v3" / "packet.json",
    }
    overlap = {"claim": defaultdict(list), "evidence": defaultdict(list)}
    for name, path in old_paths.items():
        if not path.exists():
            continue
        old = json.loads(path.read_text(encoding="utf-8")).get("claims") or []
        old_claims = {normalize(c.get("claim_text")) for c in old if c.get("claim_text")}
        old_ev = {normalize(c.get("evidence_text")) for c in old if c.get("evidence_text")}
        for c in claims:
            if normalize(c.get("claim_text")) in old_claims:
                overlap["claim"][name].append(c["claim_id"])
            if normalize(c.get("evidence_text")) in old_ev:
                overlap["evidence"][name].append(c["claim_id"])
    if overlap["claim"] or overlap["evidence"]:
        raise SystemExit(f"cross-packet overlap: {dict(overlap['claim'])}, {dict(overlap['evidence'])}")

    per_slug = Counter(str(c.get("task_id")) for c in claims)
    per_slug_layer = Counter((str(c.get("task_id")), str(c.get("layer"))) for c in claims)

    packet = {
        "schema": "p3c-report-citation-support-heldout-v3.3",
        "scope": "text-supported report-level claim vs printed evidence; table/figure claims are null and inventoried separately with page screenshots",
        "target": {
            "V": 100,
            "N": 80,
            "N_natural": 40,
            "N_hardcase": 40,
            "hardcase_quota": {k: QUOTA[k] for k in QUOTA if k not in {"V", "N", "natural", "hardcase"}},
            "seeds": len(seeds),
        },
        "claims": claims,
        "figure_table": fig,
    }
    packet_path = V33 / "packet.json"
    packet_path.write_text(json.dumps(packet, ensure_ascii=False, indent=1), encoding="utf-8")
    packet_sha = hashlib.sha256(packet_path.read_bytes()).hexdigest()

    # blind sheet: N layer only, shuffled with fixed seed
    n_claims = [c for c in claims if c.get("layer") == "N"]
    n_claims_sorted = sorted(n_claims, key=lambda c: str(c.get("claim_id")))
    rng = random.Random(20261121)
    order = list(range(len(n_claims_sorted)))
    rng.shuffle(order)
    blind_rows = [n_claims_sorted[i] for i in order]
    blind_path = V33 / "annotation_sheet_n_v33.csv"
    with blind_path.open("w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=BLIND_COLUMNS)
        writer.writeheader()
        for c in blind_rows:
            writer.writerow(
                {
                    "claim_id": c.get("claim_id"),
                    "layer": c.get("layer"),
                    "mode": c.get("report_mode"),
                    "claim_text": c.get("claim_text"),
                    "source_title": c.get("source_title"),
                    "evidence_text": c.get("evidence_text"),
                    "context_before": c.get("context_before") or "",
                    "context_sentence": c.get("context_sentence") or "",
                    "context_after": c.get("context_after") or "",
                    "risk_tags": "|".join(c.get("risk_tags") or []),
                    "label": "",
                    "notes": "",
                }
            )

    summary = {
        "schema": "p3c-heldout-v3.3-build",
        "packet_sha256": packet_sha,
        "selected": {
            "V": 100,
            "N": 80,
            "N_natural": 40,
            "N_hardcase": 40,
            "seeds": len(seeds),
            "figure_table": len(fig),
        },
        "hardcase_types": dict(Counter(c.get("hardcase_type") for c in n_claims if c.get("slice") == "hardcase")),
        "per_slug": {slug: {"all": per_slug[slug], "V": per_slug_layer[(slug, "V")], "N": per_slug_layer[(slug, "N")]} for slug in slug_order},
        "dedup": {"claim_overlaps": {}, "evidence_overlaps": {}, "checked_against": list(old_paths)},
        "blind_sheet": {"rows": len(blind_rows), "shuffle_seed": 20261121, "sha256": hashlib.sha256(blind_path.read_bytes()).hexdigest()},
        "checks": {"quota": "exact", "unique_claim_id": True, "unique_evidence_id": True, "cross_packet_zero_overlap": True},
    }
    (V33 / "build_summary_v33.json").write_text(json.dumps(summary, ensure_ascii=False, indent=1), encoding="utf-8")

    guide = f"""# fresh v3.3 盲标说明（80 条）

本表是 held-out v3.3 的 N 层盲标表，共 **80 条**（natural 40 + hardcase 40，顺序已用固定种子打乱，不按类型聚集）。

## 怎么标

逐行读 `claim_text`（报告里的一句话），再看它引用的 `evidence_text`（论文原文），给三选一：

| 标签 | 判定 |
|---|---|
| `supported` | evidence 完全支持 claim 的实体、数值、范围与结论强度；没有夸大、没有漏掉关键限定 |
| `partial` | 主干对，但有一处实质降级：范围被放大/缩小、结论强度被抬高、限定条件或代价被省略、数值口径只对一半 |
| `unsupported` | evidence 不支持核心断言：实体/方法被换、关键数值不符、把图注或机制说成结果、claim 的主语不是这篇论文的方法 |

`notes` 可留空；有争议时写一句理由，便于复核。

## 不要做的事

- 不要参考任何"候选标签"或历史结论，本表不提供。
- 不要按行号猜类型；表里没有 slice / hardcase 类型字段。
- 不要改 `claim_text` 或 `evidence_text`，只填 `label` 和可选 `notes`。

## 冻结与顺序

- 判官 prompt（`strict-a-v5`）已在标注前冻结：sha256 `434aee46…20773591`，见 `prompt_v5_frozen.json`。
- 你标完这 80 条之后，才会跑正式判官（A v5 主判 + A V2 配对）；在此之前不产生任何正式分数。

## 表结构

`claim_id,layer,mode,claim_text,source_title,evidence_text,context_before,context_sentence,context_after,risk_tags,label,notes`

`context_sentence` 是论文里被引用/被改写的那句原文，`context_before` / `context_after` 是它的前后文；`risk_tags` 只为提示"这句来自表格/图注/权衡表述"，不指向具体缺陷类型。

## 关于原文里的排版痕迹

`evidence_text` / `context_*` 逐字保留 PDF 提取的痕迹：行尾断词连字符（如 `mod- els`、`perfor- mance`）、`ﬁ`/`ﬂ` 连字、页码断行。这是为了保真，不是拼写错误；判断时按字符如实读，不要因为断词本身改变标签。
"""
    (V33 / "annotation_sheet_v33.md").write_text(guide, encoding="utf-8")


if __name__ == "__main__":
    main()
