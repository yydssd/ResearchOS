# 当前 30 条 citation-support 人工复核评分

- 状态：**HUMAN_REVIEW_30_FAILED_GATE**
- n：30
- exact：70.0%
- Cohen's κ：-0.1157
- PABAK：0.4000
- 门禁：kappa >= 0.60 on 30 items with more than one human label

## 分系统

| 系统 | n | exact | κ |
|---|---:|---:|---:|
| BA | 10 | 80.0% | -0.0526 |
| BB | 10 | 60.0% | -0.1111 |
| ROS | 10 | 70.0% | -0.1538 |

## 边界

Boundary-enriched: all non-supported AI items were included. No prevalence estimate; this is an agreement/kappa check, not a population accuracy.

本评分不改变 `report_citation_support=NOT_MEASURED`；未通过门禁时也不能用这批标签校准主指标。

## 与旧人工锚点冲突

- `ROS:report:aioir_005:01`：本次 `supported`，旧裁决 `partial`
- `ROS:report:aioir_004:03`：本次 `supported`，旧裁决 `unsupported`