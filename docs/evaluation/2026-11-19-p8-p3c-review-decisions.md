# P3c 复核决策记录（第二轮，2026-11-19）

- **日期**：2026-11-19（Asia/Shanghai）
- **仓库**：`D:\ResearchOS`；本轮基线 **`8bc8e17e`**（首轮验收后由 MainAgent 提交，父提交 `c3db117`）；**本轮改动未 commit**
- **本轮性质**：对 P3c 首轮交付的**人工复核**，落档 4 条 claim 裁决 + 1 条口径裁决，并修复 3 处实现缺陷
- **成本**：**0 API**；未重跑 judge、未重跑 P3 合成、未改冻结 packet / P3 原件 / `render_memo`
- **上游**：`docs/superpowers/plans/2026-11-19-p3c-metric-validity.md`、`docs/evaluation/report-support-full/user_adjudication.{json,md}`

---

## 1. 四条真人裁决

| claim_id | 用户裁决 | 依据 | 对总量的影响 |
|---|---|---|---|
| `report:aioir_005:01` | **partial** | 报告丢了 “reducing diffusion steps” 限定；24.75 dB 与该设置绑定 | 扣分 |
| `report:aioir_004:03` | **partial** | 同段脚注明确说 DeepUPE5 的量化结果 [100] 有误；0.69 dB 不是干净比较 | 扣分 |
| `report:aioir_004:08` | **supported** | claim 与论文原句一致；`σ=15\sigma=15, 2525, 5050` 是 PDF 抽取伪影，不是数值不符 | A/B 本已 supported，总量不变 |
| `report:aioir_003:02` | **supported** | 论文表格与所引基线论文指标对照可直接确认；**属作者自报比较，非独立复现**（该限定写进 reason） | 同上 |

结果：**33 supported / 2 partial / 0 unsupported / 0 unclear**；strict **33/35 = 0.9429**、lenient **1.0**；`user_reviewed = 4`、`resolved_conflicts = 2`、`confirmed_supported = 2`。`calibration.json` / `score.json` 未被改写。

---

## 2. 展示层清洗（用户拒绝在标注表看到乱码）

### 2.1 规则（`src/research_os/reporting/display_clean.py`）

顺序冻结：`ligature → sigma_dup → digit_pair_dup → hyphen_join → hyphen_compound → whitespace`

| 规则 id | 处理 | 例 |
|---|---|---|
| `ligature` | ﬁ→fi、ﬂ→fl、ﬀ→ff、ﬃ→ffi、ﬄ→ffl、ﬅ→st | `Speciﬁcally` → `Specifically` |
| `sigma_dup` | 折叠重复的 σ（允许 `σ=15` 与 `\sigma=15` 混合形态） | `σ=15\sigma=15` → `σ=15` |
| `digit_pair_dup` | 前后半完全相同的**整数**、长度 ≥4 才折半；小数不动 | `2525, 5050` → `25, 50` |
| `hyphen_join` | 真正行末断词，整词合并（左小写结尾 + 右小写开头） | `Partic- ularly` → `Particularly`；`restora- tion` → `restoration` |
| `hyphen_compound` | 复合词**保留连字符**、只去掉跨行空格 | `Spatial- Frequency` → `Spatial-Frequency`；`Challenge- 60` → `Challenge-60` |
| `whitespace` | `\s+` → 单空格、去首尾 | 换行/多空格折叠 |

验收样例：`(σ=15\sigma=15, 2525, 5050)` → **`(σ=15, 25, 50)`**（`report:aioir_004:08`、`report:aioir_001:05` 共用该句）。

### 2.2 两条必须记录的设计取舍

1. **`sigma_dup` 允许多形态匹配**：真实 packet 是"已渲染 `σ=15` + LaTeX 残留 `\sigma=15`"的混合形态，按字面假设"两侧都是 `\sigma`"会漏清洗（首版实现就漏了）。
2. **`digit_pair_dup` 门槛设为 ≥4 位**：字面的"偶数长度两半相同即折半"会把真实计数 `11` 压成 `1`，把 `11-degradation test sets` 变成 `1-degradation`。实际伪影都是"两位数字被复制成四位"，故只对 ≥4 位生效。

### 2.3 清洗范围与审计

- 共清洗 **12 条 evidence**：σ+digit 2 条（`001:05`、`004:08`）、ligature 1 条（`004:01`）、`hyphen_join` 5 条（`002:03`、`003:02`、`004:04`、`004:05`、`005:03`）、`hyphen_compound` 4 条（`002:05`、`003:06`、`005:05`、`005:08`）。claim 文本无需清洗。
- **仅展示层**：`annotation_pack.json`、`annotation_sheet.csv`、judge packet、P3 原件**全部保持原样**。
- 审计：`annotation_pack_clean.json` 每条保留 `original_evidence_text` 与 `evidence_display_note`（实际应用的规则 id），可逐条回查原串。
- 幂等：对清洗结果再跑一次，输出不变、规则列表为空。

