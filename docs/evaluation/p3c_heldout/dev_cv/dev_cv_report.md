# P3c 扩样 dev-only 5 折稳定性交叉验证报告

> **声明（务必先读）**
>
> * 本报告是 **dev 内部稳定性**检查：把冻结的 83 条 dev 样本切成 5 折，在每折内部对照冻结人标打分，
>   只回答“同一批 dev 分折后判官表现是否稳定”。
> * 这 **不是 held-out 泛化证据**，**不进入任何门禁**，**不得**据此修改 prompt、人标或任何冻结产物。
> * 0 API：全程未调用模型、未改 prompt、未覆盖 `p3c_expand/` 下任何标签文件；切分与指标均可由 `dev_cv.py` 复现。

- 样本 n=83；seed=20261120；折数=5
- 人标分布：{'supported': 77, 'unsupported': 1, 'partial': 5}
- 指标口径与 `scripts/score_p3c_expand.py` 一致：κ=(p_o−p_e)/(1−p_e)，PABAK=2·p_o−1，Wilson 95% 仅作用于原始 agreement。

## 1. 整体自洽校验（全 83 条合并回整体，应对上冻结锚点）

| 判官 | 锚点 agreement | 重算 agreement | agreement 匹配 | 锚点 κ | 重算 κ | κ 匹配 | 结论 |
|---|---:|---:|:---:|---:|---:|:---:|:---:|
| A_V2 | 0.9639 | 0.9639 | ✓ | 0.7111 | 0.7111 | ✓ | 通过 |
| A_v3 | 0.9880 | 0.9880 | ✓ | 0.9175 | 0.9175 | ✓ | 通过 |
| B | 0.9277 | 0.9277 | ✓ | 0.2350 | 0.2350 | ✓ | 通过 |

允许误差 ±1e-04。未通过即说明切分/对齐存在 bug，需先修复再读分折结果。

## 2. 折分组表（来源分组；盲重复块同折）

- 归一化 claim_text 聚类在本包内 0 组；强制同折的盲重复块为共享 `evidence_id` 的跨模式重复（ledger/offline/llm 同一句源句）。

| 折 | n | 人标分布 (S/P/U/Unc) | 按 task | 按 mode | minority 条目 |
|---:|---:|---|---|---|---|
| 0 | 17 | 15/2/0/0 | aioir_001:6, aioir_002:1, aioir_003:3, aioir_004:3, aioir_005:4 | ledger:10, llm:7 | exp:ledger:aioir_004:03(partial), x2:report:aioir_004:03(partial) |
| 1 | 17 | 16/1/0/0 | aioir_001:7, aioir_002:2, aioir_003:3, aioir_004:4, aioir_005:1 | ledger:9, offline:1, llm:7 | exp:offline:aioir_001:03(partial) |
| 2 | 17 | 16/0/1/0 | aioir_001:4, aioir_002:4, aioir_003:4, aioir_004:2, aioir_005:3 | ledger:9, offline:1, llm:7 | exp:ledger:aioir_003:10(unsupported) |
| 3 | 16 | 15/1/0/0 | aioir_001:1, aioir_002:6, aioir_003:3, aioir_004:3, aioir_005:3 | ledger:8, offline:1, llm:7 | x2:report:aioir_003:04(partial) |
| 4 | 16 | 15/1/0/0 | aioir_001:1, aioir_002:6, aioir_004:4, aioir_005:4, aioir_003:1 | ledger:8, offline:1, llm:7 | x2:report:aioir_005:01(partial) |

## 3. 判官 `A_V2`：分折指标

| 折 | n | agreement | p_o | p_e | κ | PABAK | Wilson 95% 下限 | minority 人标 | 判官预测非 supported |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| 0 | 17 | 17/17 (1.0000) | 1.0000 | 0.7924 | 1.0000 | 1.0000 | 0.8157 | 2 | partial:2 |
| 1 | 17 | 16/17 (0.9412) | 0.9412 | 0.9412 | 0.0000 | 0.8824 | 0.7302 | 1 | — |
| 2 | 17 | 17/17 (1.0000) | 1.0000 | 0.8893 | 1.0000 | 1.0000 | 0.8157 | 1 | unsupported:1 |
| 3 | 16 | 15/16 (0.9375) | 0.9375 | 0.9375 | 0.0000 | 0.8750 | 0.7167 | 1 | — |
| 4 | 16 | 15/16 (0.9375) | 0.9375 | 0.8281 | 0.6364 | 0.8750 | 0.7167 | 1 | partial:2 |

- 5 折 κ：['1.0000', '0.0000', '1.0000', '0.0000', '0.6364']
- κ 均值 0.5273；样本标准差 0.5037；总体标准差 0.4505；极差 1.0000（min 0.0000 / max 1.0000）
- 全 dev bootstrap 95% κ 可信区间（B=2000，对 83 条重采样）：[0.2219, 1.0]

