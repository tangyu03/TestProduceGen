# -*- coding: utf-8 -*-
"""Guard 1 生产者面扩展可行性分析（只读分析，不改任何流水线代码）。

三种候选生产者提取面：
  A. 现状: 仅 post_state 单值 (实体.维度→状态)
  B. 提案: A + 全部 kind=state 且 target=实体.维度 的 Then
     - 模式① "状态转换为X"        → 产 (target维度, X)
     - 模式② "X初始为Y"            → 产 (X, Y)，X 须与 target 维度一致，否则跳过
     - 模式③ "状态流转：A→B"       → 产 (target维度, B)，与①去重
  C. 全 kind: B + kind=behavior 的 Then（考察是否有 behavior 独有的生产者语义，
     以及会引入多少假边）
然后对每种面计算「Given 状态需求 → 生产者」新边，做环检测。
"""
import json
import re
from collections import defaultdict

d = json.load(open('pt15_output.json', encoding='utf-8'))
cases = d.get('cases') or d.get('procedures') or []
idx = {c['temp_id']: c for c in cases}

RE_CONVERT = re.compile(r'^状态转换为(.+)$')
RE_FLOW = re.compile(r'^状态流转：(.+?)→(.+)$')
RE_INIT = re.compile(r'^(.+?)初始为(.+)$')
RE_BECOME = re.compile(r'^(.+?)变为(.+)$')
RE_NEG = re.compile(r'^\[XC-\d+\](正面|负面)')


def parse_thens(proc, kinds):
    """按允许的 kind 集合提取生产者 (entity, dim, state) 集合。"""
    ent = proc.get('entity') or ''
    out = set()
    for t in proc.get('thens') or []:
        if t.get('kind') not in kinds:
            continue
        tgt = str(t.get('target') or '')
        parts = tgt.split('.')
        if len(parts) < 2 or not parts[1]:
            continue  # 裸实体 → C6.1 思路: 无维度不参与
        tdim = parts[1]
        exp = str(t.get('expectation') or '').strip()
        if exp.startswith('[XC-'):
            continue  # XC 嵌入行不是生产者
        m = RE_CONVERT.match(exp)
        if m:
            out.add((ent, tdim, m.group(1).strip()))
            continue
        m = RE_FLOW.match(exp)
        if m:
            out.add((ent, tdim, m.group(2).strip()))
            continue
        m = RE_INIT.match(exp)
        if m:
            dim_named, st = m.group(1).strip(), m.group(2).strip()
            if dim_named == tdim:  # 维度一致性守卫
                out.add((ent, tdim, st))
            else:
                out.add(('MISMATCH', tgt, exp))
            continue
        m = RE_BECOME.match(exp)
        if m:
            dim_named, st = m.group(1).strip(), m.group(2).strip()
            if dim_named == tdim:
                out.add((ent, tdim, st))
            else:
                out.add(('MISMATCH', tgt, exp))
    out = {x for x in out if x[0] != 'MISMATCH'}
    return out


def post_state_surface(proc):
    ent = proc.get('entity') or ''
    post = proc.get('post_state') or ''
    if '→' not in post:
        return set()
    pre, st = post.split('→', 1)
    dim = pre.split('.')[-1] if '.' in pre else ''
    return {(ent, dim, st.strip())} if dim else set()


def demands(proc):
    """Given 状态需求 (entity, dim, state) — state/event/restatement 且 target 带维度。"""
    out = []
    for g in proc.get('givens') or []:
        if g.get('given_type') not in ('state', 'event', 'restatement'):
            continue
        st = g.get('state') or ''
        if not st or st in ('(初始)', '(None)', 'None', '存在'):
            continue
        tgt = str(g.get('target') or '')
        parts = tgt.split('.')
        if len(parts) < 2 or not parts[1]:
            # restatement 裸实体: 用 state_pos 思路离线近似——跳过（保守）
            continue
        out.append((parts[0], parts[1], st, proc['temp_id']))
    return out


# ── 三种生产者面 ──
surf_A = {tid: post_state_surface(c) for tid, c in idx.items()}
surf_B = {tid: (post_state_surface(c) | parse_thens(c, {'state'})) for tid, c in idx.items()}
surf_C = {tid: (surf_B[tid] | parse_thens(c, {'behavior'})) for tid, c in idx.items()}

