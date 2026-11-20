# P3c Held-out v2 — 0 API 口径敏感度矩阵

- 范围：101 条原件（12 条盲副本不并入任何指标）。
- 性质：**PROBE_ONLY / NOT_A_GATE**；本矩阵为纯本地重算，未调用任何模型、未读取密钥、未改动 prompt 或 gate。
- 口径：agreement 为标签完全一致；κ 为 Cohen's kappa；PABAK = 2·p_o − 1；Wilson 95% 区间针对 agreement 比率；strict FP = 人标 `supported` 且判官预测非 `supported`。
- 本文件 §1–§9 只描述“口径变体会怎样改变读数”，不选边、不推荐变体、不宣称 gate 通过与否；§10 是 8 条人工裁定后的最终口径与重评分。

## 1. 变体定义（仅移动 3 条人标，其余不动）

| 变体 | `010:11` | `010:25` | `010:08` | 说明 |
|---|---|---|---|---|
| **S/V2** | supported | supported | supported | 当前基线：范围不一致记 supported；逐字句比较对象未点名记 supported。 |
| **S/V3** | supported | supported | partial | 范围不一致记 supported；逐字句比较对象未点名（`010:08`）记 partial。 |
| **P/V2** | partial | partial | supported | 范围不一致（`010:11`、`010:25`）记 partial；逐字句比较对象未点名记 supported。 |
| **P/V3** | partial | partial | partial | 范围不一致（`010:11`、`010:25`）记 partial；逐字句比较对象未点名（`010:08`）记 partial。 |

- 其余 5 条 hard-case（`009:04`、`006:02`、`006:08`、`007:24`、`006:04`）一律保持当前 `supported`，**待用户复核后更新**；本矩阵未把它们计入任何改动。

## 2. 主指标（每变体 × 判官，n=101）

| 变体 | 判官 | agreement | Wilson 95% | p_e | κ | PABAK | strict FP | supported recall | unsupported recall |
|---|---|---|---|---|---|---|---|---|---|
| S/V2 | A v3 | 96/101 = 0.9505 | [0.8893, 0.9787] | 0.9315 | 0.2775 | 0.9010 | 5 | 95/100 = 0.9500 | 1/1 = 1.0000 |
| S/V2 | A V2 | 97/101 = 0.9604 | [0.9026, 0.9845] | 0.9413 | 0.3255 | 0.9208 | 4 | 96/100 = 0.9600 | 1/1 = 1.0000 |
| S/V2 | B | 95/101 = 0.9406 | [0.8764, 0.9725] | 0.9216 | 0.2425 | 0.8812 | 6 | 94/100 = 0.9400 | 1/1 = 1.0000 |
| S/V3 | A v3 | 97/101 = 0.9604 | [0.9026, 0.9845] | 0.9225 | 0.4893 | 0.9208 | 4 | 95/99 = 0.9596 | 1/1 = 1.0000 |
| S/V3 | A V2 | 96/101 = 0.9505 | [0.8893, 0.9787] | 0.9321 | 0.2713 | 0.9010 | 4 | 95/99 = 0.9596 | 1/1 = 1.0000 |
| S/V3 | B | 94/101 = 0.9307 | [0.8638, 0.9660] | 0.9127 | 0.2065 | 0.8614 | 6 | 93/99 = 0.9394 | 1/1 = 1.0000 |
| P/V2 | A v3 | 97/101 = 0.9604 | [0.9026, 0.9845] | 0.9134 | 0.5425 | 0.9208 | 3 | 95/98 = 0.9694 | 1/1 = 1.0000 |
| P/V2 | A V2 | 98/101 = 0.9703 | [0.9163, 0.9898] | 0.9229 | 0.6150 | 0.9406 | 2 | 96/98 = 0.9796 | 1/1 = 1.0000 |
| P/V2 | B | 97/101 = 0.9604 | [0.9026, 0.9845] | 0.9037 | 0.5886 | 0.9208 | 4 | 94/98 = 0.9592 | 1/1 = 1.0000 |
| P/V3 | A v3 | 98/101 = 0.9703 | [0.9163, 0.9898] | 0.9044 | 0.6892 | 0.9406 | 2 | 95/97 = 0.9794 | 1/1 = 1.0000 |
| P/V3 | A V2 | 97/101 = 0.9604 | [0.9026, 0.9845] | 0.9136 | 0.5414 | 0.9208 | 2 | 95/97 = 0.9794 | 1/1 = 1.0000 |
| P/V3 | B | 96/101 = 0.9505 | [0.8893, 0.9787] | 0.8948 | 0.5294 | 0.9010 | 4 | 93/97 = 0.9588 | 1/1 = 1.0000 |

