"""Build a blind human-review page for the P1 full-text citation-support packet.

The page contains 30 claims sampled from the official v1 175-claim packet:
- all non-``supported`` claims not already exposed by the 16-claim audit;
- supported claims stratified by system and task;
- no model label, no system name, and no original item id in the HTML.

The private key is written separately so the page itself stays blind.  Full
parsed paper text is embedded in the HTML; PDF sources also carry a page link
when the evidence sentence can be located in the PDF.

Run from the repository root with the project Python:
    python scripts/build_p1_human_review.py
"""

from __future__ import annotations

import hashlib
import json
import re
import sys
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from judge_p1_support_fulltext import build_groups  # noqa: E402

OUT_DIR = ROOT / "reports" / "full-paper-test-llm" / "p1-human-review"
HTML_OUT = OUT_DIR / "p1_human_review.html"
KEY_OUT = OUT_DIR / "private_key.json"
SAMPLE_OUT = OUT_DIR / "private_sample_manifest.json"

BATCH_ID = "p1-fulltext-human-30-v1"
SEED = "2026-11-24-p1-human-review"
SYSTEM_TARGET = {"ROS": 11, "BA": 10, "BB": 9}
LABEL_PATH = ROOT / "reports" / "full-paper-test-llm" / "p1-support-fulltext" / "labels_a_v6.json"
A_V2_PATH = ROOT / "reports" / "full-paper-test-llm" / "p1-support-fulltext" / "labels_a_v2.json"
AUDIT_PATH = (
    ROOT
    / "reports"
    / "full-paper-test-llm"
    / "p1-support-fulltext"
    / "spotcheck-changes"
    / "change_audit_verdicts.json"
)

SYSTEM_NAMES = {"ROS": "ResearchOS", "BA": "Baseline A", "BB": "Baseline B"}


def _read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def _stable_key(item_id: str) -> str:
    return hashlib.sha256((SEED + item_id).encode("utf-8")).hexdigest()


def _allocate(candidates: list[str], n: int) -> list[str]:
    """Pick n candidates, spread as evenly as possible across task ids."""
    by_task: dict[str, list[str]] = defaultdict(list)
    for item in candidates:
        by_task[item.split(":")[2]].append(item)
    tasks = sorted(by_task)
    if n > len(candidates):
        raise ValueError(f"asked for {n} claims, only {len(candidates)} available")
    base, rem = divmod(n, len(tasks))
    chosen: list[str] = []
    for i, task in enumerate(tasks):
        want = base + (1 if i < rem else 0)
        ranked = sorted(by_task[task], key=_stable_key)
        chosen.extend(ranked[:want])
    return chosen


def _select(labels: dict[str, str], excluded: set[str]) -> list[str]:
    available = [item for item in labels if item not in excluded]
    boundary = [item for item in available if labels[item] != "supported"]
    selected: list[str] = list(boundary)
    for system, target in SYSTEM_TARGET.items():
        already = [item for item in selected if item.split(":")[0] == system]
        need = target - len(already)
        if need <= 0:
            continue
        supported = [
            item
            for item in available
            if item.split(":")[0] == system and labels[item] == "supported"
        ]
        selected.extend(_allocate(supported, need))
    if len(selected) != sum(SYSTEM_TARGET.values()):
        raise ValueError(f"sample size {len(selected)} != {sum(SYSTEM_TARGET.values())}")
    if len(set(selected)) != len(selected):
        raise ValueError("duplicate items in sample")
    return sorted(selected, key=_stable_key)


def _norm_ws(value: str) -> str:
    return re.sub(r"\s+", " ", value).strip().lower()


def _pdf_page(path: Path, evidence: str, claim: str) -> int | None:
    """Best-effort page number for a PDF source, used only for the file link."""
    try:
        import fitz  # type: ignore
    except Exception:
        return None
    try:
        doc = fitz.open(path)
    except Exception:
        return None
    needles = []
    for value in (evidence, claim):
        value = _norm_ws(value)
        if len(value) >= 20:
            needles.append(value[:120])
    try:
        for pno in range(len(doc)):
            text = _norm_ws(doc[pno].get_text("text"))
            for needle in needles:
                if needle in text:
                    return pno + 1
    except Exception:
        return None
    finally:
        doc.close()
    return None


