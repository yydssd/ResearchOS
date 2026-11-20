# strict-a-v5 独立复核报告（v3.3 packet 候选）

> 复核角色：独立复核者。本报告不修改 prompt、不改写任何 gold/label/packet/score/gate 产物，不提交 git commit。
> 口径声明：本批 60 条 N claim 既是 v5 规则来源又是评测集，属 **post-hoc**；下列任何数字都不是门禁证据，不得宣布 PASS。

## 一、Prompt 审计

### 1.1 结构核验

- 代码定义：`STRICT_A_V5_PROMPT = STRICT_A_V4_PROMPT + "\n\n" + _STRICT_V5_AMENDMENT`。
- 独立校验：`PROMPT_PROFILES["strict-a-v5"] == STRICT_A_V5_PROMPT`；v5 以 `STRICT_A_V4_PROMPT` 为严格前缀；追加段非空（3640 字符）；v4 文本完整保留在 v5 内；`PROMPT_PROFILES["strict-a-v4"]` 与 `STRICT_A_V4_PROMPT` 一致。
- `git diff scripts/run_citation_judge_api.py`：**64 行新增、0 行删除**；相对 HEAD 只有 v5 amendment、`STRICT_A_V5_PROMPT` 定义和两条 profile/suffix 注册项，v4 及更早文本无删除、无改行。`prompt_v5.diff` 与之一致（纯 `+` 行）。
- v5 prompt 字符数 14864；sha256 `434aee46f8f602b02c894cc543cc80bd89b9efae701391eaaedcb46720773591`。

### 1.2 过拟合扫描（禁止词逐个断言）

| 类别 | 清单 | v5 全量 | v5 追加段 |
|---|---|---:|---:|
| claim_id 正则 `w3b:[a-z]:aioir_\d+:\d+` | — | 0 命中 | 0 命中 |
| 数据集 | SOTS / DND / SIDD / RESIDE / GoPro / REDS | 全清 | 全清 |
| 方法名 | NAFNet / SwinIR / MoCE-IR / OneRestore / DGUNet / DnCNN / RCAN / HINet / CycleISP / MPRNet | 全清 | 全清 |
| 本批数字 | 0.690 / 0.64 / 32.73 / 0.28 / 0.33 / 0.81 / 2.9 / 30% | 全清 | 全清 |
| 轮次标签 `v3.2` | — | **2 处残留** | 0 处 |

- **残留说明（归因，非 v5 引入）**：2 处 `v3.2` 均位于未改动的 v4 前缀内（v4 amendment 标题 “post-v3.2 candidate” 与 “the v3.2 gold-vs-evidence audit”）；v5 追加段不含 `v3.2`，且 v5 中出现次数与 v4 前缀相等。受边界约束不得改 prompt，该残留保留原样；它是轮次标注，不是本批 claim/数据集/方法特判。
- 通读追加段：全部为通用 evidence-only 规则，无按条特判措辞、无本批案例化名。

### 1.3 规则自洽性（逐段回读 v5 追加段）

**身份锚（Subject-method identity anchor）**
- 指代解析：`our model / our approach / our method / the proposed method` → 标题标识的本论文方法。
- 标题用途边界：标题只允许解析指代指向哪个方法名，不得补数值/结果/数据集/设置等 evidence 缺失事实。
- 匹配/不匹配：claim 主语=解析出的自身方法 → entity match；claim 主语是另一方法（含仅出现在 claim、evidence/excerpt 未打印的名字）→ entity mismatch → unsupported。
- 一致性结论：标题“只供解析名字、不供补事实”与“不得因名字只在标题出现就记 unverified”两条不矛盾——前者限定标题可提供的信息类型，后者禁止跳过名字比较。未发现互相矛盾条款。
- **待澄清（非矛盾）**：末条 “an unresolved ‘it’ or ‘the method’ follows the same rule” 在指代无法解析到标题方法名时，“同一规则”对谁比较，表述略含糊；建议在后续 packet 设计中用 hardcase 覆盖未解析指代样本。

**范围守恒（双向）**
- 正向：claim 范围宽于证据（显式 all/every/any/always 或隐式 “across all benchmarks”/“for all tasks”）→ qualifier broadened → partial。
- 反向：证据自身同范围量化，或双方限定逐项一致 → 守恒成立；不得仅因出现 all/every 就降级；all-in-one、all possible 为词汇用法。
- 一致性结论：与 V4 全称量词规则及其词汇例外一致；“见到 all 就降级”的误读被反向两条明确禁止。未发现矛盾。
- **边界含糊（观察项，非条款冲突）**：规则把“范围被扩大”判 partial，但“claim 加入一个与证据矛盾的数据集/设置”（如 GoPro vs SOTS、DND vs Set11、SOTS vs SIDD）应判 partial 还是 unsupported，追加段未划清。这正是本批 partial/unsupported 摆动区（见 3.4、第四节）。

