# P3c v3.3 范围守恒候选判官 `strict-a-v5` — 计划、回归与复验要求

> **状态：`POST_HOC CANDIDATE / NOT_A_GATE`。**
> 本文件记录一个**候选 prompt** 的设计、60 条 post-hoc 回归与全新 packet 的最小复验要求。
> 所有指标只作候选参考，**不构成 PASS、不构成已生效门禁**；proposed gold 也仍未生效。

- 日期：2026-11-21
- 前序：`probe_v32/AUDIT_15_V32.md`（15 条双审裁决）、`probe_v32/rescore_audit_v32.md`（proposed gold 下仍是 `PROBE_ONLY`，A V2 specificity 0.9118 卡住）
- 本轮产物：`probe_v33/` 下 prompt diff、判官输出、回归、稳定性重跑、复验要求

## 0. 本轮“可以”的边界

用户此前的“可以”是对**“先修 prompt、不动 gold”**这一建议的确认，不是对 15 条 proposed 重标的确认。因此本轮：

- 未把 `labels_proposed_v32.json` 提升为 effective gold，未覆盖 `annotation_sheet_n_v3.csv` / `labels_user_v3_all60.json`；
- 未改门禁阈值、未改 packet、未改任何既有判官产物；
- 只新增 `strict-a-v5` profile、`probe_v33/` 产物与一个 profile 注册测试修正。

若用户要提升 gold 或冻结 prompt，见 §7 的拍板清单。

## 1. 改了什么

`strict-a-v5` = `strict-a-v4` 的**纯追加**（+64 行、0 删除；v4 及更早文本逐字未改），新增三组通用 evidence-only 规则：

1. **双向范围守恒**。claim 对任务/数据集/设置/比较对象的量化范围不得大于 evidence（含 excerpt）；证据只覆盖局部而 claim 全称化（显式 all/every/any/always 或隐式 “across all benchmarks”“for all tasks”）→ `partial`。反向明确：证据自身量化到同一范围、或双方限定逐项一致时，**不得因出现 all/every 就降级**；all-in-one 等词汇用法不算全称量词。
2. **身份锚（单一、无矛盾）**。evidence 的 “our model / our approach / the proposed method” 指 `source_title` 标识的本论文方法；标题**只用于解析指代指向哪个方法名**，不得补数值/结果/数据集等缺失事实；解析后 claim 主语同名 → 匹配，不同名（含只出现在 claim、证据未打印的方法名）→ `unsupported`。
3. **保留 v4 两条**：证据与 excerpt 均无的中心数值/阈值 → `unsupported`；纯图注/表注断言优劣 → `unsupported`。

- prompt sha256：`434aee46f8f602b02c894cc543cc80bd89b9efae701391eaaedcb46720773591`；14864 字符。
- diff：`probe_v33/prompt_v5.diff`（v4 → v5，unified diff，由 difflib 生成）。
- 过拟合扫描：prompt 无 claim_id、无本批数据集/方法/数字、无 “v3.2”（v4 前缀里原有 2 处继承字样，v5 未新增）。

## 2. 60 条 post-hoc 回归

运行：`strict-a-v5`，模型 `deepseek-flash`，温度 0，5 组 ×12，共 48044 tokens；raw 5 行、60 标签。

| 判官 | 一致率（proposed gold） | κ | balanced | supported specificity | supported recall | partial recall | unsupported recall |
|---|---:|---:|---:|---:|---:|---:|---:|
| A V2（对照） | 52/60 (0.8667) | 0.7936 | 0.8506 | 31/34 (0.9118) | 25/26 | 14/18 | 13/16 |
| A v4（前序候选） | 52/60 (0.8667) | 0.7957 | 0.8529 | 33/34 (0.9706) | 25/26 | 13/18 | 14/16 |
| **A v5（本轮）** | **55/60 (0.9167)** | **0.8726** | **0.9085** | **34/34 (1.0000)** | 25/26 | 16/18 | 14/16 |

