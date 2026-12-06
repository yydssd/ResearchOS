# P5 claim hygiene：表格行与“增益/绝对值”混用（2026-12-05）

> 目的：解释为什么当前 20 篇留出集上的 P5 判定数从 1,876 降到 30（hygiene
> 过滤），再因补回 dB 增益的 PSNR 指标升到 54，因“跨任务平均”成为可比
> 条件升到 100，因数据集列表可读升到 104（都是覆盖缺口补齐，不是放宽门槛）。
> 104 条里 70 条是范围差异（其中 47 条涉及一侧是跨任务平均），31 条互补，
> 3 条证据不足，`EXPERIMENTAL` 与 `TRUE` 仍是 0；`contradiction_recall` 仍不能测。
> 所有数字都在同一份 `.holdout_cache/` 20 篇缓存上、用当前代码重跑得到；
> 不是对 `docs/evaluation/2026-11-13-p5-contradiction.md` 历史数字的改写。

## 1. 三个版本的同一语料对照

| 版本 | claims | supported | assessments | SCOPE | COMPLEM | EXPERIM | INSUFF | TRUE |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 过滤前 | 3,015 | 2,917 | 1,876 | 844 | 3 | 13 | 1,016 | 0 |
| 只过滤表格行 | 2,282 | 2,184 | 23 | 13 | 3 | 2 | 5 | 0 |
| 再区分 delta/绝对值 | 2,282 | 2,184 | 23 | 13 | 3 | 0 | 7 | 0 |
| 再加结果句门槛 | 2,282 | 2,184 | 13 | 5 | 3 | 0 | 5 | 0 |
| 再合并 LaTeX 重复 | 2,281 | 2,183 | 11 | 4 | 2 | 0 | 5 | 0 |
| 再把排名句算结果 | 2,281 | 2,183 | 10 | 4 | 2 | 0 | 4 | 0 |
| 修正 RealRain/SOTS 归属 | 2,281 | 2,183 | 21 | 7 | 11 | 0 | 3 | 0 |
| 局部数据集继承 | 2,281 | 2,183 | 27 | 9 | 16 | 0 | 2 | 0 |
| 枚举增益归属 + baseline | 2,281 | 2,183 | 30 | 12 | 17 | 0 | 1 | 0 |
| 消融臂条件 + 比较级方向 | 2,281 | 2,183 | 30 | 12 | 18 | 0 | 0 | 0 |
| dB 指标推断 + 未解析消融臂守卫（§2.11） | 2,281 | 2,183 | 54 | 22 | 31 | 0 | 1 | 0 |
| 跨任务平均成条件 + 跳过归因 + 勾选矩阵行（§2.12） | 2,276 | 2,178 | 100 | 69 | 30 | 0 | 1 | 0 |
| 数据集列表 + 指标不交集守卫（§2.13） | 2,268 | 2,170 | 104 | 70 | 31 | 0 | 3 | 0 |
| 逐数据集值列表（§2.14） | 2,268 | 2,170 | 104 | 70 | 31 | 0 | 3 | 0 |
| 设置级数字 + 增益区间（§2.15） | 2,268 | 2,170 | 102 | 68 | 31 | 0 | 3 | 0 |
| 指标值按逗号单元格绑定（§2.16） | 2,268 | 2,170 | 102 | 68 | 31 | 0 | 3 | 0 |
| 指标 respectively 列表 + 表号守卫（§2.17） | 2,268 | 2,170 | 102 | 68 | 31 | 0 | 3 | 0 |

§2.18 改的是报告层的 `classify_claim`（表格行判定），不参与 claim 抽取与配对，
所以这 20 篇的上述计数不变；它的收益在五题基准的报告事实覆盖（12/15 → 13/15）。

过滤前有 733 条（24.3%）claim 是 HTML 表格被压平后的 TEXT 行，例如：

```text
Restormer | Column 1 29.37 | Snow PSNR 0.881 | Snow SSIM 29.22 | ...
```

它们带着 PSNR/SSIM、列标签和大量数字，进入 claim ledger 后又被 P5 当作
可比事实，制造了 1,876 条判定中的绝大多数。`EvidenceType.TABLE` 检查没有
覆盖这种“先被 HTML loader 压成 TEXT”的行。

## 2. 两个修复

### 2.1 表格行的文本形态也过滤

`claim_builder.py` 新增 `_looks_like_table_row()`：重复的 `Column N`，或至少
两个 `|` 加两个指标名，或至少三个 `|` 加一个指标名和三个数字，视为表格行。
prose 句子即使带一个 `|` 和一个指标也保留。

回归：`tests/unit/test_table_claims.py` 新增 TEXT 表格行与单竖线 prose 两条。

### 2.2 “提升 0.30 dB”不再存成“PSNR=0.30”

`quantitative.py` 的 metric pass 原来把 `improves PSNR by 0.30 dB` 的 0.30
存成绝对 PSNR 值。P5 随后拿它和 `achieves 27.54 dB PSNR` 比较，判成
`EXPERIMENTAL_INCOMPATIBILITY`。现在数字紧跟 `by/of` 或附近有 gain 词时，
写入 `delta` 而不是 `value`；`claims.py` 的 bucket 写成 `psnr_delta=0.30`，
与 `psnr=27.54` 分开。`assess_pair()` 只在两侧 bucket 的 measure 有交集时
才比较数值，否则给 `INSUFFICIENT_EVIDENCE`，不再把“增益 vs 绝对值”当冲突。

回归：`tests/unit/test_quantitative.py`、`tests/unit/test_contradiction_cascade.py`。

### 2.3 数字提取的三个守卫

同一轮还修了三类把“非数值”当成结果的错误：

- `30.3730.37` 这种 HTML/MathML 重复数字先折叠成 `30.37`，不再切成两个分数。
- `[63]` 这种引用编号不再被当作 PSNR/SSIM 的值；`Rain100L` 里的 `100`
  也不再被当作指标值。
- `PSNR of 30.59` 是绝对值，不是增益；只有 `by 0.42`、`gain of 0.44` 或
  `0.42 dB improvement` 才写 `delta`。

这三条一起把 review pack 里此前出现的 `psnr=63.0`、`psnr=100.0`、`psnr_delta=30.59`
清掉。回归在 `tests/unit/test_quantitative.py`。

