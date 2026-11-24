"""Run the v2.1 explicit-invalidation prompt patch on the affected LERF group.

The frozen STRICT_A_V6_PROMPT / STRICT_A_V2_PROMPT strings are not edited.
Only the task-local FULLTEXT_AMENDMENT is extended for this independent run.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))
sys.path.insert(0, str(REPO / "scripts"))

import judge_p1_support_fulltext as base  # noqa: E402

OUT = REPO / "reports" / "full-paper-test-llm" / "p1-support-fulltext-v2-1"
GROUPS = OUT / "groups_v2_1.json"
C08B = "BA:baseline:aioir_004:r2:06B"

EXPLICIT_INVALIDATION_AMENDMENT = """

## Explicit source invalidation (v2.1)

If the full source explicitly says that a quantitative result, reported score,
or baseline number used by a claim is "incorrect", "wrong", "erroneous", or
otherwise invalid, apply these rules:

- If the claim has one central assertion that asserts the invalidated number,
  or relies on it for a comparison, label that claim `unsupported`, not
  `partial`.  This applies even if a table still prints the number and the
  arithmetic comparison direction matches.
- If the claim is compound and also contains independently verifiable
  assertions that are not invalidated, label it `partial`, not `unsupported`.
  The reason must distinguish the valid and invalidated components.
- A table-like claim containing several independent values is compound: if
  only some values are invalidated, use `partial` rather than rejecting every
  value in the table.

Do not apply this rule to a different method or a different numeric value.
"""


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--profile", choices=("a_v6", "a_v2", "both"), default="both")
    parser.add_argument("--model", default="deepseek-flash")
    parser.add_argument("--base-url", default="https://api.deepseek.com")
    parser.add_argument("--api-key-file", type=Path, default=Path("D:/whale.txt"))
    parser.add_argument("--timeout", type=float, default=300.0)
    parser.add_argument("--all", action="store_true", help="run all groups instead of only LERF")
    parser.add_argument(
        "--out-subdir",
        default="",
        help="optional run subdirectory under the v2.1 artifact root",
    )
    args = parser.parse_args()

    payload = json.loads(GROUPS.read_text(encoding="utf-8"))
    groups = payload["groups"]
    if not args.all:
        groups = [
            g for g in groups if any(c["item_id"] == C08B for c in g["claims"])
        ]
        assert len(groups) == 1, len(groups)
    print(f"groups={len(groups)} claims={sum(len(g['claims']) for g in groups)}")
    base.FULLTEXT_AMENDMENT = base.FULLTEXT_AMENDMENT + EXPLICIT_INVALIDATION_AMENDMENT
    key = base._read_api_key_file(args.api_key_file)
    profiles = ["a_v6", "a_v2"] if args.profile == "both" else [args.profile]
    out_dir = OUT / args.out_subdir if args.out_subdir else OUT
    out_dir.mkdir(parents=True, exist_ok=True)
    base._write_json(
        out_dir / "prompt_patch.json",
        {
            "schema": "p1-support-fulltext-v2-1-prompt-patch",
            "base_prompts_unmodified": True,
            "amendment": EXPLICIT_INVALIDATION_AMENDMENT,
            "groups": [g["group_id"] for g in groups],
            "claims": sum(len(g["claims"]) for g in groups),
        },
    )
    for profile in profiles:
        summary = base.run_profile(
            groups,
            profile=profile,
            key=key,
            base_url=args.base_url,
            model=args.model,
            timeout=args.timeout,
            out_dir=out_dir,
        )
        print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
