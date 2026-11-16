# 方法获取能力 · 交接文档（2026-11-15）

> 面向：接手本分支的新会话。读完这一份应当知道「做到哪、为什么这么切、下一步敲什么命令」，
> 不需要回读前序对话。
>
> 权威文档：
> - 设计 `docs/superpowers/specs/2026-11-15-method-acquisition-design.md`（下称「设计」）
> - S1 计划 `docs/superpowers/plans/2026-11-15-s1-protocol-unit-split.md`（下称「S1 计划」）
> - 实测 `docs/evaluation/2026-11-14-method-acquisition-audit.md`
>
> 本文与上述不一致时，以**设计 + 实测输出**为准，并回来改本文。

---

## 0. 一句话状态

`method-acquisition-audit` 已**快进合并进 `master`**（本地，未推送），分支已删。
`master` 现在 `e248067` 之上 **98 个提交**（截至 `1baef11`；本节这批文档修正之后 +1，读到时请自己
`git rev-list --count e248067..HEAD` 复跑）：S1 16 个、S2 11 个、S3 10 个、S4 8 个、
L3 provider 与录制 4 个，其余 49 个是度量、夹具、文档与 2026-11-16 会话（见 §14）。

**S1 5/5、S2 6/6、S3 8/8、S4 7/7 全部收官；方法获取四阶段到此结束**（判据见各自计划的验收表）。
**下一步不是 S5**：剩下的都是设计 §12 的独立立项（域名词表、架构身份、来源权威层级、§19 源码检查）。

本轮实测：**`450 passed, 2 skipped`**、**`452 tests collected`**、工作区干净。
（命令见 §6，跑法有坑见 §10。）

> **时效提醒**：本节及 §1/§4/§6/§9 的数字已在 2026-11-16 按实测回改过一次。
> §14 之后再有新会话，先跑 §6 的两条命令再引用这里的数，不要直接沿用。

---

## 1. 接手第一步

```powershell
Set-Location -LiteralPath "D:\ResearchOS"
git rev-list --count e248067..HEAD            # 截至上一版交接为 98，复跑取当前值
git status --short                            # 应为空；只允许 .claude/skills/ 的无害警告
"D:/Anaconda/envs/reOS/python.exe" -m pytest -o addopts="" -q --basetemp=.pytest_tmp_h2   # 每次换新目录名
```

仓库在 `D:\ResearchOS`（**不在**当前 workspace 目录内），解释器是 conda 环境 `reOS`。

注意两点：本机 shell 是 PowerShell 7，`cd /d/ResearchOS` 这类 bash 写法直接用会失败；
`master..HEAD` 在当前分支上恒为空（已合并进 master），要看增量用 `e248067..HEAD`。

---

## 2. 为什么做这件事（先看实测数字，不要看结论）

`docs/evaluation/2026-11-14-method-acquisition-audit.md` 在 40 篇留出集 × 4 层 = 160 格上实测：

| 层 | 图像复原 | Agent in MC | 系统侧为何是这个数 |
|---|---|---|---|
| L1 方法身份 | `0/20` | `0/20` | `method` 只在 `_PROPOSED_RE` 命中时写常量 `"proposed method"`，没有一行写出真名 |
| L2 方法构成 | `19/20` | `10/20` | 靠 `conditions` 的 `backbone=` / `baseline=` 蹭到，不是真组件 |
| L3 方法描述 | `0/20` | `0/20` | **全文任何模型都没有能存描述的位置** |
| L4 可复现设置 | `11/19` | `14/20` | 只靠 `training=` 一个槽 |

两句话必须说清，否则验收会被误读：

- L2 / L4 的分数是**蹭到的**，不是抽得好。
- L1 / L3 的 0 **不是抽错，是没地方存**。所以第一动作是**加落点**，不是调正则。

---

## 3. 四个已定决策（用户已拍板，不要重新讨论）

| 项 | 结论 |
|---|---|
| 抽取机制 | **分层混合**：L1 名字 / L2 组件 / L4 设置走确定性；**只有 L3 描述**走 LLM |
| 方法身份与 `identity_key` | **独立实体**，不进 identity；`subject` 仍为 `self@<source_version_id>` |
| P4 的 model scale / evaluation protocol | **接进 `conditions` 并进 `identity_key`**，接受合并行为改变，必须 before/after 双份登记 |
| L3 存储形态 | **结构化要点** `list[{aspect, statement, quote, chunk_id}]`，不是自由散文 |

