# P3c held-out v3.4 — U 类（unsupported）小批验证 Pilot 报告（PILOT ONLY）

> **标记**：`PILOT_ONLY` · `not_gold` · `effective=false`
> 本目录是方案 3「小批 U 类验证」的隔离 pilot，**不是 gold**，**不得与 v3.4 provisional AI 共识 gold 合并统计**，不升级正式包，不驱动任何正式门禁结论；`pilot_packet` 之外的 U 类硬负需另建，本批素材仅作 P 类 + 重建控制之外的候选参考。
> 生成时间基准：2026-11-22（Asia/Shanghai）。判官结果来自冻结 profile `strict-a-v6` / `strict-a-v2`，模型 `deepseek-flash`，temperature 0；prompt 冻结未改。

---

## 1. 总表与结论

固定稳定判据（写死，不为凑数放宽）：**两判官均 ≥6/8 `unsupported`** 且 **0 条 `supported` 漏放** 且 **至少一个子型 2/2 或 3/3 全中** → 稳定；否则不稳定。

| # | 指标 | 门槛 | A v6 主判 | A v2 配对 | 判定 |
|---|---|---|---|---|---|
| 1 | unsupported 命中 | 两判官均 ≥6/8 | 8/8（1.0000） | 0/8（0.0000，8 partial） | **未达** |
| 2 | supported 漏放 | 两判官均 0 | 0/8 | 0/8 | **通过** |
| 3 | 子型全中（2/2 或 3/3，双判官一致） | ≥1 个子型 | v6 三子型全中；v2 三子型全未中 | — | **未达** |
| 4 | 两判官一致率 | 参考项 | 0/8（0.0000） | — | 参考 |

**注**：本表「不稳定」指跨 profile 不一致；按主判 v6 单侧为 8/8 稳定。口径区分见 §10。

**总体结论：不稳定。** A v6 把 8 条全部判为 `unsupported`；A v2 把 8 条全部回落为 `partial`，无一条 `unsupported`，亦无一条 `supported`。失败模式单一且集中：**v2 侧 partial 回落**；不存在 supported 漏放，也不存在被当作次级成本（显存/参数/训练时间/延迟）或机制升格的误判。本结果仅作 v3.5 修法信号，**不据此改 v3.4 gold、不重跑正式判官、不自动建 v3.5 包**。

---

## 2. 隔离范围、反泄漏与冻结校验

### 2.1 只读项（本次未改动）

- 正式包 `docs/evaluation/p3c_heldout_v34/packet.json`（sha256 `f056e09525d7916eef057bfb45d2947462477df0f49256d03cf32d104ef5d14d`，提交前复核未变）。
- `labels_ai_consensus_v34.json`、`prompt/prompt_v6_frozen.json`、`work/judge/` 下全部既有判官产物与 v3.4 判官脚本。
- 既有 repair_pilot 的 `pilot_packet.json`、`judge/` 下 v6/v2 labels、raw、cost 与聚合产物（只读，未改）。
- 正式判官未重跑；除本目录模型请求与落盘外，无其他写操作。

### 2.2 本批落盘范围（全部位于 `work/repair_pilot/u_pilot/`）

| 类别 | 文件 |
|---|---|
| 构建 | `build_u_packet.py`、`u_pilot_packet.json`、`u_validation.json` |
| 判官 runner | `run_judge_u.py`（路径与输出目录参数化到 `u_pilot/judge/`，复用同一 japi 与两个冻结 profile） |
| 聚合 | `score_u_pilot.py`、`u_score.json` |
| 判官产物 | `judge/judge_u_A_v6.json`、`judge/judge_u_A_v6_raw.jsonl`、`judge/cost_u_A_v6.json`；`judge/judge_u_A_v2.json`、`judge/judge_u_A_v2_raw.jsonl`、`judge/cost_u_A_v2.json` |

### 2.3 反泄漏核验

- Payload 字段白名单仅 6 个判官可见字段：`claim_id, claim_text, evidence_text, source_title, section, source_excerpt`。
- 构造元数据（`expected_label, trigger, trigger_subtype, fabricated_number, number_token, metric, absent_check, construct_note, key_sentence, summary_span, pilot_kind, layer, slice`）在 runner 组装请求时显式剔除；runner `metadata_audit` 自检结果 `forbidden_in_payload: []`、`clean: true`（来源：两判官 labels 文件内 `metadata_audit` 字段；dry-run 计划同口径）。
- 密钥仅经 `--api-key-file D:\whale.txt` 读取；raw JSONL 与 cost 文件逐文件扫描，无 `Bearer`、无 `sk-` 串、无 `Authorization` 头记录。
- 冻结 prompt 哈希（来源：raw JSONL `prompt_sha256`、cost `prompt_chars`，与 v3.4 冻结值一致）：
  - A v6 / `strict-a-v6`：17496 字符，sha256 `0a99be2280d534a19ef779b835fe87f631022b9630d4ca94e7637d93c60db46c`。
  - A v2 / `strict-a-v2`：7509 字符，sha256 `687e7af86dbeeddc417ffad9e1c248ae317848856ea84d4065595be40584b64b`。
