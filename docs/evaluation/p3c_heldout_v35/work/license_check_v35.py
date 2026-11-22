# -*- coding: utf-8 -*-
"""Re-check arXiv abs-page license statements for the 12 frozen candidates.

No model API. Writes work/license_check_v35.json.
"""
import json
import re
import time
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
MAT = HERE / "materials_v35.json"


def fetch(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.status, r.read().decode("utf-8", "replace")


def main():
    seeds = json.loads(MAT.read_text(encoding="utf-8"))["seeds"]
    out = []
    for s in seeds:
        url = "https://arxiv.org/abs/" + s["arxiv_id"]
        try:
            status, html = fetch(url)
        except Exception as e:  # noqa: BLE001
            out.append({"slug": s["slug"], "arxiv_id": s["arxiv_id"], "url": url,
                        "http_status": None, "error": str(e)})
            continue
        m = re.search(r'<div class="abs-license">(.*?)</div>', html, re.S)
        block_html = m.group(1) if m else ""
        block = re.sub(r"<[^>]+>", " ", block_html)
        block = re.sub(r"\s+", " ", block).strip()
        hrefs = re.findall(r'href="([^"]+)"', block_html)
        cc = re.search(r"creativecommons\.org/licenses/(by(?:-sa)?)/(\d\.\d)", block_html, re.I)
        nonexc = "non-exclusive" in block.lower() or "nonexclusive" in block.lower()
        if not block and hrefs:
            block = " ".join(hrefs)
        out.append({
            "slug": s["slug"], "arxiv_id": s["arxiv_id"], "url": url,
            "http_status": status,
            "license_block": block[:200],
            "license_hrefs": hrefs,
            "cc_by_4_0": bool(cc),
            "cc_match": cc.group(0) if cc else "",
            "arxiv_non_exclusive": nonexc,
        })
        print("%-20s %s cc=%s nonexc=%s | %s"
              % (s["slug"], status, bool(cc), nonexc, block[:70]))
        time.sleep(2)

    (HERE / "license_check_v35.json").write_text(
        json.dumps({"schema": "p3c-v35-license-check", "records": out},
                   ensure_ascii=False, indent=1), encoding="utf-8")
    print("written:", HERE / "license_check_v35.json")


if __name__ == "__main__":
    main()
