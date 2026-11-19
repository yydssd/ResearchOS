# V2 judge-prompt 只读离线审计报告

- 仓库：`D:\ResearchOS`；HEAD `889d5e73ff707fdf84cd81fc5a33d24ffe5ceb97`
- 审计对象：`scripts/run_citation_judge_api.py`（工作树未提交 V2 增量）
- 审计方式：只读源码 + 仓库外打桩 `_call_model` 离线跑 main；未发起任何 API 调用、未设真实 key、未联网；未修改任何源码、未 commit/add；未读取 `D:\whale.txt`。
- 校验基线：`STRICT_A_PROMPT` 5,698 字符，sha256 `ef61880c42ce3a69ea954701bbf8b85ef962aaed934bca65c2d73ee6db2b4dc2`，与冻结值一致；`STRICT_A_HOLDOUT_PROMPT` 3,979 字符；`STRICT_A_BODY` 与 HEAD 逐字一致。

## 0. 改动面与离线复核

`git diff --stat`（本轮只读，未改文件）：

| 文件 | 改动 |
|---|---|
| `scripts/run_citation_judge_api.py` | +25 行（amendment 常量段 + 两档 profile/suffix） |
| `tests/unit/test_citation_judge_api_profile.py` | 另一线产物，未触碰 |

- 五档 profile → 后缀：`baseline`→``；`strict-a`→`.strict`；`strict-a-holdout`→`.strict-holdout`；`strict-a-v2`→`.strict-v2`；`strict-a-v2-holdout`→`.strict-v2-holdout`（L163–176）。
- 桩测 main()（打桩 `_call_model`，无 httpx 请求）：五档默认文件名全部解析正确、code=0；嵌套 `--labels-out` / `--raw-out` 父目录自动创建并写入，code=0。
- 单测（仓库外 junitxml 解析）：47 例，0 失败 / 0 错误 / 0 跳过。
- 提示词清单：amendment 1,811 字符（≈452 tok，chars/4）；`STRICT_A_V2_BODY` 4,825；`STRICT_A_V2_PROMPT` 7,509（≈1,877 tok）；`STRICT_A_V2_HOLDOUT_PROMPT` 5,790。
- 接缝：V2_BODY 仅含一个 `## Output`；顺序为 Mandatory checks → amendment → Output（L99–103 → L142–154 → L105）。

冻结/已有输出对照（只读）：真人 `p3c/labels_user.json`：005:01 partial、003:05 supported、003:07 supported、004:03 partial。已有 `judge_A_labels.strict.json`（V1）：005:01 partial、003:05 partial、003:07 partial、004:03 partial。已有 `judge_A_labels.strict-v2.json`（V2 full）：005:01 partial、003:05 supported、003:07 supported、004:03 partial——四条与真人标签对齐。注意：该实测仅覆盖 **full V2**（保留 EX1/EX2），holdout 变体无实测跑批。

---

## Q1. 005:01 是否会被 V2 反推成 supported？

**结论：有缺陷（边界风险）。full V2 实测守住 partial；规则文本存在被短回路成 supported 的缝隙，holdout 失去 EX1 锚点后风险上升。**

### 证据（原文逐句）

Claim `report:aioir_005:01`：
> "Slightly degraded performance accompanies the approach, as indicated by a PSNR drop to 24.75 dB."

Evidence：
> "However, this comes at the cost of slightly degraded performance, with PSNR dropping to 24.75 dB."

Excerpt：
> "...For instance, the 4-Step→8-Step setting achieves the highest PSNR but requires 154 ms for inference... **Conversely, reducing the number of diffusion steps can drastically reduce the inference time.** However, this comes at the cost of slightly degraded performance, with PSNR dropping to 24.75 dB. Interestingly, the DAM V2→Depth-Pro [69] setting offers a balance..."

承载工作点的限定语（reducing the number of diffusion steps）恰在证据句的**紧前邻句**。

V2 amendment 三条相关规则：
- L146（邻句规则）："The sentence immediately before or after the quoted sentence can carry the setting, dataset, stage or scope. **If the qualifier appears there and governs the quoted number, record it as present — never as missing.**"
- L150（load-bearing）："the qualifier fixes the operating point the number was measured at (a configuration, precision, **step count**, data split or scope). If the claim states the number without that limit, the claim now reads as a broader or different result... qualifier = dropped by the claim -> partial."
- L151（reader test）："would a reader who saw only the claim draw a stronger or different conclusion than the evidence supports? If yes, the qualifier is load-bearing -> partial."

