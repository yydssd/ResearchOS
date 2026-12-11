# P8 表格视觉证据验收（2026-12-09）

- 验收对象：2026-12-08 至 12-09 的 P8 表格视觉证据能力，包括来源契约、清单校验器、AnyIR 溯源、Uformer 独立试跑、HINet / PromptIR 第二轮独立样本、同格式表跨页/跨栏拼接。
- **结论：CONDITIONAL，不升 PASS；P8 仍为 `PARTIAL`。**
- 一句话：图能从原 PDF 重建，溯源也自洽；23 张卡已完成 **23/23 人工目视复核**（表框完整、表头/可见数值可读、表号归属正确，`human_visual_table`），21 张 primary 已全部绑定真实 claim；三份清单的生产简报门已清除。P8 仍不能升 PASS，因为 `citation_support` / `contradiction_recall` 未测量；人工目视复核也不是 OCR / 逐格机器 diff。

本次不验收 `citation_support` / `contradiction_recall` 的全量指标，也不替代人工盲标；P8 的整体状态不因本记录升级。

### 2026-12-09 补丁

- **校验器**：`check_files=True` 现在校验 `pdf_page` 的 `image_path` / `image_sha256`，不再只校验源 PDF。
- **生产简报**：`visual_tables.build_visual_brief` 识别 `research-os/table-evidence-manifest/v1`；支持 `pdf_page` 与 `author_html`；拒绝 `unreviewed` / `contested`；`primary` 必须带 `claim_id`，一 claim 只能一个 primary。
- **测试**：新增 `tests/unit/test_visual_table_brief_unified.py`（8 条）与校验器 2 条单测（PDF 图哈希、`reviewed` 必须带 `reviewer`）；旧简报 6 条不回归。
- **验证**：全量 `pytest` 1396 passed / 25 skipped / 2 xfailed / 1423 collected，exit 0。
- **未补**：自动定位、严格 0 横线样本仍未完成；claim 绑定已在 12/9 补齐（见下条）。
- **复核台改 link-only（12/9）**：`review.html` 不再嵌截图，23 个表号直接跳 arXiv HTML 表锚点/PDF 页；页面主判断仍是“定位正确/定位不对/未看”，但 `checks` 已按人工确认补回 `frame` / `numbers` / `ownership`，并在清单中写 `review.level=human_visual_table`。
- **人工目视复核已落盘（12/9，ssd）**：`review.json` 23 reviewed / 0 unreviewed，每条 `checks` 为 `location/frame/numbers/ownership` 全 true；三份 `*.reviewed.json` 副本已生成并通过 `validate_manifest(check_files=True)`，原件未动。
- **claim 补录与绑定（12/9）**：为 AnyIR Table 6 / Table 9、Uformer Table 2 各补 1 条表级 claim（`c_68bc6c0fc596`、`c_f620c1b3fe3c`、`c_3b866b9a8e7c`），证据分别来自对应表的行级 `evidence`；其余 18 张 primary 复用同 run 既有 claim。21/21 primary 已写入三份 `*.reviewed.json`，账本补录前备份为 `bench.db.bak-20261209-claim-supplement`。`apply_review.py` 重跑会保留已绑定 claim，不再回退成空。

---

## 1. 冻结件

| 项 | 文件 | 字节 | SHA256 |
|---|---|---:|---|
| 来源契约 | `docs/research/table-visual-evidence-contract.md` | 5,759 | `631e0a839bb483f290e78288d6b2f4c3c440eb4c354b33fb6eaa69eabf400aef` |
| 清单校验器 | `src/research_os/reporting/table_manifest.py` | 11,807 | `5c99a489ad2f0b121626405adf4161a8ac876ed94f6f97a2eaba992361e9e651` |
| 生产简报集成 | `src/research_os/reporting/visual_tables.py` | 14,623 | `fe92c299d76602fd78f4ce3bb34de15ce278d865b2a83edb59438f5a018a911f` |
| 校验器单测 | `tests/unit/test_table_manifest.py` | 6,175 | `d4bdcc58e2ff6a784a21b8803dce4bef3e0d82e0b70e958bd793bd4ebc79b3fd` |
| 统一清单简报测试 | `tests/unit/test_visual_table_brief_unified.py` | 4,906 | `6520e7b126632439c06b22a703dacb4c2c38ed00b2445a39239f6608b666e855` |
| README 状态行 | `README.md` | 44,033 | `5016cef0ac91441f4ba6f2b2267a78c8202374480dc15452acafa47784974d1f` |
| 简报用法 | `docs/research/table-screenshot-brief.md` | 1,771 | `0049cbdb5043b431b79a9e743818611bc3c4eecb039c5f5d97ae0b0a9c1347f2` |
| AnyIR 统一清单 | `reports/.../screenshot-borderless-real-v1/unified-manifest.json` | 8,503 | `f2e8350012eea56e370db9faef8a4f56adf4e4fde6e77780de52d5801bac3e71` |
| Uformer 清单 | `reports/.../screenshot-independent-uformer-v1/manifest.json` | 9,919 | `2f3d55f4f51590f2576e5ef57241b17ecd2666d6b501850b9c1b09348959c44d` |
| 第二轮清单 | `reports/.../independent-round2-v1/manifest.json` | 4,138 | `5173a85ae3ed35b2c8f8a230559787c05558c148998f76a3d02c1d5502659ca9` |
| 第二轮评分 | `reports/.../independent-round2-v1/score.md` | 5,492 | `7aac7455659255e6b7981ec9e0c145e6880111b47bf094187dbaa5c2da69ad88` |
| 跨页/跨栏拼接图 | `reports/.../pairs-side-by-side/hinet-table4-table6-side-by-side.png` | 233,599 | `22fa270639d4e80b5d88779e0272c381a4ffb10cf87e38698c511894bb0988ac` |

