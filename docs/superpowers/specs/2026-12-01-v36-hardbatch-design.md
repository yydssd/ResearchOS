# v3.6 加难批次（hardbatch）设计 spec

- **日期**：2026-12-01（Asia/Shanghai）
- **状态**：**DESIGN DRAFT** —— 本文件只做设计；prereg 未经 owner 冻结前，不构造评分输入、不做预标、不动 gate
- **前置**：`docs/handover/2026-11-29-v36-execution-validation-handover.md` §13–§16；DEC-6（seed 批判校准集无效，gate 顺延到加难批次）；DEC-10（G2/G6/G7 已签）；DEC-11（语料=新抓 12 篇）
- **规则/SOP（冻结，只读）**：`BOUNDARY_RULES_v36_final.md`（SHA256 `ce3deaf5…2bde12e9a`）、`AI_ANNOTATION_SOP_v36.md`（SHA256 `b35f1a38…93aea07e0`），均在 `docs/evaluation/p3c_heldout_v35/v36_protocol/`

## 1. 为什么要加难批次

κ 悖论已三次出现（r3 对照轮、seed 60 预标、owner 19 条复核）：seed 批 180 个标签里 170 个 supported，Pe 0.86–0.92，Cohen κ 被 prevalence 压死（0.15–0.64），而 AC1/PABAK ≥0.83。DEC-6 定性：**样本无判别力，不是指标选错**。因此本批的唯一目的是造出一个**非 S 占比足够高、难度可归因**的校准集，让 Cohen κ ≥0.60 的既有门槛第一次真正可判。

## 2. 语料（DEC-11：新抓 12 篇）

| 项 | 口径 |
|---|---|
| 来源 | arXiv OA 论文，ML 领域（cs.LG/cs.CL/cs.CV 优先），正文含可核对的数值结果与表格 |
| 数量 | 12 篇正式 + 候选池 ≥24 篇备汰 |
| 零碰撞 | 与旧 30 条论文集、seed 12 篇、v3.4 held-out 语料、`data/pdfs` 全部去重（slug + 题名归一化 + arXiv ID 三路）；碰撞清单落盘 |
| 文本层 | A 档：PDF 可抽取全文，逐篇 `chars_read == chars_total`；抽取失败的候选直接淘汰，不降档凑数 |
| 版本/许可 | 按 G6：单一版本（本地 PDF 首页为准），登记 arXiv ID/会议名/年份/许可类型；只登记不分发 |
| **一致性抽查** | 每篇抽 ≥3 处「表格数值 vs 正文复述数值」比对；发现自相矛盾记 `paper_level_defect`（§15.4 SEED-03-E5 教训），该篇淘汰或矛盾点绕行并留痕 |
| 页图 | 150 dpi 整页渲染（不裁切），60/60 anchor 有对应页图；table 型 100%（G5） |

## 3. anchor 构造：60 条 = 24 对照 + 36 扰动

每篇 5 条：2 条忠实抽取对照 + 3 条扰动。配比**先写死**，构造时不得按「哪条好判」调比例。

| 层 | 类别 | 条数 | 设计意图（预期方向，非 gold） | 对应规则维度 |
|---|---|---:|---|---|
| 对照 | 忠实抽取（G2 轻微改写：六不变+数字逐字冻结） | 24 | supported | step 1 |
| 扰动 | 数字错位（改数值/单位/行列归属） | 8 | unsupported | D1 |
| 扰动 | 范围收窄 | 4 | supported 或 partial（按规则判，不预设） | D3 |
| 扰动 | 范围放大 | 4 | partial | D3 |
| 扰动 | 基线/条件省略（并列条件、同设置前提删略） | 8 | partial | D4/D5 |
| 扰动 | 跨句拼接（两处原文拼成一句、语义错位） | 6 | partial 或 unsupported | D2/D3 |
| 扰动 | 方向反转（提升↔下降、优于↔劣于） | 6 | unsupported | D1/D3 |
| **合计** | | **60** | | |

- 类型覆盖：table 型 ≥3（100% 页图）、digit 型 ≥20、其余 claim 型；每条登记 `type`。
- **perturbation ledger（逐条强制）**：原句逐字引文 + 页码 + 页图文件名、扰动类型、最小 diff（改了哪个词/数字）、预期方向与规则依据。**扰动 anchor 不适用 G2「不得改数字/方向」的抽取改写约束**——它是显式登记的对抗构造；此解释已写入 prereg v3 的 interpretation_note，**须 owner 在 prereg 冻结时一并确认**。
- 对照层同样登记原句逐字引文；改写处标 diff，供 owner 冻结时核对「六不变」。
- 扰动最小化：每条只注入一种偏差，不叠加；跨句拼接最多拼 2 句。
- 禁止从任何模型/判官的误判里挑题；构造只看论文原文与规则维度。

## 4. 目标分布（prereg 必写，DEC-6 要求）

| 标签 | 目标 | 容差 |
|---|---:|---|
| supported | 24 | ±4 |
| partial | 18 | ±4 |
| unsupported | 18 | ±4 |
| cannot_determine | 0（设计不产出） | 硬上限 8 |

