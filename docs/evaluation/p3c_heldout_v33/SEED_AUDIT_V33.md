# SEED_AUDIT_V33.md — fresh v3.3 种子清单独立审查报告

- 审查对象：`docs/evaluation/p3c_heldout_v33/seeds_v33.json`（12 seeds / 221 sentences）及其 `text/`、`pdfs/`、`SEEDS_V33.md`、`seed_selfcheck.py`。
- 审查角色：独立审查，**未修改** seeds/json/text/pdf，未写 claim，未 commit。
- 审查方法一句话：在本地对 PDF 指纹、句库偏移与标题形态做全量程序化校验，再逐篇抓取 arXiv 摘要页核对标题/作者/许可/出处，结合旧 packet 标题、方法名、arXiv ID 与作者姓氏子串扫描判定零复用，结果句逐句人工通读判读可引用性。
- 审查日期：2026-11-21。审查脚本与中间结果位于审查 agent 工作区，未写入交付目录。

---

## 0. 输入指纹概览

| 项 | 记录值 | 复核结果 |
|---|---|---|
| seeds 数量 | 12 | 一致 |
| 句库总量 | 221（selfcheck 输出口径） | 全量 221 条记录，五桶计数一致 |
| `seeds_v33.json` sha256 | `81a486ab8378b43dcae9ff69ea94300c811b8aebea6632e6977b1ccf38c3c0e1`（SEEDS_V33.md §7） | 本地重算一致 |
| 旧 packet | `p3c_expand/packet.json`（dev-83）、`p3c_heldout_v2/packet.json`、`p3c_heldout_v3/packet.json`（v3.2） | 三份均存在，共提取去重后旧标题 **21** 条、旧方法名 **13** 个（另加 MIRNet/MIRNetv2 扩展项） |

---

## 1. 逐项结论

### 1.1 零复用 — **PASS**

比对口径：标题规范化（lowercase → 去非字母数字）全等 + 双向子串；方法缩写规范化全等；arXiv ID 子串扫描；作者姓氏子串扫描；另按"同论文异版本（arXiv v1/v3、会议版）"思路核对标题 + 方法名 + 作者线。

- 12 篇标题与 21 条旧标题：规范化全等命中 **0**，双向子串命中 **0**（逐篇 `title_exact_hit=False`, `title_substr_hit=[]`）。
- 12 个方法缩写与旧方法名集合：命中 **0**。
- 12 个 arXiv ID（`2103.00208`、`2201.01266`、`2308.04079`、`2111.06377`、`2304.08485`、`2203.10244`、`2302.05543`、`1612.00593`、`2212.04356`、`2210.02186`、`2103.00020`、`2109.00859`）在三份旧 packet 原始 JSON 文本中出现 **0** 次。
- 作者姓氏扫描：新论文区分性作者姓氏（Hatamizadeh、Kerbl、Radford、Qi Charles、Masry、Zhang Lvmin、Wu Haixu、Wang Yue、Liu Haotian、Chen Hao、He Kaiming 等）在旧 packet 中均无命中。扫描中出现的子串命中经上下文逐条复核，**均为误命中**：
  - `BIT` → 命中 `exhibit` 等词内子串；
  - `MAE` → 旧论文中的 **mean absolute error** 指标缩写，非 Masked Autoencoders；
  - `ControlNet` → 旧论文方法 **IRControlNet**（复原方向），与新论文 ControlNet（Zhang et al., 2302.05543）是不同论文；
  - `CLIP` → 旧论文引用中的 **CLIP-IQA / DA-CLIP**，非 CLIP（Radford et al., 2103.00020）本体。
- 跨种子备注：ChartQA 与 CodeT5 有共同合作者 Shafiq Joty，两篇为不同论文，不构成复用。
- 局限：旧 packet 记录不含作者字段与 arXiv ID 字段，作者线只能基于 packet 原始文本姓氏扫描 + arXiv 元数据核对；标题/方法/ID 三路均零命中，未发现同论文异版本痕迹。

### 1.2 题材去重 — **PASS**

