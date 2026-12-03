"""Check the material required to receive a hardbatch2 blind annotation."""

import argparse
import hashlib
import json
import re
from pathlib import Path


LABELS = {"supported", "partial", "unsupported", "cannot_determine"}
DIMENSIONS = {"D1", "D2", "D3", "D4", "D5"}
PAGE_MARKER = re.compile(r"\[\[page=(\d+)\]\]")


def read_json(path):
    def unique_keys(pairs):
        values = dict(pairs)
        if len(values) != len(pairs):
            raise ValueError(f"Duplicate JSON key in {path}")
        return values

    return json.loads(path.read_text(encoding="utf-8-sig"), object_pairs_hook=unique_keys)


def normalized(value):
    return "".join(value.casefold().split()) if isinstance(value, str) else ""


def located(quote, page, pages):
    value = normalized(quote)
    return bool(value) and type(page) is int and value in pages.get(page, "")


def covers_fulltext(ranges, size):
    if not isinstance(ranges, list) or not ranges:
        return False
    pairs = []
    for span in ranges:
        if isinstance(span, dict):
            span = [span.get("start"), span.get("end")]
        if not isinstance(span, list) or len(span) != 2 or any(type(bound) is not int for bound in span):
            return False
        pairs.append(span)
    end_seen = 0
    for start, end in sorted(pairs):
        if not 0 <= start <= end_seen or not start < end <= size:
            return False
        end_seen = max(end_seen, end)
    return end_seen == size


def check_answer(answer, item, pages, identity_required, scope_required):
    failures, advisories = [], []
    if not isinstance(answer, dict) or answer.get("label") not in LABELS:
        return ["invalid or missing answer label"], advisories

    label = answer["label"]
    step = answer.get("label_step")
    dimensions = answer.get("dimensions")
    if type(step) is not int or step not in range(1, 7):
        failures.append("invalid label_step")
    if not isinstance(dimensions, list) or any(d not in DIMENSIONS for d in dimensions):
        failures.append("invalid dimensions")
    elif label == "partial" and (len(dimensions) != 1 or dimensions[0] not in {"D3", "D4", "D5"}):
        failures.append("partial requires one D3/D4/D5 dimension")
    for field in ("basis", "rationale"):
        if not normalized(answer.get(field)):
            failures.append(f"missing {field}")

    claim_np = normalized(answer.get("claim_np"))
    evidence_np = normalized(answer.get("evidence_np"))
    quote = answer.get("evidence_quote")
    if not claim_np or claim_np not in normalized(item["claim_text"]):
        failures.append("claim_np not found in claim")
    if not evidence_np or evidence_np not in normalized(quote):
        failures.append("evidence_np not found in evidence_quote")
    if not located(quote, answer.get("evidence_page"), pages):
        failures.append("evidence_quote not found on cited page")
    if answer.get("paper_read") is not True or not normalized(answer.get("fact_card")):
        failures.append("missing fulltext/fact_card reference")

    if identity_required and label != "unsupported":
        identity = answer.get("identity_2b")
        if not isinstance(identity, dict) or not normalized(identity.get("reason")):
            failures.append("DEF-01 missing identity comparison or exclusion reason")
        else:
            quotes = []
            for key in ("sentence_a", "sentence_b"):
                sentence = identity.get(key)
                if not isinstance(sentence, dict) or not located(
                    sentence.get("quote"), sentence.get("page"), pages
                ):
                    failures.append(f"DEF-01 {key} not found on cited page")
                    continue
                quotes.append(normalized(sentence["quote"]))
                if any(not normalized(sentence.get(field)) for field in ("subject", "relation", "conditions")):
                    failures.append(f"DEF-01 {key} missing proposition fields")
            if len(quotes) == 2 and quotes[0] == quotes[1]:
                failures.append("DEF-01 both citations are the same")
    if scope_required and label == "supported" and not normalized(answer.get("support_scope_reason")):
        advisories.append("DEF-03 missing support scope/baseline reason")
    return failures, advisories


def check_receipt(bundle, scope, submission):
    items = read_json(bundle / "hard60_input_bundle.json")["items"]
    papers = read_json(bundle / "corpus_index.json")["papers"]
    scope = read_json(scope)
    document = read_json(submission / "answers.json")
    answers = document["answers"]
    expected = {item["task_id"] for item in items}
    identity_ids = set(scope["identity_2b"])
    scope_ids = set(scope["support_scope"])
    if len(items) != 60 or len(expected) != 60 or len(identity_ids) != 6 or len(scope_ids) != 12:
        raise ValueError("Incorrect task or check counts")
    if (identity_ids | scope_ids) - expected or identity_ids & scope_ids:
        raise ValueError("Invalid private reception scope")

    blockers, advisories = {}, {}
    if set(answers) != expected:
        blockers["task_ids"] = {"missing": sorted(expected - set(answers)), "extra": sorted(set(answers) - expected)}

    pages_by_paper = {}
    for paper in papers:
        paper_id = paper["paper"]
        source = bundle / paper["text_file"]
        if hashlib.sha256(source.read_bytes()).hexdigest() != paper["sha256_txt"]:
            raise ValueError(f"Text fingerprint mismatch for {paper_id}")
        content = source.read_text(encoding="utf-8")
        parts = PAGE_MARKER.split(content)
        pages_by_paper[paper_id] = {
            int(parts[index]): normalized(parts[index + 1]) for index in range(1, len(parts), 2)
        }
        card_path = submission / "fact_cards" / f"{paper_id}.json"
        if not card_path.is_file():
            blockers[paper_id] = ["missing fact card"]
            continue
        card = read_json(card_path)
        if (
            card.get("sha256_txt") != paper["sha256_txt"]
            or card.get("chars_total") != len(content)
            or card.get("chars_read") != len(content)
        ):
            blockers[paper_id] = ["fact card text fingerprint or character count mismatch"]
        elif not covers_fulltext(card.get("read_ranges"), len(content)):
            blockers[paper_id] = ["fact card read ranges do not cover the full text"]
    if not (submission / "reading_log.md").is_file():
        blockers["reading_log"] = ["missing reading log"]

    for item in items:
        task_id = item["task_id"]
        if task_id in answers:
            failure, advisory = check_answer(
                answers[task_id], item, pages_by_paper[item["paper"]],
                task_id in identity_ids, task_id in scope_ids,
            )
            if failure:
                blockers[task_id] = failure
            if advisory:
                advisories[task_id] = advisory
    return {
        "agent": document.get("agent"),
        "answer_count": len(answers),
        "cannot_count": sum(
            isinstance(answer, dict) and answer.get("label") == "cannot_determine"
            for answer in answers.values()
        ),
        "blockers": blockers,
        "advisories": advisories,
        "material_complete": not blockers and not advisories,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bundle", required=True, type=Path)
    parser.add_argument("--scope", required=True, type=Path, help="Private list of anonymous task IDs")
    parser.add_argument("--submission", required=True, type=Path)
    options = parser.parse_args()
    report = check_receipt(options.bundle, options.scope, options.submission)
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if report["material_complete"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