### 2.4 不把 meta/方法句当结果句配对

`In tables, the best and second-best scores ... are highlighted` 和
`We report PSNR on benchmark datasets ...` 没有方向、也没有数值，却能从章节
scope 继承 dataset，再和一条真实结果句配成 `SCOPE_DIFFERENCE`。`pair_candidates`
现在要求两侧都是结果句：每一侧都必须有方向、数值 bucket 或排名
（`best/highest/second-best`），且不是 `In tables / We report / We use` 这类
meta 句；否则记入 `skipped_non_result`。

同一语料上：候选对 3,959 → 556，跳过 non-result 3,292；判定 23 → 10
（4 scope / 2 complementary / 4 insufficient / 0 experimental）。

### 2.5 同一句的 LaTeX 重复不再拆成两条 claim

`On Urban100 ... σ=25\sigma=25` 与 `... σ=25` 是同一句的 HTML/MathML 双份
渲染。显示文本保留原文（便于回查），但 identity 提取前先把 `\sigma` 归一为
`σ`、去掉简单花括号、折叠重复小数和 `σ=25`/`5×5` 重复 token。两边的
condition 现在都读 25，P4 合并成一条，P5 不再把它们配成
`SCOPE_DIFFERENCE`。语料上只合并了 1 条，但正是 review pack 里 CP-08
的重复对。

回归：`tests/unit/test_claim_identity.py`。

### 2.6 RealRain/SOTS 不再被 SIDD 继承覆盖

`RealRain-1k-L`、`SOTS-Indoor/Outdoor` 原先不在 dataset lexicon 里。
`On the RealRain-1k-L dataset, MLMIR achieves ...` 于是把 `RealRain-1k-L`
当成 subject（它有 inner caps 和数字），又把章节里先出现的 `SIDD` 继承成
dataset。结果同一句的 key 是
`realrain-1k-l|...|sidd|...`，P5 无法把它和真正的 `MLMIR` 结果句配对。

修法：

- lexicon 增加 `RealRain-1k-L/H`、`SOTS-Indoor/Outdoor`，并加入共享的
  `datasets_in()`：同名子串只保留最长变体，`RealRain-1k-L` 不会再同时
  匹配 `RealRain-1k`。
- claim identity、section scope、quantitative 三处都用这个函数；句子显式
  命名数据集时优先于 scope 继承。
- 回归：`tests/unit/test_claim_identity.py` 的
  `test_a_dataset_name_is_not_the_subject`、`test_an_explicit_dataset_wins...`。

效果：显式 RealRain 句现在 key 为
`mlmir|image restoration|realrain-1k-l|...`，`claims with a dataset`
180 → 187。P5 判定 10 → 21：多出的 11 条是同一方法跨数据集的对
（RealRain/SOTS/SIDD/Urban100），此前因为 dataset 被当成 subject 而根本
不会配对；它们主要是 `COMPLEMENTARY`，不是新增真矛盾。

### 2.7 数据集按最近一句继承，不按整节首个数据集

`On the CBSD68 dataset ... At σ=100 ... 20.71 dB` 的 20.71 是 CBSD68
的结果；下一句才是 `On the Urban100 dataset ... 21.58 dB`。但 section scope
只保留本节第一个数据集（Urban100），于是 20.71 被标成 Urban100，P5 把它
和 21.58 配成“同范围两个值”，差点当成实验冲突。

`scope.datasets_for_offset()` 现在从当前 chunk 中、证据字符位置之前的句子
序列里取最近一次显式数据集；`extract_identity()` 的优先级是：

1. 当前句显式命名的数据集；
2. 当前段落最近一句的数据集；
3. section scope。

只回溯当前段落，遇到空行就重置。lexicon 同时补了 `CBSD68`。

效果：`claims with a dataset` 187 → 189；候选对 601 → 619；判定 21 → 27
（9 scope / 16 complementary / 2 insufficient / 0 experimental / 0 true）。
CP-05 从假的 `EXPERIMENTAL_INCOMPATIBILITY` 回到 `INSUFFICIENT_EVIDENCE`
（另一侧没有方向），这是这一轮的主要收益：先不制造假冲突。

回归：`tests/unit/test_claim_identity.py` 的
`test_dataset_inherits_from_the_nearest_sentence_not_the_section` 和
`test_local_dataset_beats_section_scope_but_not_the_sentence`。

### 2.8 一侧只排名、但同范围数值冲突

若两侧都有数值、bucket 的 measure 有交集但值不同，且至少一侧有方向，
cascade 给 `EXPERIMENTAL_INCOMPATIBILITY`；两侧都没有方向时仍给
`INSUFFICIENT_EVIDENCE`。这条规则保留，用于以后的真实表内冲突；在修好
2.7 的局部数据集继承后，当前 20 篇上没有触发。

回归：`tests/unit/test_contradiction_cascade.py` 的
`test_same_scope_with_different_values_is_a_conflict_even_without_direction`。

### 2.9 枚举增益按数据集归属，baseline 不再被章节继承掩盖

CP-15（2503.17915）暴露了三个叠加的确定性缺陷：

1. **枚举增益只取第一个数。** `on Rain100L, SOTS, GoPro, and LOL ...
   improvements of 2.58 dB, 5.64 dB, 1.04 dB, and 2.12 dB` 是四个数据集各一个
   增益。旧 delta pass 只 `search` 第一个匹配，把 Rain100L 的 2.58 当成整句
   （四个数据集）的增益，另外三个数被静默丢弃。现在当“数据集个数 == 增益个数
   且都出现在第一个数之前”时按顺序 zip，每个数据集一行；个数不匹配则退回
   保守的单值读法，不猜归属。
2. **远离指标词的 delta 没有 metric。** 指标 pass 要求数字紧邻指标词，枚举列表
   离 `PSNR` 很远，于是 delta 存成 `metric=None`（bucket `dB:2.58`）。现在若
   全句只出现一个指标词，就把它附给 delta（`psnr_delta=2.58`）；两个指标词则
   保持 None，不猜。
