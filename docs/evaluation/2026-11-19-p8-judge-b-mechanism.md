# Judge B 生成机制与决策复核报告（report-level citation support, n=35）

> **⚠️ 门禁口径已被取代（2026-11-20）**：本文中出现的「当前 consensus / 当前 gate = `MEASURED_CANDIDATE` / 0.6535」是 **2026-11-19 的 n=35 口径**，已被 `docs/evaluation/2026-11-20-p8-p3c-expand-retest.md` 的 **n=83 复测**取代：consensus **0.3211**、gate **`SCREENING_ONLY`**、`human_calibration=false`。本文保留为当日 B 机制分析的历史记录，正文数字与结论（含 L16 / L264 / L268 / L382 / L403 / L461 等处的 `MEASURED_CANDIDATE` 表述）一律不改，当前状态以新文档为准。

- **日期**：2026-11-19（Asia/Shanghai）
- **范围**：`docs/evaluation/report-support-full/` 下 judge B 的标签、packet、prompt、调用记账与门禁口径；对照 A baseline / A strict / A V2 / human / subagent（独立标注）；`labels_independent.json` 经核验为 B 副本（§3.6），仅留档不作对照依据
- **方式**：只读代码与冻结产物，**0 API**（未读 key、未设 key、未发起网络请求）；未改任何 labels / 脚本 / 冻结文件；未 `git add`、未 `commit`；本文件是本轮唯一写入产物
- **仓库状态**：HEAD `8a71fc2`；除本报告这一新增未跟踪文件外，labels / 脚本 / 冻结文件均未改动（`.claude/skills/` 缺失告警与本任务无关）

> **一句话结论**：B 是 baseline prompt 在同一冻结 packet 上的第二次模型采样（文件层面已证输入逐字节相同；服务端是否确定不可本地判定）；它 34/1、κB=0.6535 的唯一漏判 `004:03`——**已证** baseline prompt 文本无脚注/更正规则，**可推**规则缺失提高漏判概率，**不可判定**该漏判必然复现或完全排除采样抖动；建议**保持 B lenient 不克隆 A V2**，聚合口径维持冻结的 `min(κA,κB)`，先做 0 API 复核与小规模 smoke，再决定是否给 B 单加脚注规则。

---

## §0 执行摘要（全部带数字）

1. **样本与分布**：n=35；human 33 supported / 2 partial（`004:03`、`005:01`）；B 34 supported / 1 partial（仅 `005:01`）；A baseline 35/0；A strict 31/4；A V2 33/2。
2. **B 对 human**：agreement 34/35 = **0.9714**，`p_o=34/35=0.971429`，`p_e=1124/1225=0.917551`，**κB=0.653465≈0.6535**；PABAK 0.9429；Wilson 95% CI [0.8547, 0.9949]。
3. **当前 consensus**：`min(κA=1.0, κB=0.6535)=0.6535 ≥ 0.60`，gate=`MEASURED_CANDIDATE`，`human_calibration=true`（记录于 `p3c/strict_v2_score/annotation_score.json`，A 参考文件已用 `--judge-a` 指向 V2）；`p3c/user_score/annotation_score.json` 是 A baseline 口径下的旧记录：consensus 0.0 / `SCREENING_ONLY` / `human_calibration=false`，勿混用。
4. **输入同一性（文件层面已证）**：`judge_A.json` 与 `judge_B.json` 均 50,534 B，sha256 `09d361a3d26fa2f5e2bf059a6a324d7590cbfab93db2d0991be82e2951d0f86a`；两次调用 prompt_tokens 完全相同（5,344 + 4,262 = 9,606）。
5. **prompt 档位（文件层面可推）**：B 落盘文件名无后缀，按 `PROFILE_SUFFIXES` 对应 `baseline`；baseline prompt **1,329 字符**，sha256 `665d5a9e3823b48f87eaf7f72b16bf972f8ef3bcb42707b0b08f6dac44066047`；模型 `deepseek-flash`，temperature 0，2 组（n=20 + n=15）。
6. **raw 响应未落盘**：仓库内不存在 B 的 raw JSONL；本地只保留解析后 labels、≤120 字符的 reasons 与聚合 usage，完整响应正文、`usage_raw` 明细、prompt_sha、wall-clock 均不可恢复。
7. **误差归因（三级表述）**：`005:01`（限定语在前一句）B 抓到、A baseline 漏掉；`004:03`（更正脚注在句后）B 与 A baseline 都漏，subagent 抓到。**已证**：baseline prompt 逐段对照确无脚注/更正规则，也无强制通读 excerpt / 邻句步骤；**可推**：规则缺失显著提高该类漏判概率；**不可判定**：n=1、raw 未落盘、无 seed/时间线，不能证明该漏判必然复现或与采样抖动无关。
8. **独立性价值（分层，且本批无正确增量）**：B 与 A V2 的唯一分歧是 `004:03`，而这一条 **B 判错**；本批 35 条上 B 相对 A V2 **没有带来任何正确增量**。B 的价值是结构性第二视角与宽松侧对照，而非更准。注意：`p3c/labels_independent.json` 实为 B 标签副本（见 §3.6），不能作独立证据；真正独立的是 `labels_subagent.json`，与 B 在两条 partial 上互补。把 B 改成 V2 克隆后，consensus 退化为单一判官自证，第二批次视角与宽松侧对照同时消失。

---

## §1 生成机制

### 1.1 链路与产物（离线建包 → 在线判定 → 离线评分）

| 段 | 脚本 | 是否联网 | 产物 |
|---|---|---|---|
| 建包 | `scripts/judge_report_support.py` | 否（DB `mode=ro`） | `judge_A.json`、`judge_B.json`、`judge_split.json`、`contrast_pairs.json`、`calibration_subset.json`、`packet_manifest.json` |
| 判定 | `scripts/run_citation_judge_api.py` | 是（DeepSeek 兼容端点） | `judge_A_labels.json`、`judge_B_labels.json`、`contrast_A/B_labels.json`；strict/V2 另写 raw JSONL |
| 评分 | `scripts/score_report_support.py`、`scripts/score_annotator_labels.py` | 否 | `score.json`、`p3c/*/annotation_score.json` |

- 建包常量：报告目录 `reports/p8-closeout-p3/`、DB `reports/bench-p8-round4/bench.db`、输出 `docs/evaluation/report-support-full/`、`DEFAULT_MODEL="deepseek-flash"`（`judge_report_support.py:23-29`）。
- `judge_A.json` 与 `judge_B.json` 是**同一个 dict 写两遍**；35 条 claim 全部 `double`，`single: []`（`judge_split.json`）。
- B 的选取逻辑（`run_citation_judge_api.py:408-411`）：`judge=="B"` 时只取 `judging=="double"` 的条目；本包 double=35、single=[]，故该过滤是空操作，B 与 A 看到同一 35 条、同一原序。

### 1.2 B 的标签文件记账（`judge_B_labels.json`，6,076 B）

