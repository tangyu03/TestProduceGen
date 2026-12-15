# -*- coding: utf-8 -*-
"""PT017 builder 恢复迁移（一次性）：94d7468^ → 现行 model.py API。

四步：① signal_type→restrictive 迁移 ② add_event 台账（1:1 自转换派生）
③ link_op_transition 显式登记 ④ 转换 note 引用来源事件（C27 双向覆盖）。
幂等性：必须对 94d7468^ 原始文本运行（已由调用方重置）。
"""
import importlib.util
import re

P = 'srs_data/CASC-STEC-PT017.py'
s = open(P, encoding='utf-8').read()


# ---------- note_span（先单测后使用）----------
def note_span(block):
    """顶层（8 空格缩进）note= 的形态与值 span（括号配平）。
    返回 (kind, span)；kind ∈ {'dict','none',None}。"""
    for line in block.split('\n'):
        if line.startswith('        note='):
            i = block.index(line) + len('        note=')
            if block[i:i + 1] != '{':
                return ('none', (i, i))
            depth = 0
            for j in range(i, len(block)):
                if block[j] == '{':
                    depth += 1
                elif block[j] == '}':
                    depth -= 1
                    if depth == 0:
                        return ('dict', (i, j + 1))
            return ('unbalanced', (i, i))
    return (None, (0, 0))


# ---------- 单测 ----------
b1 = '    m.add_trans(\n        tid="tX",\n        note={"comment": "abc"},\n    )\n'
b2 = ('    m.add_trans(\n        note={"branch_dimension": "D",\n'
      '              "comment": "abc"},\n    )\n')
b3 = '    m.add_trans(\n        note=None,\n    )\n'
b4 = ('    m.add_trans(\n        preconditions=[\n'
      '            precond(x, note={"comment": "inner"}),\n        ],\n    )\n')
k, sp = note_span(b1)
assert k == 'dict' and b1[sp[0]:sp[1]] == '{"comment": "abc"}', (k, sp)
k, sp = note_span(b2)
assert k == 'dict' and \
    b2[sp[0]:sp[1]] == '{"branch_dimension": "D",\n              "comment": "abc"}'
k, sp = note_span(b3)
assert k == 'none'
assert note_span(b4)[0] is None
print('note_span unit tests OK')

# ---------- 阶段1: signal_type 迁移 ----------
lines = s.split('\n')
out = []
for ln in lines:
    st = ln.strip()
    if st == 'signal_type="restrictive",':
        out.append(ln.replace('signal_type="restrictive"', 'restrictive=True'))
    elif st == 'signal_type="field_constraint",':
        out.append(ln.replace('signal_type="field_constraint"', 'restrictive=True'))
    elif st in ('signal_type="usability",', 'signal_type="display",'):
        continue
    else:
        assert 'signal_type' not in ln, ln
        out.append(ln)
s = '\n'.join(out)
assert 'signal_type' not in s
mig = '''# ---------------------------------------------------------------------------
# 2026-12-14 API 迁移（94d7468^ 恢复）：model.py add_br 已于 2026-08-25
# 移除 signal_type 税（8a7ef53），单轴 restrictive bool 承载校验意图与
# enforcement（restrictive=True→mandatory+负向闸门）。旧 39 条 BR 映射：
#   restrictive(16)/field_constraint(14) → restrictive=True（强制类；
#   field_constraint 无禁词 desc 抽不出 neg_op，S1 仍走 mandatory 单断言，
#   与冻结 P3 形态一致）；usability(5)/display(4) → 缺省 False
#   （conditional 正/负断言对，与冻结一致）。category 保留原值，
#   signal_validation 意图路由由 (restrictive, category) 派生。
# ---------------------------------------------------------------------------

'''
assert s.count('from srs_pipeline import') == 1
s = s.replace('from srs_pipeline import', mig + 'from srs_pipeline import', 1)
open(P, 'w', encoding='utf-8', newline='\n').write(s)
print('phase1 written (signal_type migration)')

# ---------- 阶段2: 事件台账 + op 关联 ----------
spec = importlib.util.spec_from_file_location('pt017b', P)
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)
m = mod.build()
assert len(m.transitions) == 100 and len(m.business_rules) == 39
s = open(P, encoding='utf-8').read()

ev = ['    # ============================================================',
      '    # 序 2: 事件台账（§2，8 列契约）——2026-12-14 恢复迁移：J1 要求',
      '    # 有转换必须有台账；PT017 原 builder 早于 add_event API，此处自',
      '    # Step 4.1 转换 1:1 机械派生（action/actor/precondition/consequence',
      '    # /source_ref 全部取自对应转换声明，零新增语义）。precondition=frm',
      '    # （创建类 from=None → "无"），consequence=to。',
      '    # ============================================================']