出处与理由见设计 §0。要改这四条，先让用户改口，不要在实现里悄悄变通。

---

## 4. 为什么拆 S1–S4（不是拖延，是归因要求）

单次改动横跨数据模型、抽取、identity、迁移、编排、memo、审计脚本七个关注面且互相耦合，
before/after 差异无法归因到具体一项。按依赖排序拆四刀，**每刀单独出计划、单独提交、单独验收；
前一刀验收未过不进入下一刀**（设计 §3）。

| 阶段 | 范围 | 独立理由 | 状态 |
|---|---|---|---|
| **S1** | `protocol`→`unit` 语义修正 | 修一个**既有缺陷**，与方法获取无关；可单独回滚 | **已收官（5/5）** |
| **S2** | 确定性 L1/L2/L4 + `MethodProfile`/`MethodSetup`/`MethodPoint` + 存储 + memo + **审计脚本扩展** | 不碰 identity，不改主张数，可独立度量 | **已收官（6/6）** |
| **S3** | L3：同步 `MethodDescriber` + async 适配器 + provider 配置 + 预算计数 + 4 个事件 + 录制回放 | 依赖 S2 的表；async / 预算 / 配置是独立风险面 | **已收官（8/8）** |
| **S4** | `conditions` 新增 `scale=`/`protocol=` + **按 kind 的 provenance** + 级联安全 + before/after 三份报告 | 只有它改变主张宇宙，必须独占一个度量周期 | **已收官（7/7）** |

两条顺序约束，违反任一条都要推倒重来：

- **S1 必须最先**：否则 `MethodSetup.protocol`、`QuantitativeEvidence.protocol`、
  `conditions` 的 `protocol=` 三个同名概念并存，S2 一落地就冲突。
- **S4 必须最后且独占周期**：否则主张数的变化无法归因到「新条件」还是「新抽取」。

---

## 5. S1 逐任务状态

| 任务 | 内容 | 状态 | 提交 |
|---|---|---|---|
| — | 写 S1 计划 | 完成 | `bb9d0fa` |
| **T1** | 加 `unit` 字段与列（**不改变任何行为**） | 完成 + 1 轮修复 | `bab64ed` `5d94886` `f55945b` |
| **T2** | 按数据幂等的回填 | 完成 + 2 轮修复 | `3513677` `fb4186e` `239d21d` `558556d`（+ 计划修复 `801b5a0`） |
| **T3** | 翻转写入点 / 读取点 / 渲染点（**必须一起改**） | 完成 + 1 轮修复 | `29109c5` `132808f`（+ 计划补签名 `b20b55c`） |
| **T4** | `inspect_claim` 输出键 `"protocol"` → `"unit"` | 完成 | `05e8f3c` |
| **T5** | ADR-033 + 已知限制 + README 核对 + 计数对账 | 完成 | `d2f10f4` |
| — | 计划计数修正 / 注释漂移修正 | 完成 | `938c67a` `2b92bce` |

### T1–T3 实际落地的代码（七处 + 一处注释）

```
src/research_os/domain/models.py            +  unit: str | None = None
src/research_os/storage/tables.py           +  unit 列
src/research_os/storage/database.py         +  _ADDED_COLUMNS["quantitative_evidence"]["unit"]
                                            +  _IDEMPOTENT_BACKFILLS（三条守卫式 UPDATE）
src/research_os/storage/repositories.py     +  create_many / _to_domain 双向映射
src/research_os/research/quantitative.py    ~  两个写入点 protocol= → unit=
src/research_os/research/claims.py          ~  row.protocol → row.unit（:206）
src/research_os/reporting/memo.py           ~  :144 单位查表、:169 回退键
scripts/method_acquisition_audit.py         ~  docstring 依据更新（见 §8）
```

T1–T3 曾有意把 `memo.py:503` 的 `"protocol": fact.protocol` 留着不动（一次性改六处可观察面会让
回滚无法定位），T4 已把它翻成 `"unit": fact.unit`。该处的用例同时断言**旧键不存在**——
只断言新键在，会让「两个键都在」的错实现也通过。

---

## 5b. S2 逐任务状态（确定性 L1/L2/L4）

计划：`docs/superpowers/plans/2026-11-15-s2-deterministic-extraction.md`；报告：
`docs/evaluation/2026-11-15-method-acquisition-s2.md`。