| 字段 | 值 | 证据等级 |
|---|---|---|
| `model` / `calls[].model_returned` | `deepseek-flash` | 已证（文件内） |
| `calls` | 2 组：group 1 n=20，prompt 5,344 / completion 1,626；group 2 n=15，prompt 4,262 / completion 1,657 | 已证（文件内） |
| prompt profile | `baseline` | **文件层面可推**：文件名 `judge_B_labels.json` 无后缀，按 `PROFILE_SUFFIXES["baseline"]=""`；标签文件本身不存 profile 字段 |
| prompt sha256 | 未记录 | 无法本地判定（raw 未落盘，见 1.6）；按当前代码 `baseline` 常量复算为 `665d5a9e…066047` |
| 模型温度 / response_format | temperature 0、`json_object` | 代码已证（写死在 payload）；本次调用实际回包未留存 |
| 分组大小 | 20 + 15 | 由 `calls[].n` 反推；CLI 默认 40，实际应传了 `--group-size 20`，**命令行未落盘** |
| 运行时间 | 标签文件 mtime 2026-11-18 23:56:08；随 `8bc8e17` 入库 | 文件系统 / git 已证；UTC 时间戳未记录 |
| 凭证 | 环境变量 `RESEARCHOS_LLM_API_KEY` → `DEEPSEEK_API_KEY`，可选 `--api-key-file`；不解析 `.env` | 代码已证；本次未读任何 key |

### 1.3 五档 prompt 实测（当前工作树，离线渲染复算）

| profile | 字符长度 | sha256 |
|---|---:|---|
| `baseline`（B 与 A baseline 使用） | **1,329** | `665d5a9e3823b48f87eaf7f72b16bf972f8ef3bcb42707b0b08f6dac44066047` |
| `strict-a` | 5,698 | `ef61880c42ce3a69ea954701bbf8b85ef962aaed934bca65c2d73ee6db2b4dc2` |
| `strict-a-holdout` | 3,979 | `cb2682f8453a5b1d78e8812c74642f4d116a7920ff41f2ddabbd974584d33f57` |
| `strict-a-v2` | 7,509 | `687e7af86dbeeddc417ffad9e1c248ae317848856ea84d4065595be40584b64b` |
| `strict-a-v2-holdout` | 5,790 | `f8a0cef846202f970d7ceb8e7f0cd47e099cb122732add7f36b3b54891064159` |

### 1.4 模型与请求参数（代码层已证）

| 项 | 值 | 出处 |
|---|---|---|
| 端点 | OpenAI 兼容 `{base_url}/chat/completions`，默认 `https://api.deepseek.com` | `run_citation_judge_api.py` |
| 模型锁定 | 仅允许 `deepseek-flash`，其它值 `return 2` | 模型校验分支 |
| temperature | **0**（写死 payload） | 请求构造段 |
| response_format | `{"type":"json_object"}` | 请求构造段 |
| max_tokens / top_p / seed / thinking | 均未设置（payload 仅 model/messages/response_format/temperature 四键） | 请求构造段 |
| 超时 / 重试 / 并发 | 900 s；3 次重试退避 5/10 s；按 group 串行 | `_call_model` |
| user 消息 | 无散文模板，`json.dumps({"items": items}, ensure_ascii=False)` | `_call_model` |
| item 字段 | `claim_id, claim_text, evidence_text, source_title, section, source_excerpt`；`task_id/run_id/all_evidence` 被丢弃 | `_claim_items` |

### 1.5 解析、校验与落盘（无容错、无默认值）

- 严格 `json.loads(content)`；非 JSON、缺 `labels` list、条目非对象、未知 id、重复 id、标签不在四元组、`seen != expected`（**顺序也必须一致**）均抛错；重试 3 次后 `RuntimeError`。
- `reason = str(entry.get("reason",""))[:120]`：**落盘前截断到 120 字符**。
- 落盘原子：`.tmp` + `replace`；成功一组才写盘，不留半成品。
- 标签集合 `("supported","partial","unsupported","unclear")`；无大小写归一、无同义词映射、无 fallback 默认标签。B 的 35 条中 `unsupported=0`、`unclear=0`。

### 1.6 raw 响应是否落盘（关键缺口）

**结论：B 的原始 response 未落盘，本地不可恢复。**

- raw 仅在调用方显式传 `--raw-out` 时追加 JSONL（`_append_raw`）；记录字段含 `ts_iso / judge / profile / group / n / claim_ids / model / temperature / prompt_sha256 / response_content / usage`。
- 实测仓库内 `.jsonl` 仅有：`judge_A_strict_raw.jsonl`、`judge_A_strict_v2_raw.jsonl`、`p3c/holdout|strict_smoke|strict_v2_holdout|strict_v2_smoke/*/raw.jsonl`；**无 `judge_B` 任何 raw 文件**（`*B*raw*`、`*judge_B*jsonl*` 检索为空；`.pytest_tmp*` 下同名文件是测试夹具，与本评估无关）。
- 这意味着：
  1. B 的完整模型输出正文不可见，本地只能看到解析后标签与截断到 120 字符的 reason（实测 B reason 长度 min 56 / 中位约 87 / max 114 / 均值 86.8）；
  2. 每次调用的 `profile`、`prompt_sha256`、`usage_raw`（cached_tokens、reasoning_tokens 等明细）未留存；
  3. 无法复核 B 是否输出过被解析链丢弃的内容，也无法判断 reason 是模型原文还是截断结果；
  4. wall-clock 耗时、USD 成本未记录（无价目表，`cost_usd` 本就 `NOT_APPLICABLE`）。
- 对照：A strict / A V2 的 raw JSONL 存在，可直接读到 `response_content` 与 `prompt_sha256`（如 V2 首组 `prompt_sha256=687e7af8…b64b`，与 §1.3 复算一致）。

### 1.7 B 是否只是 baseline prompt 的第二次采样？

**判定：文件层面已证“同输入、同档位、同模型、同温度的两次批次”；服务端是否为确定性回放，本地无法判定。**

| 维度 | A baseline | B | 同一性 | 证据等级 |
|---|---|---|---|---|
| packet 字节 | `judge_A.json` | `judge_B.json` | **相同**：均 50,534 B，sha256 同为 `09d361a3…1d0f86a`（manifest 两值一致） | 已证 |
| prompt 档位 | baseline（文件名无后缀） | baseline（文件名无后缀） | 相同（推断自 `PROFILE_SUFFIXES`；标签文件不存 profile） | 文件层面可推 |
| prompt 文本 | `SYSTEM_PROMPT` 常量 | 同一常量 | 相同；当前代码复算长度 1,329、sha `665d5a9e…066047` | 代码已证；B 当次实际 prompt_sha 未留存 |
| 模型 / 温度 / 格式 | deepseek-flash / 0 / json_object | 同 | 相同 | 代码 + 记账已证 |
| 分组与顺序 | 20 + 15，原序 | 20 + 15，原序 | 相同；prompt_tokens 5,344 / 4,262 两判官逐组相等，说明送入内容一致 | 已证 |
| 请求时间 / 服务端批处理 / MoE 路由 | — | — | 可能不同：时间戳未落盘；temperature=0 **不保证**服务端确定性 | 无法本地判定 |
| 输出 | 35 supported | 34 supported + 1 partial（`005:01`） | completion tokens A 4,753 vs B 3,283，输出侧文本不同 | 已证 |

