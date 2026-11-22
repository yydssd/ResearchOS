"""Apply the user-confirmed effective promotion to the frozen v3.5 labels.

Metadata-only change: the 80 item labels are not edited. The script records a
canonical hash of the items before and after and updates the derived score/gate
provenance to point at the new gold file hash.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

REPO = Path(__file__).resolve().parents[5]
PACKET_DIR = REPO / "docs" / "evaluation" / "p3c_heldout_v35"
JUDGE_DIR = PACKET_DIR / "work" / "judge"
GOLD = PACKET_DIR / "labels_ai_consensus_v35.json"
SCORE = JUDGE_DIR / "score_v35.json"
GATE = JUDGE_DIR / "gate_eval_v35.json"
REVIEW = PACKET_DIR / "USER_REVIEW_V35.json"

STATUS = "HUMAN_REVIEWED_AI_GOLD_V6_BOUNDARY"
EVIDENCE_CLASS = "HUMAN_REVIEWED_AI_GOLD"
REVIEW_RECORD = "docs/evaluation/p3c_heldout_v35/USER_REVIEW_V35.json"


def read(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def write(path: Path, obj) -> None:
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def items_hash(items) -> str:
    payload = json.dumps(items, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def main() -> int:
    gold = read(GOLD)
    before_items_hash = items_hash(gold["items"])
    old_file_hash = hashlib.sha256(GOLD.read_bytes()).hexdigest()
    counts = gold["counts"]
    assert counts == {"supported": 44, "partial": 23, "unsupported": 13}, counts

    gold["human_confirmed"] = True
    gold["confirmed_by"] = "user"
    gold["confirmed_at"] = "2026-11-22"
    gold["status"] = STATUS
    gold["effective"] = True
    gold["evidence_class"] = EVIDENCE_CLASS
    gold["review_record"] = REVIEW_RECORD
    gold["items_sha256"] = before_items_hash
    gold["notes"] = [
        "两路独立 AI 标注（A/B）+ 第三路盲标裁决（C），模型均为 deepseek-flash，temperature=0，strict-a-v6 frozen prompt。",
        "用户 2026-11-22 审验全部 80 条 AI 标注并确认正确；随后明确确认将 gold 升为 effective。",
        "本次升级仅改 metadata：44/23/13 标签与 items 字节内容未改；items canonical sha256 见 items_sha256。",
        "A_v2 profile 只作诊断，不参与本 gold 或门禁。",
    ]
    write(GOLD, gold)
    new_file_hash = hashlib.sha256(GOLD.read_bytes()).hexdigest()
    after_items_hash = items_hash(read(GOLD)["items"])
    assert before_items_hash == after_items_hash, (before_items_hash, after_items_hash)

    provenance = {
        "status": STATUS,
        "evidence_class": EVIDENCE_CLASS,
        "human_confirmed": True,
        "effective": True,
        "label_mode": gold["label_mode"],
        "labeler": gold["labeler"],
        "confirmed_by": "user",
        "confirmed_at": "2026-11-22",
        "review_record": REVIEW_RECORD,
    }

    score = read(SCORE)
    score["gold_provenance"] = provenance
    score["gold_sha256"] = new_file_hash
    score["provisional"] = False
    score["mode"] = "re-verification against human-reviewed AI gold (effective=true)"
    write(SCORE, score)

    gate = read(GATE)
    gate["evidence_class"] = EVIDENCE_CLASS
    gate["gold_provenance"] = provenance
    gate["provisional"] = False
    gate["mode"] = "mechanical application of pre-registered gate policy to human-reviewed AI gold (effective=true)"
    gate["hash_checks"]["gold_sha_present"]["value"] = new_file_hash
    gate["acceptance"] = {
        "decision": "ACCEPT_A_V6_HUMAN_REVIEWED_GOLD",
        "accepted_by": "user",
        "accepted_at": "2026-11-22",
        "review_record": REVIEW_RECORD,
        "gold_review": "CONFIRMED_CORRECT",
        "effective": True,
        "labels_changed": False,
        "note": "User reviewed all 80 AI consensus labels and confirmed correct, then explicitly confirmed effective promotion. This is human-reviewed AI gold, not an independent human blind labelling; comparability to v3.3 remains false.",
    }
    write(GATE, gate)

    review = read(REVIEW)
    review["gold_sha256"] = new_file_hash
    review["gold_items_sha256"] = before_items_hash
    review["labels_changed"] = False
    review["human_review_confirmed"] = True
    review["effective"] = True
    review["effective_reason"] = "User reviewed all 80 AI consensus labels, confirmed correct, and explicitly confirmed effective promotion on 2026-11-22. This is human-reviewed AI gold, not an independent human blind labelling; comparability to v3.3 remains false."
    review["gate_consequence"] = "A_v6 gate PASS is accepted as effective for v3.5; no v3.6 rerun required for the accepted labels."
    review["gold_sha256_before_metadata_update"] = old_file_hash
    write(REVIEW, review)

    print(f"gold_file_sha256 {old_file_hash} -> {new_file_hash}")
    print(f"items_sha256 {before_items_hash} (unchanged)")
    print(f"score_sha256 {hashlib.sha256(SCORE.read_bytes()).hexdigest()}")
    print(f"gate_sha256 {hashlib.sha256(GATE.read_bytes()).hexdigest()}")
    print(f"review_sha256 {hashlib.sha256(REVIEW.read_bytes()).hexdigest()}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
