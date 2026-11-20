# P3c Held-out v2 — 8 条 hard-case 人工裁定与重评分

> **状态：`PROBE_ONLY / NOT_A_GATE`**
> 本文件只记录 8 条 hard-case 的人工裁定与本地重评分；**未改 prompt、未跑 API、未动 gate**。
> 人标文件：`labels_user.v2_hardcase.json`；101 条原件分布 **98 supported / 1 partial / 2 unsupported**。
>
> **2026-11-21 后续**：确定性 verbatim 短路（`src/research_os/reporting/verbatim_identity.py`）在 97/101 逐字 claim 上直接判 supported，A V2/A v3 均达到 **101/101**、B **100/101**；dev 83 上 A v3 **83/83**、A V2 **81/83**。这是 0 API 的规则改进，仍 `PROBE_ONLY / NOT_A_GATE`；详见 `docs/evaluation/2026-11-21-p3c-verbatim-bypass.md`。

- 日期：2026-11-21
- 复核入口：`adjudication_sheet.md`（用户已填 8 条）
- 预测对照：`adjudication_key.json`（用户标注后才可打开）
- 机器可读结果：`probe/hardcase_rescore.json`

## 1. 8 条人工裁定

| claim_id | 人标 | 人工依据 | A v3 | A V2 | B |
|---|---|---|---|---|---|
| `ho2:aioir_010:11` | **unsupported** | claim 说 “six benchmarks”，evidence 说 “thirteen datasets”；核心数量直接矛盾 | unsupported ✓ | unsupported ✓ | partial ✗ |
| `ho2:aioir_010:25` | **partial** | claim 在 SID/SDSD 之外加了 SDSD-indoor、LOL-v2-synthetic；>6 dB 的核心成立，范围多出 | partial ✓ | partial ✓ | partial ✓ |
| `ho2:aioir_010:08` | **supported** | claim 与 evidence 逐字相同；比较对象 SNR-Net 在相邻句，不要求在本句重复点名 | partial ✗ | supported ✓ | supported ✓ |
| `ho2:aioir_009:04` | **supported** | 训练 recipe 逐字相同；不要求相邻句的 ablation setting 作为限定 | partial ✗ | partial ✗ | supported ✓ |
| `ho2:aioir_006:02` | **supported** | claim 与 evidence 逐字相同；“the recent 7.” 被截断但非矛盾 | supported ✓ | supported ✓ | partial ✗ |
| `ho2:aioir_006:08` | **supported** | 表格行数字与方法名混排，但 claim 与 evidence 逐字相同，不是 unreadable | unclear ✗ | unclear ✗ | unclear ✗ |
| `ho2:aioir_007:24` | **supported** | 表头/方法名碎片，claim 与 evidence 逐字相同，不应判 unclear | supported ✓ | supported ✓ | unclear ✗ |
| `ho2:aioir_006:04` | **supported** | 句子在 “or” 后被 arXiv 戳记截断，claim 与 evidence 逐字相同，不应判 unclear | supported ✓ | supported ✓ | unclear ✗ |

**8 条命中率**：A V2 **6/8**、A v3 **5/8**、B **2/8**。

## 2. 口径裁定（人工）

### 2.1 范围宽于证据（scope）

人工把 scope 拆成两种，而不是一刀切：

- **核心数量直接矛盾 → `unsupported`**：`010:11` “six benchmarks” vs “thirteen datasets”。
- **核心成立、范围多出 → `partial`**：`010:25` 在 SID/SDSD 之外加了 SDSD-indoor、LOL-v2-synthetic。

这与预登记的四个变体都不同：四个变体把 `010:11` 只放在 supported/partial 之间，没有 `unsupported` 选项。人工裁定说明 **scope 不是单一维度**：先看核心数字是否被推翻，再看范围是否外扩。

### 2.2 逐字句与比较对象（verbatim / comparison object）

人工裁 **`010:08` = supported**，即 **V2 口径胜出**：

- claim 与 evidence 逐字相同；
- 比较对象 SNR-Net 在相邻句，不要求在本句重复点名；
- v3 的 “comparison object 必须点名，否则 partial” 是过严规则。

同一原则覆盖其余逐字边界：