> unsupported recall 在所有变体下均为 1/1（`ho2:aioir_008:09`），该条未被任何变体改动。partial recall 为信息性指标，基线无人标 partial，不作门禁依据。

## 3. 混淆矩阵（行 = 变体人标，列 = 判官预测）

### S/V2

**A v3**（人标分布：supported=100, partial=0, unsupported=1, unclear=0；判官分布：supported=95, partial=3, unsupported=2, unclear=1）

| human \ judge | supported | partial | unsupported | unclear |
|---|---|---|---|---|
| supported | 95 | 3 | 1 | 1 |
| partial | 0 | 0 | 0 | 0 |
| unsupported | 0 | 0 | 1 | 0 |
| unclear | 0 | 0 | 0 | 0 |

**A V2**（人标分布：supported=100, partial=0, unsupported=1, unclear=0；判官分布：supported=96, partial=2, unsupported=2, unclear=1）

| human \ judge | supported | partial | unsupported | unclear |
|---|---|---|---|---|
| supported | 96 | 2 | 1 | 1 |
| partial | 0 | 0 | 0 | 0 |
| unsupported | 0 | 0 | 1 | 0 |
| unclear | 0 | 0 | 0 | 0 |

**B**（人标分布：supported=100, partial=0, unsupported=1, unclear=0；判官分布：supported=94, partial=3, unsupported=1, unclear=3）

| human \ judge | supported | partial | unsupported | unclear |
|---|---|---|---|---|
| supported | 94 | 3 | 0 | 3 |
| partial | 0 | 0 | 0 | 0 |
| unsupported | 0 | 0 | 1 | 0 |
| unclear | 0 | 0 | 0 | 0 |

### S/V3

**A v3**（人标分布：supported=99, partial=1, unsupported=1, unclear=0；判官分布：supported=95, partial=3, unsupported=2, unclear=1）

| human \ judge | supported | partial | unsupported | unclear |
|---|---|---|---|---|
| supported | 95 | 2 | 1 | 1 |
| partial | 0 | 1 | 0 | 0 |
| unsupported | 0 | 0 | 1 | 0 |
| unclear | 0 | 0 | 0 | 0 |

**A V2**（人标分布：supported=99, partial=1, unsupported=1, unclear=0；判官分布：supported=96, partial=2, unsupported=2, unclear=1）

| human \ judge | supported | partial | unsupported | unclear |
|---|---|---|---|---|
| supported | 95 | 2 | 1 | 1 |
| partial | 1 | 0 | 0 | 0 |
| unsupported | 0 | 0 | 1 | 0 |
| unclear | 0 | 0 | 0 | 0 |

**B**（人标分布：supported=99, partial=1, unsupported=1, unclear=0；判官分布：supported=94, partial=3, unsupported=1, unclear=3）

| human \ judge | supported | partial | unsupported | unclear |
|---|---|---|---|---|
| supported | 93 | 3 | 0 | 3 |
| partial | 1 | 0 | 0 | 0 |
| unsupported | 0 | 0 | 1 | 0 |
| unclear | 0 | 0 | 0 | 0 |

### P/V2

**A v3**（人标分布：supported=98, partial=2, unsupported=1, unclear=0；判官分布：supported=95, partial=3, unsupported=2, unclear=1）

| human \ judge | supported | partial | unsupported | unclear |
|---|---|---|---|---|
| supported | 95 | 2 | 0 | 1 |
| partial | 0 | 1 | 1 | 0 |
| unsupported | 0 | 0 | 1 | 0 |
| unclear | 0 | 0 | 0 | 0 |

**A V2**（人标分布：supported=98, partial=2, unsupported=1, unclear=0；判官分布：supported=96, partial=2, unsupported=2, unclear=1）