- Hardcase 31 条：A v5 26/31，proposed-supported 命中 0/1（唯一 1 条是 `017:04`，见 §3）。
- Natural 29 条：A v5 29/29，supported 25/25 全保。
- **3 条目标全部修复**：`012:01`、`012:03`、`017:01` 由 A V2 的 supported → partial，命中 proposed gold。
- 相对 A V2 共 **10 条**标签变化，逐条证据理由见 `regression_v5_v33.md` §6b；其中 8 条命中 gold 少数类，2 条为严重度差异（`014:04`、`015:09`）。
- **over_fire = 0**：proposed gold 为 supported 的 26 条里，除 `017:04` 外全部保持 supported。
- 与 proposed gold 的 5 条不一致：4 条严重度/实体强度差异（`011:06`、`014:01`、`014:04`、`015:09`）+ 1 条 gold 候选（`017:04`）。

### 2.1 稳定性：同 prompt 重跑第二遍

同 profile、同 packet、温度 0、5 组 ×12，产物在 `probe_v33/stability_run2/`：

- 两遍 60 条**完全一致 58/60 = 0.9667**；翻转 2 条，均为 partial → unsupported：`018:05`（claim DND / 证据 Set11 CS-ratio）、`020:05`（claim SOTS indoor / 证据 SIDD Table 2）。
- 两遍 specificity 均 34/34，无 supported ↔ 非 supported 翻转；`015:09` 两遍均 partial。
- 第二遍对 gold：53/60、κ 0.8219、balanced 0.8714。
- 结论：规则在大方向稳定，但 **partial/unsupported 的严重度边界（设置/数据集替换）仍会摆动**，这不是随机噪声，而是 v5 未把“设置不符→partial 还是 unsupported”划清的后果。

## 3. 关键发现：`017:04` 是第 16 条 gold 候选，不是“实体正确”的样本

此前 v3.2 探针把 `017:04` 当作“实体正确、仅指代未展开”的样本，要求在 v5 回归中保护它。本轮证据-only 复核推翻该假设：

- `source_title` = “**HINet**: Half Instance Normalization Network for Image Restoration”；
- `NAFNet` 在**整个 packet 只出现在这一条 claim 里**，evidence 与 excerpt 均未打印；
- evidence 主语是 `our model`，比较对象 MPRNet、数值 0.28 dB / 30% MACs / 2.9× 均与 claim 一致。

即 claim 把“本论文方法（HINet）的结果”归给了第三方方法 NAFNet，与 `020:01`（claim DnCNN vs 标题 CycleISP）完全同构。按 evidence-only + 标题仅作指代解析，应判 `unsupported`；gold 的 `supported` 是未审计错误。

- 该条已标为 `new_gold_candidate`（第 16 条），**不计 prompt 错误**，也不据此宣布通过。
- 敏感性（仅参考）：若把 `017:04` 修正为 unsupported，gold = 25 supported / 18 partial / 17 unsupported（minority 35），A v5 = 56/60、κ 0.8984、balanced 0.9238、specificity 35/35、supported recall 25/25。

## 4. 已知风险

1. **身份锚的误杀风险**：若某论文标题只给描述性长名、不含方法缩写，而 claim 用的正是本论文方法缩写，规则会判“不同名→unsupported”。本批 60 条没有这种反向样本，**无法检验**，必须在 fresh packet 里成对构造（见 §5 的对照组）。
2. **严重度边界未划清**：设置/数据集被替换（`015:09` GoPro vs SOTS）到底记 `partial` 还是 `unsupported`，v5 摇摆；`011:06` 的全称加范围同样在 partial/unsupported 之间。
3. **实体升级**：`014:01` 的 RCAN vs 论文自身设置，gold partial 而 v5 unsupported；属严重度差异，但说明实体规则会把“部分内容命中”的条目推到 unsupported。
4. **post-hoc 本身**：规则来自这 60 条，指标再好也只是候选；不能替代 fresh packet 的独立复验。
5. **单次 5-call 多数投票**：同 prompt 重跑已有 2 条翻转，正式运行需记录这份不稳定度。

## 5. 全新 v3.3 packet 最小复验方案

机器可读要求：`probe_v33/fresh_v33_requirements.json`（阈值原样搬运，未改）。要点：