---

## 3. hard-negative：`no_candidate` 的根因与修复

### 3.1 根因

`scripts/build_report_hard_negatives.py::_tokens` 用 `MIN_TERM_LEN = 4` 过滤内容词，**把 3 字母全大写缩写（`DND`、`SIDD`、`VDN`）整类排除**。于是 `report:aioir_004:02` 与同源句（"compared to VDN … 0.44 dB on SIDD and 0.50 dB on DND"）的共享词集合里只剩 `compare`/`gain`/`demonstrates` 这类虚词（均被停用词过滤），共享词数达不到 2，被判 `no_candidate`。

这不是"没有候选"，是**词表把唯一的实体锚点丢了**。

### 3.2 修复

长度 ≥4 照旧计入；**长度 ==3 且原文全大写**的 token 也计入（在保留大小写的原始文本上判 `isupper()`）；停用词与 ≤2 长度照旧排除。

### 3.3 重建结果

| 项 | 值 |
|---|---|
| n | **35** |
| no_candidate | **0**（原 1） |
| 逐任务 | 001 5/5、002 7/7、003 7/7、004 8/8、005 8/8（claims / with_candidate） |
| 共享词 | min **2** / max **11** / mean 4.86 |
| `report:aioir_004:02` | 候选 **`e_1f17bc10356e`**（≠ 被引 `e_1f40034235ed`），共享词 `dnd`、`sidd` |

### 3.4 规则放宽带来的 5 处候选替换（其余 30 条不变）

| claim | 旧 → 新候选 | 新共享词 | 原因 |
|---|---|---|---|
| `aioir_001:04` | `e_4903bf43c41b` → `e_86bed9407e7e` | fps, frames, second | `FPS` 缩写进入词集，新候选 3 词 > 旧 2 词 |
| `aioir_002:05` | `e_28640da46d50` → `e_b94fec45deff` | challenge, euvp, squid, u45, uccs, uif, uiqi | 7 词 > 6 词 |
| `aioir_003:06` | `e_045a212320b9` → `e_6e4c8bd5f876` | 同上 7 词 | 同上 |
| `aioir_004:01` | `e_a83967b96003` → `e_1f40034235ed` | dnd, sidd | 同为 2 词，平局按 evidence_id 升序 |
| `aioir_005:08` | `e_2298fd313217` → `e_30d35e744cb0` | frequency, generator, mmoe, prior, spatial, uir | `UIR` 缩写进入词集，6 词 > 5 词 |

这 5 条仍满足：同 run、同 source version（1 条跨来源兜底为 `005:01`）、候选 ≠ 自身被引 evidence、共享 ≥2 词。

### 3.5 仍然不是真值

包内每条仍是 `expected="insufficient"` + `needs_adjudication=true`；共享词只表示同主题，**不能**据此算 precision / recall。

---

## 4. κ 语义与门禁（本轮语义变更）

### 4.1 旧口径的两个问题

1. 任一侧单类别就记 `kappa=null`，于是 judge A（35 条全 `supported`）恒为 null —— 但 A 与 34/1 的输入**是可算的**：`p_o=0.9714`、`p_e=0.9714`，κ 就是 **0.0**（"没有超出随机的一致性"，不是"没有数据"）。
2. `null` 与 `0.0` 混同后，"门禁为什么没过"说不清；且 gate 原先只看 consensus，没有强制 A/B 两侧都可算。

### 4.2 新口径

- `compare()` 仅在 **`n == 0`** 或 **`p_e >= 1.0`** 时返回 `null`；其余按公式计算（含单侧常数）。
- `degenerate` 保留，但**降级为诊断位**（"任一侧单类别"），不再等同于"κ 不可算"。
- gate：`MEASURED_CANDIDATE` 当且仅当 `annotator_kind=="human"` **且** `n>=30` **且** `kappa.A` 与 `kappa.B` 均非 null **且** `min(kappa.A, kappa.B) >= 0.60`；否则 `SCREENING_ONLY`。
- 新增 `consensus_kappa`（A/B 最小值）与 `consensus_basis="min(kappa.A,kappa.B)"`；**subagent 的 κ 只作诊断，不进 gate**。

### 4.3 本轮实测

