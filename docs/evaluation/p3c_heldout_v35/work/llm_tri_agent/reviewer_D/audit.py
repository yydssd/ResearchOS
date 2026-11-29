import json, re, os
BASE = r'D:\ResearchOS\docs\evaluation\p3c_heldout_v35'
m = json.load(open(os.path.join(BASE, r'work\llm_tri_agent\reviewer_D\merged.json'), encoding='utf-8'))

def nums(t):
    return set(re.findall(r'\d+\.?\d*%?', t))

for x in m:
    cn, en = nums(x['claim_text']), nums(x['evidence_text'])
    missing = cn - en
    flag = ''
    if x['majority'] == 'supported' and missing:
        flag = ' <-- SUPPORTED MISSING NUMS'
    if missing:
        print(x['claim_id'], x['majority'], 'claim_nums=', sorted(cn), 'missing=', sorted(missing), flag)
