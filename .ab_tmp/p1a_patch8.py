"""Phase 1a patch 8: rule_op_refs evidence + V07/V06 + show post-op display + BR-006 bound_op."""
p = 'nodes/s1_generation.py'
s = open(p, encoding='utf-8').read()


def rep(old, new, count=1):
    global s
    assert old in s, old[:80]
    s = s.replace(old, new, count)


# _shell: op_refs
rep('''               time_control: dict | None = None, risk_trait: str = "",
               post_state: str = "") -> dict:
        tl = topo.get(entity_id, 0)''', '''               time_control: dict | None = None, risk_trait: str = "",
               post_state: str = "", op_refs: list | None = None) -> dict:
        tl = topo.get(entity_id, 0)''')
rep('''            "cascade_chain": None,
            "embedded_brs": [],
            "_S2_fields": _make_S2_fields(
                phase, phase_name, phase_basis, tl, 1, 0, "rule", 6, 1, None),''', '''            "cascade_chain": None,
            "embedded_brs": [],
            # 被约束操作的 EO 身份（V07 据此按操作的执行角色校验 actor，同
            # gated_transition_ids 的申报制——登录/注销的执行者是普通用户，
            # 不是用户表单的管理员）
            "rule_op_refs": list(op_refs or []),
            "_S2_fields": _make_S2_fields(
                phase, phase_name, phase_basis, tl, 1, 0, "rule", 6, 1, None),''')

# confirm/compute/show/auto shells: pass op refs
rep('''            procedures.append(_shell(ent, givens, when, thens, hints,
                                     [br.get("id", br_id)], gate_state,
                                     post_state=f"{ent}→(确认后{op})"))''', '''            procedures.append(_shell(ent, givens, when, thens, hints,
                                     [br.get("id", br_id)], gate_state,
                                     post_state=f"{ent}→(确认后{op})",
                                     op_refs=[o["eo"]["id"]] if o and o.get("eo") else None))''')
rep('''            hints = [f"导航至{zh}页面", f"按规则准备输入数据，执行{op}，核对计算结果"]
            procedures.append(_shell(ent, givens, when, thens, hints, [br.get("id", br_id)], gate_state))''', '''            hints = [f"导航至{zh}页面", f"按规则准备输入数据，执行{op}，核对计算结果"]
            procedures.append(_shell(ent, givens, when, thens, hints, [br.get("id", br_id)], gate_state,
                                     op_refs=[o["eo"]["id"]] if o and o.get("eo") else None))''')
rep('''            hints = [f"导航至{zh}页面"] + ([f"执行{op_txt}，核对页面显示内容"] if op_txt
                                          else ["核对页面显示内容与规则描述一致"])
            procedures.append(_shell(ent, givens, when, thens, hints, [br.get("id", br_id)], gate_state))''', '''            hints = [f"导航至{zh}页面"] + ([f"执行{op_txt}，核对页面显示内容"] if op_txt
                                          else ["核对页面显示内容与规则描述一致"])
            procedures.append(_shell(ent, givens, when, thens, hints, [br.get("id", br_id)], gate_state,
                                     op_refs=[o["eo"]["id"]] if o and o.get("eo") else None))''')
rep('''            procedures.append(_shell(ent, givens, when, thens, hints, [br.get("id", br_id)],
                                     gate_state, time_control=tc,
                                     post_state=f"{ent}→(系统自动处理完成)"))''', '''            procedures.append(_shell(ent, givens, when, thens, hints, [br.get("id", br_id)],
                                     gate_state, time_control=tc,
                                     post_state=f"{ent}→(系统自动处理完成)",
                                     op_refs=[o["eo"]["id"]] if o and o.get("eo") else None))''')
rep('''                procedures.append(_shell(eo_ent, givens, when, thens, hints, [br.get("id", br_id)],
                                         post_state=f"{ent}→(系统记录完成)"))''', '''                procedures.append(_shell(eo_ent, givens, when, thens, hints, [br.get("id", br_id)],
                                         post_state=f"{ent}→(系统记录完成)",
                                         op_refs=[o0["eo"]["id"]] if o0.get("eo") else None))''')