3. **baseline 被章节继承掩盖。** `over the previous best model, IDR [65]` 里
   `over` 和 `IDR` 之间隔着冠词、限定词和通用名词，旧 `_BASELINE` 要求大写名字
   紧跟连接词，于是 baseline 缺失、继承了章节的 `airnet`。另一句 `over AirNet`
   的 baseline 是 airnet——两句其实比的是不同方法，却被当成同 baseline。现在
   连接词后允许跳过 `the/a/an`、`previous/prior/best/strongest/latest/SOTA`、
   `model/method/approach/...`（可带逗号），再捕获大写名字；`compared with the
   baseline` 这种没有名字的仍不匹配。

配套：lexicon 补 bare `SOTS`（`datasets_in` 的最长匹配仍保证 `SOTS-Indoor`
优先）；`_buckets` 在一句给出多个数据集的行时给 bucket 加 `@dataset` 标签
（`psnr_delta@rain100l=2.58`），使“按数据集的增益”不会和“无范围的平均增益”
在 P5 里被当成同一 measure 比较。

效果：CP-15 从 `INSUFFICIENT_EVIDENCE`（measure 不匹配的假象）变为
`COMPLEMENTARY`（同向、baseline 不同）。`claims with a dataset` 189 → 197；
候选对 619 → 631；判定 27 → 30（12 scope / 17 complementary / 1 insufficient /
0 experimental / 0 true）。剩下的 1 条 insufficient 是同一论文两个 ablation
臂（Gaussian 5×5 vs “this strategy”），条件提取还分不清实验臂，保守地不判冲突。

回归：`tests/unit/test_quantitative.py` 的
`test_enumerated_gains_are_zipped_onto_their_datasets`、
`test_enumeration_zip_requires_matching_counts`、
`test_a_single_named_metric_is_attached_to_a_far_delta`；
`tests/unit/test_claim_conditions.py` 的
`test_baseline_skips_article_qualifiers_and_generic_noun`；
`tests/unit/test_claim_identity.py` 的
`test_enumerated_per_dataset_buckets_are_tagged`。

### 2.10 消融臂按条件分开，比较级方向不再丢

CP-07（2403.14614，AdaIR）是同一论文的两个消融臂：A 句
`when we switch to the Gaussian filter of size 5×5 ... 30.22 dB`，B 句
`This strategy provides PSNR of 30.59 ... 0.65 dB lower than our method`
（average pooling 臂）。两句 subject 都是 `self`、dataset/metric 相同、
继承的 condition 也相同，于是被当成同范围比较。

两个叠加缺陷：

1. **消融臂没有条件归属。** 句子显式 `switch to X` 命名了一个实验臂，但
   condition 提取没有这一维，两臂继承同一章节 setup，看起来可比。新增
   `arm` 条件，只从窄模式 `switch(es/ed/ing) to X` 提取（语料里仅 2 处命中，
   都是真实消融臂；`rather than`/`instead of` 有 41 处但多是方法描述，
   不用，避免过度触发）。`arm` 是**句子局部**条件：`scope.py` 的
   `_LOCAL_KINDS` 把它排除在章节继承之外，否则一个臂会污染整节、反而抹掉
   臂间差异。A 有 `arm=gaussian filter of size 5×5`，B 是 anaphora（`This
   strategy`）没有显式臂 → 条件不同 → `SCOPE_DIFFERENCE`，不再误判同范围。
2. **比较级方向丢失。** `0.65 dB lower than our method` 是明确的 DOWN 比较，
   但旧方向词表只认 `lowers/lowered/lowering` 动词，不认 `lower than`。
   新增 `lower/higher/worse/better than`、`superior to` 比较级，并按指标侧
   判定：lower PSNR 是 DOWN，lower error 是 UP。`the lower layers` 这种
   形容词（无 than）不受影响。

**为什么必须一起修**：只补方向会把 B 标成 DOWN，而 A 无方向、两臂又被当成
同范围，于是触发 2.8 的“同范围数值冲突”分支，把 30.22 vs 30.59 误判成
`EXPERIMENTAL_INCOMPATIBILITY`——一个假冲突。先有 `arm` 条件把两臂分开，
conditions-differ 分支在数值比较之前命中，方向修复才安全。

效果：DOWN claim 23 → 28；CP-07 从 `INSUFFICIENT_EVIDENCE` 变为
`SCOPE_DIFFERENCE`；判定仍 30（12 scope / 18 complementary / 0 insufficient /
0 experimental / 0 true），**没有新增假冲突**。

回归：`tests/unit/test_claim_conditions.py` 的
`test_ablation_arm_is_extracted_from_switch_to`、
`test_method_prose_contrast_is_not_an_arm`；`tests/unit/test_scope.py` 的
`test_ablation_arm_is_not_inherited_across_the_section`；
`tests/unit/test_claim_direction.py` 的
`test_comparative_lower_than_quality_is_down` 等四条。

### 2.11 dB 增益补回 PSNR 指标，未解析消融臂不产假冲突

外部审验的 `skipped_missing_metric` 缺口：大量结果句只写“2.27 dB gain over
PromptIR”，不写 PSNR。指标词表扫描找不到 metric，quantitative 行存成
`metric=None`、bucket `dB:2.27`，于是 P5 以“缺指标”跳过——尽管 dB 在图像
复原里就是 PSNR 的单位（SSIM/LPIPS 无量纲）。

修两处：

1. `quantitative._delta_facts`：当**零个**指标词被命名且增益单位是 dB 时，
   推断 `metric=PSNR`；命名两个指标仍保持 None（歧义不猜）。删除被内联取代
   的 `_single_metric`。
2. `claims.extract_identity`：把 quantitative 行的 metric 折进 identity 的
   metric 槽（仅限已知 prose 词表，表-only 标签如 Runtime 不泄漏）。否则
   即使行里推断出 PSNR，文本扫描仍使 metric 槽为空。

效果：带 metric 的 claim 159 → 204；`skipped_missing_metric` 22 → 7；判定
30 → 54（22 scope / 31 complementary / 1 insufficient）。

**但这暴露了一个假冲突**：AdaIR Table 9 的两个消融臂——A“`This ablation
result ... drop from 30.52 dB to 29.29 dB`”（input-embedding 臂）与 B
“`This strategy provides PSNR of 30.59`”（average-pooling 臂）——补回 PSNR
后都成了 `psnr` 绝对值、同 dataset/condition/方向 DOWN，被当成同范围，
29.29 vs 30.59 误判 `EXPERIMENTAL_INCOMPATIBILITY`。两臂的 `switch to` 信号
都在**前一句**，本句是 anaphora，没有显式 `arm` 条件（用户已否决共指消解）。

