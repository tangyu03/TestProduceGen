# -*- coding: utf-8 -*-
"""F6 reorder-diff：按转换身份（source_ids+entity+dimension+post_state）
对比冻结/新 P3 输出的过程序与相位。temp_id 不作身份（重编号不算变化）。
"""
import json
import sys

FROZEN = sys.argv[1] if len(sys.argv) > 1 else '.ab_tmp/PT017_output_frozen.json'
NEW = sys.argv[2] if len(sys.argv) > 2 else 'PT017_output.json'


def procs(path):
    o = json.load(open(path, encoding='utf-8'))
    ps = o.get('procedures') or o.get('cases') or []
    out = []
    for i, p in enumerate(ps):
        ident = (
            tuple(sorted(p.get('source_ids') or [])),
            p.get('entity'), p.get('dimension'),
            (p.get('post_state') or '').strip(),
            p.get('obligation_type'),
        )
        phase = ((p.get('_S2_fields') or {}).get('phase'))
        out.append({'i': i, 'ident': ident, 'phase': phase,
                    'temp_id': p.get('temp_id'),
                    'ot': p.get('obligation_type'),
                    'gen_seq': (p.get('_S2_fields') or {}).get('gen_seq')})
    return o, out


of, pf = procs(FROZEN)
on, pn = procs(NEW)
print(f'frozen procs: {len(pf)}  new procs: {len(pn)}')

from collections import Counter
ctf = Counter(p['ot'] for p in pf)
ctn = Counter(p['ot'] for p in pn)
print('by type frozen:', dict(ctf))
print('by type new   :', dict(ctn))

idf = Counter(p['ident'] for p in pf)
idn = Counter(p['ident'] for p in pn)
vanished = idf - idn
appeared = idn - idf
print(f'\nvanished identities: {sum(vanished.values())} / appeared: {sum(appeared.values())}')
for ident, n in list(vanished.items())[:12]:
    print('  -', n, str(ident)[:150])
for ident, n in list(appeared.items())[:12]:
    print('  +', n, str(ident)[:150])

# 公共身份的序漂移：frozen 中第 i 次出现 vs new 中第 i 次出现
posf, posn = {}, {}
for p in pf:
    posf.setdefault(p['ident'], []).append(p)
for p in pn:
    posn.setdefault(p['ident'], []).append(p)

common = [k for k in posf if k in posn]
reordered = []
for k in common:
    for j, (a, b) in enumerate(zip(posf[k], posn[k])):
        if a['phase'] != b['phase']:
            reordered.append((a, b, j))
print(f'\ncommon identities: {len(common)}')
print(f'phase-drift procs: {len(reordered)}')
from collections import defaultdict
by_phase = defaultdict(list)
for a, b, j in reordered:
    by_phase[(a['phase'], b['phase'])].append((a, b))
for (pf2, pn2), items in sorted(by_phase.items(), key=lambda x: -len(x[1])):
    print(f'  phase {pf2} -> {pn2}: {len(items)}')
    for a, b in items[:3]:
        print(f'    {a["temp_id"]} -> {b["temp_id"]}  {str(a["ident"])[:110]}')

# 全序 Spearman-ish 概览：新序中公共身份的首现位置 vs 冻结首现位置秩差
ordf = {}
for idx, p in enumerate(pf):
    ordf.setdefault(p['ident'], idx)
ordn = {}
for idx, p in enumerate(pn):
    ordn.setdefault(p['ident'], idx)
drift = [(ordn[k] - ordf[k], k) for k in common]
big = [d for d in drift if abs(d[0]) > 20]
print(f'\nfirst-appearance position drift > 20: {len(big)}')
for d, k in sorted(big, key=lambda x: -abs(x[0]))[:10]:
    print(f'  {d:+5d}  {str(k)[:130]}')