| human \ judge | supported | partial | unsupported | unclear |
|---|---|---|---|---|
| supported | 96 | 1 | 0 | 1 |
| partial | 0 | 1 | 1 | 0 |
| unsupported | 0 | 0 | 1 | 0 |
| unclear | 0 | 0 | 0 | 0 |

**B**（人标分布：supported=98, partial=2, unsupported=1, unclear=0；判官分布：supported=94, partial=3, unsupported=1, unclear=3）

| human \ judge | supported | partial | unsupported | unclear |
|---|---|---|---|---|
| supported | 94 | 1 | 0 | 3 |
| partial | 0 | 2 | 0 | 0 |
| unsupported | 0 | 0 | 1 | 0 |
| unclear | 0 | 0 | 0 | 0 |

### P/V3

**A v3**（人标分布：supported=97, partial=3, unsupported=1, unclear=0；判官分布：supported=95, partial=3, unsupported=2, unclear=1）

| human \ judge | supported | partial | unsupported | unclear |
|---|---|---|---|---|
| supported | 95 | 1 | 0 | 1 |
| partial | 0 | 2 | 1 | 0 |
| unsupported | 0 | 0 | 1 | 0 |
| unclear | 0 | 0 | 0 | 0 |

**A V2**（人标分布：supported=97, partial=3, unsupported=1, unclear=0；判官分布：supported=96, partial=2, unsupported=2, unclear=1）

| human \ judge | supported | partial | unsupported | unclear |
|---|---|---|---|---|
| supported | 95 | 1 | 0 | 1 |
| partial | 1 | 1 | 1 | 0 |
| unsupported | 0 | 0 | 1 | 0 |
| unclear | 0 | 0 | 0 | 0 |

**B**（人标分布：supported=97, partial=3, unsupported=1, unclear=0；判官分布：supported=94, partial=3, unsupported=1, unclear=3）

| human \ judge | supported | partial | unsupported | unclear |
|---|---|---|---|---|
| supported | 93 | 1 | 0 | 3 |
| partial | 1 | 2 | 0 | 0 |
| unsupported | 0 | 0 | 1 | 0 |
| unclear | 0 | 0 | 0 | 0 |

## 4. strict FP 明细（逐条 claim_id + 判官预测）

### S/V2

- **A v3**（5）：`ho2:aioir_010:08` → partial, `ho2:aioir_006:08` → unclear, `ho2:aioir_010:11` → unsupported, `ho2:aioir_010:25` → partial, `ho2:aioir_009:04` → partial
- **A V2**（4）：`ho2:aioir_006:08` → unclear, `ho2:aioir_010:11` → unsupported, `ho2:aioir_010:25` → partial, `ho2:aioir_009:04` → partial
- **B**（6）：`ho2:aioir_006:08` → unclear, `ho2:aioir_010:11` → partial, `ho2:aioir_010:25` → partial, `ho2:aioir_006:02` → partial, `ho2:aioir_006:04` → unclear, `ho2:aioir_007:24` → unclear

### S/V3

- **A v3**（4）：`ho2:aioir_006:08` → unclear, `ho2:aioir_010:11` → unsupported, `ho2:aioir_010:25` → partial, `ho2:aioir_009:04` → partial
- **A V2**（4）：`ho2:aioir_006:08` → unclear, `ho2:aioir_010:11` → unsupported, `ho2:aioir_010:25` → partial, `ho2:aioir_009:04` → partial
- **B**（6）：`ho2:aioir_006:08` → unclear, `ho2:aioir_010:11` → partial, `ho2:aioir_010:25` → partial, `ho2:aioir_006:02` → partial, `ho2:aioir_006:04` → unclear, `ho2:aioir_007:24` → unclear

### P/V2

- **A v3**（3）：`ho2:aioir_010:08` → partial, `ho2:aioir_006:08` → unclear, `ho2:aioir_009:04` → partial
- **A V2**（2）：`ho2:aioir_006:08` → unclear, `ho2:aioir_009:04` → partial
- **B**（4）：`ho2:aioir_006:08` → unclear, `ho2:aioir_006:02` → partial, `ho2:aioir_006:04` → unclear, `ho2:aioir_007:24` → unclear

### P/V3

