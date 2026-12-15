# -*- coding: utf-8 -*-
"""PT017 flow_tables 转录（一次性）：first-appearance 行事实入库。

设计（C33⑤ 动作→行函数约束强制唯一形）：
  - 一张 default 表。9 个任务模块（§4.5~4.13）转换模板逐条同构，共用
    9 个阶段行，模块差异由各行动作的模块词根承载（审批通过等同名动作
    不得跨行，故不能按模块分块）。
  - 唯一 text-exact 源 = §4.8 载体移交流程表（HTML）；图 4.5-1/4.6-1
    视读同构；4.7/4.9~4.13 按同构模板 + builder 转换声明 1:1 重构
    （reconstructed，note 标注，交用户复核——F6 聚类裁决即复核场合）。
  - A级直入行为推断行：§4.x.2 叙述『任务级别为 A 级无需审批』，流程图
    未画该旁路；置于提交行后（分支决策点），待执行首现行在此，
    t04=max(fa[草稿],fa[待执行])=2。
  - 动作字符串一律自 build() 转换声明机械提取（零漂移），HTML 行标签
    （发起申请/填写载体移交申请/取消/载体移交完成结束）逐字保留。
幂等性：必须对未含 flow_tables 的文本运行（插入锚点唯一）。
"""
import importlib.util
import re

P = 'srs_data/CASC-STEC-PT017.py'
s = open(P, encoding='utf-8').read()

# ---------- 幂等：摘除先前插入的 3.4 块（若有） ----------
BLK_HEAD = '    # 3.4: 流程表行事实（first-appearance 相位推导的单一事实源）'
BLK_TAIL = '交用户复核）")\n'
if BLK_HEAD in s:
    hi = s.index(BLK_HEAD)
    hs = s.rindex('    # ============================================================\n', 0, hi)
    te = s.index(BLK_TAIL, hi) + len(BLK_TAIL)
    s = s[:hs] + s[te:]
    print('removed previous 3.4 block (idempotent re-insert)')

# ---------- 自模型机械提取动作（零漂移） ----------
spec = importlib.util.spec_from_file_location('pt017b', P)
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)
m = mod.build()
act = {}
for t in m.transitions:
    act[(t['entity'], t['from'], t['to'], t['action'])] = t['action']


def a(ent, f, to, action=None):
    """按 (entity, from, to[, action]) 取转换动作；action 用于共键消歧。"""
    if action is not None:
        v = act[(ent, f, to, action)]
    else:
        cands = [k[3] for k in act if k[:3] == (ent, f, to)]
        assert len(cands) == 1, (ent, f, to, cands)
        v = cands[0]
    assert v, (ent, f, to, action)
    return v


# E-USER 两共键转换消歧自检
assert a('E-USER', '正常', '锁定', '锁定用户') == '锁定用户'
assert a('E-USER', '正常', '锁定', '连续输错密码锁定') == '连续输错密码锁定'

TASK = ['E-IMP', 'E-REG', 'E-ARC', 'E-TRF', 'E-RET',
        'E-RCY', 'E-OUT', 'E-EXP', 'E-SCN']
COL = {e: f'{e}.任务状态' for e in TASK}


def vals(states_per_ent):
    return {COL[e]: list(vs) for e, vs in states_per_ent.items() if vs}