固定快照：

- AnyIR `snapshots/anyir-v2.html`：591,904 B，`853c675b67fc03ea61331cfe90612d96d5122e5802e753bfac997ae4163ac3d4`。
- Uformer `snapshots/uformer-v2.html`：326,151 B，`c82fc6693bbb00104c6d1db9aa5808edc3c4dc59ef44a5fa0e4213311348f4c7`。
- HINet `snapshots/hinet-v2.html`：280,072 B，`757bcd40adedeba9a22f865bf5b207a78baeb3178ea97b4484c4122e88b1a699`。

---

## 2. 机械检查

| 检查 | 结果 | 说明 |
|---|---|---|
| 三份清单 schema | **3/3 PASS** | `validate_manifest(..., check_files=True)` 全部通过 |
| HTML 快照/图片哈希 | **PASS** | AnyIR 8 卡、Uformer 10 卡均绑定快照与 PNG |
| PDF 裁切可重建 | **3/3 PASS** | 按 `source_sha256 + page + crop_points + 3x` 重渲染，PNG hash 与清单一致 |
| `secondary` 带 cells | **0 张** | HINet 两张 HTML 卡均无 cells |
| 一 claim 一 primary | **PASS** | 21/21 primary 带唯一 `claim_id`；3 条新增 claim 均有对应表级 evidence 关系 |
| 复核状态 | **23/23 人工目视 reviewed** | `review.level=human_visual_table`，`location/frame/numbers/ownership` 全 true；人工目视，不是 OCR 逐格 diff |
| 生产简报读新清单 | **PASS（代码）** | 新分支按 `schema` 识别统一清单；round2 真实清单现在报 `Only reviewed cards...`，不再是 `KeyError` |
| 生产简报复核门 | **PASS（代码）** | `unreviewed` / `contested` 卡直接拒绝；临时补 `reviewed` 后 3 张 PDF 卡渲染出 3 个 assets |
| 生产简报支持 `author_html` | **PASS（代码）** | AnyIR 8 张 HTML 卡临时补 `reviewed` 后渲染出 8 个 assets；新增 8 条统一简报测试 |
| 校验器检查 PDF 图哈希 | **PASS** | 把 `image_sha256` 改成 64 个 0，现在会被拒绝；新增 1 条单测 |
| 校验器强制 reviewer | **PASS** | `reviewed` 卡必须带非空 `reviewer`；新增单测覆盖 |

生产简报的实测探针：

```text
round2 reviewed + 3 primary claims -> RENDERED, 3 assets
AnyIR reviewed + 8 primary claims -> RENDERED, 8 assets
Uformer reviewed + 10 primary claims -> RENDERED, 10 assets
pdf image_sha256 = 0*64, check_files=True -> ValueError image hash
```

补丁后的边界：三份 reviewed 清单现在都能通过复核门和 claim 门；`Primary cards need claim_id` 已不再是阻断。仍不能据此签 P8 PASS，因为 `citation_support` / `contradiction_recall` 未测；人工目视复核证明的是表框、可读性和归属，不是 OCR 逐格机器 diff。

---

## 3. 测量结果

| 项目 | 结果 | 边界 |
|---|---|---|
| 手工框裁切 | 5/5 图完整（3 张表） | 单执行者、框是人工给的，不是定位能力 |
| PDF ↔ HTML 数值抽样 | 2/2 双源表，7 行一致 | 只抽 HINet Table 4 / 6，不是全表 OCR |
| 现有 `extract_pdf_tables()` | 0/3 可用 | Table 4 漏表；Table 6 列塌成 1 列；PromptIR 0 行 0 列 |
| 自动定位 V4 | 1/3 | HINet 稀疏横线表 0/2；PromptIR 标准表 1/1 |
| 严格 0 横线原生 PDF | 未找到 | 本地全库扫描 `total 0`；HINet 是 2–4 条分组线、无逐行线 |
| 同格式表跨页/跨栏拼接 | 手工侧拼通过 | `Table 4` p5 + `Table 6` p6，向右拼接；生产简报不支持 |
| 人工双复核 | 未做 | 当前单执行者，AI 标注不等于真人盲标 |

---

## 4. 判定