for i, t in enumerate(m.transitions, 1):
    pre = t['from'] or '无'
    actor = t.get('role') or 'system'
    ev.append(f'    m.add_event(eid="e{i:02d}", entity="{t["entity"]}", '
              f'dimension="{t["dimension"]}", action="{t["action"]}", '
              f'actor="{actor}", precondition="{pre}", '
              f'consequence="{t["to"]}", source_ref="{t.get("source_ref", "")}")')

ops = [('E-IMP', '新增导入申请', ['t65']), ('E-IMP', '确认导入完成', ['t06']),
       ('E-REG', '新增登记申请', ['t66']), ('E-ARC', '新增归档申请', ['t67']),
       ('E-TRF', '新增移交申请', ['t68']), ('E-RET', '新增留存申请', ['t69']),
       ('E-RCY', '新增回收申请', ['t70']), ('E-OUT', '新增外送申请', ['t71']),
       ('E-EXP', '新增导出申请', ['t72']), ('E-SCN', '新增扫描申请', ['t73']),
       ('E-USER', '新增用户', ['t75'])]
lk = ['    # ============================================================',
      '    # 3.3: op-转换结构化关联——2026-12-14 恢复迁移：原 note.comment',
      '    # "crud 回填：对应转换 tXX" 自由文本约定改为 link_op_transition',
      '    # 显式登记（J1/J5 契约；转换均为各实体 新建XXX 创建转换或确认完成）。',
      '    # ============================================================']
for ent, op, tids in ops:
    lk.append(f'    m.link_op_transition(entity="{ent}", op="{op}", '
              f'transitions={tids})')

anchor = '    # ============================================================\n    # Step 0.5'
assert s.count(anchor) == 1
ins = s.index(anchor)
s = s[:ins] + '\n'.join(ev) + '\n\n' + s[ins:]
i = s.rindex('    return m')
s = s[:i] + '\n'.join(lk) + '\n\n' + s[i:]
open(P, 'w', encoding='utf-8', newline='\n').write(s)
print('phase2 written (events + op links)')

# ---------- 阶段3: 转换 note 引用来源事件 ----------
starts = [mt.start() for mt in re.finditer(r'    m\.add_trans\(', s)]
assert len(starts) == 100
segs = []
pos = 0
stat = {'skip': 0, 'append': 0, 'insert': 0, 'none-repl': 0, 'addline': 0}
for i, st in enumerate(starts, 1):
    end = s.index('\n    )\n', st)
    block = s[st:end]
    tag = f'源自 e{i:02d}'
    kind, sp = note_span(block)
    if kind == 'dict' and tag in block[sp[0]:sp[1]]:
        stat['skip'] += 1
        new_block = block
    elif kind == 'dict':
        span = block[sp[0]:sp[1]]
        last = None
        for mm in re.finditer(r'"comment":\s*"([^"]*)"', span):
            last = mm
        if last:
            val = last.group(1)
            joined = val + ('；' if val else '') + tag
            off = sp[0] + last.start(1)
            new_block = block[:off] + joined + block[off + len(val):]
            stat['append'] += 1
        else:
            at = sp[0] + 1  # 紧跟 { 之后
            new_block = block[:at] + f'"comment": "{tag}", ' + block[at:]
            stat['insert'] += 1
    elif kind == 'none':
        new_block = block.replace('note=None,',
                                  f'note={{"comment": "{tag}"}},', 1)
        stat['none-repl'] += 1
    else:
        assert kind is None, (i, kind)
        new_block = block + f'        note={{"comment": "{tag}"}},\n'
        stat['addline'] += 1
    segs.append(s[pos:st])
    segs.append(new_block)
    pos = end
segs.append(s[pos:])
s = ''.join(segs)
open(P, 'w', encoding='utf-8', newline='\n').write(s)
print('phase3 notes:', stat)

# ---------- 终验 ----------
compile(s, P, 'exec')
starts = [mt.start() for mt in re.finditer(r'    m\.add_trans\(', s)]
ok = 0
bad = []
for i, st in enumerate(starts, 1):
    end = s.index('\n    )\n', st)
    blk = s[st:end]
    kind, sp = note_span(blk)
    if kind == 'dict' and f'源自 e{i:02d}' in blk[sp[0]:sp[1]]:
        ok += 1
    else:
        bad.append((i, kind))
assert ok == 100, (ok, bad)
print('FINAL: 100/100 transition notes reference their event; compiles OK')
