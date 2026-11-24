"""Build the 23-item blind adjudication packet for support disagreements.

The public sheet hides system, model and original claim ids.  The private mapping
file is written beside the packet and must not be handed to an annotator.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import html
import json
import random
from collections import Counter
from pathlib import Path
from typing import Any

REPO = Path(__file__).resolve().parents[1]
DEFAULT_ROOT = REPO / "reports" / "full-paper-test-llm" / "p1-support"
SEED = 20261123
LABELS = ("supported", "partial", "unsupported")


def _read(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def _write(path: Path, obj: object) -> None:
    path.write_text(
        json.dumps(obj, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _raw_reasons(path: Path) -> dict[str, str]:
    """Read full per-claim reasons from the raw judge jsonl, if available."""
    reasons: dict[str, str] = {}
    if not path.exists():
        return reasons
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        row = json.loads(line)
        try:
            content = json.loads(row["response_content"])
        except (KeyError, TypeError, json.JSONDecodeError):
            continue
        for item in content.get("labels", []):
            cid = item.get("claim_id")
            reason = item.get("reason")
            if cid and reason:
                reasons[str(cid)] = str(reason)
    return reasons


def _packet(
    root: Path, name: str
) -> tuple[list[dict[str, Any]], dict[str, str], dict[str, str], dict[str, str], dict[str, str]]:
    packet_root = root / name
    claims = _read(packet_root / "judge_A.json")["claims"]
    a = _read(packet_root / "judge_A_v6_labels.json")
    b = _read(packet_root / "judge_B_v2_labels.json")
    # The labels JSON truncates reasons at the parser boundary; raw jsonl keeps
    # the judge's full reason string.  Prefer raw, fall back to parsed labels.
    ra = _raw_reasons(packet_root / "judge_A_v6_raw.jsonl")
    rb = _raw_reasons(packet_root / "judge_B_v2_raw.jsonl")
    ra = {**a.get("reasons", {}), **ra}
    rb = {**b.get("reasons", {}), **rb}
    return claims, a["labels"], ra, b["labels"], rb


def build(root: Path) -> dict[str, Any]:
    items: list[dict[str, Any]] = []
    mapping: dict[str, Any] = {}
    for system, folder in (("ResearchOS", "ros-packet"), ("Baseline A", "baseline_a"), ("Baseline B", "baseline_b")):
        claims, la, ra, lb, rb = _packet(root, folder)
        for claim in claims:
            cid = str(claim["claim_id"])
            if la[cid] == lb[cid]:
                continue
            items.append(
                {
                    "claim_id": cid,
                    "system": system,
                    "task_id": claim["task_id"],
                    "run_id": claim["run_id"],
                    "claim_text": claim["claim_text"],
                    "evidence_text": claim["evidence_text"],
                    "source_title": claim["source_title"],
                    "section": claim.get("section", ""),
                    "source_excerpt": claim["source_excerpt"],
                    "a_v6_label": la[cid],
                    "a_v2_label": lb[cid],
                    "a_v6_reason": ra.get(cid, ""),
                    "a_v2_reason": rb.get(cid, ""),
                }
            )

    if not items:
        raise ValueError("no disagreements")
    rng = random.Random(SEED)
    rng.shuffle(items)
    for index, item in enumerate(items, 1):
        blind = f"CSD-{index:03d}"
        # Hide which profile is judge 1 vs judge 2.
        if rng.random() < 0.5:
            item["label_1"], item["reason_1"] = item["a_v6_label"], item["a_v6_reason"]
            item["label_2"], item["reason_2"] = item["a_v2_label"], item["a_v2_reason"]
            item["_profile_1"], item["_profile_2"] = "a_v6", "a_v2"
        else:
            item["label_1"], item["reason_1"] = item["a_v2_label"], item["a_v2_reason"]
            item["label_2"], item["reason_2"] = item["a_v6_label"], item["a_v6_reason"]
            item["_profile_1"], item["_profile_2"] = "a_v2", "a_v6"
        item["blind_id"] = blind
        mapping[blind] = {
            "claim_id": item.pop("claim_id"),
            "system": item.pop("system"),
            "task_id": item.pop("task_id"),
            "run_id": item.pop("run_id"),
            "profile_1": item.pop("_profile_1"),
            "profile_2": item.pop("_profile_2"),
            "a_v6_label": item.pop("a_v6_label"),
            "a_v2_label": item.pop("a_v2_label"),
            "a_v6_reason": item.pop("a_v6_reason"),
            "a_v2_reason": item.pop("a_v2_reason"),
        }

    pairs = Counter(f"{item['label_1']}/{item['label_2']}" for item in items)
    public = {
        "schema": "p1-support-disagreement-v1",
        "status": "AWAITING_ADJUDICATION",
        "labels_allowed": list(LABELS),
        "blind_to_system": True,
        "blind_to_profile": True,
        "seed": SEED,
        "count": len(items),
        "pair_distribution": dict(sorted(pairs.items())),
        "items": items,
    }
    _write(root / "support_disagreements.json", public)
    _write(root / "support_disagreements_mapping.json", mapping)

    csv_path = root / "support_disagreements.csv"
    with csv_path.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(
            handle,
            fieldnames=[
                "blind_id",
                "claim_text",
                "evidence_text",
                "source_title",
                "section",
                "source_excerpt",
                "label_1",
                "reason_1",
                "label_2",
                "reason_2",
                "adjudicated_label",
                "notes",
            ],
        )
        writer.writeheader()
        for item in items:
            writer.writerow({key: item.get(key, "") for key in writer.fieldnames})

    blind_path = root / "support_disagreements_blind.csv"
    with blind_path.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(
            handle,
            fieldnames=[
                "blind_id",
                "claim_text",
                "evidence_text",
                "source_title",
                "section",
                "source_excerpt",
                "label",
                "notes",
            ],
        )
        writer.writeheader()
        for item in items:
            writer.writerow(
                {
                    "blind_id": item["blind_id"],
                    "claim_text": item["claim_text"],
                    "evidence_text": item["evidence_text"],
                    "source_title": item["source_title"],
                    "section": item.get("section", ""),
                    "source_excerpt": item["source_excerpt"],
                    "label": "",
                    "notes": "",
                }
            )
    return public


def esc(value: object) -> str:
    return html.escape(str(value), quote=True)


def label_class(value: str) -> str:
    return {"supported": "sup", "partial": "par", "unsupported": "uns"}.get(value, "unk")


def build_html(public: dict[str, Any]) -> str:
    cards = []
    for item in public["items"]:
        cards.append(
            f"""
      <article class="card" data-id="{esc(item['blind_id'])}" data-label1="{esc(item['label_1'])}" data-label2="{esc(item['label_2'])}">
        <div class="card-top">
          <span class="bid">{esc(item['blind_id'])}</span>
          <span class="pair"><b class="{label_class(item['label_1'])}">{esc(item['label_1'])}</b><i>vs</i><b class="{label_class(item['label_2'])}">{esc(item['label_2'])}</b></span>
        </div>
        <div class="block"><div class="k">claim</div><p class="claim">{esc(item['claim_text'])}</p></div>
        <div class="block"><div class="k">cited evidence</div><p class="ev">{esc(item['evidence_text'])}</p></div>
        <div class="block"><div class="k src">source excerpt · {esc(item['source_title'])}</div><p class="ex">{esc(item['source_excerpt'])}</p></div>
        <div class="why">
          <div><span class="who">判官甲</span><span class="tag {label_class(item['label_1'])}">{esc(item['label_1'])}</span><p>{esc(item['reason_1'])}</p></div>
          <div><span class="who">判官乙</span><span class="tag {label_class(item['label_2'])}">{esc(item['label_2'])}</span><p>{esc(item['reason_2'])}</p></div>
        </div>
        <div class="choices">
          <label><input type="radio" name="label-{esc(item['blind_id'])}" value="supported"> supported</label>
          <label><input type="radio" name="label-{esc(item['blind_id'])}" value="partial"> partial</label>
          <label><input type="radio" name="label-{esc(item['blind_id'])}" value="unsupported"> unsupported</label>
        </div>
        <textarea class="notes" rows="2" placeholder="notes（可选；分歧理由或边界说明）"></textarea>
      </article>"""
        )

    return f"""<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>引用支持 · 异议裁决 23 条</title>