| 任务 | 内容 | 提交 |
|---|---|---|
| T1 | `research/patterns.py`：命名构式 / 组件词表 / L4 正则 | `be828ad` |
| T2 | `MethodPoint` / `MethodSetup` / `MethodProfile` | `184f12a` |
| T3 | L1 名字（层级排序、歧义、可定位） | `0746bf8` |
| T4 | L2 组件 + L4 设置 + `missing_layers` | `e7ba4db` |
| T5 | `method_profiles` / `method_points` 两表与仓储 | `e586687` |
| T6 | 竖切第 3 步：抽取 + 落库 + 两个普通事件 | `bf4cbad` |
| T7 | 行级 `method` 填充（self 名字 / 第三方名 / 占位） | `c3ddfe8` |
| T8 | memo `# Methods` 段 + 两个归因计数 | `cd13667` |
| T9 | 审计脚本改读 `MethodProfile` | `9be9374` |
| — | 修正：scheme-less 仓库 URL（L4 逐篇下降） | `1fdf95b` |
| — | 修正：L1/L4 缺口原因改记「词表未覆盖」 | `1ee2af4` |

实测（160 格）：L1 `0/20 → 16/20`（两域）、L2 `19/20 → 20/20` 与 `10/20 → 20/20`、
L4 `11/19 → 19/19` 与 `14/20 → 20/20`、L3 仍 `0/20`（S3 未做）；`gaps` **105 → 48**。
L1 产出 32 个名字，三条判据（逐字子串 / 独立构式 / 非片段）**0 失败**。

---

## 6. 当前基线证据（2026-11-16 实测，非推算）

```powershell
Set-Location -LiteralPath "D:\ResearchOS"
"D:/Anaconda/envs/reOS/python.exe" -m pytest -o addopts="" -q --basetemp=.pytest_tmp_h1x
450 passed, 2 skipped, 1 warning in 19.10s

"D:/Anaconda/envs/reOS/python.exe" -m pytest -o addopts="" -q --collect-only --basetemp=.pytest_tmp_h1y
452 tests collected in 1.11s
```

基线演进：`326 → 327 → 330 → 331 → 332 → 333`（S1 收官）→ `374/376`（S2）→ `408/410`（S3）
→ `418/420`（S4）→ `428/430`（L3 provider +10 条，全部是 MockTransport 离线用例：客户端 5、
工厂 2、录制脚本 3）→ **`450/452`**（2026-11-16 会话 +22，字符偏移相关）。
`collected = passed + skipped`，`skipped` 恒为 2 条——两个数对不上就说明有用例被静默增删。

S1 内的净增 7 条用例，全部对应真实缺陷或真实可观察面，没有为凑数写的断言。T4 的 1 条是 S1 的第 7 条
（`333 - 332`），T5 只出文档，不改计数——这一点是判据：**S1 收官那一刻收集数不是 335 就说明有用例被静默删除**。

### 6.1 当前四层度量（离线回放夹具，不花模型调用）

```powershell
"D:/Anaconda/envs/reOS/python.exe" scripts/method_acquisition_audit.py `
    --labels tests/fixtures/method_acquisition/labels.json --describer recorded
