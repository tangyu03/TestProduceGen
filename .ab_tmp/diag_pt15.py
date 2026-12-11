# -*- coding: utf-8 -*-
"""对 pt15_output.json 用例集做执行视角诊断：冗余 / 顺序 / 遗漏。"""
import json, io, sys, collections
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

d = json.load(open('pt15_output.json', encoding='utf-8'))
ps = d['procedures']

def givens_sig(p):
    return tuple(sorted((g['target'], g['state']) for g in p.get('givens', [])))

def when_sig(p):
    w = p.get('when') or {}
    return (w.get('target'), w.get('event'), w.get('actor'), w.get('action'))

def thens_sig(p):
    return tuple(sorted((t['target'], t['expectation'], t['kind']) for t in p.get('thens', []) if not t.get('subsumed')))

print('=' * 20, 'A. 冗余诊断', '=' * 20)
# A1 完全重复（实体+维度+when+givens+非subsumed then+type）
full = collections.defaultdict(list)
for p in ps:
    key = (p.get('entity'), p.get('dimension'), p.get('obligation_type'), when_sig(p), givens_sig(p), thens_sig(p))
    full[key].append(p['temp_id'])
dup_groups = {k: v for k, v in full.items() if len(v) > 1}
print(f'A1 完全同签名用例组: {len(dup_groups)} 组')
for k, v in list(dup_groups.items())[:15]:
    print('  ', v, '|', k[1], '|', k[3][1], '|', k[4])

# A2 source_ids 覆盖倍数：同一 T/EO 被多少条用例覆盖
src_count = collections.Counter()
for p in ps:
    for s in p.get('source_ids', []):
        src_count[s] += 1
multi = {k: v for k, v in src_count.items() if v >= 4}
print(f'\nA2 覆盖≥4条用例的源: {len(multi)} 个')
for k, v in sorted(multi.items(), key=lambda x: -x[1])[:20]:
    print(f'   {k}: {v}条')

# A3 type_label 分布
tl = collections.Counter((p.get('_S2_fields', {}).get('type_label'), p.get('obligation_type')) for p in ps)
print('\nA3 type_label × obligation_type 分布:')
for k, v in sorted(tl.items(), key=lambda x: str(x[0])):
    print(f'   {k}: {v}')

# A4 near-dup: 同 when 同 givens 但 thens 不同（变体是否都有意义）
near = collections.defaultdict(list)
for p in ps:
    key = (p.get('entity'), p.get('dimension'), p.get('obligation_type'), when_sig(p), givens_sig(p))
    near[key].append(p['temp_id'])
near_groups = {k: v for k, v in near.items() if len(v) > 1}
print(f'\nA4 同when同givens变体组: {len(near_groups)} 组')
for k, v in list(near_groups.items())[:10]:
    print('  ', v, '|', k[1], '|', k[3][1])

print('\n' + '=' * 20, 'B. 顺序诊断', '=' * 20)
# B0 phase 分布与 phase 内依赖
phase_of = {p['temp_id']: p.get('_S2_fields', {}).get('phase') for p in ps}
print('B0 phase分布:', dict(sorted(collections.Counter(phase_of.values()).items())))

# B1 显式依赖的 phase 关系（依赖是否都在更早 phase 或同 phase 更早位置）
idx = {p['temp_id']: i for i, p in enumerate(ps)}
fwd, same_phase_late, missing_dep = [], [], []
for p in ps:
    ph = p.get('_S2_fields', {}).get('phase')
    for dep in p.get('_S3_fields', {}).get('dependencies', []) + p.get('_S3_fields', {}).get('weak_dependencies', []):
        dep_id = dep if isinstance(dep, str) else (dep.get('id') or dep.get('temp_id'))
        if dep_id not in idx:
            missing_dep.append((p['temp_id'], dep_id))
        elif phase_of.get(dep_id, -1) > ph:
            fwd.append((p['temp_id'], ph, dep_id, phase_of.get(dep_id)))
print(f'B1 依赖指向更晚phase: {len(fwd)}; 依赖ID不存在: {len(missing_dep)}')
for x in fwd[:10]: print('   fwd:', x)
for x in missing_dep[:10]: print('   missing:', x)

# B2 状态可达性：模拟执行——每条用例按文件顺序执行，检查其 given 状态是否已被之前用例的 post_state 产出
produced = collections.defaultdict(list)  # (target,state) -> [temp_id]
violations, island_uses = [], []
for p in ps:
    for g in p.get('givens', []):
        if g.get('given_type') == 'state' and g.get('state') and g['state'] not in ('(初始)',):
            key = (g['target'], g['state'])
            if not produced[key]:
                violations.append((p['temp_id'], g['target'], g['state'], p.get('_S2_fields', {}).get('phase_name')))
    post = p.get('post_state')
    if post and '→' in post:
        tgt, st = post.split('→', 1)
        produced[(tgt, st)].append(p['temp_id'])