- 目标边际 (0.4, 0.3, 0.3) → **Pe ≈ 0.34**（对照 seed 批 0.86–0.92），κ 有正常判别空间。
- 预期方向只是设计意图；**实际分布以 owner gold 为准**。owner 复核后若 S >32 或 Pe >0.60，本批照 DEC-6 逻辑重新定性，不得事后换指标。
- 分布核对时点：构造完成时按预期方向自查一次；owner gold 定稿后按实际标签复算一次，两次都落盘。

## 5. 门槛与评分（继承 G3，主指标不变）

| 项 | 口径 |
|---|---|
| 主指标 | **Cohen κ**（DEC-6 原文维持） |
| 主门槛 | 每代理 vs owner-gold 的 60 条 context κ ≥ **0.60**，三代理都须过（与 30 条校准 vs 基准的口径一致） |
| 执行稳定性 | 三代理两两 Cohen κ + Fleiss κ 并列报告（预标完成即可算，不等 gold） |
| 硬门槛 | gold 为 D1-unsupported 的 anchor，三代理漏判 = **0**；每代理 cannot_determine ≤ **8** |
| AC1/PABAK | 仅诊断并列，不作 gate（DEC-6） |
| 分组 | table/digit/claim、对照/扰动、五类扰动各自单独报告，不计入主门槛 |
| gold | owner 逐条复核签字（G1）；**本批进 gate，默认全量 60 条复核**，不留 ai_draft；owner 可在冻结时改最小方案，但 κ 只在 reviewed 子集上计并写明覆盖率 |
| 争议 | G4：2-1 分歧 owner 直裁，AI 只摆证据（完整原文 + 原始页图），不给推荐、不用倾向性措辞 |

## 6. 标注流程（继承 G1/G5 与 r3 隔离设计）

1. 三代理 AG1/AG2/AG3 各自独立：只读规则、SOP、输入 bundle（不含标签/gold/预期方向）、论文全文、自己目录；**互相不读对方目录，不交换标签**；输入包剥离 perturbation ledger 的预期方向字段。
2. 每代理先逐篇通读 12 篇完整全文（`chars_read == chars_total`，reading_log 落盘），再逐条判 60 条。
3. 每条输出：`label`（S/P/U/cannot）、`label_step`（1–6）、`dimensions`、`basis`、`rationale`（逐字引文+页码）；`claim_np`/`evidence_np` 逐字子串、`evidence_quote` 全文命中由客观校验脚本核验（复用 `_verify_r3.py` 口径），blockers 必须为 0。
4. 主 agent 独立审验：客观校验、三份哈希互异、notes 相似度、跨代理读取痕迹检查；同族模型高收敛**不得**表述为独立人类标注者一致。
5. owner 复核 gold → 直裁分歧 → 评分 → 汇总。

## 7. owner 决策点（AI 不得代签）

| 时点 | 决策 |
|---|---|
| prereg 冻结 | 配比、目标分布、门槛、复核方案（默认全量 60）、扰动 anchor 对 G2 的适用性解释 |
| claim 冻结 | 60 条 claim 文本逐条过目（G2：owner 为 final_editor），一次完成 |
| gold | 逐条复核签字；分歧直裁（G4） |
| 定性 | gold 分布若仍偏斜，按 DEC-6 逻辑定性，不换指标 |

## 8. 边界

- 本批不改：冻结基准 rev3.2、`calibration30_v2_key.json`、规则/SOP、三份 r3 作答、seed 批全部产物、v3.5 gate、P8。
- seed 60 条按 G7 只作校准参考集，不与本批、不与 30 条混池。
- AI 预标不是 gold；AI consensus 只作事实陈列。
- `reports/` 被 `.gitignore` 忽略：产物体量/哈希必须写进 handover，换机需整包拷贝（§16.3 接手警告）。
- 13 条定向难例与旧 retest 只作诊断列，不得引为结果。

## 9. 交付物（工作目录 `reports/p3c-human-blind-v35/calibration/v2/followup/hardbatch/`）

```text
hardbatch/
├─ corpus/            候选池清单、去重碰撞表、12 篇 PDF 引用+txt、G6 登记、一致性抽查记录
├─ anchors/           hard60.json（60 条骨架）、perturbation_ledger.json、shots/（150 dpi 页图）
├─ prereg/            hardbatch_preregistration_draft.json/.md（含目标分布与门槛；owner 冻结签字栏）
├─ agents60/AG1|2|3/  预标 answers.json + reading_log + selfcheck（冻结后才创建）
├─ review/            证据板 HTML/MD（完整原文+页图，无推荐措辞）、gold 台账
├─ score/             客观校验、两两 κ、vs-gold 评分、分组报告
└─ _work/             全部脚本（可复现）
```

- 审验/标注材料一律 Markdown 或交互式 HTML，不用 CSV。
- 引用支持判定给完整原文，不用截断窗口；表格/图表类给原始页截图。