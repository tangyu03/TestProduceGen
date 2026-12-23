"""Phase 1a patch 6: Given policy (rule sentinel = last resort), drop orphan 正面 label."""
p = 'nodes/s1_generation.py'
s = open(p, encoding='utf-8').read()


def rep(old, new, count=1):
    global s
    assert old in s, old[:80]
    s = s.replace(old, new, count)


# A. reject Givens: gate state / create constraint / existence anchor / per-clause cond / authz actor
rep('''        givens = []
        if gst:
            for b in brs:
                gg = _rule_gate_given(ent, zh, b.get("description", ""), cm)
                if gg:
                    givens.append(gg)
                    break
        elif not _is_create_op(op):
            eg = _rule_existence_given(state, ent, zh)
            if eg:
                givens.append(eg)
        for b in brs:
            cond, _ = _split_cond_prohibition(b.get("description", ""))
            if cond and len(cond) >= 4 and not givens:
                givens.append(_make_given(target=ent, state="", description=f"测试数据：{cond}",
                                          given_type="constraint"))
            else:
                givens.append(_rule_given(ent, b))
        if g["authz_neg"]:
            actor = _pick_non_allowed_role(cm, brs[0].get("description", ""))
        else:
            actor = g["op"].get("actor") or _resolve_proc_actor(cm, state, None, ent, action=f"尝试{op}")
''', '''        if g["authz_neg"]:
            actor = _pick_non_allowed_role(cm, brs[0].get("description", ""))
        else:
            actor = g["op"].get("actor") or _resolve_proc_actor(cm, state, None, ent, action=f"尝试{op}")
        # Given = 可构造的违规前置，规则原文不作 Given（Then 已复述禁令）：
        # 门禁态 → 新增操作"尚未创建" → 对象存在锚 → 分句条件（"被客户使用的
        # 部门不能…"）→ authz 负面案的执行者身份
        givens = []
        if gst:
            gg = _rule_gate_given(ent, zh, brs[0].get("description", ""), cm)
            if gg:
                givens.append(gg)
        if _is_create_op(op):
            givens.append(_make_given(target=ent, state="",
                                      description=f"{zh}记录尚未创建，{op}表单数据待校验",
                                      given_type="constraint"))
        else:
            eg = _rule_existence_given(state, ent, zh)
            givens.append(eg or _make_given(target=ent, state="存在",
                                            description=f"{zh}已存在", given_type="restatement"))
        if not gst:
            _conds: set[str] = set()
            for b in brs:
                for c in _split_clauses(b.get("description", "")):
                    cond, _ = _split_cond_prohibition(c)
                    if cond and len(cond) >= 4 and cond not in _conds:
                        _conds.add(cond)
                        givens.append(_make_given(target=ent, state="",
                                                  description=f"测试数据：{cond}",
                                                  given_type="constraint"))
        if g["authz_neg"]:
            givens.append(_make_given(target=ent, state="",
                                      description=f"当前用户以{actor}身份登录",
                                      given_type="constraint"))
''')

# B. confirm: existence always; rule sentinel only if nothing
_old = "            if not (givens and m):" + chr(10) + "                givens.append(_rule_given(ent, br))" + chr(10)
assert _old in s
s = s.replace(_old, "            if not givens:" + chr(10) + "                givens.append(_rule_given(ent, br))" + chr(10), 1)

# D. orphan 正面 label (negative atoms retired 2026-12-17)
rep('''        return _make_then(target=target, expectation=f"[{br_id}]正面: {pol}",''',
    '''        return _make_then(target=target, expectation=f"[{br_id}] {pol}",''')
rep('''                    target=ent, expectation=f"[{sub_label}]正面: {_polish_rule_desc(assertion)}{focus_hint}",''',
    '''                    target=ent, expectation=f"[{sub_label}] {_polish_rule_desc(assertion)}{focus_hint}",''')
rep('''                        expectation=f"[{sub_label}]正面: {_polish_rule_desc(assertion)}",''',
    '''                        expectation=f"[{sub_label}] {_polish_rule_desc(assertion)}",''')
rep('''                    expectation=f"[{_mem['br_id']}]正面: {_mem['then_exp']}",''',
    '''                    expectation=f"[{_mem['br_id']}] {_mem['then_exp']}",''')
rep('''    """规则 Then（约束目标断言）：conditional 规则沿用「[BR]正面:」标注，
    mandatory 直接 [BR] 前缀；渲染层折叠 id。"""''',
    '''    """规则 Then（约束目标断言）：[BR] 前缀，渲染层折叠 id（正面/负面原子
    标注随负面原子撤销，2026-12-17）。"""''')

open(p, 'w', encoding='utf-8', newline='').write(s)

# E. P1 data: BR-023 (修改密码) binds 编辑用户
p = 'srs_data/CASC-STEC-PT017.py'
s = open(p, encoding='utf-8').read()
old = '''        desc="修改密码需要输入原密码，如果输入的原密码不对，则给出相应提示；新密码与原密码应不同，否则系统给出提示；新密码需要确认，输入两次且相同，否则系统给出提示",'''
assert old in s
s = s.replace(old, old + '''
        bound_op="编辑用户",  # 原文无 EO 操作名（无独立改密操作），绑定用户编辑''', 1)
open(p, 'w', encoding='utf-8', newline='').write(s)
print("ok")
