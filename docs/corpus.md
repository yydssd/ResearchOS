# 基准语料（benchmark corpus）

`benchmarks/tasks/` 里的每个任务都直接指定它允许使用的语料文件，并用 `sha256` 钉住。语料本身是第三方 PDF/HTML，**不入库**：本机 `data/` 共 21 个文件、405.9 MB，其中单个 PDF 最大 37.3 MB；提交它们会让仓库无法克隆，也不解决版权问题。

任务文件就是语料清单：20 个任务共 30 条 source 引用、覆盖 21 个唯一文件，30 条全部带 `sha256`，20 条带 `arxiv_id`。同一个文件被多个任务引用时，哈希必须一致（有测试守着）。

## 检查本机语料

```powershell
python -m research_os.cli corpus
```

输出每个任务的 `可用/总数` 与不可用原因：

```
task            sources  issues
aioir_001        3/3     -
...
corpus: 20 task(s), 30 source reference(s) over 21 file(s), 30 ok, 0 unusable
```

- `--strict`：任一 source 缺失或哈希不符时退出码 1，适合脚本/发布前检查。
- `--json`：每条 source 一行（task、key、path、status、arxiv_id、sha256），用于把清单带到另一台机器核对。
- `--task aioir_001`：只看指定任务（可重复）。

`bench` 在语料缺失时不会中途崩溃：该任务直接记为 `CORPUS_MISSING`，错误里带 source key 和原因。`corpus` 是跑 `bench` 之前的体检入口。

## 迁移到另一台机器

1. 从已有语料的机器复制整个 `data/pdfs/` 与 `data/html/`（保持文件名不变）。
2. 运行 `python -m research_os.cli corpus --strict`。
3. 全部 `ok` 后再跑 `bench`。

文件名是内容哈希（`v1-<sha16>.pdf`、`v1h-<sha16>.html`），不是论文标题，所以不能靠改名修复；哈希不符就说明文件内容不同。

## CI 边界

CI（`.github/workflows/pytest.yml`）没有这 405.9 MB，因此：

- 需要真实文件的用例（`test_all_critical_facts_exist_in_named_corpus`）继续 skip；
- 不需要文件的契约用例在 CI 上运行：每个 source 必须有 `sha256`、同一路径在多个任务里必须同一哈希、五个 seed 任务各 3 条 critical fact 且有 scope issue。
- 带语料的 benchmark 仍只能在有 `data/` 的机器上跑，这一点没有因为 `corpus` 命令而改变。

## 当前状态（2026-12-06）

本机 20/20 任务、30/30 source 可用；`bench` 的五任务 baseline 与 20 篇留出集都基于这份语料。30 条引用中 9 条没有 `arxiv_id`（多为 CVF/出版社 PDF），无法从元数据自动重下，迁移时只能复制文件。