agent_in_mc|L1               A=20/20  C=16/20
agent_in_mc|L2               A=20/20  C=20/20
agent_in_mc|L3               A=20/20  C=14/20
agent_in_mc|L4               A=20/20  C=20/20
image_restoration|L1         A=20/20  C=16/20
image_restoration|L2         A=20/20  C=20/20
image_restoration|L3         A=20/20  C=14/20
image_restoration|L4         A=19/20  C=19/19
L3 存下来的字符区间        159/159（100%，但这是内存对象的数，不是库里的，见 §14.4）
gaps 合计                  4 + 6 + 4 + 6 = 20
```

`C` 的分母逐格不同，**不要跨层或跨域比较 `C`**；`present < 5` 的格不读作趋势。
把 `--describer recorded` 换成 `none`，L3 会变成 `C=0/20`、`gaps 48`——这一对是「没启用」与
「启用了但没覆盖」的分界，改 L3 时先用它确认自己处在哪一侧。

### 6.2 历史证据：S1 没有扰动已有度量（2026-11-15 复核，**不是当前数字**）

重跑审计脚本（只读、`summarise` 为纯函数），当时八格为：

```
agent_in_mc|L1   A=20/20 C=0/20    image_restoration|L1 A=20/20 C=0/20
agent_in_mc|L2   A=20/20 C=10/20   image_restoration|L2 A=20/20 C=19/20
agent_in_mc|L3   A=20/20 C=0/20    image_restoration|L3 A=20/20 C=0/20
agent_in_mc|L4   A=20/20 C=14/20   image_restoration|L4 A=19/20 C=11/19
gaps 合计 105
```

与 `docs/evaluation/2026-11-14-method-acquisition-audit.md` **逐格一致**（T4/T5 之后又重跑一次，
仍逐格一致；`gaps` 八格合计仍为 105）。这组数只用来证明 S1「零扰动」，**L1/L3 的 0 已被 S2/S3 改写**，
引用当前值请用 §6.1。

---

## 7. S1 期间修掉的四个真缺陷（都是审验抓出来的，不是风格问题）

记在这里是因为**每一个都会以「测试全绿」的形态活下来**：

1. **回填挂在 `ALTER` 事件上 = 永久跳过。** 设计初稿写「列刚添加时一次性执行」。但只要有任意
   一次 `init_db()` 发生在「加列」与「填数据」两个提交之间，该分支就再也不会进入，回填永久跳过，
   **而全量测试全绿**——只有真实库静默失去单位。改为语句自带数据守卫，可重复执行。
   实现见 `database.py` 的 `_IDEMPOTENT_BACKFILLS`。

2. **守卫写成 `unit IS NULL` 会静默丢单位。** 一行 `unit=''` 会被判「已填」，于是 `protocol`
   被清空、单位既不复制也不保留。本仓库其它地方（`memo.py` 的 `fact.protocol or ""`、
   `claims.py` 的 `or 'unit'`）一律把空串当「没有值」，所以判据必须是 `COALESCE(unit,'') = ''`。
   词表比对同样要 `lower(trim(...))`，否则 `'DB'` / `'dB '` 会留在 `protocol` 里，
   等读取点翻到 `unit` 之后这些行的 `value_bucket` 从 `dB:0.44` 塌成 `unit:0.44`。

3. **`value_bucket` 标签是大写 `B`，不是 `db:0.44`。** `_buckets()` 不做 `.lower()`。
   计划里写错了，会让 T3 的红测试因错误原因失败，而「顺手修」的方向（给 `_buckets` 加
   `.lower()`）会**静默改写 identity 第 7 段**（ADR-021）。已改正为断言 `("dB:0.44",)`，
   并在设计 §5.4 明文禁止加 `.lower()`。

4. **`assert "39.18 dB" in memo` 没有鉴别力。** memo 里嵌了证据原文，原文本身含 `39.18 dB`，
   渲染器回退成 `protocol` 照样绿。改为断言 `"[quant: PSNR 39.18 dB on SIDD]" in memo`，
   并已独立验证：把 `memo.py:144` 改回 `fact.protocol`，该用例失败；改回来，3 passed。

---

## 8. 本轮顺手修的两处注释漂移（不在 S1 原计划内）

- `scripts/method_acquisition_audit.py::system_side` 的 docstring 原写「`protocol` 存的是单位」。
  S1 之后这句成了**事实错误**，但结论（不把 `protocol` 观测为覆盖）仍成立，只是依据换了。
  按 HD-006 同批改为新依据：`protocol` 现在**处处为空**，观测它只会观察到空，直到 S4 填它。
  不改任何行为，审计数字已复跑核对（§6）。
- 设计 §14 的 B2 / M5 两行交叉引用指向的是**改版前**的 §5.3 / §5.2 措辞（「一次性执行」「四步」），
  与现行正文矛盾，已改成数据守卫式与六个消费点。

两处都记在设计 §13「实施偏差」的 D1 行。

---

## 9. 四阶段收官与后续待办

### S1 收官记录（实测，可复核）

| 判据 | 结果 | 证据 |
|---|---|---|
| 1 `value_bucket` 逐字不变 | 通过 | `test_delta_bucket_label_survives_the_unit_split` 断言 `("dB:0.44",)` |
| 2 memo 仍显示单位 | 通过 | `"[quant: PSNR 39.18 dB on SIDD]" in memo`（`test_evidence_quality.py`） |
| 3 `init_db()` 两次幂等 | 通过 | `test_second_init_db_does_not_destroy_the_backfilled_unit` |
| 4 既有用例一条不少 | 通过 | `333 passed / 335 collected`（预期值即此） |
| 5 `protocol` 不再当单位用 | 通过 | `grep -rn "fact.protocol\|row.protocol" src/` 只剩 `repositories.py:394/412` 两行映射 |

T4 落地：`memo.py:503` 键改 `"unit"`，用例断言 `any(fact["unit"] == "dB")` +
`all("protocol" not in fact)`；红→绿过程已核（红因 `KeyError: 'unit'`，即旧键名仍在）。
T5 落地：`architect.md` 加 ADR-033 与已知限制第 13 条、维护记录加一行；README **无需改**——
`grep "protocol|定量|QuantitativeEvidence" README.md` 命中的三处（:12 阶段表、:154 定量计数、
:249「单位只看数值紧邻 6 字符」）都不描述该字段，且第 249 行拆分后依然成立。
另按 HD-006 补了 `models.py:154` 的注释（设计 §13 D2），只改注释不改行为。

### S2 收官记录（实测，可复核）

| 判据 | 结果 | 证据 |
|---|---|---|
| 1 三层各有落点 | 通过 | `test_method_run.py` 从库里读回 name + `name_chunk_id`、components、scale/protocol |
| 2 「没抽到」与「抽到为空」可区分 | 通过 | `missing_layers` 落库；`sample_paper` 逐篇记 `L1` |
| 3 L1 精度零容忍 | 通过 | 32 个名字，逐字子串 / 独立构式 / 非片段三条判据 **0 失败**（报告 §4） |
| 4 审计脚本能观测新能力 | 通过 | `system_side` 改读 `MethodProfile`；L3 判据读 `points` 不再是常量 |
| 5 不扰动 identity 与主张数 | 通过 | `claims.py`、`contradiction.py`、`scope.py` 零改动；claim 用例一条未改 |
| 6 既有用例一条不少 | 通过 | `374 passed / 376 collected`（333 + 41） |

### S3 收官记录（实测，可复核）

| 判据 | 结果 | 证据 |
|---|---|---|
| 1 同步协议 + async 适配器 | 通过 | `test_describe_runs_the_async_provider_synchronously` |
| 2 事件循环里不嵌套 | 通过 | 构造期与调用期各一条用例 |
| 3 四道防线各一条路径 | 通过 | `test_method_description.py` 10 条（含「一个坏点不连坐」） |
| 4 预算先查后加 | 通过 | `max_llm_calls=0` → 0 次 + 1 条 SKIPPED；`=2` + 3 篇 → 恰好 2 次 |
| 5 落库 + memo 显示 | 通过 | `test_method_description_run.py` 4 条 |
| 6 无 provider 不伪装 | 通过 | `test_no_describer_leaves_l3_missing_without_any_event`（D20 的锁） |
| 7 审计不谎报 L3 | 通过 | 两种模式实跑都是 `L3 C=0/20`、原因 `LLM 未启用 20+20` |
| 8 既有用例一条不少 | 通过 | `408 passed / 410 collected`（376 + 34） |

### S4 收官记录（实测，可复核）

| 判据 | 结果 | 证据 |
|---|---|---|
| 1 两维真的改变合并结果 | 通过 | `test_evaluation_protocol_is_a_condition` 的 `may_merge()` 对照 |
| 2 按 kind 的继承 | 通过 | `test_a_sentence_stating_one_kind_keeps_the_inherited_others` |
| 3 矛盾门按 kind | 通过 | `test_one_unconfirmed_kind_blocks_a_true_contradiction` |
| 4 `identity_key` 仍 7 段 | 通过 | 既有 `len(key.split("|")) == 7` 断言全绿 |
| 5 `TRUE_CONTRADICTION` 未增加 | 通过 | 三份报告：真矛盾 0→0、判定分布逐格相同 |
| 6 变化可归因 | 通过 | 主张 1173→1173、门槛 73→73、候选对 1049→1049；455 条 claim 第 6 段带新 kind 但主张数不变 |
| 7 既有用例一条不少 | 通过 | `418 passed / 420 collected`（410 + 10） |

### 后续待办（都不是 S5）

- **L3 已有数字，但还没有可信锚点**（已知限制 17 已部分解除，见 §14）：`tests/fixtures/method_descriptions/`
  已有 **40 份录制**（`deepseek-flash` 录制、173 KB、已入库），`--describer recorded` 可离线复现
  `14/20 + 14/20`、`gaps 20`。剩下两件小事：① 审计的链接率仍读内存对象（恒 `159/159`，见 §14.4）；
  ② 人工锚点只填了 8/10（`2026-11-16-l3-annotation2.json` 的 e09/e10 为空，`score_l3_annotation.py`
  会硬拒 `unfilled or invalid verdict: e09, e10`）。
- **领域词表**（`lexicon.py` 只有图像复原）、**架构身份**（`components` 仍不进 identity）、**§8 来源权威层级**、**§19 源码检查**：各独立立项，见设计 §12。
- 待办 #10 **已完成（2026-11-15）**：`ResearchOS-Implementation-Plan.md` §21 新增 Method acquisition
  小节（`A`/`C`/`gaps` 定义 + 三条读法 + L1 零容忍 + 行级覆盖不宣称精度），README 同步指标指引、
  六类条件、五个新模块与两个脚本。
- 存量库旧 `conditions_from=` 不迁移（已知限制 19）；`identity_key` 唯一数 / 合并组数没有 before（已知限制 21）。

### 仍未偿的小事

- `memo.py` 的回退键 `fact.metric or fact.unit or "unspecified"` 语义正确，但**仍没有专门用例**，
  现有覆盖来自间接路径。S4 动 `conditions` 时会再碰 memo，那时一并定。
- **L3 的 85% 支持率是模型判模型**，没有任何有效人工锚点（§14.5）。锚点表 8/10 已填，
  e02/e03/e06/e07 有 verdict 但缺 note、e09/e10 空着；补齐前不要把这个 85% 当结论引用。
- **`_locates` 的句界检查只看引文首尾**，不检查引文是否等于陈述的完整支撑范围——这是「补结论 /
  放宽范围」仍能通过防线的原因，也是盲评里那 3 条不支持判定（17/3）的形态（rubric 待钉，见 §14.7 第 2 条）。
- 设计 §13 现在有 D1–D31：D22–D31 是 S4 的（值/tier 分存、旧标记不迁移、正则不共享、
  `--ids-file`、主张数未上升、禁分隔符断言、两个脚本性质、任务顺序、代码块修正、`may_merge` 对照）。

---

## 10. 环境坑（都踩过，别再踩）

1. **`pytest -q` 会吞掉汇总行**：`pyproject.toml:36` 是 `addopts = "-q --basetemp=.pytest_tmp"`，
   命令行再给一个 `-q` 就变成 `-qq`，**汇总行整行消失**，看起来像「跑完了但没结果」。
   一律用 `-o addopts=""` 连带清掉 addopts：
   `"D:/Anaconda/envs/reOS/python.exe" -m pytest -o addopts="" -q`。
2. **`--basetemp` 目录被沙箱拒绝删除**。`addopts` 里硬编码的 `.pytest_tmp` 会一直复用同一个目录；
   清掉 addopts 后自己给，**每次换一个新目录名**（`.pytest_tmp_h1`、`_h2`…），不要复用。
3. **没有装 `ruff`**。不要用 `ruff check` 当验收，用测试 + `grep`。
4. **`init_db(url=...)` 会永久替换全局 engine / session factory**，后续测试会指向已删除的临时文件。
   `tests/unit/test_database.py` 已有 `file_database` fixture 在 teardown 里
   `init_db(url="sqlite:///:memory:")` 复位——新写文件库用例必须复用它。
5. **陈旧 DDL 会和模型漂移**。`_old_database_without_unit` 已改为从 `Base.metadata.create_all`
   派生再 `DROP COLUMN`，不要再手写建表语句。

---

## 11. 判定逻辑上的已知雷（**不要顺手改**）

这些是用户逐条否决过的点，改了会连带改写全部实测数字：

- **方向词表盲区**：裸名词 `gain` 命中 `_IMPROVE`，否定式词表是封闭的。
  `gain disappears` / `does not outperform` / `The gain is 0.5 dB` 都会被误判成 `UP`。
  修它要连带重测所有方向分布，**必须独立开一个度量周期**，不要在修别的东西时顺手改。
- **`_buckets` 不许加 `.lower()`**（ADR-021，见 §7.3）。
- **`claims.py:180` 的 `if own: return own, "sentence"`** 是整体覆盖 + tier 升级；
  与 `contradiction.py:146` 的 `_CONFIRMED_TIERS = {"sentence","heading"}` 叠加后，
  一句「success rate」就能产出 `TRUE_CONTRADICTION`。已登记未修。
- **82% 的主张拿不到 dataset**（论文用 "this dataset" / "Table 2" 指代），卡住 P5 候选规模。
  需要表格解析或代词消解，**不要靠放宽判定门槛绕过**。
- **P5 夹具第二轮独立盲标未做**。26 对 100% 通过只能当回归锁（HD-015），
  `ANNOTATION.md` 的 pass log 记为 not performed。

当前方向分布（P5 前置修正后、20 篇留出集）：`UP 372 / None 685 / DOWN 16 / LEVEL 2`，
支持主张 1075 条，合并门槛 73（7%），候选对 1049，真矛盾 0。
**设计 spec / 早期 HD 里的 1063 条、111 门槛、64.3% 覆盖是修正前快照，不要引用。**

---

## 12. 待办登记（设计 §12，共 10 条）

不属于本轮四阶段，但会反复被问到，先分清归属：

| # | 事项 | 归属 |
|---|---|---|
| 1 | 领域词表可移植（`lexicon.py` 只有图像复原，是 MC 归零的直接原因） | S2 前置 |
| 2 | architecture 维只有 `backbone=` 一词 | 需单独设计「架构身份」 |
| 3 | §8 来源权威层级（`repository` 与论文描述冲突时取谁没有规则） | 未立项 |
| 4 | §19 Falsification 的源码检查 | 未立项 |
| 5 | 一篇多方法（`2409.19479` 一类只取一个 `name`） | S2 之后 |
| 6 | L3 第二轮独立盲标（`covered` 分母仍是 owner-derived） | S3 之后 |
| 7 | `SqlEventRepository.list_by_run` 缺 `ORDER BY`，memo 取 `events[-1]` 靠 SQLite rowid | 技术债 |
| 8 | `replaced` payload 值断言、`inspect_claim` partner 成员断言 | 技术债 |
| 9 | §2.5 其余 6 项确定性实现的 deviation ADR 逐项登记 | 文档债 |
| 10 | §21 指标清单无方法抽取指标，需登记进 §21 / `README.md` | **已做（2026-11-15）**：§21 新增 Method acquisition 小节（`A`/`C`/`gaps` 定义 + 三条读法 + L1 零容忍 + 行级覆盖不宣称精度）；README 补指标指引、六类条件、五个新模块与两个脚本 |

---

## 13. 不要做的事

- **不要**为让测试变绿改 `_buckets`、放宽容差、或把断言改成存在性断言。
- **不要**在 S1 未验收前开始 S2。S1 的验收判据是「`value_bucket` 逐字不变 + `init_db()` 两次幂等 +
  既有用例一条不少」，见 S1 计划末尾表。
- **不要**重写 `docs/superpowers/plans/2026-11-14-*.md` 这类历史快照——它们记录的是当时的样子，
  偏差一律记进设计的 §13 表。
- **不要**相信子代理的「已完成」报告。上一轮一个子代理被中断，实际已经提交（`132808f`）；
  反过来也有报告成功但没落盘的情况。**以 `git log` / `git diff` / 实测输出为准。**
- **不要**在没有失败测试的情况下写生产代码（TDD），这条在本项目是刚性的。

---

## 14. 2026-11-16 会话增量（L3 实测 → 两次改口径 → 全文链接）

这一段是上一轮的延续，**四阶段的框架没变**，变的是 L3 从「未测量」变成了「有数字」，
并且为了拿到数字，改了两处口径。阅读顺序建议：先看 §14.4 的「现在还差什么」，再回头查细节。

### 14.1 L3 第一次测量（provider + 录制）

- 新增 `llm/openai_compat.py`（OpenAI 兼容、JSON 模式、单次尝试、不内置价格表）、`factory` 的 `openai` 分支、
  `scripts/record_method_descriptions.py` 从拒绝桩变成真能录；`llm/recorded.py` 加 `prompt_ids()`，
  录制与回放共用同一 id 解析。
- 用 `deepseek-flash`（`https://api.deepseek.com/v1`）录 40 篇，`tests/fixtures/method_descriptions/` 40 份、173 KB **已入库**。
  录制键 = 去掉 chunk id 的 prompt 摘要：**改 prompt 会让旧录制全部 miss**，必须整批重录。
