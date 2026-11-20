"""Post-hoc A v4 diagnostic probe on the P3c v3.2 N layer.

A v4 adds three evidence-only rules identified by the v3.2 gold audit:
universal-quantifier scope, central absent numbers, and caption-only results.
This is a POST-HOC candidate: it is evaluated on the same 53 labels that
motivated the rules, so it is not a held-out gate and cannot replace A V2.

Usage::

    python docs/evaluation/p3c_heldout_v3/probe_v32/run_v4_probe.py \
        --api-key-file <api-key-file>
"""
from __future__ import annotations

import argparse
from pathlib import Path
import sys

REPO = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(Path(__file__).resolve().parent))
import run_probe_judges as rp  # noqa: E402

JUDGE = {
    "key": "A_v4",
    "profile": "strict-a-v4",
    "labels": "judge_A_v4_v32.json",
    "raw": "judge_A_v4_v32_raw.jsonl",
    "cost": "cost_A_v4.json",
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
    rp.PROBE_DIR.mkdir(parents=True, exist_ok=True)
    cost = rp.run_one(JUDGE, claims, key=key, base_url=args.base_url,
                      group_size=args.group_size)
    print({"judge": cost["judge"], "requests": cost["requests"],
           "tokens": cost["totals"]["total_tokens"]})
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