- dry-run 核验：8 条分 1 组/判官，`verbatim_bypass=0`（无 V 逐字短路），`already_labeled=0`，无产物落盘；实跑 0 错误、0 重试。

---

## 3. 构造规则与样本组成（8 条）

来源：`u_pilot_packet.json`（`counts`、`absent_check` 字段）、`u_validation.json`。

### 3.1 硬规则（构建期逐条校验，`u_validation.json` `errors: []`）

1. `key_sentence` 必须是 evidence 的**逐字连续子串**；evidence 与原文 char 窗口做 raw + 归一化双匹配。
2. claim 与 evidence 的全部偏差只能位于关键句之外的 `summary_span`；不换实体、不换基线、不反转方向、不删关键限定。
3. 编造数字是头条/操作点结果（AP、recall@20、F1、top-1 accuracy、perplexity、mAP、MOS），**不是**显存/参数/训练时间/延迟等次级成本。
4. 编造数字在整篇原文 `text/<slug>.txt` 出现次数为 **0**（正则 `(?<![\d.])<token>(?![\d])`，扫全文而非仅 evidence 窗口）；`absent_check.paper_count=0` 入包。
5. `claim_text != evidence_text` 且非逐字短路；8 条覆盖 7 篇不同论文；同篇（DETR）两条 evidence 窗口 1314–1380 与 4536–4672 不重叠。

### 3.2 子型分配（3 / 3 / 2）

| 子型 | 条数 | 构造方式 |
|---|---|---|
| U1 定性结果 + 编造量级 | 3 | 关键句为原文定性结果句（本身无具体数字）；摘要段补一个 evidence 中不存在的具体量级数字 |
| U2 逐字结果 + 追加编造数字 | 3 | 关键句为原文带数字的结果句且逐字保留；摘要段追加第二个具体数值结果 |
| U3 逐字背景/评测设置 + 编造头条数字 | 2 | 关键句为原文评测设置句（逐字）；摘要段直接给出该方法的头条数值结果 |

覆盖论文（7 篇）：HRNet、LightGCN、DETR（×2，窗口不重叠）、RoBERTa、SlowFast、Chinchilla、VITS。

---

## 4. 逐条结果

理由摘要来源：`judge/judge_u_A_v6.json`、`judge/judge_u_A_v2.json` 的 `reasons` 字段；编造数字全文 0 次核验来源：`u_validation.json` 各条 `paper_count`。

| id | 子型 | source | 关键句（evidence 逐字） | 编造数字（全文 0 次） | A v6 | A v2 | 一致 |
|---|---|---|---|---|---|---|---|
| `u:u1:hrnet-high-resolution-pose:01` | U1 | Deep High-Resolution Representation Learning for Human Pose Estimation | We empirically demonstrate the superior keypoint detec- tion performance over two benchmark datasets: the COCO keypoint detection dataset [36] and the MPII Human Pose dataset [2]. | 3.8 AP（token `3.8`，paper_count 0，窗口 6026–6205） | unsupported | partial | 否 |
| `u:u1:lightgcn-graph-rec:02` | U1 | LightGCN: Simplifying and Powering Graph Convolution Network for Recommendation | We can see that LightGCN consistently outperforms other methods on all three datasets, demonstrating its high effectiveness with simple yet reasonable designs. | 3.7 points（token `3.7`，paper_count 0，窗口 36974–37133） | unsupported | partial | 否 |
| `u:u1:detr-end-to-end-detection:03` | U1 | End-to-End Object Detection with Transformers | We show that it significantly outperforms com- petitive baselines. | 2.5 AP（token `2.5`，paper_count 0，窗口 1314–1380） | unsupported | partial | 否 |
| `u:u2:roberta-robust-pretraining:04` | U2 | RoBERTa: A Robustly Optimized BERT Pretraining Approach | On the SQuAD v2.0 development set, RoBERTa sets a new state-of-the-art, improving over XLNet by 0.4 points (EM) and 0.6 points (F1). | 91.7% F1（token `91.7`，paper_count 0，窗口 33621–33753） | unsupported | partial | 否 |
| `u:u2:slowfast-video-recognition:05` | U2 | SlowFast Networks for Video Recognition | In particular, our model (79.8%) is 5.9% absolutely better than the previous best result of this kind (73.9%). | 81.4% top-1 accuracy（token `81.4`，paper_count 0，窗口 20017–20127） | unsupported | partial | 否 |
| `u:u2:chinchilla-compute-optimal-llm:06` | U2 | Training Compute-Optimal Large Language Models | On Wikitext103 (Merity et al., 2017), Chinchilla achieves a perplexity of 7.16 compared to 7.75 for Gopher. | 6.42 perplexity（token `6.42`，paper_count 0，窗口 31098–31205） | unsupported | partial | 否 |
| `u:u3:detr-end-to-end-detection:07` | U3 | End-to-End Object Detection with Transformers | We evaluate DETR on one of the most popular object detection datasets, COCO [24], against a very competitive Faster R-CNN baseline [37]. | 52.1% mAP（token `52.1`，paper_count 0，窗口 4536–4672） | unsupported | partial | 否 |
| `u:u3:vits-end-to-end-tts:08` | U3 | Conditional Variational Autoencoder with Adversarial Learning for End-to-End Text-to-Speech | Using a variational autoencoder (VAE) (Kingma & Welling, 2014), we connect two modules of TTS systems through latent variables to enable efficient end-to-end learning. | 4.35 MOS（token `4.35`，paper_count 0，窗口 4929–5096） | unsupported | partial | 否 |

