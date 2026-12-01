# -*- coding: utf-8 -*-
"""评分：30 条 v2 规则重测（CAL2 id）。

可移植版：不再把根目录写死为 `D:\\ResearchOS\\reports\\p3c-human-blind-v35`。
默认从仓库里的 `reports/p3c-human-blind-v35` 派生；也可用 `--base` 指向
另一个 checkout / 冻结输入副本。

用法：
  python score_calibration30_v2.py --answers calibration/v2/CAL2_answers.json
  python score_calibration30_v2.py --base /path/to/p3c-human-blind-v35 \
      --answers /path/to/AG2/CAL2_answers.json --out-dir /tmp/out

过线口径（v3.6-final，2026-11-29；rev3.2 2026-11-30）：
  - 只对 **context 基准 rev3.1/rev3.2** 判过线；对旧 retest 的一致率仅作诊断列。
  - κ >= 0.6；已知 D1 三例（HB-036/043/054）全部 unsupported；cannot_determine <= 8。
  - 缺基准、缺 sheet_sha256、缺 paper_read/fact_card、作答不全，均直接报错。
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from collections import Counter
from pathlib import Path

LABELS = ("supported", "partial", "unsupported", "cannot_determine")
L = LABELS


def default_base() -> Path:
    env = os.environ.get("ROS_P3C_BASE")
    if env:
        return Path(env)
    # 本文件可能在 docs/.../v36_protocol（仓库派生）或 reports/p3c...（历史副本）。
    here = Path(__file__).resolve()
    if len(here.parents) >= 5:
        repo = here.parents[4]
        candidate = repo / "reports" / "p3c-human-blind-v35"
        if candidate.exists():
            return candidate
    return here.parent


def kappa(pairs):
    n = len(pairs)
    if not n:
        return 0.0
    obs = sum(1 for a, b in pairs if a == b) / n
    ca, cb = Counter(a for a, _ in pairs), Counter(b for _, b in pairs)
    pe = sum(ca[l] * cb[l] for l in L) / (n * n)
    return (obs - pe) / (1 - pe) if pe < 1 else 0.0


def fail(msg: str):
    raise SystemExit(f"ERROR: {msg}")


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--base", default=str(default_base()),
                    help="p3c-human-blind-v35 根目录（含 calibration/、agents/）")
    ap.add_argument("--answers", required=True)
    ap.add_argument("--v1-answers", default=None,
                    help="可选：第一遍人工作答，仅用于重复一致诊断")
    ap.add_argument("--out-dir", default=None, help="输出目录，默认 base/calibration/v2")
    a = ap.parse_args()

    base = Path(a.base).resolve()
    v2 = base / "calibration" / "v2"
    v1dir = base / "calibration"
    key2_path = v2 / "calibration30_v2_key.json"
    rev3_path = v2 / "_v36_expect_rev3.json"
    if not key2_path.exists():
        fail(f"missing key file: {key2_path}")
    if not rev3_path.exists():
        fail(f"missing context baseline: {rev3_path}（必须先用 rev3.1，不能回退旧口径）")

    key2 = json.loads(key2_path.read_text(encoding="utf-8"))
    key_ids = {it["cal_id"] for it in key2.get("items", [])}
    if len(key_ids) != 30:
        fail(f"key must contain 30 CAL2 items, got {len(key_ids)}")

    rev = json.loads(rev3_path.read_text(encoding="utf-8"))
    rev_ver = str(rev.get("version", ""))
    if not rev_ver.startswith(("rev3.1", "rev3.2")):
        fail(f"context baseline must be rev3.1 or rev3.2, got {rev_ver!r}")
    rev3 = rev.get("items", {})
    if set(rev3) != key_ids:
        fail("context baseline items do not match the 30 CAL2 ids")

    ans_path = Path(a.answers).resolve()
    ans = json.loads(ans_path.read_text(encoding="utf-8"))
    answers = ans.get("answers")
    if not isinstance(answers, dict):
        fail("answers JSON has no 'answers' object")

    sheet = ans.get("sheet_sha256")
    if not sheet:
        fail("missing sheet_sha256: 作答必须带表哈希，否则无法确认是在同一张表上作答")
    if sheet != key2.get("subset_sheet_sha256"):
        fail("sheet_sha256 mismatch: answers were made on another sheet")

    got = {cid: v.get("label") for cid, v in answers.items() if isinstance(v, dict)}
    missing = sorted(key_ids - set(got))
    extra = sorted(set(got) - key_ids)
    if missing or extra or len(got) != 30:
        fail(f"incomplete answers: {len(got)}/30, missing={missing[:6]}, extra={extra[:6]}")

    bad_labels = sorted(cid for cid, lab in got.items() if lab not in LABELS)
    if bad_labels:
        fail(f"unknown label(s): {bad_labels[:6]}")

    # SOP 交付材料：每条必须有全文预读记录与 fact card；rule_step 必须是 1–6。
    missing_paper, missing_card, bad_step, missing_card_file = [], [], [], []
    for cid, v in answers.items():
        if cid not in key_ids:
            continue
        if v.get("paper_read") is not True:
            missing_paper.append(cid)
        fc = v.get("fact_card")
        if not fc:
            missing_card.append(cid)
        elif isinstance(fc, str):
            p = Path(fc)
            if not p.is_absolute():
                p = ans_path.parent / p
            if not p.exists():
                missing_card_file.append(cid)
        step = v.get("rule_step")
        if not isinstance(step, int) or not 1 <= step <= 6:
            bad_step.append(cid)
    if missing_paper:
        fail(f"missing paper_read=true: {missing_paper[:6]}")
    if missing_card:
        fail(f"missing fact_card: {missing_card[:6]}")
    if missing_card_file:
        fail(f"fact_card file not found (relative to answers): {missing_card_file[:6]}")
    if bad_step:
        fail(f"rule_step must be 1..6: {bad_step[:6]}")

    cd = sum(1 for lab in got.values() if lab == "cannot_determine")
    if cd > 8:
        fail(f"cannot_determine={cd} > 8")

    v1 = {}
    if a.v1_answers:
        v1p = Path(a.v1_answers)
        if not v1p.is_absolute():
            v1p = base / v1p
        if not v1p.exists():
            fail(f"missing v1 answers: {v1p}")
        v1 = json.loads(v1p.read_text(encoding="utf-8")).get("answers", {})

    hb1 = {it["cal_id"]: it["blind_id"] for it in key2["items"]}
    lab1 = {hb1[c]: v.get("label") for c, v in v1.items() if isinstance(v, dict) and v.get("label")}

    rows = []
    for it in key2["items"]:
        cid, hb = it["cal_id"], it["blind_id"]
        row = {"cal_id": cid, "hb": hb, "role": it["role"], "human2": got[cid],
               "human1": lab1.get(hb, ""), "consensus": it["consensus"],
               "llm_tri_agent": it["llm_tri_agent"], "retest": it["retest"],
               "v36_expect": rev3[cid]}
        rows.append(row)

    def stats(rs, ref):
        p = [(r[ref], r["human2"]) for r in rs]
        return {"n": len(p), "agree": sum(1 for x, y in p if x == y),
                "rate": round(sum(1 for x, y in p if x == y) / len(p), 4),
                "kappa": round(kappa(p), 4)}

    entity_trio = {hb: next(r["human2"] for r in rows if r["hb"] == hb)
                   for hb in ("HB-036", "HB-043", "HB-054")}
    d1_errors = sum(1 for v in entity_trio.values() if v != "unsupported")
    context_stats = stats(rows, "v36_expect")
    reasons = []
    if context_stats["kappa"] < 0.6:
        reasons.append(f"context κ {context_stats['kappa']:.4f} < 0.6")
    if d1_errors:
        reasons.append(f"known D1 errors {d1_errors}/3 != 0")
    if cd > 8:
        reasons.append(f"cannot_determine {cd} > 8")
    passed = not reasons

    out = {
        "schema": "ros-calibration30-v2-score-2",
        "base": str(base),
        "v36_expect_version": rev_ver,
        "v36_expect_definition": "rev3.1/rev3.2 context 基准：用户标签 + owner 采纳 AI/规则裁决；非纯人工盲标",
        "v36_expect_note": "详见 calibration/v2/adjudication/adjudication_13_sp_final.md",
        "answers": str(ans_path),
        "answers_sha256": hashlib.sha256(ans_path.read_bytes()).hexdigest(),
        "sheet_sha256": key2["subset_sheet_sha256"],
        "n": 30,
        "human_dist": dict(Counter(r["human2"] for r in rows)),
        "delivery": {"paper_read": len(rows) - len(missing_paper),
                     "fact_card": len(rows) - len(missing_card) - len(missing_card_file),
                     "cannot_determine": cd},
        "overall": {g: stats(rows, g) for g in
                    ("consensus", "llm_tri_agent", "retest", "v36_expect")},
        "disputed_17": {g: stats([r for r in rows if r["role"] == "disputed"], g)
                        for g in ("consensus", "llm_tri_agent", "retest", "v36_expect")},
        "anchors_13": {g: stats([r for r in rows if r["role"] == "anchor"], g)
                       for g in ("consensus", "llm_tri_agent", "retest", "v36_expect")},
        "repeat_vs_pass1": stats(rows, "human1") if v1 else None,
        "entity_trio": entity_trio,
        "gate": {"criteria": "context κ>=0.6; known D1 errors=0; cannot_determine<=8",
                 "context_kappa": context_stats["kappa"],
                 "retest_kappa_diagnostic": stats(rows, "retest")["kappa"],
                 "d1_errors": d1_errors, "cannot_determine": cd,
                 "passed": passed, "reasons": reasons},
        "rows": rows,
    }
    out_dir = Path(a.out_dir).resolve() if a.out_dir else v2
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "calibration30_v2_score.json").write_text(
        json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")

    md = ["# 30 条 v2 规则重测 · 评分\n",
          f"- 基准：`{rev_ver}`（`claim = evidence + context`）",
          f"- 作答：`{ans_path.name}`（sha `{out['answers_sha256'][:16]}…`）",
          f"- 分布：{out['human_dist']}",
          f"- 交付材料：paper_read {out['delivery']['paper_read']}/30；fact_card {out['delivery']['fact_card']}/30；cannot_determine {cd}/30\n",
          "## 一、过线判定（只看 context 基准）\n",
          f"- context κ：**{context_stats['kappa']:.4f}**（阈值 ≥ 0.6）",
          f"- 已知 D1 三例：{3 - d1_errors}/3 判 unsupported（要求 3/3）",
          f"- cannot_determine：{cd}/30（阈值 ≤ 8）",
          f"- **结论：{'PASS' if passed else 'FAIL'}**" +
          (f"（{'; '.join(reasons)}）" if reasons else ""),
          f"- 旧口径诊断：对 retest κ {out['gate']['retest_kappa_diagnostic']:.4f}（**不用于过线**）\n",
          "## 二、总体（30 条）\n", "| 参考 | 一致 | 一致率 | κ |", "|---|---:|---:|---:|"]
    for g, s in out["overall"].items():
        tag = "（诊断）" if g == "retest" else ""
        md.append(f"| {g}{tag} | {s['agree']}/{s['n']} | {s['rate']:.4f} | {s['kappa']:.4f} |")
    if out["repeat_vs_pass1"]:
        md += ["", f"与第一遍（v1，同一人）重复一致：{out['repeat_vs_pass1']['agree']}/30，"
                   f"κ {out['repeat_vs_pass1']['kappa']}\n"]
    md += ["## 三、争议 17 条\n", "| 参考 | 一致 | κ |", "|---|---:|---:|"]
    for g, s in out["disputed_17"].items():
        md.append(f"| {g} | {s['agree']}/{s['n']} | {s['kappa']:.4f} |")
    md += ["", "## 四、锚点 13 条\n", "| 参考 | 一致 | κ |", "|---|---:|---:|"]
    for g, s in out["anchors_13"].items():
        md.append(f"| {g} | {s['agree']}/{s['n']} | {s['kappa']:.4f} |")
    md += ["", "## 五、与 v3.6 规则基准不符的条目\n",
           "| CAL2 | HB | 人 | 规则基准 | retest | 第一遍 |", "|---|---|---|---|---|---|"]
    for r in rows:
        if r["human2"] != r["v36_expect"]:
            md.append(f"| {r['cal_id']} | {r['hb']} | {r['human2']} | {r['v36_expect']} | "
                      f"{r['retest']} | {r['human1']} |")
    md += ["", "## 六、判读\n",
           f"- `v36_expect` 基准版本：`{rev_ver}`（任务定义 claim = evidence + context）。",
           "- 过线只对 context 基准；retest 是 evidence-only 旧口径，仅作诊断列。",
           "- 若出现 D1 实体错，说明全文预读/fact card 没被真正执行；先修流程，不调门槛。"]
    (out_dir / "calibration30_v2_score.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print(json.dumps({"v36_expect_version": rev_ver,
                      "gate": out["gate"], "overall": out["overall"]},
                     ensure_ascii=False))


if __name__ == "__main__":
    main()