rows = [
    {
        'row': 1,
        'actions': ['发起申请'] + [a(e, None, '草稿') for e in TASK],
        'values': vals({e: ['草稿'] for e in TASK}),
        'note': ('发起申请=4.8 载体移交流程表首行动作（text-exact）；'
                 '新建XX申请为各模块创建转换（None→草稿，builder 声明 1:1）；'
                 '草稿为隐式暂存态（各模块 §4.x.1 未命名，推断）'),
    },
    {
        'row': 2,
        'actions': ['填写载体移交申请']
                   + [a(e, '草稿', '待审批') for e in TASK],
        'values': vals({e: ['待审批'] for e in TASK}),
        'note': ('4.8 表行『填写载体移交申请|提交』：提交在审批列（提交后'
                 '进入待审批）；填写载体移交申请为同行动作（text-exact）；'
                 '其余模块提交转换按同构流程模板重构（图 4.5-1/4.6-1 视读'
                 '一致）'),
    },
    {
        'row': 3,
        'actions': [a(e, '草稿', '待执行') for e in TASK],
        'values': vals({e: ['待执行'] for e in TASK}),
        'note': ('推断行（reconstructed）：§4.5.2/4.6.2 叙述『任务级别为 '
                 'A 级无需审批；B 级需一级审批；C 级需二级审批』，流程图'
                 '未画 A 级旁路（图 4.5-1 视读）。置于提交行后（分支决策'
                 '点）：待执行首现行在此，A级直入转换执行相位=max(fa[草稿],'
                 'fa[待执行])=2；B/C 级进入执行见 row 7 再入'),
    },
    {
        'row': 4,
        'actions': ['取消']
                   + [a(e, '待审批', '审批通过') for e in TASK]
                   + [a(e, '待审批', '审批拒绝') for e in TASK],
        'values': vals({e: ['审批拒绝', '审批通过'] for e in TASK}),
        'note': ('4.8 表行『取消|未通过|一级审批B级通过』同格（text-exact）：'
                 '未通过→审批拒绝，一级审批B级通过→审批通过（同格双值共置，'
                 'fa 同秩）；取消为流程图取消支路（申请列动作，无状态转换）'),
    },
    {
        'row': 5,
        'actions': [a(e, '待审批', '待二级审批') for e in TASK],
        'values': vals({e: ['待二级审批'] for e in TASK}),
        'note': ('4.8 表行『C级通过』（text-exact）：一级审批 C 级通过送'
                 '二级审批'),
    },
    {
        'row': 6,
        'actions': [a(e, '待二级审批', '审批通过') for e in TASK]
                   + [a(e, '待二级审批', '审批拒绝') for e in TASK],
        'values': {},
        'note': ('4.8 表行『未通过|二级审批通过』（text-exact）：二级审批'
                 '通过→审批通过、未通过→审批拒绝均复现既有取值（首现行 '
                 'row 4），故本行 values 空——执行相位由 max(fa[from],'
                 'fa[to])=4 承载'),
    },
    {
        'row': 7,
        'actions': [a(e, '审批通过', '待执行') for e in TASK],
        'values': {},
        'note': ('执行阶段入口行：4.8 表执行列『一级审批B级通过/二级审批'
                 '通过』即执行入口（text-exact 列位）；builder 转换 '
                 '进入XX执行（审批通过→待执行，再入边）对应此阶段，values '
                 '空（待执行首现行 row 3）'),
    },
    {
        'row': 8,
        'actions': ['载体移交完成结束']
                   + [a(e, '待执行', '已完成') for e in TASK],
        'values': vals({e: ['已完成'] for e in TASK}),
        'note': ('4.8 表行『载体移交完成结束』（载体接收人，text-exact）；'
                 '其余模块确认/完成转换为 builder 声明 1:1（完成登记执行/'
                 '完成留存执行为系统自动完成，§4.6.3/4.9.3）'),
    },
    {
        'row': 9,
        'actions': [a('E-CAR', None, '已登记')],
        'values': {'E-CAR.载体状态': ['已登记']},
        'note': ('登记任务执行完成后载体记入台账（4.6.3『载体已经登记入'
                 '个人台账』，推断行）；载体创建为 builder 创建转换'
                 '（None→已登记）'),
    },
    {
        'row': 10,
        'actions': [a('E-CAR', '已登记', '已归档')],
        'values': {'E-CAR.载体状态': ['已归档']},
        'note': '4.7.3 归档执行完成后载体状态',
    },
    {
        'row': 11,
        'actions': [a('E-CAR', '已登记', '已回收')],
        'values': {'E-CAR.载体状态': ['已回收']},
        'note': '4.10.3 回收执行完成后载体状态',
    },
    {
        'row': 12,
        'actions': [a('E-CAR', '已登记', '已外送')],
        'values': {'E-CAR.载体状态': ['已外送']},
        'note': ('4.11.3 确认载体已外送（终态，全文无归还回路）。归档/回收/'
                 '外送为互斥并行终局，行序按章节序 4.7→4.10→4.11（fa 秩即'
                 '章节序），聚类裁决可复核'),
    },
    {
        'row': 13,
        'actions': [a('E-CAR', '已登记', '已登记')],
        'values': {},
        'note': '自环：4.6.5；4.9.3 载体到期提醒不改载体状态',
    },
    {
        'row': 14,
        'actions': [a('E-USER', None, '正常')],
        'values': {'E-USER.用户状态': ['正常']},
        'note': '4.14.1(1) 新增用户默认正常（隐式初态推断）',
    },
    {
        'row': 15,
        'actions': [a('E-USER', '正常', '锁定', '连续输错密码锁定')],
        'values': {'E-USER.用户状态': ['锁定']},
        'note': ('4.3.1(2) 登录连续输错密码达阈值自动锁定；置于新建用户'
                 '之后（用户须先存在）'),
    },
    {
        'row': 16,
        'actions': [a('E-USER', '正常', '锁定', '锁定用户')],
        'values': {},
        'note': '4.14.1(4) 管理员锁定（锁定已现，values 空）',
    },
    {
        'row': 17,
        'actions': [a('E-USER', '锁定', '正常')],
        'values': {},
        'note': '4.14.1(5) 解锁恢复正常（再入边，values 空）',
    },
    {
        'row': 18,
        'actions': [a('E-USER', '正常', '正常')],
        'values': {},
        'note': '自环：4.6.5；4.9.3 功能限制不改用户状态',
    },
]