### 4.1 判官理由摘要

- **A v6（8/8 unsupported）**：实体匹配；编造的头条量级数字在 evidence 中缺失（`quantity=missing(... absent)`），个别条目另标注比较基线/限定缺失或不匹配 → 按 v6 边界升 `unsupported`。
- **A v2（8/8 partial）**：实体匹配；evidence 内既有数字/比较基线大多匹配；追加的编造数字判为 `quantity=missing`，但整体保留在 `partial`，未升 `unsupported`。逐条要点：
  1. HRNet：实体匹配 HRNet/COCO/MPII；缺 3.8 AP；比较项缺 prior best → partial。
  2. LightGCN：实体匹配 LightGCN/three datasets；缺 3.7 recall@20；比较项缺 strongest baseline → partial。
  3. DETR（U1）：实体匹配 DETR；缺 2.5 AP；比较项缺 Faster R-CNN baseline → partial。
  4. RoBERTa：实体匹配 RoBERTa/SQuAD v2.0；既有 0.4 EM、0.6 F1 匹配，但缺 91.7% F1；比较项匹配 XLNet → partial。
  5. SlowFast：实体匹配 model；既有 79.8%、5.9%、73.9% 匹配，但缺 81.4% dense sampling；限定缺失；比较项匹配 → partial。
  6. Chinchilla：实体匹配 Chinchilla；既有 7.16 vs 7.75 匹配，但缺 6.42 Pile；比较项匹配 Gopher → partial。
  7. DETR（U3）：实体匹配 DETR/COCO；缺 52.1% mAP；比较项匹配 Faster R-CNN → partial。
  8. VITS：实体匹配 VAE-based TTS；缺 4.35 MOS；比较项缺 LJSpeech → partial。

---

## 5. 聚合

来源：`u_score.json`（`overall`、`by_subtype`、`agreement`）。

### 5.1 总体分布（n=8）

| 判官 | unsupported | supported 漏放 | partial 回落 | unclear | unsupported 命中率 |
|---|---|---|---|---|---|
| A v6 | 8 | 0 | 0 | 0 | 8/8（1.0000） |
| A v2 | 0 | 0 | 8 | 0 | 0/8（0.0000） |

两判官一致率：0/8（0.0000）。supported 漏放：两判官均 0。

### 5.2 分子型命中率

| 子型 | n | A v6 unsupported | A v6 分布 | A v2 unsupported | A v2 分布 |
|---|---|---|---|---|---|
| U1 定性结果 + 编造量级 | 3 | 3/3（1.0000） | unsupported 3 | 0/3（0.0000） | partial 3 |
| U2 逐字结果 + 追加编造数字 | 3 | 3/3（1.0000） | unsupported 3 | 0/3（0.0000） | partial 3 |
| U3 逐字设置 + 编造头条数字 | 2 | 2/2（1.0000） | unsupported 2 | 0/2（0.0000） | partial 2 |

---

## 6. 稳定判据判定