守卫（与“缺失条件绝不读作一致”同源）：句子以指示性消融 anaphora 开头
（`This ablation/strategy/variant/result/design/approach/configuration`）即
视为**臂指代未解析**。在 EXPERIMENTAL 与 TRUE 分支前，若任一侧未解析，降级
为 `INSUFFICIENT_EVIDENCE`（“cannot confirm the same arm”），不产假冲突。
方法 prose（“This design leverages ...”）无值 bucket，到不了冲突分支，守卫
只作用于消融结果句。

效果：那 1 个假 EXPERIMENTAL 变为 INSUFFICIENT；最终 54 判定 = 22 scope /
31 complementary / 1 insufficient / **0 experimental / 0 true**。

回归：`tests/unit/test_quantitative.py` 的
`test_delta_value_without_metric_is_captured`（改断言 metric=PSNR）、
`test_two_named_metrics_leave_a_db_gain_ambiguous`；
`tests/unit/test_claim_identity.py` 的
`test_inferred_psnr_metric_fills_the_identity_metric_slot`、
`test_a_table_only_metric_label_does_not_leak_into_prose_identity`；
`tests/unit/test_contradiction_cascade.py` 的
`test_unresolved_ablation_anaphora_cannot_form_a_value_conflict`、
`test_named_scope_value_conflict_is_still_experimental`（守卫不过度触发）。

### 2.12 跨任务平均成 scope，跳过原因不再全算“缺数据集”

外部审验并列了两处“不判”的账：`skipped_missing_dataset` 590 对里混着
“一侧是跨任务平均”“两边都没有基准或指标”；以及剩下 7 对“有指标没基准”的
局部归属不明。查下来是同一个根因——`assess_pair` 只认 dataset 作 scope，
而 memo 把所有非判定都记成一个桶。

**（1）`aggregate=mean` 条件。** `conditions._AGGREGATE` 识别
`averaged? across/over`、`averaging across/over`、`on average`、
`average (psnr|ssim|score|performance|improvement|gain)` → `aggregate=mean`，
并按句局部处理（`_LOCAL_KINDS` 加入 `"aggregate"`，不随章节继承）。已验证
`average pooling`（消融臂名）与 “an average of 800 images”（样本量）不触发。

**（2）判据放宽到“两侧都有 scope”，平均绝不进冲突分支。** 门槛从“两侧都要
dataset”改成“两侧都要 dataset **或** aggregate，且两侧都要 metric”；
`aggregate` 分支放在 dataset 比较**之前**，恒返回 `SCOPE_DIFFERENCE`
（“side A reports an average over tasks/settings, not a single benchmark”），
结构上到不了 `EXPERIMENTAL`/`TRUE`。同时把 `pair_candidates` 的 self 预过滤
改成同一口径，否则“句子有没有点名方法”会决定一张平均句是否被比较。

**（3）跳过原因四分。** 旧分支把“缺数据集”“缺指标”“两者都缺”全折进
`skipped_missing_dataset`。新顺序：有 aggregate → `skipped_aggregate`；
两边都没有 scope → `skipped_missing_scope`；缺数据集 → `skipped_missing_dataset`；
否则 `skipped_missing_metric`。memo 的 `reasons` 与 supervisor 事件同步增记，
非互补段前加一行“N of M pair(s) differ only because one side reports an average”。

**（4）勾选矩阵行收紧。** §2.1 的文本表格规则漏掉一种行：

```text
D | Deform ✓ | Deg-Cond ✓ | Seam ✓ | TTD × | PSNR 28.25 | Grid Score 38.7.
```

它只有一个指标、两个数字，不满足旧的“两管道+两指标”或“三管道+三数字”规则，
却带着 PSNR 与兄弟行配对。新增“有 `✓`/`✗` 且至少两个标记 + 至少一个管道”。
第一版把 `×` 也算标记，结果把 `We use a 5×5 and a 7×7 kernel | ...` 这种算术
句判成表格行（0 条 claim），所以标记必须含 `✓`/`✗`，`×` 单独不算；另加
“≥2 管道且 ≥2 标记”覆盖全 `×` 的行（`2) | GatedDA | PSNR ... (a) | Skip-Split × | Fusion ×`）。

效果：

- claims 2,281 → 2,276（supported 2,178），多滤掉 5 条勾选矩阵行；
- `skipped_missing_dataset` 21 → **15**（这 15 对确实没点名基准，如
  “For ACL, the replacement yields ... 32.78 → 33.99 dB”“on a unified illumination
  correction benchmark”；`skipped_missing_metric` 5、`skipped_missing_scope` 391、
  `skipped_aggregate` 609）；
- 判定 54 → **100** = 69 scope / 30 complementary / 1 insufficient /
  **0 experimental / 0 true**。新增 47 条全是 average 相关（30 条 average-vs-benchmark、
  17 条两侧都是平均），1 条原 complementary 因一侧被判为 average 改判 scope。

`skipped_aggregate` 609 远大于 47，是因为 self 预过滤把一整张平均句从与组内
几十条兄弟句的配对里移除，计数按“被拦下的对”算；它不能当“证据量”读。

回归：`tests/unit/test_claim_conditions.py`（aggregate 2 条）、
`tests/unit/test_scope.py`（aggregate 不继承）、
`tests/unit/test_contradiction_assessor.py`（跳过归因、average-vs-benchmark 判定）、
`tests/unit/test_contradiction_cascade.py`（average 侧永不冲突）、
`tests/unit/test_memo_contradictions.py`（汇总行）、
`tests/unit/test_table_claims.py`（勾选矩阵行 + `5×5` 反例）。

### 2.13 “on A, B, and C datasets”：数据集列表，以及指标不交集的守卫

上一节留下了 15 对“有指标、没基准”。其中一类不是“句子真没写基准”，而是基准
写成了枚举并被词表漏掉：

```text
DVANet improves the PSNR by 0.87 dB, 0.55 dB, and 0.22 dB on the CSD, SRRS,
and Snow100K datasets, respectively.
```

三条都落在图像复原词表之外（CSD、SRRS 不在 `DATASETS`），于是整句无 dataset。
同时 `LOL-v2-Real`/`LOL-v2-Syn` 只命中词表里的 `LOL`，**把 LOL-v2 的数字记到
LOL 名下**——这既是漏召回也是精度错误。

