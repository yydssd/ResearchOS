"""Post-hoc A v5 (scope-conserving) diagnostic probe on the P3c v3.3 N layer.

A v5 refines the V4 rules with bidirectional scope conservation and subject-
anaphora resolution. This is a POST-HOC candidate: it is evaluated on the same
60 N claims that motivated the rules, so it is not a held-out gate and cannot
replace A V2 or A v4. The API key is read only from the key file and is never
printed or persisted.

Usage::

    python docs/evaluation/p3c_heldout_v3/probe_v33/run_v5_probe.py \
        --api-key-file <api-key-file>
"""
from __future__ import annotations

import argparse
from pathlib import Path
import sys

REPO = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(REPO / "docs" / "evaluation" / "p3c_heldout_v3" / "probe_v32"))
import run_probe_judges as rp  # noqa: E402

PROBE_DIR = rp.PACKET_DIR / "probe_v33"

JUDGE = {
    "key": "A_v5",
    "profile": "strict-a-v5",
    "labels": "judge_A_v5_v33.json",
    "raw": "judge_A_v5_v33_raw.jsonl",
    "cost": "cost_A_v5.json",
}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--api-key-file", type=Path, required=True)
    parser.add_argument("--base-url", default="https://api.deepseek.com")
    parser.add_argument("--group-size", type=int, default=12)
    args = parser.parse_args(argv)

    key = rp.japi._read_api_key_file(args.api_key_file)
    if not key:
        print("NO_CREDENTIAL: key file empty")
        return 3

    packet = rp._read_json(rp.PACKET_DIR / "packet.json")
    claims = [c for c in packet["claims"] if c["layer"] == "N"]

    # Repoint the module-level probe output directory to probe_v33 before run_one
    # resolves the labels / raw / cost paths.
    rp.PROBE_DIR = PROBE_DIR
    PROBE_DIR.mkdir(parents=True, exist_ok=True)

    cost = rp.run_one(JUDGE, claims, key=key, base_url=args.base_url,
                      group_size=args.group_size)
    print({"judge": cost["judge"], "requests": cost["requests"],
           "tokens": cost["totals"]["total_tokens"]})
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
