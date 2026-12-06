# 2026-12-06 测试从“长期 22 红”变成可判定

## 问题

`reports/` 是 gitignored 的运行产物目录（冻结 scorecard、bench.db、评审包）。有 22 条
测试直接读这些文件，在没有产物的机器（包括新 clone 与 CI）上以
`FileNotFoundError` 失败。于是本地全量 pytest 永远是红的，每次改动只能靠
`Compare-Object` 手工比对失败清单来证明“没有新增失败”。回归信号被 22 个噪声盖住。

## 改法

`tests/conftest.py` 增加 `require_artifacts(*paths)`：路径缺失时 `pytest.skip`，
原因里写明缺的是哪个 gitignored 路径。缺失时跳过的测试，在有产物的机器上照常执行。

覆盖的 22 条分布在 8 个文件：

- `test_conclusion_basis.py`（round3 memo 字节不变）
- `test_judge_citation_support.py`（6 条，round3 bench.db；模块级 `requires_db` 标记，
  同文件里不依赖产物的 1 条仍执行）
- `test_p1_human_review.py`（2 条）
- `test_p1_support_fulltext.py`（1 条）
- `test_p3c_expand_packet.py`（7 条，p3c 的 DB）
- `test_render_p8_reports_max_claims.py`（按 manifest 的 run 逐个判断）
- `test_report_hard_negatives.py`（2 条，judge_A + round4 DB）
- `test_report_support_packet.py`（2 条）

`data/`（PDF/HTML 语料）同样被 gitignore，`test_benchmark_corpus.py` 早已自带
“data 缺失则 skip”，这次没有改动它。

## 结果

本机（`reports/` 部分存在、部分缺失）全量 pytest **exit 0**；缺失产物的用例显示为
`skipped`，跳过原因带绝对路径。有产物的用例不受影响。

## CI

新增 `.github/workflows/pytest.yml`：push 到 `master`/`main` 与 PR 时，在
ubuntu-latest + Python 3.12 上 `pip install -e ".[dev]"` 后跑 `python -m pytest -q`。
仓库此前没有任何 CI 配置。

注意：CI 环境没有 `reports/` 与 `data/`，因此这些用例在 CI 上是 skip；CI 保证的是
“不依赖冻结产物的那部分”始终绿。真实语料上的基准仍要在有产物的机器上跑。

## 不能说什么

- 这不是“测试全部覆盖”：跳过的是 22 条依赖冻结产物的断言，其中包含 round3 memo
  字节锁、P1 评审包计数、P3c 清单计数等。它们仍然只在本地有产物时有意义。
- CI 通过不等于基准通过；benchmark 的 5 题与 20 篇留出集仍需本地执行并读 scorecard。

## 复现

```powershell
cd D:\ResearchOS
$env:PYTHONPATH='src'
D:\Anaconda\python.exe -m pytest
```