修法不是无限扩词表，而是承认“紧贴在 datasets/benchmarks 名词前的专名列表就是
作者在命名基准”：

1. `lexicon._DATASET_LIST`：`on|over|across (the)? <A...> (and/`,` <B...>)
   datasets?|benchmarks?`，每个名称必须以大写字母开头；停用词表挡掉
   `three datasets`、`these datasets`、`our datasets`。任务名（`deraining and
   desnowing datasets`）是小写，天然不命中。
2. 收获的名字存小写（保持作者拼写），并与词表名按不区分大小写合并、仍走
   “最具体变体”规则——`lol` 被 `lol-v2-real` 吸收，不再冒充 LOL。
3. `assess_pair` 的数据集比较改为不区分大小写（词表名保留 `SIDD` 这种展示
   大小写，收获名是小写）。

这也让一个旧的假 EXPERIMENTAL 浮出来：DVANet 的
“Compared with the best competing methods … PSNR 0.87/0.55/0.22 dB on CSD, SRRS,
Snow100K” 与 “In terms of SSIM, DVANet also achieves the best or near-best
performance” 现在都带数据集，走到“metric 不交集”分支，被记为
`EXPERIMENTAL_INCOMPATIBILITY`。但后者**没有任何数值**——没有可“不相容”的数字。
分支收紧为：metric 不交集时，只有两侧都带 value bucket 才是 EXPERIMENTAL
（保持 README 的“或 metric 无交集”定义），否则 `INSUFFICIENT_EVIDENCE`。
夹具 p08 的期望随之从 EXPERIMENTAL 改为 INSUFFICIENT，并在 `notes` 里写明
原因（这是规则细化，不是为了让夹具变绿）。

效果（同一份 20 篇缓存）：

- 带 dataset 的 claim **197 → 345**（9.0% → 15.9%）；claim 2,276 → 2,268，
  净减 8 条是身份里新增数据集段后重复句被合并（merge gate 61 → 94）；
- `skipped_missing_dataset` 15 → **11**、`skipped_missing_scope` 391 → 376；
  `skipped_missing_metric` 5 → 12（更多对被判为“有基准但缺指标”，符合预期）；
- 判定 100 → **104** = 70 scope / 31 complementary / 3 insufficient /
  **0 experimental / 0 true**。

回归：`tests/unit/test_lexicon.py`（7 条：词表名、枚举列表、LOL-v2 不塌回 LOL、
跨领域基准、任务名不命中、计数不命中、词表与收获名不重复）；
`tests/unit/test_contradiction_cascade.py` 的
`test_metrics_without_overlap_need_a_value_on_both_sides`；
`tests/unit/test_evaluate_contradiction.py`（p08 新标签）。

### 2.14 一条句子三个数：值按数据集拆开，不再“0.87 覆盖三榜”

§2.13 让 `CSD, SRRS, Snow100K` 成为 scope，但同一句的数值仍是**一条**：

```text
DVANet improves the PSNR by 0.87 dB, 0.55 dB, and 0.22 dB on the CSD, SRRS,
and Snow100K datasets, respectively.
```

旧读法只留第一组（`dataset=CSD, delta=0.87`），而 claim 的文本与数据集槽仍
写着三个基准——于是台账变成“在 CSD、SRRS、Snow100K 上提升 0.87 dB”，
后两个数字被静默丢掉。`_delta_facts` 的 zip 只支持“数据集在前、数值在后”：

```text
on Rain100L, SOTS, GoPro, and LOL … improvements of 2.58, 5.64, 1.04, 2.12 dB
```

对“数值在前、`respectively`”这一半句法完全没有覆盖。

修法是一处前置的 `_enumerated_facts`：数值 ≥2、每个值自带单位、数据集数量
与数值数量相等、且“全部在第一个值之前”或“全部在最后一个值之后”时，按顺序
一一配对；指标必须唯一命名（零个命名且单位是 dB 时按 PSNR）。任一条件不满足
就退回原来的单值读法——配错比缺一条更糟。

另外两处配套：

1. `_ordered_datasets` 现在也按 `datasets` 名词收词表外的名字（CSD/SRRS/
   Snow100K 没有策展条目），并按小写去重，否则同一句会数出两倍数据集、
   数量对不上而拒绝 zip。
2. `_bucket_keys` 在比较测量种类时剥掉 `@dataset` 后缀。带标签的
   `psnr_delta@csd=0.87` 与不带标签的 `psnr_delta=0.5` 是同一个测量；数据集
   维度在更早的分支已经比过。不剥会把“同范围不同值”降级成
   “用了不同的测量”（这是标签机制引入时就埋下的，只是此前没有触发）。

效果用身份键看，不用判定数看：

```text
before  dvanet|image restoration|csd,snow100k,srrs|psnr|UP||psnr_delta=0.87
after   dvanet|image restoration|csd,snow100k,srrs|psnr|UP||psnr_delta@csd=0.87;
        psnr_delta@snow100k=0.22;psnr_delta@srrs=0.55
```

留出集上的 claims / 判定数**不变**（2,268 / 104），这是正确结果：缺陷在
**单条 claim 内部**，不在配对层。带 ≥2 个逐数据集 bucket 的 claim 从 0 条
变成 2 条（DVANet 三值、FIT 三值）。

回归：`tests/unit/test_quantitative.py` 的
`test_values_before_the_dataset_list_are_zipped_in_order`、
`test_an_enumeration_with_mismatched_counts_keeps_one_row`（以及原有的
`test_enumerated_gains_are_zipped_onto_their_datasets` 仍绿）；
`tests/unit/test_contradiction_cascade.py` 的
`test_a_per_dataset_bucket_is_comparable_with_an_untagged_one`。

### 2.15 数值属于“设置”而不是“基准”，区间增益也不是测量值

§2.14 的 zip 有一个致命前提没校验：数字得真的**属于**那些基准。FIT（2608.06832）
的一句把这个前提破了：

```text
On five standard benchmarks (BSD68, Rain100L, SOTS, GoPro, and LOLv1), FIT
achieves 30.72 dB average PSNR on the five-degradation setting and 32.83 dB on
the three-degradation setting, outperforming recent methods by +0.5∼1.1 dB.
```

