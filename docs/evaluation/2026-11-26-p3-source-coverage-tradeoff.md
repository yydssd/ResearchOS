# P3 v2 source_coverage 下降取舍分析（2026-11-26）

> 目的：为交接文档 §7 优先级 1「002/004 source_coverage 取舍」提供拍板依据。
> 数据来源：`reports/p8-closeout-p3-context/scorecard.json`（v1）、`reports/p8-closeout-p3-context-v2/scorecard.json`（v2）、两版 `aioir_002.md` / `aioir_004.md` 原文。
> 本文只做离线事实整理与选项分析，不改任何 gate，不跑 API。状态：**已拍板——选项 A（接受下降，记录边界），HD-044，2026-11-26**。选项 B/C 未采纳。

---

## 1. 覆盖全景（以 scorecard 为准）

| 任务 | claims v1→v2 | source_coverage v1→v2 | critical_fact v1→v2 |
|---|---|---|---|
| aioir_001 | 6→5 | 2/3 → 2/3 | 2/3 → 2/3 |
| aioir_002 | 6→5 | **2/3 → 1/3** | 2/3 → 2/3 |
| aioir_003 | 7→7 | 3/3 → 3/3 | 3/3 → 3/3 |
| aioir_004 | 7→4 | **3/3 → 1/3** | 3/3 → 3/3 |
| aioir_005 | 8→7 | 3/3 → 3/3 | **1/3 → 2/3** |
| 合计 | 34→28 | 13/15 → 10/15 | 11/15 → 12/15 |

**勘误**：交接文档 §4 写 v1 critical fact coverage 为 15/15、§7 写 002/004 均「从 3/3 降到 1/3」，与 scorecard 不符。实际 v1 合计 **11/15**；002 是 **2/3→1/3**（uniuir 在 v1 就缺失），004 才是 3/3→1/3。交接文档已同步修正。

---

## 2. 丢了什么：逐条原文

### aioir_002（问题：degradation-aware prompting 是否改善恶劣天气复原）

v2 保留的 5 条与 v1 的 5 条 evidence id 完全相同（仅加 context 从句）。唯一被丢弃的是 v1 finding 3：

> "Across adverse-weather benchmarks, quantitative results in terms of PSNR and SSIM are tabulated in Tables 1, 2, and 3 for Test1 fog+rain removal, Snow100K-L snow removal, and RainDrop rain drop removal test datasets."
> _(evidence e_f9cd7379ab5d; source TransWeather)_

- **性质：表格指针碎片**。只说"结果列在表 1/2/3 里"，不含任何数值或结论。
- v1 里 TransWeather 的"覆盖"**完全由这一条撑起**——是名义覆盖，不是实质发现。
- 丢失后 002 只剩 weatherprompt（ADSM 论文）一个来源；uniuir 两版都缺（对应两版都未覆盖的 cf3 深度先验事实）。

### aioir_004（问题：multi-scale feature aggregation 对真实图像复原是否有效）

v2 保留 4 条（全部 MIRNet），丢弃 v1 的 3 条：

**v1 finding 5（TransWeather，表格指针碎片，与 002 丢弃的是同一句）：**

> "For Test1, Snow100K-L, and RainDrop, quantitative results are tabulated in PSNR and SSIM in Tables 1, 2, and 3, respectively."
> _(evidence e_22cd09fe6c7d; source TransWeather)_

**v1 finding 6（AnyIR，实质定量发现，但与任务问题偏题）：**

> "On inference speed, AnyIR achieves 1.97 FPS compared with PromptIR's 1.34 FPS, which is reported as nearly a 50% improvement."
> _(evidence e_8ed632215d24; source AnyIR)_

**v1 finding 7（MIRNet，与保留的 finding 3 冗余）：**

> "In the tabulated comparison, MIRNet reports PSNR 23.73 and SSIM 0.925, compared with DeepUPE's PSNR 23.04 and SSIM 0.893."
> _(evidence e_c68a4870a6f8; source MIRNet)_