### 分析

1. 判别要素齐备：005:01 的限定语是 step-count 工作点，正落在 L150 列举的 "step count"  archetype；L151 reader test 下，只看 claim 的读者无法得知 24.75 dB 是在减少扩散步数的设置下测得，结论被泛化 → load-bearing → partial。
2. **张力所在**：L146 先于 L148–151 的 background/load-bearing 拆分给出无条件判语 "record it as present — never as missing"，且未声明该 present 是"待判别"的临时记录。flash 级模型存在在 L146 即短回路（邻句承载限定语 → present → 四要素其余匹配 → supported）、不再走 L150/L151 的路径。L148 的标题 "Separate background setting from a load-bearing operating point" 是对后续拆分的引入，但 L146 的 "present" 没有被明确收编为该拆分的输入。
3. 现有 full V2 跑批守住了 partial（reason：`qualifier=missing(reducing diffusion steps)`），但同批 prompt 保留了 EX1（L113–121）——EX1 正是本 case 的 partial worked example，是强锚点。**V2 holdout 丢掉 EX1/EX2 后，005:01 只靠 L150/L151 文本支撑，上述缝隙暴露得更明显。**
4. 身体规则 L102（"If the claim asserts a condition that the evidence does not state, qualifier = missing -> partial"）针对"claim 主张而证据未述"的条件，不直接覆盖"claim 省略工作点"的情形；该情形由 L150 承担，目前 L150 文本是够的，问题在 L146 的前置措辞。

### 最小修改建议（待用户决定）

- 改 L146 末句，把 present 明确降级为待判别输入：
  - 现："If the qualifier appears there and governs the quoted number, record it as present — never as missing."
  - 改："If the qualifier appears there and governs the quoted number, carry it into the four-element check; whether it counts as present or dropped is decided by the background/load-bearing test below."
- 或在 L150 末尾补一句优先级声明：
  - "A neighbour-carried step count or configuration that the claim omits is never recorded as present merely because it appears in a neighbouring sentence; it stays qualifier = dropped by the claim -> partial."

---

## Q2. 003:05 / 003:07 能否翻回 supported？

**结论：通过（规则充分，full V2 实测已翻回 supported）。残留为判据解释空间，不构成阻断性缺陷。**

### 证据（原文逐句）

**003:05**（设置词在邻句）：
- Claim："When the decoder's CSA+SSA is replaced by ASSSA and ASCSA, PSNR rises by 0.51 dB and 1.17 dB, respectively, supporting the adaptive selection mechanism's effectiveness."
- Evidence："Replacing the decoder's CSA+SSA with ASSSA and ASCSA yields PSNR gains of 0.51 dB and 1.17 dB, respectively, validating the effectiveness of the adaptive selection mechanism."
- Excerpt："...Key Components. As shown in Fig. 12, we present the ablation results of key components **under the Composited Degradations setting**... Replacing the decoder's CSA+SSA with ASSSA and ASCSA yields PSNR gains of 0.51 dB and 1.17 dB..."

**003:07**（设置词在邻句且跨行断词）：
- Claim："PSNR rises from 29.6924 dB without prompts to 30.0593 dB with three prompts, and adding more prompts produces only marginal gains."
- Evidence："The PSNR increases from 29.6924 dB without prompts to 30.0593 dB with three prompts, while further increasing the number of prompts brings only marginal gains."
- Excerpt："...posited **degra- dation** setting, as reported in **Tab. VIII**. Introducing prompts consistently improves... The PSNR increases from 29.6924 dB without prompts to 30.0593 dB with three prompts, while further increasing the number of prompts brings only marginal gains..."

### 分析

