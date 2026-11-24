"""Render the report-level citation-support screening JSON into HTML."""

from __future__ import annotations

import argparse
import html
import json
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]


def esc(value: object) -> str:
    return html.escape(str(value), quote=True)


def bar(label: str, value: float, css: str) -> str:
    return f"""
      <div class="bar-row">
        <div class="bar-label">{esc(label)}</div>
        <div class="bar-track"><div class="bar-fill {css}" style="width:{value*100:.1f}%"></div></div>
        <div class="bar-value">{value*100:.1f}%</div>
      </div>
    """


def build_html(score: dict) -> str:
    s = score["systems"]
    ros, a, b = s["researchos"], s["baseline_a"], s["baseline_b"]
    rows = []
    for key, name in (
        ("researchos", "ResearchOS"),
        ("baseline_a", "Baseline A"),
        ("baseline_b", "Baseline B"),
    ):
        item = s[key]
        rows.append(
            "<tr>"
            f"<td><b>{esc(name)}</b></td>"
            f"<td class=\"num\">{item['n']}</td>"
            f"<td class=\"num ros\">{item['strict']['A_v6']*100:.1f}%</td>"
            f"<td class=\"num\">{item['strict']['A_v2']*100:.1f}%</td>"
            f"<td class=\"num\">{item['lenient']['A_v6']*100:.1f}%</td>"
            f"<td class=\"num\">{item['agreement']['agree']}/{item['n']}</td>"
            f"<td class=\"num\">{item['agreement']['kappa']:.3f}</td>"
            f"<td class=\"num\">{item['contrast']['A_v6_unsupported']}/{item['contrast']['A_v6_n']}</td>"
            "</tr>"
        )
    task_rows = []
    for task_id in sorted(ros["per_task"]):
        task_rows.append(
            "<tr>"
            f"<td><code>{esc(task_id)}</code></td>"
            f"<td class=\"num ros\">{ros['per_task'][task_id]['A_supported']}/{ros['per_task'][task_id]['n']}</td>"
            f"<td class=\"num\">{a['per_task'][task_id]['A_supported']}/{a['per_task'][task_id]['n']}</td>"
            f"<td class=\"num\">{b['per_task'][task_id]['A_supported']}/{b['per_task'][task_id]['n']}</td>"
            "</tr>"
        )
    bars = (
        bar("ResearchOS", ros["strict"]["A_v6"], "ros")
        + bar("Baseline A", a["strict"]["A_v6"], "a")
        + bar("Baseline B", b["strict"]["A_v6"], "b")
    )
    return f"""<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>引用支持筛查 · ResearchOS</title>
<link rel="stylesheet" href="https://miaoda.feishu.cn/fonts/css2?family=Noto+Serif+SC:wght@400;600;700;900&family=Noto+Sans+SC:wght@300;400;500;700&family=IBM+Plex+Mono:wght@400;500&display=swap">
<style>
:root {{
  --paper:#f4efe5; --paper-2:#fbf8f1; --ink:#20251f; --ink-2:#4d544d;
  --muted:#737a72; --line:#d9d1c2; --teal:#116354; --rust:#a94f30; --gold:#b98636;
  --shadow:0 14px 40px rgba(32,37,31,.08);
  --serif:"Noto Serif SC","Songti SC","Source Han Serif SC",serif;
  --sans:"Noto Sans SC","PingFang SC","Microsoft YaHei",sans-serif;
  --mono:"IBM Plex Mono",ui-monospace,SFMono-Regular,Menlo,Consolas,monospace;
}}
* {{ box-sizing:border-box; }}
body {{ margin:0; background:radial-gradient(1200px 600px at 85% -10%, #e5ddd0 0%, transparent 60%), linear-gradient(180deg,#f7f2e9 0%, #f1ebdf 100%); color:var(--ink); font-family:var(--sans); line-height:1.7; font-size:16px; }}
.wrap {{ width:min(1120px, calc(100% - 48px)); margin:0 auto; padding:56px 0 72px; }}
a {{ color:var(--teal); }}
code {{ font-family:var(--mono); font-size:.86em; color:#38433d; background:#ebe5d8; padding:1px 5px; border-radius:4px; }}
.muted {{ color:var(--muted); font-size:.9em; }}
.num {{ font-variant-numeric:tabular-nums; }}
.hero {{ padding:16px 0 34px; border-bottom:1px solid var(--line); }}
.eyebrow {{ font-family:var(--mono); letter-spacing:.16em; font-size:11px; color:var(--teal); text-transform:uppercase; }}
h1 {{ font-family:var(--serif); font-weight:700; font-size:clamp(38px,6vw,70px); line-height:1.1; letter-spacing:-.03em; margin:22px 0 20px; max-width:960px; }}
h1 em {{ color:var(--teal); font-style:normal; }}
.dek {{ font-size:clamp(17px,2vw,21px); line-height:1.7; color:var(--ink-2); max-width:830px; margin:0 0 24px; }}
.runline {{ display:flex; flex-wrap:wrap; gap:10px 18px; font-family:var(--mono); font-size:12px; color:var(--muted); }}
.runline b {{ color:var(--ink); font-weight:600; }}
.answer {{ margin:40px 0 26px; display:grid; grid-template-columns:1.55fr 1fr; gap:26px; }}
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
.lead {{ font-size:15.5px; color:var(--ink-2); max-width:900px; margin:0 0 20px; }}
.bars {{ background:var(--paper-2); border:1px solid var(--line); padding:22px 24px; }}
.bar-row {{ display:grid; grid-template-columns:130px 1fr 120px; gap:14px; align-items:center; padding:8px 0; }}
.bar-label {{ font-family:var(--mono); font-size:11px; color:var(--ink-2); }}
.bar-track {{ height:14px; background:#e9e2d5; border-radius:2px; overflow:hidden; }}
.bar-fill {{ height:100%; border-radius:2px; }}
.bar-fill.ros {{ background:var(--teal); }}
.bar-fill.a {{ background:var(--gold); }}
.bar-fill.b {{ background:var(--rust); }}
.bar-value {{ font-family:var(--mono); font-size:11px; color:var(--ink); text-align:right; }}
.bar-note {{ margin-top:14px; padding-top:12px; border-top:1px solid var(--line); font-size:12px; color:var(--muted); }}
table {{ width:100%; border-collapse:collapse; font-size:13.5px; }}
th, td {{ text-align:left; vertical-align:top; padding:10px 12px; border-bottom:1px solid var(--line); }}
th {{ font-size:11px; letter-spacing:.08em; text-transform:uppercase; color:var(--muted); font-weight:600; background:#f5f0e6; }}
tbody tr:hover {{ background:#faf6ee; }}
.table-wrap {{ overflow:auto; border:1px solid var(--line); background:var(--paper-2); }}
.table-wrap table {{ min-width:760px; }}
.support-table .ros {{ color:var(--teal); font-weight:600; }}
.support-table .num {{ font-family:var(--mono); font-size:12px; }}
.task-table td:first-child {{ font-family:var(--mono); font-size:12px; }}
.task-table .num {{ font-family:var(--mono); font-size:12px; }}
.method {{ display:grid; grid-template-columns:repeat(3,1fr); gap:18px; }}
.method-card {{ background:var(--paper-2); border:1px solid var(--line); padding:18px 20px; }}
.method-card h3 {{ font-family:var(--serif); font-size:19px; margin:0 0 10px; }}
.method-card p {{ margin:0; font-size:13.5px; color:var(--ink-2); }}
.limits {{ display:grid; grid-template-columns:1fr 1fr; gap:18px; }}
.limits ul {{ margin:0; background:var(--paper-2); border:1px solid var(--line); padding:18px 22px 18px 38px; }}
.limits li {{ margin:0 0 9px; font-size:14px; }}
.warn {{ background:#f8eee8; border:1px solid #e4c6b7; padding:18px 20px; color:#6b3524; font-size:14px; margin-top:18px; }}
.warn b {{ display:block; margin-bottom:5px; }}
.repro {{ background:#242b25; color:#ebe5d8; padding:20px 22px; font-family:var(--mono); font-size:12px; line-height:1.8; overflow:auto; white-space:pre-wrap; }}
.footer {{ border-top:1px solid var(--line); margin-top:58px; padding-top:22px; display:flex; justify-content:space-between; gap:20px; font-size:12px; color:var(--muted); }}
@media (max-width: 900px) {{
  .wrap {{ width:min(100% - 28px, 760px); padding-top:28px; }}
  .answer {{ grid-template-columns:1fr; }}
  .kpis {{ grid-template-columns:repeat(2,1fr); }}
  .method, .limits {{ grid-template-columns:1fr; }}
  .sec-head .en {{ display:none; }}
  h1 {{ font-size:clamp(34px,9vw,54px); }}
}}
@media (min-width: 600px) and (max-width: 900px) {{
  .table-wrap table {{ min-width:0; }}
  .support-table, .task-table {{ table-layout:fixed; font-size:12px; }}
  .support-table th, .support-table td {{ padding:8px 5px; }}
}}
@media print {{
  @page {{ size:A4; margin:14mm 13mm 14mm; }}
  body {{ background:#fff; font-size:10.5pt; line-height:1.55; -webkit-print-color-adjust:exact; print-color-adjust:exact; }}
  .wrap {{ width:100%; padding:0; }}
  .hero {{ padding:0 0 14px; }}
  h1 {{ font-size:27pt; margin:12px 0 8px; }}
  .dek {{ font-size:11pt; margin-bottom:10px; }}
  .answer {{ margin:12px 0 10px; gap:12px; grid-template-columns:1.55fr 1fr; }}
  .answer-main {{ padding:16px 18px; }}
  .answer-main p {{ font-size:12pt; }}
  .answer-side {{ gap:7px; }}
  .answer-box {{ padding:9px 11px; }}
  .kpis {{ margin-bottom:12px; grid-template-columns:repeat(4,1fr); }}
  .kpi {{ padding:9px 11px; }}
  .kpi .n {{ font-size:18pt; }}
  section {{ margin-bottom:14px; break-inside:auto; }}
  .sec-head {{ margin-bottom:9px; padding-bottom:6px; break-after:avoid; }}
  .sec-head h2 {{ font-size:18pt; }}
  .lead {{ font-size:9.5pt; margin-bottom:9px; }}
  .bars {{ padding:11px 13px; break-inside:avoid; }}
  .bar-row {{ padding:4px 0; }}
  table {{ font-size:8.7pt; }}
  th, td {{ padding:5px 6px; }}
  .method {{ grid-template-columns:repeat(3,1fr); gap:8px; }}
  .method-card, .limits ul, .warn {{ padding:10px 12px; break-inside:avoid; }}
  .limits {{ grid-template-columns:1fr 1fr; gap:10px; }}
  .repro {{ font-size:7.6pt; padding:11px 13px; break-inside:avoid; }}
  .footer {{ margin-top:10px; padding-top:8px; break-inside:avoid; }}
  h1, .answer, .kpis, .table-wrap, .method-card, .limits ul, .warn, .repro, .footer {{ break-inside:avoid; }}
}}
</style>
</head>
<body>
<div class="wrap">
  <header class="hero">
    <div class="eyebrow">P1 · Report-level citation support · 175 claims</div>
    <h1>引用支持：<br><em>测出筛查值</em></h1>
    <p class="dek">同一模型、两套冻结 prompt，对 5 个任务的三组报告逐句判定。支持率能测，但两路判官在 Baseline 上分歧明显；没有真人盲标，不能升级为语义正确率。</p>
    <div class="runline"><span>model <b>deepseek-flash</b></span><span>claims <b>60 / 60 / 55</b></span><span>status <b>SCREENING_ONLY</b></span><span>human calibration <b>false</b></span></div>
  </header>

  <div class="answer">
    <div class="answer-main">
      <div class="label">结论 / conclusion</div>
      <p>主判 A_v6 的支持率为 <strong>93.3% / 90.0% / 89.1%</strong>，置信区间大量重叠；A_v2 把 Baseline A 拉到 <strong>71.7%</strong>，κ 只有 <strong>0.235</strong>。高支持率不能直接读成“引用更正确”。</p>
      <div class="answer-foot">support ≠ correctness · no human blind labels</div>
    </div>
    <div class="answer-side">
      <div class="answer-box"><h3>175 claims</h3><p>ResearchOS 60 条；Baseline A 60 条；Baseline B 55 条。每条只对照报告自己打印的那条引文。</p></div>
      <div class="answer-box"><h3>两路同模型</h3><p>A_v6 为主判，A_v2 为敏感性；同模型不同冻结 prompt，不是独立人工标注。</p></div>
      <div class="answer-box"><h3>0 真人标签</h3><p>盲判包未含系统身份，但没有真人盲标，状态停在 SCREENING_ONLY。</p></div>
    </div>
  </div>

  <div class="kpis">
    <div class="kpi"><div class="n">93.3%</div><div class="l">ResearchOS A_v6<br>56/60 supported</div></div>
    <div class="kpi"><div class="n">90.0%</div><div class="l">Baseline A A_v6<br>54/60 supported</div></div>
    <div class="kpi"><div class="n">89.1%</div><div class="l">Baseline B A_v6<br>49/55 supported</div></div>
    <div class="kpi"><div class="n">0.235</div><div class="l">Baseline A κ<br>0.048 for B · 1.0 for ROS</div></div>
  </div>

  <section>
    <div class="sec-head"><span class="sec-num">01</span><h2>主判与敏感性</h2><span class="en">primary + sensitivity</span></div>
    <p class="lead">A_v6 是 P3c v3.5 180 条 packet 上 gate PASS 的主判（gold 为 human-reviewed AI gold，不是独立人工盲标）；A_v2 只作敏感性。两者在同一条 claim 上冲突时，本页不取平均、不合成单一“真值”。</p>
    <div class="table-wrap"><table class="support-table">
      <thead><tr><th>系统</th><th>n</th><th>A_v6 strict</th><th>A_v2 strict</th><th>A_v6 lenient</th><th>一致</th><th>κ</th><th>A_v6 对照拒绝</th></tr></thead>
      <tbody>{''.join(rows)}</tbody>
    </table></div>
    <p class="muted" style="margin:10px 2px 0">A_v6 Wilson 95% CI：ResearchOS 84.1%–97.4%；Baseline A 79.9%–95.3%；Baseline B 78.2%–94.9%。三个区间大量重叠，不能从 93.3% / 90.0% / 89.1% 的排序读出显著差异。</p>
    <div class="bars" style="margin-top:18px">{bars}
      <div class="bar-note">条形图只画 A_v6 strict；A_v2 在表内单列，避免把两路差异藏进一个平均色块。</div>
    </div>
  </section>

  <section>
    <div class="sec-head"><span class="sec-num">02</span><h2>怎么测的</h2><span class="en">packet &amp; judges</span></div>
    <div class="method">
      <div class="method-card"><h3>报告 claim</h3><p>ResearchOS 用 5 个 round4 run 重渲染的 12 条报告句；Baseline 用 10+10 份录制 JSON。每条只取报告打印的 evidence / quote。</p></div>
      <div class="method-card"><h3>两路判官</h3><p>同一 <code>deepseek-flash</code>、temperature 0；A_v6 与 A_v2 是两套冻结 prompt。判官只看到 claim、evidence 和局部 excerpt，不看系统名。</p></div>
      <div class="method-card"><h3>错误证据对照</h3><p>每条 claim 另配一条来自不同来源的错证据；判官应判 unsupported。A_v6 在 Baseline B 上只拒绝 49/55，说明它不是“见到引文就放行”。</p></div>
    </div>
  </section>

  <section>
    <div class="sec-head"><span class="sec-num">03</span><h2>逐任务支持</h2><span class="en">per task · A_v6</span></div>
    <p class="lead">支持率与事实覆盖是两个轴：Baseline A 的严格事实覆盖只有 23.3%，但它的引文支持率仍有 90.0%。这正是不能拿覆盖率替代语义判断的原因。</p>
    <div class="table-wrap"><table class="task-table">
      <thead><tr><th>task</th><th>ResearchOS</th><th>Baseline A</th><th>Baseline B</th></tr></thead>
      <tbody>{''.join(task_rows)}</tbody>
    </table></div>
    <div class="warn"><b>覆盖 ≠ 支持</b>ResearchOS 覆盖 12/15（80.0%），A 7/30（23.3%），B 1/30（3.3%）；但支持率三者都在 89%–93%（A_v6）。覆盖领先成立，不能推出“引用更正确”。</div>
  </section>

  <section>
    <div class="sec-head"><span class="sec-num">04</span><h2>不能下的结论</h2><span class="en">limits</span></div>
    <div class="limits">
      <ul>
        <li><b>不能升级主指标</b>：没有真人盲标，<code>report_citation_support</code> 仍是 SCREENING_ONLY。</li>
        <li><b>不能写“ResearchOS 引用更正确”</b>：A_v6 的 93.3% vs 90.0% 区间重叠；A_v2 在 Baseline A 上反而只有 71.7%。</li>
        <li><b>不能把 κ=1.0 当稳定</b>：ResearchOS 56/60 为 supported，prevalence 退化，κ 不可解释。</li>
        <li><b>不能拿 quote 命中替代</b>：可定位只说明引文在原文出现，不说明这句话被原文支持。</li>
      </ul>
      <ul>
        <li><b>Baseline A/B 是同模型两轮录制</b>，无 token/time；模型与 ResearchOS round4 不同。</li>
        <li><b>A_v2/A_v6 同模型</b>，不是两个独立标注者；一致率不是人工一致性。</li>
        <li><b>分母按报告实例</b>：ROS 5 份、A 10 份、B 10 份，不按任务平均。</li>
        <li><b>下一步</b>：30–50 条真人盲标 + 第三裁决，κ≥0.60 后才能讨论升级。</li>
      </ul>
    </div>
  </section>

  <section>
    <div class="sec-head"><span class="sec-num">05</span><h2>复现</h2><span class="en">reproduce</span></div>
    <div class="repro"># 1) render ResearchOS reports + build 3 packets
python scripts/render_p8_reports.py --db reports/bench-p8-round4/bench.db --scorecard reports/bench-p8-round4/scorecard.json --out reports/full-paper-test-llm/p1-support/ros-reports
python scripts/judge_report_support.py --report-dir reports/full-paper-test-llm/p1-support/ros-reports --db reports/bench-p8-round4/bench.db --out reports/full-paper-test-llm/p1-support/ros-packet --expected-count 60
python scripts/build_p1_baseline_support_packet.py

# 2) two frozen judges + contrast
python scripts/run_citation_judge_api.py --judge A --packet-dir ... --prompt-profile strict-a-v6 --api-key-file D:\\whale.txt --labels-out ...
python scripts/run_citation_judge_api.py --judge B --packet-dir ... --prompt-profile strict-a-v2 --api-key-file D:\\whale.txt --labels-out ...
python scripts/run_citation_judge_api.py --contrast A --packet-dir ... --prompt-profile strict-a-v6 --api-key-file D:\\whale.txt --labels-out ...

# 3) score
python scripts/score_p1_support.py</div>
  </section>

  <footer class="footer"><span>ResearchOS · P1 · report-level citation support · recorded baselines + re-scored round4 runs</span><span>HTML view: p1_citation_support.html · print A4 ready</span></footer>
</div>
</body>
</html>
"""


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--score", type=Path, default=REPO / "reports" / "full-paper-test-llm" / "p1-support" / "support_score.json")
    parser.add_argument("--out", type=Path, default=REPO / "reports" / "full-paper-test-llm" / "p1_citation_support.html")
    args = parser.parse_args(argv)
    payload = json.loads(args.score.read_text(encoding="utf-8"))
    args.out.write_text(build_html(payload), encoding="utf-8")
    print(f"wrote {args.out} ({len(args.out.read_bytes()):,} bytes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