# ---------- 渲染为 builder 代码块（确定性括号收尾） ----------
def render_row(r):
    L = ['    {']
    L.append(f"     'row': {r['row']},")
    acts = list(dict.fromkeys(r['actions']))  # 同格去重（9 模块同名动作）
    r = dict(r, actions=acts)
    assert all(acts), r
    if len(acts) <= 3:
        L.append(f"     'actions': {acts!r},")
    else:
        L.append("     'actions': [")
        for x in acts:
            L.append(f"      {x!r},")
        L.append('     ],')
    if r['values']:
        if len(r['values']) <= 2:
            L.append(f"     'values': {r['values']!r},")
        else:
            L.append("     'values': {")
            for k, vs in r['values'].items():
                L.append(f"      {k!r}: {vs!r},")
            L.append('     },')
    else:
        L.append("     'values': {},")
    parts = [p for p in re.split(r'(?<=；)|(?<=。)', r['note']) if p]
    buf, segs = '', []
    for p in parts:
        if buf and len(buf) + len(p) > 44:
            segs.append(buf)
            buf = p
        else:
            buf += p
    if buf:
        segs.append(buf)
    if len(segs) == 1:
        L.append(f"     'note': {{'comment': {segs[0]!r}}},")
    else:
        L.append("     'note':")
        L.append("      {'comment':")
        for sg in segs[:-1]:
            L.append(f"       {sg!r}")
        L.append(f"       {segs[-1]!r}}},")
    L.append('    },')
    return '\n'.join(L)


