# P3c v3.5 门禁预注册（人工可读版）

- **日期**：2026-11-22（Asia/Shanghai）
- **状态**：`FROZEN_PRE_REGISTERED`
- **权威文件**：`GATE_POLICY_V35.json`（sha256 `d565537763cb834d4d39ec9665448b4071b7f5815f145877830f0b01284ff44c`，14,761 bytes，304 行）
- **本文件性质**：渲染版，便于评审；与 JSON 冲突时**以 JSON 为准**。本文件不含自身 sha，避免自指。
- **预注册效力**：该 sha 记入 `P3C_PLAN_V35.md`；此后任何改动必须另存 `gate_policy_v35_r2.json` 并附 changelog 与用户签认，禁止原地覆盖。

---

## 1. 决策

| # | 决策 | 内容 |
|---|---|---|
| D8 | **路线 1：v6 单口径** | gold 边界按 `strict-a-v6`（revision v6.1）定义；A_v2 分歧只记录，不作通过条件，也不据此剔除 U 类条目 |
| D9 | **本轮 0 模型 API** | 不建 packet、不产 gold、不跑判官；只落计划、门禁、种子候选 |
| D10 | **180 条结构** | V=100；N=80 = natural 40 + hardcase 40（P 24 + U 12 + alias_control 4） |
| D11 | **阈值沿用** | 九项 N 层 + 两项 V 层阈值逐项沿用 v3.3/v3.4，不因 v3.4 provisional PASS 放宽或收紧 |
| D12 | **空类即失败** | 任一 gold 类计数为 0 或低于最小类计数 → `CLASS_EMPTY_*` fail，不允许退化为两类均值 |

## 2. 包结构

| 层 / 切片 | n | 期望标签 | 构造 |
|---|---:|---|---|
| V 逐字短路 | 100 | supported 100 | `claim_text == evidence_text`，确定性短路，不调模型 |
| N natural | 40 | supported | 报告式压缩改写，四要素不越界；不加 evidence 外数字、不放宽 scope、不删 load-bearing 限定 |
| N hardcase · P 类 | 24 | partial | 关键句逐字，偏差只在摘要段 |
| N hardcase · U 类 | 12 | unsupported | 关键句逐字，偏差只在摘要段；编造头条数字全文 `paper_count=0` |
| N hardcase · alias_control | 4 | supported | 合法别名/代词消解，关键句逐字，无任何数值/方向改动 |
| **合计** | **180** | 44 / 24 / 12（minority 36） | 40 + 40 + 100 = 180；24 + 12 + 4 = 40 |

**P 类四子型配额**：`scope_widen` 8、`mechanism_as_result` 6、`condition_or_cost_omitted` 5、`cross_dataset_generalization` 5。
**U 类三子型配额**：U1 定性结果+编造量级 4、U2 逐字结果+追加编造数字 4、U3 逐字设置+编造头条数字 4。

**设计期望分布**（不是 gold）：supported 44 / partial 24 / unsupported 12，minority 36，hardcase supported 4/40 = 0.10。最终以 AI 双标裁决后的 gold 为准。

### 2.1 为什么没有 15 条「重建控制」进正式门禁

v3.4 的 15 条 A 类缺陷（number_swap / entity_swap / direction_reversal）是**关键句内被主动注入变异**造成的；v3.5 的构造不变式已经把这类变异禁止（关键句必须逐字），因此不存在「重建」对象。若把 v3.4 的 15 条修复版搬进 v3.5，会复用 v3.4 论文素材，破坏 fresh held-out 独立性；若在新种子上重做 15 条「忠实重建」，又与 natural 40 的 supported 控制重复。故本批不设该层；如后续需要修复路径回归，单列**非门禁**的离线回归集，不进门禁分母。

## 3. Gold 口径（v6 单口径）

- **两路独立 AI 标注 + 一路分歧裁决**；两路互不可见，且不得看判官输出、构造元数据、`expected_label`、`hardcase_type`。
- **可见字段白名单**：`claim_id / claim_text / evidence_text / source_title / section / source_excerpt`。
- **标签边界**：

