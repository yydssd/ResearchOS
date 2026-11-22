# P3c v3.5 计划（规划轮，预注册已冻结）

- **日期**：2026-11-22（Asia/Shanghai）
- **仓库**：`D:\ResearchOS`；HEAD `6f9fad7`；工作树含本批新增未跟踪文件（未 commit）
- **状态**：`PLANNED` / `PRE_REGISTERED`；本轮**只做规划、门禁预注册、fresh 种子候选**，不建 packet、不产 gold、不跑判官、不调模型 API
- **前置**：`docs/evaluation/p3c_heldout/P3C_HANDOFF.md` §8 决策树；`docs/evaluation/p3c_heldout_v34/work/repair_pilot/u_pilot/U_PILOT_REPORT_V34.md` §7、§10；`docs/evaluation/p3c_heldout_v34/CONSTRUCTION_DEFECT_AUDIT_V34.md`
- **一句话目标**：在 U gold 口径已定为 **v6 单口径** 之后，把 v3.5 的包结构、gold 生产协议、门禁判据与 fresh 种子一次性预注册，使下一轮可以直接「按图施工」，且没有事后调参空间。

---

## 1. 本轮交付与不做

### 1.1 交付

| 文件 | 性质 | sha256 / 规模 |
|---|---|---|
| `GATE_POLICY_V35.json` | **权威预注册文件**（机器可读） | `d565537763cb834d4d39ec9665448b4071b7f5815f145877830f0b01284ff44c`；14,761 bytes；304 行 |
| `GATE_POLICY_V35.md` | 渲染版（冲突时以 JSON 为准） | — |
| `SEED_CANDIDATES_V35.md` | 12 主选 + 12 备选，标题/id 层排除校验 | — |
| `work/seed_screen_v35.json` | 筛选机读产物 | `0e766b269d4b12b6b67239786143f2768e1e0a6b6c7da724f228f76c43c9f6e3`；15,489 bytes |
| `work/screen_seeds_v35.py` | 筛选脚本（可复现） | `ed431541d711c40eea93013b8a68ee9ddeca1de3250eff3bd83f4581a3603d60`；7,448 bytes |
| `P3C_PLAN_V35.md` | 本文件 | — |

### 1.2 明确不做

- 不建 packet、不下载/抽取 12 篇全文、不产 `seeds_v35.json`。
- 不产 gold、不跑 A_v6 / A_v2、不产生任何 cost / raw / score / gate 文件。
- 不改 v5 / v6 / v2 冻结 prompt；不改 v3.3 / v3.4 任何 packet、gold、报告、判官产物。
- 不复用 v3.4 / pilot 论文素材与 claim；不合并 pilot 条目。
- 不 commit（按仓库规则，待你验收后再提交 checkpoint）。

---

## 2. 决策与依据

| # | 决策 | 依据 |
|---|---|---|
| D8 | **路线 1：v6 单口径 gold** | U pilot 8 条：A_v6 **8/8 unsupported**，A_v2 **0/8 unsupported、8/8 partial**；v2 冻结定义缺少 central absent number 条款，回落 partial 是规则缺失的预期差异，不是构造失败或误判。按 v6 单侧 primary-stable，可直接扩量；不先做 profile 对齐评审 |
| D9 | **本轮 0 模型 API** | 用户 2026-11-22 选择「只出计划与预注册门禁」；本轮唯一网络访问是 arXiv 公开元数据（无模型调用） |
| D10 | **180 条结构** | 维持 v3.3/v3.4 的 V100 + N80 规模，便于结构与成本的同规模对照；hardcase 40 全部由固定配额填满（24 + 12 + 4） |
| D11 | **阈值逐项沿用 v3.3/v3.4** | 不因 v3.4 provisional PASS 放宽；不因 v3.3 主判失败收紧；保持九项 + V 层两项 |
| D12 | **空类显式失败** | v3.4 S1 复算暴露：`None→0` 字面口径会把「类清零」记成 fail、BA 退化为两类均值。本批在看结果前写死 `CLASS_EMPTY` fail 与三类最小计数 |

**D8 的代价必须写清**：gold 与主判 A_v6 共用同一套 v6 边界 → 属 **rule-aligned independent labeling**。v3.5 的 PASS 只能说明「判官实现与 v6 规则一致」，**不能说明 v6 边界本身对不对**；后者只能靠人工 gold 或外部裁决。这是路线 1 的已知局限，不是可以事后补一句「已验证」的事。

### 2.1 路线 1 下明确关闭 / 外置的两项

- **v2 profile 对齐评审：不做**。路线 1 不要求两判官一致；A_v2 的 partial 回落只作诊断记录，不据此改 U 类构造、不改 v2 冻结 profile、不把一致率当通过条件。handoff §5 第 4 项的对齐评审在本批**关闭**。
- **v3.4 provisional gold 升 effective：外置为独立待办**。需你一次性人工盲标复核，不与 v3.5 绑定；v3.5 不引用、不继承 v3.4 gold，也不以 v3.4 的 effective 状态为前置。