### 混淆矩阵（行=人标，列=判官；分折）

**折 0**

| human \ judge | supported | partial | unsupported | unclear |
|---|---:|---:|---:|---:|
| supported | 15 | 0 | 0 | 0 |
| partial | 0 | 2 | 0 | 0 |
| unsupported | 0 | 0 | 0 | 0 |
| unclear | 0 | 0 | 0 | 0 |

**折 1**

| human \ judge | supported | partial | unsupported | unclear |
|---|---:|---:|---:|---:|
| supported | 16 | 0 | 0 | 0 |
| partial | 1 | 0 | 0 | 0 |
| unsupported | 0 | 0 | 0 | 0 |
| unclear | 0 | 0 | 0 | 0 |

**折 2**

| human \ judge | supported | partial | unsupported | unclear |
|---|---:|---:|---:|---:|
| supported | 16 | 0 | 0 | 0 |
| partial | 0 | 0 | 0 | 0 |
| unsupported | 0 | 0 | 1 | 0 |
| unclear | 0 | 0 | 0 | 0 |

**折 3**

| human \ judge | supported | partial | unsupported | unclear |
|---|---:|---:|---:|---:|
| supported | 15 | 0 | 0 | 0 |
| partial | 1 | 0 | 0 | 0 |
| unsupported | 0 | 0 | 0 | 0 |
| unclear | 0 | 0 | 0 | 0 |

**折 4**

| human \ judge | supported | partial | unsupported | unclear |
|---|---:|---:|---:|---:|
| supported | 14 | 1 | 0 | 0 |
| partial | 0 | 1 | 0 | 0 |
| unsupported | 0 | 0 | 0 | 0 |
| unclear | 0 | 0 | 0 | 0 |

### 最差折（κ 最低）：折 1 （并列最低折：1, 3）

- n=17，agreement=0.9412，κ=0.0000
- 按 task：{'aioir_001': 7, 'aioir_002': 2, 'aioir_003': 3, 'aioir_004': 4, 'aioir_005': 1}
- 按 mode：{'ledger': 9, 'offline': 1, 'llm': 7}
- 人标分布：{'supported': 16, 'partial': 1}
- minority 条目：exp:offline:aioir_001:03

## 4. 判官 `A_v3`：分折指标

| 折 | n | agreement | p_o | p_e | κ | PABAK | Wilson 95% 下限 | minority 人标 | 判官预测非 supported |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| 0 | 17 | 17/17 (1.0000) | 1.0000 | 0.7924 | 1.0000 | 1.0000 | 0.8157 | 2 | partial:2 |
| 1 | 17 | 16/17 (0.9412) | 0.9412 | 0.8374 | 0.6383 | 0.8824 | 0.7302 | 1 | partial:2 |
| 2 | 17 | 17/17 (1.0000) | 1.0000 | 0.8893 | 1.0000 | 1.0000 | 0.8157 | 1 | unsupported:1 |
| 3 | 16 | 16/16 (1.0000) | 1.0000 | 0.8828 | 1.0000 | 1.0000 | 0.8064 | 1 | partial:1 |
| 4 | 16 | 16/16 (1.0000) | 1.0000 | 0.8828 | 1.0000 | 1.0000 | 0.8064 | 1 | partial:1 |

- 5 折 κ：['1.0000', '0.6383', '1.0000', '1.0000', '1.0000']
- κ 均值 0.9277；样本标准差 0.1618；总体标准差 0.1447；极差 0.3617（min 0.6383 / max 1.0000）
- 全 dev bootstrap 95% κ 可信区间（B=2000，对 83 条重采样）：[0.6556, 1.0]

### 混淆矩阵（行=人标，列=判官；分折）

**折 0**

| human \ judge | supported | partial | unsupported | unclear |
|---|---:|---:|---:|---:|
| supported | 15 | 0 | 0 | 0 |
| partial | 0 | 2 | 0 | 0 |
| unsupported | 0 | 0 | 0 | 0 |
| unclear | 0 | 0 | 0 | 0 |

**折 1**

| human \ judge | supported | partial | unsupported | unclear |
|---|---:|---:|---:|---:|
| supported | 15 | 1 | 0 | 0 |
| partial | 0 | 1 | 0 | 0 |
| unsupported | 0 | 0 | 0 | 0 |
| unclear | 0 | 0 | 0 | 0 |

**折 2**

| human \ judge | supported | partial | unsupported | unclear |
|---|---:|---:|---:|---:|
| supported | 16 | 0 | 0 | 0 |
| partial | 0 | 0 | 0 | 0 |
| unsupported | 0 | 0 | 1 | 0 |
| unclear | 0 | 0 | 0 | 0 |

**折 3**

