"""Build the second P1 audit wave: all 16 A_v6 full-text label changes.

The first five-item pack showed three of these changes. This wave lays out the
full change set, prefills the three already judged items, and leaves the
remaining 13 for offline review with the original PDF page crops.
"""

from __future__ import annotations

import argparse
import base64
import html
import json
import re
import shutil
import sys
from pathlib import Path
from typing import Any

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))
sys.path.insert(0, str(REPO / "scripts"))

from research_os.benchmark.tasks import REPO_ROOT, load_tasks  # noqa: E402
from research_os.documents.loader import load_document  # noqa: E402
from judge_p1_support_fulltext import build_groups  # noqa: E402
from build_p1_fulltext_spotcheck import ITEMS as SPOT5_ITEMS  # noqa: E402
from build_p1_fulltext_spotcheck import _source_path as resolve_source_path  # noqa: E402

FULLTEXT = REPO / "reports" / "full-paper-test-llm" / "p1-support-fulltext"
OUT = FULLTEXT / "spotcheck-changes"
SHOTS = OUT / "shots"
SOURCES = OUT / "sources"
CACHE = OUT / "cache"
SCORE = FULLTEXT / "support_score_fulltext.json"
LABELS_A = FULLTEXT / "labels_a_v6.json"
SPOT5_USER = FULLTEXT / "spotcheck-5" / "user_adjudication.json"
CHANGE_VERDICTS = OUT / "change_audit_verdicts.json"

SOURCE_PDF = {
    "Any Image Restoration via Efficient Spatial-Frequency Degradation Adaptation": CACHE / "anyir_print.pdf",
    "SASFormer: Stage-Aware Selective Attention Transformer for All-in-One Blind Image Restoration": REPO / "data/pdfs/sv_f06d5bbb7e4e.pdf",
    "TransWeather: Transformer-based Restoration of Images Degraded by Adverse Weather Conditions": REPO / "data/pdfs/v1-090e76182503c55a.pdf",
    "All-in-one Weather-degraded Image Restoration via Adaptive Degradation-aware Self-prompting Model": REPO / "data/pdfs/adsm_2411.07445v1.pdf",
    "UniUIR: Considering Underwater Image Restoration as An All-in-One Learner": REPO / "data/pdfs/sv_0dc6f4b68fe5.pdf",
    "Learning Enriched Features for Real Image Restoration and Enhancement": REPO / "data/pdfs/v1-438c5c0e00eaed3f.pdf",
}

# Distinctive strings to locate the evidence in the original paper.  A page
# preference is used where the same phrase appears in abstract + method.
HINTS: dict[str, list[str]] = {
    "ROS:report:aioir_003:10": ["encoder learns robust representations", "adaptively selects informative"],
    "ROS:report:aioir_004:11": ["complementary nature of the two modules", "Table 11"],
    "ROS:report:aioir_005:01": ["24.75"],
    "BA:baseline:aioir_001:r1:06": ["31 m", "44 m"],
    "BA:baseline:aioir_001:r2:06": ["27.96"],
    "BA:baseline:aioir_002:r1:01": ["degradation-aware prompts"],
    "BA:baseline:aioir_002:r2:01": ["30.52"],
    "BA:baseline:aioir_004:r2:06": ["23.73"],
    "BA:baseline:aioir_005:r1:06": ["single encoder", "any weather condition"],
    "BB:baseline:aioir_001:r1:01": ["84%"],
    "BB:baseline:aioir_001:r1:02": ["5.74", "32.80"],
    "BB:baseline:aioir_002:r1:04": ["degradation-aware prompt"],
    "BB:baseline:aioir_003:r2:06": ["adaptability of all-in-one"],
    "BB:baseline:aioir_004:r1:01": ["SKFF", "multi-scale"],
    "BB:baseline:aioir_004:r2:04": ["number of streams"],
    "BB:baseline:aioir_005:r1:05": ["latent caption prompt"],
}

# Prefer a method/table page over the abstract when a phrase repeats.
PAGE_PREF: dict[str, int] = {
    "BA:baseline:aioir_002:r1:01": 5,
    "BA:baseline:aioir_002:r2:01": 8,
    "BA:baseline:aioir_001:r1:06": 7,
    "BA:baseline:aioir_001:r2:06": 6,
    "BB:baseline:aioir_002:r1:04": 4,
    "BB:baseline:aioir_001:r1:02": 11,
    "BB:baseline:aioir_004:r1:01": 4,
    "BB:baseline:aioir_004:r2:04": 14,
}

