# -*- coding: utf-8 -*-
import urllib.request, re, html

IDS = ["2005.12872", "2105.15203", "2106.06103", "2303.04137", "2002.02126",
       "2106.08265", "1902.09212", "1905.11946", "1810.00826", "2203.15556",
       "1812.03982", "1907.11692"]

for aid in IDS:
    req = urllib.request.Request("https://arxiv.org/abs/" + aid,
                                 headers={"User-Agent": "Mozilla/5.0"})
    s = urllib.request.urlopen(req, timeout=30).read().decode("utf-8", "ignore")
    lic = re.findall(r'<a[^>]*rel="license"[^>]*>(.*?)</a>', s, re.S)
    lic = [html.unescape(re.sub(r"<.*?>", "", x)).strip() for x in lic]
    cmt = re.search(r'<td class="tablecell comments[^>]*>(.*?)</td>', s, re.S)
    cmt = html.unescape(re.sub(r"<.*?>", "", cmt.group(1))).strip() if cmt else ""
    subj = re.search(r'<td class="tablecell subjects">(.*?)</td>', s, re.S)
    subj = html.unescape(re.sub(r"<.*?>", "", subj.group(1))).strip()[:60] if subj else ""
    print(aid, "| license:", lic, "| comment:", cmt[:90], "| subjects:", subj)
