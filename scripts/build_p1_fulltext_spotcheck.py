"""Build a 5-item spot-check sheet plus the complete parsed papers.

The five items are deliberately stratified, not random: one old dispute that
stays partial, one that becomes supported, and three labels that the full-text
pass changed (unsupported->supported, supported->unsupported, supported->partial).
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))
sys.path.insert(0, str(REPO / "scripts"))

from research_os.benchmark.tasks import REPO_ROOT, load_tasks  # noqa: E402
from research_os.documents.loader import load_document  # noqa: E402
from judge_p1_support_fulltext import build_groups  # noqa: E402

SUPPORT = REPO / "reports" / "full-paper-test-llm" / "p1-support"
FULLTEXT = REPO / "reports" / "full-paper-test-llm" / "p1-support-fulltext"
OUT = FULLTEXT / "spotcheck-5"
OLD_LABELS = {
    "ROS": SUPPORT / "ros-packet" / "judge_A_v6_labels.json",
    "BA": SUPPORT / "baseline_a" / "judge_A_v6_labels.json",
    "BB": SUPPORT / "baseline_b" / "judge_A_v6_labels.json",
}
OLD_LABELS_V2 = {
    "ROS": SUPPORT / "ros-packet" / "judge_B_v2_labels.json",
    "BA": SUPPORT / "baseline_a" / "judge_B_v2_labels.json",
    "BB": SUPPORT / "baseline_b" / "judge_B_v2_labels.json",
}
ITEMS = [
    "BA:baseline:aioir_002:r2:02",  # CSD-001, still partial
    "BA:baseline:aioir_003:r1:04",  # CSD-002, old split -> supported
    "ROS:report:aioir_003:10",  # old unsupported -> supported
    "BB:baseline:aioir_005:r1:05",  # old supported -> unsupported
    "BA:baseline:aioir_004:r2:06",  # old supported -> partial (footnote)
]
SEARCH_HINTS = {
    "BA:baseline:aioir_002:r2:02": "3.93 dB",
    "BA:baseline:aioir_003:r1:04": "2.028",
    "ROS:report:aioir_003:10": "encoder learns robust representations",
    "BB:baseline:aioir_005:r1:05": "latent caption prompt",
    "BA:baseline:aioir_004:r2:06": "23.73",
}
SHOT_FILES = {
    "BA:baseline:aioir_002:r2:02": "shots/S01_adsm_table4.png",
    "BA:baseline:aioir_003:r1:04": "shots/S02_uniuir_table3.png",
    "ROS:report:aioir_003:10": "shots/S03_sasformer_fig1.png",
    "BB:baseline:aioir_005:r1:05": "shots/S04_adsm_title_abstract.png",
    "BA:baseline:aioir_004:r2:06": "shots/S05_lerf_table6_footnote.png",
}
SHOT_NOTES = {
    "BA:baseline:aioir_002:r2:02": "Table IV：30.24 − 26.31 = 3.93 dB；但 3.93 是全部三个 LPG（含 caption）的增益，不是 type+property 两项。",
    "BA:baseline:aioir_003:r1:04": "Table III 的 UniUIR 行：五组 URanker 分数逐项匹配（2.028 / 2.217 / 1.825 / 1.603 / 1.927）。",
    "ROS:report:aioir_003:10": "Fig. 1 caption 原文直接写了 encoder learns robust representations / decoder adaptively selects informative features。",
    "BB:baseline:aioir_005:r1:05": "标题 + 摘要：方法名是 ADSM，不是 WeatherPrompt；摘要写明 latent caption prompt 通过 cross-attention 引导重建。",
    "BA:baseline:aioir_004:r2:06": "Table 6 与脚注 5 同页：DeepUPE 的 23.04 被作者注为 incorrect，因此 23.73 > 23.04 的比较失效。",
}


def _read(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def _slug(value: str, limit: int = 42) -> str:
    value = re.sub(r"[^A-Za-z0-9]+", "-", value).strip("-")
    return (value[:limit] or "source").strip("-")


def _source_path(claim: dict[str, Any], tasks: dict[str, Any]) -> Path:
    local = claim.get("source_local_path")
    if local:
        return Path(str(local))
    task = tasks[str(claim["task_id"])]
    key = str(claim["source_key"])
    for spec in task.sources:
        if spec.key == key:
            return spec.resolved(REPO_ROOT)
    raise ValueError(f"source path not found: {claim['task_id']}/{key}")


def _write_fulltext(path: Path, title: str, source_path: Path) -> int:
    pages = load_document(source_path, "auto")
    parts = [f"# {title}", "", f"> 解析源：`{source_path}`", ""]
    for index, page in enumerate(pages, 1):
        parts += [f"## Page {index}", "", page.text.strip(), ""]
    text = "\n".join(parts)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return len(text)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=OUT)
    args = parser.parse_args(argv)
    groups = build_groups()
    tasks = {task.id: task for task in load_tasks(REPO_ROOT / "benchmarks" / "tasks")}
    full_a = _read(FULLTEXT / "labels_a_v6.json")
    full_b = _read(FULLTEXT / "labels_a_v2.json")
    user_path = args.out / "user_adjudication.json"
    user = _read(user_path) if user_path.exists() else {"items": {}}
    old_a = {}
    old_b = {}
    for prefix, path in OLD_LABELS.items():
        old_a[prefix] = {
            f"{prefix}:{cid}": label for cid, label in _read(path)["labels"].items()
        }
    for prefix, path in OLD_LABELS_V2.items():
        old_b[prefix] = {
            f"{prefix}:{cid}": label for cid, label in _read(path)["labels"].items()
        }

    claims_by_id: dict[str, dict[str, Any]] = {}
    groups_by_id: dict[str, dict[str, Any]] = {}
    for group in groups:
        for claim in group["claims"]:
            claims_by_id[claim["item_id"]] = claim
            groups_by_id[claim["item_id"]] = group

    args.out.mkdir(parents=True, exist_ok=True)
    fulltext_dir = args.out / "fulltext"
    source_files: dict[str, str] = {}
    source_chars: dict[str, int] = {}
    group_files: dict[str, tuple[str, int]] = {}
    for index, item_id in enumerate(ITEMS, 1):
        claim = claims_by_id[item_id]
        source = groups_by_id[item_id]
        sha = source["source_sha256"]
        if sha not in source_files:
            filename = f"{_slug(source['source_title'], 60)}.md"
            path = fulltext_dir / filename
            chars = _write_fulltext(path, source["source_title"], _source_path(claim, tasks))
            source_files[sha] = f"fulltext/{filename}"
            source_chars[sha] = chars
        group_files[source["group_id"]] = (source_files[sha], source_chars[sha])

    lines = [
        "# P1 全文复核 · 5 条抽查",
        "",
        "> 这 5 条不是随机抽样，是**分层挑最容易暴露全文影响**的样本：1 条旧异议仍 partial、1 条旧异议变 supported、1 条 unsupported→supported、1 条 supported→unsupported、1 条 supported→partial（脚注）。",
        ">",
        "> 每条都附**完整解析论文 Markdown**，不是 900 字窗口；表格/图表类另附原页面截图。",
        ">",
        "> 截图版（表格/图表直接看原页面）：[spotcheck_5_screens.html](spotcheck_5_screens.html)",
        ">",
        "> 截图版已加宽，截图可点开原图；每条下面还有“展开整页上下文”。",
        ">",
        "> **用户回填已记录**：S01/S02/S03 `supported`，S04/S05 `unsupported`；AI 原标签保留，不覆盖。",
        ">",
        "> 判官模型 `deepseek-flash`，A_v6 主判 / A_v2 敏感性；这是抽查 AI 标签，不是盲标，也不是系统对比。系统名已隐藏。",
        "",
        "## 先看哪 5 条",
        "",
        "| 抽查 ID | 来源论文 | 原 900 字 A_v6/A_v2 | 全文 A_v6/A_v2 | 关注点 |",
        "|---|---|---|---|---|",
    ]
    focus = {
        "BA:baseline:aioir_002:r2:02": "旧异议：3.93 dB 是全部 LPG 还是 type+property？",
        "BA:baseline:aioir_003:r1:04": "表格行 vs 五个数据集/训练设定；旧 A_v6/A_v2 分歧",
        "ROS:report:aioir_003:10": "旧窗口说不支持；全文是否在 Fig.1 caption 支持",
        "BB:baseline:aioir_005:r1:05": "WeatherPrompt vs ADSM：claim 主语是否被换",
        "BA:baseline:aioir_004:r2:06": "DeepUPE 23.04 的脚注是否使比较失效",
    }
    for index, item_id in enumerate(ITEMS, 1):
        claim = claims_by_id[item_id]
        group = groups_by_id[item_id]
        lines.append(
            f"| `S{index:02d}` | {group['source_title']} | "
            f"{old_a[item_id.split(':', 1)[0]][item_id]} / {old_b[item_id.split(':', 1)[0]][item_id]} | "
            f"{full_a['labels'][item_id]} / {full_b['labels'][item_id]} | {focus[item_id]} |"
        )
    lines += ["", "---", "", "## 逐条抽查", ""]

    for index, item_id in enumerate(ITEMS, 1):
        claim = claims_by_id[item_id]
        group = groups_by_id[item_id]
        prefix = item_id.split(":", 1)[0]
        source_file, source_char_count = group_files[group["group_id"]]
        lines += [
            f"### S{index:02d} · `S{index:02d}`",
            "",
            "**Claim（全文）**",
            "",
            f"> {claim['claim_text']}",
            "",
            "**Evidence（报告引文）**",
            "",
            f"> {claim['evidence_text']}",
            "",
            f"**来源** · {group['source_title']}",
            "",
            f"**完整解析论文**：[{source_file}]({source_file})（{source_char_count:,} 字符；不是 900 字窗口）",
            "",
            f"- 快速定位：在全文里搜 `{SEARCH_HINTS[item_id]}`。",
            "",
            "**关键截图**（红框为关键证据）",
            "",
            f"![S{index:02d} 截图]({SHOT_FILES[item_id]})",
            "",
            f"> {SHOT_NOTES[item_id]}",
            "",
            f"- 原 900 字窗口：A_v6 `{old_a[prefix][item_id]}`，A_v2 `{old_b[prefix][item_id]}`",
            f"- 全文判官：A_v6 `{full_a['labels'][item_id]}`，A_v2 `{full_b['labels'][item_id]}`",
            f"- A_v6 理由：{full_a['reasons'][item_id]}",
            f"- A_v2 理由：{full_b['reasons'][item_id]}",
            "",
            "**你怎么抽查**",
            "",
            "1. 打开上面的完整论文 Markdown，用 claim 里的方法名或数字搜索。",
            "2. 看 claim 的主语、数字、数据集/设定、对比对象是否都在全文里。",
            "3. 判断 AI 的 `supported / partial / unsupported` 是否成立；不用重写整篇。",
            "",
        ]
        user_item = (user.get("items") or {}).get(f"S{index:02d}", {})
        if user_item:
            lines += [
                f"**你的判定（已回填）**：`{user_item.get('user_label', '')}`",
                "",
                f"> {user_item.get('note', '')}",
                "",
            ]
        else:
            lines += [
                "**你的判定**：☐ 同意 A_v6　☐ 应改 supported　☐ 应改 partial　☐ 应改 unsupported　☐ 无法判断",
                "",
                "**备注**：",
                "",
            ]
        lines += [
            "---",
            "",
        ]

    lines += [
        "## 说明",
        "",
        "- 这 5 条是分层样本，不能用来估计 175 条的总体支持率。",
        "- 表格/图表类以原页面截图为准；完整解析 Markdown 用于全文搜索，PDF 表格/脚注/双栏顺序仍可能有解析损失。",
        "- 发现截图裁切不合适或解析缺失，请在备注里指出页码/区域，我按原 PDF 重裁。",
        "- 你的抽查只校准这 5 条，不直接升级 `report_citation_support`；主指标仍是 `NOT_MEASURED`。",
        "",
    ]
    sheet = args.out / "spotcheck_5.md"
    sheet.write_text("\n".join(lines), encoding="utf-8")
    print(f"wrote {sheet} ({len('\n'.join(lines)):,} chars)")
    for key, file in source_files.items():
        print(f"  {key}: {file} ({source_chars[key]:,} chars)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