- **可写为事实**：A、B 是同一代码路径、同一冻结 packet、同一 baseline 常量、同一模型与温度下的两次独立批次调用；输入侧逐字节相同。
- **只能写为推断**：两次结果差 1 条（35/0 vs 34/1）与“temperature=0 下仍存在采样抖动”一致；但抖动来自服务端批处理、MoE 路由还是其它非确定因素，本地无 raw、无 seed、无时间线，**不能断言具体机制**，也不能把 B 的 partial 定性为“B 角色更严”。
- **旁证**：同一配置下 B 能判出 1 条 partial，说明模型具备读到 excerpt 前一句的能力；A 那次没读到。跨源错误证据对照 A/B 均 35/35 unsupported（见 §3.4），区分能力在“换论文”层面稳定，在“同句丢限定/脚注”层面不稳。

---

## §2 误差结构（两条逐条）

### 2.1 条目 A：`report:aioir_005:01` —— B 抓到（partial，与 human 一致）

**B 标签**：`partial`
**B reason 原文**（`judge_B_labels.json["reasons"]`，93 字符，未截断）：
> “Evidence ties the 24.75 dB PSNR drop to reducing diffusion steps; claim drops that qualifier.”

**packet 原文**（`judge_B.json`，excerpt 703 字符）：

- **claim_text**：“Slightly degraded performance accompanies the approach, as indicated by a PSNR drop to 24.75 dB.”（96 字符）
- **evidence_text**：“However, this comes at the cost of slightly degraded performance, with PSNR dropping to 24.75 dB.”（97 字符）
- **source_title**：“UniUIR: Considering Underwater Image Restoration as An All-in-One Learner”
- **source_excerpt**：“…ime. For instance, the 4-Step→8-Step setting achieves the highest PSNR but requires 154 ms for inference, which is considerably longer than the baseline. Con- versely, reducing the number of diffusion steps can drastically reduce the inference time. However, this comes at the cost of slightly degraded performance, with PSNR dropping to 24.75 dB. Interestingly, the DAM V2→Depth-Pro [69] setting offers a balance between performance and efficiency. …”

**决定性信息位置**：限定条件 “reducing the number of diffusion steps” 在证据句**前一句**，不在 `evidence_text` 句内；**在 excerpt 内**（已实测命中）。human 裁决：partial，依据 “qualifier present in evidence, absent in claim”。

**归因（混合，两条都成立）**：

- **(b) 采样抖动成分**：baseline prompt 的 partial 定义里**有** “drops a key qualifier” 字样（见 §2.3 第 3 段），规则文本存在；B 这一次沿 excerpt 前一句找到了被删限定，并在 reason 里写出了比对。A baseline 同条目 reason 为 “Evidence states slightly degraded performance with PSNR dropping to 24.75 dB.”——纯复述，未做比对。同一规则两次触发一次、未触发一次，属于弱规则下的偶然差异。
- **(a) 结构性成分**：prompt 没有要求“先通读 excerpt / 邻句再下结论”，也没有限定语清单；能否看到前一句完全靠模型自觉。B 这次命中不能证明规则稳定，只能证明信息在输入里、模型偶尔会用。

### 2.2 条目 B：`report:aioir_004:03` —— B 漏掉（supported，human=partial）

**B 标签**：`supported`
**B reason 原文**（87 字符，未截断）：
> “Evidence states 3.27 dB gain over KinD on LoL and 0.69 dB over DeepUPE5 on Adobe-Fivek.”

**packet 原文**（excerpt 590 字符）：

- **claim_text**：“MIRNet outperforms KinD by 3.27 dB on LoL and DeepUPE5 by 0.69 dB on Adobe-Fivek.”（81 字符）
- **evidence_text**：“Notably, when compared to the recent best methods, MIRNet obtains 3.27 dB performance gain over KinD [124] on the LoL dataset and 0.69 dB improvement over DeepUPE5 [100] on the Adobe-Fivek dataset.”（197 字符）
- **source_title**：“Learning Enriched Features for Real Image Restoration and Enhancement”
- **source_excerpt**：“…e report PSNR/SSIM values of our method and several other techniques in Table 5 and Table 6 for the LoL [107] and MIT- Adobe FiveK [12] datasets, respectively. It can be seen that our MIRNet achieves signiﬁcant improvements over previous approaches. Notably, when compared to the recent best methods, MIRNet obtains 3.27 dB performance gain over KinD [124] on the LoL dataset and 0.69 dB improvement over DeepUPE5 [100] on the Adobe-Fivek dataset. 5 Note that the quantitative results reported in [100] are incorrect. The correct scores are later released by the original authors [link].”

**决定性信息位置**：更正脚注在证据句**后一句**，不在 `evidence_text` 句内；**在 excerpt 内**（已实测命中 “incorrect”）。human 裁决：partial，依据 “footnote in the cited passage invalidates the quantitative comparison”。

**归因（三级表述，不做过强因果）**：

- **已证**：B 的 reason 是证据句数字的逐句复述，完全没有提及脚注；本次输出只对 `evidence_text` 句内做了比对，未读句后 excerpt。
- **已证**：baseline prompt **没有任何脚注 / 更正 / caveat 规则**：既没说“excerpt 内印刷的脚注属于证据”，也没说“脚注判错的数字应使比较失效”。对照 strict-a prompt 才出现 “any footnote, correction or caveat printed inside the excerpt is part of the evidence and can invalidate a quoted number” 与 Example 2（即本条目）。
- **可推**：规则缺失显著提高该类漏判概率；subagent 独立抓到该脚注（partial），说明信息本身可读。
- **不可判定**：n=1、B raw 未落盘、无 seed/时间线，无法证明该漏判“必然复现”或“完全排除采样抖动”；也不能断言模型下次遇到同类脚注一定漏。

### 2.3 baseline prompt 逐段盘点（1,329 字符，`SYSTEM_PROMPT` 原文）

| 段 | 原文要点 | 对两类错误的覆盖 |
|---|---|---|
| 1. 角色 | “You are a strict citation-support judge.” | 无要素、无流程 |
| 2. 输入字段说明 | claim_id / claim_text / evidence_text / source_title, section / source_excerpt 各自定义；excerpt 仅被描述为 “the complete source chunk containing the evidence” | 未要求以 excerpt 为判定对象 |
| 3. 任务与四标签边界 | supported=directly entails as written；partial=“supports part … but the claim overstates, drops a key qualifier, or changes scope”；unsupported=不支持/矛盾/不同对象；unclear=片段歧义 | 有“丢限定”字样；**无**脚注使数字失效、**无**邻句承载限定语的说明；partial 触发条件未展开 |
| 4. 反先验 | 不用外部知识；不因引用存在而奖励；不因通顺而当真；逐字复制若只是片段也不自动 supported | 无要素比对顺序、无 excerpt 通读要求 |
| 5. 输出 schema | `{"labels":[{"claim_id","label","reason":"<=120 chars"}]}` | reason 无要素格式要求 |
| 6. 顺序约束 | 每条目一项、同序、JSON 外无散文 | — |

**缺失清单**（baseline 相对 strict-a / V2）：无实体/数值/限定/比较四要素分解；无“先比对后下结论”的强制顺序；无脚注/更正规则；无邻句/上下文归属规则；无 few-shot；无限定语是否 load-bearing 的判别测试。

### 2.4 归因表

