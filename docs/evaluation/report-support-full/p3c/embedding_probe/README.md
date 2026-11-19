# Judge-A embedding probe — 结论

- **目的**：验证“用 embedding 的 cos/PCA 得到一个数，作为 judge A 的 κ”是否可行。
- **设置**：`sentence-transformers/all-MiniLM-L6-v2`（384d，mean pooling，CPU），35 条 `judge_A.json`，用户真人标签 33 supported / 2 partial；0 API，未改 packet/labels。
- **复现**：`D:\Anaconda\python.exe scripts\probe_judge_a_embedding.py`（模型缓存在 `~/.cache/huggingface/hub`；缺失时用 `HF_ENDPOINT=https://hf-mirror.com` 下载）。

## 1. 两条 partial 的分数

| claim | cos(claim,evidence) | cos(claim,excerpt) | cos(evidence,excerpt) | PCA-5 distance |
|---|---:|---:|---:|---:|
| `report:aioir_004:03` | 0.8884 | 0.7767 | **0.8914** | 0.1288 |
| `report:aioir_005:01` | 0.9137 | 0.4822 | **0.4409** | 0.0795 |
| 33 条 supported 中位数 | 0.9402 | 0.6647 | 0.7144 | 0.0797 |

`004:03` 的 claim/evidence/excerpt 三者都高度相似；`005:01` 的 evidence 与 excerpt 相似度很低。两条 partial 的难点不同：一条是“近逐字但少了限定”，一条是“脚注否定”，都不是单纯的语义不相似。

## 2. 单分数能否当 κ

| score | AUC | best in-sample κ | LOO κ | 预测 partial 数 |
|---|---:|---:|---:|---:|
| cos(claim,evidence)，低=partial | 0.7576 | 0.2081 | 0.0633 | 12 |
| cos(claim,excerpt)，低=partial | 0.5909 | 0.2222 | 0.1797 | 5 |
| cos(evidence,excerpt)，低=partial | 0.5303 | **0.6535** | **0.6535** | **1** |
| cos_cx − cos_ce，高=partial | 0.5303 | 0.2222 | 0.1797 | 5 |
| PCA-5 distance，高=partial | 0.6667 | 0.1797 | 0.1797 | 6 |
| PCA-10 distance，高=partial | 0.6818 | 0.1797 | 0.1797 | 6 |
| logistic LOO | 0.0000 | −0.1053 | n/a | 10 |
| logistic LOTO | 0.0455 | −0.0938 | n/a | 6 |

## 3. 关键解读

### 3.1 `cos_ex` 的 0.6535 是假象，不是可用信号

`cos(evidence, excerpt)` 的最优阈值是 `cos_ex <= 0.4413`，恰好只圈中 `005:01`（0.4409），漏掉 `004:03`（0.8914）。这产生与 judge B **完全相同**的混淆矩阵：B 也只标 `005:01`、把 `004:03` 判 supported，所以 B 对用户 33/2 的 κ 也是 0.6535。

但 `cos_ex` 的 AUC 只有 **0.5303**，接近随机。它不是因为“能区分 partial”而得到 0.6535，而是因为：

- 人类标签是 33/2 的极端分布；
- 只要标对 1 条 partial、漏掉另 1 条，`p_o=34/35`，`p_e≈0.9176`，κ 就正好是 0.6535；
- 阈值卡在 `005:01` 的 0.4409 与 0.4413 之间，是刀锋上的结果，模型/文本微小变化就可能翻转。

**所以这不是“embedding 版的 A 过了 0.60”，而是“用一条 partial 换来的 prevalence 数字”。** 若按报告里的最小实验判据“两条关键行不得 supported”，它直接失败。

### 3.2 `cos_ce` 有排序能力，但没有可用的阈值

`cos(claim,evidence)` 的 AUC 是 0.7576，是单分数里最好的；但最优阈值 κ 只有 0.2081，LOO 掉到 0.0633。它能大致把 partial 排在 supported 后面，却无法稳定地切出一条分界线；要它当 judge，仍需要监督校准，而 2 个 partial 不够。

### 3.3 PCA 没有造出“支持轴”

PCA-5/10 距离的 AUC 是 0.667/0.682，但 κ 只有 0.1797。前 5 个主成分只解释 48.1% 方差，第一主成分更可能是任务/领域，不是“支持度”。PCA 是无监督降维，不是分类器；把它投影成一个数，不能自动获得支持语义。

### 3.4 logistic 探针失败，说明 2 个 partial 太少

用 `[cos_ce, cos_cx, cos_ex, pca5_dist]` 做 LOO/LOTO logistic，两个 partial 的 P(partial) 只有 **0.02–0.05**，低于所有 supported；AUC 为 0.0 / 0.0455。原因是 LOO 每个训练折只有 1 个 partial，分类器只记住那一个，另一个被排到最低——这是 n=2 的失败模式，不是可用分类器。它也验证了报告里的统计硬边界：要谈校准，至少需要 ≥10 条 partial/unsupported。

## 4. 结论

- **embedding/PCA/cos 单独不能替代 judge A 的 κ**。它们产出的是连续相似度，不是类别标签；阈值化后在 33/2 上最多得到 0.2081（cos_ce）、0.1797（PCA），或 0.6535（cos_ex，但只标 1 条 partial，AUC 0.53）。
- **`cos_ex` 的 0.6535 是假象**：它与 judge B 的混淆矩阵相同，靠极端 prevalence 和刀锋阈值得到；不能用来升级 `report_citation_support`。
- **可用的定位**：embedding 分数只能作为**诊断/辅助特征**，与数字、限定词、否定、脚注规则组合；单独一个 cos/PCA 数不能当 K。
- **下一步**：仍应修 judge A 的 prompt（要素比对 + excerpt 脚注检查），重跑 35 条；若要走 embedding 路线，先补 ≥10 条 partial/unsupported，再做 LOO/嵌套 CV 校准，否则 κ 的数字不可信。
