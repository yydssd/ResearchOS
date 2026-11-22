# -*- coding: utf-8 -*-
"""Screen fresh seed candidates for P3c v3.5 against the historical exclusion pools.

Zero LLM API. Only public arXiv metadata (export.arxiv.org API) plus the local
exclusion pool are used. Output: work/seed_screen_v35.json (candidate table).

Checks per candidate:
  1. title-normalised key vs hard pool (22), advisory pool (265), v3.4 seeds (12)
  2. arXiv id vs hard pool ids / v3.4 ids
  3. abstract numeric density (result-like numbers: %, decimals, x-folds)

Sister-paper overlap is NOT machine-checkable here; it stays a build-stage
manual review item (EXCLUSION_LIST rule).
"""
from __future__ import annotations

import json
import re
import sys
import time
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path

REPO = Path(__file__).resolve().parents[4]
V34 = REPO / "docs" / "evaluation" / "p3c_heldout_v34"
POOL = V34 / "work" / "exclusion_pool_v34.json"
SEEDS_V34 = V34 / "seeds_v34.json"
OUT = Path(__file__).resolve().parent / "seed_screen_v35.json"

CANDIDATES = [
    # slug, domain, arxiv_id
    ("colbertv2", "dense retrieval", "2112.01488"),
    ("tabnet", "tabular learning", "1908.07442"),
    ("fedprox", "federated learning", "1812.06127"),
    ("decision-transformer", "offline reinforcement learning", "2106.01345"),
    ("ddpm", "generative diffusion", "2006.11239"),
    ("bytetrack", "multi-object tracking", "2110.06864"),
    ("depth-anything", "monocular depth estimation", "2401.10891"),
    ("hybrid-demucs", "audio source separation", "2111.03600"),
    ("starcoder", "code generation", "2305.06161"),
    ("segment-anything", "promptable segmentation", "2304.02643"),
    ("deepfilternet", "speech enhancement", "2110.05588"),
    ("t5", "sequence-to-sequence NLP", "1910.10683"),
    ("blip2", "vision-language pretraining", "2301.12597"),
    ("sasrec", "sequential recommendation", "1808.09781"),
    ("mask-rcnn", "instance segmentation", "1703.06870"),
    ("patchtst", "time series forecasting", "2211.14730"),
    ("medsam", "medical image segmentation", "2304.12306"),
    ("nnunet", "medical image segmentation", "1809.10486"),
    ("ft-transformer", "tabular learning", "2106.11959"),
    ("dpr", "dense retrieval", "2004.04906"),
    ("cql", "offline reinforcement learning", "2006.04779"),
    ("latent-diffusion", "generative diffusion", "2112.10752"),
    ("codegen", "code generation", "2203.13474"),
    ("albef", "vision-language pretraining", "2107.07651"),
    ("bert4rec", "sequential recommendation", "1904.06690"),
    ("wav2vec2", "speech recognition", "2006.11477"),
    ("conformer", "speech recognition", "2005.08100"),
    ("gat", "graph representation learning", "1710.10903"),
    ("graphsage", "graph representation learning", "1706.02216"),
]

NUM_PATTERNS = (
    re.compile(r"\d+(?:\.\d+)?%"),
    re.compile(r"\d+(?:\.\d+)?\s*(?:points?|pts?|x|×|times|folds?)", re.I),
    re.compile(r"(?<![\d.])\d+(?:\.\d+)?(?![\d.])"),
)
ATOM = "{http://www.w3.org/2005/Atom}"


def norm_key(title: str) -> str:
    return re.sub(r"[^a-z0-9]+", "", title.lower())


