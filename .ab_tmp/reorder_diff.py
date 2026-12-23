# -*- coding: utf-8 -*-
"""全量语义身份 reorder-diff v2：基线(159) vs 当前(171)。

身份策略：
- source_ids 含 T-id 的案 → 按 T-id 匹配（转换 id 跨版本稳定，已核）；
  同 T-id 多案（J3 分支拆分）组内按序配对。
- 纯 EO/RO 案 → RO/EO id 是 P2 枚举序产物、跨版本漂移（实证 RO-BR-024），
  改用语义签名 (ot, entity, dimension, when.action)，组内按序配对。
顺序保持：配对按基线秩排序后，当前秩必须严格递增。
"""
import json
from collections import defaultdict

BASE = '.ab_tmp/base_wt/base_output.json'
CUR = 'pt15_output.json'

base = json.load(open(BASE, encoding='utf-8'))['procedures']
cur = json.load(open(CUR, encoding='utf-8'))['procedures']

def tids_of(p):
    return [i for i in (p.get('source_ids') or []) if i.startswith('T-')]

def _norm_ent(e):
    return {'验证项目': '项目'}.get(e, e)   # 前会话实体改名归一

def sig_of(p):
    w = p.get('when') or {}
    return (p.get('obligation_type'), _norm_ent(p.get('entity')), p.get('dimension') or '',
            w.get('action') or '')

def brief(p):
    return f"{p['temp_id']}[{'+'.join(p.get('source_ids') or [])}] {p['title'][:26]}"

# 收集：T-id 组 + 语义签名组
base_groups, cur_groups = defaultdict(list), defaultdict(list)
for i, p in enumerate(base):
    ts = tids_of(p)
    k = ('T', ts[0]) if ts else ('S',) + sig_of(p)
    base_groups[k].append(i)
for i, p in enumerate(cur):
    ts = tids_of(p)
    k = ('T', ts[0]) if ts else ('S',) + sig_of(p)
    cur_groups[k].append(i)

matched, only_base, only_cur = [], [], []
for k, bl in base_groups.items():
    cl = cur_groups.get(k)
    if not cl:
        only_base.extend((i, k) for i in bl)
        continue
    for j, (bi, ci) in enumerate(zip(bl, cl)):
        matched.append((bi, ci, k, j))
    if len(bl) > len(cl):
        only_base.extend((i, k) for i in bl[len(cl):])
    elif len(cl) > len(bl):
        only_cur.extend((i, k) for i in cl[len(bl):])
for k, cl in cur_groups.items():
    if k not in base_groups:
        only_cur.extend((i, k) for i in cl)

matched.sort()
nb, nc = len(base), len(cur)
print(f"matched: {len(matched)} / base {nb} / cur {nc}   (组: only-base {len(only_base)}, only-cur {len(only_cur)})")

prev, violations = -1, []
for b, c, k, j in matched:
    if c <= prev:
        violations.append((b, c, prev, k, j))
    prev = max(prev, c)

print(f"order violations: {len(violations)}  ({len(matched)} 对中 {100*(len(matched)-len(violations))//max(len(matched),1)}% 单调)")
for b, c, pv, k, j in violations:
    print(f"  {k}{'' if j == 0 else f'#{j}'}: base#{b} -> cur#{c} (prev {pv})")
    print(f"    base: {brief(base[b])}")
    print(f"    cur : {brief(cur[c])}")

print("\nonly-base:")
for i, k in only_base:
    print(f"  base#{i} {k} {brief(base[i])}")
print("\nonly-cur:")
for i, k in only_cur:
    print(f"  cur#{i} {k} {brief(cur[i])}")
