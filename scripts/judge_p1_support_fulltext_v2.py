"""Run A_v6 / A_v2 on the corrected 176-claim v2 packet.

Reads ``p1-support-fulltext-v2/groups_v2.json`` (built offline by
``build_p1_support_fulltext_v2.py``), calls the same frozen prompts as the v1
full-text pass, and writes labels under the v2 directory.  It never overwrites
the v1 labels or scores.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))
sys.path.insert(0, str(REPO / "scripts"))

from judge_p1_support_fulltext import (  # noqa: E402
    _read_api_key_file,
    _write_json,
    run_profile,
)

OUT_ROOT = REPO / "reports" / "full-paper-test-llm" / "p1-support-fulltext-v2"
GROUPS = OUT_ROOT / "groups_v2.json"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--profile", choices=("a_v6", "a_v2", "both"), default="both")
    parser.add_argument("--model", default="deepseek-flash")
    parser.add_argument("--base-url", default="https://api.deepseek.com")
    parser.add_argument("--api-key-file", type=Path, default=Path("D:/whale.txt"))
    parser.add_argument("--timeout", type=float, default=300.0)
    parser.add_argument("--limit", type=int, default=None)
    args = parser.parse_args()

    payload = json.loads(GROUPS.read_text(encoding="utf-8"))
    groups = payload["groups"]
    print(f"groups={len(groups)} claims={sum(len(g['claims']) for g in groups)}")
    for group in groups:
        print(
            f"  {group['group_id']}: claims={len(group['claims'])} "
            f"chars={group['source_chars']}"
        )
    key = _read_api_key_file(args.api_key_file)
    profiles = ["a_v6", "a_v2"] if args.profile == "both" else [args.profile]
    OUT_ROOT.mkdir(parents=True, exist_ok=True)
    _write_json(
        OUT_ROOT / "groups_v2_manifest.json",
        {
            "schema": "p1-support-fulltext-groups-v2",
            "model": args.model,
            "profiles": profiles,
            "n_claims": payload["n_claims"],
            "system_claim_counts": payload["system_claim_counts"],
            "groups": [
                {
                    "group_id": g["group_id"],
                    "task_id": g["task_id"],
                    "source_title": g["source_title"],
                    "source_chars": g["source_chars"],
                    "source_sha256": g["source_sha256"],
                    "claim_ids": [c["item_id"] for c in g["claims"]],
                }
                for g in groups
            ],
        },
    )
    for profile in profiles:
        summary = run_profile(
            groups,
            profile=profile,
            key=key,
            base_url=args.base_url,
            model=args.model,
            timeout=args.timeout,
            out_dir=OUT_ROOT,
            limit=args.limit,
        )
        print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
