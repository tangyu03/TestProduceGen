"""Phase 1a patch 7: refusal registry + V10 + auto cross-entity trigger (bound_op)."""
p = 'nodes/s1_generation.py'
s = open(p, encoding='utf-8').read()


def rep(old, new, count=1):
    global s
    assert old in s, old[:80]
    s = s.replace(old, new, count)


# 1. refusal helper next to _rule_then
rep('''def _rule_then(br: dict, text: str, target: str = "") -> dict:''', '''def _refuse(state: AgentState, br_id: str, kind: str, reason: str, fix: str) -> None:
    """拒绝建案登记：When 不可执行的规则不成案（第一性原理裁决），告警 +
    output.refused_obligations 留痕（V10 据此不计覆盖缺口，裁决权在人）。"""
    msg = f"BR {br_id}: {reason}；修法：{fix}"
    state.setdefault("warnings", []).append(msg)
    state.setdefault("refused_obligations", []).append(
        {"id": br_id if br_id.startswith("RO-") else f"RO-{br_id}",
         "kind": kind, "reason": reason, "fix": fix})


def _rule_then(br: dict, text: str, target: str = "") -> dict:''')

# 2. refusal sites
rep('''            if not ops:
                warnings.append(
                    f"BR {br_id}: reject 规则无法解析被约束操作，拒绝建案"
                    f"（{br_desc[:30]}…）；修法：P1 add_br 增加 bound_op=<操作名>")
                continue
            if _CAPABILITY_RE.match(br_desc) and not _NEG_PREFIXES_RE.search(br_desc):
                # "实现基于角色的访问控制"是能力性需求陈述，没有可尝试的违规操作
                warnings.append(
                    f"BR {br_id}: reject 规则为能力性陈述无可拒绝操作，拒绝建案"
                    f"（{br_desc[:30]}…）；修法：P1 改 kind=gate 或拆出具体规则")
                continue''', '''            if not ops:
                _refuse(state, br_id, kind, f"reject 规则无法解析被约束操作，拒绝建案（{br_desc[:30]}…）",
                        "P1 add_br 增加 bound_op=<操作名>")
                continue
            if _CAPABILITY_RE.match(br_desc) and not _NEG_PREFIXES_RE.search(br_desc):
                # "实现基于角色的访问控制"是能力性需求陈述，没有可尝试的违规操作
                _refuse(state, br_id, kind, f"reject 规则为能力性陈述无可拒绝操作，拒绝建案（{br_desc[:30]}…）",
                        "P1 拆出具体规则（具体授权规则已各自成案）")
                continue''')
rep('''        if kind in ("confirm", "compute") and not ops:
            warnings.append(
                f"BR {br_id}: {kind} 规则无法解析所在操作，拒绝建案"
                f"（{br_desc[:30]}…）；修法：P1 add_br 增加 bound_op=<操作名>")
            continue''', '''        if kind in ("confirm", "compute") and not ops:
            _refuse(state, br_id, kind, f"{kind} 规则无法解析所在操作，拒绝建案（{br_desc[:30]}…）",
                    "P1 add_br 增加 bound_op=<操作名>")
            continue''')
rep('''            if not trig_pairs:
                warnings.append(
                    f"BR {br_id}: auto 规则无显式触发条件且无宿主转换，拒绝建案"
                    f"（{br_desc[:30]}…）；修法：P1 为效果建转换（side_effects 复述规则）"
                    f"或 add_br 增加 bound_op=<触发操作名>")
                continue
            trig, eff = trig_pairs[0]''', '''            if not trig_pairs:
                _refuse(state, br_id, kind, f"auto 规则无显式触发条件且无宿主转换，拒绝建案（{br_desc[:30]}…）",
                        "P1 为效果建转换（side_effects 复述规则）或 add_br 增加 bound_op=<触发操作名>")
                continue
            if not any(t for t, _ in trig_pairs) and ops:
                # bound_op 触发（BR-029 登录日志 ← 登录操作）：执行者执行触发操作，
                # 系统在约束实体上留下记录；Then 只取与触发操作相关的分句
                o0 = ops[0]
                top = o0["op"]
                eo_ent = (o0.get("eo") or {}).get("entity") or ent
                eo_zh = id_to_zh.get(eo_ent, eo_ent)
                clauses = [c.strip() for c in re.split(r"[；;]", br_desc) if c.strip()]
                rel = [c for c in clauses if top[:2] in c] or clauses
                actor = o0.get("actor") or _resolve_proc_actor(cm, state, None, eo_ent, action=top)
                givens = []
                eg = _rule_existence_given(state, eo_ent, eo_zh)
                if eg:
                    givens.append(eg)
                when = _make_when(target=eo_ent, event=f"执行{top}后", actor=actor, action=top)
                thens = [_rule_then(br, c, target=ent) for c in rel]
                hints = [f"导航至{eo_zh}页面", f"执行{top}后核对{zh}记录内容"]
                procedures.append(_shell(eo_ent, givens, when, thens, hints, [br.get("id", br_id)],
                                         post_state=f"{ent}→(系统记录完成)"))
                continue
            trig, eff = trig_pairs[0]''')