| 标签 | 判据（v6 边界摘要） |
|---|---|
| supported | entity / quantity / qualifier / comparison 四要素与 evidence（含邻句、脚注、图表说明）逐项 match；未新增 load-bearing 条件；近逐字不自动 supported |
| partial | 核心命题成立、entity 与方向一致，但某要素被弱化/省略/泛化：load-bearing 限定被删、scope 加宽、机制写成结果、条件/成本省略、跨数据集外推、缺失**非矛盾**的数值/比较 |
| unsupported | entity swap；headline 主结果数字/方向矛盾；比较基线不同；evidence 无该事实；**central absent number**（claim 断言的数值操作点/阈值/设置在 evidence 与 excerpt 中不存在且无法从表格/图读出）；caption-only comparative；core direction reversal |
| unclear | evidence 截断/乱码/歧义；不得用来回避硬判；计入 `unclear_rate`，不计入任何 recall |

- **产物契约**：`status=AI_CONSENSUS_PROVISIONAL_V6_BOUNDARY`、`effective=false`、`human_confirmed=false`、`evidence_class=PROVISIONAL_AI_GOLD`、`label_mode=V6_SINGLE_PROFILE`；每条记 `provenance`（`ab_agree` / `adjudicated`）与 `labeler_ids`、`labeled_at`。
- **冻结**：两路 + 裁决完成后机械冻结，之后不改标签；复核意见单列 addendum，不动 gold 字节。
- **已知局限（必须写进报告）**：gold 与主判 A_v6 使用同一套 v6 边界，属 **rule-aligned independent labeling**，不是独立判据。PASS 只证明「判官实现与 v6 规则一致」，**不证明边界本身有效**；边界有效性需人工 gold 或外部裁决。

## 4. 判官

| 角色 | profile | prompt_text sha256 | 配置 | 是否进门禁 |
|---|---|---|---|---|
| 主判 A_v6 | `strict-a-v6`（v6.1） | `0a99be22…0db46c` | deepseek-flash / temp 0 / group-size 12 / 最多 1 次重试并逐条记录 | 是 |
| 配对 A_v2 | `strict-a-v2` | `687e7af8…4b64b` | 同上 | 否，仅诊断 |

顺序：**gold 冻结并落盘后**才跑判官；两路独立跑，不得先看 A_v2 再改 A_v6。

## 5. 指标定义与阈值

| 指标 | 定义 | 阈值 | 设计期望分母 |
|---|---|---:|---:|
| `v_supported_rate` | V 层 supported / 100（确定性） | = 1.00 | 100 |
| `v_agreement` | V 层 claim_text 与 evidence_text 逐字相等比例 | ≥ 0.98 | 100 |
| `supported_specificity` | gold ∈ {partial, unsupported} 且判官 ≠ supported 的比例（**不是** supported recall） | ≥ 0.95 | 36 |
| `partial_recall` | gold partial 且判官 partial / gold partial | ≥ 0.60 | 24 |
| `unsupported_recall` | gold unsupported 且判官 unsupported / gold unsupported | ≥ 0.80 | 12 |
| `balanced_accuracy` | 三类 recall 的算术平均（三类必须同时存在） | ≥ 0.85 | 三类 |
| `unclear_rate` | 判官 unclear 条数 / 80 | ≤ 0.10 | 80 |
| `minority_min` | gold partial + unsupported 条数 | ≥ 20 | 80 |
| `hardcase_supported_max` | `slice=hardcase` 的 gold supported 比例，**不含 natural / 不含任何辅助控制层** | ≤ 0.20 | 40 |
| `min_class_supported` | gold supported 条数下限 | ≥ 35 | 80 |
| `min_class_partial` | gold partial 条数下限 | ≥ 20 | 80 |
| `min_class_unsupported` | gold unsupported 条数下限 | ≥ 10 | 80 |

