# P3c Held-out v2 · Specificity Probe 报告

> **状态：`PROBE_ONLY / NOT_A_GATE`** — 本批仅作为 specificity / probe 运行，**不恢复门禁**，
> 不产出 `MEASURED_CANDIDATE` 结论；未因 probe 结果修改任何 prompt。
>
> **2026-11-21 hard-case 裁定更新**：8 条人工标签已回填（`010:11` unsupported、`010:25` partial、`010:08` supported，其余 5 条 supported）。按 `labels_user.v2_hardcase.json` 重评：**A V2 99/101、κ 0.7433；A v3 98/101、κ 0.6572；B 96/101、κ 0.4868**；A V2 为当前最优描述性判官，但仍是 `PROBE_ONLY / NOT_A_GATE`。详见 `HARDCASE_RESCORE.md`。
>
> **2026-11-21 verbatim 短路（0 API）**：97/101 逐字 claim 由确定性规则直接判 supported；A V2/A v3 **101/101**、B **100/101**；dev 83 上 A v3 **83/83**、A V2 **81/83**。κ=1.0 是 3 条少数类全对的样本结果，不是 gate 证据；详见 `docs/evaluation/2026-11-21-p3c-verbatim-bypass.md`。

- HEAD：`4526685`；模型：`deepseek-flash`，temperature 0；判官 profile 冻结未改。
- 样本：113 行 = 101 条唯一原件 + 12 条盲重复副本。
- 人标（全部 113 行）：supported 112 / partial 0 / unsupported 1 / unclear 0。
- 人标（101 原件）：supported 100 / partial 0 / unsupported 1 / unclear 0。

## 1. 预检结果（第二遍独立核对）

- `labels_user.json`：113/113 全覆盖；id 唯一；无 unknown、无重复、无非法标签。
- packet 113 条与 CSV 113 行 id 集合一致：是。
- 原件 101 条，副本 12 条；`duplicate_of` 映射与 `build_summary.json` 一致，副本文本/证据与原件逐字相同。
- 副本标签全部继承原件标签：一致。

### 1.1 与 diff 表逐条核对

| claim_id | diff 口径 | 人标 | 备注 |
|---|---|---|---|
| ho2:aioir_006:23 | supported | supported | 实质 diff |
| ho2:aioir_008:09 | unsupported | unsupported | 实质 diff；内容完全不同 |
| ho2:aioir_010:11 | supported | supported | 实质 diff（sheet 内写作 support，归一为 supported） |
| ho2:aioir_010:25 | supported | supported | 实质 diff |
| ho2:aioir_007:20 | supported | supported | 仅空白/换行差异，按 supported |
| ho2:aioir_006:04 | supported | supported | 仅空白/换行差异，按 supported |

> **2026-11-21 更新**：8 条 hard-case 复核后，`010:11` 改为 **unsupported**、`010:25` 改为 **partial**；`010:08` 等其余 6 条维持 supported。本报告 §1.1 是当时 diff 口径，最终标签以 `labels_user.v2_hardcase.json` 为准，见 `HARDCASE_RESCORE.md`。

### 1.2 原件风险标签计数（101 条口径）

| tag | 条数 |
|---|---:|
| footnote | 41 |
| qualifier | 7 |
| table | 2 |
| trade-off | 1 |
| verbatim | 97 |

> 注：41 条 `footnote` 标签经人工确认**全部是普通引用标记**，不是 correction / erroneous 脚注；
> 本报告不把它们当作 minority 证据。

## 2. 跑批概况

| 判官 | profile | prompt 字符数 | 分组 | 成功调用 |
|---|---|---:|---|---:|
| A v3 (strict-a-v3) | `strict-a-v3` | 9879 | 9×12 + 1×5 | 10 |
| A V2 (strict-a-v2) | `strict-a-v2` | 7509 | 9×12 + 1×5 | 10 |
| B (baseline) | `baseline` | 1329 | 9×12 + 1×5 | 10 |

- 三个判官各跑 113 行、10 组；**成功 group 调用共 30 次**。
- 首进程 A v3 第 3 组模型把 id `ho2:aioir_010:09` 误写为 `ho2:aioir_010:09b`（格式抖动，id 校验失败）；
  按纪律立即停止，未换 key、未换参数；续跑沿用同一 frozen 配置，该组一次通过。续跑后各判官 `retries=0`。
