# 30 条 citation-support 用户复审裁决

- 状态：**USER_ADJUDICATED_AI_PREFERRED**
- n：30
- 人工原标签：{'supported': 27, 'partial': 2, 'unsupported': 1}
- AI 标签：{'supported': 24, 'unsupported': 2, 'partial': 4}
- 用户裁决后：{'supported': 24, 'unsupported': 2, 'partial': 4}
- 分歧：9 条，全部按 AI 标签裁决

## 边界

用户在看过 AI 标签后复审，因此这不是盲标人工金标，不能用来升级
`citation_support`，也不能估计 AI 正确率；它只记录项目所有者接受了
这一版 AI 判定。

## 分歧明细

| review_id | item_id | 系统 | 人工 | AI/裁决 |
|---|---|---|---|---|
| CAL-05 | `ROS:report:aioir_002:07` | ROS | partial | supported |
| CAL-08 | `BB:baseline:aioir_005:r1:04` | BB | supported | unsupported |
| CAL-10 | `BA:baseline:aioir_001:r1:05` | BA | supported | partial |
| CAL-11 | `BA:baseline:aioir_001:r1:01` | BA | unsupported | supported |
| CAL-14 | `BB:baseline:aioir_003:r2:06` | BB | supported | partial |
| CAL-17 | `ROS:report:aioir_005:01` | ROS | supported | partial |
| CAL-21 | `BB:baseline:aioir_005:r2:03` | BB | supported | unsupported |
| CAL-23 | `BB:baseline:aioir_003:r2:03` | BB | partial | supported |
| CAL-28 | `ROS:report:aioir_004:03` | ROS | supported | partial |

## 与旧人工锚点仍冲突

- `ROS:report:aioir_004:03`：本次裁决 `partial`，旧裁决 `unsupported`
