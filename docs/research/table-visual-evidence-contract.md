# 表格视觉证据：来源优先级、清单契约与评分口径

适用于 P8 的表格截图/裁切证据。目标是让“图来自哪里、能不能重建、支持哪条 claim”三件事在清单里一次说清，避免把作者 HTML 的截图当成 PDF 页的证据，也避免在无横线 PDF 上猜边界。

## 1. 三类来源

| `source_kind` | 定义 | 可重建性 | 允许的 authority |
| --- | --- | --- | --- |
| `pdf_page` | publisher / arXiv PDF 的物理页，按 `crop_points` 裁切 | 可重建：同一 PDF + 同一矩形 + 3x 渲染，PNG hash 必须一致 | `primary` / `secondary` |
| `author_html` | 作者或 arXiv 官方 HTML 的语义表节点（`figure.ltx_table`），按 DOM 锚点 + viewport 截取 | 半可重建：需同一 HTML 快照 + 同一锚点 + 同一视口；PNG hash 一致 | `primary` 仅当 claim 定位到 HTML；否则只能 `secondary` |
| `review_required` | 无横线、跨页、旋转、扫描、重叠等无法唯一确定边界的表 | 不产图 | 不入清单，只登记待复核 |

`author_html` 不是“原 PDF 的另一种渲染”。HTML 与 PDF 是两份 artifact，版式、列宽、数字格式都可能不同；它不能静默替代 PDF 页。

## 2. 来源优先级

1. **claim 定位到 PDF 页/表号** → 必须用 `pdf_page` 作为 `primary`。HTML 截图只能作 `secondary` 插图，且不得携带 `cells`、不得作为数值依据。
2. **claim 定位到 HTML 章节/表号** → 用 `author_html` 作为 `primary`；PDF 可作 `secondary` 对照。
3. **两边都能截到但内容不一致** → 生成 `source_conflict` 记录，两张图都保留、标 `contested`，禁止择一后静默使用；进人工复核。
4. **只有 HTML、没有本地快照与 `document_sha256`** → 不得进入 brief 或 memo。
5. **PDF 无横线且定位不唯一** → `review_required`，不产图；不得用 HTML 截图“补位”成 PDF 证据。

## 3. 清单 schema `research-os/table-evidence-manifest/v1`

```json
{
  "schema": "research-os/table-evidence-manifest/v1",
  "run_id": "run_xxx",
  "created_at": "2026-12-08T00:00:00+08:00",
  "cards": [
    {
      "id": "uformer-table-1",
      "claim_id": "P8-xx",
      "source_kind": "pdf_page",
      "authority": "primary",
      "review": {"state": "reviewed", "reviewer": "owner", "reviewed_at": "..."},
      "table_label": "Table 1",
      "source_sha256": "<pdf sha256>",
      "page": 5,
      "crop_points": [x0, y0, x1, y1],
      "image_sha256": "<3x png sha256>",
      "cells": [
        {"method": "...", "dataset": "...", "metric": "PSNR",
         "condition_raw": "σ=15", "shown": "31.76", "pdf_rect": [x0,y0,x1,y1]}
      ]
    },
    {
      "id": "anyir-table-5",
      "claim_id": "P8-xx",
      "source_kind": "author_html",
      "authority": "primary",
      "review": {"state": "reviewed", "reviewer": "owner", "reviewed_at": "..."},
      "table_label": "Table 5",
      "document_url": "https://arxiv.org/html/2504.14249v2",
      "document_version": "v2",
      "document_sha256": "<archived html sha256>",
      "snapshot_path": "snapshots/anyir-v2.html",
      "dom_id": "S4.T5",
      "viewport": {"x": 389, "y": 11921, "width": 807, "height": 692, "scale": 1},
      "image_path": "anyir-html-table-5.png",
      "image_sha256": "<png sha256>",
      "figure_sha256": "<table node markup sha256>"
    }
  ]
}
```

硬性字段：

- 顶层：`schema`、`cards`（非空）、`run_id`、`created_at`。
- 公共：`id`（小写 slug，唯一）、`source_kind`、`authority`、`review.state`（`unreviewed` / `reviewed` / `contested`）、`table_label`、`image_sha256`（64 hex）。
- `pdf_page`：`source_sha256`（64 hex）、`page`（≥1）、`crop_points`（4 个有限数，`x0<x1`、`y0<y1`）。
- `author_html`：`document_url`（http/https）、`document_version`、`document_sha256`（64 hex）、`dom_id`、`viewport`（x/y/width/height/scale，宽高 > 0）；建议 `snapshot_path` 与 `figure_sha256`。
- `cells` 仅允许出现在 `pdf_page` + `primary` 卡片上；每个 cell 必须带 `method`、`dataset`、`metric`、`condition_raw`、`shown`、`pdf_rect`。
- `secondary` 卡片不得有 `cells`。

## 4. 三项评分，分开报

每张表按卡片计，不按像素计：

| 维度 | 定义 | 通过条件 |
| --- | --- | --- |
| 框完整率 | caption、表头（含合并表头）、全部数据行、脚注/表注都在框内；不含邻表、正文、图 | 人眼逐项核对，缺一即不通过 |
| 数值一致率 | 抽样单元格的 `shown` 与原文读数一致（含单位、条件）；不 OCR 全表 | 抽样格全对；任一错即该卡不通过 |
| 归属正确率 | 表号、数据集、方法列、指标列与 claim 指向的表一致 | 表号/数据集/方法任一错位即不通过 |

三个维度独立报，不得用“总数 8/8”合并代替。

## 5. 复核状态机

- `unreviewed`：不得进入 brief / memo。
- `reviewed`：至少一名复核者逐项核对三轴；单复核者需注明“single reviewer”。
- `contested`：两条来源冲突或复核意见不一致；必须同时保留两图和冲突说明，交人工裁决。
- 生产简报已接入本清单：`primary` 卡必须带 `claim_id`，一 claim 只能一个 primary；未复核或未绑定 claim 的卡会被拒绝，不会静默出简报。

## 6. 冻结与复现

- PDF：`source_sha256` + `page` + `crop_points` + 3x PNG hash。
- HTML：本地快照 + `document_sha256` + `document_version` + `dom_id` + `viewport` + PNG hash + 表节点 markup hash。
- 清单写成后不得改图；任何重新裁切/重截都生成新卡片 id。
- 统计泛化时必须用未参与开发的论文，并按论文/版式分组，不把同篇的每张表当独立样本。