- 旧 21 条标题全部落在去雾 / 通用复原 / 天气退化 / 水下 / ISP / 低光 / 单图复原组（Restormer、Uformer、PromptIR、Retinexformer、DiffBIR、SwinIR、MAXIM、MPRNet、HINet、DGUNet、FFA-Net、CycleISP、TransWeather、UniUIR、SASFormer、AnyIR 等）。
- 12 篇新种子逐篇判读：**无一篇**属于去雾/通用复原/去雨/去噪/超分/低光组；任务形态均不是"对退化自然图像做像素修复"。未发现"换论文名、任务形态照旧"的情况（详见 §3 归类表）。

### 1.3 领域分散 — **PASS**

- 12 篇按**任务形态**归为 12 个不同方向（§3 表），满足"至少 8 个不同研究方向"。
- 相邻（易被误判为同形态）的配对已标出，判定为不同形态：
  - LLaVA（多模态指令微调 / 图文对话模型）↔ ChartQA（图表问答 benchmark）：模型训练 vs 评测基准；
  - MAE（掩码自监督图像建模）↔ CLIP（图文对比表征学习）：自监督信号不同；
  - Swin UNETR（医学 MRI 体素分割）↔ PointNet（点云几何分类/分割）：模态与几何表示不同；
  - MAE（视觉掩码预训练）↔ CodeT5（代码编解码器预训练）：模态与目标不同。

### 1.4 OA 合规 — **PASS**（附元数据备注，见非阻塞项 N2）

逐篇核对结果（arXiv 摘要页 HTTP 状态 / 标题一致 / 许可徽章 / 本地 PDF 指纹 / PDF 首页标题）：

| slug | source_url | 摘要页 | 标题一致 | arXiv 权利徽章 | 记录 license | 徽章核对 | PDF 页数(记录/实际) | 首页标题比对 |
|---|---|:---:|:---:|---|---|:---:|:---:|:---:|
| bit-change-detection | arxiv.org/abs/2103.00208 | 200 | ✅ | nonexclusive-distrib 1.0 | arXiv non-exclusive（无 CC 徽章） | ✅ | 14 / 14 | ✅ |
| swin-unetr-brain-tumor | arxiv.org/abs/2201.01266 | 200 | ✅ | CC BY-NC-ND 4.0 | CC BY-NC-ND 4.0 | ✅ | 13 / 13 | ✅ |
| gaussian-splatting | arxiv.org/abs/2308.04079 | 200 | ✅ | CC BY 4.0 | CC BY 4.0 | ✅ | 14 / 14 | ✅ |
| mae-scalable-vision | arxiv.org/abs/2111.06377 | 200 | ✅ | CC BY 4.0 | CC BY 4.0 | ✅ | 14 / 14 | ✅ |
| llava-visual-instruction | arxiv.org/abs/2304.08485 | 200 | ✅ | CC BY 4.0 | CC BY 4.0 | ✅ | 25 / 25 | ✅ |
| chartqa-chart-qa | arxiv.org/abs/2203.10244 | 200 | ✅ | CC BY 4.0 | CC BY 4.0 | ✅ | 17 / 17 | ✅ |
| controlnet-conditional | arxiv.org/abs/2302.05543 | 200 | ✅ | nonexclusive-distrib 1.0 | arXiv non-exclusive（无 CC 徽章） | ✅ | 12 / 12 | ✅ |
| pointnet-point-sets | arxiv.org/abs/1612.00593 | 200 | ✅ | nonexclusive-distrib 1.0 | arXiv non-exclusive（无 CC 徽章） | ✅ | 19 / 19 | ✅ |
| whisper-asr | arxiv.org/abs/2212.04356 | 200 | ✅ | nonexclusive-distrib 1.0 | arXiv non-exclusive（无 CC 徽章） | ✅ | 28 / 28 | ✅ |
| timesnet-time-series | arxiv.org/abs/2210.02186 | 200 | ✅ | CC BY-NC-ND 4.0 | CC BY-NC-ND 4.0 | ✅ | 23 / 23 | ✅ |
| clip-transferable-vision | arxiv.org/abs/2103.00020 | 200 | ✅ | nonexclusive-distrib 1.0 | arXiv non-exclusive（无 CC 徽章） | ✅ | 48 / 48 | ✅ |
| codet5-code-pretrain | arxiv.org/abs/2109.00859 | 200 | ✅ | CC BY-NC-SA 4.0 | CC BY-NC-SA 4.0 | ✅ | 13 / 13 | ✅（连字 `ﬁ` 归一化后命中） |