| 条目 | human | B | 决定性信息位置 | prompt 有无对应规则 | 主归因 |
|---|---|---|---|---|---|
| `005:01` | partial | partial ✅ | excerpt 前一句（限定语） | partial 定义有 “drops a key qualifier”，但无邻句通读步骤 | (b) 弱规则下采样触发；(a) 结构上无强制 excerpt 检查 |
| `004:03` | partial | supported ❌ | excerpt 句后（更正脚注） | **已证**：无脚注规则、无 caveat 失效规则 | **已证**规则缺失；**可推**缺失提高漏判概率；**不可判定**必然复现或排除抖动（n=1、raw 未落盘） |

---

## §3 0.6535 的结构

### 3.1 B vs human 混淆矩阵（行=B，列=human，n=35）

| B ＼ human | supported | partial | 行计 |
|---|---:|---:|---:|
| supported | **33** | 1（`004:03`） | 34 |
| partial | 0 | **1**（`005:01`） | 1 |
| unsupported | 0 | 0 | 0 |
| unclear | 0 | 0 | 0 |
| 列计 | 33 | 2 | 35 |

**κ 复算**（四标签口径，`score_annotator_labels.py:136-147` 同公式）：

- `p_o = 34/35 = 0.971429`
- `p_e = (34·33 + 1·2)/35² = (1122 + 2)/1225 = 1124/1225 = 0.917551`
- `κ = (p_o − p_e)/(1 − p_e) = (0.971429 − 0.917551)/(1 − 0.917551) = 0.053878/0.082449 = 0.653465 ≈ 0.6535`
- PABAK = `2·p_o − 1 = 0.942857`

### 3.2 四档判官 vs human 总览

| 判官 | 分布 supported/partial/unsupported/unclear | agreement | `p_o` | `p_e` | κ | 错判条目（判官→human） |
|---|---|---:|---:|---:|---:|---|
| A baseline | 35/0/0/0 | 33/35 = 0.9429 | 0.942857 | 0.942857 | **0.0000**（退化：单侧全 supported，`p_o=p_e`） | `004:03` sup→par；`005:01` sup→par |
| A strict | 31/4/0/0 | 33/35 = 0.9429 | 0.942857 | 0.841633 | **0.6392**（0.639175） | `003:05` par→sup；`003:07` par→sup（两条误杀 partial） |
| A V2 | 33/2/0/0 | 35/35 = 1.0000 | 1.000000 | 0.892245 | **1.0000** | 无 |
| **B** | 34/1/0/0 | 34/35 = 0.9714 | 0.971429 | 0.917551 | **0.6535**（0.653465） | `004:03` sup→par |
| subagent（唯一独立标注） | 34/1/0/0 | 34/35 = 0.9714 | 0.971429 | 0.917551 | **0.6535**（0.653465） | `005:01` sup→par（partial 落在 `004:03`） |
| independent（**实为 B 副本**，见 §3.6） | 34/1/0/0 | 34/35 = 0.9714 | 0.971429 | 0.917551 | 0.6535（同 B，副本自比） | `004:03` sup→par（partial 落在 `005:01`） |

### 3.3 四方两两逐条比对（A baseline / A strict / A V2 / B）

| 对比 | 一致率 | 一致条数 | 分歧清单（id: 前者→后者） |
|---|---:|---:|---|
| A baseline × A strict | 0.8857 | 31/35 | `003:05` sup→par；`003:07` sup→par；`004:03` sup→par；`005:01` sup→par |
| A baseline × A V2 | 0.9429 | 33/35 | `004:03` sup→par；`005:01` sup→par |
| A baseline × B | 0.9714 | 34/35 | `005:01` sup→par |
| A strict × A V2 | 0.9429 | 33/35 | `003:05` par→sup；`003:07` par→sup（V2 收回两条误杀） |
| A strict × B | 0.9143 | 32/35 | `003:05` par→sup；`003:07` par→sup；`004:03` par→sup |
| A V2 × B | 0.9714 | 34/35 | **`004:03` par→sup（唯一分歧）** |

补充：B × independent **35/35 全同**是同一标签集与副本的自比（见 §3.6），**不构成独立性或稳定性证据**。B × subagent **33/35**，分歧正是两条 partial 方向对调：`004:03` B=supported→subagent=partial；`005:01` B=partial→subagent=supported。

### 3.4 B 的分层价值（先承认本批无正确增量）

**前提事实**：A V2 在本批 35 条上 35/35 命中 human；B 相对 A V2 的唯一分歧是 `004:03`，而这一条 **B=supported 是错的**（human=partial）。因此：**在本批 35 条上，B 相对 A V2 没有带来任何正确增量**；B 的价值不是“更准”，而是以下三层，且都需要在未来扩样中继续验证。

1. **结构性第二视角（同输入、同档位、不同批次）**：B 与 A baseline 是同一冻结 packet、同一 baseline prompt、同一模型与温度下的两次批次调用；保留 B 才能在扩样时度量“prompt 之外的批次抖动幅度”（本批观测为 1/35）。注意：这只是同配置重复样本，不等于跨模型/跨视角独立复核。
2. **宽松侧对照（lenient 阈值）**：B 的 partial 判定阈值更松，本批只判出 1 条 partial；未来扩样中，这类宽松输出可用于标记“严格档可能漏掉的弱证据”，作为严格判罚的反向参照。B 对 35 条跨源错误证据对照 **35/35 unsupported**（contrast_B_labels），与 A 对照一致；宽松只作用于“同句/同段细节”，不放松“换论文”的实体层拒绝。
3. **与 subagent 的盲点互补（唯一真实独立来源）**：subagent 抓到脚注（`004:03`）、漏掉限定语（`005:01`）；B 抓到限定语、漏掉脚注。两类不同结构的错误被两个判官分别标记，并置后覆盖了两类盲点；`labels_independent.json` 是 B 副本（§3.6），不计入互补来源。
4. **定性判读（非硬证据，审计 U3）**：B 在 `005:01` 的 reason “ties the 24.75 dB PSNR drop to reducing diffusion steps; claim drops that qualifier” 看起来是 35 条 baseline 输出里少数带要素比对形态的 reason；这是对 reason 文本形态的人工定性判读，raw 未落盘，不能作为模型稳定具备要素比对能力的硬证据。
5. **本批不能主张的结论**：不能凭 B×independent 35/35 证明稳定性；不能称 B 为“baseline 档唯一抓到 `005:01` 的第三个独立来源”；不能把 `004:03` 分歧定性为“机理明确、非噪声”（见 §2.2 三级表述）。

### 3.5 把 B 改成 V2 会失去什么

- **信息冗余化**：B 标签将与 A V2 同源同 prompt，`min(κA,κB)` 变成同一判官两次打分的自洽度；任何 V2 prompt 缺陷会被计成“双边一致”，不会在 consensus 层暴露。
- **双视角消失**：lenient 侧样本（34/1、reason 复述形态、baseline 抖动幅度）不再存在；后续无法再测量“严格档 vs 宽松档”的边界迁移量。
- **盲点互补断裂**：`005:01` 型与 `004:03` 型错误目前由 B 与 subagent 分别标记；若 B 克隆 V2，这组跨判官互补只剩 V2 单侧；strict 档历史上误杀 `003:05`/`003:07` 的教训（§3.2）也将失去独立参照。
- **门禁语义变化**：当前 consensus 名义上是双判官最小值；克隆后实质是单判官 κ，门槛从“两个视角都过线”退化为“一个视角过线”，但脚本口径未变，容易被误读为双校准。

