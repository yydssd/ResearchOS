# -*- coding: utf-8 -*-
"""Build exclusion pool: 22 hard-excluded papers + historical advisory list."""
import json, os, re, glob, html

BASE = r"D:\ResearchOS\docs\evaluation"
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "exclusion_pool_v34.json")

def norm_title(t):
    return re.sub(r"[^a-z0-9]+", "", t.lower())

def norm_id(x):
    m = re.search(r"(\d{4}\.\d{4,5})", x or "")
    return m.group(1) if m else ""

hard = []  # 22: v3.3 12 + v3.2 10

# v3.3
v33 = json.load(open(os.path.join(BASE, "p3c_heldout_v33", "seeds_v33.json"), encoding="utf-8"))
for s in v33["seeds"]:
    hard.append({
        "source": "v3.3",
        "title": s["title"],
        "arxiv_id": norm_id(s.get("source_url", "")),
        "slug": s.get("slug", ""),
        "title_key": norm_title(s["title"]),
    })

# v3.2 packet
v32 = json.load(open(os.path.join(BASE, "p3c_heldout_v3", "packet.json"), encoding="utf-8"))
def walk(o, acc):
    if isinstance(o, dict):
        t = o.get("source_title")
        p = o.get("source_local_path")
        if isinstance(t, str) and t.strip():
            acc.append({"title": t.strip(), "path": p if isinstance(p, str) else ""})
        for v in o.values():
            walk(v, acc)
    elif isinstance(o, list):
        for v in o:
            walk(v, acc)

acc = []
walk(v32, acc)
seen = set()
for x in acc:
    key = norm_title(x["title"])
    if key in seen:
        continue
    seen.add(key)
    hard.append({
        "source": "v3.2",
        "title": x["title"],
        "arxiv_id": norm_id(x["path"]),
        "slug": "",
        "title_key": key,
    })

# Historical advisory: v2 packet, expand packet, local PDFs, holdout cache ids
advisory = []
for rel in ["p3c_heldout_v2/packet.json", "p3c_expand/packet.json"]:
    fp = os.path.join(BASE, rel)
    if os.path.exists(fp):
        d = json.load(open(fp, encoding="utf-8"))
        a2 = []
        walk(d, a2)
        for x in a2:
            advisory.append({"source": rel.split("/")[0], "title": x["title"],
                             "title_key": norm_title(x["title"]),
                             "arxiv_id": norm_id(x.get("path", ""))})

# local PDFs titles
pdf_dir = r"D:\ResearchOS\data\pdfs"
import fitz
for f in sorted(glob.glob(os.path.join(pdf_dir, "*.pdf"))):
    try:
        doc = fitz.open(f)
        first = doc[0].get_text("text")
        doc.close()
        lines = [l.strip() for l in first.splitlines() if l.strip()]
        title = " ".join(lines[:3])[:160]
        advisory.append({"source": "local-pdfs", "title": title,
                         "title_key": norm_title(title), "arxiv_id": ""})
    except Exception as e:
        advisory.append({"source": "local-pdfs", "title": os.path.basename(f),
                         "title_key": norm_title(os.path.basename(f)), "arxiv_id": "", "error": str(e)})

# holdout cache arxiv ids
cache = r"D:\ResearchOS\.holdout_cache"
for f in sorted(glob.glob(os.path.join(cache, "*.html"))):
    aid = os.path.basename(f).replace(".html", "")
    if re.match(r"\d{4}\.\d{4,5}", aid):
        advisory.append({"source": "holdout-cache", "title": "", "title_key": "", "arxiv_id": aid})

# v33 backup ids mentioned in SEEDS_V33.md
backup_ids = ["2211.15664", "2305.16291", "2211.09800", "2211.14730", "1710.10903",
              "2003.08934", "2004.02349"]
for aid in backup_ids:
    advisory.append({"source": "v33-backup", "title": "", "title_key": "", "arxiv_id": aid})

payload = {"hard": hard, "advisory": advisory}
with open(OUT, "w", encoding="utf-8") as f:
    json.dump(payload, f, ensure_ascii=False, indent=1)

print("hard excluded:", len(hard))
for h in hard:
    print("  [%s] %s | id=%s" % (h["source"], h["title"][:70], h["arxiv_id"]))
print("advisory entries:", len(advisory))