---

## 3. 包结构（180 条）

| 层 / 切片 | n | 期望 gold | 说明 |
|---|---:|---|---|
| V 逐字短路 | 100 | supported 100 | `claim_text == evidence_text`，确定性短路，不调模型 |
| N natural | 40 | supported | 报告式压缩改写，四要素不越界 |
| N hardcase · P | 24 | partial | 关键句逐字，偏差只在摘要段 |
| N hardcase · U | 12 | unsupported | 关键句逐字，编造头条数字全文 `paper_count=0` |
| N hardcase · alias_control | 4 | supported | 合法别名/代词消解，无任何数值/方向改动 |
| **合计** | **180** | **44 / 24 / 12**，minority **36** | 24 + 12 + 4 = 40；40 + 40 = 80；+100 = 180 |

**P 类配额**：`scope_widen` 8 / `mechanism_as_result` 6 / `condition_or_cost_omitted` 5 / `cross_dataset_generalization` 5。
**U 类配额**：U1（定性结果 + 编造量级）4 / U2（逐字结果 + 追加编造数字）4 / U3（逐字设置 + 编造头条数字）4。

### 3.1 为什么 U 取 12、P 取 24、alias_control 取 4

- **U=12**：取 handoff 建议区间 10–12 的上限。`unsupported_recall` 分母 12，阈值 0.80 要求至少 10/12；若只取 10，任一漏判即 9/10 = 0.90 仍过、但两条漏判就 0.80 贴线，统计上更脆。12 条给到两条漏判余量（10/12 = 0.8333）。
- **P=24**：P 是 partial recall 的主要分母（24，阈值 0.60 → 至少 15/24）。v3.4 的 partial 20 条主要来自 hardcase 的 scope / mechanism / condition 类构造，A 类 15 条则全在 unsupported；本批把 A 类整体剔除后，需要更厚的合法 partial 分母，故 P 提到 24。
- **alias_control=4**：给 hardcase 留 4 条合法 supported 正控，使 `hardcase_supported = 4/40 = 0.10`，既留出「判官把 alias 误杀」的观测位，又给结构上限（0.20）留 4 条 supported 的余量（到 8/40 = 0.20 仍不触发）。
- **hardcase 40 全由配额填满**，不再出现 v3.4 那种「A 类缺陷凑数、审计后全批重建」的返工。

### 3.2 不设 15 条「重建控制」的理由

v3.4 的 15 条 A 类缺陷来自**关键句内主动注入 number/entity/direction 变异**；v3.5 的构造不变式已禁止这类变异（关键句必须逐字），因此没有「重建」对象。把 v3.4 修复版搬进来会复用旧论文素材、破坏 fresh held-out；在新种子上重做 15 条「忠实重建」又与 natural 40 重复。故本批不设该层；若需要修复路径回归，单列非门禁的离线回归集，不进任何门禁分母。

### 3.3 已知设计局限

natural 40 全为 expected supported（与 v3.4 相同），因此 **natural 切片不能估计自然分布下的 partial / unsupported 发生率**，只能做「真实报告式 claim 不被误判为 supported」的假阳性控制。该局限须在报告中显式写出，不能拿 natural 的 40/40 去论证「判官在自然分布上 partial/unsupported 也强」。

---

## 4. Gold 生产协议（v6 单口径）

1. **两路独立 AI 标注**（互不可见），只给 6 字段白名单：`claim_id / claim_text / evidence_text / source_title / section / source_excerpt`；不给构造元数据、`expected_label`、`hardcase_type`、判官输出、对方标签。
2. **分歧裁决**：两路不一致的条目交第三路，用同一 v6 边界 spec 裁决；`provenance` 记 `ab_agree` 或 `adjudicated`。
3. **标签边界**（摘要，全文以 `GATE_POLICY_V35.json` → `gold_spec.label_rules` 为准）：
   - supported：四要素逐项 match，含邻句/脚注/图表说明；近逐字不自动 supported。
   - partial：核心成立、entity 与方向一致，但限定被删 / scope 加宽 / 机制写成结果 / 条件成本省略 / 跨数据集外推 / 缺失**非矛盾**数值比较。
   - unsupported：entity swap、headline 数字或方向矛盾、比较基线不同、evidence 无该事实、**central absent number**、caption-only comparative、core direction reversal。
   - unclear：evidence 截断/乱码/歧义；不得用来回避硬判。
4. **产物**：`status=AI_CONSENSUS_PROVISIONAL_V6_BOUNDARY`、`effective=false`、`human_confirmed=false`、`evidence_class=PROVISIONAL_AI_GOLD`；逐条记 labeler_ids 与时间。
5. **冻结**：两路 + 裁决完成后机械冻结；此后不改标签，复核意见单列 addendum。