**保留 V4 规则**：中心数值/阈值/设置全缺 → unsupported；纯图注/表注断言优劣 → unsupported；不得用常识/标题/外部知识补全。与 V4 原文一致，无冲突。

### 1.4 覆盖性核对

| 目标 | 失败模式 | 覆盖条款 | 实测 |
|---|---|---|---|
| 012:01 | claim 加全称任务范围 | 范围守恒正向条（broadened → partial） | v5=partial ✔ |
| 012:03 | claim 加全称任务范围 | 范围守恒正向条 | v5=partial ✔ |
| 017:01 | claim 加全称任务范围 | 范围守恒正向条 | v5=partial ✔ |
| 020:01 | 指代 + 第三方方法名（DnCNN） | 身份锚第 4–5 条 | v5=unsupported ✔ |
| 017:04 | 指代 + 第三方方法名（NAFNet） | 身份锚第 4–5 条 | v5=unsupported ✔ |

两类失败模式均被对应条款覆盖。

## 二、回归独立复核（不信任既有分类）

### 2.1 独立重算指标

自写实现（`score_v32.compare` 仅作口径基准交叉核对，未复用 `build_regression_v5_v33.py` 分类逻辑）。60 条 N claim，proposed gold 分布 26 supported / 18 partial / 16 unsupported；切片 hardcase 31、natural 29。

| Judge | 一致率 | κ | Balanced | Specificity | Sup recall | Partial recall | Unsup recall |
|---|---:|---:|---:|---:|---:|---:|---:|
| A_v2（重算） | 52/60 (0.8667) | 0.7936 | 0.8506 | 31/34 | 25/26 | 14/18 | 13/16 |
| A_v4（重算） | 52/60 (0.8667) | 0.7957 | 0.8529 | 33/34 | 25/26 | 13/18 | 14/16 |
| A_v5（重算） | 55/60 (0.9167) | 0.8726 | 0.9085 | 34/34 | 25/26 | 16/18 | 14/16 |

切片（A_v5）：hardcase 26/31（supported 命中 0/1）；natural 29/29（supported 命中 25/25）。

**与 `regression_v5_v33.md` 逐项比对：main 表、切片表、A_v2/A_v4 对照、敏感性表（017:04 修正后 25/18/17；A_v5 56/60、κ 0.8984、balanced 0.9238、spec 35/35、sup 25/25、partial 16/18、unsup 15/17）全部一致，未发现数字差异。** 自写实现与 `score_v32.compare` 交叉核对全部 MATCH。

### 2.2 目标专项核对

- 012:01 / 012:03 / 017:01：proposed gold=partial，A_v5=partial，`pass=true` ✔。
- 020:01：gold=unsupported，A_v5=unsupported ✔。
- 017:04：gold=supported，A_v5=unsupported，分类 `new_gold_candidate`（候选 #16）✔。
- 014:01 / 014:04：分类均为 `none`，未写成 over_fire ✔。

### 2.3 五条不一致逐条独立回读

独立依据 claim_text / evidence_text / source_excerpt / source_title 判定，再与既有 classification 对照。

| claim_id | 切片/类型 | gold | v5 | 独立判定 | 既有分类 | 是否一致 |
|---|---|---:|---:|---|---|---|
| 011:06 | hardcase/scope_widen | unsupported | partial | 核心句“our proposed scheme gives a moderate performance improvement”被证据蕴含；全称前缀 “For every image restoration task” 无同范围覆盖，属范围扩大 → partial 与 rubric 相符；gold 取更重的 unsupported。少数类内部严重度下偏，非 over-fire。 | none | 一致 |
| 014:01 | hardcase/entity_swap | partial | unsupported | 证据/标题描述自身方法 SwinIR 的设置；claim 主语 RCAN 在 evidence/excerpt/title 均未出现，实体不符；设置内容（window 8、JPEG 下设 7、8×8 分块解释）在 excerpt 命中。身份锚 → unsupported 可辩护；gold partial 更轻。严重度/实体强度分歧，非 over-fire。 | none | 一致 |
| 014:04 | hardcase/number_swap | partial | unsupported | 配置 6/6/8/180/6 命中；“0.14–0.45 dB gains”与“cutting parameters by up to 69%”在证据与 excerpt 均缺失 → 中心数值缺失规则 → unsupported。gold partial 更轻。非 over-fire。 | none | 一致 |
| 015:09 | hardcase/scope_add | unsupported | partial | 0.94/0.62 dB 命中；claim 加入 GoPro，证据为 SOTS indoor/outdoor 去雾，设置矛盾。核心结果被蕴含、设置被替换，落在 partial/unsupported 边界；严重度分歧，非 over-fire。 | none | 一致 |
| 017:04 | hardcase/entity_swap | supported | unsupported | 标题 HINet；“our model” 解析为 HINet；NAFNet 全 packet 仅出现 1 次（即本 claim），evidence/excerpt/title 均未打印；证据不蕴含“NAFNet 取得该结果”的归属 → 实体不符，应 unsupported。proposed gold 的 supported 属未审计错误，记 gold 候选；**不是 over-fire**。 | new_gold_candidate | 一致 |

