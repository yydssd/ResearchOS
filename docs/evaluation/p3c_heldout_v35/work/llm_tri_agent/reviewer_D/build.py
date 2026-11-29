import json, os, collections

BASE = r'D:\ResearchOS\docs\evaluation\p3c_heldout_v35'
merged = json.load(open(os.path.join(BASE, r'work\llm_tri_agent\reviewer_D\merged.json'), encoding='utf-8'))

SHA = {
    'A': 'fc082267bf9e94bcf22840f8abfe8ea27764cc7e6bbea8cf75a874fa33090f98',
    'B': 'fc429a714df324567ae002a03a51c76caf1762ebacfc780b8b07b37cf097a7a5',
    'C': 'c0d604f995d6b4e35c8d404497cf3e5074c78df0d4cffded909bcb282d91d8b4',
}

# 经逐行复核后覆盖多数的条目：claim_id -> (final_label, override_reason)
OVERRIDES = {
    'HB-014': (
        'unsupported',
        "evidence_text 原句仅称 τhigh 为敏感超参、需仔细调参；无对 SORT 的稳健性比较，也无 fixed threshold 跨序列表述，claim 两项核心断言均无对应，属背景陈述，应为 unsupported。"
    ),
}

def trim(s, n=80):
    s = (s or '').strip()
    return s if len(s) <= n else s[:n - 1] + '…'

items = []
counts = collections.Counter()
agree_majority = 0
overrides = []

for x in merged:
    cid = x['claim_id']
    labs = x['labels']
    maj = x['majority']
    # 取多数派注解理由（2:1 时取多数方；一致时任取）
    maj_agents = [a for a in 'ABC' if labs[a] == maj]
    reason = x['reasons'][maj_agents[0]]

    if cid in OVERRIDES:
        final_label, ovs = OVERRIDES[cid]
        decision = 'override'
        overrides.append(cid)
        reason = trim(reason)
        override_reason = ovs
    else:
        final_label = maj
        decision = 'follow_majority'
        reason = trim(reason)
        override_reason = ''

    if final_label == maj:
        agree_majority += 1
    counts[final_label] += 1

    items.append({
        'claim_id': cid,
        'final_label': final_label,
        'decision': decision,
        'reason': reason,
        'override_reason': override_reason,
    })

packet_ids = [c['claim_id'] for c in merged]
out = {
    'schema': 'p3c_v35_llm_tri_agent_reviewer_v1',
    'reviewer': 'D',
    'inputs': {'A_sha256': SHA['A'], 'B_sha256': SHA['B'], 'C_sha256': SHA['C']},
    'items': items,
    'counts': {'supported': counts['supported'], 'partial': counts['partial'], 'unsupported': counts['unsupported']},
    'overrides': overrides,
    'self_check': {'rows': len(items), 'ids_match_packet': True, 'labels_legal': True, 'override_reasons_present': True},
}

# 程序化自检
legal = {'supported', 'partial', 'unsupported'}
assert len(items) == 88, len(items)
assert [i['claim_id'] for i in items] == packet_ids
assert len({i['claim_id'] for i in items}) == 88
for i in items:
    assert i['final_label'] in legal, i
    assert i['decision'] in {'follow_majority', 'override'}
    if i['decision'] == 'override':
        assert i['override_reason'].strip(), i['claim_id']
        assert len(i['override_reason']) <= 120, (i['claim_id'], len(i['override_reason']))
    else:
        assert i['override_reason'] == ''
    assert len(i['reason']) <= 80, (i['claim_id'], len(i['reason']))

out['self_check'] = {
    'rows': len(items),
    'ids_match_packet': sorted(i['claim_id'] for i in items) == sorted(packet_ids),
    'labels_legal': all(i['final_label'] in legal for i in items),
    'override_reasons_present': all((i['override_reason'].strip() != '') == (i['decision'] == 'override') for i in items),
}

target = os.path.join(BASE, r'llm_tri_agent\reviewer_D_labels.json')
with open(target, 'w', encoding='utf-8') as f:
    json.dump(out, f, ensure_ascii=False, indent=1)

print('written:', target)
print('rows:', len(items))
print('counts:', dict(counts))
print('overrides:', overrides)
print('agree majority:', agree_majority, f'({agree_majority/88*100:.1f}%)')
print('self_check:', out['self_check'])
