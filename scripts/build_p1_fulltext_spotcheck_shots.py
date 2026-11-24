"""Build screenshot evidence for the 5-item full-text spot check.

Table/figure claims are shown as crops from the original PDF pages, not as
parsed Markdown. Each crop is rendered at 300 dpi; red boxes mark the
load-bearing rows/captions. S04 is a two-part composite because the claim's
entity (ADSM vs WeatherPrompt) appears in the paper title/abstract.
"""

from __future__ import annotations

import base64
import html
import json
from pathlib import Path
from typing import Any

import pymupdf
from PIL import Image, ImageDraw

REPO = Path(__file__).resolve().parents[1]
OUT = REPO / "reports/full-paper-test-llm/p1-support-fulltext/spotcheck-5"
SHOT_DIR = OUT / "shots"
FULLTEXT = REPO / "reports/full-paper-test-llm/p1-support-fulltext"
SUPPORT = REPO / "reports/full-paper-test-llm/p1-support"

ITEMS = [
    "BA:baseline:aioir_002:r2:02",
    "BA:baseline:aioir_003:r1:04",
    "ROS:report:aioir_003:10",
    "BB:baseline:aioir_005:r1:05",
    "BA:baseline:aioir_004:r2:06",
]
FOCUS = {
    "BA:baseline:aioir_002:r2:02": "旧异议：3.93 dB 是全部 LPG 还是 type+property？",
    "BA:baseline:aioir_003:r1:04": "表格行 vs 五个数据集/训练设定；旧 A_v6/A_v2 分歧",
    "ROS:report:aioir_003:10": "旧窗口说不支持；全文是否在 Fig.1 caption 支持",
    "BB:baseline:aioir_005:r1:05": "WeatherPrompt vs ADSM：claim 主语是否被换",
    "BA:baseline:aioir_004:r2:06": "DeepUPE 23.04 的脚注是否使比较失效",
}

# (pdf path, page number, crop box in PDF points, output file, caption, highlight boxes)
PDF_SHOTS = {
    "BA:baseline:aioir_002:r2:02": [
        (
            REPO / "data/pdfs/adsm_2411.07445v1.pdf",
            10,
            (40, 425, 305, 782),
            "S01_adsm_table4.png",
            "ADSM 论文第 10 页：Table IV 与 3.93 dB 段落",
            [(48, 615, 302, 748)],
        )
    ],
    "BA:baseline:aioir_003:r1:04": [
        (
            REPO / "data/pdfs/sv_0dc6f4b68fe5.pdf",
            9,
            (40, 48, 570, 292),
            "S02_uniuir_table3.png",
            "UniUIR 论文第 9 页：Table III，UniUIR 行含 URanker 五组分数",
            [(50, 55, 562, 289)],
        )
    ],
    "ROS:report:aioir_003:10": [
        (
            REPO / "data/pdfs/sv_f06d5bbb7e4e.pdf",
            2,
            (30, 20, 585, 330),
            "S03_sasformer_fig1.png",
            "SASFormer 论文第 2 页：Fig. 1 与 caption（encoder/decoder 设计陈述）",
            [(45, 228, 570, 325)],
        )
    ],
    "BB:baseline:aioir_005:r1:05": [
        (
            REPO / "data/pdfs/adsm_2411.07445v1.pdf",
            1,
            (40, 55, 575, 140),
            "S04_adsm_title.png",
            "ADSM 论文第 1 页：标题与作者（论文方法名为 ADSM，不是 WeatherPrompt）",
            [(48, 57, 568, 138)],
        ),
        (
            REPO / "data/pdfs/adsm_2411.07445v1.pdf",
            1,
            (35, 170, 312, 425),
            "S04_adsm_abstract.png",
            "ADSM 论文第 1 页摘要：latent caption prompt 通过 cross-attention 引导重建",
            [(40, 175, 300, 423)],
        ),
    ],
    # S05 is built from three crops so the irrelevant cross-camera block is
    # removed and the table, the DeepUPE sentence, and footnote 5 stay together.
}