def _table_like(claim: str, evidence: str) -> bool:
    text = f"{claim} {evidence}"
    if re.search(r"\b(?:table|figure|fig(?:ure)?)\b", text, re.IGNORECASE):
        return True
    if re.search(r"\b(?:dB|PSNR|SSIM|LPIPS|FID|MAE|MSE)\b|%", text, re.IGNORECASE):
        return True
    return len(re.findall(r"\d+(?:\.\d+)?", text)) >= 3


def build_payload() -> tuple[dict[str, Any], dict[str, Any]]:
    groups = build_groups()
    labels = _read_json(LABEL_PATH)["labels"]
    labels_v2 = _read_json(A_V2_PATH)["labels"]
    audit = _read_json(AUDIT_PATH)
    excluded = {str(item["item_id"]) for item in audit["items"]}

    claim_map: dict[str, dict[str, Any]] = {}
    group_map: dict[str, dict[str, Any]] = {}
    for group in groups:
        for claim in group["claims"]:
            item = str(claim["item_id"])
            claim_map[item] = claim
            group_map[item] = group

    sample = _select(labels, excluded)

    sources: dict[str, dict[str, Any]] = {}
    html_claims: list[dict[str, Any]] = []
    key_items: list[dict[str, Any]] = []
    for index, item in enumerate(sample, start=1):
        claim = claim_map[item]
        group = group_map[item]
        source_text = str(group["source_text"])
        source_key = hashlib.sha256(source_text.encode("utf-8")).hexdigest()[:12]
        if source_key not in sources:
            local_path = next(
                (
                    str(candidate.get("source_local_path") or "")
                    for candidate in group["claims"]
                    if candidate.get("source_local_path")
                ),
                str(claim.get("source_local_path") or ""),
            )
            suffix = Path(local_path).suffix.lower() if local_path else ""
            page = None
            if suffix == ".pdf" and local_path:
                page = _pdf_page(Path(local_path), str(claim["evidence_text"]), str(claim["claim_text"]))
            uri = ""
            if local_path:
                try:
                    path = Path(local_path)
                    if not path.is_absolute():
                        path = ROOT / path
                    uri = path.as_uri()
                except ValueError:
                    uri = ""
                if page:
                    uri = f"{uri}#page={page}"
            sources[source_key] = {
                "source_id": f"S{len(sources) + 1:02d}",
                "title": group["source_title"],
                "task_id": group["task_id"],
                "text": source_text,
                "local_path": local_path,
                "kind": suffix.lstrip(".") or "text",
                "page": page,
                "uri": uri,
            }

        anon_id = f"P{index:02d}"
        claim_text = str(claim["claim_text"])
        evidence_text = str(claim["evidence_text"])
        evidence_equals_claim = _norm_ws(claim_text) == _norm_ws(evidence_text)
        html_claims.append(
            {
                "anon_id": anon_id,
                "source_id": sources[source_key]["source_id"],
                "task_id": group["task_id"],
                "section": str(claim.get("section") or ""),
                "claim_text": claim_text,
                "evidence_text": evidence_text,
                "evidence_equals_claim": evidence_equals_claim,
                "table_like": _table_like(claim_text, evidence_text),
            }
        )
        key_items.append(
            {
                "anon_id": anon_id,
                "item_id": item,
                "system": claim["system"],
                "task_id": group["task_id"],
                "source_title": group["source_title"],
                "ai_label_a_v6": labels.get(item),
                "ai_label_a_v2": labels_v2.get(item),
                "evidence_equals_claim": evidence_equals_claim,
                "table_like": html_claims[-1]["table_like"],
            }
        )

    payload = {
        "schema": "p1-human-review-packet-v1",
        "batch_id": BATCH_ID,
        "generated_at": datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds"),
        "instruction": "独立盲标；不显示模型标签与系统名。按 claim 与所引证据句判定，必要时打开完整论文核对。",
        "n_claims": len(html_claims),
        "n_sources": len(sources),
        "sources": list(sources.values()),
        "claims": html_claims,
        "design": {
            "boundary_items": "all non-supported items not already exposed by the 16-claim audit",
            "supported_items": "stratified by system and task, deterministic hash order",
            "excluded_audit_items": len(excluded),
        },
    }
    key = {
        "schema": "p1-human-review-private-key-v1",
        "batch_id": BATCH_ID,
        "generated_at": payload["generated_at"],
        "note": "Do not open before completing the review; this file reveals model labels.",
        "labels_source": str(LABEL_PATH.relative_to(ROOT)),
        "items": key_items,
    }
    return payload, key