print(f'\nB2 given状态在更早用例中无产出的违例: {len(violations)}')
by_state = collections.Counter((v[1], v[2]) for v in violations)
for k, v in by_state.most_common(20):
    print(f'   {k[0]}={k[1]}: {v}条用例悬空引用')

# B3 (初始) 使用是否合理：非创建转换用(初始)
bad_initial = [p['temp_id'] for p in ps
               if p.get('obligation_type') == 1 and any(
                   g['state'] == '(初始)' for g in p.get('givens', [])
               ) and not any(t.get('from') is None for t in [{}] ) ]
print(f'B3 (为空略) ')

# B4 同 phase 内 gen_seq 与依赖一致性粗查：依赖在同 phase 但排在后面
same_phase_after = []
for p in ps:
    ph = p.get('_S2_fields', {}).get('phase')
    for dep in p.get('_S3_fields', {}).get('dependencies', []):
        dep_id = dep if isinstance(dep, str) else (dep.get('id') or dep.get('temp_id'))
        if dep_id in idx and phase_of.get(dep_id) == ph and idx[dep_id] > idx[p['temp_id']]:
            same_phase_after.append((p['temp_id'], dep_id))
print(f'B4 同phase内依赖排在其后: {len(same_phase_after)}')
for x in same_phase_after[:10]: print('   ', x)

print('\n' + '=' * 20, 'C. 遗漏诊断', '=' * 20)
# C1 clause_coverage 未覆盖项
cc = d.get('clause_coverage', {})
uncov = cc['summary']['total_clauses'] - cc['summary']['covered_clauses']
print(f'C1 clause覆盖: {cc["summary"]["covered_clauses"]}/{cc["summary"]["total_clauses"]}（缺{uncov}）')

# C2 TO/EO/RO 覆盖
p2 = json.load(open('pt15_coverage_obligations.json', encoding='utf-8'))
to_ids = {t['id'] for t in p2['transition_obligations']}
eo_ids = {e['id'] for e in p2['entity_obligations']}
ro_ids = {r['id'] for r in p2['requirement_obligations']} if 'requirement_obligations' in p2 else set()
co_ids = {c['id'] for c in p2['cross_entity_obligations']}
print(f'p2义务数: EO={len(eo_ids)} TO={len(to_ids)} RO={len(ro_ids)} CO={len(co_ids)}')
covered_src = set(src_count)
uncovered_to = sorted(to_ids - covered_src, key=lambda x: int(x.split('-')[-1]))
uncovered_eo = sorted(eo_ids - covered_src)
print(f'C2 TO未覆盖({len(uncovered_to)}):', uncovered_to)
print(f'   EO未覆盖({len(uncovered_eo)}):', uncovered_eo)
# RO 覆盖：经 br_refs/embedded_brs/source_ids
ro_hit = collections.Counter()
for p in ps:
    refs = set(p.get('source_ids', []))
    for t in p.get('thens', []):
        refs |= set(t.get('br_refs', []) or [])
    refs |= set(p.get('embedded_brs', []) or [])
    for r in refs:
        if r.startswith('RO') or r.startswith('BR') or r.startswith('b'):
            ro_hit[r] += 1
ro_uncovered = sorted(r for r in ro_ids if ro_hit[r] == 0) if ro_ids else []
print(f'   RO未覆盖({len(ro_uncovered)}):', ro_uncovered[:20])
# br_classifications
brc = d.get('br_classifications', [])
print(f'   br_classifications: {len(brc)} 条, sample:', json.dumps(brc[0], ensure_ascii=False)[:200] if brc else None)

# C3 分支维度值覆盖
branch_vals = collections.Counter()
for p in ps:
    for g in p.get('givens', []):
        if 'branch' in json.dumps(g, ensure_ascii=False):
            branch_vals[g.get('state')] += 1
print('\nC3 含branch字样的given state分布:', dict(branch_vals))

# C4 终态/孤岛态到达情况
terminals = ['退回', '已批准', '报名退回', '已收样', '已确认', '已结束', '报告/证书已发布', '已撤销']
reached = {t: sorted({p['temp_id'] for p in ps if p.get('post_state', '').endswith('→' + t)}) for t in terminals}
print('C4 关键终态由哪些用例产出:')
for k, v in reached.items():
    print(f'   {k}: {len(v)}条', v[:4])

# C5 CO 覆盖
co_cov = [c['id'] for c in p2['cross_entity_obligations'] if any(c['id'] in p.get('source_ids', []) for p in ps)]
co_by_pair = [p['temp_id'] for p in ps if 'T-022' in p.get('source_ids', []) and 'T-056' in p.get('source_ids', [])]
print(f'C5 CO覆盖: {co_cov}; 同用例覆盖T-022+T-056: {len(co_by_pair)}条')

# C6 单用例覆盖多源：级联/组合用例统计
multi_src = [(p['temp_id'], len(p.get('source_ids', [])), p.get('source_ids', [])[:6]) for p in ps if len(p.get('source_ids', [])) >= 3]
print(f'C6 source_ids≥3 的组合用例: {len(multi_src)}条')
for x in multi_src[:8]: print('   ', x)