| 对照 | agreement | κ | PABAK | 说明 |
|---|---:|---|---|---|
| judge A | 0.9714 | **0.0**（原误记 null） | 0.9429 | A 全 supported；`p_e=0.9714<1` 故可算 |
| judge B | 1.0000 | 1.0000 | 1.0000 | |
| 既有子 agent | 0.9429 | −0.0294 | 0.8857 | 仅诊断 |

`consensus_kappa = 0.0`；gate **`SCREENING_ONLY`**；`human_calibration = false`。

> 结论：κ=0.0 是"两个标注者之间没有超出随机的一致性"，比恒记 null 更诚实。`SCREENING_ONLY` 的判定理由是 **min(A,B)=0.0 < 0.60**，不再依赖"κ 不可算"这个含糊说法。

---

## 5. 标注表整理

| 文件 | 用途 | 约束 |
|---|---|---|
| `p3c/annotation_pack_clean.json` | 展示版盲标包 | 35 条；item 9 键（`task_id, claim_id, claim_text, claim_text_original, claim_display_note, evidence_text, original_evidence_text, evidence_display_note, source_title`）；无 `source_excerpt` |
| `p3c/annotation_sheet_clean.csv` | 人可直接标注的表格 | 表头恰好 `task_id,claim_id,claim_text,evidence_text,source_title,label,reason`；**35 行**；`label`/`reason` 全空；单行记录、无嵌入换行；无 `\sigma`/`2525`/`5050`/`SpatialFrequency`/`Challenge60` |
| `p3c/annotation_review.md` | 逐条可读复核清单 | 按 task 分组 5/7/7/8/8；每条含清洗后 claim/evidence/source + 空 `label:` / `reason:` |

审计版 `annotation_pack.json` / `annotation_sheet.csv` 原样保留、未改。

---

## 6. hard-negative 抽样复核（模型标注，非真人）

独立子 agent 只读 `hard_negatives.json`，抽 6 条（含必选的 `004:02`，跨 001–005 五个任务）：

| claim_id | 判定 |
|---|---|
| `report:aioir_001:02` | plausible_hard_negative |
| `report:aioir_002:04` | plausible_hard_negative |
| `report:aioir_003:02` | **not_hard_negative** |
| `report:aioir_004:04` | plausible_hard_negative |
| `report:aioir_005:02` | plausible_hard_negative |
| `report:aioir_004:02` | **plausible_hard_negative** |

分布：5 / 1 / 0（plausible / not / unclear）。

- `004:02` 的理由正是硬负例应有的形态：数据集对上（SIDD、DND），但**对照实体不同**（证据比 VDN，claim 比 CBDNet）且**数值不同**（0.44/0.50 dB ≠ 8.94/1.82 dB）。
- `003:02` 被判 not_hard_negative，因为候选句其实支持该 claim（同 UniUIR、同水下 SOTA 比较）——这与用户把 `003:02` 判为 supported 相互印证。
- 身份 `model-annotated`，**不冒充真人**；结果只说明这批候选的形态分布，不能当 precision/recall。

---

## 7. coverage 口径等级（补充裁决）

| 指标 | 等级 | 值 |
|---|---|---:|
| `report_critical_fact_coverage`（exact） | **主指标** | 10/15 = 0.6667 |
| `report_critical_fact_coverage_loose`（loose） | **副指标 / 诊断** | 12/15 = 0.8000 |

- loose 不替代 exact、**不称"语义支持"**、**不用于升级 `report_citation_support`**；它的唯一用途是暴露 exact 因改写而低估的部分（`003 cf2`、`005 cf1`）。
- `reports/p8-closeout-p3c/coverage.md` 的「口径限制」段已写入该等级说明（由复算脚本生成，重跑不会丢）。
- 未重算 coverage；数值沿用首轮。

---

## 8. 未改动与约束核对

| 项 | 状态 |
|---|---|
| `judge_A.json` / `judge_B.json` / `contrast_pairs.json` / `calibration_subset.json` / `packet_manifest.json` | 未改（sha256 前列不变） |
| `score.json` / `calibration.json` | 未改 |
| `p3c/annotation_pack.json` / `annotation_sheet.csv` | 未改（审计版） |
| `reports/p8-closeout-p3/` 5 份 md + `summary.json` + `scorecard.json` | 未改 |
| `render_memo` | 未改 |
| `bench.db` / `research_os.db` | 未写（`mode=ro` 读取） |
| API 调用 | **0** |
| commit | 本轮随本记录同一提交入库；首轮 `8bc8e17`（12:38）不含本轮文件 |

---

## 9. 已知偏差（已接受，供后续裁决）

