# 2026-12-03 · 外部审验后的第一批修复（版本绑定与预算边界）

## 背景

外部审验基于 `fd87b94`（2026-11-16）的克隆，结论是「可作为本地原型演示，按 §36 MVP-1 不通过」。
当前主分支是 `e0fd651`，中间有 129 个提交。审验里的 P0「问题到 memo 没接通」和 P1「CLI 失败抛
KeyError」在当前 HEAD 已经不成立（`--live` 链与 `report_path` 兜底都在这之后）；本文件只记录
**在当前 HEAD 仍可复现**、且本批真正改掉的部分。

## 复现（改前）

```
SourceCandidate(arxiv_id="2609.02839", arxiv_version="1", url=".../abs/2609.02839v1")
SourceCandidate(arxiv_id="2609.02839", arxiv_version="3", url=".../abs/2609.02839v3")
resolve_candidates(...)
-> works: 1, versions: 1, version=3, url=...v1
```

同一份 `resolve_candidates` 结果里，版本号取自 v3、地址取自 v1：任何绑定到该版本的引文，
都会指向一个从未被读取过的版本。发现层的 `dedupe_candidates` 也以 base id 为键，v1 在进入
resolver 之前就被删掉了。

## 改动

| 位置 | 改动 |
|---|---|
| `sources/resolver.py` | `_version_key` 纳入 `arxiv_version`；`_versioned_address` 把裸 `abs`/`pdf` 路由补成该版本自己的地址；canonical 仍取最新版，但不覆盖旧版 |
| `sources/discovery.py` | 去重键纳入版本；新增 `_dedupe_key` 单一定义；`collect_candidates` 支持总候选上限并在达到后停止调用 provider |
| `sources/fetch.py` | `pdf_url_for` / `arxiv_html_url` 均带版本后缀，缓存按带版本的地址哈希，v1 不会读到 v3 的正文 |
| `orchestration/supervisor.py` | discovery 增加 `max_candidates`（缺省为 run 剩余预算）；`run_deep_read` 修正 `max_sources or default` 把显式 0 当未设置的缺陷；同一 work 只读最新可读版本，并在汇总事件里同时给出 `selected` 与 `versions_available` |
| `main.py` | `POST /research` 返回切片实际结束状态（不再是 `CREATED`）；`/health` 只报 `database="configured"`，不回显连接串 |
| `cli.py` | `--max-candidates`（`run --live` 与 `discover`）、`--max-sources 0` 语义、负数由 argparse 拒绝 |
| `README.md` | 更正「provider 并发」为顺序循环；补两个上限与版本语义 |

## 验收

```
pytest -q tests/unit/test_resolver.py tests/unit/test_discovery_dedupe.py tests/unit/test_fetch.py \
  tests/unit/test_health_and_loader.py tests/unit/test_cli_sources.py tests/integration/test_deep_read.py
54 passed
```

新增/改写的回归点：

- v1+v3 → 1 work / 2 versions，`url` 分别为 `...v1`、`...v3`，canonical 为 v3；
- 同一版本由两个 provider 报告仍合并；同 provider 的 v1 与 v3 都保留；
- `pdf_url_for` / `arxiv_html_url` 带版本；
- `max_sources=0` 读 0 篇、`sources_deep_read` 保持 0、run 走 FAILED 且仍出 memo；
- 两个版本的同一 work 只读最新版，请求地址以 `v3` 结尾；
- `discover --max-candidates 1/0` 的总数分别为 1/0，cap 触发写 stderr；
- `POST` 与随后 `GET` 的状态一致（成功 COMPLETED、失败 FAILED）；
- `/health` 不出现数据库方言或口令。

## 仍未修（下一批）

1. **表格进不了证据链**：`documents/html.py` 仍把 `<td>` 平铺为文本，`evidence_extractor` 只收
   ≥60 字符的完整句。四数取舍、脚注、单位、行列关系都取不回来。
2. **L3 语义**：`method_description.py` 仍以「≥2 个内容词重合」判支持，否定/数值/条件/语气未过。
3. **P5 方向**：`_COMPARATIVE` 无否定分支，`does not outperform` 仍判 UP；`MAX_PAIRS` 在生成全部
   候选后才截断。
4. **对外部署**：仍无鉴权与逐 run 授权，POST 仍接收服务器本地路径。
5. **CI**：仓库仍无 workflow，回归与版本绑定未进流水线。

## 边界

本批只改代码与测试，不改任何已冻结的评估件（rules / SOP / rev3.2 / seed 作答 / v3.5 gate / P8），
也不触碰 `reports/` 下的历史产物。全量 `pytest -q` 仍有 23 条失败，全部是 `reports/bench-p8-round4/`
等 gitignored 产物缺失导致的既有失败，与本批改动无关。