HTML_TEMPLATE = r"""<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>P1 全文盲标复核 · 30 条</title>
<style>
  :root {
    --ink: #17202a;
    --muted: #667085;
    --line: #d8dee8;
    --paper: #f6f3ec;
    --card: #fffdf8;
    --accent: #1f4e79;
    --accent-2: #b45f06;
    --good: #18794e;
    --warn: #9a6700;
    --bad: #b42318;
    --soft: #eef2f7;
    --shadow: 0 18px 42px rgba(25, 35, 50, 0.10);
  }
  * { box-sizing: border-box; }
  body {
    margin: 0;
    color: var(--ink);
    background:
      radial-gradient(circle at 8% 0%, rgba(31,78,121,.10), transparent 34rem),
      linear-gradient(180deg, #fbfaf6 0%, var(--paper) 100%);
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", "Microsoft YaHei", "PingFang SC", sans-serif;
    line-height: 1.55;
  }
  .top {
    position: sticky; top: 0; z-index: 20;
    display: flex; gap: 28px; justify-content: space-between; align-items: flex-start;
    padding: 20px 32px 18px;
    background: rgba(251,250,246,.94);
    border-bottom: 1px solid var(--line);
    backdrop-filter: blur(12px);
  }
  .eyebrow { font-size: 11px; letter-spacing: .18em; color: var(--accent); font-weight: 700; }
  h1 { margin: 4px 0 4px; font-size: 25px; letter-spacing: -.02em; }
  h1 span { color: var(--accent-2); }
  .sub { margin: 0; color: var(--muted); font-size: 13px; max-width: 760px; }
  .progress-box { min-width: 280px; padding-top: 6px; }
  .progress-row { display: flex; justify-content: space-between; align-items: center; font-size: 12px; color: var(--muted); }
  .progress-row strong { color: var(--ink); font-size: 19px; }
  .bar { height: 8px; border-radius: 999px; background: #e4e8ee; overflow: hidden; margin: 8px 0 10px; }
  .bar i { display: block; height: 100%; width: 0; background: linear-gradient(90deg, var(--accent), #4f81ad); transition: width .25s ease; }
  .top-actions { display: flex; gap: 8px; align-items: center; }
  .btn {
    appearance: none; border: 1px solid var(--line); background: #fff; color: var(--ink);
    border-radius: 10px; padding: 8px 12px; font-size: 12px; cursor: pointer;
  }
  .btn:hover { border-color: #aeb8c6; }
  .btn.primary { background: var(--accent); border-color: var(--accent); color: #fff; }
  .btn.ghost { background: transparent; }
  .reviewer { border: 1px solid var(--line); border-radius: 10px; padding: 8px 10px; font: inherit; font-size: 12px; width: 150px; background: #fff; }
  main {
    max-width: 1500px; margin: 0 auto; padding: 22px 30px 60px;
    display: grid; grid-template-columns: minmax(0, 1.05fr) minmax(420px, .95fr); gap: 22px;
    align-items: start;
  }
  .claim-card {
    background: var(--card); border: 1px solid var(--line); border-radius: 18px;
    box-shadow: var(--shadow); padding: 24px 26px 20px; min-height: 580px;
  }
  .meta { display: flex; flex-wrap: wrap; gap: 7px; align-items: center; margin-bottom: 14px; }
  .pill { font-size: 11px; color: var(--muted); background: var(--soft); border-radius: 999px; padding: 4px 9px; }
  .pill.dark { color: #fff; background: var(--accent); font-weight: 700; letter-spacing: .06em; }
  .pill.warn { color: var(--warn); background: #fdf1d6; }
  .paper { font-size: 12px; color: var(--muted); margin: 0 0 20px; }
  .block { margin: 18px 0; }
  .label { font-size: 11px; letter-spacing: .12em; color: var(--accent); font-weight: 700; margin-bottom: 7px; }
  .claim-text { font-size: 20px; line-height: 1.55; margin: 0; font-weight: 600; }
  .evidence {
    background: #f4f7fb; border-left: 4px solid var(--accent); border-radius: 0 12px 12px 0;
    padding: 14px 16px; color: #344054; font-size: 14px;
  }
  .evidence .label { color: #4f81ad; }
  .echo-warn {
    margin-top: 10px; border: 1px solid #eed7a8; background: #fff8e6; color: #6f5316;
    border-radius: 10px; padding: 10px 12px; font-size: 12px; line-height: 1.5;
  }
  blockquote { margin: 0; font-family: Georgia, "Times New Roman", "Songti SC", serif; font-size: 15px; }
  .actions { display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 8px; margin: 22px 0 12px; }
  .judge {
    border: 1px solid var(--line); border-radius: 12px; background: #fff; padding: 11px 10px;
    cursor: pointer; text-align: left; min-height: 66px;
  }
  .judge strong { display: block; font-size: 13px; margin-bottom: 3px; }
  .judge small { color: var(--muted); font-size: 11px; line-height: 1.35; }
  .judge.active.supported { border-color: var(--good); background: #e9f6ef; }
  .judge.active.partial { border-color: var(--warn); background: #fdf4df; }
  .judge.active.unsupported { border-color: var(--bad); background: #fdecea; }
  .judge.active.unclear { border-color: #667085; background: #eff1f4; }
  textarea {
    width: 100%; min-height: 62px; resize: vertical; border: 1px solid var(--line); border-radius: 10px;
    padding: 10px 12px; font: inherit; font-size: 13px; background: #fff; color: var(--ink);
  }
  .nav { display: flex; align-items: center; justify-content: space-between; margin-top: 16px; gap: 10px; }
  .nav .counter { color: var(--muted); font-size: 12px; }
  details { margin-top: 18px; color: var(--muted); font-size: 12px; }
  details summary { cursor: pointer; color: var(--accent); }
  details ul { margin: 8px 0 0 18px; padding: 0; }
  .source-panel {
    position: sticky; top: 112px; max-height: calc(100vh - 132px); overflow: auto;
    background: #fff; border: 1px solid var(--line); border-radius: 18px; box-shadow: var(--shadow);
    display: none;
  }
  .source-panel.open { display: block; }
  .source-head { position: sticky; top: 0; z-index: 2; background: #fff; padding: 16px 18px 10px; border-bottom: 1px solid #edf0f4; }
  .source-title { font-weight: 700; font-size: 13px; line-height: 1.45; padding-right: 28px; }
  .source-tools { display: flex; gap: 8px; align-items: center; flex-wrap: wrap; margin-top: 9px; }
  .source-tools .btn { padding: 6px 9px; }
  .close-source { position: absolute; right: 12px; top: 12px; border: 0; background: transparent; font-size: 20px; cursor: pointer; color: var(--muted); }
  .source-text {
    white-space: pre-wrap; padding: 16px 18px 30px; font-family: Georgia, "Times New Roman", "Songti SC", serif;
    font-size: 13px; line-height: 1.62; color: #28323f;
  }
  .source-text mark { background: #fff0a6; padding: 1px 2px; border-radius: 3px; scroll-margin-top: 110px; }
  .empty-source { padding: 24px 18px; color: var(--muted); font-size: 13px; }
  .toast {
    position: fixed; left: 50%; bottom: 26px; transform: translateX(-50%) translateY(10px);
    background: #17202a; color: #fff; padding: 9px 14px; border-radius: 999px; font-size: 12px;
    opacity: 0; pointer-events: none; transition: all .2s ease; z-index: 40;
  }
  .toast.show { opacity: 1; transform: translateX(-50%) translateY(0); }
  @media (max-width: 1050px) {
    .top { flex-direction: column; gap: 12px; padding: 16px 18px; }
    .progress-box { width: 100%; min-width: 0; }
    main { grid-template-columns: 1fr; padding: 16px 14px 40px; }
    .claim-card { min-height: 0; padding: 20px 18px; }
    .source-panel { position: fixed; inset: 0; z-index: 30; max-height: none; border-radius: 0; }
    .actions { grid-template-columns: repeat(2, minmax(0, 1fr)); }
    .judge { min-height: 60px; }
    .reviewer { width: 100%; }
  }
</style>
</head>
<body>
<header class="top">
  <div>
    <div class="eyebrow">P1 · CITATION SUPPORT · HUMAN BLIND REVIEW</div>
    <h1>全文盲标复核 <span>30 条</span></h1>
    <p class="sub">每条 claim 都附所引证据句和完整解析论文。页面不显示模型标签、系统名和原始 claim ID；claim 可由 context + evidence 构成，证据句与 claim 相同按保守口径可直接判 supported。数值/表格/图注类请打开原始文件核对版面。目录里的 `private_*.json` 含模型标签，审阅前不要打开。</p>
  </div>
  <div class="progress-box">
    <div class="progress-row"><label>审阅者 <input id="reviewer" class="reviewer" placeholder="姓名/代号"></label><span><strong id="doneCount">0</strong> / 30</span></div>
    <div class="bar"><i id="barFill"></i></div>
    <div class="top-actions">
      <button class="btn primary" id="exportBtn">导出标注 JSON</button>
      <button class="btn ghost" id="resetBtn">重置本页</button>
    </div>
  </div>
</header>

<main class="layout">
  <section class="claim-card">
    <div class="meta">
      <span class="pill dark" id="anonId">P01</span>
      <span class="pill" id="taskId">aioir_001</span>
      <span class="pill" id="sectionPill"></span>
      <span class="pill warn" id="tablePill" style="display:none">数值/表格类</span>
    </div>
    <p class="paper" id="paperTitle"></p>

    <div class="block">
      <div class="label">CLAIM · 待判定主张</div>
      <p class="claim-text" id="claimText"></p>
    </div>

    <div class="block evidence">
      <div class="label">EVIDENCE · claim 所引证据句</div>
      <blockquote id="evidenceText"></blockquote>
      <div class="echo-warn" id="echoWarn" style="display:none">证据句与 claim 完全相同。按当前口径，这类条目可直接判 supported；请核对原文上下文是否包含范围、数值或条件限定。</div>
    </div>

    <div class="actions" id="judgeButtons">
      <button class="judge supported" data-label="supported"><strong>支持</strong><small>证据句完全蕴含 claim</small></button>
      <button class="judge partial" data-label="partial"><strong>部分支持</strong><small>只支持一部分，或范围/数值/主体有偏差</small></button>
      <button class="judge unsupported" data-label="unsupported"><strong>不支持</strong><small>证据句不蕴含，或与 claim 矛盾</small></button>
      <button class="judge unclear" data-label="unclear"><strong>无法判定</strong><small>证据或原文不足，不能下结论</small></button>
    </div>

    <textarea id="note" placeholder="备注（可选）：例如表格列、脚注、范围限定、数值不一致"></textarea>

    <div class="nav">
      <button class="btn" id="prevBtn">← 上一条</button>
      <span class="counter" id="counter">1 / 30</span>
      <button class="btn" id="nextBtn">下一条 →</button>
    </div>

    <div class="nav" style="margin-top:10px">
      <button class="btn" id="openSourceBtn">查看完整论文</button>
      <a class="btn" id="sourceFileLink" target="_blank" rel="noreferrer">打开原始文件</a>
    </div>

    <details>
      <summary>判定口径（点开）</summary>
      <ul>
        <li><b>支持</b>：证据句直接、完整地支持 claim；主体、数据集、指标、数值、方向都对得上。</li>
        <li><b>部分支持</b>：只支持一部分组件，或有范围/条件/数值/主体偏差；复合 claim 尤其要拆开看。</li>
        <li><b>不支持</b>：证据句与 claim 无关、方向相反，或原文明示该数值/比较为 incorrect。</li>
        <li><b>无法判定</b>：证据句是片段/表格残行，或全文不足以确认；不要猜。</li>
        <li>claim 可以由 context + evidence 构成；证据句与 claim 相同不是缺陷，按保守口径可直接判 <b>supported</b>，但仍核对上下文是否含范围/数值/条件限定。</li>
        <li>这是盲标：不要先看模型标签。页面只展示 claim 与所引证据句，完整论文用于核对上下文；数值/表格/图注类请点“打开原始文件”核对版面。</li>
      </ul>
    </details>
  </section>

  <aside class="source-panel" id="sourcePanel">
    <div class="source-head">
      <button class="close-source" id="closeSourceBtn" aria-label="关闭">×</button>
      <div class="source-title" id="sourceTitle"></div>
      <div class="source-tools">
        <button class="btn" id="jumpEvidenceBtn">定位证据句</button>
        <span class="pill" id="sourceKind"></span>
        <span class="pill" id="sourcePage"></span>
      </div>
    </div>
    <div class="source-text" id="sourceText"></div>
  </aside>
</main>
<div class="toast" id="toast"></div>

<script>
const DATA = __DATA__;
const STORE_KEY = "p1-human-review-v1";
const items = DATA.claims;
const sources = Object.fromEntries(DATA.sources.map(s => [s.source_id, s]));
let index = 0;
let state = loadState();

function loadState() {
  try {
    const raw = localStorage.getItem(STORE_KEY);
    if (raw) {
      const parsed = JSON.parse(raw);
      if (parsed.batch_id === DATA.batch_id) return parsed;
    }
  } catch (e) {}
  return { batch_id: DATA.batch_id, reviewer: "", labels: {}, notes: {} };
}
function saveState() {
  try { localStorage.setItem(STORE_KEY, JSON.stringify(state)); } catch (e) {}
}
function esc(value) {
  return String(value == null ? "" : value)
    .replaceAll("&", "&amp;").replaceAll("<", "&lt;").replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;").replaceAll("'", "&#39;");
}
function current() { return items[index]; }
function record(id) {
  return { label: state.labels[id] || "", note: state.notes[id] || "" };
}
function doneCount() {
  return items.filter(c => state.labels[c.anon_id]).length;
}
function toast(text) {
  const node = document.getElementById("toast");
  node.textContent = text;
  node.classList.add("show");
  setTimeout(() => node.classList.remove("show"), 1900);
}
function render() {
  const c = current();
  const source = sources[c.source_id];
  document.getElementById("anonId").textContent = c.anon_id;
  document.getElementById("taskId").textContent = c.task_id;
  document.getElementById("sectionPill").textContent = c.section || "未标章节";
  document.getElementById("sectionPill").style.display = c.section ? "" : "none";
  document.getElementById("tablePill").style.display = c.table_like ? "" : "none";
  document.getElementById("echoWarn").style.display = c.evidence_equals_claim ? "" : "none";
  document.getElementById("paperTitle").textContent = source ? source.title : "";
  document.getElementById("claimText").textContent = c.claim_text;
  document.getElementById("evidenceText").textContent = c.evidence_text;
  document.getElementById("counter").textContent = `${index + 1} / ${items.length}`;
  document.getElementById("note").value = state.notes[c.anon_id] || "";
  const r = record(c.anon_id);
  document.querySelectorAll(".judge").forEach(btn => {
    btn.classList.toggle("active", btn.dataset.label === r.label);
    btn.setAttribute("aria-pressed", btn.dataset.label === r.label ? "true" : "false");
  });
  const done = doneCount();
  document.getElementById("doneCount").textContent = done;
  document.getElementById("barFill").style.width = `${(done / items.length) * 100}%`;
  if (source) {
    document.getElementById("sourceTitle").textContent = source.title;
    document.getElementById("sourceKind").textContent = source.kind.toUpperCase();
    document.getElementById("sourcePage").textContent = source.page ? `PDF p.${source.page}` : "";
    document.getElementById("sourcePage").style.display = source.page ? "" : "none";
    const link = document.getElementById("sourceFileLink");
    if (source.uri) { link.href = source.uri; link.style.display = ""; }
    else { link.style.display = "none"; }
  }
  renderSource();
}
function normalize(value) {
  return String(value || "").replace(/\s+/g, " ").trim().toLowerCase();
}
function escapeRegex(value) {
  return String(value).replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
}
function highlight(text, evidence) {
  const raw = String(evidence || "").trim();
  for (const length of [120, 80, 50, 25]) {
    const needle = raw.slice(0, length).trim();
    if (needle.length < 12) continue;
    const pattern = new RegExp(needle.split(/\s+/).map(escapeRegex).join("\\s+"), "i");
    const match = text.match(pattern);
    if (match && match.index != null) {
      return esc(text.slice(0, match.index)) + '<mark id="evidenceMark">' + esc(match[0]) + '</mark>' + esc(text.slice(match.index + match[0].length));
    }
  }
  return esc(text);
}
function renderSource() {
  const panel = document.getElementById("sourcePanel");
  const c = current();
  const source = sources[c.source_id];
  const node = document.getElementById("sourceText");
  if (!source) { node.textContent = "无原文"; return; }
  node.innerHTML = highlight(source.text, c.evidence_text);
  if (panel.classList.contains("open")) {
    setTimeout(() => document.getElementById("evidenceMark")?.scrollIntoView({ block: "center" }), 80);
  }
}
function setLabel(label) {
  const id = current().anon_id;
  state.labels[id] = label;
  saveState();
  render();
  toast(`已记录 ${id}: ${label}`);
}
function move(delta) {
  if (document.activeElement && document.activeElement.blur) document.activeElement.blur();
  index = Math.max(0, Math.min(items.length - 1, index + delta));
  render();
  setTimeout(() => window.scrollTo(0, 0), 50);
}
function openSource() {
  document.getElementById("sourcePanel").classList.add("open");
  setTimeout(() => {
    const mark = document.getElementById("evidenceMark");
    if (mark) mark.scrollIntoView({ block: "center" });
  }, 120);
}
function closeSource() {
  document.getElementById("sourcePanel").classList.remove("open");
}
function exportPayload() {
  const labels = {};
  for (const c of items) {
    const r = record(c.anon_id);
    labels[c.anon_id] = { label: r.label || "unlabeled", note: r.note || "" };
  }
  const payload = {
    schema: "p1-human-review-labels-v1",
    batch_id: DATA.batch_id,
    reviewer: state.reviewer || "",
    exported_at: new Date().toISOString(),
    n_items: items.length,
    n_labeled: doneCount(),
    labels
  };
  const blob = new Blob([JSON.stringify(payload, null, 2) + "\n"], { type: "application/json" });
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = `p1_human_labels_${DATA.batch_id}.json`;
  document.body.appendChild(a);
  a.click();
  a.remove();
  snapURL(url);
  toast("已导出 JSON；把这个文件放回 P1 review 目录即可评分。");
}
function snapURL(url) { setTimeout(() => URL.revokeObjectURL(url), 1200); }

document.querySelectorAll(".judge").forEach(btn => {
  btn.addEventListener("click", () => setLabel(btn.dataset.label));
});
document.getElementById("note").addEventListener("input", event => {
  state.notes[current().anon_id] = event.target.value;
  saveState();
});
document.getElementById("reviewer").addEventListener("input", event => {
  state.reviewer = event.target.value;
  saveState();
});
document.getElementById("prevBtn").addEventListener("click", () => move(-1));
document.getElementById("nextBtn").addEventListener("click", () => move(1));
document.getElementById("openSourceBtn").addEventListener("click", openSource);
document.getElementById("closeSourceBtn").addEventListener("click", closeSource);
document.getElementById("jumpEvidenceBtn").addEventListener("click", () => {
  const mark = document.getElementById("evidenceMark");
  if (mark) mark.scrollIntoView({ behavior: "smooth", block: "center" });
  else toast("证据句未能在解析全文中逐字定位，请直接浏览原文。");
});
document.getElementById("exportBtn").addEventListener("click", exportPayload);
document.getElementById("resetBtn").addEventListener("click", () => {
  if (!confirm("确定清空本页的全部判定与备注？")) return;
  state = { batch_id: DATA.batch_id, reviewer: state.reviewer || "", labels: {}, notes: {} };
  saveState();
  render();
  toast("已重置");
});
document.addEventListener("keydown", event => {
  if (["INPUT", "TEXTAREA"].includes(event.target.tagName)) return;
  if (event.key === "1") setLabel("supported");
  if (event.key === "2") setLabel("partial");
  if (event.key === "3") setLabel("unsupported");
  if (event.key === "4") setLabel("unclear");
  if (event.key === "ArrowRight") move(1);
  if (event.key === "ArrowLeft") move(-1);
});
document.getElementById("reviewer").value = state.reviewer || "";
render();
window.scrollTo(0, 0);
</script>
</body>
</html>
"""