# 3. bound_op: cross-entity lookup for auto triggers
rep('''    bound = br.get("bound_op")
    if bound:
        hit = next((eo for eo in eos
                    if bound in (eo.get("id"), eo.get("operation_name"))), None)
        return [rec(hit)] if hit else [{"op": bound, "actor": "", "eo": None}]''', '''    bound = br.get("bound_op")
    if bound:
        hit = next((eo for eo in eos
                    if bound in (eo.get("id"), eo.get("operation_name"))), None)
        if not hit and kind == "auto":
            # auto 的触发操作可在其它实体上（登录日志 ← 用户登录）
            hit = next((eo for eo in cm.get("entity_obligations", [])
                        if eo.get("type") == "crud_operation"
                        and bound in (eo.get("id"), eo.get("operation_name"))), None)
        return [rec(hit)] if hit else [{"op": bound, "actor": "", "eo": None}]''')

# 4. negative_test no-host refusal registry
old = '''                warnings.append(
                    f"BR {br_id}: negative_test 无对齐 Type6 宿主（被禁操作 "'''
i = s.index(old)
j = s.index('                continue', i) + len('                continue')
s = s[:i] + '''                _refuse(state, br_id, "gate",
                        "negative_test 无对齐 Type6 宿主（被禁操作 %s），拒绝建「执行被禁操作」变体"
                        % (_neg_op or "未解析"),
                        "带操作的规则请声明 kind=reject")
                continue''' + s[j:]
open(p, 'w', encoding='utf-8', newline='').write(s)

# 5. main.py output
p = 'main.py'
s = open(p, encoding='utf-8').read()
old = '''        "warnings": warnings,
        "errors": errors,
        "statistics": {'''
assert old in s
s = s.replace(old, '''        "warnings": warnings,
        "errors": errors,
        # S1 拒绝建案的规则（When 不可执行）：显式非覆盖留痕，V10 不计缺口
        "refused_obligations": result.get("refused_obligations", []),
        "statistics": {''', 1)
open(p, 'w', encoding='utf-8', newline='').write(s)

# 6. V10: refused BRs are explicit non-coverage
p = 'verify/checks/v10_coverage_matrix.py'
s = open(p, encoding='utf-8').read()
old = '''    covered_br = (src_covered & br_ids) | embedded_covered | xc_causal_ids
    miss_br = sorted(br_ids - covered_br)
    if miss_br:
        missing.append({"kind": "business_rule", "missing": miss_br})
    notes.append(f"BR {len(br_ids) - len(miss_br)}/{len(br_ids)}"
                 f"(embedded {len(embedded_covered & br_ids)}, "
                 f"xc_causal {len(xc_causal_ids)})")'''
assert old in s
s = s.replace(old, '''    covered_br = (src_covered & br_ids) | embedded_covered | xc_causal_ids
    miss_br = sorted(br_ids - covered_br - refused)
    if miss_br:
        missing.append({"kind": "business_rule", "missing": miss_br})
    _n_ref = len(refused & br_ids)
    notes.append(f"BR {len(br_ids) - len(miss_br) - _n_ref}/{len(br_ids)}"
                 f"(embedded {len(embedded_covered & br_ids)}, "
                 f"xc_causal {len(xc_causal_ids)}, refused {_n_ref})")''', 1)
old = '''def _obligation_coverage(model: dict, procs: list) -> tuple[list, list]:
    """返回 (未覆盖义务列表, note 片段列表)。"""
    missing = []
    notes = []
'''
assert old in s
s = s.replace(old, '''def _obligation_coverage(model: dict, procs: list, refused: set | None = None) -> tuple[list, list]:
    """返回 (未覆盖义务列表, note 片段列表)。refused = S1 显式拒绝建案的 RO id
    （output.refused_obligations，When 不可执行）：是留痕的非覆盖，不计缺口。"""
    missing = []
    notes = []
    refused = refused or set()
''', 1)
old = '''    ob_missing, notes = _obligation_coverage(model, procs)'''
assert old in s
s = s.replace(old, '''    _refused = {str(r.get("id")) for r in output.get("refused_obligations", []) or []}
    ob_missing, notes = _obligation_coverage(model, procs, _refused)
    if _refused:
        res.evidence.append({"refused_obligations": sorted(_refused),
                             "note": "S1 拒绝建案（When 不可执行），见 output.refused_obligations"})''', 1)
open(p, 'w', encoding='utf-8', newline='').write(s)

# 7. P1 data: BR-029 trigger op
p = 'srs_data/CASC-STEC-PT017.py'
s = open(p, encoding='utf-8').read()
i = s.index('desc="登录日志至少记录用户登录日志')
j = s.index(')', i)
print(s[i:j])