rep('''        procedures.append(_shell(ent, givens, when, thens, hints,
                                 [b.get("id", b.get("constraint_id", "")) for b in brs], gst,
                                 risk_trait="authz_negative" if g["authz_neg"] else "",
                                 post_state=f"{ent}→(操作被拒绝)"))''', '''        procedures.append(_shell(ent, givens, when, thens, hints,
                                 [b.get("id", b.get("constraint_id", "")) for b in brs], gst,
                                 risk_trait="authz_negative" if g["authz_neg"] else "",
                                 post_state=f"{ent}→(操作被拒绝)",
                                 op_refs=[g["op"]["eo"]["id"]] if g["op"].get("eo") else None))''')

# show: post-op display when the op is the display carrier or the op is in the condition
rep('''            op_txt = op if (op and not _is_create_op(op) and op[:2] not in cond) else ""
            if op_txt and not op_txt.startswith(("查看", "查询", "打开")):
                # 操作本身是呈现载体（导出日志Excel）：执行操作后核对呈现
                action = f"执行{op_txt}"
                event = f"执行{op_txt}后核对显示内容"
            else:''', '''            op_txt = op if (op and not _is_create_op(op)) else ""
            if op_txt and (not op_txt.startswith(("查看", "查询", "打开")) or op[:2] in cond):
                # 操作本身是呈现载体（导出日志Excel / 登录后页面）：执行操作后核对呈现
                action = f"执行{op_txt}" if op[:2] not in cond else f"{op_txt}后查看页面"
                event = f"执行{op_txt}后核对显示内容"
                cond = ""
            else:''')
open(p, 'w', encoding='utf-8', newline='').write(s)

# V07: bound-op EO roles
p = 'verify/checks/v07_role_permission.py'
s = open(p, encoding='utf-8').read()
old = '''            _check_entity = entity
            _stamped = [tid for tid in (p.get("gated_transition_ids") or []) if tid]'''
assert old in s
s = s.replace(old, '''            _check_entity = entity
            # 规则案的被约束操作申报（2026-12-17 kind 模板）：S1 随案申报
            # rule_op_refs（被约束操作的 EO 身份）——actor 须是该操作的执行
            # 角色（登录/注销的执行者是普通用户，不是用户表单管理员）。
            _op_refs = {r for r in (p.get("rule_op_refs") or []) if r}
            if _op_refs and actor and actor not in SYSTEM_ACTORS:
                _op_roles = {eo.get("role") for eo in model.get("entity_obligations", []) or []
                             if eo.get("id") in _op_refs and eo.get("role")}
                if _op_roles and actor not in _op_roles:
                    no_perm += 1
                    res.fail({"temp_id": p.get("temp_id"), "actor": actor,
                              "entity": entity,
                              "reason": f"ot={otype} rule-op actor '{actor}' is not a role of "
                                        f"bound op EO {sorted(_op_refs)} (roles: {sorted(_op_roles)})"})
                continue
            _stamped = [tid for tid in (p.get("gated_transition_ids") or []) if tid]''', 1)
open(p, 'w', encoding='utf-8', newline='').write(s)

# V06: link-only embedded BRs are coverage links, not time obligations of the host
p = 'verify/checks/v06_time_control.py'
s = open(p, encoding='utf-8').read()
old = '''    missing = 0
    for p in get_procedures(output):
        srcs = set(p.get("source_ids", []) or [])
        if not (srcs & needs):
            continue'''
assert old in s
s = s.replace(old, '''    # link-only 嵌入（auto 规则挂复述同一效果的 Type1 宿主，只做 RO 关联）
    # 是覆盖链接，不是宿主的时效义务：embedded_brs 里的 BR 对应的 RO 不计
    _cid_to_ro = {r.get("constraint_id"): r.get("id") for r in model.get("constraint_obligations", []) or []
                  if r.get("constraint_id")}
    missing = 0
    for p in get_procedures(output):
        srcs = set(p.get("source_ids", []) or [])
        _linked = {_cid_to_ro[c] for c in p.get("embedded_brs", []) or [] if c in _cid_to_ro}
        if not ((srcs & needs) - _linked):
            continue''', 1)
open(p, 'w', encoding='utf-8', newline='').write(s)

# P1 data: BR-006 is the post-login page display → op 登录
p = 'srs_data/CASC-STEC-PT017.py'
s = open(p, encoding='utf-8').read()
i = s.index('desc="用户登录成功后，应在进入的功能操作页面右上角显示登录人员的名称')
j = s.index(')', i)
print(s[i:j])