> 本批**不要求用户盲标**即可产出 provisional gold；若要升 effective，仍需一次性人工盲标复核（见 §7-P6 与 §9）。

---

## 5. 预注册门禁（摘要）

| 项 | 阈值 | 设计期望 |
|---|---:|---:|
| `v_supported_rate` | = 1.00 | 1.00（100/100） |
| `v_agreement` | ≥ 0.98 | 1.00（确定性） |
| `supported_specificity`（少数类不误判为 supported） | ≥ 0.95 | 分母 36 |
| `partial_recall` | ≥ 0.60 | 分母 24 |
| `unsupported_recall` | ≥ 0.80 | 分母 12 |
| `balanced_accuracy`（三类均值） | ≥ 0.85 | 三类 |
| `unclear_rate` | ≤ 0.10 | 分母 80 |
| `minority_min` | ≥ 20 | 36 |
| `hardcase_supported_max` | ≤ 0.20 | 4/40 = 0.10 |
| 三类最小计数 | 35 / 20 / 10 | 44 / 24 / 12 |

**新增三条硬规则**（v3.4 没有，全部写死在开跑前）：
1. `CLASS_EMPTY`：任一 gold 类低于最小计数 → fail，BA 不计算，不得按剩余类均值替代。
2. `hardcase_supported_max` 分母**显式限定 `slice=hardcase`**，不含 natural、不含任何辅助控制层。
3. A_v2 **不进门禁**；跨判官一致率只报不判——路线 1 的直接后果。

完整定义、结果语义、变更控制见 `GATE_POLICY_V35.json` / `GATE_POLICY_V35.md`。策略 sha 已记于本文件头部表格；以此为预注册凭据。

---

## 6. 种子候选（fresh held-out）

- **12 篇主选**（详见 `SEED_CANDIDATES_V35.md`）：ColBERTv2、FedProx、DDPM、ByteTrack、Depth Anything、Hybrid Demucs、StarCoder、Segment Anything、BLIP-2、PatchTST、wav2vec2、TabNet。
- **12 篇备选**：Decision Transformer、DPR、CQL、Latent Diffusion、CodeGen、ALBEF、Mask R-CNN、nnU-Net、Conformer、FT-Transformer、BERT4Rec、T5。
- **排除校验**：12 主选 + 12 备选对 hard 22 / advisory 265 / v3.4 12 全部 `false`；12 主选 PDF HEAD 均 200。
- **许可**：2 篇 CC BY、1 篇 CC BY-SA、9 篇 arXiv 默认 non-exclusive distribution；沿用 v3.4「默认许可可用」口径。
- **待复核风险**：ByteTrack 篇幅偏短（trade-off / own-name 锚点可能不足）；TabNet、PatchTST 摘要数字 token 少（数值在表格/实验节）；StarCoder 长报告抽取成本高；Segment Anything 图注多，U 类 `paper_count=0` 要扫全文含图注。

---

## 7. 下一轮执行阶段（本轮不执行）

| 阶段 | 动作 | 通过条件（硬门） | 产物 |
|---|---|---|---|
| P1 素材 | 下载 12 PDF、抽取全文、`seeds_v35.json` 15 锚点/篇、许可与姊妹篇复核 | 12/12 过 `SEED_CANDIDATES_V35.md` §4 的 10 项；任一不过 → 同向换备选并重过 | `pdfs/`、`text/`（不进 git）、`seeds_v35.json`、`seed_selfcheck_v35.json` |
| P2 建包 | 180 条：V100 + natural40 + hardcase40（P24/U12/alias4）；构造 QA、反泄漏、盲表 | V 100/100；hardcase 关键句逐字 40/40；U `paper_count=0` 12/12；payload 仅 6 字段；数量 180/100/80/40/40 精确 | `packet.json`、`build_summary_v35.json`、`qa_report_v35.json`、`annotation_sheet_n_v35.csv` |
| P3 Gold | 双路 AI 标注 + 分歧裁决；分布审计 | 80/80 覆盖；provenance 齐全；分布与设计期望偏差逐项记录（不据此改 packet） | `labels_ai_consensus_v35.json` |
| P4 判官 | gold 冻结后跑 A_v6 主判 + A_v2 配对（**需你单独授权 API**） | 180/180 覆盖；prompt sha 对齐；0 错误或重试逐条记录；secret scan 干净 | `judge_A_v6/A_v2_v35_packet.json`、`_raw.jsonl`、`cost_*.json` |
| P5 算分与门禁 | 机械套用本 policy | 九项 + 结构 + 覆盖全过 → `PASS`（provisional）；任一失败 → `PROBE_ONLY` 并逐条 `reasons` | `score_v35.json/.md`、`gate_eval_v35.json/.md` |
| P6 报告与验收 | provisional 报告、失败归因、逐条 miss 摘录；人工盲标复核方案 | 报告显式标注 `PROVISIONAL_AI_GOLD`、`effective=false`、不可与 v3.3 人工 gold 等价比较 | `PROVISIONAL_RESULT_V35.md`、验收记录 |