- TransWeather 条：天气复原表格指针，出现在"多尺度聚合是否有效"的报告里本身就偏题。
- AnyIR 条：**唯一有实质信息量的损失**（效率对比 1.97 vs 1.34 FPS），但内容是推理效率，不回答多尺度聚合有效性，属偏题发现；且不在 004 的 critical facts 内（cf 覆盖保持 3/3）。
- MIRNet 条：与保留的 Adobe-FiveK 对比（finding 3）信息重叠，被"distinct finding"规则合并掉，无来源覆盖损失。

---

## 3. 机制定位

`src/research_os/reporting/synthesis.py` SYSTEM_PROMPT（v2）：

- L79–87：每条 claim 必须由「context 从句 + finding」构成，context 须补充被引句之外的文档级信息；
- L97–98："Write 3-8 claims; each must cover a distinct finding. **If the material cannot support a claim under these rules, return fewer claims.**"

`max_claims` 默认 12，两版都远未触顶；v2 `rejected=0`。**条数下降不是 validator 拒绝，而是模型在 v2 规则下主动少写**：表格指针句无法构造出有信息量的 context 从句，冗余句违反 distinct finding，于是被放弃。这与 v2 的设计目标（context+evidence 率 2.9%→14.3%、weak 7→0）是同一枚硬币的两面。

---

## 4. 关键判断

1. **v1 的 13/15 有虚高成分**：002/004 的 TransWeather 覆盖都只靠同一句表格指针碎片；004 的 AnyIR 覆盖靠偏题的效率句。按"实质发现覆盖"口径，v1 与 v2 的差距远小于 13/15 vs 10/15 的表面差。
2. **v2 没有丢任何 critical fact**（合计反而 11/15→12/15，005 修复一条）。
3. **真正的取舍点只有一个**：004 的 AnyIR FPS 句——实质但偏题。要不要为 source_coverage 指标保留偏题发现，是 benchmark 设计问题，不是生成质量问题。
4. `report_source_coverage` 现行定义按"任意 claim 提及该来源"计数，对碎片句和偏题句同样给分——这是指标语义问题，v1/v2 都受此影响。

---

## 5. 选项

| 选项 | 内容 | 成本 | 风险 |
|---|---|---|---|
| **A. 接受下降，记录边界** | 在评估文档记 HD：v2 的 10/15 中缺失项均为碎片/偏题/两版共缺；v1 的 13/15 含名义覆盖。不改代码不重跑 | 0 token | source_coverage 表面数字变差，需在引用时注明口径 |
| **B. v2.1 任务级规则** | 加规则"每个 required source 若有可用证据，至少保留一条可构造的实质 claim"，冻结后重跑 v2.1 | 约 40k tokens + 复评 | 可能重新引入偏题句（AnyIR）；表格碎片仍无法合规构造，TransWeather 覆盖大概率回不来；需重新走输入对齐评审 |
| **C. 离线重定义覆盖口径** | 新增 descriptive 指标 `substantive_source_coverage`（排除纯表格指针/无 finding 内容的 claim），对 v1/v2 同口径重算 | 0 token，少量确定性代码 + 测试 | 改指标定义需 HD 记录；不动现有 `report_source_coverage`，只加对照口径 |

**建议：A（必做）+ C（可选）**。B 的投入产出比最差：花 40k tokens 大概率只换回一条偏题句，且与 HD-043「停止在本线继续跑 API」的精神相悖。

---

## 6. 拍板后落点

- 无论选哪项：`human_decision.md` 新增 HD-044，更新评估文档与交接文档 §7 第 1 项状态。
- 选 C 时：改 `src/research_os/evaluation/`（或 scorecard 生成脚本）加 descriptive 指标 + 单测，重算两版 scorecard 对照表，不改 gate。
- 不动项（沿 HD-043）：P8 gate、`report_citation_support`、citation support 判官口径。