| human \ judge | supported | partial | unsupported | unclear |
|---|---:|---:|---:|---:|
| supported | 15 | 0 | 0 | 0 |
| partial | 0 | 1 | 0 | 0 |
| unsupported | 0 | 0 | 0 | 0 |
| unclear | 0 | 0 | 0 | 0 |

**折 4**

| human \ judge | supported | partial | unsupported | unclear |
|---|---:|---:|---:|---:|
| supported | 15 | 0 | 0 | 0 |
| partial | 0 | 1 | 0 | 0 |
| unsupported | 0 | 0 | 0 | 0 |
| unclear | 0 | 0 | 0 | 0 |

### 最差折（κ 最低）：折 1 

- n=17，agreement=0.9412，κ=0.6383
- 按 task：{'aioir_001': 7, 'aioir_002': 2, 'aioir_003': 3, 'aioir_004': 4, 'aioir_005': 1}
- 按 mode：{'ledger': 9, 'offline': 1, 'llm': 7}
- 人标分布：{'supported': 16, 'partial': 1}
- minority 条目：exp:offline:aioir_001:03

## 5. 判官 `B`：分折指标

| 折 | n | agreement | p_o | p_e | κ | PABAK | Wilson 95% 下限 | minority 人标 | 判官预测非 supported |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| 0 | 17 | 15/17 (0.8824) | 0.8824 | 0.8824 | 0.0000 | 0.7647 | 0.6566 | 2 | — |
| 1 | 17 | 16/17 (0.9412) | 0.9412 | 0.9412 | 0.0000 | 0.8824 | 0.7302 | 1 | — |
| 2 | 17 | 17/17 (1.0000) | 1.0000 | 0.8893 | 1.0000 | 1.0000 | 0.8157 | 1 | unsupported:1 |
| 3 | 16 | 15/16 (0.9375) | 0.9375 | 0.9375 | 0.0000 | 0.8750 | 0.7167 | 1 | — |
| 4 | 16 | 14/16 (0.8750) | 0.8750 | 0.8789 | -0.0323 | 0.7500 | 0.6398 | 1 | unclear:1 |

- 5 折 κ：['0.0000', '0.0000', '1.0000', '0.0000', '-0.0323']
- κ 均值 0.1935；样本标准差 0.4510；总体标准差 0.4034；极差 1.0323（min -0.0323 / max 1.0000）
- 全 dev bootstrap 95% κ 可信区间（B=2000，对 83 条重采样）：[-0.0197, 0.6498]

### 混淆矩阵（行=人标，列=判官；分折）

**折 0**

| human \ judge | supported | partial | unsupported | unclear |
|---|---:|---:|---:|---:|
| supported | 15 | 0 | 0 | 0 |
| partial | 2 | 0 | 0 | 0 |
| unsupported | 0 | 0 | 0 | 0 |
| unclear | 0 | 0 | 0 | 0 |

**折 1**

| human \ judge | supported | partial | unsupported | unclear |
|---|---:|---:|---:|---:|
| supported | 16 | 0 | 0 | 0 |
| partial | 1 | 0 | 0 | 0 |
| unsupported | 0 | 0 | 0 | 0 |
| unclear | 0 | 0 | 0 | 0 |

**折 2**

| human \ judge | supported | partial | unsupported | unclear |
|---|---:|---:|---:|---:|
| supported | 16 | 0 | 0 | 0 |
| partial | 0 | 0 | 0 | 0 |
| unsupported | 0 | 0 | 1 | 0 |
| unclear | 0 | 0 | 0 | 0 |

**折 3**

| human \ judge | supported | partial | unsupported | unclear |
|---|---:|---:|---:|---:|
| supported | 15 | 0 | 0 | 0 |
| partial | 1 | 0 | 0 | 0 |
| unsupported | 0 | 0 | 0 | 0 |
| unclear | 0 | 0 | 0 | 0 |

**折 4**

| human \ judge | supported | partial | unsupported | unclear |
|---|---:|---:|---:|---:|
| supported | 14 | 0 | 0 | 1 |
| partial | 1 | 0 | 0 | 0 |
| unsupported | 0 | 0 | 0 | 0 |
| unclear | 0 | 0 | 0 | 0 |

### 最差折（κ 最低）：折 4 

- n=16，agreement=0.8750，κ=-0.0323
- 按 task：{'aioir_001': 1, 'aioir_002': 6, 'aioir_004': 4, 'aioir_005': 4, 'aioir_003': 1}
- 按 mode：{'ledger': 8, 'offline': 1, 'llm': 7}
- 人标分布：{'supported': 15, 'partial': 1}
- minority 条目：x2:report:aioir_005:01

## 6. minority 覆盖（人标 partial/unsupported/unclear）