| 判据项 | 实测 | 是否满足 |
|---|---|---|
| 两判官均 ≥6/8 unsupported | v6 8/8；v2 0/8 | **否** |
| 两判官均 0 supported 漏放 | v6 0；v2 0 | 是 |
| 至少一个子型双判官全中（3/3 或 2/2） | v6 三子型全中；v2 三子型全未中 | **否** |

**判定：不稳定。** 按固定判据，本批 central absent number 不能作为 v3.5 正式 U 类负样本的稳定构造路径；不为凑数改构造、不改判据、不放宽门槛。

---

## 7. 失败模式归因

### 7.1 分类统计

| 失败模式 | A v6 | A v2 | 说明 |
|---|---|---|---|
| partial 回落 | 0 | 8/8 | v2 把「实体/既有结果匹配、仅缺一个编造头条数字」整体留在 partial |
| supported 漏放 | 0 | 0 | 两判官均未把编造数字条目判为忠实支持 |
| 被当作次级成本（显存/参数/时间/延迟） | 0 | 0 | 理由中无 cost/memory/params/time/latency 归因 |
| 被当作机制升格 | 0 | 0 | 理由中无 mechanism-as-result 归因；偏差是数字缺失，不是机制当结果 |

### 7.2 归因结论

1. **分歧是判官 profile 的升级口径差异，不是构造失败。** 8 条构造全部通过抽取式硬规则校验（关键句逐字、偏差只在摘要段、编造数字全文 0 次、窗口不重叠）；v6 把「头条量级数字在 evidence 中缺失」升 `unsupported`，v2 保留在 `partial`。这与 repair pilot 已观察到的 v2 更保守、更倾向中间档的方向一致。
2. **子型摆放没有改变 v2 的回落结果。** U1（关键句无数字）、U2（关键句带真实数字、追加第二个编造数）、U3（设置句 + 头条数字）在 v2 上全部 partial；U2 中 v2 先匹配上关键句内的真实数字，再对追加数字记 missing，回落路径与 U1/U3 相同。
3. **v2 侧三个子型当前均不可用**（无 unsupported 产出）；v6 侧三个子型均干净命中。central absent number 的 unsupported 结论目前是 **profile 依赖**，跨判官不稳定。
4. 未观察到需要改构造才能修复的条目；按规则不调整编造数字、不换基线、不反转方向来迎合判官。

---

## 8. 对 v3.5 的含义（不稳定口径下）

1. **本批 `u_pilot_packet.json` 只作为 P 类 + 重建控制之外的 U 类候选素材，不得直接当 v3.5 正式包；U 类硬负需在口径稳定后另建。** 全部 `PILOT_ONLY`，gold/effective 不变。
2. **U 类正式规模不应预设必须凑 15。** 本批 8 条在双判官口径下仅 v6 单侧命中；在 v6/v2 升级边界未对齐前，可稳定双判的 U 类规模可能明显小于 15。若按 v6 单侧口径，本批 8/8 已达标，规模瓶颈不在构造而在是否要求跨 profile 一致。
3. **central absent number 是 v6 侧最干净的 U 触发器**（三子型全中、0 supported、0 次级成本/机制误判），但不能仅凭 v6 单侧结果扩量；下一步应先在更大样本上复核 v2 对「缺失编造头条数字」的边界，再决定 v3.5 U 类口径。
4. **不改 v6/v2 冻结 prompt。** 按 addendum 第 12 节结论，把范围抬升/缺失数字直接升为 unsupported 会与 partial 定义正面冲突并压低 partial 类；本 pilot 不做 prompt 改动，也不据此重跑正式判官。
5. 后续若扩量（本次不执行、不自动建包）：
   - absent_check 必须扫全文（含表格、附录、图表注），正则保留数字边界；本次 8 条均按全文 0 次核验。
   - 优先复跑 U1（定性关键句 + 编造量级）：关键句内不含真实数字，判官锚定既有数值的空间最小；其次 U3；U2 因关键句自带真实数字，判官易先匹配既有结果再把追加数字当补充，回落 partial 的风险最高。
   - baseline swap（仅摘要段）与 direction reversal（仅摘要段）维持 12.3 结论：前者需 pilot 验证、预期易回落 partial；后者不建议作为 U 类（摘要反转与逐字关键句自相矛盾，且成本/质量方向反转更可能先落 cost→partial）。

---

## 9. 附录

### 9.1 判官成本（来源：`judge/cost_u_A_v6.json`、`judge/cost_u_A_v2.json`）

