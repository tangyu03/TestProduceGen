# -*- coding: utf-8 -*-
"""出生句盘点：ER 里「{维度}状态初始为X」句 vs 出生元组 (from=None) 覆盖核查。"""
import ast, json, re

BIRTH_RE = re.compile(r'[一-鿿]{1,8}状态(?=初始为|初始化为)')

src = open('srs_data/pt_srsv15.py', encoding='utf-8').read()
tree = ast.parse(src)

d = json.load(open('pt15_structured.json', encoding='utf-8'))
trans = d['state_and_flow']['transitions']
births = [t for t in trans if t.get('from') is None]

print('== 出生元组清单 (from=None):')
for t in births:
    print(f"  {t['id']} {t['dimension']} →{t['to']} action={t.get('action')} branch={t.get('branch_values')}")
print()

print('== ER 出生句盘点（op + add_trans）:')
for node in ast.walk(tree):
    if not isinstance(node, ast.Call):
        continue
    f = node.func
    fname = f.attr if isinstance(f, ast.Attribute) else (f.id if isinstance(f, ast.Name) else '')
    if fname not in ('op', 'add_trans'):
        continue
    kw = {k.arg: k.value for k in node.keywords if k.arg}
    ers = kw.get('expected_results')
    if not isinstance(ers, ast.List):
        continue
    items = [n.value for n in ers.elts if isinstance(n, ast.Constant) and isinstance(n.value, str)]
    tid_node = kw.get('tid') or kw.get('name')
    tid = tid_node.value if isinstance(tid_node, ast.Constant) else '?'
    lt = kw.get('linked_transitions')
    lts = []
    if isinstance(lt, ast.List):
        lts = [e.value for e in lt.elts if isinstance(e, ast.Constant)]
    for i, it in enumerate(items):
        m = BIRTH_RE.search(it)
        if not m:
            continue
        dim = m.group(0)
        val = it[m.end() + 3:].split('，')[0].split('；')[0].strip()
        cand = [t for t in births if t['dimension'] == dim and t['to'] == val]
        own = [t for t in cand if tid in (t['id'], t.get('action'))]
        by_action = [t for t in cand if t.get('action') == tid]
        by_link = [t for t in cand if t['id'] in lts]
        pick = own or by_action or by_link
        tag = 'OWN' if own else ('ACT' if by_action else ('LINK' if by_link else 'GAP'))
        ids = [t['id'] for t in (pick or cand)]
        print(f"  L{node.lineno} {fname}[{tid}] ER[{i}]「{it}」 dim={dim} val={val} -> {tag} tuples={ids if ids else '无出生元组!'}")