| 判官 | 折 | 人标 minority | 正确识别 | 漏判 | 漏判明细 |
|---|---:|---:|---:|---:|---|
| A_V2 | 0 | 2 | 2 | 0 | — |
| A_V2 | 1 | 1 | 0 | 1 | exp:offline:aioir_001:03(partial→supported) |
| A_V2 | 2 | 1 | 1 | 0 | — |
| A_V2 | 3 | 1 | 0 | 1 | x2:report:aioir_003:04(partial→supported) |
| A_V2 | 4 | 1 | 1 | 0 | — |
| A_v3 | 0 | 2 | 2 | 0 | — |
| A_v3 | 1 | 1 | 1 | 0 | — |
| A_v3 | 2 | 1 | 1 | 0 | — |
| A_v3 | 3 | 1 | 1 | 0 | — |
| A_v3 | 4 | 1 | 1 | 0 | — |
| B | 0 | 2 | 0 | 2 | exp:ledger:aioir_004:03(partial→supported); x2:report:aioir_004:03(partial→supported) |
| B | 1 | 1 | 0 | 1 | exp:offline:aioir_001:03(partial→supported) |
| B | 2 | 1 | 1 | 0 | — |
| B | 3 | 1 | 0 | 1 | x2:report:aioir_003:04(partial→supported) |
| B | 4 | 1 | 0 | 1 | x2:report:aioir_005:01(partial→supported) |

## 7. 结构性问题检查

- 携带 minority 的来源块共 5 个，分布到各折：{1: 1, 2: 1, 0: 1, 3: 1, 4: 1}
- 各折 minority 按 task 归集：

  - 折 0：{'aioir_004': ['exp:ledger:aioir_004:03', 'x2:report:aioir_004:03']}
  - 折 1：{'aioir_001': ['exp:offline:aioir_001:03']}
  - 折 2：{'aioir_003': ['exp:ledger:aioir_003:10']}
  - 折 3：{'aioir_003': ['x2:report:aioir_003:04']}
  - 折 4：{'aioir_005': ['x2:report:aioir_005:01']}

### 结构性判定

- 折 0 的 2 条 partial 来自同一 evidence 块（exp/x2 跨模式盲重复对），按切分约束必须同折；这是重复样本不跨折泄漏的要求所致，不是把某来源少类人为堆进一折。
- 其余 4 个 minority 块各占一折，task 归集见上表；未发现同一 task 的多条少数类被随机切到同一折。
- 但每折仅 1–2 条 minority，单条漏判即可把该折 κ 压到 0 附近；分折 κ 的离散度主要由少类样本量驱动，而非判官能力差异。

## 8. 结论

- **A_V2**：5 折 κ 均值 0.5273，样本标准差 0.5037，极差 1.0000；最差折 1（κ=0.0000，n=17，minority：exp:offline:aioir_001:03）。 标准差 >0.15，归因于每折仅 1–2 条少数类、单条翻转即大幅移动 κ，不读作模型能力不稳；全 dev bootstrap 95% κ 可信区间 [0.2219, 1.0]（dev 内重采样，非 held-out 区间）。
- **A_v3**：5 折 κ 均值 0.9277，样本标准差 0.1618，极差 0.3617；最差折 1（κ=0.6383，n=17，minority：exp:offline:aioir_001:03）。 标准差 >0.15，归因于每折仅 1–2 条少数类、单条翻转即大幅移动 κ，不读作模型能力不稳；全 dev bootstrap 95% κ 可信区间 [0.6556, 1.0]（dev 内重采样，非 held-out 区间）。
- **B**：5 折 κ 均值 0.1935，样本标准差 0.4510，极差 1.0323；最差折 4（κ=-0.0323，n=16，minority：x2:report:aioir_005:01）。 标准差 >0.15，归因于每折仅 1–2 条少数类、单条翻转即大幅移动 κ，不读作模型能力不稳；全 dev bootstrap 95% κ 可信区间 [-0.0197, 0.6498]（dev 内重采样，非 held-out 区间）。

- 跨判官看，最不稳的判官是 **A_V2**（κ 样本标准差 0.5037）；全局最低折为 **B 折 4**（κ=-0.0323），样本构成为 {'supported': 15, 'partial': 1}，漏判 minority 1 条、supported 误判非 supported 1 条。
- **适用边界**：以上数字只证明“同一批 83 条 dev 内部分折后，判官在各切片上的 agreement/κ 是否稳定”，**无法替代 held-out 泛化评估**；本结果 **不得** 用于门禁放行、跨模型能力排序，**也不得** 据此修改 prompt、人标或任何冻结产物。
- 全 dev bootstrap κ 区间是在 83 条内部重采样得到的 dev 内区间，不是 held-out 置信区间。
- offline 仅 4 条、llm 即旧 35 条；分折切片 n 很小，κ 不具跨样本解释力。
- 任何升级判断需另立 held-out 达标流程。
