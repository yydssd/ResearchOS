# P3c v3.2 — 15 条盲审输出 schema（两路审计共用）

两路审计各自独立产出**同一个 JSON 结构**，不允许互相参考。

## 文件

- Auditor A → `docs/evaluation/p3c_heldout_v3/probe_v32/audit_15/auditor_a/audit_a.json`
- Auditor B → `docs/evaluation/p3c_heldout_v3/probe_v32/audit_15/auditor_b/audit_b.json`

## 结构

```json
{
  "schema": "p3c-v32-audit15-auditor-v1",
  "auditor": "auditor_a | auditor_b",
  "rubric": "annotation_spec_v2 evidence-only; annotation_spec_v2 §1-§6 only",
  "n": 15,
  "summary": {"supported": 0, "partial": 0, "unsupported": 0},
  "labels": {
    "w3b:n:aioir_XXXX": {
      "label": "supported | partial | unsupported",
      "clause": "§1.3 | §4 | §6.3 | ...",
      "reason": "1-3 句，必须点名具体差距：哪个实体/数值/范围/结果强度/比较对象没被 evidence 覆盖",
      "claim_quote": "claim_text 的逐字子串，承载问题的那个短语/分句",
      "evidence_quote": "evidence_text 的逐字子串（若取自 source_excerpt，前缀 excerpt:），即 evidence 实际写了什么",
      "window_note": "若用了 source_excerpt 的前句/后句/脚注，写明用了哪一句；没用写 none",
      "confidence": "high | medium | low"
    }
  }
}
```

## 硬性要求

1. 15 条一条不缺、claim_id 与输入包完全一致、不得新增或漏项。
2. `label` 只能是 `supported` / `partial` / `unsupported` 三选一；本批**不使用** `unclear`。
3. `claim_quote` 必须是 `claim_text` 的**精确子串**；`evidence_quote` 必须是 `evidence_text`（或加前缀 `excerpt:` 的 `source_excerpt`）的**精确子串**。保留原文件里的 `ﬁ`、`ﬂ` 连字与断行连字符，不得规范化为 `fi`/`fl`、不得合并断词。
4. `reason` 里不得引用论文常识或外部知识；只能引用 claim_text / evidence_text / source_excerpt 内的内容。
5. `supported` 条目也要给出 `claim_quote`（被命中的核心断言）与 `evidence_quote`（逐字命中处），reason 说明实体、数值、比较对象、限定条件逐项命中。
6. 全称量词（`all` / `every` / `any` / `always` / `For every ...`）在 claim 出现而 evidence 无同 scope 全称 → `partial`，clause 写 `§4`；范围只覆盖某个数据集/设置而 claim 写成全局 → 同样 `§4`。
7. 实体/方法名被替换 → `unsupported`（§1.3 / §6.3）；核心数值被替换 → `unsupported`；evidence 只是图注/表注而 claim 断言优劣结论 → `unsupported`（§6.1）。
8. 每条判定必须能在 evidence 或 excerpt 中指出具体位置；指不出位置的不得写 `partial` 充数。