SOURCE_NOTE = {
    "BA:baseline:aioir_002:r1:01": "ADSM 方法段：caption prompt 走 cross-attention，time embedding 只接 type/property；claim 把三类 prompt 都说成进入 diffusion model。",
    "BA:baseline:aioir_002:r2:01": "ADSM Table III(i)：30.52 / 0.9282 是八数据集平均的最优值。",
    "BA:baseline:aioir_004:r2:06": "LERF Table 6 与脚注 5：23.04 被作者标为 incorrect；修复复核已拆成 C08A（23.73，supported）与 C08B（比较，partial/严格 unsupported）。",
    "ROS:report:aioir_004:11": "修复复核：补回 Fig. 11 和主语后，C02-FIX 判 supported；本页保留原始残句以记录 claim 构造问题。",
    "BB:baseline:aioir_005:r1:05": "LERF 标题/摘要：方法名是 ADSM，不是 WeatherPrompt。",
}

# The first spot-check already produced better crops for its three change items.
# Reuse them instead of re-cropping a tighter area that may miss the footnote.
SHOT_OVERRIDE = {
    "BA:baseline:aioir_004:r2:06": (
        FULLTEXT / "spotcheck-5" / "shots" / "S05_lerf_table6_footnote.png",
        FULLTEXT / "spotcheck-5" / "shots" / "S05_lerf_page12_context.png",
        "12",
    )
}


def _read(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def _slug(value: str, limit: int = 48) -> str:
    value = re.sub(r"[^A-Za-z0-9]+", "-", value).strip("-")
    return (value[:limit] or "source").strip("-")


def _compact(value: str) -> str:
    return re.sub(r"\s+", " ", value).strip()


def _context(source_text: str, evidence: str, claim: str, hint: str) -> tuple[str, str]:
    # Parsed PDFs often interleave figure labels, copyright lines, and page
    # furniture with the prose.  Drop the obvious furniture before taking a
    # window, otherwise a caption can be buried under dozens of short labels.
    furniture = ("copyright", "permission", "doi", "arxiv", "ieee transactions", "preprint", "all rights reserved")
    lines = []
    for line in source_text.splitlines():
        value = line.strip()
        if not value:
            continue
        low = value.lower()
        if any(token in low for token in furniture):
            continue
        if value.startswith("10."):
            continue
        if len(value) < 30 and not re.search(r"[.!?]", value):
            continue
        lines.append(value)
    cleaned = "\n".join(lines)
    needles = [hint, claim, _compact(claim)[:90], evidence, _compact(evidence)[:90]]
    index = -1
    used = ""
    for needle in needles:
        if not needle:
            continue
        index = cleaned.lower().find(needle.lower())
        if index >= 0:
            used = needle
            break
    if index < 0:
        return cleaned[:3200], "（未在解析正文中直接定位，展示开头上下文）"
    start = max(0, index - 1200)
    end = min(len(cleaned), index + len(used) + 1500)
    text = cleaned[start:end].strip()
    prefix = "…" if start else ""
    suffix = "…" if end < len(cleaned) else ""
    return f"{prefix}{text}{suffix}", f"定位串：`{used[:70]}`"


def _write_source_md(title: str, source_path: Path) -> Path:
    path = SOURCES / f"{_slug(title)}.md"
    if path.exists() and path.stat().st_size > 1000:
        return path
    pages = load_document(source_path, "auto")
    parts = [f"# {title}", "", f"> 解析源：`{source_path}`", ""]
    for index, page in enumerate(pages, 1):
        parts += [f"## Page {index}", "", page.text.strip(), ""]
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(parts), encoding="utf-8")
    return path