- 首测：图像 `17/20`、MC `20/20`。两篇首测因模型漏 `chunk_id` 被整篇拒；收紧 prompt 后重录，到 `19/20`+`20/20`、`gaps` 48→9。

### 14.2 第一次改口径：引文必须是完整句（设计 §7.4 第 4 条）

- 测量发现 **290 条要点里只有 15 条（5.2%）是完整句**，214 条从句中开始、丢了主语
  （`analyze failed …` 对应 `…, allowing LTLCrit to analyze …`）。三条防线全放行——它们不检查句界。
- 诊断：不是换行（0/214 在行首）、不是逗号（24%），而是 **prompt 只要求「≥4 词 + 唯一」，模型就在引「承载主张的最小片段」**。
  换 prompt 试录 3 篇：13/13 完整，代价每篇要点少约 24%。
- 落地：`_locates` 加句界检查（标题行不计入句内）、prompt 加整句要求、5 条夹具改整句、40 篇重录。
  **覆盖率 `19/20`+`20/20` → `16/20`+`17/20`**，完整句率 98.1%。这个下降是规则在起作用，不是退化。

### 14.3 第二次改口径：陈述禁令（三禁 + 一次回调）

- 盲评（LLM judge，20 条、分层）显示整句后支持率**没变**（仍 15/5），失败形态从「补主语」变成「补结论/放宽范围」。
- 加三条禁令（不得引入引文之外的对比、不得放宽/收窄对象、不得把 `can/may` 说成 `does/is`），
  初版还写了「引文是图注时宁可少给要点」→ 支持率 85%，但覆盖率掉到 `11/20`+`15/20`，**判为不值**。
