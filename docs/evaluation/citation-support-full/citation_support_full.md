# Citation-support full report (deepseek-flash)

> **2026-11-18 校准结论：本报告的 strict/lenient 只能作“模型判官筛查结果”，不能作主质量指标。** 50 条互盲独立标注与 judge A 的 agreement 为 **68.0%**、Cohen's κ **0.3025（<0.60）**；P1b 16 条第三裁决显示 judge A **10/16=62.5%**、子 agent **2/16=12.5%**，且 16/16 分歧均为片段/表格/证据错配；因此低 κ 首先指向 **claim 构造**，不是 judge 全面判错，但判官仍无真人验证。详见 `docs/evaluation/2026-11-18-p8-citation-calibration.md`、`reports/p8-closeout-p8-real/calibration_comparison.json` 与 `adjudication_comparison.json`。本报告其余数字保留原样，不重算。

- Model: `deepseek-flash`
- Annotator identity: `model-annotated, annotator model identity unavailable`
- Claim-level denominator: **921 supported claims** (1,004 total claims = 921 SUPPORTED + 83 UNSUPPORTED; 1,007 SUPPORTS relations only for locatability)
- Strict supported: **92.182%** (849/921)
- Lenient supported+partial: **94.245%**
- Label distribution (A, 921): **partial 19, supported 849, unclear 45, unsupported 8**
- Label distribution (B, 200): **partial 7, supported 176, unclear 15, unsupported 2**
- Wilson 95% CI (strict): **[90.268%, 93.746%]**
- A/B agreement (200 double): **93.000%**; Cohen's κ **0.7119**
- Judge B on its 200 double rows: strict **88.000%**, lenient **91.500%**

## Judge-sensitivity contrast

- Wrong-evidence pairs: **50**; expected `unsupported`.
- Judge A detected **50/50** (100.0%); Judge B **50/50** (100.0%).
- This is a sensitivity probe, not part of the 921-claim support rate.

## Judge API usage

- A: **23** calls, 319,910 prompt + 162,925 completion tokens.
- B: **10** calls, 71,060 + 56,631 tokens.
- Contrast A/B: **3 / 3** calls, 16,309 + 16,309 prompt tokens, 5,765 + 4,005 completion tokens.
- Total: **39** calls, **423,588** prompt / **229,326** completion tokens; returned model ids: deepseek-flash.
- This is judge-call usage, not the P8 token-accounting metric; no USD estimate is made.

## Constructional ceiling

- `claim_text == evidence_text` (stripped): **908/921 = 98.59%**.
- A high strict rate therefore cannot be read as proof that the evidence supports a broader scientific claim; it primarily says the quoted sentence is the cited sentence.

## All-claim boundary

- 83/1,004 = 8.26% is an all-claim unsupported rate; the primary `unsupported_claim_rate` remains **0/110 major claims** and must not be replaced by 83/1,004.

## Per-task

| task | n | strict | lenient |
|---|---:|---:|---:|
| `aioir_001` | 195 | 85.64% | 89.74% |
| `aioir_002` | 169 | 95.86% | 96.45% |
| `aioir_003` | 223 | 93.27% | 95.07% |
| `aioir_004` | 165 | 89.70% | 92.73% |
| `aioir_005` | 169 | 97.04% | 97.63% |

## Per-run

| run | n | strict | lenient |
|---|---:|---:|---:|
| `run_484d45633b4a` | 195 | 85.64% | 89.74% |
| `run_74465498b8b5` | 165 | 89.70% | 92.73% |
| `run_ccb5d46857ae` | 223 | 93.27% | 95.07% |
| `run_d6ae771aa9d3` | 169 | 97.04% | 97.63% |
| `run_e41db3561b85` | 169 | 95.86% | 96.45% |

## Boundaries

- Labels are model-annotated; no human review was performed. They are not frozen ground truth.
- The `claim==evidence` construction means support is partly guaranteed by construction; the contrast probe is the only check that the judge can reject wrong evidence.
- The 83 UNSUPPORTED claims are excluded from the claim-level support denominator; they remain an all-claim boundary.
- This report does not claim `citation_support` proves scientific truth; it measures whether the cited evidence supports the claim as written.
