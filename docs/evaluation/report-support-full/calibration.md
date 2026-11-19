# Report-level calibration（独立子 agent + 证据裁决）

- 独立标注：**34 supported / 1 partial / 0 unsupported / 0 unclear**
- A vs sub-agent：34/35
- B vs sub-agent：33/35
- 证据裁决后：**33 supported / 2 partial**；strict 0.9429，lenient 1.0000

## 两条争议

| claim | A | B | subagent | adjudicated | 理由 |
|---|---|---|---|---|---|
| report:aioir_005:01 | supported | partial | supported | partial | The report drops the qualifier 'reducing diffusion steps'; the 24.75 dB drop is tied to that setting, so partial. |
| report:aioir_004:03 | supported | supported | partial | partial | The same source footnote says the DeepUPE5 quantitative results in [100] are incorrect; the claimed 0.69 dB gap cannot be treated as a clean supported comparison. |

## 边界

The sub-agent is an independent model annotator, not a human calibration study. The adjudicated estimate is reported separately and must not be relabeled as human-verified.

这不是人类校准；`SCREENING_ONLY` 的 κ 门禁仍未满足。