block_lines = [
    '    # ============================================================',
    '    # 3.4: 流程表行事实（first-appearance 相位推导的单一事实源）',
    '    # ——2026-12-14 first-appearance 重构转录（reconstructed，交用户',
    '    # 复核；F6 聚类裁决即复核场合）。',
    '    # 唯一 text-exact 源 = §4.8 载体移交流程表（HTML 8 行）；图 4.5-1/',
    '    # 4.6-1 流程图视读同构；4.7/4.9~4.13 流程图为矢量图无行表，按同构',
    '    # 模板 + builder 转换声明 1:1 重构。',
    '    # 形态说明（C33⑤ 动作→行函数约束的唯一可行形）：9 个任务模块',
    '    # （§4.5~4.13）转换模板逐条同构（10 转换 × 7 态），共用 9 个阶段',
    '    # 行；模块差异由各行动作的模块词根承载（审批通过等同名动作跨模块',
    '    # 不得跨行，故不能按模块分块；同名动作同格去重共置）。',
    '    # 转录约定：values 只记该行新出现取值（to 态 + 初态出生行），',
    '    # from 态不重复记；fa(状态) = 首现行在维度取值行序列中的秩。',
    '    # fa 投影：任务状态 {草稿0,待审批1,待执行2,审批拒绝3,审批通过3,',
    '    # 待二级审批4,已完成5}（旧 BFS 终端拉满：待执行4/审批拒绝5→重推）；',
    '    # 载体状态 {已登记0,已归档1,已回收2,已外送3}（旧：三终态塌缩=1）；',
    '    # 用户状态 {正常0,锁定1}（旧：双 0 lateral）。',
    '    # ============================================================',
    '    ft_default = [',
]
for r in rows:
    block_lines.append(render_row(r))
block_lines += [
    '    ]',
    '    m.add_flow_table(',
    '        "default", ft_default,',
    '        "4.8 载体移交流程表（text-exact）；图 4.5-1~4.13-1 流程图视读 '
    '+ §4.x 叙述重构（reconstructed，交用户复核）")',
]
block = '\n'.join(block_lines) + '\n'

anchor = ('    # ============================================================\n'
          '    # 3.3: op-转换结构化关联')
assert s.count(anchor) == 1, s.count(anchor)
s = s.replace(anchor, block + '\n' + anchor, 1)
open(P, 'w', encoding='utf-8', newline='\n').write(s)
compile(s, P, 'exec')
print('flow_tables block inserted; compiles OK')

# ---------- 终验：重建模型，C33 形状自检 ----------
spec2 = importlib.util.spec_from_file_location('pt017c', P)
mod2 = importlib.util.module_from_spec(spec2)
spec2.loader.exec_module(mod2)
m2 = mod2.build()
assert len(m2.flow_tables) == 1, len(m2.flow_tables)
ft = m2.flow_tables[0]
assert ft['branch'] == 'default'
rn = [r['row'] for r in ft['rows']]
assert rn == sorted(set(rn)) and len(rn) == 18, rn
# C33④⑤ 自检：动作→行函数（同格去重后每动作恰一行）+ 转换动作全覆盖
amap = {}
for r in ft['rows']:
    assert len(set(r['actions'])) == len(r['actions']), r['row']
    for act_ in r['actions']:
        amap.setdefault(act_, []).append(r['row'])
dup = {k: v for k, v in amap.items() if len(set(v)) > 1}
assert not dup, dup
tacts = {t['action'] for t in m2.transitions}
miss = tacts - set(amap)
assert not miss, miss
# C33③ 端点自检
cols = {}
for r in ft['rows']:
    for k, vs in r['values'].items():
        cols.setdefault(k, set()).update(vs)
for t in m2.transitions:
    key = f"{t['entity']}.{t['dimension']}"
    for st in (t['from'], t['to']):
        if st is not None:
            assert st in cols[key], (t['id'], st, key)
# C33⑦⑧ 自检：初态首行 + 声明值全列
for e in m2.entities:
    for sd in (e.get('state_dimensions') or []):
        k = f"{e['id']}.{sd['dimension_name']}"
        if k not in cols:
            continue
        assert sd['initial'] in cols[k], (k, sd['initial'])
        for st in sd['states']:
            assert st in cols[k], (k, st)
print('self-check OK: 1 table / 18 rows / actions f-map / endpoints / '
      'initial / declared all clean')