1. **003:05 由 L149 background 句承担翻转**："Background: the setting names the table, section or benchmark that every quoted number in that passage shares ('**under the X setting**'). If the claim restates the same scoped comparison without generalising it, it need not repeat the setting; do not return partial for this." 邻句的 "under the Composited Degradations setting" 与 L149 给出的范例措辞逐形对应；claim 复述同一消融比较（CSA+SSA→ASSSA/ASCSA，0.51/1.17 dB），未泛化到其他设置；entity/quantity/comparison 均匹配。L151 reader test 补充：只看 claim 不会得出更强或不同结论 → background → supported。
2. **003:07 由 L147 排版归一化 + L149 background 两句共同承担**：
   - L147："Words split or hyphenated by the PDF layout ('Com-posited', 'Com posited', 'gradi-ent', **a word broken across lines**) are one word. A qualifier must never be scored missing because the layout broke the word." —— 覆盖 excerpt 中跨行断开的 "degra- dation"，复原为 "degradation"。
   - L149："Composited degradation setting, Tab. VIII" 属于该段共享的评测设置/表格归属；claim 保持同一 prompt 消融比较 → 不必复述设置。
3. 实测对齐：V2 full 跑批两条均 supported，reason 分别为 `qualifier=match(composited-deg ablation)` 与 `qualifier=match(composited deg, Tab VIII)`，与上述规则路径一致。

### 残留风险（非阻断）

- L149 的 "every quoted number in that passage shares" 依赖 judge 自行判断设置是否覆盖该段全部数字；holdout 内没有 background 类 worked example（EX1/EX2 均为 partial），纯靠文字规则。
- 可选加固（不泄漏标识串）：在 L149 后补一条泛化范例，例如："e.g. an ablation reported under a named degradation setting or table need not repeat that setting when the claim keeps the same comparison."

---

## Q3. 004:03 脚注规则是否仍生效、是否与新规则冲突？

**结论：通过（脚注规则保留，无直接冲突）。一处优先级未显式声明，holdout 丢掉 EX2 后仅靠文本规则。**

### 证据（原文逐句）

Claim `report:aioir_004:03`：
> "MIRNet outperforms KinD by 3.27 dB on LoL and DeepUPE5 by 0.69 dB on Adobe-Fivek."

Evidence：
> "Notably, when compared to the recent best methods, MIRNet obtains 3.27 dB performance gain over KinD [124] on the LoL dataset and 0.69 dB improvement over DeepUPE5 [100] on the Adobe-Fivek dataset."

Excerpt（脚注在证据句之后、同一片段内）：
> "... 5 Note that the quantitative results reported in [100] are incorrect. The correct scores are later released by the original authors [link]."

### 分析

1. 脚注不在"邻句设置"范畴，而在 excerpt 失效事实范畴。身体规则仍在位：
   - L101："Read the whole source_excerpt... any footnote, correction or caveat printed inside the excerpt is part of the evidence and can invalidate a quoted number."
   - L103："If the excerpt itself says a cited result is wrong or invalid, that comparison is invalidated -> partial."
2. Amendment 末句 L153 显式保留："**The footnote rule, the near-verbatim rule and the label boundaries above are unchanged**: a footnote invalidating the cited numbers, or a claim that only rephrases the evidence, is still not supported."
3. 无直接冲突：L146 邻句规则与 L149 background 处理的是 setting/dataset/stage/scope 归属；脚注是对数字有效性的否定，不属于同一类。L149 background 不会把失效脚注归类成共享设置——脚注不是"该段所有数字共享的评测条件"。
4. 实测对齐：V2 full 跑批 004:03 仍 partial，reason `qualifier=mismatch([100] results incorrect per footnote)`。

### 残留风险（非阻断）

- L153 未显式写明：background/load-bearing 的归类不能推翻失效脚注。极端情形下模型可能把 LoL/Adobe-Fivek 数据集当作背景设置而放过 [100] 失效结论。
- V2 holdout 丢弃 EX2（L122–130，本 case 的 partial 范例），脚注判定只剩 L101/L103/L153 文本支撑。
- 最小建议：在 L153 追加一句："A footnote or correction invalidating a cited number overrides any background/scope reading; that comparison stays partial."

---

## Q4. V2 holdout 是否泄漏 005:01 / 004:03 可识别内容？

**结论：通过。子串层与语义层均未发现可识别泄漏。**

### 子串层扫描（`STRICT_A_V2_HOLDOUT_PROMPT` vs `STRICT_A_V2_PROMPT`）

