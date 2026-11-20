"""Render page screenshots for the v3 table/figure null inventory.

The 7 N claims whose evidence is a table dump are not sent to the text judge.
This script finds the PDF page containing the printed table, renders it, and
writes a manifest + Markdown inventory where each claim is immediately followed
by its page image.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
OUT_DIR = REPO_ROOT / "docs" / "evaluation" / "p3c_heldout_v3"
IMG_DIR = OUT_DIR / "figure_table"
MANIFEST = OUT_DIR / "figure_table_manifest.json"
MD = OUT_DIR / "FIGURE_TABLE.md"

try:
    import fitz  # PyMuPDF
except Exception as exc:  # pragma: no cover
    raise SystemExit(f"PyMuPDF is required: {exc}")


def norm(text: str) -> str:
    text = re.sub(r"\[[0-9, ]+\]", "", text)
    text = text.replace("ﬁ", "fi").replace("ﬂ", "fl")
    return re.sub(r"\s+", " ", text).strip().lower()


def page_candidates(pdf: Path, evidence: str) -> list[int]:
    doc = fitz.open(pdf)
    ev = norm(evidence)
    snippets = []
    for size in (80, 60, 40, 25):
        if len(ev) >= size:
            snippets.append(ev[:size])
    # distinctive numeric run from the table dump
    nums = re.findall(r"\d+(?:\.\d+)?\s*(?:M|G|dB)?", ev)
    if len(nums) >= 3:
        snippets.append(" ".join(nums[:4]))
    matches: list[int] = []
    for index, page in enumerate(doc):
        page_norm = norm(page.get_text("text"))
        if any(snippet and snippet in page_norm for snippet in snippets):
            matches.append(index)
    doc.close()
    return matches


def main() -> int:
    IMG_DIR.mkdir(parents=True, exist_ok=True)
    payload = json.loads((OUT_DIR / "figure_table.json").read_text(encoding="utf-8"))
    rows = []
    for claim in payload["claims"]:
        pdf = Path(claim["source_local_path"])
        matches = page_candidates(pdf, claim["evidence_text"])
        page = matches[0] if matches else None
        screenshot = ""
        if page is not None:
            doc = fitz.open(pdf)
            pix = doc[page].get_pixmap(matrix=fitz.Matrix(2.0, 2.0), alpha=False)
            name = claim["claim_id"].replace(":", "_") + ".png"
            out = IMG_DIR / name
            pix.save(out)
            doc.close()
            screenshot = str(out)
        rows.append(
            {
                "claim_id": claim["claim_id"],
                "task_id": claim["task_id"],
                "claim_text": claim["claim_text"],
                "evidence_text": claim["evidence_text"],
                "label": "null",
                "reason": "table_or_figure_evidence",
                "source_pdf": str(pdf),
                "pdf_page": (page + 1) if page is not None else None,
                "screenshot": screenshot,
            }
        )
    (MANIFEST).write_text(
        json.dumps({"schema": "p3c-v3-figure-table-manifest", "rows": rows}, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )

    lines = [
        "# P3c v3 Table / Figure 证据清单（`null`）",
        "",
        "> 这些 claim 的证据是表格/图数据转储，文本判官无法可靠判断；统一标 `null`，不计入 N 门禁。",
        "> 每条 claim 后面直接接对应 PDF 页面截图，便于人工核对。",
        "",
    ]
    for row in rows:
        lines.extend(
            [
                f"## {row['claim_id']}",
                "",
                f"- task: `{row['task_id']}`",
                f"- label: `null`（table/figure evidence）",
                f"- source: `{Path(row['source_pdf']).name}` page {row['pdf_page']}",
                "",
                f"**claim**: {row['claim_text']}",
                "",
                f"**evidence**: {row['evidence_text']}",
                "",
            ]
        )
        if row["screenshot"]:
            rel = Path(row["screenshot"]).relative_to(OUT_DIR)
            lines.extend([f"![{row['claim_id']}]({rel.as_posix()})", ""])
        else:
            lines.extend(["> 未定位到 PDF 页面；需人工指定页码。", ""])
        lines.extend(["---", ""])
    MD.write_text("\n".join(lines), encoding="utf-8")
    print(json.dumps({"rows": len(rows), "with_screenshot": sum(1 for r in rows if r["screenshot"]), "md": str(MD)}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