def main() -> None:
    payload, key = build_payload()
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    html_text = HTML_TEMPLATE.replace(
        "__DATA__",
        json.dumps(payload, ensure_ascii=False, separators=(",", ":"))
        .replace("<", "\\u003c")
        .replace(">", "\\u003e")
        .replace("&", "\\u0026"),
    )
    HTML_OUT.write_text(html_text, encoding="utf-8")
    KEY_OUT.write_text(json.dumps(key, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    SAMPLE_OUT.write_text(
        json.dumps(
            {
                "schema": "p1-human-review-sample-v1",
                "batch_id": BATCH_ID,
                "n_claims": payload["n_claims"],
                "n_sources": payload["n_sources"],
                "items": [
                    {
                        "anon_id": item["anon_id"],
                        "system": item["system"],
                        "task_id": item["task_id"],
                        "item_id": item["item_id"],
                        "ai_label_a_v6": item["ai_label_a_v6"],
                        "ai_label_a_v2": item["ai_label_a_v2"],
                        "evidence_equals_claim": item["evidence_equals_claim"],
                        "table_like": item["table_like"],
                    }
                    for item in key["items"]
                ],
            },
            ensure_ascii=False,
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )
    systems = Counter(item["system"] for item in key["items"])
    labels = Counter(item["ai_label_a_v6"] for item in key["items"])
    echoes = sum(1 for item in key["items"] if item["evidence_equals_claim"])
    print(
        json.dumps(
            {
                "html": str(HTML_OUT),
                "n_claims": payload["n_claims"],
                "n_sources": payload["n_sources"],
                "systems": dict(sorted(systems.items())),
                "ai_labels_a_v6": dict(sorted(labels.items())),
                "evidence_equals_claim": echoes,
                "bytes": HTML_OUT.stat().st_size,
            },
            ensure_ascii=False,
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