### 3.6 独立性来源核验：`labels_independent.json` 实为 B 副本

**判定证据（可复算，35/35 一致）**：

| 核验项 | B（`judge_B_labels.json`） | independent（`p3c/labels_independent.json`） | 结论 |
|---|---|---|---|
| labels 逐条比对 | 34 supported / 1 partial | 34 supported / 1 partial | **35/35 label 相同** |
| partial 集合 | `{report:aioir_005:01}` | `{report:aioir_005:01}` | 完全相同 |
| `annotator` 字段 | `model-annotated, annotator model identity unavailable` | `model-annotated, annotator model identity unavailable` | 相同，**非** `independent-subagent` |
| 文件大小 | 6,076 B | 6,997 B | 差异来自 independent 文件额外携带 `schema / annotator_kind / packet` 标注包结构，标签集无差异 |

**真正的独立标注来源**：`labels_subagent.json`，`annotator="independent-subagent"`、`blind_to_judge=true`；与 B 差 2/35（`004:03`、`005:01`，方向对调，见 §3.3）。

**对论证的影响**：

1. §3.3 的 B × independent 35/35 是同一标签集与其副本的自比，**属同义反复**，不能作为一致性、稳定性或独立性证据；
2. 后续所有独立对照、盲点互补论证，以 `labels_subagent.json` 为唯一独立标注来源；independent 文件仅作留档，不进入 κ 与互补结论；
3. **不可本地判定**：副本是落盘时复制、导出打包，还是两次调用复用了同一结果，本地无流程记录可考；该文件的命名（`independent`）与其实际内容不符，后续重命名或加注需另立任务。

---

## §4 不改 B 的选项（聚合 / 门禁侧）

现状数字：κA（V2）=1.0000，κB=0.6535，n=35，human 33/2；冻结门禁（`score_annotator_labels.py:224-241`）：`annotator_kind=="human"` 且 `n≥30` 且 κA/κB 均非 null 且 `min(κA,κB)≥0.60` → `MEASURED_CANDIDATE`；subagent κ 只作诊断，不进 gate。

| 选项 | 代入算式 | 得到的 consensus | 对 gate 的影响 | 风险 | 是否违背现有门禁口径 | 立场 |
|---|---|---|---|---|---|---|
| (a) **min（现状）** | `min(1.0000, 0.6535)=0.6535` | 0.6535 ≥ 0.60 → `MEASURED_CANDIDATE` | 维持现状；弱侧 B 卡住上限。**min 取较弱判官是保守设计而非缺陷**：它拒绝让强侧单独把系统抬过线；B 在本批更弱，0.6535 即当前口径下的**保守下界** | n=35、少数类仅 2 条，κ 对单条翻转极敏感；0.6535 余量仅 0.0535 | **不违背**：与冻结脚本 `consensus_basis="min(kappa.A,kappa.B)"` 一致 | **维持** |
| (b) **mean** | `(1.0000+0.6535)/2=0.82675` | 0.8268 ≥ 0.60 → 候选 | 表面分提高，掩盖 B 弱侧 | 弱判官被强判官平均抬过线；偏差方向单向（只在强侧存在时出现）；无法反映任一侧失效 | **违背**：看到 0.6535 后改聚合公式属 moving the goalposts；脚本口径是 min | 不采纳 |
| (c) **max** | `max(1.0000, 0.6535)=1.0000` | 1.0000 → 候选 | 等于放弃弱侧保护 | 任一判官失效都不影响 consensus；与双判官设计目的直接冲突 | **明确违背**：max 是最典型的事后放宽 | 不采纳 |
| (d) **一严一宽双阈值** | 严侧 κA≥0.60（1.0 过）；宽侧对照拒绝率 35/35（B 过）；support-side κB 不进 gate | 按新口径可判候选；按现脚本仍取 min=0.6535 | 把“一致性 κ”与“错误证据拒绝率”拆成两道门 | 两套阈值需预先注册并写入门禁脚本；当前 B 的 support 侧能力不再被 κ 度量；宽侧可能长期偏松 | **有条件违背**：若作为下一轮预注册规则不算 goalpost；若为本轮看到结果后新设则属 goalpost | 留作下一轮设计议题，**本轮不改** |
| (e) **B 降为诊断、不进 gate** | consensus=κA=1.0000（单判官） | 1.0 → 候选 | gate 不再要求 B 可算 | 单判官自证；V2 的任何盲点无人复核；与“双判官互盲”的立项前提冲突 | **违背**：现脚本要求 A/B 两侧 κ 均定义后取 min；摘除 B 是改门禁成员 | 不采纳；B 可保留诊断位，但 gate 成员不应本轮摘除 |
| (f) **加第三 judge C** | 现脚本不纳入；若改为 `min(κA,κB,κC)` 或中位数：`min(1.0,0.6535,κC)`；κC 未测 | 未知；κC≥0.6535 时 consensus 仍 0.6535，κC 更低则被新弱侧卡住 | 增加独立视角与盲点覆盖；分散单判官抖动 | 需 API 与新一轮标注；n=35、少数类 2 条下第三判官 κ 同样不稳定；新判官 prompt/模型需先定口径 | 不违背现脚本（脚本只认 A/B），但扩展门禁成员需同步改脚本并预注册 | **认可为中期路径**，排在 0 API 复核与 smoke 之后 |

**明确立场**：本轮维持 (a) min 不变。(b)(c) 是看到 0.6535 后单向放宽，直接破坏冻结的弱侧保护；(d)(e) 改变门禁成员或阈值，必须在下一轮以预注册规则落地，不能在本轮数据上事后切换；(f) 是正当的中期方向，但属于新增成本项，不解决当前 B 的脚注盲点诊断。

---

## §5 改 B 的选项

### 5.1 成本基准（B 实测 token，可复算）

| 口径 | prompt_tokens | completion_tokens | 总 tokens | 调用数 | 每条摊销 prompt / completion |
|---|---:|---:|---:|---:|---|
| B baseline 实测 | 9,606（5,344 + 4,262） | 3,283（1,626 + 1,657） | **12,889** | 2 | 274.46 / 93.80 |
| A baseline 实测 | 9,606 | 4,753（2,641 + 2,112） | 14,359 | 2 | 274.46 / 135.80 |
| A strict 实测 | 14,264 | 7,908 | 22,172 | 4 | 407.54 / 225.94 |
| A V2 实测 | 14,041 | 5,595 | 19,636 | 3 | 401.17 / 159.86 |
| contrast B 实测 | 12,095 | 2,146 | 14,241 | 2 | 345.57 / 61.31 |

- 两点线性拟合（B 两组）：prompt intercept ≈ **1,016** tokens/请求，边际 ≈ **216.4** tokens/条；completion 组间不稳（81.3 / 110.5 每条），均值 93.80。
- 仓库无价目表，USD 不估算；以下成本均以 token 数为单位。

### 5.2 选项表