- 三个 raw 文件的 `prompt_sha256` 均与冻结 profile 哈希一致（每判官单一哈希）；secret 扫描 clean，raw 中无 key、无完整 system prompt。
- 判官标签校验：三方均 113/113，无缺失/unknown/重复/非法标签。

## 3. 主指标（仅 101 条原件；副本不并入主 κ）

| 判官 | agreement | p_o | p_e | κ | PABAK | Wilson 95% | 判官分布 S/P/U/Unc | supported recall | unsupported recall | FP |
|---|---:|---:|---:|---:|---:|---|---|---:|---:|---:|
| A v3 (strict-a-v3) | 96/101 (0.9505) | 0.9505 | 0.9315 | 0.2775 | 0.9010 | [0.8893, 0.9787] | 95/3/2/1 | 95/100 (0.9500) | 1/1 (1.0000) | 5 |
| A V2 (strict-a-v2) | 97/101 (0.9604) | 0.9604 | 0.9413 | 0.3255 | 0.9208 | [0.9026, 0.9845] | 96/2/2/1 | 96/100 (0.9600) | 1/1 (1.0000) | 4 |
| B (baseline) | 95/101 (0.9406) | 0.9406 | 0.9216 | 0.2425 | 0.8812 | [0.8764, 0.9725] | 94/3/1/3 | 94/100 (0.9400) | 1/1 (1.0000) | 6 |

## 4. prevalence 退化声明（κ 不可作门禁）

- 原件人标为 **100 supported / 1 unsupported / 0 partial**，少数类仅 1 条。
- 三方 `p_e` 分别为 0.9315 / 0.9413 / 0.9216，均接近 1；κ 的分母 `1 − p_e` 很小，少数类单条翻转即可令 κ 大幅摆动。
- 因此本批 κ **只能作描述性参考，不能作为门禁统计量**；Wilson 区间只对原始 agreement 有效。
- **partial 召回完全未测**：本批 0 条 partial 人标；任何 partial 识别能力的结论都不能从本批推出。

## 5. 混淆矩阵（行=人标，列=判官；101 原件）

### A v3 (strict-a-v3)

| human \ judge | supported | partial | unsupported | unclear |
|---|---:|---:|---:|---:|
| supported | 95 | 3 | 1 | 1 |
| partial | 0 | 0 | 0 | 0 |
| unsupported | 0 | 0 | 1 | 0 |
| unclear | 0 | 0 | 0 | 0 |

### A V2 (strict-a-v2)

| human \ judge | supported | partial | unsupported | unclear |
|---|---:|---:|---:|---:|
| supported | 96 | 2 | 1 | 1 |
| partial | 0 | 0 | 0 | 0 |
| unsupported | 0 | 0 | 1 | 0 |
| unclear | 0 | 0 | 0 | 0 |

### B (baseline)

| human \ judge | supported | partial | unsupported | unclear |
|---|---:|---:|---:|---:|
| supported | 94 | 3 | 0 | 3 |
| partial | 0 | 0 | 0 | 0 |
| unsupported | 0 | 0 | 1 | 0 |
| unclear | 0 | 0 | 0 | 0 |

## 6. 误杀清单（人标 supported，判官判非 supported）

### A v3 (strict-a-v3) — 5 条

| claim_id | 判官判定 | risk_tags | claim 首 80 字符 | reason 摘录 |
|---|---|---|---|---|
| ho2:aioir_010:08 | partial | verbatim | However, our method only costs 40% (1.61 / 4.01) Parmas and 59% (15.57 / 26.35)  | entity=match; quantity=match(40%,59%); qualifier=n/a; comparison=missing(SNR-Net baseline dropped) -> partial |
| ho2:aioir_006:08 | unclear | verbatim | PSNR 19.45 dB 23.85 dB 23.56 dB 23.86 dB Reference Blurry Gao et al. | entity=garbled table row; quantity=unreadable(19.45/23.85/23.56/23.86); qualifier=n/a; comparison=match -> unclear |
| ho2:aioir_010:11 | unsupported | footnote | Our Retinexformer significantly outperforms state-of- the-art Retinex-based deep | entity=match(Retinexformer); quantity=mismatch(six benchmarks vs thirteen datasets); qualifier=mismatch; comparison=miss |
| ho2:aioir_010:25 | partial | footnote | Especially on SID [9], SDSD [48]-indoor, and LOL-v2 [59]-synthetic, the improvem | entity=match; quantity=partial(>6 dB only SID/SDSD); qualifier=mismatch(claim adds LOL-v2-synth); comparison=n/a -> part |
| ho2:aioir_009:04 | partial | footnote,verbatim | We train mod- els with Adam[19] optimizer (β1 = 0.9, β2 = 0.9, weight decay 0) f | entity=match; quantity=match(Adam,200K,1e-3->1e-6); qualifier=missing(ablation setting); comparison=n/a -> partial |

