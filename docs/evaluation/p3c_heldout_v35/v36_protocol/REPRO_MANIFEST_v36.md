# v3.6 复现清单（冻结输入与哈希）

> 2026-11-29 生成。目的：换一个 checkout / 目录也能按同一版规则、SOP、评分器和输入复算。
> 规则、SOP、评分器随仓库走（`docs/`）；冻结输入仍在 `reports/`（git 忽略），需复制或显式 `--base`。

## 1. 随仓库交付

| 文件 | 字节 | SHA256 |
|---|---:|---|
| `docs/evaluation/p3c_heldout_v35/v36_protocol/BOUNDARY_RULES_v36_final.md` | 24,382 | `ce3deaf567ff7ef9f59ae735db7318e158dbf3498f938bde74cb6fb2bde12e9a` |
| `docs/evaluation/p3c_heldout_v35/v36_protocol/AI_ANNOTATION_SOP_v36.md` | 8,476 | `b35f1a387f49d8d1fc58e5d25c46a516792c6471b72af6dfd7bc9b993aea07e0` |
| `docs/evaluation/p3c_heldout_v35/v36_protocol/score_calibration30_v2.py` | 12,185 | `13f0a78decdc29a23f9b785d1b6461c8d17524e754cb456621e3b14d28e72d69` |

## 2. 冻结输入（`reports/p3c-human-blind-v35/`，git 忽略）

| 文件 | 字节 | SHA256 | 用途 |
|---|---:|---|---|
| `calibration/v2/calibration30_v2_key.json` | 6,082 | `8fd10b2635e3fe49178f36cf750f1ccb38130f0f7084f01d24eec403a9b9214c` | 30 条键与表哈希 |
| `calibration/v2/_v36_expect_rev3.json` | 13,372 | `51c046046f24228f3f29be77521e1c8dba074e64c6c04647f7dac0fc9e7f3f68` | rev3.2 context 基准（2026-11-30） |
| `calibration/v2/_v36_expect_rev3.1_2026-11-29.json` | 11,151 | `67c76749e6925ea419ef7ab9c52a9c90d8745b66a7916dcf8f02481eca086885` | rev3.1 归档（旧版） |
| `calibration/CAL_answers.json` | 3,012 | `1c3c9a0755ff53f43653abb77e9f8e21ccb072b604992851abfd4893df6679ab` | v1 人工作答（仅重复诊断） |
| `calibration/v2/agents/AG2/CAL2_answers.json` | 15,443 | `6f96151cc2740d875b1fe0798da96db63b5c907050e237a2cf88abcd87828375` | 历史 AG2 作答（含 fact card） |
| `calibration/v2/agents/AG3/CAL2_answers.json` | 16,553 | `441f5da6d3ed55170156bbc2b9bef57695e3983014d9fe8b62d270d53c4a4f6d` | 历史 AG3 作答（含 fact card） |

## 3. 离线复算

```powershell
python docs/evaluation/p3c_heldout_v35/v36_protocol/score_calibration30_v2.py `
  --base reports/p3c-human-blind-v35 `
  --answers reports/p3c-human-blind-v35/calibration/v2/agents/AG2/CAL2_answers.json `
  --out-dir /tmp/ros-repro
```

预期（AG2，2026-11-29 历史 rev3.1 复算）：

- context rev3.1：**22/30，κ 0.5812** → FAIL（κ < 0.6）。
- 旧 retest 诊断：**28/30，κ 0.8913**（仅诊断，不用于过线）。
- 已知 D1 三例 3/3 `unsupported`；`cannot_determine=0`。

当前 rev3.2（2026-11-30 落盘）复算：

```powershell
python docs/evaluation/p3c_heldout_v35/v36_protocol/score_calibration30_v2.py `
  --base reports/p3c-human-blind-v35 `
  --answers reports/p3c-human-blind-v35/calibration/v2/agents30_r3/AG1/CAL2_answers.json `
  --out-dir /tmp/ros-repro-rev32
```

预期：**27/30，κ 0.8477**；13 条裁决集 **13/13，κ 1.0**；gate **PASS**。
AG2 同；AG3 为 **26/30，κ 0.7993**。

换目录复算：把 `reports/p3c-human-blind-v35` 整体复制到目标目录，`--base` 指向副本；输出哈希应与上表一致。若基准版本不是 `rev3.1` / `rev3.2`、缺 `sheet_sha256`、缺 `paper_read`/`fact_card`，评分器直接报错。

## 4. 取用边界

- 答案、评分键、gold 只按显式路径取用；不得按 `status=effective` 扫描。
- 13 条记录是“用户标签 + owner 采纳 AI 裁决”，`not_pure_blind=true`；不得表述为纯人工盲标。
- 冻结输入在 `reports/`，不属于 git 交付面；跨机器复算必须显式携带并核对哈希。