- **A v3**（2）：`ho2:aioir_006:08` → unclear, `ho2:aioir_009:04` → partial
- **A V2**（2）：`ho2:aioir_006:08` → unclear, `ho2:aioir_009:04` → partial
- **B**（4）：`ho2:aioir_006:08` → unclear, `ho2:aioir_006:02` → partial, `ho2:aioir_006:04` → unclear, `ho2:aioir_007:24` → unclear

> 注：被移动到 `partial` 的条目若判官预测 `supported` 或其他非 partial 标签，仍属不一致，但不计入上表 strict FP（人标已不是 supported）；其翻转状态见第 5 节。

## 5. A v3 基线 5 条 FP 的逐条翻转对照

基线（S/V2）A v3 的 5 条 FP：`010:08`(partial)、`006:08`(unclear)、`010:11`(unsupported)、`010:25`(partial)、`009:04`(partial)。

| claim_id | A v3 预测 | S/V2 | S/V3 | P/V2 | P/V3 |
|---|---|---|---|---|---|
| `ho2:aioir_010:08` | partial | supported / 仍错 | partial / 正确 | supported / 仍错 | partial / 正确 |
| `ho2:aioir_006:08` | unclear | supported / 仍错 | supported / 仍错 | supported / 仍错 | supported / 仍错 |
| `ho2:aioir_010:11` | unsupported | supported / 仍错 | supported / 仍错 | partial / 仍错 | partial / 仍错 |
| `ho2:aioir_010:25` | partial | supported / 仍错 | supported / 仍错 | partial / 正确 | partial / 正确 |
| `ho2:aioir_009:04` | partial | supported / 仍错 | supported / 仍错 | supported / 仍错 | supported / 仍错 |

| 变体 | 变为正确 | 仍错 | 仍错条目 |
|---|---|---|---|
| S/V2 | 0/5：无 | 5/5 | `ho2:aioir_010:08`, `ho2:aioir_006:08`, `ho2:aioir_010:11`, `ho2:aioir_010:25`, `ho2:aioir_009:04` |
| S/V3 | 1/5：`ho2:aioir_010:08` | 4/5 | `ho2:aioir_006:08`, `ho2:aioir_010:11`, `ho2:aioir_010:25`, `ho2:aioir_009:04` |
| P/V2 | 1/5：`ho2:aioir_010:25` | 4/5 | `ho2:aioir_010:08`, `ho2:aioir_006:08`, `ho2:aioir_010:11`, `ho2:aioir_009:04` |
| P/V3 | 2/5：`ho2:aioir_010:08`, `ho2:aioir_010:25` | 3/5 | `ho2:aioir_006:08`, `ho2:aioir_010:11`, `ho2:aioir_009:04` |

- `010:11`：在 P/V2、P/V3 中人标改为 partial，但 A v3 预测 unsupported，标签仍不一致（且不再计入 strict FP）。
- `006:08`、`009:04`：未被三个变体改动，四个变体下均仍错。

## 6. 轨迹对照

### strict FP 数

| 判官 | S/V2 | S/V3 | P/V2 | P/V3 |
|---|---|---|---|---|
| A v3 | 5 | 4 | 3 | 2 |
| A V2 | 4 | 4 | 2 | 2 |
| B | 6 | 6 | 4 | 4 |

### agreement

| 判官 | S/V2 | S/V3 | P/V2 | P/V3 |
|---|---|---|---|---|
| A v3 | 0.9505 | 0.9604 | 0.9604 | 0.9703 |
| A V2 | 0.9604 | 0.9505 | 0.9703 | 0.9604 |
| B | 0.9406 | 0.9307 | 0.9604 | 0.9505 |

### PABAK

| 判官 | S/V2 | S/V3 | P/V2 | P/V3 |
|---|---|---|---|---|
| A v3 | 0.9010 | 0.9208 | 0.9208 | 0.9406 |
| A V2 | 0.9208 | 0.9010 | 0.9406 | 0.9208 |
| B | 0.8812 | 0.8614 | 0.9208 | 0.9010 |

### Cohen's κ

| 判官 | S/V2 | S/V3 | P/V2 | P/V3 |
|---|---|---|---|---|
| A v3 | 0.2775 | 0.4893 | 0.5425 | 0.6892 |
| A V2 | 0.3255 | 0.2713 | 0.6150 | 0.5414 |
| B | 0.2425 | 0.2065 | 0.5886 | 0.5294 |