def _render_crop(
    pdf_path: Path,
    page_number: int,
    clip: tuple[float, float, float, float],
    out_path: Path,
    highlights: list[tuple[float, float, float, float]],
) -> None:
    doc = pymupdf.open(pdf_path)
    page = doc[page_number - 1]
    dpi = 300
    scale = dpi / 72.0
    pix = page.get_pixmap(dpi=dpi, clip=pymupdf.Rect(*clip), alpha=False)
    image = Image.frombytes("RGB", (pix.width, pix.height), pix.samples)
    draw = ImageDraw.Draw(image)
    for box in highlights:
        x0 = int((box[0] - clip[0]) * scale)
        y0 = int((box[1] - clip[1]) * scale)
        x1 = int((box[2] - clip[0]) * scale)
        y1 = int((box[3] - clip[1]) * scale)
        draw.rectangle([x0, y0, x1, y1], outline=(220, 38, 38), width=max(2, int(scale)))
    out_path.parent.mkdir(parents=True, exist_ok=True)
    image.save(out_path, optimize=True)
    doc.close()


def _stack_images(paths: list[Path], out_path: Path) -> None:
    images = [Image.open(path).convert("RGB") for path in paths]
    gap = 28
    width = max(image.width for image in images)
    height = sum(image.height for image in images) + gap * (len(images) - 1)
    canvas = Image.new("RGB", (width, height), "white")
    y = 0
    for image in images:
        canvas.paste(image, ((width - image.width) // 2, y))
        y += image.height + gap
    canvas.save(out_path, optimize=True)


SHOT_CAPTIONS = {
    "BA:baseline:aioir_002:r2:02": [
        "ADSM 论文第 10 页：Table IV 与 3.93 dB 段落；30.24 − 26.31 = 3.93 dB，但 3.93 是全部三个 LPG 的增益。"
    ],
    "BA:baseline:aioir_003:r1:04": [
        "UniUIR 论文第 9 页：Table III，UniUIR 行含五组 URanker 分数（2.028 / 2.217 / 1.825 / 1.603 / 1.927）。"
    ],
    "ROS:report:aioir_003:10": [
        "SASFormer 论文第 2 页：Fig. 1 与 caption；caption 直接写了 encoder learns robust representations / decoder selects informative features。"
    ],
    "BB:baseline:aioir_005:r1:05": [
        "ADSM 论文第 1 页：标题 + 摘要（方法名为 ADSM；摘要写明 latent caption prompt 通过 cross-attention 引导重建）。"
    ],
    "BA:baseline:aioir_004:r2:06": [
        "LERF 论文第 12 页：Table 6 与脚注 5；[100] DeepUPE 的 23.04 被作者注为不正确。"
    ],
}

# Full-page context around the focused crop. The red box marks the region that
# the focused screenshot zooms into, so a reviewer can widen the window when a
# table/figure needs its section, neighboring columns, or page layout.
CONTEXT_PAGES = {
    "BA:baseline:aioir_002:r2:02": (
        REPO / "data/pdfs/adsm_2411.07445v1.pdf",
        10,
        (0, 0, 612, 792),
        (40, 425, 305, 782),
        "S01_adsm_page10_context.png",
        "ADSM 论文第 10 页整页（红框=左侧 Table IV 区域）",
    ),
    "BA:baseline:aioir_003:r1:04": (
        REPO / "data/pdfs/sv_0dc6f4b68fe5.pdf",
        9,
        (0, 0, 612, 792),
        (40, 48, 570, 292),
        "S02_uniuir_page9_context.png",
        "UniUIR 论文第 9 页整页（红框=Table III）",
    ),
    "ROS:report:aioir_003:10": (
        REPO / "data/pdfs/sv_f06d5bbb7e4e.pdf",
        2,
        (0, 0, 612, 792),
        (30, 20, 585, 330),
        "S03_sasformer_page2_context.png",
        "SASFormer 论文第 2 页整页（红框=Fig. 1 与 caption）",
    ),
    "BB:baseline:aioir_005:r1:05": (
        REPO / "data/pdfs/adsm_2411.07445v1.pdf",
        1,
        (0, 0, 612, 792),
        (40, 55, 575, 425),
        "S04_adsm_page1_context.png",
        "ADSM 论文第 1 页整页（红框=标题与摘要）",
    ),
    "BA:baseline:aioir_004:r2:06": (
        REPO / "data/pdfs/v1-438c5c0e00eaed3f.pdf",
        12,
        (0, 0, 413.8, 615.1),
        (25, 220, 392, 590),
        "S05_lerf_page12_context.png",
        "LERF 论文第 12 页整页（红框=Table 6 到脚注 5）",
    ),
}


def _render_crop(
    pdf_path: Path,
    page_number: int,
    clip: tuple[float, float, float, float],
    out_path: Path,
    highlights: list[tuple[float, float, float, float]],
    dpi: int = 300,
) -> None:
    doc = pymupdf.open(pdf_path)
    page = doc[page_number - 1]
    scale = dpi / 72.0
    pix = page.get_pixmap(dpi=dpi, clip=pymupdf.Rect(*clip), alpha=False)
    image = Image.frombytes("RGB", (pix.width, pix.height), pix.samples)
    draw = ImageDraw.Draw(image)
    for box in highlights:
        x0 = int((box[0] - clip[0]) * scale)
        y0 = int((box[1] - clip[1]) * scale)
        x1 = int((box[2] - clip[0]) * scale)
        y1 = int((box[3] - clip[1]) * scale)
        draw.rectangle([x0, y0, x1, y1], outline=(220, 38, 38), width=max(2, int(scale)))
    out_path.parent.mkdir(parents=True, exist_ok=True)
    image.save(out_path, optimize=True)
    doc.close()


def _build_shots() -> tuple[dict[str, list[Path]], dict[str, Path]]:
    produced: dict[str, list[Path]] = {}
    for item_id, specs in PDF_SHOTS.items():
        files: list[Path] = []
        for pdf_path, page_number, clip, filename, _caption, highlights in specs:
            target = SHOT_DIR / filename
            _render_crop(pdf_path, page_number, clip, target, highlights)
            if filename == "S04_adsm_abstract.png":
                # The abstract's right edge is next to Figure 1; white out the
                # right-column slivers while keeping the 5 pt text margin.
                image = Image.open(target).convert("RGB")
                draw = ImageDraw.Draw(image)
                x_cut = int((310 - clip[0]) * (300 / 72.0))
                draw.rectangle([x_cut, 0, image.width, image.height], fill="white")
                image.save(target, optimize=True)
            files.append(target)
        if item_id == "BB:baseline:aioir_005:r1:05":
            composite = SHOT_DIR / "S04_adsm_title_abstract.png"
            _stack_images(files, composite)
            for path in files:
                path.unlink(missing_ok=True)
            files = [composite]
        produced[item_id] = files

    lerf = REPO / "data/pdfs/v1-438c5c0e00eaed3f.pdf"
    table_png = SHOT_DIR / "_tmp_s05_table.png"
    claim_png = SHOT_DIR / "_tmp_s05_claim.png"
    foot_png = SHOT_DIR / "_tmp_s05_footnote.png"
    _render_crop(lerf, 12, (25, 225, 392, 276), table_png, [(34, 226, 380, 272)])
    _render_crop(lerf, 12, (25, 438, 392, 558), claim_png, [(34, 460, 382, 556)])
    _render_crop(lerf, 12, (25, 556, 392, 590), foot_png, [(34, 557, 382, 587)])
    s05 = SHOT_DIR / "S05_lerf_table6_footnote.png"
    _stack_images([table_png, claim_png, foot_png], s05)
    for path in (table_png, claim_png, foot_png):
        path.unlink(missing_ok=True)
    produced["BA:baseline:aioir_004:r2:06"] = [s05]

    contexts: dict[str, Path] = {}
    for item_id, (pdf_path, page_number, page_clip, focus_box, filename, _label) in CONTEXT_PAGES.items():
        target = SHOT_DIR / filename
        _render_crop(pdf_path, page_number, page_clip, target, [focus_box], dpi=150)
        contexts[item_id] = target
    return produced, contexts


def _b64(path: Path) -> str:
    return base64.b64encode(path.read_bytes()).decode("ascii")


def _load_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def main() -> int:
    SHOT_DIR.mkdir(parents=True, exist_ok=True)
    shots, contexts = _build_shots()
    full_a = _load_json(FULLTEXT / "labels_a_v6.json")
    full_b = _load_json(FULLTEXT / "labels_a_v2.json")
    old_a = {
        "BA": _load_json(SUPPORT / "baseline_a" / "judge_A_v6_labels.json")["labels"],
        "BB": _load_json(SUPPORT / "baseline_b" / "judge_A_v6_labels.json")["labels"],
        "ROS": _load_json(SUPPORT / "ros-packet" / "judge_A_v6_labels.json")["labels"],
    }
    old_b = {
        "BA": _load_json(SUPPORT / "baseline_a" / "judge_B_v2_labels.json")["labels"],
        "BB": _load_json(SUPPORT / "baseline_b" / "judge_B_v2_labels.json")["labels"],
        "ROS": _load_json(SUPPORT / "ros-packet" / "judge_B_v2_labels.json")["labels"],
    }
    user_path = OUT / "user_adjudication.json"
    user = _load_json(user_path) if user_path.exists() else {"items": {}}

    # Reuse the packet claims; the source title is enough for the header.
    claims: dict[str, dict[str, Any]] = {}
    for folder in ("ros-packet", "baseline_a", "baseline_b"):
        packet = _load_json(SUPPORT / folder / "judge_A.json")
        prefix = {"ros-packet": "ROS", "baseline_a": "BA", "baseline_b": "BB"}[folder]
        for claim in packet["claims"]:
            item_id = f"{prefix}:{claim['claim_id']}"
            if item_id in ITEMS:
                claims[item_id] = claim

    cards = []
    for index, item_id in enumerate(ITEMS, 1):
        sid = f"S{index:02d}"
        prefix = item_id.split(":", 1)[0]
        claim = claims[item_id]
        old = f"{old_a[prefix][claim['claim_id']]} / {old_b[prefix][claim['claim_id']]}"
        now = f"{full_a['labels'][item_id]} / {full_b['labels'][item_id]}"
        shot_html = "".join(
            f'<figure class="shot"><a class="zoom" href="shots/{html.escape(path.name)}" target="_blank" rel="noopener">'
            f'<img src="data:image/png;base64,{_b64(path)}" alt="{html.escape(sid)}"></a>'
            f"<figcaption>{html.escape(SHOT_CAPTIONS[item_id][i])}</figcaption>"
            f'<div class="zoomhint">点击截图打开原图（{html.escape(path.name)}）</div></figure>'
            for i, path in enumerate(shots[item_id])
        )
        context_html = (
            f'<details class="context"><summary>展开整页上下文（150 dpi）</summary>'
            f'<div class="ctxlabel">{html.escape(CONTEXT_PAGES[item_id][5])}</div>'
            f'<a class="zoom" href="shots/{html.escape(contexts[item_id].name)}" target="_blank" rel="noopener">'
            f'<img src="data:image/png;base64,{_b64(contexts[item_id])}" alt="{html.escape(sid)} 整页上下文"></a>'
            f'<div class="zoomhint">点击整页截图打开原图（{html.escape(contexts[item_id].name)}）</div></details>'
        )
        user_item = (user.get("items") or {}).get(sid, {})
        if user_item:
            user_html = (
                f'<div class="user">你的判定（已回填）：<b>{html.escape(str(user_item.get("user_label", "")))}</b>'
                f'<div class="usernote">{html.escape(str(user_item.get("note", "")))}</div></div>'
            )
        else:
            user_html = (
                '<div class="decision">你的判定：☐ 同意 A_v6　☐ 应改 supported　☐ 应改 partial　☐ 应改 unsupported　☐ 无法判断</div>'
                '<div class="note">备注：____________________________________________________________</div>'
            )
        cards.append(
            f"""
<section class="card" id="{sid}">
  <div class="kicker">{sid} · {html.escape(str(claim.get('source_title', '')))}</div>
  <h2>{html.escape(FOCUS[item_id])}</h2>
  <div class="claim"><span class="label">Claim</span><p>{html.escape(str(claim['claim_text']))}</p></div>
  <div class="evidence"><span class="label">Evidence</span><p>{html.escape(str(claim['evidence_text']))}</p></div>
  <div class="labels">
    <div><b>原 900 字窗口</b><br>{html.escape(old)}</div>
    <div><b>全文 AI</b><br>{html.escape(now)}</div>
  </div>
  <div class="reason"><b>A_v6 理由</b><br>{html.escape(full_a['reasons'][item_id])}<br><br><b>A_v2 理由</b><br>{html.escape(full_b['reasons'][item_id])}</div>
  {shot_html}
  {context_html}
  <p class="boxnote">红框为关键证据；截图来自原论文页面，不是解析 Markdown。</p>
  {user_html}
</section>
"""
        )

    page = f"""<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>P1 全文复核 · 5 条抽查（截图版）</title>
<style>
:root {{ --ink:#17202a; --muted:#5f6b7a; --line:#d9dee7; --accent:#c2410c; --bg:#fbfaf7; }}
* {{ box-sizing:border-box; }}
body {{ margin:0; background:var(--bg); color:var(--ink); font:15px/1.65 -apple-system,BlinkMacSystemFont,"Segoe UI","Noto Sans SC",sans-serif; }}
.wrap {{ max-width:1400px; margin:0 auto; padding:42px 28px 72px; }}
h1 {{ font-size:28px; line-height:1.3; margin:0 0 8px; }}
.sub {{ color:var(--muted); margin:0 0 24px; }}
.note-top {{ background:#fff7ed; border:1px solid #fed7aa; border-left:5px solid var(--accent); padding:14px 16px; border-radius:6px; margin:22px 0 30px; }}
table {{ width:100%; border-collapse:collapse; margin:18px 0 30px; background:white; font-size:14px; }}
th,td {{ border:1px solid var(--line); padding:8px 10px; vertical-align:top; }}
th {{ background:#f4f6f9; text-align:left; }}
.card {{ background:white; border:1px solid var(--line); border-radius:10px; padding:24px 26px; margin:26px 0; }}
.kicker {{ color:var(--accent); font-size:13px; letter-spacing:.02em; margin-bottom:4px; }}
h2 {{ font-size:20px; margin:0 0 16px; }}
.label {{ display:inline-block; background:#eef2f7; color:#334155; font-size:12px; padding:1px 7px; border-radius:4px; margin-bottom:4px; }}
.claim p {{ margin:4px 0 12px; padding-left:12px; border-left:3px solid #94a3b8; }}
.evidence p {{ margin:4px 0 14px; padding:10px 12px; background:#f8fafc; border:1px dashed #cbd5e1; font-family:ui-monospace,Consolas,monospace; font-size:13px; }}
.labels {{ display:grid; grid-template-columns:1fr 1fr; gap:12px; margin:12px 0; }}
.labels div {{ background:#f8fafc; border:1px solid var(--line); padding:10px 12px; border-radius:6px; }}
.reason {{ background:#fcfcfd; border:1px solid var(--line); padding:10px 12px; border-radius:6px; margin:10px 0 16px; font-size:14px; }}
.shot {{ margin:16px 0 10px; }}
.zoom {{ display:block; cursor:zoom-in; }}
.shot img {{ width:100%; border:1px solid #cbd5e1; border-radius:4px; display:block; }}
.zoomhint {{ color:var(--muted); font-size:12px; margin-top:4px; }}
.context {{ margin:12px 0 6px; }}
.context summary {{ cursor:pointer; color:#334155; font-size:13px; }}
.context img {{ width:100%; border:1px solid #cbd5e1; border-radius:4px; margin-top:10px; display:block; }}
.ctxlabel {{ color:var(--muted); font-size:12px; margin-top:8px; }}
.shot figcaption {{ color:var(--muted); font-size:13px; margin-top:6px; }}
.boxnote {{ color:var(--accent); font-size:13px; margin:4px 0 16px; }}
.decision {{ border-top:1px solid var(--line); padding-top:14px; margin-top:16px; }}
.user {{ border-top:1px solid var(--line); padding-top:14px; margin-top:16px; background:#f0fdf4; border-radius:6px; padding:12px 14px; }}
.user b {{ color:#166534; font-size:16px; }}
.usernote {{ color:#3f6212; font-size:13px; margin-top:4px; }}
.note {{ margin-top:10px; color:var(--muted); }}
footer {{ color:var(--muted); font-size:13px; margin-top:30px; border-top:1px solid var(--line); padding-top:16px; }}
@media (max-width:700px) {{ .labels {{ grid-template-columns:1fr; }} .wrap {{ padding:26px 14px 50px; }} }}
@media print {{ body {{ background:white; }} .wrap {{ max-width:none; padding:0; }} .card {{ break-inside:avoid; border:none; padding:0 0 18px; }} }}
</style>
</head>
<body><div class="wrap">
<h1>P1 全文复核 · 5 条抽查（截图版）</h1>
<p class="sub">表格/图表类 claim 直接看原论文截图；每条仍保留完整解析 Markdown，方便全文搜索。</p>
<div class="note-top"><b>这 5 条不是随机抽样。</b>它们分层覆盖：旧异议仍 partial、旧异议变 supported、unsupported→supported、supported→unsupported、supported→partial（脚注）。截图来自原 PDF 页面（300 dpi）或原 HTML，红框标关键证据；<b>页面已加宽，点击截图可打开原图放大看；每条下面还有“展开整页上下文”</b>。</div>
<table>
<thead><tr><th>抽查</th><th>来源</th><th>原 900 字 A_v6/A_v2</th><th>全文 A_v6/A_v2</th><th>关注点</th></tr></thead>
<tbody>
{''.join(f'<tr><td><a href="#S{i:02d}">S{i:02d}</a></td><td>{html.escape(str(claims[item_id].get("source_title", "")))}</td><td>{html.escape(f"{old_a[item_id.split(":",1)[0]][claims[item_id]["claim_id"]]} / {old_b[item_id.split(":",1)[0]][claims[item_id]["claim_id"]]}")}</td><td>{html.escape(f"{full_a["labels"][item_id]} / {full_b["labels"][item_id]}")}</td><td>{html.escape(FOCUS[item_id])}</td></tr>' for i, item_id in enumerate(ITEMS, 1))}
</tbody></table>
{''.join(cards)}
<footer>这 5 条只校准抽查样本，不直接升级 <code>report_citation_support</code>；主指标仍是 <code>NOT_MEASURED</code>。截图只覆盖关键区域，完整上下文请同时打开对应论文 Markdown。</footer>
</div></body></html>
"""
    target = OUT / "spotcheck_5_screens.html"
    target.write_text(page, encoding="utf-8")
    print(f"wrote {target} ({target.stat().st_size:,} bytes)")
    for item_id, files in shots.items():
        for path in files:
            print(f"  {item_id}: {path.relative_to(OUT)} ({path.stat().st_size:,} bytes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