- `006:02` 截断的 “the recent 7.” → supported；
- `006:08`、`007:24` 表格碎片 → supported，不是 unclear；
- `009:04` 训练 recipe 缺相邻 ablation setting → supported；
- `006:04` “or” 后被 arXiv 戳记截断 → supported。

**统一表述**：claim 与 evidence 逐字相同时，**逐字同一性是主锚点**；相邻句缺失的限定/比较对象不单独触发降级，除非有显式数字/实体矛盾。这比 A V2 现有 amendment 更强，暂称 **H 口径**。

## 3. 重评分（101 条原件）

| 判官 | agreement | Wilson 95% | p_e | κ | PABAK | strict FP | supported recall | partial recall | unsupported recall |
|---|---:|---|---:|---:|---:|---:|---:|---:|---:|
| **A V2** | **99/101 = 0.9802** | [0.9307, 0.9946] | 0.9229 | **0.7433** | **0.9604** | **2** | 96/98 = 0.9796 | 1/1 | 2/2 |
| A v3 | 98/101 = 0.9703 | [0.9163, 0.9898] | 0.9133 | 0.6572 | 0.9406 | 3 | 95/98 = 0.9694 | 1/1 | 2/2 |
| B | 96/101 = 0.9505 | [0.8893, 0.9787] | 0.9035 | 0.4868 | 0.9010 | 4 | 94/98 = 0.9490 | 1/1 | **1/2** |

**排序：A V2 > A v3 > B**（agreement、κ、PABAK、strict FP、supported recall 均一致）。

### 3.1 剩余错误

| 判官 | 错误 | 性质 |
|---|---|---|
| A V2 | `006:08` unclear、`009:04` partial | 两条都是逐字句被 qualifier/可读性规则过度降级 |
| A v3 | `010:08` partial、`006:08` unclear、`009:04` partial | 比 A V2 多 `010:08`；该条正是 v3 新增 comparison 规则的代价 |
| B | `010:11` partial、`006:02` partial、`006:08` unclear、`006:04` unclear、`007:24` unclear | 5 条；其中 `010:11` 是唯一 unsupported 漏判，unsupported recall 只有 1/2 |

### 3.2 盲重复一致性（12 对，仅模型一致性）

| 判官 | 一致 / 12 |
|---|---:|
| A v3 | 11/12 |
| A V2 | 11/12 |
| B | 12/12 |

`009:04`（原件）与 `009:26`（副本）在 A v3/A V2 侧仍是 partial/supported 翻转；B 两侧均 supported。该对是位置效应，不是人标问题。

## 4. 结论

1. **A V2 是当前最优的描述性判官**：99/101、κ 0.7433、PABAK 0.9604、FP 2；比 A v3 少 1 条误杀（`010:08`），且没有新增错误。
2. **A v3 的额外 comparison 规则被人工标签证伪**：`010:08` 应 supported；v3 判 partial。A v3 不再作为候选，维持 `2026-11-20-p8-p3c-v3-stop.md` 的停止结论。
3. **A V2 仍不完美**：`006:08` 表格碎片、`009:04` 训练 recipe 仍是逐字句过度降级。若要修，只能作为**新的 prompt 变体**单独授权；且这 2 条已参与本轮裁定，不能再用同一批 101 条证明修复有效。
4. **不能升级 gate**：101 条是 hard-case 富集样本（8 条专挑三方分歧），不是随机 held-out；少数类只有 **1 partial + 2 unsupported**，partial recall 1/1 只是单条。gate 维持 **`SCREENING_ONLY`**、`human_calibration=false`，P8 仍 **`PARTIAL`**。
5. **下一步若继续冲门禁**：需要**新鲜、少数类足够**的样本（partial/unsupported 各至少十余条），而不是在 101 条上继续调 prompt；A V2 可作为当前首选判官进入新样本验证。

## 5. 纪律

- 未改任何 judge prompt；`strict-a-v2` / `strict-a-v3` / `baseline` profile 哈希未变。
- 未调用任何模型；本文件所有数字为本地重算。
- 未读/打印 key；未把 `adjudication_key.json` 的预测写回复核表。
- 原 `labels_user.json` 未覆盖；新增 `labels_user.v2_hardcase.json` 作为本批 hard-case 重评口径。
- 副本标签继承原件；`009:26` 随 `009:04` 更新为 supported。