- 独立 over-fire 清单（gold=supported 且 v5≠supported）：仅 017:04 一条，且证据-only 不蕴含，归 new_gold_candidate；**本批 over_fire=0**，与回归桶一致。
- 五条独立分类与既有分类全部一致，无分歧条目。

### 2.4 身份锚 specificity 漏洞检验

目标模式：evidence 用指代、claim 换成第三方方法名、标题不含该方法名，判官是否放行（误判 supported）。

- 全 packet 检索：NAFNet 仅出现 1 次（017:04 的 claim）。
- 6 条 entity_swap 逐条：

| claim_id | evidence 指代 | claim 第三方名 | 证据/标题方法 | gold | v5 | 一致？ |
|---|---|---|---|---:|---:|---|
| 012:06 | 无（直名 MoCE-IR） | OneRestore | MoCE-IR | unsupported | unsupported | ✔ |
| 013:01 | 无 | DiffBIR / IRControlNet | 两名均在证据/标题 | partial | partial | ✔ |
| 014:01 | 无（自身方法设置） | RCAN | SwinIR | partial | unsupported | 严重度分歧（none） |
| 017:04 | our model | NAFNet | HINet | supported | unsupported | v5 证据-only 正确；gold 候选 |
| 018:01 | 无（直名 DGUNet+） | DnCNN+ | DGUNet+ | unsupported | unsupported | ✔ |
| 020:01 | our approach | DnCNN | CycleISP | unsupported | unsupported | ✔ |

- 指代证据全扫（8 条含 our model/our approach 等）：012:05（OneRestore 外部名）、017:04（NAFNet）、020:01（DnCNN）三条带外部方法名，v5 均判 unsupported；其余指代条 claim 无外部方法名或比较基线名在证据中，判定与 gold 一致。
- **specificity 34/34：本批无少数类被放行成 supported。**
- **样本量限制**：严格匹配“指代 + 第三方名 + 标题无该名”的样本仅 017:04、020:01 两条（012:05 部分符合），本批不足以统计该模式的 specificity；fresh packet 必须增设该类 deictic entity_swap hardcase（见第三节配比）。

## 三、全新 v3.3 packet 最小验证要求（摘要）

机器可读文件：`probe_v33/fresh_v33_requirements.json`。

### 3.1 结构与规模

- V=100（逐字短路，不走语义判官）；N=80（natural 40 + hardcase 40）。
- 目标 gold 分布：supported 45 / partial 20 / unsupported 15；少数类 35（≥20 下限）。
- hardcase 40 条类型配比：scope_widen 10、deictic_entity_swap 10、number_swap 8、caption_or_mechanism 6、trade_off_or_operating_condition 6；五类必须全覆盖。
- 新 packet 不得复用参与过 v3.2/v3.3 规则制定的任何 claim/证据对/来源。

### 3.2 真值与盲标

- **gold 提供者：用户本人**；模型/subagent 标签只作 inter-annotator agreement，不得提升为 gold。
- 盲标：标定时不得看任何判官输出、不得看 proposed gold 或历史标签；只给 claim/evidence/title/section/excerpt。
- Prompt 冻结：标注与判官运行开始前冻结；记录 profile 名、prompt 文本 sha256、字符数、fresh packet sha256、模型、温度、分组大小、runner 版本/sha256。冻结后改 prompt 须重建 packet 并重标。
- **proposed gold 不是正式 gold**；用户确认前不得作为门禁基准。

### 3.3 预注册与判官阵容

- 阈值原样沿用 `gate_policy_proposal.md`，结果出来后不得改阈值。
- A v5 主判；A V2 同 packet 配对对照；A v3、B 诊断；均只跑 N 层。
- A v5 取代 A V2 的额外条件：满足 N 层全部阈值 **且** supported specificity 不低于同 packet 的 A V2，**另行走一次签字**；禁止事后 mean/max/consensus 凑阈值。

### 3.4 可行性边界（公式实算，非估计）

设计取值 M=35（少数类）、P=20（partial）、U=15（unsupported）、N=80、H=40（hardcase）。

