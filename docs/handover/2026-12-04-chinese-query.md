# 中文问题检索守卫与 --query 覆盖 — 2026-12-04

基线：`9e94000`（MVP brief / conclusion trace 已提交，未推送）。

## 问题

审计实测 `鸟类惊飞距离和衣服颜色有什么关系？`，`extract_keyterms` 用
`[^a-z0-9-+]` 分词，CJK 全被替换成空格，返回空列表，`build_queries` 返回 `[]`；
discovery 发 0 个查询，最后报“no candidates discovered”。用户看到的是“没找到”，
实际是“查询词没生成”。

## 改动

1. `sources/query.py` 新增 `has_cjk` 与 `query_language_hint`：纯中文且 ASCII 分词为空时
   返回 True。`extract_keyterms` / `build_queries` 对空输入仍返回 `[]`，没有把中文硬拆成
   无意义字符 n-gram。
2. `run --live` 与 `discover` 在创建 run / 访问网络前检查：纯中文且未给 `--query` 时
   直接退出码 2，提示提供英文关键词或改用 `--source`。不伪造查询，也不发空查询。
3. 两个命令新增可重复的 `--query`，显式查询原样传给 `Supervisor.run_source_discovery`；
   `discover --fixture` 仍可配合 `--query` 复放。
4. README 说明中文 `--live` 需要 `--query`。

## 验收

- `test_query.py`：纯中文 `extract_keyterms == []`、`query_language_hint True`；
  中英混合（含 ASCII 词）不触发守卫；英文正常。
- `test_cli_sources.py`：
  - 纯中文 `discover` 无 `--query` → 退出码 2，stderr 含 `no searchable ASCII key terms`
    与 `--query`；
  - 纯中文 + `--query "bird flight initiation distance clothing color"` + `--fixture`
    → 退出码 0，打印该查询。
- query/CLI 相关 **14 passed**。

## 边界

- 不做机器翻译，也不引入 jieba/pkuseg；中文问题仍不能自动变成英文检索词。
- 纯中文 + `--source` 本地论文不受影响，问题原文照常进入 memo。
- `query_language_hint` 只看“有没有 ASCII 词”，中英混合会放行；若英文词只是
  “the/of” 之类停用词，仍可能生成空查询，属于后续可收紧的边界。
- 未调用付费模型；未推送。