def _find_match(doc, item_id: str, hints: list[str]) -> tuple[int, list[Any], str] | None:
    preferred = PAGE_PREF.get(item_id)
    candidate_pages = list(range(doc.page_count))
    if preferred is not None and 0 < preferred <= doc.page_count:
        candidate_pages = [preferred - 1] + [p for p in candidate_pages if p != preferred - 1]
    for page_index in candidate_pages:
        page = doc[page_index]
        for hint in hints:
            rects = page.search_for(hint)
            if rects:
                return page_index, rects, hint
    # Fallback: text-only match, no red box.
    for page_index in candidate_pages:
        page = doc[page_index]
        text = _compact(page.get_text()).lower()
        for hint in hints:
            if _compact(hint).lower() in text:
                return page_index, [], hint
    return None


def _render_shot(item_id: str, sid: str, pdf_path: Path, hints: list[str]) -> dict[str, str] | None:
    import pymupdf

    if item_id in SHOT_OVERRIDE:
        crop_src, page_src, page_no = SHOT_OVERRIDE[item_id]
        crop_path = SHOTS / f"{sid}_crop.png"
        page_path = SHOTS / f"{sid}_page.png"
        shutil.copyfile(crop_src, crop_path)
        shutil.copyfile(page_src, page_path)
        return {
            "crop": f"shots/{crop_path.name}",
            "page": f"shots/{page_path.name}",
            "page_no": page_no,
            "hint": "reused first-wave crop",
        }

    if not pdf_path.exists():
        return None
    doc = pymupdf.open(pdf_path)
    found = _find_match(doc, item_id, hints)
    if found is None:
        return None
    page_index, rects, hint = found
    page = doc[page_index]
    page_rect = page.rect

    # Crop: keep table headers / neighbouring lines around the hit.
    if rects:
        union = rects[0]
        for rect in rects[1:8]:
            union |= rect
        clip = pymupdf.Rect(
            max(page_rect.x0, page_rect.x0 + 24),
            max(page_rect.y0, union.y0 - 130),
            min(page_rect.x1, page_rect.x1 - 24),
            min(page_rect.y1, union.y1 + 130),
        )
    else:
        clip = pymupdf.Rect(
            max(page_rect.x0, page_rect.x0 + 40),
            max(page_rect.y0, page_rect.y0 + 40),
            min(page_rect.x1, page_rect.x1 - 40),
            min(page_rect.y1, page_rect.y1 - 40),
        )

    # Crop at 300 dpi with red boxes.
    crop_doc = pymupdf.open(pdf_path)
    crop_page = crop_doc[page_index]
    for rect in rects[:8]:
        crop_page.draw_rect(rect, color=(1, 0, 0), width=1.4)
    pix = crop_page.get_pixmap(matrix=pymupdf.Matrix(300 / 72, 300 / 72), clip=clip)
    crop_path = SHOTS / f"{sid}_crop.png"
    pix.save(crop_path)

    # Full page at 150 dpi with the same boxes, linked from the page.
    full_doc = pymupdf.open(pdf_path)
    full_page = full_doc[page_index]
    for rect in rects[:8]:
        full_page.draw_rect(rect, color=(1, 0, 0), width=1.0)
    full_pix = full_page.get_pixmap(matrix=pymupdf.Matrix(150 / 72, 150 / 72))
    full_path = SHOTS / f"{sid}_page.png"
    full_pix.save(full_path)

    return {
        "crop": f"shots/{crop_path.name}",
        "page": f"shots/{full_path.name}",
        "page_no": str(page_index + 1),
        "hint": hint,
    }