| 选项 | 机制改动 | 预期 κB（推算依据） | 误杀风险 | 独立性代价 | API 成本（token 单位） | 备注 |
|---|---|---|---|---|---|---|
| (a) **`b-strict-footnote`**：baseline 基础上只加脚注/限定语检查条款，保留其它 lenient 行为 | system prompt 增补：“excerpt 内印刷的脚注/更正/caveat 属于证据；脚注判错的量化比较失效 → partial”；不引入四要素全量清单与 V2 邻句规则 | **理想情形**：仅 `004:03` sup→par，其余 34 条不动 → B′ 33/2，与 human 全同，`p_o=1.0`，`p_e=(33·33+2·2)/1225=1093/1225=0.892245`，**κ=1.0000**。**保守情形**：参照 A strict 实测——同类加严规则翻出 4 条 partial，其中 2 条误杀（`003:05`、`003:07`），落到 31/4、κ=0.6392；脚注条款范围更窄，误杀面应小于 strict，但本地无法证明 | 中：脚注条款本身只动“被更正的数字”，但若模型把 ablation/设置类句子也读成 caveat，会复现 strict 的两条误杀 | 中低：prompt 仍不同于 V2，lenient 主体保留；partial 召回向严格侧移动一档 | 重跑 35 条：prompt ≈ 基线 9.6k + 条款固定增量（估 +0.1–0.2k/请求，2 请求）；completion 按 baseline 3.3k 到 V2 档 5.6k 之间；**总量 ≈13–15.5k tokens**；对照 35 对可选重跑 ≈14.2k | **按结果定制规则的风险**：条款直接针对已观察到的 `004:03` 失败模式，属事后规则工程；必须在留出条目上验证不误杀，不能只凭两条已知 partial 定稿 |
| (b) **B 直接用 V2** | B 换 `strict-a-v2` prompt（7,509 字符，sha `687e7af8…444839`）重跑 | B 标签等同 A V2 参考：33/2，**κB=1.0000**；consensus=`min(1.0,1.0)=1.0000`。依据：V2 已在本批 35 条上 35/35 命中 human；但那是同模型同批样本，换 B 批次重跑有抖动风险 | 本样本误杀 0（V2 收回了 strict 的两条误杀）；跨样本未测 | **高（不可接受）**：B 成为 A V2 克隆，§3.5 列出的冗余、双视角、互补盲点全部丧失 | 一轮 35 条 ≈ A V2 实测 **19.6k tokens**（prompt 14.0k / completion 5.6k）；另需 contrast 重跑 | 不采纳：与“B 的 lenient 视角本身有价值”的既定判断冲突 |
| (c) **B 换模型 / 换温度** | 更换 `--model`（注：现脚本锁定 deepseek-flash，改模型需先改校验分支）或 temperature>0 | **本地无可复算依据，不预测数值**。参照 baseline 内部抖动：同模型 temp=0 两次批次已差 1 条；换模型是未控制变量，按 2026-11-18 口径跨模型不可直接比较；提温通常放大抖动、降低 agreement | 未知；新模型对 33 条 supported 的误杀率无基线 | 中：模型不同带来视角差异，但也可能更松或更严，方向不可控 | 一轮 35 条 ≈13–15k tokens（prompt 随条目不变，completion 视模型）；对照 35 对 ≈14.2k；需重新建立该模型的 κ 基线 | 仅在 (a) 被证无效、且扩样计划批准后再议；当前锁定模型口径不应本轮放开 |

### 5.3 关于 `b-strict-footnote` 的特别说明

- **理论推算**：规则只修脚注盲点，`004:03` → partial；`005:01` B 已判 partial 保留；其余 33 条 supported 不动 → 分布 33/2，κ=1.0000（算式见 5.2(a)）。
- **为什么这仍是“按结果定制规则”**：规则由已观察到的两条失败条目反推（`004:03` 脚注、`005:01` 限定语），而 35 条中仅 2 条 partial 经人工裁决，其余 33 条 supported 继承模型/subagent 标签、未逐条人工复核；在留出集 / 新批次上，该条款可能把支持性 caveat 误读为失效。合规做法：先离线核对条款文本与 strict/V2 既有规则的差异，smoke 阶段包含若干含普通限定语的 supported 条目作反例，再全量；不能把“本批 κ=1.0”当作规则有效性证明。

---

## §6 最小实验

### 6.1 0 API 阶段可执行清单（离线，全部可复算）

| # | 动作 | 产出 / 判据 |
|---|---|---|
| E1 | 从 `PROMPT_PROFILES` 渲染五档 system prompt，记录长度与 sha256（基线值见 §1.3）；diff baseline vs strict-a / V2 段落级差异 | 哈希表 + 缺失规则清单（对照 §2.3） |
| E2 | 逐条把 B reason 与 packet 的 claim/evidence/excerpt 配对：标注 reason 是否提及限定语/脚注/上下文；列出“纯句内复述”条目 | B reason 形态表；预期绝大多数为复述式 |
| E3 | 用 `p3c/labels_user.json` 复算四档判官 + subagent 的混淆矩阵、`p_o/p_e/κ/PABAK`，复现 0.0000 / 0.6392 / 1.0000 / 0.6535；independent 行仅作副本自比留档，不计独立证据 | 数值与 §3.2 逐项一致 |
| E4 | 两两一致率与分歧 id 清单（§3.3 六对 + B×subagent）；B×independent 35/35 标记为副本自比，不进稳定性结论 | 差异清单可逐条点开复核 |
| E5 | packet 完整性：A/B 字节同哈希、35 id 唯一、每条 excerpt 含证据句原文、split double=35/single=[]、manifest 哈希对账 | 全部通过 |
| E6 | 泄漏审计：列出 strict/V2 few-shot 中出现的 scored id（`005:01`、`004:03` 同时在示例与待判集），分“含/不含示例”两个 κ 口径备查 | 泄漏清单 |
| E7 | 确认 B raw 缺口：检索 `*B*raw*`、`*judge_B*jsonl*` 为空；登记不可恢复字段（response_content、profile、prompt_sha、usage_raw 明细、耗时、USD） | 缺口清单入档 |
| E8 | 离线桩测解析链：喂缺行/重复 id/非法标签/非 JSON 输出，断言浮出 unresolved，不吞 partial | 解析器行为记录（不联网） |

**0 API 硬边界**：可排除“代码默认值 / 解析吞标签 / 包被改 / 哈希不一致”，**不能**证明新脚注规则在模型侧可触发或不误杀——那必须真实跑一轮。

### 6.2 未来 API smoke 设计（获批后执行）

**条目构成（6 条起步）**：

| 角色 | claim_id | 预期标签 | 检验目的 |
|---|---|---|---|
| 脚注 partial | `report:aioir_004:03` | partial | 新规则能否抓到句后脚注 |
| 限定语 partial | `report:aioir_005:01` | partial | 不回退既有命中 |
| supported 反例 1 | `report:aioir_002:02` | supported | 1.13 dB over WeatherDiff on Raindrop-A，数字与对象完整，不误杀 |
| supported 反例 2 | `report:aioir_002:04` | supported | 表格时间定义类，不误判 caveat |
| supported 反例 3 | `report:aioir_004:08` | supported | PDF 抽取伪影（σ 串），不因乱码降 partial |
| 跨源对照 | contrast_pairs 第 1 对（`001:01` 配 wrong evidence） | unsupported | 实体层拒绝能力不回退；与 supported 反例不同 id，避免混淆 |

**Token 预估**（按 §5.1 实测单位成本）：

