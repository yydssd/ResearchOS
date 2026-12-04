# 20 题复跑：completeness 0.567 → 0.800

日期：2026-12-04
基线：`dec33a7`（方法动词 + 020cf2 任务短语）
结论：方法句进 claim 后，20 题事实覆盖从 34/60 到 48/60，无题下降；L3 覆盖率 23/30 → 20/30 是模型侧随机性，不是本次改动；memo +65%。

## 数字

- completeness 34/60 → 48/60；逐题 010/012/013/014/015/016/018/019/020 上升，其余不变。
- 报告 claim 恒 12 条，未被方法句挤占。
- 30 次调用、68k/208k token、952 s；与改前同量级。
- memo 2.39 MB → 3.95 MB，最大 569 KB（`aioir_003`）。

## 注意

- L3 覆盖率的波动（23/30 对 20/30）来自模型输出与校验拒绝，claim 过滤词与 L3 无关；引用 L3 数字必须带 run id。
- `citation_support` 仍全部 `NOT_MEASURED`，completeness 不能当语义正确率。
- 剩余 12 条未覆盖 fact 的结构性原因见 `docs/evaluation/2026-12-04-five-zero-claim-coverage.md`（跨句 3、数值/allow 2）。

## 下一步建议

1. 改 memo 渲染：只展开报告选中的 12 条 claim、其证据与反证，账本其余部分折叠或只给计数；否则 claim 越多 memo 越不可读。
2. 跨句事实（012cf2、016cf1、018cf1）要么承认不可覆盖，要么做“同段多 claim 覆盖”的指标变体，需单独立项。
3. 推送与三方 DoD（Baseline 同轮、`citation_support` 人工金标）仍未动。

## 复核

`docs/evaluation/2026-12-04-methodverbs-twenty.md`；产物 `reports/bench-p8-methodverbs20/`。
