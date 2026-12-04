# L3 引文支持检查 — 2026-12-04

基线：`2f78e63`（真实 arXiv 页面表格加固已提交，未推送）。

## 问题

审计给出的 L3 失败：引文说“编码器保留高频”，陈述说“编码器丢弃高频”，
`validate_description` 仍接受该点，因为两边内容词重合（encoder / high / frequency /
details）达到 `_MIN_SHARED_WORDS=2`。这说明“引文找得到”不等于“引文支持结论”。

## 改动

`research/method_description.py` 在原有词重叠门槛之后加一组保守检查：

| 检查 | 规则 | 拦截的错误 |
| --- | --- | --- |
| 否定极性 | 陈述与引文的否定词出现状态不一致即拒绝（`not/no/never/without/cannot/fails to`） | “does not preserve” 被当成 “preserves” |
| 方向反转 | 5 组成对动词：preserve/keep/retain ↔ discard/drop/remove；increase/raise ↔ decrease/reduce；improve/enhance ↔ degrade/worsen；before/earlier ↔ after/later；fixed/frozen ↔ learnable/finetune | “discards high frequencies” 被当成 “preserves high frequencies” |
| 小数数值 | 陈述中的小数（`0.47`、`31.11`）必须出现在引文里 | 引文没有的增益/数值被写成有据 |
| 数据集 | 陈述与引文都点名数据集且不一致时拒绝 | 引文在 SIDD、陈述说在 GoPro |

命中任一项仍记 `METHOD_STATEMENT_UNSUPPORTED`，只丢该点，不影响其他点或整份回答。

## 验收

- 新增 5 条单测：方向反转、否定、引文没有的小数、数据集不一致，以及同极性改写
  （retain/preserve）必须保留，防止检查退化成短语匹配。
- `test_method_description.py` 15 passed；描述器与集成合计 **28 passed**。

## 边界

- 这不是语义判官，只覆盖词重叠必然判错的几类；条件（训练协议、backbone）、语气
  （always vs can）、非小数数值仍未覆盖。
- 否定词按出现状态而非极性数量处理：`not only ... but ...` 这类结构可能误伤。
- 审计要求的“否定/数值/条件/语气四类成对人工标注”尚未建立；本批只给出可回归的规则，
  不能对外宣称总体语义准确率。
- 仍未调用付费模型。

## 复核入口

```powershell
$env:PYTHONPATH='src'
& 'D:\Anaconda\python.exe' -m pytest -q tests/unit/test_method_description.py tests/unit/test_method_describer.py tests/integration/test_method_description_run.py
```
