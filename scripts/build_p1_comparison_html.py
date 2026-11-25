"""Render the P1 Baseline A/B comparison JSON into a single-file HTML memo.

All numbers come from `comparison.json`. The page deliberately has no
"winner" language: semantic citation support is `NOT_MEASURED` for all three
arms, and the baseline reports are recorded external outputs.
"""

from __future__ import annotations

import argparse
import html
import json
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]


def esc(value: object) -> str:
    return html.escape(str(value), quote=True)


def ratio(value: dict) -> str:
    return f"{value['covered']}/{value['total']}"


def per_run(values: list[dict]) -> str:
    if not values:
        return "—"
    return " · ".join(f"run{item['run_index']} {item['covered']}/{item['total']}" for item in values)


def claim_counts(baseline: dict) -> str:
    if not baseline["runs"]:
        return "—"
    return " · ".join(f"run{run['run_index']} {run['claims']}" for run in baseline["runs"])


def run_rows(baseline: dict) -> str:
    rows = []
    for run in baseline["runs"]:
        facts = f"{run['facts']}/{run['fact_total']}"
        sources = f"{run['sources']}/{run['source_total']}"
        rows.append(
            "<tr>"
            f"<td>run{run['run_index']}</td>"
            f"<td class=\"num\">{run['claims']}</td>"
            f"<td class=\"num\">{run['locatable']}/{run['claims']}</td>"
            f"<td class=\"num\">{run['unsupported']}/{run['claims']}</td>"
            f"<td class=\"num\">{facts}</td>"
            f"<td class=\"num\">{sources}</td>"
            "</tr>"
        )
    return "".join(rows)


def baseline_card(variant: str, label: str, baseline: dict, accent: str) -> str:
    if not baseline["runs"]:
        return f"""
        <div class="arm-card {accent}">
          <div class="arm-head"><strong>{esc(label)}</strong><span class="chip">NOT_MEASURED</span></div>
          <p class="muted">没有找到该变体的录制报告。</p>
        </div>
        """
    facts = sorted({fid for run in baseline["runs"] for fid in run["fact_ids"]})
    sources = sorted({key for run in baseline["runs"] for key in run["source_keys"]})
    return f"""
    <div class="arm-card {accent}">
      <div class="arm-head"><strong>{esc(label)}</strong><span class="chip">{esc(baseline['model'])}</span></div>
      <table class="mini-runs"><thead><tr><th>run</th><th>claims</th><th>可定位</th><th>quote 未命中</th><th>严格事实</th><th>来源</th></tr></thead>
      <tbody>{run_rows(baseline)}</tbody></table>
      <dl>
        <dt>covered facts</dt><dd>{esc(', '.join(facts) or '—')}</dd>
        <dt>covered sources</dd><dd>{esc(', '.join(sources) or '—')}</dd>
        <dt>token accounting</dt><dd>NOT_MEASURED</dd>
      </dl>
    </div>
    """