三个数字、三个（可匹配的）基准名，计数刚好相等，于是被 zip 成
`psnr@rain100l=30.72; psnr@sots=32.83; psnr@gopro=1.1`。实际上：

- 30.72 / 32.83 是**设置**（五退化 / 三退化）上的平均分，不是任何单个基准的分；
- 1.1 是增益区间 `+0.5∼1.1 dB` 的上界，连“测量值”都不是。

三处收紧：

1. **连续性**：列表里相邻数值之间的文本不得超过 24 字符。“0.87 dB, 0.55 dB,
   and 0.22 dB”是列表；“30.72 dB average PSNR on the five-degradation setting
   and 32.83 dB”是句子，拒绝 zip。
2. **区间不是值**：数值紧邻 `∼`/`~`/`–`/`—`/`to` 时视为上下界，不进入 zip、
   也不进 `_delta_facts`。但 `from 30.52 dB to 29.29 dB` 是合法的“前后分数”，
   `_RANGE_RE` 已经解释它，守卫对它放行——否则 AdaIR Table 9 那句会整条丢值。
3. **平均不挂单基准**：句子里出现 `average PSNR`/`averaged over|across` 且命中
   ≥2 个基准时，行的 `dataset` 置空。平均分不是任何一个榜的分数。

效果：

- 该句不再产出 `psnr@gopro=1.1`，只留 `psnr=30.72`（`aggregate=mean` 仍在，
  P5 只会给范围差异，不会拿去和单基准数字比）；
- `claims with a metric` 199 → **192**：7 条 claim 唯一的“数值”其实是区间上界，
  现在没有可比值，退出 P5 是对的；
- 判定 104 → **102**（68 scope / 31 互补 / 3 不足 / 0 实验 / 0 真矛盾）；
  少掉的两对都是和“improves by 0.48–0.57 dB”配的对——有界增益没有点估计，
  本来就不该判；
- `skipped_missing_dataset` 11 → **5**、`skipped_missing_scope` 376 → 382。

回归：`tests/unit/test_quantitative.py` 的
`test_a_per_setting_number_is_not_zipped_onto_a_benchmark_list`、
`test_a_gain_span_is_not_read_as_its_upper_bound`、
`test_a_from_to_absolute_range_keeps_both_ends`、
`test_an_average_over_several_benchmarks_has_no_single_dataset`。

### 2.16 指标值按逗号单元格绑定，而不是按全局最近邻

`_nearest_number` 只用字符距离挑数值，遇到“两个指标挤在一个括号里”的句子就
会把下一个指标的数抢过来。LDRConv 那句（`2403.14614`）是标准反例：

```text
(32.24dB PSNR, 0.9392 SSIM)
```

PSNR 的右邻是 `, 0.9392`（距离 2），左邻是 `32.24`（隔着 `dB `，距离 3），
于是 PSNR 记成 **0.9392**，SSIM 也记成 0.9392。两条 claim 的数值都错，而
`32.24 dB` 这个真实测量值在账本里消失。

修法是先分“单元格”：逗号、分号、`and`/`while`/`whereas` 切开，指标优先绑定
**自己格内**的数；只有自己格内没有数时才退回全局距离。括号不算分隔符——否则
`in average PSNR (32.78 dB ...)` 会丢掉 32.78，把 1.45 dB 的增益当成分数。
并且只有当**全局最近的那个数落在别的格**时才启用单元格规则，“39.18 dB PSNR
compared with 39.01”仍然按距离取 39.18。

影响面（同一份 20 篇缓存，逐条 diff 量化行，1367 → 1367 行）：

| 句子 | 修前 | 修后 |
|---|---|---|
| `... (25.36dB PSNR, 0.915 SSIM) ...` | PSNR 0.915 | PSNR 25.36 |
| `... (32.24dB PSNR, 0.9392 SSIM) ...` | PSNR 0.9392 | PSNR 32.24 |
| `... (32.70dB PSNR, 0.9440 SSIM) ...` | PSNR 0.944 | PSNR 32.70 |
| `outperforming ... by 0.40 dB in PSNR, 0.88 SSIM` | PSNR 0.88 | PSNR 增益 0.40；SSIM 0.88 |
| `HSI-VAR achieves better results (...)` | PSNR 0.072 | PSNR 3.45 |

正好 5 行变化，方向全部是“把下一个指标的分数还给下一个指标”；没有一行反向。

判定数不动（102 / 68 / 31 / 3）：这 5 条 claim 都没有基准，本来就落在
`skipped_missing_dataset` 里。这轮修的是**账本数值本身**，不是配对规则——
它们会进 memo 的 fact，错值会原样印出来，所以不能因为 P5 计数没变就跳过。

已知未修：`improves PSNR and SSIM by 0.42 dB and 0.013, respectively` 这类
**指标**的 respectively 列表，SSIM 仍会拿到 0.42；和基准的 respectively 是
两条不同的路径，留给下一轮。

回归：`tests/unit/test_quantitative.py` 的
`test_a_value_after_a_comma_belongs_to_the_next_metric`、
`test_a_metric_without_a_number_in_its_own_cell_falls_back_to_distance`。

### 2.17 指标的 respectively 列表，和“表几”里的数字

§2.16 留了一条已知缺口：`improves PSNR and SSIM by 0.42 dB and 0.013,
respectively` 里 SSIM 会拿到 0.42。现在补上了 `_metric_list_facts`，规则和数据集
的 zip 一致——指标 ≥2、数量相等、数值连续、指标在数值同侧，另外要求**指标本身
也连续**（`PSNR and SSIM`），否则不成立。

最后那条是踩出来的。语料里真实的一句是：

```text
outperforming the second-best method by +0.35dB and +0.18dB in PSNR,
respectively, and the highest PSNR with the second-best SSIM ...
```

两个 dB 是 **rain / raindrop 两个任务**的增益，不是两个指标。第一版没有连续性
检查，把 0.35 配给 PSNR、0.18 配给 SSIM，凭空造出一条 SSIM 增益。加上“指标要
连续”后该句不再进列表路径。

同一轮还发现新规则会吃“表号”：`PSNR and SSIM metrics are summarized in Table 1
and Table 2` 被 zip 成 PSNR=1、SSIM=2。`_numbers` 增加引用词守卫——数字前 14 字符
内出现 `Table` / `Tab.` / `Fig.` / `Figure` / `Section` / `Eq.` / `Equation` /
`Appendix` / `Algorithm` 时不算数值。