def _b64(path: Path) -> str:
    return base64.b64encode(path.read_bytes()).decode("ascii")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=OUT)
    args = parser.parse_args(argv)
    args.out.mkdir(parents=True, exist_ok=True)
    SHOTS.mkdir(parents=True, exist_ok=True)
    SOURCES.mkdir(parents=True, exist_ok=True)

    score = _read(SCORE)
    labels_a = _read(LABELS_A)
    changes = [c for c in score["changes"] if c["old_A_v6"] != c["full_A_v6"]]
    groups = build_groups()
    tasks = {task.id: task for task in load_tasks(REPO_ROOT / "benchmarks" / "tasks")}
    claims = {c["item_id"]: c for g in groups for c in g["claims"]}
    group_of = {c["item_id"]: g for g in groups for c in g["claims"]}

    # Reviewed 5-item pack -> item_id.
    spot5_user = _read(SPOT5_USER) if SPOT5_USER.exists() else {"items": {}}
    reviewed: dict[str, dict[str, Any]] = {}
    # The 16-change verdicts are the base; the 5-item pack has richer notes for
    # the three overlapping items, so it is applied afterwards.
    if CHANGE_VERDICTS.exists():
        change_user = _read(CHANGE_VERDICTS)
        for verdict in change_user.get("items") or []:
            if verdict.get("user_label"):
                reviewed[verdict["item_id"]] = {
                    "user_label": verdict["user_label"],
                    "note": verdict.get("note", ""),
                }
    for index, item_id in enumerate(SPOT5_ITEMS, 1):
        user = (spot5_user.get("items") or {}).get(f"S{index:02d}", {})
        if user:
            reviewed[item_id] = user

    # The three reviewed items inside the 16-change set.
    reviewed_change_ids = [item_id for item_id in reviewed if item_id in {c["item_id"] for c in changes}]

    # One AnyIR print PDF is reused for all AnyIR items.
    anyir_pdf = SOURCE_PDF["Any Image Restoration via Efficient Spatial-Frequency Degradation Adaptation"]
    if not anyir_pdf.exists():
        raise SystemExit(f"missing AnyIR print PDF: {anyir_pdf}")

    items: list[dict[str, Any]] = []
    for idx, change in enumerate(changes, 1):
        sid = f"C{idx:02d}"
        item_id = change["item_id"]
        claim = claims[item_id]
        group = group_of[item_id]
        title = str(group["source_title"])
        hints = HINTS.get(item_id, [claim["evidence_text"][:50]])
        user = reviewed.get(item_id, {})
        local = claim.get("source_local_path")
        source_path = Path(str(local)) if local else resolve_source_path(claim, tasks)
        source_md = _write_source_md(title, source_path)
        context, locate = _context(
            str(group["source_text"]),
            str(claim["evidence_text"]),
            str(claim["claim_text"]),
            hints[0] if hints else "",
        )
        shot = _render_shot(item_id, sid, SOURCE_PDF.get(title, anyir_pdf), hints)
        items.append(
            {
                "sid": sid,
                "item_id": item_id,
                "source_title": title,
                "claim_text": str(claim["claim_text"]),
                "evidence_text": str(claim["evidence_text"]),
                "context": context,
                "locate": locate,
                "old_label": change["old_A_v6"],
                "full_label": change["full_A_v6"],
                "reason": labels_a["reasons"].get(item_id, ""),
                "user_label": user.get("user_label", ""),
                "user_note": user.get("note", ""),
                "source_md": f"sources/{source_md.name}",
                "shot": shot,
                "note": SOURCE_NOTE.get(item_id, ""),
            }
        )

    # Internal mapping for later scoring; user-facing pages only use SIDs.
    (args.out / "change_audit_items.json").write_text(
        json.dumps(
            {
                "schema": "p1-fulltext-change-audit-v1",
                "reviewed_count": len(reviewed_change_ids),
                "items": items,
            },
            ensure_ascii=False,
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )

    # Markdown -----------------------------------------------------------
    md = [
        "# P1 全文改判复核 · 16 条 A_v6 标签变化",
        "",
        "这 16 条是 A_v6 在“完整解析论文”下相对原 900 字窗口**改判**的全部条目。",
        "第一批 5 条抽查已经覆盖其中 3 条（`C01`/`C08`/`C16`，原 S03/S05/S04）；本表把 16 条全部摊开，16 条均已回填。",
        "",
        "> 表格/图表类证据优先看原页面截图；红框是定位证据。点击“整页”看 150 dpi 上下文。",
        "> 这不是新的随机抽样，而是**改判全检**：不能用来估计 175 条总体支持率。",
        "",
        "## 总览",
        "",
        "| ID | 来源 | 原 excerpt | 全文 A_v6 | 你的判定 |",
        "|---|---|---|---|---|",
    ]
    for item in items:
        verdict = f"`{item['user_label']}`" if item["user_label"] else "待判"
        md.append(
            f"| `{item['sid']}` | {item['source_title']} | {item['old_label']} | {item['full_label']} | {verdict} |"
        )
    md += ["", "---", ""]

    for item in items:
        md += [
            f"## {item['sid']} · {item['source_title']}",
            "",
            f"**Claim**  ",
            item["claim_text"],
            "",
            f"**Evidence（原 excerpt）**  ",
            item["evidence_text"],
            "",
            f"**AI 改判**：`{item['old_label']}` → `{item['full_label']}`",
            "",
        ]
        if item["shot"]:
            md += [
                f"![{item['sid']} 截图]({item['shot']['crop']})",
                "",
                f"[打开整页（第 {item['shot']['page_no']} 页，150 dpi）]({item['shot']['page']}) · [完整解析论文]({item['source_md']})",
                "",
            ]
        else:
            md += [f"[完整解析论文]({item['source_md']})", ""]
        md += [
            f"**A_v6 理由**：{item['reason']}",
            "",
            "**上下文（完整解析论文）**  ",
            item["context"],
            "",
            f"<sub>{item['locate']}</sub>",
            "",
        ]
        if item["note"]:
            md += [f"> {item['note']}", ""]
        if item["user_label"]:
            md += [
                f"**你的判定（已回填）**：`{item['user_label']}`",
                "",
                f"> {item['user_note']}",
                "",
            ]
        else:
            md += [
                "**你的判定**：☐ supported　☐ partial　☐ unsupported　☐ unclear　☐ 无法判断",
                "",
                "**备注**：",
                "",
            ]
        md += ["---", ""]

    (args.out / "change_audit.md").write_text("\n".join(md), encoding="utf-8")

    # HTML ----------------------------------------------------------------
    cards = []
    for item in items:
        shot_html = ""
        if item["shot"]:
            shot_html = (
                f'<figure class="shot"><a class="zoom" href="{html.escape(item["shot"]["page"])}" target="_blank" rel="noopener">'
                f'<img src="{html.escape(item["shot"]["crop"])}" alt="{html.escape(item["sid"])}"></a>'
                f'<figcaption>第 {item["shot"]["page_no"]} 页 · 红框为定位证据 · 点击看整页 150 dpi</figcaption>'
                f'</figure>'
            )
        verdict_html = ""
        if item["user_label"]:
            verdict_html = (
                f'<div class="user">你的判定（已回填）：<b>{html.escape(item["user_label"])}</b>'
                f'<div class="usernote">{html.escape(item["user_note"])}</div></div>'
            )
            controls = ""
        else:
            options = ["supported", "partial", "unsupported", "unclear", "无法判断"]
            controls = (
                '<div class="verdict" data-sid="'
                + html.escape(item["sid"])
                + '"><span class="label">你的判定</span>'
                + "".join(
                    f'<label><input type="radio" name="{html.escape(item["sid"])}" value="{html.escape(opt)}"> {html.escape(opt)}</label>'
                    for opt in options
                )
                + f'<textarea placeholder="备注（可选）" rows="2"></textarea></div>'
            )
        source_note_html = (
            f'<p class="sourcenote">{html.escape(item["note"])}</p>'
            if item["note"]
            else ""
        )
        cards.append(
            f"""
<section class="card" id="{html.escape(item['sid'])}">
  <div class="kicker">{html.escape(item['sid'])} · {html.escape(item['source_title'])}</div>
  <div class="claim"><span class="label">Claim</span><p>{html.escape(item['claim_text'])}</p></div>
  <div class="evidence"><span class="label">Evidence</span><p>{html.escape(item['evidence_text'])}</p></div>
  {shot_html}
  <div class="labels"><div><b>原 excerpt</b><br>{html.escape(item['old_label'])}</div><div><b>全文 A_v6</b><br>{html.escape(item['full_label'])}</div></div>
  <div class="reason"><b>A_v6 理由</b><br>{html.escape(item['reason'])}</div>
  <details class="context"><summary>展开完整上下文（判断窗口）</summary><p>{html.escape(item['context'])}</p><div class="locate">{html.escape(item['locate'])}</div></details>
  {source_note_html}
  <p class="boxnote">红框为关键证据；截图来自原论文页面，不是解析 Markdown。</p>
  {verdict_html}
  {controls}
</section>
"""
        )

    template = """<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>P1 全文改判复核 · 16 条</title>
<style>
:root {{ --ink:#17212b; --muted:#5f6b7a; --line:#dbe3ec; --bg:#f5f7fa; --accent:#1f5eff; --soft:#eef4ff; --green:#166534; }}
* {{ box-sizing:border-box; }}
body {{ margin:0; background:var(--bg); color:var(--ink); font:15px/1.65 "Segoe UI","Microsoft YaHei",system-ui,sans-serif; }}
.wrap {{ width:1400px; max-width:calc(100vw - 48px); margin:32px auto 64px; }}
.hero {{ background:#fff; border:1px solid var(--line); border-radius:14px; padding:26px 30px; margin-bottom:20px; }}
.hero h1 {{ font-size:30px; margin:0 0 10px; letter-spacing:-.02em; }}
.hero p {{ color:var(--muted); margin:8px 0; }}
.toolbar {{ position:sticky; top:0; z-index:20; background:rgba(245,247,250,.95); backdrop-filter:blur(8px); padding:12px 0; }}
.toolbar button {{ border:1px solid var(--line); background:#fff; border-radius:8px; padding:8px 12px; cursor:pointer; font:inherit; margin-right:8px; }}
.toolbar .count {{ color:var(--muted); }}
.card {{ background:#fff; border:1px solid var(--line); border-radius:14px; padding:26px 30px; margin:0 0 18px; }}
.kicker {{ color:var(--accent); font-weight:700; font-size:13px; letter-spacing:.02em; margin-bottom:14px; }}
.claim p {{ font-size:19px; font-weight:650; margin:6px 0 16px; }}
.evidence p, .context p {{ background:#f8fafc; border-left:3px solid var(--line); padding:12px 14px; margin:6px 0 8px; white-space:pre-wrap; }}
.context summary {{ cursor:pointer; color:var(--accent); font-weight:650; margin:10px 0 4px; }}
.context[open] summary {{ margin-bottom:8px; }}
.label {{ display:inline-block; color:var(--muted); font-size:12px; font-weight:700; letter-spacing:.08em; text-transform:uppercase; }}
.locate {{ color:var(--muted); font-size:12px; margin-bottom:10px; }}
.labels {{ display:grid; grid-template-columns:1fr 1fr; gap:12px; margin:16px 0; }}
.labels div {{ background:var(--soft); border-radius:8px; padding:12px 14px; }}
.labels b {{ color:var(--muted); font-size:12px; }}
.reason {{ color:#334155; background:#fbfdff; border:1px dashed var(--line); border-radius:8px; padding:12px 14px; margin:12px 0; }}
.shot {{ margin:16px 0; }}
.shot img {{ width:100%; border:1px solid var(--line); border-radius:8px; background:#fff; }}
.shot figcaption {{ color:var(--muted); font-size:12px; margin-top:6px; }}
.sourcenote {{ color:var(--muted); font-size:12px; border-left:3px solid var(--line); padding-left:10px; margin:12px 0 6px; }}
.boxnote {{ color:var(--muted); font-size:12px; }}
.verdict {{ border-top:1px solid var(--line); padding-top:14px; margin-top:16px; display:flex; flex-wrap:wrap; gap:14px; align-items:center; }}
.verdict label {{ cursor:pointer; }}
.verdict textarea {{ width:100%; font:inherit; border:1px solid var(--line); border-radius:6px; padding:8px; }}
.user {{ border-top:1px solid var(--line); padding:12px 14px; margin-top:16px; background:#f0fdf4; border-radius:8px; }}
.user b {{ color:var(--green); font-size:17px; }}
.usernote {{ color:#3f6212; font-size:13px; margin-top:4px; }}
@media print {{ .toolbar {{ display:none; }} .card {{ break-inside:avoid; }} body {{ background:#fff; }} .wrap {{ width:100%; max-width:none; margin:0; }} }}
</style>
</head>
<body>
<div class="wrap">
  <div class="hero">
    <h1>P1 全文改判复核 · 16 条 A_v6 标签变化</h1>
    <p>这是 A_v6 从 900 字窗口切到完整解析论文后，<b>全部 16 条改判</b>。前 5 条抽查已覆盖其中 3 条；本页把 16 条摊开，16 条均已回填，作为审计记录。</p>
    <p><b>结果</b>：与 A_v6 全文标签 14/16 一致；12 条上调全部被接受，分歧集中在 C02/C08 两条下调。</p>
    <p><a href="fix/fix_review.md">C02/C08 修复复核</a> 已单独重跑；本页保留原始 16 条审计轨迹。缩写断句影响面见 <a href="../fix_abbreviation_impact.md">15 组 / 175 claims 审计</a>；C02-only 敏感性见 <a href="../sensitivity/support_score_c02_corrected.md">保留 175 分母的修正分数</a>；v2 修正 packet 重跑见 <a href="../../p1-support-fulltext-v2/support_score_v2.md">176 条独立候选</a>；稳定性复查见 <a href="../../p1-support-fulltext-v2/repeat_drift/repeat_comparison.md">3 组 / 48 条 repeat</a>；C08B 规则修复见 <a href="../../p1-support-fulltext-v2-1/support_score_v2_1.md">v2.1 明确否定规则</a>。</p>
    <p>表格/图表类证据优先看原页面截图；红框定位证据，点击截图看整页 150 dpi。判定已回填，可导出 JSON 复核。</p>
  </div>
  <div class="toolbar">
    <button onclick="exportVerdicts()">导出判定 JSON</button>
    <button onclick="copyVerdicts()">复制判定 JSON</button>
    <span class="count" id="count">已判 16/16</span>
  </div>
  {cards}
</div>
<script>
const KEY = 'p1-change-audit-v1';
function collect() {{
  const out = [];
  document.querySelectorAll('.verdict').forEach(box => {{
    const sid = box.dataset.sid;
    const checked = box.querySelector('input[type=radio]:checked');
    const note = box.querySelector('textarea').value.trim();
    out.push({{sid, label: checked ? checked.value : '', note}});
  }});
  document.querySelectorAll('.user').forEach((el, i) => {{
    const card = el.closest('.card');
    if (card && !card.querySelector('.verdict')) out.push({{sid: card.id, label: el.querySelector('b').textContent, note: '', prefilled: true}});
  }});
  const done = out.filter(x => x.label).length;
  const all = document.querySelectorAll('.card').length;
  document.getElementById('count').textContent = `已判 ${{done}}/${{all}}`;
  return out;
}}
function save() {{
  const state = {{}};
  document.querySelectorAll('.verdict').forEach(box => {{
    const sid = box.dataset.sid;
    const checked = box.querySelector('input[type=radio]:checked');
    state[sid] = {{label: checked ? checked.value : '', note: box.querySelector('textarea').value}};
  }});
  localStorage.setItem(KEY, JSON.stringify(state));
  collect();
}}
function restore() {{
  const state = JSON.parse(localStorage.getItem(KEY) || '{{}}');
  document.querySelectorAll('.verdict').forEach(box => {{
    const sid = box.dataset.sid;
    const saved = state[sid];
    if (!saved) return;
    const radio = box.querySelector(`input[value="${{saved.label}}"]`);
    if (radio) radio.checked = true;
    box.querySelector('textarea').value = saved.note || '';
  }});
  collect();
}}
document.querySelectorAll('.verdict input,.verdict textarea').forEach(el => el.addEventListener('input', save));
function exportVerdicts() {{
  const data = collect();
  const blob = new Blob([JSON.stringify({{schema:'p1-change-audit-verdicts-v1', verdicts:data}}, null, 2)], {{type:'application/json'}});
  const a = document.createElement('a');
  a.href = URL.createObjectURL(blob);
  a.download = 'change_audit_verdicts.json';
  a.click();
  URL.revokeObjectURL(a.href);
}}
async function copyVerdicts() {{
  const text = JSON.stringify({{schema:'p1-change-audit-verdicts-v1', verdicts:collect()}}, null, 2);
  try {{ await navigator.clipboard.writeText(text); alert('已复制'); }}
  catch(e) {{ prompt('复制失败，请手动复制：', text); }}
}}
restore();
</script>
</body>
</html>
"""
    page = template.format(cards="\n".join(cards))
    (args.out / "change_audit_screens.html").write_text(page, encoding="utf-8")

    # Summary -------------------------------------------------------------
    print(f"wrote {args.out / 'change_audit.md'}")
    print(f"wrote {args.out / 'change_audit_screens.html'}")
    for item in items:
        mark = item["user_label"] or "待判"
        shot = item["shot"]["crop"] if item["shot"] else "no-shot"
        print(f"  {item['sid']} {item['old_label']} -> {item['full_label']} | {mark} | {shot}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