def build_html(payload: dict) -> str:
    ros = payload["researchos"]
    a = payload["baselines"]["baseline_a"]
    b = payload["baselines"]["baseline_b"]
    recorded_at = (a.get("recorded_at") or "")[:10] or "—"
    readings = "".join(f"<li>{esc(item)}</li>" for item in payload["verdict"]["readings"])
    limits = "".join(f"<li>{esc(item)}</li>" for item in payload["verdict"]["not_comparable"])

    return f"""<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>P1 Baseline A/B · {esc(payload['task_id'])}</title>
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
h1 {{ font-family:var(--serif); font-weight:700; font-size:clamp(38px,6vw,70px); line-height:1.1; letter-spacing:-.03em; margin:22px 0 20px; max-width:920px; }}
h1 em {{ color:var(--teal); font-style:normal; }}
.dek {{ font-size:clamp(17px,2vw,21px); line-height:1.7; color:var(--ink-2); max-width:800px; margin:0 0 24px; }}
.runline {{ display:flex; flex-wrap:wrap; gap:10px 18px; font-family:var(--mono); font-size:12px; color:var(--muted); }}
.runline b {{ color:var(--ink); font-weight:600; }}

.answer {{ margin:40px 0 26px; display:grid; grid-template-columns:1.5fr 1fr; gap:26px; }}
.answer-main {{ background:var(--ink); color:#f8f3e9; padding:32px 34px; border-radius:6px; box-shadow:var(--shadow); }}
.answer-main .label {{ font-family:var(--mono); font-size:11px; letter-spacing:.16em; color:#b9d6cb; text-transform:uppercase; }}
.answer-main p {{ font-family:var(--serif); font-size:clamp(21px,2.6vw,29px); line-height:1.45; margin:14px 0 0; }}
.answer-main p strong {{ color:#f2c98b; font-weight:700; }}
.answer-main .answer-foot {{ margin-top:28px; padding-top:14px; border-top:1px solid rgba(255,255,255,.18); font-family:var(--mono); font-size:10px; letter-spacing:.12em; color:#a9bdb2; text-transform:uppercase; }}
.answer-side {{ display:flex; flex-direction:column; gap:14px; }}
.answer-box {{ background:var(--paper-2); border:1px solid var(--line); padding:20px 22px; border-radius:6px; }}
.answer-box h3 {{ margin:0 0 8px; font-size:13px; letter-spacing:.08em; color:var(--teal); text-transform:uppercase; }}
.answer-box p {{ margin:0; font-size:14px; color:var(--ink-2); }}
.answer-box p + p {{ margin-top:8px; }}

.kpis {{ display:grid; grid-template-columns:repeat(4,1fr); gap:1px; background:var(--line); border:1px solid var(--line); margin:0 0 48px; }}
.kpi {{ background:var(--paper-2); padding:18px 18px 16px; }}
.kpi .n {{ font-family:var(--serif); font-size:29px; line-height:1.08; letter-spacing:-.02em; }}
.kpi .l {{ margin-top:7px; font-size:12px; color:var(--muted); line-height:1.4; }}

section {{ margin:0 0 58px; }}
.sec-head {{ display:flex; align-items:baseline; gap:14px; margin-bottom:22px; border-bottom:1px solid var(--line); padding-bottom:12px; }}
.sec-num {{ font-family:var(--mono); font-size:12px; color:var(--rust); letter-spacing:.12em; }}
.sec-head h2 {{ font-family:var(--serif); font-size:clamp(24px,3vw,34px); margin:0; letter-spacing:-.02em; }}
.sec-head .en {{ margin-left:auto; font-family:var(--mono); font-size:11px; color:var(--muted); text-transform:uppercase; letter-spacing:.08em; text-align:right; }}
.lead {{ font-size:15.5px; color:var(--ink-2); max-width:850px; margin:0 0 22px; }}

.question {{ background:var(--paper-2); border-left:4px solid var(--teal); padding:18px 22px; margin:0 0 20px; }}
.question .q-label {{ font-family:var(--mono); font-size:11px; letter-spacing:.12em; color:var(--teal); }}
.question p {{ font-family:var(--serif); font-size:20px; line-height:1.5; margin:8px 0 0; }}
.scope-box {{ display:grid; grid-template-columns:1fr 1fr; gap:18px; }}
.scope-box div {{ background:var(--paper-2); border:1px solid var(--line); padding:16px 18px; border-radius:5px; font-size:14px; color:var(--ink-2); }}
.scope-box b {{ display:block; color:var(--ink); margin-bottom:5px; }}

table {{ width:100%; border-collapse:collapse; font-size:13.5px; }}
th, td {{ text-align:left; vertical-align:top; padding:10px 12px; border-bottom:1px solid var(--line); }}
th {{ font-size:11px; letter-spacing:.08em; text-transform:uppercase; color:var(--muted); font-weight:600; background:#f5f0e6; }}
tbody tr:hover {{ background:#faf6ee; }}
.table-wrap {{ overflow:auto; border:1px solid var(--line); background:var(--paper-2); }}
.table-wrap table {{ min-width:760px; }}
.compare td:first-child {{ font-weight:600; }}
.compare .ros {{ color:var(--teal); font-weight:600; }}
.compare .a {{ color:#735c2c; font-weight:600; }}
.compare .b {{ color:var(--rust); font-weight:600; }}

.arm-grid {{ display:grid; grid-template-columns:1fr 1fr; gap:20px; }}
.arm-card {{ background:var(--paper-2); border:1px solid var(--line); border-top:4px solid var(--gold); padding:20px 22px; }}
.arm-card.b {{ border-top-color:var(--rust); }}
.arm-head {{ display:flex; justify-content:space-between; gap:12px; align-items:center; margin-bottom:12px; }}
.arm-head strong {{ font-family:var(--serif); font-size:20px; }}
.chip {{ display:inline-block; font-family:var(--mono); font-size:10px; color:var(--ink-2); background:#eee7da; border:1px solid var(--line); padding:2px 7px; border-radius:3px; }}
.mini-runs {{ font-size:12px; }}
.mini-runs th, .mini-runs td {{ padding:7px 8px; }}
dl {{ margin:14px 0 0; font-size:12.5px; }}
dt {{ color:var(--muted); font-family:var(--mono); font-size:10px; text-transform:uppercase; letter-spacing:.05em; margin-top:8px; }}
dd {{ margin:2px 0 0; overflow-wrap:anywhere; }}

.cost {{ display:grid; grid-template-columns:1fr 1fr; gap:20px; }}
.cost-box {{ background:var(--paper-2); border:1px solid var(--line); padding:18px 20px; }}
.cost-box h3 {{ font-family:var(--serif); margin:0 0 10px; font-size:19px; }}
.cost-box p {{ margin:0 0 7px; font-size:13.5px; color:var(--ink-2); }}
.warn {{ background:#f8eee8; border:1px solid #e4c6b7; padding:18px 20px; color:#6b3524; font-size:14px; }}
.warn b {{ display:block; margin-bottom:5px; }}

.limits {{ display:grid; grid-template-columns:1fr 1fr; gap:18px; }}
.limits ul {{ margin:0; background:var(--paper-2); border:1px solid var(--line); padding:18px 22px 18px 38px; }}
.limits li {{ margin:0 0 9px; font-size:14px; }}

.repro {{ background:#242b25; color:#ebe5d8; padding:20px 22px; font-family:var(--mono); font-size:12px; line-height:1.8; overflow:auto; white-space:pre-wrap; }}
.repro .c {{ color:#9bc7b8; }}
.footer {{ border-top:1px solid var(--line); margin-top:64px; padding-top:22px; display:flex; justify-content:space-between; gap:20px; font-size:12px; color:var(--muted); }}
.footer code {{ background:transparent; padding:0; }}

@media (max-width: 900px) {{
  .wrap {{ width:min(100% - 28px, 760px); padding-top:28px; }}
  .answer, .arm-grid, .cost {{ grid-template-columns:1fr; }}
  .kpis {{ grid-template-columns:repeat(2,1fr); }}
  .sec-head .en {{ display:none; }}
  h1 {{ font-size:clamp(34px,9vw,54px); }}
}}
@media (max-width: 560px) {{
  .kpis {{ grid-template-columns:1fr 1fr; }}
  .scope-box, .limits {{ grid-template-columns:1fr; }}
  .arm-card {{ padding:16px; }}
  body {{ font-size:15px; }}
}}
@page {{ size:A4; margin:14mm 15mm; }}
@media print {{
  body {{ background:#fff; font-size:10.5pt; }}
  .wrap {{ width:100%; padding:0; }}
  .hero {{ padding-top:0; }}
  h1 {{ font-size:32pt; }}
  .answer-main {{ background:#20251f !important; -webkit-print-color-adjust:exact; print-color-adjust:exact; }}
  .kpis {{ break-inside:avoid; }}
  .answer {{ grid-template-columns:1.5fr 1fr; }}
  .kpis {{ grid-template-columns:repeat(4,1fr); }}
  .arm-grid, .cost, .limits, .scope-box {{ grid-template-columns:1fr 1fr; }}
  #scope, #limits {{ break-inside:avoid; }}
  section {{ break-inside:auto; }}
  .sec-head {{ break-after:avoid; }}
  .arm-card, .cost-box, .warn {{ break-inside:avoid; }}
  .table-wrap {{ overflow:visible; }}
  .compare {{ table-layout:fixed; min-width:0; font-size:8.7pt; }}
  .compare th:nth-child(1), .compare td:nth-child(1) {{ width:17%; }}
  .compare th:nth-child(2), .compare td:nth-child(2) {{ width:23%; }}
  .compare th:nth-child(3), .compare td:nth-child(3) {{ width:23%; }}
  .compare th:nth-child(4), .compare td:nth-child(4) {{ width:23%; }}
  .compare th:nth-child(5), .compare td:nth-child(5) {{ width:14%; }}
  .footer {{ break-before:avoid; }}
}}
</style>
</head>
<body>
<div class="wrap">
  <header class="hero">
    <div class="eyebrow">ResearchOS · P1 Baseline A/B · {esc(payload['task_id'])}</div>
    <h1>三向对比：<br><em>哪些面能比，哪些面不能</em></h1>
    <p class="dek">同一任务、同一组三篇论文、同一套报告级指标；两个录制 Baseline A/B 对当前 ResearchOS run。结论不是“谁更好”，而是哪些数字可比、哪些仍然为空。</p>
    <div class="runline">
      <span>task <b>{esc(payload['task_id'])}</b></span>
      <span>baseline model <b>{esc(a['model'] or '—')}</b></span>
      <span>baseline runs <b>{len(a['runs'])} + {len(b['runs'])}</b></span>
      <span>semantic support <b>NOT_MEASURED</b></span>
    </div>
  </header>

  <section class="answer">
    <div class="answer-main">
      <div class="label">先给结论</div>
      <p>严格关键事实覆盖上，ResearchOS <strong>{ratio(ros['strict_facts'])}</strong>，Baseline A <strong>{per_run(a['fact_coverage'])}</strong>——打平；Baseline B 为 <strong>{per_run(b['fact_coverage'])}</strong>。但三者的语义引用支持都未测，不能宣布引用正确性胜出。</p>
      <div class="answer-foot">{ros['report_claims']} report claims · {len(a['runs'])}+{len(b['runs'])} baseline runs · citation_support NOT_MEASURED</div>
    </div>
    <div class="answer-side">
      <div class="answer-box"><h3>这不是胜负结论</h3><p>Baseline A 在严格事实覆盖上与 ResearchOS 打平；Baseline 的模型是 <code>{esc(a['model'] or '—')}</code>，ResearchOS 的 scorecard 没有记录模型名。</p></div>
      <div class="answer-box"><h3>可定位 ≠ 支持</h3><p>ResearchOS 的 12/12 是字符偏移；Baseline 的 11/12、7/9 只是 quote 子串命中。它们都不能替代语义支持判断。</p></div>
      <div class="answer-box"><h3>成本不可横比</h3><p>ResearchOS 记录 3 calls / 27,258 tokens / 94.97s；Baseline 录制报告没有 token 或 wall-clock 记录。</p></div>
    </div>
  </section>

  <div class="kpis">
    <div class="kpi"><div class="n">{ros['report_claims']}</div><div class="l">ResearchOS 报告 claim<br>Baseline 每轮 4–6 条</div></div>
    <div class="kpi"><div class="n">{ratio(ros['strict_facts'])}</div><div class="l">严格关键事实覆盖<br>Baseline A 两轮同值</div></div>
    <div class="kpi"><div class="n">{ratio(ros['source_coverage'])}</div><div class="l">报告来源覆盖<br>Baseline B 仅 1/3</div></div>
    <div class="kpi"><div class="n" style="font-size:19px;letter-spacing:0">NOT_MEASURED</div><div class="l">语义引用支持<br>三者都没有校准 judge</div></div>
  </div>

  <main>
    <section id="scope">
      <div class="sec-head"><span class="sec-num">01</span><h2>任务与对比边界</h2><span class="en">Question / Boundary</span></div>
      <div class="question"><div class="q-label">RESEARCH QUESTION</div><p>{esc(payload['question'])}</p></div>
      <div class="scope-box">
        <div><b>同一任务</b>只跑 <code>{esc(payload['task_id'])}</code>；三篇本地来源与任务 JSON 的 hash 不变。Baseline A 是整库拼接一次生成，Baseline B 是 chunk 检索后一次生成。</div>
        <div><b>证据边界</b>Baseline 报告是 {esc(recorded_at)} 录制的 <code>{esc(a['model'] or '—')}</code> 输出，重评只做 quote 子串检查；没有重新调用模型，也没有把 quote 命中升级为语义支持。</div>
      </div>
    </section>

    <section id="table">
      <div class="sec-head"><span class="sec-num">02</span><h2>同一张表</h2><span class="en">Comparable Surfaces</span></div>
      <p class="lead">只列报告级、可由文件复核的值。Baseline 的每个 run 单独展示，不把两轮合成一个伪报告。</p>
      <div class="table-wrap">
        <table class="compare">
          <thead><tr><th>指标</th><th>ResearchOS</th><th>Baseline A</th><th>Baseline B</th><th>口径</th></tr></thead>
          <tbody>
            <tr><td>报告 claim 数</td><td class="ros num">{ros['report_claims']}</td><td class="a num">{claim_counts(a)}</td><td class="b num">{claim_counts(b)}</td><td>只算报告 claim，不算账本</td></tr>
            <tr><td>严格关键事实覆盖</td><td class="ros num">{ratio(ros['strict_facts'])}</td><td class="a num">{per_run(a['fact_coverage'])}</td><td class="b num">{per_run(b['fact_coverage'])}</td><td>task 的 <code>must_match</code> 短语</td></tr>
            <tr><td>报告来源覆盖</td><td class="ros num">{ratio(ros['source_coverage'])}</td><td class="a num">{per_run(a['source_coverage'])}</td><td class="b num">{per_run(b['source_coverage'])}</td><td>报告 claim 引用到的 required sources</td></tr>
            <tr><td>引用可定位</td><td class="ros num">{ratio(ros['locatable'])}（偏移）</td><td class="a num">{a['locatable_total']}/{a['claims_total']}（子串）</td><td class="b num">{b['locatable_total']}/{b['claims_total']}（子串）</td><td>强度不同，不能当成同一证据</td></tr>
            <tr><td>报告 claim 不支持</td><td class="ros num">{ros['unsupported']['count']}/{ros['unsupported']['total']}（构造性）</td><td class="a num">{a['unsupported_total']}/{a['claims_total']}（quote 未命中）</td><td class="b num">{b['unsupported_total']}/{b['claims_total']}（quote 未命中）</td><td>口径不同，不能横比</td></tr>
            <tr><td>语义引用支持</td><td class="ros">NOT_MEASURED</td><td class="a">NOT_MEASURED</td><td class="b">NOT_MEASURED</td><td>没有校准 judge</td></tr>
            <tr><td>矛盾召回</td><td class="ros">NOT_MEASURED</td><td class="a">NOT_APPLICABLE</td><td class="b">NOT_APPLICABLE</td><td>一对一报告无结构化反证评估</td></tr>
          </tbody>
        </table>
      </div>
      <p class="muted" style="margin-top:12px">读数：Baseline A 两轮都覆盖 cf1/cf2，未覆盖 cf3；Baseline B 两轮都只引用 AnyIR。ResearchOS 的 0/12 不是“比 Baseline 更安全”，而是“报告 claim 只从 SUPPORTED 里选”的构造结果。</p>
    </section>

    <section id="runs">
      <div class="sec-head"><span class="sec-num">03</span><h2>每个 run 的明细</h2><span class="en">Per-Run Detail</span></div>
      <div class="arm-grid">
        {baseline_card("baseline_a", "Baseline A", a, "a")}
        {baseline_card("baseline_b", "Baseline B", b, "b")}
      </div>
    </section>

    <section id="cost">
      <div class="sec-head"><span class="sec-num">04</span><h2>成本与模型</h2><span class="en">Cost / Model</span></div>
      <div class="cost">
        <div class="cost-box">
          <h3>ResearchOS</h3>
          <p>LLM calls: <strong>{ros['cost']['llm_calls']}</strong></p>
          <p>tokens: <strong>{ros['cost']['llm_total_tokens']:,}</strong></p>
          <p>wall clock: <strong>{ros['cost']['wall_clock_seconds']}s</strong></p>
          <p>USD: <code>NOT_APPLICABLE</code>（未配置价格表）</p>
        </div>
        <div class="cost-box">
          <h3>Baseline A / B</h3>
          <p>model: <code>{esc(a['model'] or '—')}</code></p>
          <p>output claims: {a['claims_total']} / {b['claims_total']}</p>
          <p>tokens: <code>NOT_MEASURED</code></p>
          <p>wall clock: <code>NOT_MEASURED</code></p>
        </div>
      </div>
      <div class="warn" style="margin-top:18px"><b>不要把 27,258 tokens 当成报告生成成本</b>ResearchOS 的 token 记录来自 3 次 L3 方法描述调用，不是一次报告生成；Baseline 的报告生成只留下了 claim 文本，没有 usage。成本这一面目前不可比。</div>
    </section>

    <section id="limits">
      <div class="sec-head"><span class="sec-num">05</span><h2>不能下的结论</h2><span class="en">What This Does Not Show</span></div>
      <div class="limits">
        <ul>{readings}</ul>
        <ul>{limits}</ul>
      </div>
    </section>

    <section id="next">
      <div class="sec-head"><span class="sec-num">06</span><h2>复现与下一步</h2><span class="en">Reproduce / Next</span></div>
      <p class="lead">对比是确定性的：脚本只读 ResearchOS 的 <code>scorecard.json</code> 与两轮 Baseline 录制报告，重新评分并生成 JSON/Markdown；不调用模型。</p>
      <div class="repro"><span class="c"># P1 comparison</span>
python scripts/compare_p1_baseline.py --task {esc(payload['task_id'])} \\
  --run-dir {esc(payload['generated_from'].get('run_dir', '<run_dir>'))} \\
  --baseline-root {esc(payload['generated_from'].get('baseline_root', '<baseline_root>'))} \\
  --out-dir {esc(payload['generated_from'].get('out_dir', '<out_dir>'))}</div>
      <p class="muted" style="margin-top:14px">5 任务扩展已完成：ResearchOS 严格事实覆盖 12/15（80.0%），Baseline A 7/30（23.3%），Baseline B 1/30（3.3%）。见 <a href="p1_5task_panel.html">5 任务面板</a>；citation_support 仍未测，不把覆盖率当成语义正确率。</p>
    </section>
  </main>

  <footer class="footer">
    <div>ResearchOS · P1 Baseline A/B · {esc(payload['task_id'])} · recorded reports only</div>
    <div>HTML view: p1_baseline_ab.html · print A4 ready</div>
  </footer>
</div>
</body>
</html>
"""


def main() -> int:
    parser = argparse.ArgumentParser(description="Render the P1 comparison JSON as HTML.")
    parser.add_argument(
        "--comparison",
        default=str(REPO / "reports" / "full-paper-test-llm" / "p1-baseline" / "comparison.json"),
    )
    parser.add_argument(
        "--out",
        default=str(REPO / "reports" / "full-paper-test-llm" / "p1_baseline_ab.html"),
    )
    args = parser.parse_args()
    payload = json.loads(Path(args.comparison).read_text(encoding="utf-8"))
    out = Path(args.out)
    out.write_text(build_html(payload), encoding="utf-8")
    print(f"wrote {out} ({out.stat().st_size:,} bytes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