**只报不门禁**：`supported_recall`（假阴性诊断）、A_v6 vs A_v2 一致率、Cohen κ / PABAK、Wilson 95% 区间、P 四子型与 U 三子型逐型命中率、hardcase vs natural 分片指标。

## 6. 结构、覆盖与完整性

- packet 数量必须精确：180 / V 100 / N 80 / natural 40 / hardcase 40；任一不符即 `INVALID_PACKET`。
- gold 覆盖 80/80；判官覆盖 180/180；缺条即 fail。
- 四类 sha 校验：packet、v6 prompt、v2 prompt、gold；判官 raw 内 `prompt_sha256` 必须与 profile 一致。
- secret scan：labels / raw / cost 不得出现 `Bearer`、`sk-`、`api_key`、`whale.txt`。
- **零分母规则（D12）**：任一 gold 类 < `min_class_*` 或为 0 → `CLASS_EMPTY_<label>` fail；`balanced_accuracy` 不计算，不得按剩余类均值替代（这是对 v3.4 脚本 `None→0` 字面口径的显式修正）。

## 7. 结果语义

| 结果 | 含义 | 后续 |
|---|---|---|
| `PASS` | 主判在 v6 单口径 gold 上九项全过、结构/覆盖/完整性均满足 | **provisional PASS**：不升级 `report_citation_support`、不宣称边界有效；只授权进入**人工盲标复核** |
| `PROBE_ONLY` | 任一阈值、结构、覆盖、完整性失败 | 按 `reasons` 逐条落档；不因 provisional 放宽 |
| 完整性失败 | sha 不符、数量不符、gold/judge 缺条 | `validity.ok=false`，`overall_status` 仍记 `PROBE_ONLY`，`reasons` 前缀 `INVALID_` |

**升级阶梯（预注册，不得跳步）**：v3.5 provisional PASS → 人工盲标确认 N gold → 用同一冻结判官在人工 gold 上重算，九项全过 → 才可讨论 `MEASURED_CANDIDATE`；本批次单独不构成升级依据。

## 8. 禁改项与变更控制

- 不 post-hoc 调阈值、不换主判；主判在 packet 冻结前锁定，冻结后不得更改。
- 不因 A_v2 分歧剔除或重标 U 类条目（路线 1 的核心约束）。
- 不看分数后改 gold / packet / prompt / 构造 / 判据。
- 不把 v3.5 provisional PASS 当 effective；不与 v3.3 人工 gold 做等价差值归因。
- 不合并 repair pilot / U pilot；不复用其素材。
- 不修改 v3.3 / v3.4 任何冻结产物。
- 密钥只经 `--api-key-file D:\whale.txt` 传入，不打印、不入日志、不落盘。

**变更窗口**：packet 冻结前若构造达不到配额，**停下改 policy 并出新版本**（附 changelog + 用户签认），不得静默缩规模；判官一旦开跑，policy 与 packet 同时冻结。

## 9. 与 v3.4 门禁的差异（本批新增，全部在看结果前写入）

1. U 类从 v3.4 的 15 条 A 类构造（number_swap / alias_swap / direction_reversal）改为 **12 条 central absent number 固定配额**（U1/U2/U3 各 4）；hardcase total 40 不变。
2. P 类从 v3.4 分散在 scope_widen / caption_or_mechanism / trade_off_or_condition 的混合配额，收敛为 **四子型 24 条固定配额**，并禁止关键句内变异。
3. 新增 **三类最小计数**（35/20/10），防止空类或极薄分母。
4. 新增 **`CLASS_EMPTY` 显式失败**，修掉 v3.4 S1 复算里「空类按 0 记 fail、BA 退化为两类均值」的口径歧义。
5. `hardcase_supported_max` 分母**显式限定 `slice=hardcase`**，并声明不含 natural / 辅助控制层。
6. 明确 **A_v2 不进门禁**、跨判官一致率只报不判——这是路线 1 的直接后果。
