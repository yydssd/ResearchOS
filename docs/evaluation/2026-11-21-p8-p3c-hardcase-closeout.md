# P3c 收口：8 条 hard-case 人工裁定 + A V2/A v3 实际效果比较

- **日期**：2026-11-21（Asia/Shanghai）
- **范围**：`docs/evaluation/p3c_heldout_v2/` 的 101 条 held-out v2 原件 + 8 条 hard-case 人工复核
- **状态**：**`PROBE_ONLY / NOT_A_GATE`**；gate 仍 **`SCREENING_ONLY`**、`human_calibration=false`；P8 仍 **`PARTIAL`**
- **纪律**：未改 prompt、未跑新 API、未读/打印 key、未覆盖既有 probe 产物

## 1. 这一轮试了什么

用户要求把两条路都试、最后比较实际效果：

1. **口径裁定**：claim 范围宽于 evidence 算 supported 还是 partial；逐字句遇比较对象未点名按 V2 的 present 还是 v3 的 partial。
2. **hard-case 人工深挖**：8 条三方分歧/误杀并集，逐条看 claim/evidence/上下文后给最终标签。

两条路都已走完。人工裁定结果写进 `labels_user.v2_hardcase.json`，不是预登记的四个变体之一。

## 2. 8 条人工裁定的结果

| claim_id | 人标 | 关键依据 |
|---|---|---|
| `010:11` | **unsupported** | “six benchmarks” vs “thirteen datasets”，核心数量直接矛盾 |
| `010:25` | **partial** | 在 SID/SDSD 之外加了 SDSD-indoor、LOL-v2-synthetic；>6 dB 核心成立 |
| `010:08` | **supported** | 逐字句；比较对象 SNR-Net 在相邻句，不要求本句点名 |
| `009:04` | **supported** | 训练 recipe 逐字相同；不要求相邻 ablation setting |
| `006:02` | **supported** | 逐字句；“the recent 7.” 截断但非矛盾 |
| `006:08` | **supported** | 表格碎片逐字相同，不是 unreadable |
| `007:24` | **supported** | 表头/方法名碎片逐字相同，不应 unclear |
| `006:04` | **supported** | “or” 后被 arXiv 戳记截断，逐字相同，不应 unclear |

**8 条命中率：A V2 6/8、A v3 5/8、B 2/8。**

### 2.1 口径结论

- **scope 不是单一维度**：
  - 核心数字被推翻 → `unsupported`（`010:11`）；
  - 核心成立、范围多出 → `partial`（`010:25`）。
- **逐字同一性是主锚点**：claim 与 evidence 逐字相同时，相邻句缺失的比较对象/qualifier **不单独触发降级**，除非有显式数字/实体矛盾。
- 因此 `010:08` 判 **supported**，V2 口径胜出；v3 的 “comparison object 必须点名” 过严。
- 同一原则也解释了 `006:02`、`006:08`、`007:24`、`009:04`、`006:04` 全部 supported。

## 3. 实际效果比较（101 条原件）

| 判官 | agreement | Wilson 95% | κ | PABAK | strict FP | supported recall | partial recall | unsupported recall |
|---|---:|---|---:|---:|---:|---:|---:|---:|
| **A V2** | **99/101 = 0.9802** | [0.9307, 0.9946] | **0.7433** | **0.9604** | **2** | 96/98 = 0.9796 | 1/1 | 2/2 |
| A v3 | 98/101 = 0.9703 | [0.9163, 0.9898] | 0.6572 | 0.9406 | 3 | 95/98 = 0.9694 | 1/1 | 2/2 |
| B | 96/101 = 0.9505 | [0.8893, 0.9787] | 0.4868 | 0.9010 | 4 | 94/98 = 0.9490 | 1/1 | **1/2** |

**排序：A V2 > A v3 > B。**

- A V2 与 A v3 只差 `010:08` 一条；99 vs 98 的 Wilson 区间高度重叠，**不是统计显著优势**。A V2 的胜因是“少一条新增误杀”，不是全面质变。
- A V2 剩余错误：`006:08`（表格碎片判 unclear）、`009:04`（训练 recipe 判 partial）；两条都是逐字句被 qualifier/可读性规则过度降级。
- A v3 额外错误：`010:08`；这正是 v3 新增 comparison 规则的代价，并被人工标签证伪。
- B 仍居末位：`010:11` 漏成 partial（unsupported recall 1/2），另有 4 条表格/截断句误杀。

## 4. 结论与门禁

1. **A V2 是当前最优的描述性判官**：99/101、κ 0.7433、PABAK 0.9604、FP 2；A v3 停止，不再作为候选。
2. **A V2 仍不是“校准通过”**：2 条逐字句过度降级未修；且这 2 条已参与本轮裁定，不能再用同一批 101 条证明修复有效。
3. **不能升级 gate**：101 条是 hard-case 富集样本（8 条专挑三方分歧），不是随机 held-out；少数类只有 **1 partial + 2 unsupported**，partial recall 1/1 只是单条。gate 维持 `SCREENING_ONLY`，P8 维持 `PARTIAL`。
4. **下一步若继续冲门禁**：需要新鲜、少数类足够的样本（partial/unsupported 各至少十余条）；A V2 可作为首选判官进入新样本验证。不要在 101 条上继续调 prompt。

> **2026-11-21 追加（0 API）**：确定性 verbatim 短路已实现（`src/research_os/reporting/verbatim_identity.py`）。97/101 逐字 claim 直接判 supported（脚注 correction 例外则 abstain），A V2/A v3 均达到 **101/101**、B **100/101**；dev 83 上 A v3 **83/83**、A V2 **81/83**。这仍不是 gate 通过，详见 `2026-11-21-p3c-verbatim-bypass.md`；W3b 计划见 `docs/superpowers/plans/2026-11-21-p3c-w3b-non-verbatim.md`。

## 5. 产物

| 文件 | 内容 |
|---|---|
| `p3c_heldout_v2/adjudication_sheet.md` | 用户已填的 8 条复核表 |
| `p3c_heldout_v2/labels_user.v2_hardcase.json` | 113 行最终人标；101 原件 98/1/2 |
| `p3c_heldout_v2/HARDCASE_RESCORE.md` | 8 条裁定、口径结论、重评分 |
| `p3c_heldout_v2/probe/hardcase_rescore.json` | 机器可读重评分（confusion/errors/recalls） |
| `p3c_heldout_v2/rubric_matrix.md` §10 | 四变体 + H 口径对照 |
| `p3c_heldout_v2/PROBE_REPORT.md` | 顶部已加 hard-case 裁定更新 |
| `2026-11-20-p8-p3c-v3-stop.md` | 顶部已加 held-out 复核补充，停止结论维持 |

## 6. 纪律留痕

- 未改任何 judge prompt；`strict-a-v2` / `strict-a-v3` / `baseline` profile 哈希未变。
- 未调用模型；本轮 0 API；所有数字为本地重算。
- 未读/打印 key；`adjudication_key.json` 只在用户标注后用于对照，未写回复核表。
- 原 `labels_user.json` 未覆盖；新增 `labels_user.v2_hardcase.json` 作为 hard-case 重评口径。
- 副本标签继承原件；`009:26` 随 `009:04` 更新为 supported。