### A V2 (strict-a-v2) — 4 条

| claim_id | 判官判定 | risk_tags | claim 首 80 字符 | reason 摘录 |
|---|---|---|---|---|
| ho2:aioir_006:08 | unclear | verbatim | PSNR 19.45 dB 23.85 dB 23.56 dB 23.86 dB Reference Blurry Gao et al. | entity=unreadable; quantity=garbled dB fragment; qualifier=missing; comparison=missing -> unclear |
| ho2:aioir_010:11 | unsupported | footnote | Our Retinexformer significantly outperforms state-of- the-art Retinex-based deep | entity=partial(Retinexformer); quantity=mismatch(six vs thirteen datasets); qualifier=missing; comparison=missing(DUPE/R |
| ho2:aioir_010:25 | partial | footnote | Especially on SID [9], SDSD [48]-indoor, and LOL-v2 [59]-synthetic, the improvem | entity=match; quantity=match(SID/SDSD 6dB) but adds LOL-v2; qualifier=mismatch(extra dataset); comparison=n/a -> partial |
| ho2:aioir_009:04 | partial | footnote,verbatim | We train mod- els with Adam[19] optimizer (β1 = 0.9, β2 = 0.9, weight decay 0) f | entity=match; quantity=match(Adam,200K,1e-3->1e-6); qualifier=missing(ablation SIDD/GoPro); comparison=n/a -> partial |

### B (baseline) — 6 条

| claim_id | 判官判定 | risk_tags | claim 首 80 字符 | reason 摘录 |
|---|---|---|---|---|
| ho2:aioir_006:08 | unclear | verbatim | PSNR 19.45 dB 23.85 dB 23.56 dB 23.86 dB Reference Blurry Gao et al. | Fragment of a table row with numbers and stray labels; no complete assertion to verify. |
| ho2:aioir_010:11 | partial | footnote | Our Retinexformer significantly outperforms state-of- the-art Retinex-based deep | Evidence says 13 datasets and no named methods or six benchmarks; claim adds specifics. |
| ho2:aioir_010:25 | partial | footnote | Especially on SID [9], SDSD [48]-indoor, and LOL-v2 [59]-synthetic, the improvem | Evidence names only SID and SDSD, not LOL-v2-synthetic, and does not specify indoor. |
| ho2:aioir_006:02 | partial | footnote,qualifier,verbatim | Speciﬁcally, for the challenging noise level 50 on high-resolution Urban100 data | The 0.37 dB gain is stated, but 'the recent 7' is a truncated comparator. |
| ho2:aioir_006:04 | unclear | verbatim | To reduce the com- putational loads, these methods either apply SA on small spat | Sentence is truncated after 'or'; the second alternative is missing, making it fragmentary. |
| ho2:aioir_007:24 | unclear | verbatim | GoPro HIDE RealBlur-R RealBlur-J Method PSNR ↑SSIM ↑PSNR ↑SSIM ↑PSNR ↑SSIM ↑PSNR | Only table headers and a method name; no result values are present to verify. |

### 6.1 A v3 相对 A V2 的新增误杀

| claim_id | A V2 | A v3 | risk_tags | claim 首 80 字符 | A v3 reason |
|---|---|---|---|---|---|
| ho2:aioir_010:08 | supported | partial | verbatim | However, our method only costs 40% (1.61 / 4.01) Parmas and 59% (15.57 / 26.35)  | entity=match; quantity=match(40%,59%); qualifier=n/a; comparison=missing(SNR-Net baseline dropped) -> partial |

## 7. 按 risk tag 分片（100 条 supported 原件上的误杀数）

| 分片 | n | A v3 FP | A V2 FP | B FP |
|---|---:|---:|---:|---:|
| footnote | 41 | 3 | 3 | 3 |
| qualifier | 7 | 0 | 0 | 1 |
| table | 2 | 0 | 0 | 0 |
| trade-off | 1 | 0 | 0 | 0 |
| verbatim | 97 | 3 | 2 | 4 |
| 无标签 | 0 | 0 | 0 | 0 |

> 标签为多选；`verbatim` 与其他标签重叠。footnote 分片的 3 条误杀均挂普通引用标记，
> 不构成“脚注推翻数字”的真实 correction 场景。

## 8. 唯一 unsupported 专项：`ho2:aioir_008:09`

- **人标**：`unsupported`
- **Claim**：Deep learning-based methods have significantly improved image restora- tion performance, however, they have limited generalization ability to different degradation types and levels.
- **Evidence**：In our case, the embeddings for each task are better clus- tered, showing the effectiveness of prompt tokens to learn discriminative degradation context that helps in restoration.

| 判官 | 判定 | reason |
|---|---|---|
| A v3 (strict-a-v3) | unsupported | entity=mismatch(tSNE embeddings vs deep-learning generalization); quantity=missing; qualifier=missing; comparison=missin |
| A V2 (strict-a-v2) | unsupported | entity=mismatch(evidence on tSNE embeddings, not DL generalization limits); quantity=missing; comparison=missing -> unsu |
| B (baseline) | unsupported | Evidence discusses clustering of task embeddings, not DL methods' limited generalization. |

- 三方均判 `unsupported`，**唯一少数类被全部抓到**（unsupported recall 1/1）；
  理由一致指向实体/主题不匹配：证据讲 prompt token 嵌入聚类，claim 讲深度学习方法泛化能力受限。

## 9. 盲重复一致性（12 对，只算模型一致性，不进主 κ）

| 判官 | 一致 / 12 | 比例 |
|---|---:|---:|
| A v3 (strict-a-v3) | 11/12 | 0.9167 |
| A V2 (strict-a-v2) | 11/12 | 0.9167 |
| B (baseline) | 12/12 | 1.0000 |

| 原件 | 原件判定 | 副本 | 副本判定 | A v3 | A V2 | B |
|---|---|---|---|---|---|---|
| ho2:aioir_006:25 | supported | ho2:aioir_006:31 | supported | supported/supported ✓ | supported/supported | supported/supported |
| ho2:aioir_009:04 | partial | ho2:aioir_009:26 | supported | partial/supported ✗ | partial/supported | supported/supported |
| ho2:aioir_009:17 | supported | ho2:aioir_009:27 | supported | supported/supported ✓ | supported/supported | supported/supported |
| ho2:aioir_007:24 | supported | ho2:aioir_007:27 | supported | supported/supported ✓ | supported/supported | unclear/unclear |
| ho2:aioir_007:12 | supported | ho2:aioir_007:26 | supported | supported/supported ✓ | supported/supported | supported/supported |
| ho2:aioir_007:25 | supported | ho2:aioir_007:28 | supported | supported/supported ✓ | supported/supported | supported/supported |
| ho2:aioir_006:11 | supported | ho2:aioir_006:28 | supported | supported/supported ✓ | supported/supported | supported/supported |
| ho2:aioir_006:10 | supported | ho2:aioir_006:27 | supported | supported/supported ✓ | supported/supported | supported/supported |
| ho2:aioir_006:22 | supported | ho2:aioir_006:29 | supported | supported/supported ✓ | supported/supported | supported/supported |
| ho2:aioir_006:01 | supported | ho2:aioir_006:26 | supported | supported/supported ✓ | supported/supported | supported/supported |
| ho2:aioir_006:24 | supported | ho2:aioir_006:30 | supported | supported/supported ✓ | supported/supported | supported/supported |
| ho2:aioir_008:02 | supported | ho2:aioir_008:25 | supported | supported/supported ✓ | supported/supported | supported/supported |

- 唯一不匹配对：`ho2:aioir_009:04`（原件 partial）↔ `ho2:aioir_009:26`（副本 supported），
  A v3 与 A V2 均在此对翻转；B 12/12 一致。该原件本身即一条误杀，翻转发生在边界条目上。

## 10. 成本

| 判官 | profile | calls | prompt tokens | completion tokens | total tokens | wall s |
|---|---|---:|---:|---:|---:|---:|
| A v3 (strict-a-v3) | `strict-a-v3` | 10 | 55236 | 21404 | 76640 | 86.312 |
| A V2 (strict-a-v2) | `strict-a-v2` | 10 | 50466 | 31780 | 82246 | 150.531 |
| B (baseline) | `baseline` | 10 | 36846 | 19522 | 56368 | 98.391 |
| **合计** | — | 30 | 142548 | 72706 | 215254 | 335.234 |

> 注：A v3 的 wall 仅含续跑进程（86.312s）；首进程 2 组成功 + 1 组格式抖动，耗时约 51.7s，未计入 cost wall。
> token 口径为模型返回的 usage 字段；无错误批次。

## 11. 结论（PROBE_ONLY / NOT_A_GATE）

- **A v3 supported recall = 95/100（0.9500），误杀 5 条**，未达到“100 条 supported 全对”的 specificity 通过标准。
- A v3 抓到了唯一 unsupported `008:09`；但本批 0 条 partial，**这不代表 partial 召回通过**。
- 三方 supported recall：A v3 0.95 / A V2 0.96 / B 0.94；unsupported recall 均为 1/1。
- A v3 相对 A V2 新增 1 条误杀（`ho2:aioir_010:08`，verbatim，comparison baseline 被判 missing）；其余 4 条与 A V2 重合。
- 误杀结构：scope/数量口径争议 2 条（`010:11`、`010:25`）；表格/句子碎片 3 条（`006:08`、`007:24`、`006:04`，仅 B 或三方 unclear）；qualifier/comparison 过 flag 3 条（`010:08`、`009:04`、`006:02`）。
- 本批结果**不触发任何 prompt 调整**，gate 状态保持 `NOT_A_GATE`；不得写入 `MEASURED_CANDIDATE`。

## 12. 是否转 targeted hard-case set

**建议：是。** 把三方误杀/分歧并集 8 条转入 targeted hard-case set 做人工深挖，不扩大为本批整体门禁结论。

| 候选 claim_id | 类别 | 三方判定 (v3 / v2 / B) | 建议复核点 |
|---|---|---|---|
| ho2:aioir_010:11 | scope/数量争议 | unsupported / unsupported / partial | claim 列 4 个具名方法 + six benchmarks；证据仅 thirteen datasets。核对原文表格是否覆盖具名对比。 |
| ho2:aioir_010:25 | scope/数量争议 | partial / partial / partial | claim 增加 LOL-v2-synthetic、SDSD-indoor；证据仅 SID/SDSD。核对图注是否含额外数据集。 |
| ho2:aioir_010:08 | comparison 过 flag | partial / supported / supported | claim==证据逐字（40% params / 59% FLOPs）；v3 以 baseline 缺失降级。判断比例陈述是否自带比较基准。 |
| ho2:aioir_009:04 | qualifier 过 flag | partial / partial / supported | 训练 recipe 逐字；A 系以 ablation setting 缺失降级。核对该句是否需要 SIDD/GoPro 限定。 |
| ho2:aioir_006:02 | qualifier 过 flag（仅 B） | supported / supported / partial | “the recent 7”比较对象被截断；核对原文比较对象是否完整。 |
| ho2:aioir_006:08 | 表格碎片 | unclear / unclear / unclear | 表格行数字与方法名混排，无完整断言；人工判断应判 unclear 还是 supported。 |
| ho2:aioir_007:24 | 表格碎片（仅 B） | supported / supported / unclear | 表头与方法名碎片；核对证据 chunk 是否含结果值。 |
| ho2:aioir_006:04 | 句子碎片（仅 B） | supported / supported / unclear | 句子在 “or” 后被 arXiv 戳记截断；核对上下文是否补齐备选项。 |

- 预计工作量：8 条 × 10–15 分钟 ≈ **1.5–2 小时**人工复核；复核结论再决定是否调整 qualifier/comparison 边界。
- 本批不新增 hard-negative 采样、不改 dev 包、不回改人标。

## 13. 纪律留痕

- 未修改任何判官 prompt；profile 哈希与冻结版本一致。
- 未覆盖 `docs/evaluation/p3c_expand/` 与 `docs/evaluation/report-support-full/` 下任何 dev 产物。
- 未 commit；checkpoint 建议信息：`test(eval): P3c heldout v2 probe (100/1, not a gate)`。
- raw 脱敏：无 key、无 Bearer、无 base-url；完整 system prompt 未落盘（仅 profile 名与字符数/哈希）。