<link rel="stylesheet" href="https://miaoda.feishu.cn/fonts/css2?family=Noto+Serif+SC:wght@400;600;700;900&family=Noto+Sans+SC:wght@300;400;500;700&family=IBM+Plex+Mono:wght@400;500&display=swap">
<style>
:root {{ --paper:#f4efe5; --paper-2:#fbf8f1; --ink:#20251f; --ink-2:#4d544d; --muted:#737a72; --line:#d9d1c2; --teal:#116354; --rust:#a94f30; --gold:#b98636; --serif:"Noto Serif SC","Songti SC",serif; --sans:"Noto Sans SC","PingFang SC","Microsoft YaHei",sans-serif; --mono:"IBM Plex Mono",ui-monospace,Menlo,Consolas,monospace; }}
* {{ box-sizing:border-box; }}
body {{ margin:0; background:radial-gradient(1200px 600px at 85% -10%, #e5ddd0 0%, transparent 60%), linear-gradient(180deg,#f7f2e9 0%, #f1ebdf 100%); color:var(--ink); font-family:var(--sans); line-height:1.65; font-size:15px; }}
.wrap {{ width:min(1180px, calc(100% - 48px)); margin:0 auto; padding:44px 0 60px; }}
.eyebrow {{ font-family:var(--mono); letter-spacing:.16em; font-size:11px; color:var(--teal); text-transform:uppercase; }}
h1 {{ font-family:var(--serif); font-size:clamp(36px,5vw,62px); line-height:1.12; letter-spacing:-.03em; margin:18px 0 14px; }}
h1 em {{ color:var(--teal); font-style:normal; }}
.dek {{ max-width:900px; color:var(--ink-2); font-size:16px; margin:0 0 20px; }}
.guide {{ display:grid; grid-template-columns:repeat(3,1fr); gap:12px; margin:20px 0 24px; }}
.guide div {{ background:var(--paper-2); border:1px solid var(--line); padding:12px 14px; font-size:13px; }}
.guide h3 {{ margin:0 0 5px; font-family:var(--serif); font-size:16px; }}
.guide p {{ margin:0; color:var(--ink-2); }}
.toolbar {{ position:sticky; top:0; z-index:10; display:flex; align-items:center; gap:14px; flex-wrap:wrap; background:rgba(244,239,229,.94); backdrop-filter:blur(6px); border-top:1px solid var(--line); border-bottom:1px solid var(--line); padding:10px 0; margin:0 0 22px; }}
.progress {{ font-family:var(--mono); font-size:12px; color:var(--ink-2); }}
.btn {{ appearance:none; border:1px solid var(--teal); background:var(--teal); color:#fff; border-radius:4px; padding:7px 13px; font:inherit; font-size:13px; cursor:pointer; }}
.btn.ghost {{ background:transparent; color:var(--teal); }}
.btn:disabled {{ opacity:.45; cursor:not-allowed; }}
.status {{ font-size:12px; color:var(--muted); }}
.grid {{ display:grid; grid-template-columns:1fr 1fr; gap:18px; }}
.card {{ background:var(--paper-2); border:1px solid var(--line); padding:16px 18px 14px; break-inside:avoid; }}
.card-top {{ display:flex; align-items:center; justify-content:space-between; gap:10px; border-bottom:1px solid var(--line); padding-bottom:8px; margin-bottom:10px; }}
.bid {{ font-family:var(--mono); font-size:12px; color:var(--rust); letter-spacing:.08em; }}
.pair {{ font-family:var(--mono); font-size:10px; display:flex; gap:7px; align-items:center; }}
.pair i {{ color:var(--muted); font-style:normal; }}
.pair b {{ font-weight:500; padding:2px 6px; border-radius:3px; }}
b.sup, .tag.sup {{ background:#dcece5; color:#0f594b; }}
b.par, .tag.par {{ background:#f2e8d2; color:#735c2c; }}
b.uns, .tag.uns {{ background:#f6ddd4; color:#8a3d27; }}
b.unk, .tag.unk {{ background:#e5e1d8; color:#555; }}
.block {{ margin:0 0 9px; }}
.k {{ font-family:var(--mono); font-size:10px; letter-spacing:.12em; color:var(--muted); text-transform:uppercase; margin-bottom:3px; }}
.claim {{ margin:0; font-family:var(--serif); font-size:17px; line-height:1.5; }}
.ev {{ margin:0; font-size:13px; color:#33433c; background:#f4efe5; border-left:3px solid var(--teal); padding:7px 9px; }}
.ex {{ margin:0; font-size:12px; color:var(--ink-2); background:#f6f1e7; border:1px solid #e7dfd1; padding:7px 9px; max-height:150px; overflow:auto; }}
.why {{ display:grid; grid-template-columns:1fr 1fr; gap:8px; margin:10px 0; }}
.why > div {{ background:#f7f2e8; border:1px solid #e4dccd; padding:7px 8px; }}
.who {{ font-family:var(--mono); font-size:10px; color:var(--muted); }}
.tag {{ font-family:var(--mono); font-size:10px; padding:1px 5px; border-radius:3px; margin-left:5px; }}
.why p {{ margin:5px 0 0; font-size:12px; color:var(--ink-2); }}
.choices {{ display:flex; gap:14px; flex-wrap:wrap; margin:8px 0 4px; }}
.choices label {{ font-size:13px; cursor:pointer; }}
.choices input {{ margin-right:4px; }}
.notes {{ width:100%; resize:vertical; border:1px solid var(--line); background:#fff; color:var(--ink); padding:6px 8px; font:inherit; font-size:12px; border-radius:3px; }}
.footer {{ margin-top:40px; padding-top:16px; border-top:1px solid var(--line); font-size:12px; color:var(--muted); display:flex; justify-content:space-between; gap:20px; }}
@media (max-width:900px) {{
  .wrap {{ width:min(100% - 28px, 760px); padding-top:24px; }}
  .grid, .guide, .why {{ grid-template-columns:1fr; }}
  h1 {{ font-size:clamp(32px,9vw,48px); }}
}}
</style>
</head>
<body>
<div class="wrap">
  <div class="eyebrow">P1 · citation support · blind adjudication · 23 items</div>
  <h1>异议裁决：<em>23 条</em></h1>
  <p class="dek">两路判官在 175 条报告 claim 中有 23 条不一致。系统、模型、原始 claim id 已隐藏；每条给两个标签和理由，你只选 supported / partial / unsupported。</p>
  <div class="guide">
    <div><h3>supported</h3><p>实体、数值、范围与结论强度都被 evidence 完整支持，没有夸大或漏限定。</p></div>
    <div><h3>partial</h3><p>主干对，但范围、条件、代价或强度有一处实质降级；数字只对一半也归这里。</p></div>
    <div><h3>unsupported</h3><p>核心断言不被 evidence 支持：实体/方法被换、关键数值不符、把机制说成结果。</p></div>
  </div>
  <div class="toolbar">
    <span class="progress"><b id="done">0</b>/23 已裁决</span>
    <button class="btn" id="export" type="button">导出裁决 CSV</button>
    <button class="btn ghost" id="clear" type="button">清空</button>
    <span class="status" id="status">选择会自动存在本机浏览器；不会上传。</span>
  </div>
  <div class="grid">{''.join(cards)}</div>
  <footer class="footer"><span>ResearchOS · P1 · blind adjudication sheet · seed 20261123</span><span>23 items · labels visible, system hidden</span></footer>
</div>
<script>
const KEY = 'p1-support-disagreement-v1';
const cards = Array.from(document.querySelectorAll('.card'));
const done = document.getElementById('done');
const statusEl = document.getElementById('status');

function state() {{
  const out = {{}};
  for (const card of cards) {{
    const id = card.dataset.id;
    const checked = card.querySelector('input[type=radio]:checked');
    const notes = card.querySelector('.notes').value.trim();
    if (checked || notes) out[id] = {{label: checked ? checked.value : '', notes}};
  }}
  return out;
}}
function renderProgress() {{
  const s = state();
  const n = cards.filter(c => s[c.dataset.id] && s[c.dataset.id].label).length;
  done.textContent = n;
  return n;
}}
function save() {{
  const s = state();
  localStorage.setItem(KEY, JSON.stringify(s));
  renderProgress();
  statusEl.textContent = '已保存到本机浏览器 · ' + new Date().toLocaleTimeString();
}}
function restore() {{
  let s = {{}};
  try {{ s = JSON.parse(localStorage.getItem(KEY) || '{{}}'); }} catch (e) {{ s = {{}}; }}
  for (const card of cards) {{
    const v = s[card.dataset.id];
    if (!v) continue;
    if (v.label) {{
      const input = card.querySelector(`input[value="${{v.label}}"]`);
      if (input) input.checked = true;
    }}
    if (v.notes) card.querySelector('.notes').value = v.notes;
  }}
  renderProgress();
}}
function csvEscape(v) {{
  const s = String(v == null ? '' : v).replace(/"/g, '""');
  return '"' + s + '"';
}}
function exportCsv() {{
  const s = state();
  const rows = [['blind_id','claim_text','evidence_text','source_title','source_excerpt','label_1','label_2','adjudicated_label','notes']];
  for (const card of cards) {{
    const id = card.dataset.id;
    const v = s[id] || {{label:'', notes:''}};
    const claim = card.querySelector('.claim').textContent;
    const ev = card.querySelector('.ev').textContent;
    const src = card.querySelector('.k.src').textContent.replace('source excerpt · ', '');
    const ex = card.querySelector('.ex').textContent;
    rows.push([id, claim, ev, src, ex, card.dataset.label1, card.dataset.label2, v.label, v.notes]);
  }}
  const body = '\\ufeff' + rows.map(r => r.map(csvEscape).join(',')).join('\\r\\n');
  const blob = new Blob([body], {{type:'text/csv;charset=utf-8'}});
  const url = URL.createObjectURL(blob);
  const a = document.createElement('a');
  a.href = url; a.download = 'support_disagreements_adjudicated.csv';
  document.body.appendChild(a); a.click(); a.remove();
  URL.revokeObjectURL(url);
  statusEl.textContent = '已导出 CSV（未填的条目为空）';
}}
document.addEventListener('change', e => {{
  if (e.target.matches('input[type=radio], textarea.notes')) save();
}});
document.addEventListener('input', e => {{
  if (e.target.matches('textarea.notes')) save();
}});
document.getElementById('export').addEventListener('click', exportCsv);
document.getElementById('clear').addEventListener('click', () => {{
  if (!confirm('清空本机保存的 23 条选择？')) return;
  localStorage.removeItem(KEY);
  for (const card of cards) {{
    card.querySelectorAll('input[type=radio]').forEach(i => i.checked = false);
    card.querySelector('.notes').value = '';
  }}
  renderProgress();
  statusEl.textContent = '已清空';
}});
restore();
</script>
</body>
</html>
"""


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=DEFAULT_ROOT)
    parser.add_argument(
        "--html-out",
        type=Path,
        default=REPO / "reports" / "full-paper-test-llm" / "p1_support_disagreements.html",
    )
    args = parser.parse_args(argv)
    public = build(args.root)
    html_path = args.html_out
    html_path.write_text(build_html(public), encoding="utf-8")
    print(
        json.dumps(
            {
                "count": public["count"],
                "pairs": public["pair_distribution"],
                "csv": str(args.root / "support_disagreements.csv"),
                "json": str(args.root / "support_disagreements.json"),
                "html": str(html_path),
                "html_sha256": _sha(html_path),
            },
            ensure_ascii=False,
            indent=2,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