- report 侧 5 条：prompt ≈ 1,016 + 5×216.4 ≈ **2.10k**；completion baseline 档 ≈ 5×93.8 ≈ **0.47k**，要素式输出 ≈ 5×160 ≈ **0.80k**。
- contrast 侧 1 条：prompt ≈ **0.35k**，completion ≈ **0.06k**。
- 单轮 smoke 合计 ≈ **2.5–2.9k tokens**（prompt ≈2.45k，completion ≈0.5–0.9k）。
- 全量 35 条 + 35 对照：report ≈13–15.5k，contrast ≈14.2k，合计 ≈27–30k。

**成功判据**：

1. `004:03` 判 partial，`005:01` 保持 partial；
2. 3 条 supported 反例不被误杀；对照对判 unsupported；
3. 全量 35 条对 human：κ ≥ 0.6535（不低于现状），目标 1.0；无 unresolved；
4. 若全量出现新的 partial 翻转，逐条对照 excerpt 复核是真实失效还是误杀；
5. 记录 raw JSONL（`--raw-out`），补齐 profile / prompt_sha / response_content / usage 留痕。

**失败判据**：任一 supported 反例被降 partial；对照对判 supported；κ < 0.6535；或出现 unresolved。

---

## §7 决策矩阵（主表）

| 方案 | 机制改动 | 预期 κB | 预期 consensus（min 口径） | 误杀风险 | 独立性 | API 成本 | 是否需重跑 A | 建议 |
|---|---|---|---|---|---|---|---|---|
| **保持 B lenient**（现状 baseline 二次采样） | 无；保留 34/1 与 baseline prompt | 0.6535（实测） | `min(1.0, 0.6535)=0.6535`，候选；min 取弱侧是保守设计，0.6535 为保守下界 | 低（现状已偏松，漏脚注 1 条；本批相对 V2 无正确增量） | **中**：第二批次视角与 lenient 对照真实存在，但本批无正确增量，且不能以 independent 副本自证；互补对象是 subagent | 0（不重跑） | 否 | **本轮首选**；先完成 §6.1 离线复核，B 留诊断位 |
| **`b-strict-footnote`**（B 单加脚注/限定条款） | B prompt 增补脚注失效规则；不引入 V2 全要素流程 | 理想 1.0000（33/2）；保守参照 strict 0.6392（31/4） | 理想 `min(1.0,1.0)=1.0000`；保守 `min(1.0,0.6392)=0.6392` | 中：可能复现 strict 式 ablation 误杀 2 条 | 中低：仍非 V2 克隆，lenient 主体保留 | 一轮 35 条 ≈13–15.5k tokens；对照 ≈14.2k | 否（A 不动） | **有条件次选**：先 §6.2 smoke 过反例，再全量；警惕事后定制规则 |
| **改聚合**（mean / max / 双阈值 / B 降诊断） | 不改 B 标签，只改 consensus 公式或 gate 成员 | κB 不变 0.6535 | mean 0.8268；max 1.0000；双阈值另算；摘除 B 后 1.0000 | 不改变判官误杀，只改变暴露程度 | 改公式不损失标签，但损失弱侧保护的可信度 | 0 | 否 | **不采纳**：现轮看到结果后改公式属 goalpost；双阈值可列入下一轮预注册 |
| **加第三 judge C** | 新增独立判官；gate 扩为 min(κA,κB,κC) 或中位数（需改脚本并预注册） | κC 未知，需实测 | 现脚本不入 C；扩展后 `min(1.0,0.6535,κC)`，κC≥0.6535 时仍 0.6535 | 未知 | 高（新增独立视角） | 一轮 35 条 ≈13–15.5k + 对照 ≈14.2k | 否 | 中期路径；排在离线复核与 B smoke 之后，需扩样支持 |

---

## §8 给 MainAgent 的可验收摘要（≤12 行）

1. B 是 baseline prompt 同 packet、同 deepseek-flash、temperature=0 的第二次批次；输入逐字节相同（packet sha `09d361a3…1d0f86a`，50,534 B），服务端确定性本地不可判。
2. baseline prompt 1,329 字符，sha `665d5a9e…066047`；B 标签文件不存 profile/prompt_sha，档位由无后缀文件名推得。
3. B raw 响应未落盘：仅存解析后标签与 ≤120 字符 reason，完整输出与 usage 明细不可恢复。
4. B 34/1，对 human 33/2：`p_o=34/35=0.971429`，`p_e=1124/1225=0.917551`，**κB=0.6535**；唯一漏判 `004:03`。
5. `005:01` B 抓到（限定语在前一句）；`004:03` B 漏（更正脚注在句后）。已证 prompt 无脚注规则；可推缺失提高漏判概率；不可判定是否必然复现或排除采样抖动。
6. 四方比对：A baseline κ0.0、A strict 0.6392（误杀 `003:05/003:07`）、A V2 1.0、B 0.6535；V2×B 唯一分歧即 `004:03`，且 B 此条判错。
7. B 价值分层：本批相对 V2 无正确增量；价值在第二批次视角与 lenient 对照；`labels_independent.json` 是 B 副本（§3.6），不算独立来源；真实互补对象是 subagent；对照 35/35 拒绝。
8. 不建议把 B 改成 V2 克隆：consensus 将退化为单判官自证，第二批次视角与 lenient 对照消失。
9. 聚合维持冻结的 min=0.6535；mean/max/摘 B 都是事后放宽门禁，本轮不做；双阈值留待下一轮预注册。
10. 可选改动仅 `b-strict-footnote`：理想 33/2、κ=1.0，但属按结果定制规则，须 smoke 验证不误杀 3 条 supported 反例。
11. 0 API 先做 E1–E8 离线复核；获批后 6 条 smoke ≈2.5–2.9k tokens，全量 ≈27–30k，判据 κ≥0.6535、两条 partial 不回退、对照不回退。
12. 当前 gate=`MEASURED_CANDIDATE`（0.6535≥0.60），但 n=35、少数类 2 条，κ 余量仅 0.0535，仍不得脱离 SCREENING 口径作主指标。

---

## 附录 A：关键文件路径 + sha256 + 复算命令

### A.1 文件清单（`D:\ResearchOS\docs\evaluation\report-support-full\`）

| 文件 | 大小 (B) | sha256 |
|---|---:|---|
| `judge_A.json` | 50,534 | `09d361a3d26fa2f5e2bf059a6a324d7590cbfab93db2d0991be82e2951d0f86a` |
| `judge_B.json` | 50,534 | `09d361a3d26fa2f5e2bf059a6a324d7590cbfab93db2d0991be82e2951d0f86a` |
| `judge_A_labels.json`（A baseline） | 6,140 | `78f0a439193d59925129ea6a9a50052c952c8ee4afc4cd0aba3926ddecd02645` |
| `judge_B_labels.json` | 6,076 | `f38da379dad3033a9b8b12d4d413af8b804a0588b5d18d786c4ca92bd57c9c43` |
| `judge_A_labels.strict.json` | 7,394 | `f63a98b70c9adc1bd10c04047a4208f884743909cbfb68d74cb3d360570bd0f0` |
| `judge_A_labels.strict-v2.json` | 7,273 | `69d1d27c1da7a1f1f97f485ae8db43059d53f87c3c2f17fd179b0c6147444839` |
| `p3c/labels_user.json`（human 33/2） | 1,671 | `4112b825dc9af20d11d19faa6f1e81830650cd2e075d6df56089381c800ff629` |
| `labels_subagent.json`（唯一独立标注） | 7,498 | `714f37ea6d7d12017c2b774cd130694c47ac6c4f31a3985cc15dff92768fb598` |
| `p3c/labels_independent.json`（**B 副本**，见 §3.6） | 6,997 | `26488271a6b56d39d0f643c0ac914c727bd40e4cbf0d55332856d399fc92cb59` |
| `judge_split.json` | 1,131 | `64b4f6b426b595c7856a8dbe18af651edb736c526a19768adc5b52e40edc30b1` |
| `contrast_pairs.json` | 101,309 | `46883c85fd644cf45d03764090b699a564e4e1a051bcc706d7639000f284dec2` |
| `p3c/strict_v2_score/annotation_score.json`（当前生效口径） | — | κA=1.0、κB=0.6535、consensus=0.6535、gate=`MEASURED_CANDIDATE`、`human_calibration=true` |
| `p3c/user_score/annotation_score.json`（A baseline 旧口径） | — | κA=0.0、κB=0.6535、consensus=0.0、gate=`SCREENING_ONLY`、`human_calibration=false` |