- 回调：保留三禁、把最后一句改成「某块不支持就跳过该要点，不因此跳过整篇」→ `14/20`+`14/20`、支持率仍 85%（17/3）。
  **这是 L3 现役配置。**

### 14.4 全文链接（用户提出的方向）

- 测量：224 条草稿里 183 条通过防线，**183/183 可算字符偏移、0 条曾存**。即「可定位」此前只对内存里的 chunk 对象成立。
- 补上：`MethodPoint.char_start/char_end`（校验时算）、`source_url`、`method_points` 两个新列 + 迁移、
  `upsert` 写入 / `_to_domain` 回填（**带往返用例**：写入→读回偏移仍在）、memo 渲染 `_[4.2 · chars 8120-8206]_([source](url))`。
- **仍未解决**：审计的 `points with a stored char range` 测的是 `system_side` 的内存对象，从不经过仓库，
  所以它恒为 `159/159`，改了库也不变。要测「存下来的链接率」得在审计里加一条从 `SqlMethodProfileRepository`
  读回后的统计——**这是下一步最小的活**，做完会得到一个比 100% 低的真实数字。

### 14.5 作废的数字（不要引用）

- `docs/evaluation/2026-11-15-l3-description-coverage.md` §7 的 `15/5/0` 与 §10 的 **50% / kappa 0.20**：
  判的是**半句**引文，已作废。