- **PDF 指纹**：12 篇本地 PDF 的 sha256 与 `pdf_sha256` 记录全等，`pdf_bytes` 全等；`text_chars` 与 `.txt` 实际字符数全等。
- **PDF 真实性**：12 篇全部用 pymupdf 读首页文本，标题与记录标题一致（要求抽 2–3 篇，实际 12 篇全查）。codet5 首页因 `ﬁ` 连字导致首次 token 未命中，连字归一化后标题完整命中，PDF 确为该论文。
- **公开可下载**：抽测 `https://arxiv.org/pdf/<id>` 端点（bit、swin、gaussian）均返回 200、`application/pdf`，`Content-Length` 与本地字节数完全一致（6370521 / 844855 / 35829709），无需登录或付费。
- **5 篇无 CC 徽章**（bit、controlnet、pointnet、whisper、clip）：arXiv 权利徽章为 nonexclusive-distrib 1.0，属公开预印本，PDF 公开可取；按"arXiv 公开预印本"记录 license 与页面事实相符，**不构成闭源/付费阻塞**。
- venue/year 核对：llava（NeurIPS 2023 Oral）、chartqa（ACL 2022 Findings）、pointnet（CVPR 2017）、codet5（EMNLP 2021）、timesnet（ICLR 2023，PDF 首页页眉）、bit（Accepted by IEEE TGRS）与 arXiv comments/PDF 一致；whisper、gaussian、mae、controlnet、clip、swin 的 venue/year 在 arXiv comments 中为空或泛化描述，属常识标注，见非阻塞项 N2。

### 1.5 数值结果可引用 — **条件 PASS（2 篇存在缺陷句，见阻塞判定）**

- 12 篇 `result_sentences` 数量：5 / 6 / 7 / 6 / 8 / 6 / 6 / 7 / 7 / 6 / 8 / 7，**全部 ≥5**。
- 全量逐句人工通读后分类：

**可引用性良好（PASS）**：bit、gaussian、mae、llava、chartqa、whisper、clip — 多数句子自带指标 + 数字 + 对比对象，脱离表格可读。
- 弱句备注（不阻塞，见 N3）：gaussian R[4]/R[5] 为规模句无基线；whisper R[1] 为数据规模句。

**结果句存在缺陷（FAIL 本项）**：

1. **swin-unetr-brain-tumor**（6 句中 2 句为裸表格行）：
   - R[2] `20457-20503`：`Swin UNETR 0.858 0.926 0.885 6.016 5.831 3.770` — 校验表（Validation dataset）行；句内无指标名（Dice/Hausdorff 列头在前缀 `Dice Hausdorff (mm) Validation dataset ET WT TC ET WT TC`），无对比对象，无句末标点。脱离表格六个数字不可解读。
   - R[5] `22689-22737`：`Swin UNETR 0.853 0.927 0.876 16.326 4.739 15.309` — 测试表（Testing dataset）裸行，同上问题。
   - 另 R[4] `22964-23030`：`However, the segmentation performance of TC is decreased by 0 .9%.` 句子完整但句内未点名对比基线。
2. **codet5-code-pretrain**（7 句中 1 句为半截句）：
   - R[4] `33155-33304`：记录句截于 `…(13.96 vs.`；原文完整句为 `Our CodeT5-base significantly outperforms all base- lines on EM and especially boosts over 4.8 points for the more challenging medium task (13.96 vs. GraphCodeBERT’s 9.10), reflecting its strong code understanding capability.` 比较对象被截断，不能直接支撑 claim。

