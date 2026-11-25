"""Render the five-task P1 panel JSON into a single-file HTML memo."""

from __future__ import annotations

import argparse
import html
import json
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]


def esc(value: object) -> str:
    return html.escape(str(value), quote=True)


def pct(value: int, total: int) -> float:
    return (value / total * 100) if total else 0.0


def bar(label: str, value: int, total: int, css: str) -> str:
    width = pct(value, total)
    return f"""
      <div class="bar-row">
        <div class="bar-label">{esc(label)}</div>
        <div class="bar-track"><div class="bar-fill {css}" style="width:{width:.1f}%"></div></div>
        <div class="bar-value">{value}/{total}<span>{width:.1f}%</span></div>
      </div>
    """


def task_rows(payload: dict) -> str:
    rows = []
    for task in payload["tasks"]:
        r = task["researchos"]
        a = task["baseline_a"]
        b = task["baseline_b"]
        a_facts = " · ".join(
            f"r{run['run_index']} {run['facts']}/{run['fact_total']}" for run in a["runs"]
        )
        b_facts = " · ".join(
            f"r{run['run_index']} {run['facts']}/{run['fact_total']}" for run in b["runs"]
        )
        rows.append(
            "<tr>"
            f"<td><code>{esc(task['task_id'])}</code></td>"
            f"<td class=\"num ros\">{r['strict_facts']['covered']}/{r['strict_facts']['total']}</td>"
            f"<td class=\"num a\">{esc(a_facts)}</td>"
            f"<td class=\"num b\">{esc(b_facts)}</td>"
            f"<td class=\"num ros\">{r['source_coverage']['covered']}/{r['source_coverage']['total']}</td>"
            f"<td class=\"num a\">{a['sources']}/{a['source_total']}</td>"
            f"<td class=\"num b\">{b['sources']}/{b['source_total']}</td>"
            "</tr>"
        )
    return "".join(rows)