- **独立性**：新 packet 不得复用本批 60 条 claim/evidence 或同一来源，规则制定所用样本全部排除。
- **规模**：V=100（逐字短路，不调语义判官）；N=80（40 natural + 40 hardcase），目标 gold 45 supported / 20 partial / 15 unsupported，少数类 35。
- **hardcase 配比（40）**：scope_widen 10、deictic_entity_swap 6 + deictic_own_name_alias 4（对照组）、number_swap 8、caption_or_mechanism 6、trade_off_or_operating_condition 6。
- **真值**：gold 必须由**用户本人**盲标（不见任何判官输出、不见 proposed gold/历史标签，只给 claim/evidence/title/section/excerpt）；模型标签只作 agreement，永不升级为 gold。
- **冻结时点**：用户标注与判官运行**开始之前**冻结 prompt，记录 profile 名、prompt sha256、字符数、packet sha256、模型、温度、分组、runner 版本；冻结后再改 prompt 必须重建 packet 并重标。
- **判官阵容**：A v5 主判；A V2 在同一 packet、同一 claim 顺序与分组上配对对照；A v3 / B 诊断。
- **取代条件**：A v5 要取代 A V2 作主判，须（a）全部 N 层阈值达标；（b）supported specificity **不低于**同 packet 上的 A V2；（c）另行签字。不得事后改阈值、不得用 mean/max/consensus 凑。

**判分边界（公式实算，不是估计）**：

| 约束 | 公式 | 本设计取值 | 允许的最大偏离 |
|---|---|---|---:|
| specificity ≥0.95 | k ≤ ⌊0.05·M⌋ | M=35 | 过判 supported ≤ **1** 条（34/35=0.9714；2 条=0.9429 <0.95） |
| partial recall ≥0.60 | m ≤ ⌊0.40·P⌋ | P=20 | 漏判 ≤ **8** 条 |
| unsupported recall ≥0.80 | n ≤ ⌊0.20·U⌋ | U=15 | 漏判 ≤ **3** 条 |
| unclear ≤0.10 | u ≤ ⌊0.10·N⌋ | N=80 | ≤ **8** 条 |
| hardcase supported ≤20% | S ≤ ⌊0.20·H⌋ | H=40 | ≤ **8** 条 |

注意：三类 recall 的天花板组合（1.00 + 0.60 + 0.80）/3 = 0.80 < 0.85，所以 balanced accuracy 不能靠“刚好踩线”的 recall 凑，必须留余量。

**成本量级**：A v5 + A V2 各 5 组 ×16 条 ≈ 10 次请求、约 10 万 tokens；V 层零调用。

## 6. 复现

```powershell
# 60 条 post-hoc 回归（需要判官 API key；key 只作为参数传入，不入库）
& D:\Anaconda\python.exe docs/evaluation/p3c_heldout_v3/probe_v33/run_v5_probe.py --api-key-file <key-file>

# 由已有判官标签重算回归（不调 API）
& D:\Anaconda\python.exe docs/evaluation/p3c_heldout_v3/probe_v33/build_regression_v5_v33.py

# 定向测试
& D:\Anaconda\python.exe -m pytest tests/unit/test_p3c_v33_prompt.py tests/unit/test_p3c_v32_probe.py tests/unit/test_citation_judge_api_profile.py -q
```

## 7. 需要用户拍板（4 项）

1. **`017:04` 的 gold 归属**：建议确认为 gold 错误（改 proposed gold 为 25/18/17）。若坚持 supported，则必须给出 NAFNet = 论文自身方法的依据；否则 v5 的身份锚规则与 gold 自相矛盾，等于把一条已知错误写进判官。
2. **proposed gold 是否提升为 effective**：本轮**未执行**。若确认，做法是另建 `probe_v33/labels_effective_v33.json`（`effective=true`，注明 `confirmed_by=user`、时间戳），不覆盖现有 CSV/JSON，再用它重算一次；正式门禁仍只认用户确认后的 gold。
3. **是否批准 `strict-a-v5` 冻结并构建 fresh v3.3 packet**（10 篇新论文、80 N、按 §5 配比）。
4. **是否接受 §5 的“指代对照组”**（`deictic_own_name_alias` 4 条）：它是检验身份锚误杀风险的唯一手段，缺了就只能证明“不放过”，无法证明“不误杀”。