| 标识串 | 来源 case | holdout | full V2 |
|---|---|---|---|
| `24.75` / `Slightly degraded` / `diffusion steps` / `154 ms` / `4-Step` / `8-Step` / `Depth-Pro` / `UniUIR` | 005:01 |  absent | present（EX1） |
| `MIRNet` / `KinD` / `DeepUPE5` / `3.27` / `0.69` / `Adobe-Fivek` / `LoL` / `[100]` / `[124]` | 004:03 | absent | present（EX2） |
| `Composited` / `Tab. VIII` / `29.6924` / `30.0593` / `0.51` / `1.17` / `ASSSA` / `ASCSA` / `CSA+SSA` / `three prompts` | 003:05/07 | absent | absent |

holdout 保留的仅为 EX3 实体 `SASFormer` / `AnyIR`、泛化类别词 `step count`、`footnote`，以及身体规则原文。EX1/EX2 块在 holdout 中不存在，EX3 保留；`## Mandatory checks`、`NOT automatically supported`、`immediately before or after`、`qualifier = missing`、`wrong or invalid` 均在位。

### 语义层（distinctive bigram 重叠）

- amendment 与四条 case 的 claim/evidence/excerpt 文本：distinctive bigram 重叠 **0**。
- holdout 全文与四条 case：distinctive bigram 重叠 **0**；残留共享单词仅 `at`、`performance`、`methods`、`recent` 等通用词。
- 泛化类别词核查：L150 列举 "step count"、L153 提及 "footnote invalidating the cited numbers"——是规则轴名，不含数字、实体名、claim/evidence 原句或可直接套用的案例复述；按审计口径（数字/实体名/原句/结构等价复述）不构成泄漏。

### 备注

- 003 两条的标识串在所有档位 prompt 中均不存在（只在 packet 内），与本次 holdout 目标无关，一并复核通过。

---

## Q5. 7,509 字符是否过长稀释 Mandatory checks？

**结论：中低风险。Amendment 插在 Mandatory checks 之后、Output 之前；已有 L153 兜底复述，但 flash 级模型对前段硬性规则的注意力存在被长中段稀释的可能。**

### 证据

- 长度：V2_PROMPT 7,509 字符 ≈ 1,877 tok（chars/4）；其中 amendment 1,811 字符 ≈ 453 tok。V1 strict-a 为 5,698 字符 ≈ 1,424 tok。
- 位置（L156–157）：`_V2_HEAD, _V2_OUTPUT = STRICT_A_BODY.split("## Output", 1)`；`STRICT_A_V2_BODY = _V2_HEAD + amendment + "## Output" + _V2_OUTPUT`。即硬性检查 L99–103 → 453-tok qualifier 细则 → Output。
- 已有的稀释对冲：L153 末句复述 "The footnote rule, the near-verbatim rule and the label boundaries above are unchanged"。
- 上下文不是瓶颈：group_size=40，35 条 claim；风险在于长 system 中段对前段指令的召回衰减，而非上下文溢出。

### 最小修改建议（二选一，待用户决定）

- 方案 A（前置）：把 `## Qualifier scope` amendment 整块移到 `## Four elements` 之后、`## Mandatory checks` 之前，让不可协商的硬性检查成为 Output 前的最后一组行为规则。
- 方案 B（边界复述，改动更小）：在 `## Output` 前补一行兜底："Before labelling, re-check: near-verbatim is not automatically supported; an excerpt footnote invalidating a number keeps the comparison partial."

---

## 附：离线验证清单

1. 字节保持：strict-a sha256 `ef61880c…b4dc2`、5,698 字符；holdout 3,979 字符；`STRICT_A_BODY` 与 HEAD 逐字一致；`PROMPT_PROFILES["baseline"] == SYSTEM_PROMPT`。
2. 五档默认路径桩测：`judge_A_labels.json` / `.strict` / `.strict-holdout` / `.strict-v2` / `.strict-v2-holdout.json` 全部正确解析，code=0。
3. 嵌套目录：`--labels-out`、`--raw-out` 父目录不存在时自动创建并写入，code=0；写入仍走 `.tmp + replace` 原子替换（未改动）。
4. 单测：47 例，0 失败 / 0 错误 / 0 跳过。
5. 未发起任何网络调用；未设置真实 API key；未调用真实 `_call_model`；未修改源码；未 commit、未 git add。