def build_html(payload: dict) -> str:
    agg = payload["aggregate"]
    ros = agg["researchos"]
    a = agg["baseline_a"]
    b = agg["baseline_b"]
    readings = "".join(f"<li>{esc(item)}</li>" for item in payload["verdict"]["readings"])
    limits = "".join(f"<li>{esc(item)}</li>" for item in payload["verdict"]["not_comparable"])

    return f"""<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>5 任务 Baseline A/B · ResearchOS</title>
<link rel="stylesheet" href="https://miaoda.feishu.cn/fonts/css2?family=Noto+Serif+SC:wght@400;600;700;900&family=Noto+Sans+SC:wght@300;400;500;700&family=IBM+Plex+Mono:wght@400;500&display=swap">
<style>
:root {{
  --paper:#f4efe5; --paper-2:#fbf8f1; --ink:#20251f; --ink-2:#4d544d;
  --muted:#737a72; --line:#d9d1c2; --teal:#116354; --teal-2:#1d8571;
  --rust:#a94f30; --gold:#b98636; --shadow:0 14px 40px rgba(32,37,31,.08);
  --serif:"Noto Serif SC","Songti SC","Source Han Serif SC",serif;
  --sans:"Noto Sans SC","PingFang SC","Microsoft YaHei",sans-serif;
  --mono:"IBM Plex Mono",ui-monospace,SFMono-Regular,Menlo,Consolas,monospace;
}}
* {{ box-sizing:border-box; }}
html {{ scroll-behavior:smooth; }}
body {{
  margin:0; background:
  radial-gradient(1200px 600px at 85% -10%, #e5ddd0 0%, transparent 60%),
  linear-gradient(180deg,#f7f2e9 0%, #f1ebdf 100%);
  color:var(--ink); font-family:var(--sans); line-height:1.7; font-size:16px;
}}
.wrap {{ width:min(1120px, calc(100% - 48px)); margin:0 auto; padding:56px 0 72px; }}
a {{ color:var(--teal); }}
code {{ font-family:var(--mono); font-size:.86em; color:#38433d; background:#ebe5d8; padding:1px 5px; border-radius:4px; }}
.muted {{ color:var(--muted); font-size:.9em; }}
.num {{ font-variant-numeric:tabular-nums; }}
.hero {{ padding:16px 0 34px; border-bottom:1px solid var(--line); }}
.eyebrow {{ font-family:var(--mono); letter-spacing:.16em; font-size:11px; color:var(--teal); text-transform:uppercase; }}
h1 {{ font-family:var(--serif); font-weight:700; font-size:clamp(38px,6vw,70px); line-height:1.1; letter-spacing:-.03em; margin:22px 0 20px; max-width:940px; }}
h1 em {{ color:var(--teal); font-style:normal; }}
.dek {{ font-size:clamp(17px,2vw,21px); line-height:1.7; color:var(--ink-2); max-width:810px; margin:0 0 24px; }}
.runline {{ display:flex; flex-wrap:wrap; gap:10px 18px; font-family:var(--mono); font-size:12px; color:var(--muted); }}
.runline b {{ color:var(--ink); font-weight:600; }}

.answer {{ margin:40px 0 26px; display:grid; grid-template-columns:1.5fr 1fr; gap:26px; }}
.answer-main {{ background:var(--ink); color:#f8f3e9; padding:32px 34px; border-radius:6px; box-shadow:var(--shadow); }}
.answer-main .label {{ font-family:var(--mono); font-size:11px; letter-spacing:.16em; color:#b9d6cb; text-transform:uppercase; }}
.answer-main p {{ font-family:var(--serif); font-size:clamp(20px,2.5vw,28px); line-height:1.46; margin:14px 0 0; }}
.answer-main p strong {{ color:#f2c98b; font-weight:700; }}
.answer-main .answer-foot {{ margin-top:28px; padding-top:14px; border-top:1px solid rgba(255,255,255,.18); font-family:var(--mono); font-size:10px; letter-spacing:.12em; color:#a9bdb2; text-transform:uppercase; }}
.answer-side {{ display:flex; flex-direction:column; gap:14px; }}
.answer-box {{ background:var(--paper-2); border:1px solid var(--line); padding:20px 22px; border-radius:6px; }}
.answer-box h3 {{ margin:0 0 8px; font-size:13px; letter-spacing:.08em; color:var(--teal); text-transform:uppercase; }}
.answer-box p {{ margin:0; font-size:14px; color:var(--ink-2); }}

.kpis {{ display:grid; grid-template-columns:repeat(4,1fr); gap:1px; background:var(--line); border:1px solid var(--line); margin:0 0 46px; }}
.kpi {{ background:var(--paper-2); padding:18px 18px 16px; }}
.kpi .n {{ font-family:var(--serif); font-size:29px; line-height:1.08; letter-spacing:-.02em; }}
.kpi .l {{ margin-top:7px; font-size:12px; color:var(--muted); line-height:1.4; }}

section {{ margin:0 0 52px; }}
.sec-head {{ display:flex; align-items:baseline; gap:14px; margin-bottom:20px; border-bottom:1px solid var(--line); padding-bottom:12px; }}
.sec-num {{ font-family:var(--mono); font-size:12px; color:var(--rust); letter-spacing:.12em; }}
.sec-head h2 {{ font-family:var(--serif); font-size:clamp(24px,3vw,34px); margin:0; letter-spacing:-.02em; }}
.sec-head .en {{ margin-left:auto; font-family:var(--mono); font-size:11px; color:var(--muted); text-transform:uppercase; letter-spacing:.08em; text-align:right; }}
.lead {{ font-size:15.5px; color:var(--ink-2); max-width:860px; margin:0 0 20px; }}

.bars {{ background:var(--paper-2); border:1px solid var(--line); padding:22px 24px; }}
.bar-row {{ display:grid; grid-template-columns:130px 1fr 120px; gap:14px; align-items:center; padding:8px 0; }}
.bar-label {{ font-family:var(--mono); font-size:11px; color:var(--ink-2); }}
.bar-track {{ height:14px; background:#e9e2d5; border-radius:2px; overflow:hidden; }}
.bar-fill {{ height:100%; border-radius:2px; }}
.bar-fill.ros {{ background:var(--teal); }}
.bar-fill.a {{ background:var(--gold); }}
.bar-fill.b {{ background:var(--rust); }}
.bar-value {{ font-family:var(--mono); font-size:11px; color:var(--ink); text-align:right; }}
.bar-value span {{ color:var(--muted); margin-left:7px; }}
.bar-note {{ margin-top:14px; padding-top:12px; border-top:1px solid var(--line); font-size:12px; color:var(--muted); }}

table {{ width:100%; border-collapse:collapse; font-size:13.5px; }}
th, td {{ text-align:left; vertical-align:top; padding:10px 12px; border-bottom:1px solid var(--line); }}
th {{ font-size:11px; letter-spacing:.08em; text-transform:uppercase; color:var(--muted); font-weight:600; background:#f5f0e6; }}
tbody tr:hover {{ background:#faf6ee; }}
.table-wrap {{ overflow:auto; border:1px solid var(--line); background:var(--paper-2); }}
.table-wrap table {{ min-width:760px; }}
.task-table td:first-child {{ font-family:var(--mono); font-size:12px; }}
.task-table .ros {{ color:var(--teal); font-weight:600; }}
.task-table .a {{ color:#735c2c; font-weight:600; }}
.task-table .b {{ color:var(--rust); font-weight:600; }}

.distribution {{ display:grid; grid-template-columns:repeat(3,1fr); gap:18px; }}
.dist-card {{ background:var(--paper-2); border:1px solid var(--line); padding:18px 20px; }}
.dist-card h3 {{ font-family:var(--serif); font-size:19px; margin:0 0 10px; }}
.dist-card .big {{ font-family:var(--serif); font-size:34px; line-height:1; }}
.dist-card p {{ margin:8px 0 0; font-size:13px; color:var(--ink-2); }}

.cost-grid {{ display:grid; grid-template-columns:1.2fr 1fr; gap:20px; }}
.cost-box {{ background:var(--paper-2); border:1px solid var(--line); padding:18px 20px; }}
.cost-box h3 {{ font-family:var(--serif); margin:0 0 10px; font-size:19px; }}
.cost-box p {{ margin:0 0 7px; font-size:13.5px; color:var(--ink-2); }}
.warn {{ background:#f8eee8; border:1px solid #e4c6b7; padding:18px 20px; color:#6b3524; font-size:14px; margin-top:18px; }}
.warn b {{ display:block; margin-bottom:5px; }}

.limits {{ display:grid; grid-template-columns:1fr 1fr; gap:18px; }}
.limits ul {{ margin:0; background:var(--paper-2); border:1px solid var(--line); padding:18px 22px 18px 38px; }}
.limits li {{ margin:0 0 9px; font-size:14px; }}

.repro {{ background:#242b25; color:#ebe5d8; padding:20px 22px; font-family:var(--mono); font-size:12px; line-height:1.8; overflow:auto; white-space:pre-wrap; }}
.footer {{ border-top:1px solid var(--line); margin-top:58px; padding-top:22px; display:flex; justify-content:space-between; gap:20px; font-size:12px; color:var(--muted); }}

@media (max-width: 900px) {{
  .wrap {{ width:min(100% - 28px, 760px); padding-top:28px; }}
  .answer, .cost-grid {{ grid-template-columns:1fr; }}
  .kpis, .distribution {{ grid-template-columns:repeat(2,1fr); }}
  .sec-head .en {{ display:none; }}
  h1 {{ font-size:clamp(34px,9vw,54px); }}
}}
@media (min-width: 600px) and (max-width: 900px) {{
  .table-wrap table {{ min-width:0; }}
  .task-table {{ table-layout:fixed; font-size:12px; }}
  .task-table th, .task-table td {{ padding:8px 6px; }}
}}
@media (max-width: 560px) {{
  .kpis, .distribution {{ grid-template-columns:1fr 1fr; }}
  .bar-row {{ grid-template-columns:92px 1fr 92px; gap:8px; }}
  .limits {{ grid-template-columns:1fr; }}
  body {{ font-size:15px; }}
}}
@page {{ size:A4; margin:14mm 15mm; }}
@media print {{
  body {{ background:#fff; font-size:10.5pt; }}
  .wrap {{ width:100%; padding:0; }}
  h1 {{ font-size:31pt; }}
  .answer-main {{ background:#20251f !important; -webkit-print-color-adjust:exact; print-color-adjust:exact; }}
  .answer, .kpis, .distribution, .cost-grid, .limits {{ grid-template-columns:1.5fr 1fr; }}
  .kpis {{ grid-template-columns:repeat(4,1fr); break-inside:avoid; }}
  .distribution {{ grid-template-columns:repeat(3,1fr); }}
  .cost-grid {{ grid-template-columns:1.2fr 1fr; }}
  .limits {{ grid-template-columns:1fr 1fr; }}
  section {{ break-inside:auto; }}
  .sec-head {{ break-after:avoid; }}
  .bars, .dist-card, .cost-box, .warn {{ break-inside:avoid; }}
  #tasks {{ break-before:page; }}
  #tasks .table-wrap {{ break-inside:avoid; }}
  #cost {{ break-before:page; }}
  .table-wrap {{ overflow:visible; }}
  .task-table {{ table-layout:fixed; min-width:0; font-size:8.3pt; }}
  .task-table th:nth-child(1), .task-table td:nth-child(1) {{ width:16%; }}
  .task-table th:nth-child(2), .task-table td:nth-child(2) {{ width:12%; }}
  .task-table th:nth-child(3), .task-table td:nth-child(3) {{ width:20%; }}
  .task-table th:nth-child(4), .task-table td:nth-child(4) {{ width:20%; }}
  .task-table th:nth-child(5), .task-table td:nth-child(5) {{ width:10%; }}
  .task-table th:nth-child(6), .task-table td:nth-child(6) {{ width:11%; }}
  .task-table th:nth-child(7), .task-table td:nth-child(7) {{ width:11%; }}
}}
</style>
</head>
<body>
<div class="wrap">
  <header class="hero">
    <div class="eyebrow">ResearchOS · P1 · 5-Task Panel · {esc(payload['task_count'])} tasks</div>
    <h1>五个任务之后：<br><em>覆盖领先，语义仅筛查</em></h1>
    <p class="dek">把同一套对比从 aioir_001 扩到 5 个任务：ResearchOS 的既有 run 重新评分，Baseline A/B 沿用两轮录制报告。看的是报告层覆盖，不是“谁更正确”。</p>
    <div class="runline">
      <span>tasks <b>aioir_001–005</b></span>
      <span>ROS reports <b>{ros['reports']}</b></span>
      <span>baseline reports <b>{a['reports']} + {b['reports']}</b></span>
      <span>semantic support <b>SCREENING_ONLY</b></span>
    </div>
  </header>

  <section class="answer">
    <div class="answer-main">
      <div class="label">先给结论</div>
      <p>严格关键事实覆盖：ResearchOS <strong>{ros['facts']}/{ros['fact_total']}</strong>（{pct(ros['facts'],ros['fact_total']):.1f}%），Baseline A <strong>{a['facts']}/{a['fact_total']}</strong>（{pct(a['facts'],a['fact_total']):.1f}%），Baseline B <strong>{b['facts']}/{b['fact_total']}</strong>（{pct(b['facts'],b['fact_total']):.1f}%）。覆盖领先成立；citation_support 只完成筛查（SCREENING_ONLY），不能写成正确率领先。</p>
      <div class="answer-foot">{ros['reports']} ResearchOS reports · {a['reports']} Baseline A reports · {b['reports']} Baseline B reports</div>
    </div>
    <div class="answer-side">
      <div class="answer-box"><h3>5/5 任务覆盖全部来源</h3><p>ResearchOS 每个任务都引用 3/3 个 required source；Baseline A 为 22/30 份报告，Baseline B 为 17/30 份。</p></div>
      <div class="answer-box"><h3>可定位 ≠ 支持</h3><p>ResearchOS 60/60 是字符偏移；Baseline A 56/60、Baseline B 53/55 只是 quote 子串命中。它们都不能替代语义判断。</p></div>
      <div class="answer-box"><h3>claim 预算仍不同</h3><p>总 claim 数接近（60 / 60 / 55），但单份报告预算为 12 / 6 / 4–6；覆盖率不能脱离这个预算读。</p></div>
    </div>
  </section>

  <div class="kpis">
    <div class="kpi"><div class="n">{pct(ros['facts'],ros['fact_total']):.1f}%</div><div class="l">ResearchOS 严格事实覆盖<br>{ros['facts']}/{ros['fact_total']} 份报告事实</div></div>
    <div class="kpi"><div class="n">{ros['sources']}/{ros['source_total']}</div><div class="l">ResearchOS 报告来源覆盖<br>5 个任务均 3/3</div></div>
    <div class="kpi"><div class="n">{ros['locatable']}/{ros['locatable_total']}</div><div class="l">ResearchOS 引用可定位<br>字符偏移，不是子串</div></div>
    <div class="kpi"><div class="n" style="font-size:19px;letter-spacing:0">SCREENING_ONLY</div><div class="l">语义引用支持<br>175 条双判筛查，见 support 页</div></div>
  </div>

  <main>
    <section id="bars">
      <div class="sec-head"><span class="sec-num">01</span><h2>三个可测面</h2><span class="en">Coverage / Locatability</span></div>
      <p class="lead">百分比按“报告实例”计算：ResearchOS 5 份，Baseline 各 10 份。A/B 有两轮重复，图中不把重复轮次合并成一份报告。</p>
      <div class="bars">
        <div class="bar-row"><div class="bar-label" style="grid-column:1 / -1"><strong>严格关键事实覆盖</strong></div></div>
        {bar("ResearchOS", ros['facts'], ros['fact_total'], "ros")}
        {bar("Baseline A", a['facts'], a['fact_total'], "a")}
        {bar("Baseline B", b['facts'], b['fact_total'], "b")}
        <div class="bar-row"><div class="bar-label" style="grid-column:1 / -1"><strong>报告来源覆盖</strong></div></div>
        {bar("ResearchOS", ros['sources'], ros['source_total'], "ros")}
        {bar("Baseline A", a['sources'], a['source_total'], "a")}
        {bar("Baseline B", b['sources'], b['source_total'], "b")}
        <div class="bar-row"><div class="bar-label" style="grid-column:1 / -1"><strong>引用可定位</strong></div></div>
        {bar("ResearchOS", ros['locatable'], ros['locatable_total'], "ros")}
        {bar("Baseline A", a['locatable'], a['locatable_total'], "a")}
        {bar("Baseline B", b['locatable'], b['locatable_total'], "b")}
        <div class="bar-note">注意：可定位只说明 quote/offset 能在来源里找到，不等于原文支持该 claim。Baseline B 的可定位率高于 A，但来源覆盖更低——两个面必须分开看。</div>
      </div>
    </section>

    <section id="distribution">
      <div class="sec-head"><span class="sec-num">02</span><h2>覆盖是否稳定</h2><span class="en">Distribution</span></div>
      <div class="distribution">
        <div class="dist-card"><h3>≥2/3 事实</h3><div class="big">{ros['reports_with_2plus']}/{ros['reports']}</div><p>ResearchOS 5 份全部达到；Baseline A 3/10；Baseline B 0/10。</p></div>
        <div class="dist-card"><h3>3/3 事实</h3><div class="big">{ros['reports_with_all']}/{ros['reports']}</div><p>ResearchOS 2/5；Baseline A 0/10；Baseline B 0/10。</p></div>
        <div class="dist-card"><h3>3/3 来源</h3><div class="big">{ros['sources']}/{ros['source_total']}</div><p>ResearchOS 每任务全来源；Baseline A 22/30；Baseline B 17/30。</p></div>
      </div>
    </section>

    <section id="tasks">
      <div class="sec-head"><span class="sec-num">03</span><h2>逐任务矩阵</h2><span class="en">Per-Task</span></div>
      <p class="lead">A/B 的来源列是两轮合计（每轮分母 3）；ResearchOS 每任务 1 份报告。事实列仍按 <code>must_match</code> 严格匹配。</p>
      <div class="table-wrap">
        <table class="task-table">
          <thead><tr><th>task</th><th>ROS 事实</th><th>A 两轮事实</th><th>B 两轮事实</th><th>ROS 来源</th><th>A 来源</th><th>B 来源</th></tr></thead>
          <tbody>{task_rows(payload)}</tbody>
        </table>
      </div>
    </section>

    <section id="limits">
      <div class="sec-head"><span class="sec-num">04</span><h2>不能下的结论</h2><span class="en">What This Does Not Show</span></div>
      <div class="limits">
        <ul>{readings}</ul>
        <ul>{limits}</ul>
      </div>
    </section>

    <section id="cost">
      <div class="sec-head"><span class="sec-num">05</span><h2>成本与复现</h2><span class="en">Cost / Reproduce</span></div>
      <div class="cost-grid">
        <div class="cost-box">
          <h3>ResearchOS</h3>
          <p>LLM calls: <strong>{ros['llm_calls']}</strong></p>
          <p>tokens: <strong>{ros['llm_total_tokens']:,}</strong></p>
          <p>wall clock: <strong>{ros['wall_clock_seconds']}s</strong></p>
          <p>scorecards: 5 个 round4 run 重新评分（无新调用）</p>
        </div>
        <div class="cost-box">
          <h3>Baseline A / B</h3>
          <p>model: <code>{esc(a['model'] or '—')}</code></p>
          <p>claims: {a['claims']} / {b['claims']}</p>
          <p>tokens: <code>NOT_MEASURED</code></p>
          <p>wall clock: <code>NOT_MEASURED</code></p>
        </div>
      </div>
      <div class="warn"><b>覆盖领先不是正确率领先</b>ResearchOS 的 12/15 来自 5 个旧 run 的重新评分；Baseline 是 10 份录制报告。模型不同、claim 预算不同、语义支持仅筛查，所以本页只能支撑“覆盖与来源完整性更强”，不能支撑“结论更正确”。</div>
      <div class="repro" style="margin-top:18px"># 5-task panel
python scripts/compare_p1_5task.py \\
  --baseline-root {esc(payload['generated_from'].get('baseline_root','<baseline_root>'))} \\
  --round4 {esc(payload['generated_from'].get('round4','<round4>'))} \\
  --out-dir {esc(payload['generated_from'].get('out_dir','<out_dir>'))}</div>
    </section>
  </main>

  <footer class="footer">
    <div>ResearchOS · P1 · 5 tasks · recorded baselines + re-scored existing runs</div>
    <div>HTML view: p1_5task_panel.html · <a href="p1_citation_support.html">citation support screening</a> · print A4 ready</div>
  </footer>
</div>
</body>
</html>
"""


def main() -> int:
    parser = argparse.ArgumentParser(description="Render the 5-task P1 panel as HTML.")
    parser.add_argument(
        "--panel",
        default=str(REPO / "reports" / "full-paper-test-llm" / "p1-5task" / "panel.json"),
    )
    parser.add_argument(
        "--out",
        default=str(REPO / "reports" / "full-paper-test-llm" / "p1_5task_panel.html"),
    )
    args = parser.parse_args()
    payload = json.loads(Path(args.panel).read_text(encoding="utf-8"))
    out = Path(args.out)
    out.write_text(build_html(payload), encoding="utf-8")
    print(f"wrote {out} ({out.stat().st_size:,} bytes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