# mismatch 统计（维度一致性守卫拦了多少）
mis_B = sum(1 for c in idx.values() for t in c.get('thens') or []
            if t.get('kind') == 'state' and RE_INIT.match(str(t.get('expectation') or ''))
            and not str(t.get('expectation') or '').startswith('状态转换')
            and t.get('target', '').split('.')[-1] != (RE_INIT.match(str(t.get('expectation') or '')).group(1) if RE_INIT.match(str(t.get('expectation') or '')) else ''))
mis_C = sum(1 for c in idx.values() for t in c.get('thens') or []
            if t.get('kind') == 'behavior' and (RE_INIT.match(str(t.get('expectation') or '')) or RE_BECOME.match(str(t.get('expectation') or '')))
            and t.get('target', '').split('.')[-1] != ((RE_INIT.match(str(t.get('expectation') or '')) or RE_BECOME.match(str(t.get('expectation') or ''))).group(1)))

print('=== 覆盖差: behavior 面有哪些 state 面没有的生产者? ===')
only_C = defaultdict(list)
for tid, c in idx.items():
    extra = surf_C[tid] - surf_B[tid]
    for k in sorted(extra):
        only_C[k].append(tid)
if only_C:
    for k, tids in sorted(only_C.items()):
        print('  ', k, '<-', tids[:4])
else:
    print('  (无 —— behavior 面没有 state 面+post_state 覆盖不到的生产者)')

print()
print('=== MISMATCH 守卫拦截数: state面=%d behavior面=%d ===' % (mis_B, mis_C))

# ── 新边计算 ──
def new_edges(surf):
    edges = defaultdict(set)  # consumer -> set(producer)
    for c in cases:
        for (e, dm, st, tid) in demands(c):
            for tid2, ps in surf.items():
                if tid2 == tid:
                    continue
                if (e, dm, st) in ps:
                    edges[tid].add(tid2)
    return edges

cur_deps = {tid: set((c.get('_S3_fields') or {}).get('dependencies') or [])
            for tid, c in idx.items()}

for name, surf in (('B(state面)', surf_B), ('C(全kind面)', surf_C)):
    e_new = new_edges(surf)
    added = {k: v - cur_deps[k] for k, v in e_new.items() if v - cur_deps[k]}
    n = sum(len(v) for v in added.values())
    print(f'=== 面{name}: 相对现状新增边 {n} 条, 影响 {len(added)} 个用例 ===')

# B 面重点核验
e_B = new_edges(surf_B)
print()
print('=== 面 B: 目标边核验 (报名→缴费/开票/样品发放) ===')
for consumer in ('PROC-028', 'PROC-029', 'PROC-027'):
    print(f'  {consumer}({idx[consumer]["when"]["action"]}) 的生产者候选:',
          sorted(e_B.get(consumer, set())))

print()
print('=== 面 B: 新增边全列表 (抽样) ===')
added_B = {k: v - cur_deps[k] for k, v in e_B.items() if v - cur_deps[k]}
for k in sorted(added_B):
    for v in sorted(added_B[k]):
        print(f'  {k}({idx[k]["when"]["action"][:14]}) -> {v}({idx[v]["when"]["action"][:14]})')

# ── 环检测 (现有 deps ∪ B面新增) ──
print()
print('=== 环检测 (现状deps ∪ B新增) ===')
graph = {tid: (cur_deps[tid] | e_B.get(tid, set())) & set(idx) for tid in idx}
WHITE, GRAY, BLACK = 0, 1, 2
color = defaultdict(int)
cycles = []


def dfs(u, path):
    color[u] = GRAY
    path.append(u)
    for v in sorted(graph.get(u, ())):
        if color[v] == GRAY:
            i = path.index(v)
            cycles.append(path[i:] + [v])
        elif color[v] == WHITE:
            dfs(v, path)
    path.pop()
    color[u] = BLACK


for tid in sorted(idx):
    if color[tid] == WHITE:
        dfs(tid, [])
print('  环数:', len(cycles))
for cy in cycles[:8]:
    print('   环:', ' -> '.join(cy))