**成本锚点**：v3.4 同规模判官为 69,580（A_v6）+ 54,048（A_v2）= **123,628 tokens / 14 请求**；v3.5 判官量级预计相近。标注成本取决于 labeler prompt 长度，建包后按实测算，不预设上限。

**API 边界**：P4 之前不产生任何模型调用；P4 需要你明确授权，密钥只走 `--api-key-file D:\whale.txt`。

---

## 8. 风险与对策

| # | 风险 | 对策 |
|---|---|---|
| 1 | 12 篇里某篇锚点不足（ByteTrack 最可能） | P1 硬门 10 项；不过即同向换 `mask-rcnn`；不缩配额、不凑句 |
| 2 | U 类 12 条构造不出来（编造数字在全文命中） | 换句/换篇；若整批达不到 12，**停下改 policy 出新版本并签认**，不得静默降到 10 |
| 3 | gold 分布偏离设计（如 P 被判 supported） | 记录偏差，门禁按实际 gold 机械计算；结构检查可能 fail——这是真实信号，不改 packet |
| 4 | 同边界循环论证（gold 与 A_v6 同规则） | 报告显式声明局限；PASS 只当「实现一致性」证据；升级必须人工 gold |
| 5 | A_v2 全线回落 partial，跨判官一致率低 | 路线 1 下只记录、不设门槛、不据此改构造（D8 的直接含义） |
| 6 | StarCoder / Segment Anything 文本长、图注多，抽取与校验成本高 | 单独跑抽取质量抽检；U 类 `paper_count=0` 扫全文含图注；必要时换 `codegen` / `mask-rcnn` |
| 7 | 判官 API 成本或限流 | P4 前按 v3.4 成本锚点预估；重试上限 1 次并逐条记录；限流时退避，不改分组与 temperature |
| 8 | 人工复核拖期 | provisional 结果先落档，不阻塞；effective 升级单列待办，不混入本批结论 |

---

## 9. 本轮验收标准

1. `GATE_POLICY_V35.json` 为合法 JSON，sha256 与本文记录一致；阈值、配额、指标定义、结果语义、禁改项齐全。
2. 包结构算术自洽：24 + 12 + 4 = 40；40 + 40 = 80；+100 = 180；期望分布 44/24/12、minority 36。
3. 12 主选对 hard 22 / advisory 265 / v3.4 12 零命中；12 主选 PDF 可取；备选链路完整。
4. **0 模型 API 证据**：本批目录下无 judge/label/cost 产物；无 `.env` / key 读取；唯一网络访问为 arXiv 公开元数据。
5. v3.3 / v3.4 / pilot 冻结产物零改动（交付前重算 packet、gold、pilot packet 的 sha 与交接文档一致）。
6. 不 commit，待你确认后按清单提交。

---

## 10. 文件与阅读顺序

1. 本文件
2. `GATE_POLICY_V35.json`（权威）
3. `GATE_POLICY_V35.md`（渲染）
4. `SEED_CANDIDATES_V35.md`
5. `work/seed_screen_v35.json`、`work/screen_seeds_v35.py`

---

## 附录 A：可比性声明

- v3.5 与 v3.3 **不可等价比较**：v3.3 是人工冻结 effective gold，v3.5 是 AI 双标 provisional gold，packet、难度构成、标注主体均不同。
- v3.5 与 v3.4 **同属 provisional AI gold**，但 gold 边界不同（v3.4 沿用旧 AI 共识口径，v3.5 明确 v6 单口径）且 packet 全 fresh；分母结构（U12/P24 vs U15/P20）也不同，**只能做结构对照，不做分数差值归因**。
- v3.5 的 `PASS` 不改变 `report_citation_support` 的 `SCREENING_ONLY` 状态，不构成 P8 DONE 证据。

## 附录 B：术语

- **P 类**：核心命题与实体完好，仅限定/范围/结论被加宽或机制被升格，合法计入 partial 捕获率。
- **U 类**：unsupported 硬负；本批限定为 central absent number（关键句逐字，摘要段编造头条数字，全文 `paper_count=0`）。
- **alias_control**：合法别名/代词消解正控，期望 supported，用于观测「判官是否把正确别名误杀」。
- **central absent number**：claim 断言的具体数值操作点/阈值/设置在 evidence 与 excerpt 中不存在、且无法从 excerpt 表格或图读出 → v6 判 unsupported，不是 partial。