> 注 1：`docs/evaluation/citation-support-full/` 下另有 P1 全量 921 条链路的 `judge_B.json`（3,119,535 B）与 `judge_B_labels.json`（29,130 B），属另一轮评估，**不在本报告范围**，勿与本目录 35 条 packet 混用。
>
> 注 2：体量与哈希口径（packet `judge_B.json`，HEAD `8a71fc2`）：磁盘 **50,534 bytes**（UTF-8 原始字节，含 **567** 个 `\r`）；LF 归一（`\r\n→\n`）后 **49,878 字符**，归一后 UTF-8 编码 **49,967 bytes**（非 ASCII 多字节增量 89）。`09d361a3…1d0f86a` 是**原始字节** sha256；`f7cb98b453c0e629f…` 是 **LF 归一文本**的 sha256 前缀。两者口径不同、各自有效，不存在“与当前树不符”。复算：`len(raw)`、`raw.decode().count('\r')`、`len(norm)`、`sha256(raw)`、`sha256(norm.encode('utf-8'))`。

### A.2 复算命令（只读、0 API，PowerShell + Python 3.13）

```powershell
Set-Location D:\ResearchOS
# 1) packet 同一性
(Get-FileHash docs\evaluation\report-support-full\judge_A.json -Algorithm SHA256).Hash
(Get-FileHash docs\evaluation\report-support-full\judge_B.json -Algorithm SHA256).Hash

# 2) prompt 长度与 sha（stub 掉未安装的 httpx，不发起任何网络请求）
python -c "import sys,types,hashlib; sys.modules['httpx']=types.ModuleType('httpx'); sys.path.insert(0,'scripts'); import run_citation_judge_api as m; [print(k,len(v),hashlib.sha256(v.encode('utf-8')).hexdigest()) for k,v in m.PROMPT_PROFILES.items()]"

# 3) κ / 混淆矩阵 / 两两一致率
python -c @"
import json,itertools
from collections import Counter
d=r'docs/evaluation/report-support-full/'
def L(f): return json.load(open(d+f,encoding='utf-8'))['labels']
J={'A-base':L('judge_A_labels.json'),'A-strict':L('judge_A_labels.strict.json'),
   'A-V2':L('judge_A_labels.strict-v2.json'),'B':L('judge_B_labels.json'),'H':L('p3c/labels_user.json')}
ids=list(J['H']); n=len(ids)
for name,X in J.items():
    if name=='H': continue
    po=sum(X[i]==J['H'][i] for i in ids)/n
    pe=sum(Counter(X.values())[c]*Counter(J['H'].values())[c] for c in set(X.values()))/n**2
    k=(po-pe)/(1-pe) if pe<1 else float('nan')
    print(name,'po=%.6f pe=%.6f kappa=%.6f'%(po,pe,k))
for x,y in itertools.combinations(J,2):
    diff=[i for i in ids if J[x][i]!=J[y][i]]
    print(x,'vs',y,'agree=%.4f'%(1-len(diff)/n),diff)
"@

# 4) raw 缺口检索（应无 B 的 jsonl）
Get-ChildItem docs\evaluation\report-support-full -Recurse -Filter *.jsonl | Select-Object Name

# 5) B 调用记账
python -c "import json; j=json.load(open(r'docs/evaluation/report-support-full/judge_B_labels.json',encoding='utf-8')); print(j['calls']); print('prompt=',sum(c['prompt_tokens'] for c in j['calls']),'completion=',sum(c['completion_tokens'] for c in j['calls']))"
```

### A.3 证据等级对照约定

- **已证事实**：本地文件字节 / 哈希 / 标签 / usage 计数 / 代码分支可直接复算。
- **由本地文件可推**：prompt 档位（文件名后缀映射）、分组大小（calls.n 反推）、prompt 文本哈希（按当前代码常量渲染）。
- **无法本地判定**：服务端确定性、请求时间线、完整响应正文、reason 是否被模型原样输出、USD 单价、新规则在未见过条目上的表现。

---

## 附录 B：本轮修订记录（2026-11-19 复核后）

| 编号 | 修订内容 | 涉及章节 |
|---|---|---|
| A1 | 核验 `labels_independent.json` 为 B 标签副本（35/35 label 相同、partial 集合同为 `{005:01}`、annotator 字段相同）；新增 §3.6 副本核验；删除其作为独立性/稳定性证据的全部用法，独立来源改为 `labels_subagent.json` | §0.8、§3.2、§3.3、§3.4、§3.6、§7、§8、A.1 |
| A2 | 出处改正：0.6535 / `MEASURED_CANDIDATE` / `human_calibration=true` 出自 `p3c/strict_v2_score/annotation_score.json`；`p3c/user_score/annotation_score.json` 是 A baseline 旧口径（consensus 0.0 / `SCREENING_ONLY` / false） | §0.3、A.1 |
| A3 | 体量口径改正：磁盘 50,534 bytes（567 个 `\r`）；49,878 为 LF 归一字符数（归一 UTF-8 49,967 bytes、多字节增量 89）；`f7cb98b453c0…` 是归一文本 sha 前缀，与原始字节 sha `09d361a3…` 口径不同、均有效，删除“与上游摘要不符”叙事 | A.1 注 2 |
| A4 | `004:03` 归因改为三级表述：已证 prompt 无脚注规则 / 可推缺失提高漏判概率 / 不可判定必然复现或排除抖动；删除“结构性缺陷为主、机理明确、非随机翻供”等过强因果 | §0.7、§2.2、§2.4、§3.4.5、§8.5 |
| A5 | 补全 subagent / independent 两行 `p_e=0.917551`（`p_o=0.971429`、κ=0.653465）；independent 行标注“B 副本” | §3.2 |
| B1 | §3.4 重写为分层价值：承认本批 B 相对 A V2 无正确增量；价值=第二批次视角 + lenient 对照 + 与 subagent 盲点互补；“要素比对形态 reason”降级为定性判读 | §3.4、§7、§8.7 |
| B2 | §4(a) 与 §7 写明：min 取弱判官是保守设计而非缺陷，0.6535 为保守下界，拒绝强侧单独抬过线 | §4(a)、§7 |
| B3 | smoke supported 反例 1 由 `001:01` 换为 `002:02`，避免与跨源对照对同 id | §6.2 |