- 词面自动检查（「陈述实词必须出现在引文里」）试过并**否决**：最严一档仍误伤 33%（忠实改写会换词、泛化是「少词」）。
  负结果已写入报告 §8 与 `architect.md` 18b，**不要重建**。
- **L3 的 85% 是模型判模型**，没有任何有效人工锚点。`docs/evaluation/2026-11-16-l3-annotation2.json` 已备好 10 条
  （3 条 partial 全收 + 7 条 supported 随机），**待人工填写**；填完跑
  `python scripts/score_l3_annotation.py --sheet ... --judgement docs/evaluation/2026-11-16-l3-judgement4.json`。

### 14.6 会话中踩过的坑（省下一位的时间）

- 跑测试必须 `-o addopts=""`，且 `--basetemp` **每次换新目录**；复用旧目录会出现「79 errors」这种假故障（DB/锁冲突）。
- `/tmp` 在 bash 里是 MSYS 临时目录，但**传给 Windows python 的字符串不会自动转换**，`RecordedProvider("/tmp/x")` 会读到 `D://tmp`。
- 拼接类改动（往文件里插代码块）**先读函数再改**；本轮有两次「插到不执行的函数里」，都不报错、只是不生效。
- `MethodPoint` 不是 `frozen`，但赋值走 `model_copy` 语义更清楚；`SqlSourceVersionRepository.get()` 存在。
- 工作区曾出现非本项目产物（`AGENTS.md` / `CLAUDE.md` / `vendor/` / `.gitignore` 改动），已**移到**
  `C://Users//11453//ResearchOS-cleanup-20261116//`（未删除）。`git` 仍会提示 `.claude/skills/` 不存在，属无害。

### 14.7 下一步（按价值排序）

1. **审计改测库里的偏移**（最小，1–2 步，不花模型调用）。
2. **填那 10 条人工锚点**，拿到 85% 的第一份人工对照；若分歧仍集中在「术语降级算不算失真」，就把该规则钉进 rubric。
3. L1 领域词表（Agent in MC 仍 16/20）、架构身份、来源权威层级——仍是设计 §12 的独立立项，不要顺手做。
