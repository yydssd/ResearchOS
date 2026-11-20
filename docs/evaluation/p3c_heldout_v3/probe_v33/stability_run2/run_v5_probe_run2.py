"""Stability second-pass runner for strict-a-v5 on the same v3.3 N packet.

Thin wrapper over ``run_probe_judges.run_one``. Same profile, same packet,
temperature 0, 5 groups x 12. Writes ONLY into this ``stability_run2``
directory; the first-pass ``judge_A_v5_v33.json`` / ``_raw.jsonl`` /
``cost_A_v5.json`` are never touched. The API key is read only from the key
file and is never printed or persisted.

This is a same-prompt re-run stability check, NOT a second independent judge.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[5]
sys.path.insert(0, str(REPO / "docs" / "evaluation" / "p3c_heldout_v3" / "probe_v32"))
import run_probe_judges as rp  # noqa: E402

PROBE_DIR = Path(__file__).resolve().parent

JUDGE = {
    "key": "A_v5_run2",
    "profile": "strict-a-v5",
    "labels": "judge_A_v5_v33_run2.json",
    "raw": "judge_A_v5_v33_run2_raw.jsonl",
    "cost": "cost_A_v5_run2.json",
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

    rp.PROBE_DIR = PROBE_DIR
    PROBE_DIR.mkdir(parents=True, exist_ok=True)

    cost = rp.run_one(JUDGE, claims, key=key, base_url=args.base_url,
                      group_size=args.group_size)
    print({"judge": cost["judge"], "requests": cost["requests"],
           "tokens": cost["totals"]["total_tokens"]})
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