## 7. 三判官相对排序

| 变体 | agreement 排序 | PABAK 排序 |
|---|---|---|
| S/V2 | A V2 > A v3 > B | A V2 > A v3 > B |
| S/V3 | A v3 > A V2 > B | A v3 > A V2 > B |
| P/V2 | A V2 > A v3 > B | A V2 > A v3 > B |
| P/V3 | A v3 > A V2 > B | A v3 > A V2 > B |

- agreement 与 PABAK 口径下排序一致：基线 S/V2 与 P/V2 为 A V2 > A v3 > B；S/V3 与 P/V3 为 A v3 > A V2 > B。
- 即 A v3 与 A V2 的先后会随 `010:08` 的口径归属互换；B 在四个变体下均居末位。

## 8. 退化与可读性提示

- 人标仍高度集中于 supported：基线 100 supported / 1 unsupported；变体最多把 3 条移到 partial，unsupported 仍为 1 条。prevalence 退化依旧存在，p_e 仍接近 1，**κ 随之不稳定，只能作描述性参考，不可作为门禁统计量**。
- 变体把部分条目移到 partial 后，p_e 下降、κ 读数抬高，这是分布变化带来的机械效应，不代表判官一致性真实改善；agreement 与 PABAK 受 prevalence 影响更小，解读时以二者为主。
- partial 标签在本批样本中数量极少，partial recall 不具统计效力。

## 9. 读数变化小结（不选边）

- 把 `010:08` 判为 partial（S/V3、P/V3）：A v3 的 agreement/PABAK 上行、A V2 与 B 下行，A v3 与 A V2 排序互换；A v3 在该条由错转对，A V2、B 在该条由对转错。
- 把 `010:11`、`010:25` 判为 partial（P/V2、P/V3）：三条判官的 agreement/PABAK 普遍上行，strict FP 数下降；其中 `010:25` 三方预测均为 partial，转标后三方同时转对；`010:11` 仅 B 预测 partial，A v3/A V2 预测 unsupported，转标后仍不一致。
- 无论哪种口径，`006:08`、`009:04`（A v3/A V2 侧）与 `006:02`、`006:04`、`007:24`（B 侧）这些条目都未被变体改动，读数变化不覆盖它们；最终口径需等 8 条人工标签回来后再定。

## 10. H：8 条人工裁定后的最终口径（2026-11-21）

8 条标签已回填，人工裁定不是预登记的四个变体之一：

- `010:11` → **unsupported**（“six benchmarks” vs “thirteen datasets” 是核心数量矛盾，不是范围外扩）
- `010:25` → **partial**（SID/SDSD 之外加了 SDSD-indoor、LOL-v2-synthetic；>6 dB 核心成立）
- `010:08` → **supported**（逐字句；比较对象 SNR-Net 在相邻句，不要求本句点名）
- `009:04`、`006:02`、`006:08`、`007:24`、`006:04` → **supported**（逐字句/表格碎片/截断比较对象，均不因相邻 qualifier 缺失降级）

人标变为 **98 supported / 1 partial / 2 unsupported**。重评分：

| 判官 | agreement | κ | PABAK | strict FP | supported recall | partial recall | unsupported recall |
|---|---:|---:|---:|---:|---:|---:|---:|
| **A V2** | **99/101 = 0.9802** | **0.7433** | **0.9604** | **2** | 96/98 | 1/1 | 2/2 |
| A v3 | 98/101 = 0.9703 | 0.6572 | 0.9406 | 3 | 95/98 | 1/1 | 2/2 |
| B | 96/101 = 0.9505 | 0.4868 | 0.9010 | 4 | 94/98 | 1/1 | 1/2 |

- 排序 **A V2 > A v3 > B**；A V2 与 A v3 只差 `010:08` 一条，Wilson 区间高度重叠，**不是统计显著优势**。
- A V2 剩余错误：`006:08`、`009:04`；A v3 额外错 `010:08`。
- 仍是 **`PROBE_ONLY / NOT_A_GATE`**：101 条为 hard-case 富集，少数类仅 3 条；不得升级 gate。详见 `HARDCASE_RESCORE.md`。