**可引用性偏弱但未到缺陷（PASS 备注，见 N3）**：
- controlnet：R[0]/R[1] 为稳健性定性句与数据规模区间；R[4] 为训练设置（200k 样本 / 单卡 / 5 天）；R[5] 为实验设置（12 用户 / 20 组 / 5 结果）；R[2] 报的是基线 OneFormer 的 IoU 0.58；仅 R[3]（average precision 0.52±0.17，两方法近乎无差异）为成对结果。
- pointnet：R[0]、R[3] 为无数字的 SOTA 定性句；R[4] 为消融定性结论；R[5] 给 0.8% 增益但未点名基线；强句为 R[1]、R[2]、R[6]。
- timesnet：R[0]、R[2]、R[5] 靠 Table 引用、句内无数字；R[4] 点名 FEDformer/Autoformer 但句内无数值；强句为 R[1]、R[3]。

### 1.6 句库保真抽查 — **PASS**

- **全量校验**：221 条记录（五桶）逐条 `text.find(sentence)`，`char_start` 全等、`char_end` 切片全等；无句子跨 `[[PAGE n]]` 标记；句间无跨桶重复；`own_name_sentences` 不含本文方法缩写。偏移问题 **0** 条。
- **完整性边界**：全量扫描句首是否接单词边界、句末是否有终止标点；仅 2 条末边界问题，即 §1.5 列出的 swin 两条裸表格行。
- **分层抽样**（随机种子 33，每篇 3 条、覆盖全部 5 桶，n=36 ≥ 要求的 30 句）：
  - 桶分布：result_sentences 6、mechanism_or_caption 8、tradeoff_or_condition 8、scope_statements 6、own_name_sentences 8。
  - 命中/切片/边界全部通过：**36 / 36 = 100%**。
  - 抽样示例（均 `find == char_start`、切片一致、完整句）：
    - bit own_name `15669-15739`：`As a result, our method exhibits high efficiency and high performance.`
    - gaussian result `1768-2001`：`We introduce three key elements … (≥ 30 fps) novel-view synthesis at 1080p resolu- tion.`
    - llava result `31485-31623`：`Thanks to visual instruction tuning, LLaV A achieves significantly better performance compared with BLIP-2 (+29%) and OpenFlamingo (+48%).`
    - pointnet result `44149-44326`：`V oxNet’s accuracy dramatically drops … from 86.3% to 46.0% with a 40.3% difference, while our PointNet only has a3.7% performance drop.`
    - clip result `40116-40343`：`… zero-shot CLIP outperforms logistic regression on ResNet-50 features by over 20% while … underper- forms by over 10%.`
- 备注：`.txt` 保留 PDF 断词连字符（如 `pre- training`、`LLaV A`、`V oxNet`）与 `0 .9%` 式空格，属逐字保真产物，`find()` 可命中，与旧 packet 口径一致。

### 1.7 标题形态 — **PASS**

- 计数：含方法缩写 **5** 篇、通用描述型 **7** 篇，与清单口径一致（规范要求 ≥5 / ≥4）。
- `title_contains_abbrev=true` 的 5 篇，缩写均在标题原文中逐字出现：

| slug | 标题 | 缩写在标题中 |
|---|---|---|
| swin-unetr-brain-tumor | Swin UNETR: Swin Transformers for Semantic Segmentation of Brain Tumors in MRI Images | ✅ `Swin UNETR` |
| chartqa-chart-qa | ChartQA: A Benchmark for Question Answering about Charts with Visual and Logical Reasoning | ✅ `ChartQA` |
| pointnet-point-sets | PointNet: Deep Learning on Point Sets for 3D Classification and Segmentation | ✅ `PointNet` |
| timesnet-time-series | TimesNet: Temporal 2D-Variation Modeling for General Time Series Analysis | ✅ `TimesNet` |
| codet5-code-pretrain | CodeT5: Identifier-aware Unified Pre-trained Encoder-Decoder Models for Code Understanding and Generation | ✅ `CodeT5` |

- `title_contains_abbrev=false` 的 7 篇，逐字扫描大写缩写词与本文方法缩写，**均无方法缩写**：

