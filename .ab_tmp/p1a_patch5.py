"""Phase 1a patch 5: fixes after second PT017 run."""
p = 'nodes/s1_generation.py'
s = open(p, encoding='utf-8').read()


def rep(old, new, count=1):
    global s
    assert old in s, old[:80]
    s = s.replace(old, new, count)


# clause splitter with fragment merge
rep('''def _clause_relates(clause: str, op_name: str) -> bool:''', '''def _split_clauses(desc: str) -> list[str]:
    """按 ；拆分句，过短碎片（<4 字，如"唯一"）并入前句。"""
    out: list[str] = []
    for c in [c.strip() for c in re.split(r"[；;]", desc or "") if c.strip()]:
        if out and len(c) < 4:
            out[-1] = f"{out[-1]}；{c}"
        else:
            out.append(c)
    return out


def _clause_relates(clause: str, op_name: str) -> bool:''')

# cond/prohibition split: no split when the condition part is itself a requirement
rep('''    m = re.search(r"(不可|不能|禁止|不得|不允许|无法|无权)", clause)
    if m and m.start() >= 4:
        return clause[:m.start()].strip("，,、 ", ), clause[m.start():].strip()
    return "", clause''', '''    m = re.search(r"(不可|不能|禁止|不得|不允许|无法|无权)", clause)
    if m and m.start() >= 4 and not re.search(r"必须|应|只能|需要|可以", clause[:m.start()]):
        return clause[:m.start()].strip("，,、 "), clause[m.start():].strip()
    return "", clause''')

# ②b: weak verb matches only for non-validation rules (登录密码 contains 登录)
rep('''    # ②b 通用动作动词 / 禁止动词 与操作名动宾前缀同义
    verbs = set(_extract_constrained_ops(desc, _get_action_verbs(cm)))
    neg = _extract_negative_op(desc, _get_action_verbs(cm))
    if neg:
        verbs.add(neg)
    verbs |= {v for v in _get_action_verbs(cm) if len(v) >= 2 and v in desc}
    verbs |= {v for v in _CRUD_SYNONYMS if len(v) >= 2 and v in desc}
    matched = []''', '''    # ②b 通用动作动词 / 禁止动词 与操作名动宾前缀同义。禁令动词（不可修改/
    # 不能删除）是强证据；仅凭原文出现通用动词是弱证据——校验类规则的字段名
    # 本身可能含动词（"登录密码由数字…"），弱匹配对 validation 类不生效。
    neg = _extract_negative_op(desc, _get_action_verbs(cm))
    verbs = set(_extract_constrained_ops(desc, _get_action_verbs(cm)))
    if neg:
        verbs.add(neg)
    if not (kind == "reject" and br.get("category") == "validation"):
        verbs |= {v for v in _get_action_verbs(cm) if len(v) >= 2 and v in desc}
        verbs |= {v for v in _CRUD_SYNONYMS if len(v) >= 2 and v in desc}
    matched = []''')

# reject givens: skip cond constraint when gate Given exists
rep('''        for b in brs:
            cond, _ = _split_cond_prohibition(b.get("description", ""))
            if cond and len(cond) >= 4:''', '''        for b in brs:
            cond, _ = _split_cond_prohibition(b.get("description", ""))
            if cond and len(cond) >= 4 and not givens:''')

# reject clauses via _split_clauses
rep('''            clauses = [c.strip() for c in re.split(r"[；;]", b.get("description", "")) if c.strip()]
            rel = [c for c in clauses if _clause_relates(c, op)] or clauses''', '''            clauses = _split_clauses(b.get("description", ""))
            rel = [c for c in clauses if _clause_relates(c, op)] or clauses''')

# keep text: entity has transitions → 状态, else 数据
rep('''            _has_state = ent in ((cm.get("_context") or {}).get("state_info") or {})
            keep = f"{zh}状态保持不变" if _has_state else f"{zh}数据保持不变"''', '''            _has_state = any(t.get("entity") == ent for t in cm.get("transition_obligations", []))
            keep = f"{zh}状态保持不变" if _has_state else f"{zh}数据保持不变"''')

# compute create-op Given: avoid UI-hint wording
rep('''            if _is_create_op(op):
                givens.append(_make_given(target=ent, state="",
                                          description=f"{op}表单已打开（{zh}尚未提交）",
                                          given_type="constraint"))''', '''            if _is_create_op(op):
                givens.append(_make_given(target=ent, state="",
                                          description=f"{zh}记录尚未创建，{op}表单数据待校验",
                                          given_type="constraint"))''')

open(p, 'w', encoding='utf-8', newline='').write(s)

# P1 data: BR-004 binds 登录 explicitly
p = 'srs_data/CASC-STEC-PT017.py'
s = open(p, encoding='utf-8').read()
old = '''        desc="用户密码输入错误，经系统认证后应返回'用户名或密码错误'提示",'''
assert old in s
i = s.index(old)
j = s.index(')', i)
seg = s[i:j]
print(seg)