1. `hard_negatives.json` 的 `by_task` 是嵌套计数 `{claims, with_candidate, no_candidate}`，条目只挂 `items`。
2. `coverage.json` 的 fact 条目在 10 个契约键之外，另带 `exact`、`exact_claim_ids`、`exact_reason` 三个诊断键。
3. `hard_negatives` 的 `report:aioir_004:01` 候选复用了 `004:02` 的被引 evidence —— 具体是**双向互换**：`004:01` 候选 `e_1f40034235ed` 是 `004:02` 的被引句；`004:02` 候选 `e_1f17bc10356e` 是 `004:01` 的被引句。按“只排除自身被引 evidence”的规则允许；若改为**全局排除任何 claim 的被引 evidence**，`004:02` 不会回到 `no_candidate`，但会改用表格行候选（`e_e09522d77486` / `e_f4d31ff53453`），失去当前这条干净的 VDN 句，hard-negative 质量下降。**建议接受，不收紧**。
4. `hyphen_join` / `hyphen_compound` 的判定启发式是“右段小写字母才整词合并”，未写进契约；两侧全大写的断词形态可能归类不稳。
5. `digit_pair_dup` 的 ≥4 位门槛是为保护真实两位数重复（`11`）所设；若将来出现三位/六位真实重复数字，需重新评估。

### 9.1 三处偏差的影响与建议

| 偏差 | 实际结构 | 影响 | 建议 |
|---|---|---|---|
| `by_task` 嵌套计数 | `{task: {claims, with_candidate, no_candidate}}`，条目只挂 `items` | 纯展示结构；无下游消费者依赖扁平计数；数据完整 | 保留；若外部脚本要扁平，再加 `by_task_flat` 别名，不改现有结构 |
| `coverage.json` 多 3 个诊断键 | fact 条目含 `exact`、`exact_claim_ids`、`exact_reason` | JSON 增量键，现有消费者按名取 10 键不受影响；三个键正好解释 exact/loose 两处差异 | 保留；如要严格 schema，可迁到 `diagnostics` 子对象，但会破坏现有读取路径，不建议本轮做 |
| `004:01` 跨 claim 复用 | 与 `004:02` 双向互换被引句 | 每 claim 独立看，候选确实不支撑本 claim；全局看是“同源异 claim”复用；收紧会迫使 `004:02` 改用表格行候选，失去干净 VDN 句（不是 `no_candidate`，但质量下降） | 接受；在 `selection_rule` / `notes` 中注明“per-claim exclusion”，不要改成全局排除 |

---

## 10. 收尾记录（MainAgent）

1. `docs/evaluation/2026-11-19-p8-p3c-acceptance.md` **已存在，并非缺失**：首轮验收记录随 `8bc8e17` 入库，`git ls-tree HEAD` 可查；本轮已在该文件追加 §8「复核后更新」。此前子 agent 报“从未落盘”，是它自身 worktree/snapshot 未包含该文件造成的误判，不适用于本地仓库。已记录：以本地 `D:\ResearchOS` 的 `git ls-tree` 为准。

2. 本轮改动**随本记录同一提交入库**；首轮 `8bc8e17`（2026-11-19 12:38，138 文件）**不含**本轮新增的 `display_clean.py`、三个 clean 标注产物、本决策记录与抽样复核。提交范围以 `git log -1 --stat` 为准。
3. `docs/evaluation/2026-11-17-p8-closeout-status.md` 已刷新：κ=0.0（原 null）、hard-negative 35/35（no_candidate=0）、全量 718 passed / 2 skipped / 720 collected、exact 主指标 / loose 副指标、`user-adjudicated (4 claims)`。

---

## 11. 相关文件

- 裁决：`docs/evaluation/report-support-full/user_adjudication.{json,md}`
- 覆盖率：`reports/p8-closeout-p3c/coverage.{json,md}`
- 标注表：`docs/evaluation/report-support-full/p3c/annotation_{pack_clean.json,sheet_clean.csv,sheet_clean.md,review.md}`
- κ：`docs/evaluation/report-support-full/p3c/annotation_score.{json,md}`
- 用户真人标签与评分：`docs/evaluation/report-support-full/p3c/labels_user.json`、`p3c/user_score/{annotation_score.json,annotation_score.md,README.md}`
- Embedding/PCA/cos 探针：`docs/evaluation/report-support-full/p3c/embedding_probe/{README.md,embedding_probe.json,embedding_probe.md,embedding_probe.csv}`；结论 `cos_ex` 的 κ=0.6535 只标 1 条 partial（AUC 0.5303），是 prevalence 假象，不替代 A 的 κ
- 负例：`docs/evaluation/report-support-full/p3c/hard_negatives.json`、`hard_negative_sample_review.json`
- 可读性观察：`docs/evaluation/report-support-full/p3c/readability_observation.md`
- 红态：`docs/evaluation/report-support-full/p3c/red_state.md`