| slug | 标题 | 复核 |
|---|---|---|
| bit-change-detection | Remote Sensing Image Change Detection with Transformers | 无 BIT；`Transformers` 为通用架构词 |
| gaussian-splatting | 3D Gaussian Splatting for Real-Time Radiance Field Rendering | 无缩写 `3DGS`；`3D` 为数字修饰词；标题含完整描述性短语但不含缩写记号 |
| mae-scalable-vision | Masked Autoencoders Are Scalable Vision Learners | 无 MAE |
| llava-visual-instruction | Visual Instruction Tuning | 无 LLaVA |
| controlnet-conditional | Adding Conditional Control to Text-to-Image Diffusion Models | 无 ControlNet |
| whisper-asr | Robust Speech Recognition via Large-Scale Weak Supervision | 无 Whisper |
| clip-transferable-vision | Learning Transferable Visual Models From Natural Language Supervision | 无 CLIP |

- 备注：swin 标题另含通用模态缩写 `MRI`，但本标记指向方法缩写，该篇 flag=true 不受影响。7 篇 false 标题可合法承担 `alias_control` 对照组取材（BUILD_SPEC §6）。

---

## 2. 12 篇 × 7 项 结论矩阵

图例：✅ PASS；⚠️ PASS 附非阻塞备注；❌ FAIL（存在缺陷句）。

| # | slug | 1 零复用 | 2 题材去重 | 3 领域分散 | 4 OA 合规 | 5 数值结果 | 6 句库保真 | 7 标题形态 |
|---:|---|:---:|:---:|:---:|:---:|:---:|:---:|:---:|
| 1 | bit-change-detection | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| 2 | swin-unetr-brain-tumor | ✅ | ✅ | ✅ | ✅ | ❌ | ✅ | ✅ |
| 3 | gaussian-splatting | ✅ | ✅ | ✅ | ✅ | ⚠️ | ✅ | ✅ |
| 4 | mae-scalable-vision | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| 5 | llava-visual-instruction | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| 6 | chartqa-chart-qa | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| 7 | controlnet-conditional | ✅ | ✅ | ✅ | ✅ | ⚠️ | ✅ | ✅ |
| 8 | pointnet-point-sets | ✅ | ✅ | ✅ | ✅ | ⚠️ | ✅ | ✅ |
| 9 | whisper-asr | ✅ | ✅ | ✅ | ✅ | ⚠️ | ✅ | ✅ |
| 10 | timesnet-time-series | ✅ | ✅ | ✅ | ✅ | ⚠️ | ✅ | ✅ |
| 11 | clip-transferable-vision | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| 12 | codet5-code-pretrain | ✅ | ✅ | ✅ | ✅ | ❌ | ✅ | ✅ |

- 汇总：零复用 12/12；题材去重 12/12；领域分散 12/12；OA 12/12；数值结果 8 良好 + 3 偏弱备注 + 2 缺陷；句库保真 12/12；标题形态 12/12。

---

## 3. 研究方向归类表（按任务形态）

| # | slug | 模态 | 任务形态 / 研究方向 | 与旧 packet 组别关系 |
|---:|---|---|---|---|
| 1 | bit-change-detection | 2D 遥感影像 | 双时相影像变化检测（密集预测变化图） | 非复原 |
| 2 | swin-unetr-brain-tumor | 3D 医学体素（MRI） | 脑肿瘤 3D 语义分割 | 非复原 |
| 3 | gaussian-splatting | 3D 重建 | 新视角合成 / 辐射场实时渲染 | 非复原 |
| 4 | mae-scalable-vision | 2D 自然图像 | 掩码自监督视觉表征预训练 | 非复原 |
| 5 | llava-visual-instruction | 图文多模态 | 多模态指令微调 / 图文对话 | 非复原 |
| 6 | chartqa-chart-qa | 文档图表 | 图表视觉问答 benchmark | 非复原 |
| 7 | controlnet-conditional | 图像生成 | 可控文生图扩散生成 | 生成，非复原 |
| 8 | pointnet-point-sets | 3D 点云 | 点云 3D 分类与分割 | 非复原 |
| 9 | whisper-asr | 音频 | 大规模弱监督多语自动语音识别 | 异模态 |
| 10 | timesnet-time-series | 结构化时序 | 通用时序分析（预测/补全/异常/分类） | 异模态 |
| 11 | clip-transferable-vision | 图文多模态 | 图文对比表征学习 / 零样本迁移 | 非复原 |
| 12 | codet5-code-pretrain | 程序代码 | 代码理解与生成预训练 | 异模态 |