| 验收项 | 判定 | 依据 |
|---|---|---|
| 来源契约与优先级 | **PASS** | 三类来源、PDF/HTML 优先级、conflict/review 规则已写死 |
| 清单 schema 与文件校验 | **PASS** | 3/3 清单通过；HTML 快照与 PNG hash 一致 |
| PDF 裁切可复现 | **PASS** | 3/3 PDF 卡重渲染 hash 一致 |
| AnyIR 溯源修复 | **PASS（仅开发回放）** | 8 卡绑定 v2 快照；根目录 v1 已标“勿用”；单篇开发回放，不是泛化 |
| Uformer 独立试跑 | **PARTIAL** | 10/10 在线抓取、人工目视 10/10；机器数值一致率未测，单篇 |
| 第二轮独立样本 | **PARTIAL** | 3 表、5 图；手工 5/5、人工目视 5/5；自动 1/3、解析 0/3 |
| claim 绑定 | **PASS** | 21/21 primary 有 `claim_id`；3 条缺口表补了表级 claim 并关联 evidence |
| 人工复核门 | **PASS（人工目视复核）** | 23/23 `human_visual_table`；框/可读/归属人工确认，不是 OCR 逐格机器 diff |
| 生产简报集成 | **PASS** | 统一清单、PDF/HTML、复核门、claim 门均已接入；三份清单实测渲染 3/8/10 个 assets |
| 跨页/跨栏拼接 | **EXPERIMENTAL** | 手工拼图可用；未进入生产路径，也无自动分段 |
| 全量回归 | **PASS** | 1396 passed / 25 skipped / 2 xfailed / 1423 collected，exit 0 |
| 提交状态 | **OPEN** | HEAD `034e48c`；契约、校验器、简报集成、单测、README 改动未提交 |

**总判定：claim 门通过，但仍不能签 P8 PASS。** 可以签“表格视觉证据工具链 + claim 绑定链路通过”：契约、校验器、PDF 重渲染、AnyIR 溯源、三份清单的 claim 绑定、人工目视复核和生产简报渲染都已自洽；不能签“P8 引用证据整体通过”，因为 `citation_support` / `contradiction_recall` 未测量，且人工目视复核不是 OCR 逐格机器 diff。

**补充口径（12/9，ssd 确认）：** 23 张卡的 `review.level` 已写为 `human_visual_table`，`checks` 为 `location/frame/numbers/ownership` 全 true；这是复核人对表框、表头/可见数值可读性和表号归属的人工确认，不是自动 OCR 或逐格数值 diff。

---

## 5. 阻断项与最小修复

1. **绑定 claim（已补）。** 21 张 primary 已带唯一 `claim_id`；AnyIR Table 6 / Table 9、Uformer Table 2 的 3 条表级 claim 已补并关联 evidence。剩下要做的是逐条抽查 claim 文本是否准确，而不是再补 id。
2. **补复核（已补人工目视）。** 复核台链接优先后，`ssd` 已确认 23/23：表框完整、表头/可见数值可读、表号归属正确，记录为 `human_visual_table`。这仍不是 OCR 逐格机器 diff；若要自动逐格，需要另做单元格 OCR/对齐。
3. **生产简报集成（已补）。** `build_visual_brief` 已识别统一清单，支持 `pdf_page` 与 `author_html`，按 `review.state` 拒绝 `unreviewed` / `contested`。
4. **校验器 PDF 图哈希（已补）。** `check_files=True` 现在校验 `image_path` / `image_sha256`；新增单测覆盖篡改。
5. **自动定位降级（未补）。** HINet 0/2 证明 V4 在无逐行线时弃判；没有新定位器前，这类表应登记 `review_required`，不得用手工框冒充自动定位。
6. **严格 0 横线样本（未补）。** 本地语料 `total 0`；需外部语料或非 arXiv 出版商 PDF，单独验证。
7. **修正文档口径（已补）。** README 的“跨页续表双页输出”已标为“手工实验，未进生产”，不再被读成生产简报能力。
8. **提交与冻结（未补）。** 契约/校验器/简报集成/单测/README 先提交；报告目录按项目惯例冻结，不再改图。

复核入口（2026-12-09）：`reports/p8-2026-12-07-blind-v1/review-packet/review.html` 是**链接优先**复核台：23 张卡不嵌截图，表号直接跳 arXiv 表锚点/PDF 页；页面主判断是“定位正确/定位不对/未看”，记录已补 `frame` / `numbers` / `ownership`，可导出 `review.json`；`apply_review.py` 只生成 `*.reviewed.json` 副本，不动原件。当前记录为 `ssd` 的 23 reviewed / 0 unreviewed，`review.level=human_visual_table`，21/21 primary 已绑定 claim；重跑 `apply_review.py` 会保留已绑定 claim。

---

## 6. 复现

```powershell
cd D:\ResearchOS
$env:PYTHONPATH='src'
D:\Anaconda\python.exe -m pytest tests\unit\test_table_manifest.py tests\unit\test_visual_table_brief.py tests\unit\test_visual_table_brief_unified.py -q --no-header
D:\Anaconda\python.exe -m pytest -q --no-header
```

清单校验与 PDF 重渲染见本轮验收探针；三份清单均可用 `validate_manifest(..., check_files=True)` 复跑。
