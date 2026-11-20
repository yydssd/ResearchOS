# P3c verbatim bypass — 0 API evidence

This directory contains the reproducible local rescore for the deterministic
verbatim-support pre-pass.

- `dev_83_score.json` / `dev_83_score.md`: 83 dev claims, A V2/A v3/B before/after.
- `heldout_101_score.json` / `heldout_101_score.md`: 101 held-out v2 originals,
  A V2/A v3/B before/after.

Reproduce (0 API):

```bash
python scripts/score_verbatim_bypass.py \
  --packet-dir docs/evaluation/p3c_heldout_v2 \
  --human-labels docs/evaluation/p3c_heldout_v2/labels_user.v2_hardcase.json \
  --judge A_v2=docs/evaluation/p3c_heldout_v2/probe/judge_A_v2_heldout.json \
  --judge A_v3=docs/evaluation/p3c_heldout_v2/probe/judge_A_v3_heldout.json \
  --judge B=docs/evaluation/p3c_heldout_v2/probe/judge_B_heldout.json \
  --out-json docs/evaluation/p3c_verbatim_bypass/heldout_101_score.json \
  --out-md docs/evaluation/p3c_verbatim_bypass/heldout_101_score.md
```

Main report: `docs/evaluation/2026-11-21-p3c-verbatim-bypass.md`.

Status: `PROBE_ONLY / NOT_A_GATE`; no prompt change; gate unchanged.