def arxiv_meta(ids: list[str]) -> dict[str, dict]:
    url = "https://export.arxiv.org/api/query?" + urllib.parse.urlencode(
        {"id_list": ",".join(ids), "max_results": len(ids)})
    req = urllib.request.Request(url, headers={"User-Agent": "p3c-v35-seed-screen/1.0"})
    with urllib.request.urlopen(req, timeout=60) as resp:
        raw = resp.read()
    root = ET.fromstring(raw)
    out: dict[str, dict] = {}
    for entry in root.findall(ATOM + "entry"):
        eid = entry.findtext(ATOM + "id") or ""
        m = re.search(r"abs/([0-9]+\.[0-9]+)", eid)
        if not m:
            continue
        aid = m.group(1)
        pc = entry.find("{http://arxiv.org/schemas/atom}primary_category")
        out[aid] = {
            "title": re.sub(r"\s+", " ", entry.findtext(ATOM + "title") or "").strip(),
            "abstract": re.sub(r"\s+", " ", entry.findtext(ATOM + "summary") or "").strip(),
            "published": (entry.findtext(ATOM + "published") or "")[:10],
            "primary_category": pc.get("term", "") if pc is not None else "",
            "comment": (entry.findtext("{http://arxiv.org/schemas/atom}comment") or "").strip(),
        }
    return out


def numeric_density(abstract: str) -> dict:
    hits = [m.group(0) for m in NUM_PATTERNS[2].finditer(abstract)]
    pct = [m.group(0) for m in NUM_PATTERNS[0].finditer(abstract)]
    mult = [m.group(0) for m in NUM_PATTERNS[1].finditer(abstract)]
    return {"numeric_tokens": len(hits), "percent_hits": len(pct), "multiplier_hits": len(mult)}


def main() -> int:
    if not POOL.exists() or not SEEDS_V34.exists():
        raise SystemExit("MISSING_POOL: exclusion pool or v3.4 seeds not found")
    pool = json.loads(POOL.read_text(encoding="utf-8"))
    v34_titles = [s["title"] for s in json.loads(SEEDS_V34.read_text(encoding="utf-8"))["seeds"]]

    hard_keys = {norm_key(x["title"]) for x in pool["hard"]}
    hard_ids = {x.get("arxiv_id", "") for x in pool["hard"] if x.get("arxiv_id")}
    adv_keys = {norm_key(x["title"]) for x in pool["advisory"] if x.get("title")}
    v34_keys = {norm_key(t) for t in v34_titles}

    ids = [c[2] for c in CANDIDATES]
    meta = arxiv_meta(ids)
    missing = [i for i in ids if i not in meta]
    if missing:
        print("MISSING_METADATA:", missing)

    rows = []
    for slug, domain, aid in CANDIDATES:
        rec = meta.get(aid)
        if not rec:
            rows.append({"slug": slug, "domain": domain, "arxiv_id": aid,
                         "status": "metadata_missing"})
            continue
        key = norm_key(rec["title"])
        hard_hit = key in hard_keys or aid in hard_ids
        adv_hit = key in adv_keys
        v34_hit = key in v34_keys
        flags = []
        if hard_hit:
            flags.append("HARD_EXCLUDED")
        if v34_hit:
            flags.append("V34_REUSED")
        if adv_hit:
            flags.append("ADVISORY_HIT")
        rows.append({
            "slug": slug, "domain": domain, "arxiv_id": aid,
            "title": rec["title"], "published": rec["published"],
            "primary_category": rec["primary_category"],
            "comment": rec["comment"][:160],
            "abstract_numbers": numeric_density(rec["abstract"]),
            "exclusion": {"hard": hard_hit, "advisory": adv_hit, "v34": v34_hit},
            "flags": flags,
            "status": "blocked" if (hard_hit or v34_hit) else "ok",
        })
        time.sleep(0.4)

    payload = {
        "schema": "p3c-v35-seed-screen-v1",
        "generated": time.strftime("%Y-%m-%d"),
        "mode": "public arXiv metadata only; 0 LLM API",
        "exclusion_pool": str(POOL.relative_to(REPO)),
        "candidates": rows,
    }
    OUT.write_text(json.dumps(payload, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")

    print("%-22s %-10s %-34s %5s %5s %s" % ("slug", "status", "title", "nums", "%", "flags"))
    for r in rows:
        if r.get("status") == "metadata_missing":
            print("%-22s %-10s %s" % (r["slug"], "MISSING", r["arxiv_id"]))
            continue
        an = r["abstract_numbers"]
        print("%-22s %-10s %-34s %5d %5d %s" % (
            r["slug"], r["status"], r["title"][:34], an["numeric_tokens"],
            an["percent_hits"], ",".join(r["flags"]) or "-"))
    print("written:", OUT)
    return 0


if __name__ == "__main__":
    sys.exit(main())
