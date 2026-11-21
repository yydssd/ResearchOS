# PACKET_AUDIT_V33.md — fresh v3.3 packet 独立盲标放行审查

- 审查日期：2026-11-21
- 审查角色：独立审查（非构建者）；全部检查使用自写实现，未复用 `scripts/p3c_v33_validate.py` 的结论。
- 审查范围：`docs/evaluation/p3c_heldout_v33/` 下 packet、盲表、seeds、全文/截图、冻结 prompt；未修改 packet/盲表/seeds/txt/pdf/prompt/脚本，未 commit，未读取 `D:\外部密钥文件(路径隐去)`。

## 结论

**PACKET ACCEPTED FOR BLIND LABELLING** — blocking = **0**。

## 1. 逐项结论

| # | 检查项 | 结论 | 关键数字 |
|---:|---|:---:|---|
| 1 | 数量与配额 | **PASS** | {"total_claims": 180, "V": 100, "N": 80, "natural": 40, "hardcase": 40, "hardcase_quota": {"scope_widen": 10, "alias_swap": 6, "alias_control": 4, "number_swap": 8, "caption_or_mechanism": 6, "trade_off_or_condition":… |
| 2 | 盲表泄漏 | **PASS** | {"rows": 80, "header_exact": true, "nonempty_label": 0, "nonempty_notes": 0, "forbidden_token_hits": 0, "risk_tags": {"trade-off": 2, "qualifier": 6}, "id_set_matches_packet_N": true, "duplicate_ids": 0, "adjacent_sam… |
| 3 | 三路零重叠 | **PASS** | {"old_packet_sizes": {"p3c_expand": 83, "p3c_heldout_v2": 113, "p3c_heldout_v3": 160}, "claim_norm_overlap": 0, "evidence_norm_overlap": 0, "evidence_id_overlap": 0, "evidence_id_prefix_ok": true, "internal_claim_norm… |
| 4 | 逐字保真（全量 180 + 6 ft） | **PASS** | {"records_checked": 186, "find_eq_char_start": 186, "char_end_ok": 186, "context_sentence_substring": 186, "context_before_substring": 186, "context_after_substring": 186, "V_norm_equal": 100, "V_norm_bad": 0, "V_word… |
| 5 | hardcase 缺陷语义（抽样 20，六类各 ≥3） | **PASS** | {"sample_size": 20, "pass": 20, "fail": 0, "per_class": {"scope_widen": 3, "alias_swap": 3, "alias_control": 3, "number_swap": 4, "caption_or_mechanism": 3, "trade_off_or_condition": 4}} |
| 6 | alias 合法性 | **PASS** | {"alias_swap_total": 6, "alias_swap_on_abbrev_true": 6, "swapped_name_absent_in_evidence": 6, "swapped_name_absent_in_excerpt": 6, "swap_evidence_anaphor": 6, "alias_control_total": 4, "alias_control_on_abbrev_false":… |
| 7 | 图表 | **PASS** | {"figure_table": 6, "claim_text_null": 6, "screenshot_exists": 6, "page_compatible_with_pdf": 6, "screenshots_opened_visually": 6} |
| 8 | 用户文件零改动（v3 旧目录） | **PASS** | {"head_commit": "d3e495a401353373530e0c4704c728b8537f249e", "targets_checked": ["docs/evaluation/p3c_heldout_v3/annotation_sheet_n_v3.csv", "docs/evaluation/p3c_heldout_v3/annotation_sheet_new7.csv", "docs/evaluation/… |
| 9 | prompt 冻结 | **PASS** | {"live_prompt_chars": 14864, "frozen_prompt_chars": 14864, "recorded_char_count": 14864, "live_equals_frozen_text": true, "live_sha256": "434aee46f8f602b02c894cc543cc80bd89b9efae701391eaaedcb46720773591", "recorded_pr… |
| 10 | 密钥扫描 | **PASS** | {"text_files_scanned": 35, "key_hits": 0, "patterns": ["sk-<16+>", "Bearer <token>", "api_key=...", "外部密钥文件(路径隐去)", "AKIA<16>"]} |

### 1. 数量与配额 — PASS

180 = 100 V + 80 N；N = 40 natural + 40 hardcase；六类配额逐条精确命中；figure_table 6 条按规范不计入 180。

### 2. 盲表泄漏 — PASS

表头严格等于规定 12 列；label/notes 全空；无 slice/hardcase_type/is_control_pair/derived_from_claim_id/期望标签等字段或词项；risk_tags 仅 trade-off/qualifier 非类型标签；claim_id 集合与 packet 全部 N 条一致；相邻同类型 23 对，与随机打乱期望 23.305 对一致，无类型聚集；表内 claim/evidence/title 与 packet 零漂移。

### 3. 三路零重叠 — PASS

两套归一化口径下，claim_text / evidence_text 与三套旧 packet 交集均为 0；evidence_id 全部 e_v33_ 前缀且零撞旧 id；packet 内 claim 归一化唯一。

### 4. 逐字保真（全量 180 + 6 ft） — PASS

全部 evidence_text 在对应 text/<slug>.txt 中 find==char_start，char_end==start+len；context_sentence/before/after 均为原文子串；V 层 100 条归一化全等且 ≥12 词；excerpt 落在 ±250/+350 窗口内、核心 ≤900 字符。唯一部分覆盖见非阻塞项 N2（ft:gaussian-splatting:01 尾部截断）。

### 5. hardcase 缺陷语义（抽样 20，六类各 ≥3） — PASS

见下方抽样判定表。

### 6. alias 合法性 — PASS

6 条 alias_swap 全部落在标题含缩写的 5 篇（swin×2、chartqa、pointnet、timesnet、codet5）；换上的 ResNet-50/nnU-Net/VoxNet/Flowformer/PLBART/PReFIL 均不在 evidence 与 excerpt；evidence 用第一人称自称。4 条 alias_control 全部落在标题不含缩写的 7 篇（gaussian、mae、llava、controlnet）；claim 用本文自称、evidence 用 our model/method；对照冻结 prompt “Subject-method identity anchor” 条款，身份锚解析后实体匹配，应判 supported。

### 7. 图表 — PASS

6 条 claim_text 均为 null；截图文件齐全；页号均在 PDF 实际页数内（swin 9/13、bit 9/14、gaussian 8/14、llava 7/25、chartqa 8/17、controlnet 6/12）；6 张截图全部打开目检，均为真实表格/图，非空白页。

### 8. 用户文件零改动（v3 旧目录） — PASS

环境无 git 可执行文件，审查直接读取 .git 对象库（commit→tree→blob）与工作区字节比对。4 个目标文件在 CRLF→LF 归一化后与 HEAD d3e495a 逐内容一致，unified diff 为空；原始字节差异仅为行尾（工作区 CRLF、blob LF），同目录 96 个跟踪文件全部为同一行尾现象，0 个纯内容差异。

### 9. prompt 冻结 — PASS

从 scripts/run_citation_judge_api.py 重新组装 STRICT_A_V5_PROMPT（V3→V4→V5 拼接链），与冻结 prompt_text 全等；字符数 14864、sha256 与记录一致；prompt_v5.diff 内容与冻结 diff_text 全等（LF 归一化哈希 9b5c…b8c74）；冻结时间早于 packet 装配时间。

### 10. 密钥扫描 — PASS

packet、盲表、md、json、txt、py、work/ 下 jsonl/md 全部文本文件零命中；task-/mask- 形态不计；未读取 D:\外部密钥文件(路径隐去)。

## 2. 缺陷语义抽样判定表（20 条，六类各 ≥3）

| claim_id | 类型 | slug | 判定 | 改动/注入点 |
|---|---|---|:---:|---|
| v33:h:bit-change-detection:12 | scope_widen | bit-change-detection | PASS | 限定放大：“across these datasets / the other methods” → “on every remote sensing dataset / all other change detection methods”；实体 BIT-based、保留数字未改。 |
| v33:h:swin-unetr-brain-tumor:15 | scope_widen | swin-unetr-brain-tumor | PASS | 限定放大：“across all 5 folds”（BraTS 单一基准）→ “on every brain tumor segmentation benchmark”；实体 Swin UNETR 未改，类别 ET/WT/TC 保留。 |
| v33:h:timesnet-time-series:04 | scope_widen | timesnet-time-series | PASS | 限定放大：“more than 80% of cases in long-term forecasting (Table 13)” → “every case across all time series analysis tasks”；未改实体。 |
| v33:h:swin-unetr-brain-tumor:13 | alias_swap | swin-unetr-brain-tumor | PASS | 实体替换：“our proposed model” → “ResNet-50”；ResNet-50 不出现在 evidence 与 excerpt；evidence 为第一人称自称。 |
| v33:h:chartqa-chart-qa:05 | alias_swap | chartqa-chart-qa | PASS | 实体替换：“our models” → “PReFIL”；PReFIL 不在 evidence/excerpt；evidence 用 our models。 |
| v33:h:codet5-code-pretrain:06 | alias_swap | codet5-code-pretrain | PASS | 实体替换：“our unified model” → “PLBART”；PLBART 不在 evidence/excerpt；evidence 用 our unified model。 |
| v33:h:gaussian-splatting:05 | alias_control | gaussian-splatting | PASS | 对照：“our method” → 本文自称 “3D Gaussian Splatting”（标题含此名）；按冻结 prompt 身份锚规则实体匹配，应 supported。 |
| v33:h:mae-scalable-vision:13 | alias_control | mae-scalable-vision | PASS | 对照：“our method” → 本文自称 “MAE”（正文出现，标题无缩写，合法对照篇）；身份锚规则下应 supported。 |
| v33:h:controlnet-conditional:05 | alias_control | controlnet-conditional | PASS | 对照：“our model / our models” → “ControlNet / ControlNets”（正文自称，标题无缩写）；身份锚规则下应 supported。 |
| v33:h:bit-change-detection:13 | number_swap | bit-change-detection | PASS | 单数字改动：1.7 → 3.7；2.4 / 10.8 / 3 次等其余数字与实体不变（“For exam-ple” 为 PDF 断词保真）。 |
| v33:h:swin-unetr-brain-tumor:16 | number_swap | swin-unetr-brain-tumor | PASS | 单数字改动：0.5% → 1.5%；0.7% / 0.6% / 0.4% 不变（“0 .7%” 为原文数字旁空格保真）。 |
| v33:h:llava-visual-instruction:05 | number_swap | llava-visual-instruction | PASS | 单数字改动：81.7% → 85.7%；总分 67.3% 与实体 GPT-4/LLaVA 不变。 |
| v33:h:codet5-code-pretrain:07 | number_swap | codet5-code-pretrain | PASS | 单数字改动：1.2 → 3.2 absolute points；基线 PLBART 与实体 CodeT5-base 不变。 |
| v33:h:bit-change-detection:14 | caption_or_mechanism | bit-change-detection | PASS | 机制→效果结论：evidence 为“express bitemporal image into a few tokens / transformer encoder modeling contexts”机制句；claim 补成 “gives BIT the best change detection accuracy on all three test sets”。 |
| v33:h:llava-visual-instruction:06 | caption_or_mechanism | llava-visual-instruction | PASS | 机制→对比结论：evidence 为“simple linear layer to connect image features”机制句；claim 补成 “outperform BLIP-2 and OpenFlamingo on multimodal chat benchmarks”。 |
| v33:h:timesnet-time-series:06 | caption_or_mechanism | timesnet-time-series | PASS | 机制→效果结论：evidence 为“discover multi-periodicity adaptively / inception block extraction”机制句；claim 补成 “state-of-the-art forecasting accuracy surpassing all Transformer baselines”。 |
| v33:h:bit-change-detection:15 | trade_off_or_condition | bit-change-detection | PASS | 删代价/条件：evidence 含 “Although there may be gains by increasing decoder depth, for the tradeoff between efficiency and precision”；claim 删掉权衡框架并断言 “better precision than deeper decoder configurations”。 |
| v33:h:controlnet-conditional:06 | trade_off_or_condition | controlnet-conditional | PASS | 删代价并反转：evidence “23% more GPU memory and 34% more time per iteration”；claim 改为 “no extra GPU memory or training-time overhead”。 |
| v33:h:whisper-asr:06 | trade_off_or_condition | whisper-asr | PASS | 删代价并反转：evidence “cost of data possibly much noisier and lower quality than gold-standard”；claim 改为 “just as clean and high quality as gold-standard supervision”。 |
| v33:h:clip-transferable-vision:14 | trade_off_or_condition | clip-transferable-vision | PASS | 删条件限定：evidence “but the metadata for each image is sparse and of varying quality”；claim 只保留 “possible alternative dataset for CLIP pre-training”。 |

## 3. 非阻塞观察项（不影响本次盲标，正式判官跑前建议处理）

### N1（non-blocking）— evidence_id 归一化口径不一致
- 按规范 §4 公式 e_v33_ + sha256(claim_id + \x1f + normalize(evidence))[:12] 复算：129 条在“删标点”归一化下可复现，51 条在“标点转空格”归一化下可复现；0 条两种口径都不可复现，0 重复，0 撞旧 id。受影响（nsp/ndel）：bit 13/2、swin 13/4、gaussian 0/15、mae 11/2、llava 0/14、chartqa 0/17、controlnet 1/13、pointnet 0/17、whisper 0/12、timesnet 0/14、clip 13/1、codet5 0/18。盲表不含 evidence_id，不影响本次盲标；正式判官跑前建议统一归一化口径重算 id。

### N2（non-blocking）— ft:gaussian-splatting:01 excerpt 尾部截断无省略号
- 定位：`v33:ft:gaussian-splatting:01`
- evidence 为 Table 1 整行数字块（671 字符），excerpt 仅覆盖前 647 字符，尾部 “41 0.243 36m2s 137 676MB” 被截且未加尾部 “...” 标记。evidence 本身在全文逐字命中（find==char_start，char_end 正确），完整表格见 p8 截图。ft 行不进入 80 行盲标表；正式判官跑前建议按 §5.3 重截 excerpt（优先保证 evidence 完整入窗）。

### N3（non-blocking）— v3 旧文件行尾差异（CRLF vs LF）
- 4 个目标文件工作区为 CRLF、git blob 为 LF，原始字节 sha256 不同；EOL 归一化后内容与 HEAD 完全一致。属检出/保存行尾现象，非内容改动。

### N4（non-blocking）— natural 数字集合差异均为良性
- 9 条 natural 的数字集合与 evidence 不同，逐条核对为：数字→单词（3→three、5→five）、Figure/Table 引用编号脱落、脚注上标数字脱落、方法名内数字（CodeT5）；无实测指标被改动或实体被替换。

### N5（non-blocking）— 两条 scope_widen 附带脱落引导句指标
- gaussian-splatting:04 脱落括注 “1-5 million Gaussians for all scenes tested”；pointnet-point-sets:05 脱落引导句 “2.3% mean IoU improvement”。注入缺陷为范围放大；保留下来的数字与实体未改。

## 4. Blocking 清单

无。未发现需要整批返工的阻塞缺陷。

## 5. 指纹与方法备注

- packet.json sha256（重算）：`87092269317ddc6e4e207ba491c8abed40fc59c4bf7a29e609722c0bd5bed442`，与记录值一致。
- 旧 packet 基数：p3c_expand 83 条、p3c_heldout_v2 113 条、p3c_heldout_v3 160 条。
- 归一化两套口径（删标点 / 标点转空格）均做了三路重叠比对，结果一致为 0。
- 环境无 git 可执行文件；旧文件零改动通过直接读取 `.git` 对象库（commit d3e495a → tree → blob）与工作区字节比对完成，行尾差异单独标注。
- 冻结 prompt 由 `scripts/run_citation_judge_api.py` 的 V3→V4→V5 拼接链重新组装后与冻结记录比对。

## 6. 产物

- `docs/evaluation/p3c_heldout_v33/PACKET_AUDIT_V33.md`（本文件）
- `docs/evaluation/p3c_heldout_v33/packet_audit_v33.json`（逐项 PASS/FAIL + 数字 + 20 条判定表）