影响面（同一 20 篇缓存，逐条 diff 量化行）：

- 指标 respectively 列表：**0 行变化**。这 20 篇里没有“两个指标 + 两个值 +
  respectively”的句子；规则目前只在构造用例上触发，是为下一批语料留的防线，不是
  这轮的收益。
- 表号守卫：**-17 行 / +1 行**。删掉的是 `Fig. 7` 被读成 PSNR=7、`Table 2:` 被
  读成 SSIM=2 这类整行垃圾；新增的 1 行仍在表格 caption 里（`RealRain-1k` 的
  `1`），本来就会被表格行过滤挡在 claim 之外。
- P5 判定仍是 102（68 / 31 / 3），跳过原因计数不变。

回归：`tests/unit/test_quantitative.py` 的
`test_a_metric_respectively_list_binds_each_value_to_its_metric`、
`test_a_metric_respectively_list_can_state_absolute_scores`、
`test_a_metric_respectively_list_requires_matching_counts`、
`test_a_table_or_figure_number_is_not_a_score`、
`test_a_real_score_after_a_table_reference_still_binds`。

### 2.18 逗号列出的指标不是压平的表头

五题基准的 `aioir_002` 一直缺第 3 个关键事实。claim 其实抽到了、也判了
SUPPORTED，却没进报告：`classify_claim` 把它判成 `table_fragment`。

原因是 `_TABLE_HINT` 里有一条压平表头的正则 `\bPSNR\S*\s*(?:SSIM|LPIPS)`，
`\S*` 会把逗号吃掉，于是这句真发现被当成表格行：

```text
... improves restoration quality, increasing PSNR, SSIM, and reducing LPIPS.
```

表头里指标之间通常是空白或斜杠（`PSNR SSIM LPIPS`、`PSNR/SSIM`），不会用逗号；
逗号是句子的列举。把 `\S*` 收成 `\s*(?:[/&]\s*)?` 之后：

- prose 列举多指标 → `finding`，可以进报告；
- 压平表头 `PSNR SSIM LPIPS Rain100H 29.37 0.881 0.055` → 仍是 `table_fragment`。

同 5 题重跑（`reports/bench-p8-ros5-cmp2/`）：`aioir_002` 2/3 → 3/3，
**strict 12/15 → 13/15**，账本仍 15/15，每题报告 claim 仍 12 条，其余四题逐格不变。

剩下的两个 miss 不是渲染层问题，也不是“句子里没有这两个词”。复核查清了：
`aioir_001` cf3 与 `aioir_005` cf3 的 `must_match` 短语确实出现在语料里，但只在
TransWeather 的这句自述里——

```text
Tran- sWeather achieves signiﬁcant improvements across multi-ple test datasets
over both All-in-One network as well as methods ﬁne-tuned for speciﬁc tasks.
```

任务却把这两个事实的 `source_key` 写成 `anyir` / `weatherprompt`。AnyIR 只在相关工作
段落里引用了这句话（subject 仍是 TransWeather），抽取器没有、也不应该把它建成
`subject=anyir` 的 claim。所以是**夹具把事实挂到了错误的来源**：任何选择器都无法用
AnyIR 的自有陈述覆盖它。严格口径不改，`..._loose` 指标单独统计。

顺带记一笔失败的尝试：曾想加一个“语料根本说不出这个事实”的宽松分母，用短语是否
出现在指定来源的 evidence 里判定。实测 cf3 会被判成“可达成”（那句话确实在 AnyIR
的 evidence 里，只是在说别人），指标退化成 strict 的复制品，遂撤回，没有进仓库。

回归：`tests/unit/test_report_selection.py::test_prose_listing_two_metrics_is_not_a_table_row`。

### 2.19 被计分的报告和读者打开的 memo 是同一组 claim

§2.18 修好 `aioir_002` 之后又发现一个更根本的问题：分数和产物不是同一件东西。

- 计分走 `render_research_report(graph, task=task)`，它会先放事实 claim；
- 读者打开的 `memos/<task>/<run>.md` 走 `render_memo(graph)`，函数签名里**没有**
  task，`select_report_claims` 只按章节/动词/kind 排序取前 12。

于是出现“计分报告 3/3、memo 里找不到第 3 条事实”的情况（`aioir_002`）。
这不是渲染预算，而是两条选择路径。

修法是把 task 从 bench 一路穿到 memo：`run_vertical_slice(..., task=)` →
`_synthesize(..., task=)` → `build_memo_from_run(..., task=)` →
`render_memo(graph, *, task=None)`。`run`/`deep_read` 不传 task 时行为不变。

验证（`reports/bench-p8-ros5-cmp3/`，同 5 题）：strict 仍 **13/15**、账本 15/15、
每题 12 条；逐题比对“计分选择的 12 条”与 memo 正文，**12/12 全部在 memo 里**；
memo 体积基本不变（100–150 KB，逐题 ±0.2%）。

回归：`tests/unit/test_memo_findings_scope.py::test_memo_expands_the_task_facts_the_report_is_scored_on`。

### 2.20 条件层级不是召回瓶颈：102 条判定里没有一条“方向相反”

§3 一直记着 `contradiction_recall` 未测，之前的候选解释是“条件提取不够细，方向相反的对子都被降级了”。20 篇留出集上把每一对**为什么得到这个标签**数出来，这个解释不成立。

`TRUE_CONTRADICTION` 只有一条入口：`assess_pair` 里“方向相反（`_directions` 一 UP 一 DOWN）且 shared kind 的条件层级都在 `_CONFIRMED_TIERS`”。所以“方向相反被降级”的对数就是召回的上界。实测：

| 原因（`explanation` 分支） | 对数 |
| --- | ---: |
| 数据集不同 → `SCOPE_DIFFERENCE` | 47 |
| 跨任务/设置平均 → `SCOPE_DIFFERENCE` | 45 |
| 条件不同 → `SCOPE_DIFFERENCE` | 7 |
| 度量不同（PSNR vs 其它） | 1 |
| 指标不交集且无值 | 1 |
| 同范围值不同但消融臂未解析 | 1 |
| **方向相反被降级** | **0** |