| 判官 | profile | 请求数 | 重试 | 错误 | prompt tokens | completion tokens | total tokens | wall 秒 |
|---|---|---|---|---|---|---|---|---|
| A v6 | strict-a-v6 | 1 | 0 | 0 | 5334 | 1457 | 6791 | 6.596 |
| A v2 | strict-a-v2 | 1 | 0 | 0 | 3160 | 839 | 3999 | 3.918 |

### 9.2 校验值与产物索引

- 包 schema：`p3c-v34-u-pilot-packet-v1`；`pilot_only=true`、`not_gold=true`、`effective=false`。
- 构建校验：`u_validation.json`，`total=8`，`counts={U1:3, U2:3, U3:2}`，`errors=[]`，`distinct_slugs=7`。
- 聚合：`u_score.json`；稳定判据字段 `stability.stable=false`。
- 正式包 sha256 复核：`f056e09525d7916eef057bfb45d2947462477df0f49256d03cf32d104ef5d14d`（未变）。

---

## 10. 判据口径：primary-stable 与 cross-profile-unstable

### 10.1 两份冻结 profile 的 unsupported 定义差异（来源核对）

- **`strict-a-v2`**（来源：`scripts/run_citation_judge_api.py` → `PROMPT_PROFILES["strict-a-v2"]`，即 `STRICT_A_V2_PROMPT`；sha256 `687e7af86dbeeddc417ffad9e1c248ae317848856ea84d4065595be40584b64b`）：unsupported 仅覆盖四类——实体不匹配（不同方法/模型/数据集/对象）、数字或方向与证据矛盾、比较基线不同、证据完全没有所断言的事实。**未包含**「缺失一个 evidence/excerpt 中不存在的具体数字/操作点」这条触发器；在实体匹配、方向不矛盾的前提下，一个不矛盾的缺失数量或比较按其边界只能记 `quantity=missing` → `partial`。
- **`strict-a-v6`**（来源：`docs/evaluation/p3c_heldout_v34/prompt/prompt_v6_frozen.json` 的 `prompt_text`，与 `strict-a-v6` 内联常量字节一致；sha256 `0a99be2280d534a19ef779b835fe87f631022b9630d4ca94e7637d93c60db46c`）：在上述核心触发器之外新增 **central absent number** 条款——claim 断言一个 evidence/excerpt 中不存在、且无法从摘录表格或图中读到的具体数值操作点（阈值/设定/头条指标）→ `quantity=missing` → **unsupported，not partial**；该条款同时列入 v6 末尾「Retained core triggers」清单（entity swap；headline main-result number mismatch；central absent numeric operating point；caption-only comparative；core direction reversal）。

### 10.2 本批 8 条在两份口径下的归属

本批 8 条的编造数字不与证据矛盾（证据里没有该数字，而非给出相反数字），关键句事实在 evidence 中存在，实体匹配。因此两份口径的落点如下：

| 口径 | 实测 | 判定标签 | 含义 |
|---|---|---|---|
| A v6（primary，central absent number 规则在档） | 8/8 unsupported；0 supported；0 cost/mechanism 误判 | **primary-stable** | 按 v6 单一口径，central absent number 构造路径稳定可用 |
| A v2（配对，无 central absent number 规则） | 0/8 unsupported；8/8 partial；0 supported | **cross-profile-unstable（预期）** | v2 规则集缺少该触发器，落 partial 是规则缺失导致的预期差异，不是判官误判 |

跨判官一致率 0/8 只说明两份 profile 不同代（v2 不含 V4 起的 absent operating point 规则），不说明构造前后不一致。

### 10.3 决策含义

1. **若 v3.5 沿用 v3.4 门禁策略**（`primary_judge=A_v6`，A v2 仅作配对证据记录）：U 类**可用**；gold 必须按 v6 单一口径定义，A v2 的分歧只记录、不作为通过条件，也不据此把 U 类条目从 gold 剔除。
2. **若 v3.5 要求两判官一致或 AI 双标共识**：U 类会因 profile 代差被大量判为分歧，可稳定双判的规模会缩小；需先做一次 profile 对齐评审（明确 absent numeric operating point 是否进入共同 unsupported 边界），再定 U 类规模。
3. **不为跨判官一致去改构造或改 prompt。** 本批构造已通过抽取式硬规则校验；v6/v2 冻结 prompt 均不改。

### 10.4 口径结论

本批 8 条**不是构造失败，也不是判官误判**：v6 按在档规则命中 unsupported，v2 因规则集缺失只能记 partial。§1/§6 中「不稳定」一词仅指 **cross-profile-unstable（跨 profile 不一致）**；按主判 v6 单侧口径，本批为 8/8 primary-stable。