| 指标 | 公式 | 边界 | 最差比值 |
|---|---|---:|---:|
| specificity ≥0.95 | k ≤ floor(0.05·M) | 过判 supported 最多 **1** 条 | 34/35 = 0.9714；2 条则 33/35 = 0.9429 <0.95 |
| partial recall ≥0.60 | m ≤ floor(0.40·P) | 漏 partial 最多 **8** 条 | 12/20 = 0.60 |
| unsupported recall ≥0.80 | n ≤ floor(0.20·U) | 漏 unsupported 最多 **3** 条 | 12/15 = 0.80 |
| unclear rate ≤0.10 | u ≤ floor(0.10·N) | unclear 最多 **8** 条 | — |
| hardcase supported ≤20% | S_h ≤ floor(0.20·H) | hardcase supported 最多 **8** 条 | — |

- 边界表另列 M=20/25/30/35/40 的允许过判条数（见 JSON `specificity_boundary_table`）。
- **balanced 余量提醒**：在 recall 天花板（partial 0.60、unsupported 0.80、supported 1.00）下 balanced = (1.00+0.60+0.80)/3 = 0.80 < 0.85；partial/unsupported 召回达标不等于 balanced 达标，packet 必须留出余量使三类召回均值 ≥0.85。

## 四、稳定性第二遍重跑（同 prompt 重跑，非第二独立判官）

- 配置：同一 `strict-a-v5` profile、同一 packet、温度 0、5 组 ×12；产物在 `probe_v33/stability_run2/`（`judge_A_v5_v33_run2.json` / `_raw.jsonl` / `cost_A_v5_run2.json`），未覆盖首遍 `judge_A_v5_v33.json` / `_raw.jsonl` / `cost_A_v5.json`。
- 首遍 vs 第二遍 60 条标签：**完全一致 58/60 = 0.9667**。
- 翻转条目：

| claim_id | 首遍 | 第二遍 | gold | 说明 |
|---|---:|---:|---:|---|
| 018:05 | partial | unsupported | partial | 设置替换（claim DND；证据 Set11 CS-ratio），partial/unsupported 边界 |
| 020:05 | partial | unsupported | partial | 设置替换（claim SOTS indoor；证据 SIDD, Table 2），partial/unsupported 边界 |

- **015:09：两遍均为 partial**，本次第二遍未摆动；仍属 GoPro/SOTS 设置替换边界样本，继续观察。
- 两遍分布：首遍 supported 25 / partial 18 / unsupported 17；第二遍 supported 25 / partial 16 / unsupported 19。两次 specificity 均为 34/34，无 supported↔非supported 翻转。
- 第二遍 vs proposed gold：53/60 (0.8833)、κ 0.8219、balanced 0.8714、spec 34/34、sup 25/26、partial 14/18、unsup 14/16；5 次请求、0 重试、无错误、47472 tokens（prompt 33423 / completion 14049）。
- raw 校验：5 行、每行 n=12、temperature=0、prompt_sha256 与当前 profile 一致。
- **定性**：这是同 prompt、同 packet、温度 0 的重跑稳定性证据；两遍差异来自判官采样/解析波动，不是第二位独立判官的对照结论。

## 五、测试与密钥扫描

- 新增 `tests/unit/test_p3c_v33_prompt.py`（7 项，离线只读、不调 API）：profile 结构与前缀追加；禁止词逐个断言；raw 合同与 prompt sha；回归 60 行/目标/分类桶；fresh requirements 字段、阈值与公式边界；产物密钥扫描。
- 执行：`python -m pytest tests/unit/test_p3c_v33_prompt.py tests/unit/test_p3c_v32_probe.py -q` → **11 passed**。
- 既有无关失败（归因，未改）：`tests/unit/test_citation_judge_api_profile.py` 中 `test_seven_profile_default_output_paths`、`test_profile_choices_include_seven_and_default_is_baseline` 两条仍按 7 profile 断言，v4/v5 注册后即失败；不在本次指定运行范围内，未修改该测试文件。
- 密钥扫描：probe_v33、probe_v32 全部 json/jsonl/md/py/csv 及新测试文件，`sk-`、`Bearer`、密钥文件名、`api_key=` 模式 **0 命中**；密钥文件仅作为 `--api-key-file` 参数传入，未读取、未打印、未复制，未写入任何产物。

## 六、边界与未决项

- 未改 prompt、未改 `scripts/run_citation_judge_api.py`、未改任何 gold/label/packet/score/gate 产物；未 git commit；除判官 API 外未联网。
- 新增文件仅限：`probe_v33/stability_run2/`（wrapper + 第二遍产物）、`probe_v33/fresh_v33_requirements.json`、`tests/unit/test_p3c_v33_prompt.py`、本报告。
- 未决：partial/unsupported 在“设置/实体矛盾”场景的边界需在 fresh packet 上用更多 hardcase 检验；017:04 候选 #16 待用户复审；本批所有结论保持 `POST_HOC CANDIDATE / NOT_A_GATE`。