不同任务形态计数：**12**（≥8 达标）。相邻配对见 §1.3。

---

## 4. 问题清单

### 4.1 Blocking（会导致 packet 返工）

**无。** 未发现复用、闭源/付费、PDF 错配、句库大面积截断或标题形态失格等阻塞项。

> 判定说明：swin 两条裸表格行与 codet5 一条半截句属种子素材层缺陷，限定在 2 篇共 3 条结果句；相关种子其余句子与其余 10 篇素材仍可用，替换/补句后即可进入 packet 装配，不构成整批淘汰。若装配阶段未处理，这 3 条不得进入 V 层或 natural 素材池。

### 4.2 Non-blocking（可接受的小瑕疵，附建议动作）

| 编号 | 级别 | 问题 | 证据 | 建议动作 |
|---|---|---|---|---|
| N1 | 装配前必须处理 | swin R[2]、R[5] 为裸表格行（无指标列头、无对比对象、无句末标点） | `text/swin-unetr-brain-tumor.txt` 偏移 `20457-20503`、`22689-22737`；前缀为 `Dice Hausdorff (mm) Validation/Testing dataset ET WT TC …` | 替换为 §5/表格相邻的叙述句；若保留数值行，转入 `figure_table` 数组并附页截图（BUILD_SPEC §1），不进 V/N 结果句池。 |
| N2 | 装配前必须处理 | codet5 R[4] 在比较中截断于 `(13.96 vs.` | 偏移 `33155-33304`；原文续 `GraphCodeBERT’s 9.10), reflecting its strong code understanding capability.` | 按原文重新截取完整句（`33155` 至 `33304` 之后的句末），修正 `char_end`。 |
| N3 | 素材补强 | controlnet、pointnet、timesnet、gaussian、whisper 各有若干规模句/定性句/表格引用句，句内缺指标或对比对象 | 见 §1.5 逐篇标注 | 写作阶段优先选用强句；弱句只可作 trade-off/scope 素材，不支撑 supported 数值 claim。 |
| N4 | 元数据核对 | whisper、gaussian、mae、controlnet、clip、swin 的 venue/year 在 arXiv comments 为空或泛化描述，属常识标注 | arXiv 摘要页 comments 字段（§1.4 表） | 装配前对照会议论文集页码/版权页补录 venue/year；不影响 OA 与句库使用。 |
| N5 | 观察项 | ChartQA 与 CodeT5 共享合作者 Shafiq Joty；旧 packet 子串命中 IRControlNet、CLIP-IQA、DA-CLIP、mean absolute error 均为不同对象 | §1.1 上下文复核 | 无需动作；后续 claim 写作不得把这些旧对象误植为新种子方法。 |
| N6 | 口径备注 | `.txt` 保留断词连字符与数字旁空格（`LLaV A`、`V oxNet`、`0 .9%`） | §1.6 备注 | 维持逐字口径；V 层归一化比较时按 BUILD_SPEC §5 口径处理即可。 |

### 4.3 安全扫描

- 交付目录非 PDF 文本（json / md / py / txt）密钥形态扫描（`sk-` 长串、AWS AKIA、api_key/bearer 令牌、私钥头）：**0 命中**。
- 未读取任务指定路径之外的密钥文件；未执行 git commit；未改动 `p3c_heldout_v3/` 等旧目录任何文件。

---

## 5. 审查结论

**SEEDS ACCEPTED** — blocking = **0**。

12 篇种子通过零复用、题材去重、领域分散、OA 合规、句库保真与标题形态六项硬门；数值结果素材在 2 篇存在 3 条缺陷句（N1、N2），按建议在 packet 装配前替换/补全即可，不影响整批 held-out 复验资格。
