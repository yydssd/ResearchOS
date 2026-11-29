import json, collections, os

BASE = r'D:\ResearchOS\docs\evaluation\p3c_heldout_v35'
packet = json.load(open(os.path.join(BASE, r'work\llm_tri_agent\packet\judge_A.json'), encoding='utf-8'))
claims = packet['claims']

def load(name):
    d = json.load(open(os.path.join(BASE, r'llm_tri_agent', name), encoding='utf-8'))
    return d['labels'], d['reasons']

LA, RA = load('agent_A_labels.json')
LB, RB = load('agent_B_labels.json')
LC, RC = load('agent_C_labels.json')

out = []
for c in claims:
    cid = c['claim_id']
    labs = {'A': LA[cid], 'B': LB[cid], 'C': LC[cid]}
    reasons = {'A': RA[cid], 'B': RB[cid], 'C': RC[cid]}
    maj = collections.Counter(labs.values()).most_common(1)[0][0]
    agree = len(set(labs.values())) == 1
    out.append({
        'claim_id': cid,
        'claim_text': c['claim_text'],
        'evidence_text': c['evidence_text'],
        'source_title': c.get('source_title', ''),
        'section': c.get('section', ''),
        'source_excerpt': c.get('source_excerpt', ''),
        'labels': labs,
        'reasons': reasons,
        'majority': maj,
        'agree_all': agree,
    })

json.dump(out, open(os.path.join(BASE, r'work\llm_tri_agent\reviewer_D\merged.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)

disagree = [x for x in out if not x['agree_all']]
print('total', len(out), 'agree', len(out)-len(disagree), 'disagree', len(disagree))

def render(x):
    lines = []
    lines.append('='*100)
    lines.append(f"{x['claim_id']}  A={x['labels']['A']} B={x['labels']['B']} C={x['labels']['C']}  majority={x['majority']} agree_all={x['agree_all']}")
    lines.append(f"[title] {x['source_title']}  [{x['section']}]")
    lines.append(f"[CLAIM] {x['claim_text']}")
    lines.append(f"[EVID ] {x['evidence_text']}")
    lines.append(f"[EXCERPT] {x['source_excerpt'][:600]}")
    for ag in ['A','B','C']:
        lines.append(f"  {ag}({x['labels'][ag]}): {x['reasons'][ag]}")
    return '\n'.join(lines)

with open(os.path.join(BASE, r'work\llm_tri_agent\reviewer_D\disagree.txt'), 'w', encoding='utf-8') as f:
    f.write('\n\n'.join(render(x) for x in disagree))
with open(os.path.join(BASE, r'work\llm_tri_agent\reviewer_D\agree.txt'), 'w', encoding='utf-8') as f:
    f.write('\n\n'.join(render(x) for x in out if x['agree_all']))

cnt = collections.Counter(x['majority'] for x in out)
print('majority counts', dict(cnt))
for x in disagree:
    print(x['claim_id'], x['labels'])
