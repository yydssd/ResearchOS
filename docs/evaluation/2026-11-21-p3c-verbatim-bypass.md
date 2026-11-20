# P3c 确定性 verbatim 短路：0 API 验证

> **状态：`PROBE_ONLY / NOT_A_GATE`**
> 本轮 **0 API、未改任何 judge prompt、未动 gate**。所有数字来自现有 dev 83 / held-out 101 标签的本地重算。

- 日期：2026-11-21
- 代码：`src/research_os/reporting/verbatim_identity.py`
- CLI：`scripts/apply_verbatim_support.py`
- 评分：`scripts/score_verbatim_bypass.py`
- 明细：`p3c_verbatim_bypass/dev_83_score.{json,md}`、`heldout_101_score.{json,md}`

## 1. 为什么做这个短路

Held-out v2 的 101 条原件里，**97 条 claim 与 evidence 在 display-clean 后完全逐字相同**（96.04%），且这 97 条人标全部 `supported`。剩下 4 条非逐字 claim 承载了全部 3 条少数类：

| claim | 人标 | 与 evidence 关系 |
|---|---|---|
| `006:23` | supported | 非逐字，改写 |
| `008:09` | unsupported | 非逐字，数字/范围不符 |
| `010:11` | unsupported | 非逐字，six vs thirteen |
| `010:25` | partial | 非逐字，数据集名单外扩 |

而 A V2 / A v3 在 held-out 上的全部误杀，恰好都在逐字 claim 上（A V2：`006:08`、`009:04`；A v3 再加 `010:08`）。这说明剩余误差不是“语义判断不够好”，而是 **模型对逐字句做了多余的 qualifier/可读性降级**。

## 2. 规则

对每条 claim 先做确定性检查：

1. 用 P3c 冻结的 display-clean 规则归一化 claim 与 evidence（ligature、sigma、digit-pair、PDF hyphen、whitespace）。
2. 若归一化后完全相同：
   - 证据窗口没有“结果错误/撤稿/更正”类注释 → 直接 `supported`，**不调用模型**；
   - 有这类注释 → **abstain**，交回语义判官（因为逐字句的数字也可能被脚注推翻）。
3. 若归一化后不同 → 交回语义判官。

规则只短路到 `supported`，从不自动判 partial/unsupported/unclear。注释检测是保守的：只抓 `note that ... incorrect`、`results ... incorrect`、`retract`、`erratum`、`correction to paper`、`superseded`、`not correct`、`is/are wrong`；不抓普通 “see [100]” 或 “color correction”。

## 3. 脚注例外验证

- Dev 83：43 条逐字，**42 条短路，1 条 withheld**——`exp:ledger:aioir_004:03` 的 excerpt 含 “the quantitative results reported in [100] are incorrect”；人标 partial。例外规则正确保留了它。`x2:report:aioir_004:03` 是非逐字改写，本来就不触发短路，仍由判官处理（B 仍误判 supported）。
- Held-out 101：109 行（97 原件 + 12 副本）全部逐字，**0 条 withheld**；41 条 footnote 风险标签逐条扫描，**0 条**含 correction/erroneous/retract 类措辞，全是普通引用标记。

## 4. 重评分

### 4.1 Dev 83（D1=partial 口径）

| 判官 | before | after | 变化 |
|---|---:|---:|---|
| A V2 | 80/83 = 0.9639，κ 0.7111，FP 1 | **81/83 = 0.9759，κ 0.7899，FP 0** | 修 `002:11`（partial→supported）；仍漏 2 条 trade-off（`offline:001:03`、`x2:003:04`） |
| A v3 | 82/83 = 0.9880，κ 0.9175，FP 1 | **83/83 = 1.0000，κ 1.0000，FP 0** | 修 `001:03`（partial→supported，原非目标误杀）；3 条目标全对 |
| B | 77/83 = 0.9277，κ 0.2350，FP 1 | 78/83 = 0.9398，κ 0.2770，FP 0 | 修 `004:09`；仍漏 5 条 partial |

### 4.2 Held-out 101（8 条 hard-case 人工裁定口径）

| 判官 | before | after | 变化 |
|---|---:|---:|---|
| A V2 | 99/101 = 0.9802，κ 0.7433，FP 2 | **101/101 = 1.0000，κ 1.0000，FP 0** | 修 `006:08`、`009:04`；无非逐字错误 |
| A v3 | 98/101 = 0.9703，κ 0.6572，FP 3 | **101/101 = 1.0000，κ 1.0000，FP 0** | 修 `010:08`、`006:08`、`009:04` |
| B | 96/101 = 0.9505，κ 0.4868，FP 4 | **100/101 = 0.9901，κ 0.8297，FP 0** | 修 5 条逐字误杀；仍漏 `010:11`（partial vs unsupported），unsupported recall 1/2 |

## 5. 怎么读

1. **κ 1.0 不是“判官变强”**。held-out 只有 3 条少数类，短路后两边全对，κ 必然到 1.0；这是样本构成，不是泛化证据。
2. **Held-out 的 96% 逐字率是 claim 构造天花板**。短路证明“claim 就是 evidence 句”时不该让模型再判；它没有证明模型能处理更宽的 claim。
3. **A V2 仍是 raw LLM 口径的首选，但 A v3 + 短路值得保留为候选**：held-out 两者打平 101/101；dev 上 A v3 83/83，A V2 81/83。差异来自 A V2 仍漏 2 条 trade-off partial，而 A v3 已修好；A v3 之前被 stop 的 `001:03` 正是逐字过度降级，短路已消除。是否换主判官，不能在 dev 上拍板，要看新鲜的非逐字样本。
4. **B 也受益，但仍不是 A**：短路后 100/101，剩余错误 `010:11` 是 unsupported 漏判，unsupported recall 仍只有 1/2。
5. **不能升级 gate**：101 条是 hard-case 富集，3 条少数类；短路后的 1.0 不能作为门禁读数。gate 仍 `SCREENING_ONLY`、P8 仍 `PARTIAL`。

## 6. 对计划的意义

- **非逐字 claim 才是判官真正的工作量**。Held-out 里非逐字只占 4/101，却承载 3/4 的少数类；dev 里非逐字 40/83，承载全部 trade-off 漏判。后续应把模型调用集中到非逐字子集。
- **W3b 的少数类采样可以变得可行**：如果非逐字 claim 的少数类率约 3/4，那么目标 30 条少数类只需约 40 条非逐字 claim，而不是 1000 条自然 claim。前提是**预注册选择规则**：按 claim/evidence 非逐字 + 数字/实体/范围差异选，不看判官错误。
- **已接入**：`scripts/run_citation_judge_api.py --verbatim-bypass` 会在调用前短路逐字 claim，只把非逐字 claim 送模型；101/83 重评分是对既有标签的离线复核，不是新 run。
- **下一步**：建 W3b 非逐字富集样本；在新样本上比较 A V2+短路 vs A v3+短路，再决定主判官。不要在 101 条上继续调 prompt。