同时 `DOWN` claim 只有 28 条（UP 401、无方向 1,732、LEVEL 9），其中同时带数据集和指标的只有 **4** 条，且全部是论文内的自比较/消融句（`self@sv_2403.14614`、`cea-ir-s`），不存在“跨方法、同数据集、方向相反”的对子。

结论有两条，都要写进“不能说什么”之前的判断里：

1. 66/102 对带 `either_side_first_mention` 只说明条件来自章节首句，是**描述性**的，不是判决门槛——这批对子没有一个走到方向比较。
2. 在这份语料上，继续细化条件提取**不会**产出任何 `TRUE_CONTRADICTION`。真正的上限是“可比的相反方向 claim 只有 4 条”，属于语料/配对层，不是条件层。

复现：`scripts/holdout_contradiction_quality.py` 新增 `why each assessment has its label` 与 `DOWN claims ... (with dataset+metric ...)` 两段输出（`_reason_bucket`），回归 `tests/unit/test_holdout_reason_buckets.py`。

### 2.21 真矛盾缺的是“同一方法被两篇论文各测一次”，不是配对规则

§2.20 只解释了“没有方向相反的对子”。再往下问一层：是语料里根本没有可比对象，还是 `_datasets`/`_metrics` 把它们挡在门外？把 supported claim 按 `(task, dataset, metric)` 摊开：

| 可比材料 | 数量 |
| --- | ---: |
| ≥2 个 subject 报告同一 task/dataset/metric 的格子 | 16 |
| 带 dataset+metric 的命名方法 subject | 19（49 条 claim，跨 11 篇） |
| 其中在 ≥2 篇论文里各带一次值的 subject | **0** |
| 没有数据集的 DOWN claim | 22 / 28 |

16 个格子说明“基准级可比性”是存在的：`rain100l/psnr`、`sots/psnr`、`sidd/psnr` 上都有 AdaIR、MLLM-IR、BSD68 等多个主体。但 `TRUE_CONTRADICTION` 要的是**同一方法在同一基准上的两次读数**：49 条“命名方法 + 数据集 + 指标”的 claim 只覆盖 19 个方法名，没有一个方法名在第二篇论文里再出现一次同基准的带值 claim。

原因不在抽取规则，在语料形态：这 20 篇各自提出一个新方法，baseline 的数字几乎只存在于对比表格里，而表格行按设计被排除出 prose claim（§2.1–2.3）。作者自己的方法在正文里出现一次，别人的方法只剩表格。22/28 条 DOWN claim 没有数据集，剩下的 4 条是论文内消融（“比我们的方法低 0.65 dB”），本来就不构成跨论文冲突。

所以 `contradiction_recall` 在这份语料上不是“还没修好”，而是**没有分母**：不改 claim 模型（把 Table Answer 的行变成 subject=行方法 的 claim），就不会出现可判的对子；这是产品层改动，不是配对准入。文档在此封口，后续不再用留出集调条件/配对了。

## 3. 仍然不能说什么

- `TRUE_CONTRADICTION` 仍是 **0**。本语料没有可观测的正例，不能算召回；
  `contradiction_recall` 继续是 `NOT_MEASURED`，不能拿 102 条判定当分母。
  §2.20 已把“是不是条件提取不够细”这个解释排掉：102 条判定里没有一条走到
  “方向相反”分支，28 条 `DOWN` claim 里只有 4 条同时带数据集和指标。§2.21
  进一步说明：同一方法从未在两篇论文的 prose 里各出现一次带值 claim，真矛盾
  在这份语料上没有分母。
- 47 条涉及“跨任务平均”的对只会是 `SCOPE_DIFFERENCE`，这是设计约束，不是
  新证据：它说明“一张平均表不能和单基准数字直接比”，不说明任何方法更强。
- 消融臂的 `arm` 条件只覆盖显式 `switch to X`；用 anaphora（`This strategy`）
  指代的臂仍没有显式条件。两个都未解析的臂靠守卫降级为 INSUFFICIENT，不做
  共指消解（用户已否决读取层 alias 方案）；一臂显式、一臂 anaphora 时靠条件
  差异分开。
- 过滤表格行让“带 dataset 的 claim”从表格行回落到 prose：345/2,170
  （15.9%）有 dataset，199（9.2%）有 metric。这些事实仍在 Table Evidence /
  quantitative ledger，prose claim 不冒充表格行。
- 剩余 11 对“有指标、无基准”仍是跳过；枚举列表已经能收（§2.13），剩下的
  是“For ACL, …”这类没有任何 `datasets` 名词的句子，无法证明是基准名。
- 枚举列表现在会把三个基准各配一个数（§2.14），但只覆盖“数值全带单位、
  数量与基准数相等”的整齐句；`0.87 dB and 0.55 dB on three datasets` 这种
  数量对不上的仍然只取第一个值，并在台账里保留原句供人核对。
- 本文件只覆盖 20 篇图像复原缓存；没有覆盖 PDF 表格、扫描件或第二领域。

## 4. 复现

```powershell
$env:PYTHONPATH='src'
D:\Anaconda\python.exe scripts\holdout_contradiction_quality.py `
    --ids-file docs\evaluation\holdout-ids-2026-11-12.txt
```

输出应显示 `claims 2268`、`assessments 102`、`claims with a dataset 345`、
`claims with a metric 192`、`skipped_missing_scope 382`、`skipped_aggregate 611`、
`EXPERIMENTAL_INCOMPATIBILITY` 不出现、`TRUE_CONTRADICTION` 不出现。
`why each assessment has its label` 下不应出现任何 `opposite:` 开头的行，
且 `DOWN claims` 为 `28 (with dataset+metric 4)`；`comparability` 四行为
`16 / 19 / 0 / 22`。

## 5. 冻结的复核入口

`scripts/build_contradiction_review.py` 把当前 102 条判定写成盲审包
（`reports/contradiction-review/review_pack.md`），系统标签只放在
`private_key.json`，审阅者看不到。`scripts/score_contradiction_review.py`
在回填 `labels_filled.json` 后计算 exact、κ、分关系精确率和
`TRUE_CONTRADICTION` 召回；本包没有人工真矛盾时，召回明确写
`NOT_MEASURED`，不把 0 当成 0% 召回。

这 102 条只覆盖系统已经判定的对，不是候选对的随机样本，因此仍不能估计
总体 precision 或 recall；它先把错误类型固定下来，供下一轮扩大候选集。
