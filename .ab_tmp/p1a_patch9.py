"""Phase 1a patch 9: pt15 review fixes (auto schedule/inner-cond, reject When, show location,
legacy gate refusal, gated link-only embed, confirm Given) + gated_transition_id plumbing."""
import re


def patch(path, pairs):
    s = open(path, encoding='utf-8').read()
    for old, new in pairs:
        assert old in s, (path, old[:90])
        s = s.replace(old, new, 1)
    open(path, 'w', encoding='utf-8', newline='').write(s)


S1 = 'nodes/s1_generation.py'
s = open(S1, encoding='utf-8').read()

# ---- 1. _split_auto_clauses: "系统在每天9点…" → schedule trigger; inner 如…则 kept for caller
old = '''        m_sys = re.search(r"系统(会|将|自动|在)", cl)
        if m_sys:
            trig = cl[:m_sys.start()].rstrip("，,、后时")
            eff = re.sub(r"^(会|将)", "", cl[m_sys.start() + 2:])
            if trig or eff:
                out.append((trig, eff))
                continue'''
new = '''        m_sys = re.search(r"系统(会|将|自动|在)", cl)
        if m_sys and m_sys.start() > 0:
            trig = cl[:m_sys.start()].rstrip("，,、后时")
            eff = re.sub(r"^(会|将)", "", cl[m_sys.start() + 2:])
            if trig or eff:
                out.append((trig, eff))
                continue
        if m_sys:
            # 句首"系统在/系统会…"无触发条件：剥主语后继续找日程词/时序触发
            cl = re.sub(r"^系统(会|将|自动|在)", "", cl)'''
assert old in s; s = s.replace(old, new, 1)

# ---- 2. auto branch: inner condition (如X则Y) → Given; action = pre-condition head or 系统自动处理
old = '''            # 无触发条件的分句（如 BR-031 的授权权限陈述）与效果句一并作 Then
            thens = [_rule_then(br, e, target=ent) for e in eff_parts]
            thens += [_rule_then(br, c, target=ent) for t, c in pairs if not t and c]
            tc = _auto_time_control(trig + " " + " ".join(eff_parts))'''
new = '''            # 无触发条件的分句（如 BR-031 的授权权限陈述）与效果句一并作 Then
            thens = [_rule_then(br, e, target=ent) for e in eff_parts]
            thens += [_rule_then(br, c, target=ent) for t, c in pairs if not t and c]
            # 效果句内嵌条件（"如证书距到期时间等于30天则通过邮件提醒"）：条件是
            # 可构造的 Given，则之后才是可观测效果；其前的动作句是系统动作
            action = "系统自动处理"
            _m_ic = re.search(r"[，,]?(?:如|如果|当|若)([^，,则]{3,30})则(.+)$", eff)
            if _m_ic:
                givens.append(_make_given(target=ent, state="",
                                          description=_m_ic.group(1).strip(),
                                          given_type="constraint"))
                _head = eff[:_m_ic.start()].strip("，,、 ")
                thens = [_rule_then(br, _m_ic.group(2).strip(), target=ent)]
                if _head:
                    action = _head
            elif eff_parts:
                action = re.split(r"[，,]", eff_parts[0])[0]
            tc = _auto_time_control(trig + " " + " ".join(eff_parts))'''
assert old in s; s = s.replace(old, new, 1)
old = '''            action = re.split(r"[，,]", eff_parts[0])[0] if eff_parts else "系统自动处理"
            when = _make_when(
                target=ent,
                event=trig if (trig.endswith(("后", "时", "之前", "以后")) or "后如" in trig'''
new = '''            action = "系统自动处理"
            when = _make_when(
                target=ent,
                event=trig if (trig.endswith(("后", "时", "之前", "以后")) or "后如" in trig'''
assert old in s; s = s.replace(old, new, 1)

# ---- 3. op-trigger branch: effect = parts from the first "系统…" part
old = '''                clauses = [c.strip() for c in re.split(r"[；;]", br_desc) if c.strip()]
                rel = [c for c in clauses if top[:2] in c] or clauses'''
new = '''                clauses = [c.strip() for c in re.split(r"[；;]", br_desc) if c.strip()]
                rel = _auto_effect_clauses(clauses, top)'''
assert old in s; s = s.replace(old, new, 1)
old = '''def _clause_overlaps(text: str, others: list[str], min_len: int = 6) -> bool:'''
new = '''def _auto_effect_clauses(clauses: list[str], op: str) -> list[str]:
    """操作触发的 auto 规则 Then 文本：与触发操作相关的分句；分句内含"系统…"
    动作句时只取其后（"…生成一个新的审核任务，系统发送短信通知…" → 发送
    短信）；都不命中取全部分句。"""
    rel = [c for c in clauses if op[:2] in c] or clauses
    out: list[str] = []
    for c in rel:
        parts = [p for p in re.split(r"[，,]", c) if p.strip()]
        idx = next((i for i, p in enumerate(parts) if p.startswith("系统")), None)
        out.append("，".join(parts[idx:]) if idx is not None else c)
    return out


def _clause_overlaps(text: str, others: list[str], min_len: int = 6) -> bool:'''
assert old in s; s = s.replace(old, new, 1)

# ---- 4. confirm Given fallback
old = '''            elif not _is_create_op(op):
                eg = _rule_existence_given(state, ent, zh)
                if eg:
                    givens.append(eg)
            m = re.search('''
new = '''            elif not _is_create_op(op):
                eg = _rule_existence_given(state, ent, zh)
                givens.append(eg or _make_given(target=ent, state="存在",
                                                description=f"{zh}已存在", given_type="restatement"))
            m = re.search('''
assert old in s; s = s.replace(old, new, 1)

# ---- 5. reject: existence only without gate state; cond strip "X时，"; short proh → full clause;
#         input-violation When
old = '''        if _is_create_op(op):
            givens.append(_make_given(target=ent, state="",
                                      description=f"{zh}记录尚未创建，{op}表单数据待校验",
                                      given_type="constraint"))
        else:
            eg = _rule_existence_given(state, ent, zh)
            givens.append(eg or _make_given(target=ent, state="存在",
                                            description=f"{zh}已存在", given_type="restatement"))
        if not gst:'''
new = '''        if _is_create_op(op):
            givens.append(_make_given(target=ent, state="",
                                      description=f"{zh}记录尚未创建，{op}表单数据待校验",
                                      given_type="constraint"))
        elif not gst:
            eg = _rule_existence_given(state, ent, zh)
            givens.append(eg or _make_given(target=ent, state="存在",
                                            description=f"{zh}已存在", given_type="restatement"))
        if not gst:'''
assert old in s; s = s.replace(old, new, 1)
old = '''                    cond, _ = _split_cond_prohibition(c)
                    if cond and len(cond) >= 4 and cond not in _conds:
                        _conds.add(cond)'''
new = '''                    cond, _ = _split_cond_prohibition(c)
                    cond = re.sub(r"^.{2,10}?时[，,]", "", cond)  # "测试项删除时，" 状语剥离
                    if cond and len(cond) >= 4 and cond not in _conds:
                        _conds.add(cond)'''
assert old in s; s = s.replace(old, new, 1)
old = '''        else:
            event = f"尝试{op}事件"
            action = f"尝试{op}"
            _has_state = any(t.get("entity") == ent for t in cm.get("transition_obligations", []))
            keep = f"{zh}状态保持不变" if _has_state else f"{zh}数据保持不变"'''
new = '''        else:
            event = f"尝试{op}事件"
            action = f"尝试{op}"
            # 字段值违规（接收人同时为空 / 金额超限）：违规在输入数据，When 写明
            _viol = next((c for b in brs for c in _split_clauses(b.get("description", ""))
                          if _INPUT_VIOLATION_RE.search(c)), "")
            if _viol:
                _, _vp = _split_cond_prohibition(_viol)
                event = f"提交违反规则的数据并执行{op}"
                action = f"提交违反规则的数据（{_vp if _vp != _viol else _viol}）并执行{op}"
            _has_state = any(t.get("entity") == ent for t in cm.get("transition_obligations", []))
            keep = f"{zh}状态保持不变" if _has_state else f"{zh}数据保持不变"'''
assert old in s; s = s.replace(old, new, 1)
old = '''            for c in rel:
                _, proh = _split_cond_prohibition(c)
                exp = f"操作被拒绝：{proh}" if proh != c else f"操作被拒绝并提示：{c}"'''
new = '''            for c in rel:
                _, proh = _split_cond_prohibition(c)
                # 碎片禁令（"不可被选择"）缺主语 → 整句
                exp = (f"操作被拒绝：{proh}" if proh != c and len(proh) >= 6
                       else f"操作被拒绝并提示：{c}")'''
assert old in s; s = s.replace(old, new, 1)
old = '''_CAPABILITY_RE = re.compile(r"^(?:实现|支持|提供|具备)")'''
new = '''_CAPABILITY_RE = re.compile(r"^(?:实现|支持|提供|具备)")
# 字段值违规形态（When 写明"提交违反规则的数据"）；对象/权限类禁令不命中
_INPUT_VIOLATION_RE = re.compile(
    r"不能为空|不能同时为空|必填|不能为大于|不能小于|必须包含|必须填|只能填入|应填|不大于|不超过|长度|格式|范围|唯一|整数")'''
assert old in s; s = s.replace(old, new, 1)
old = '''            and not re.search(r"必须|应|只能|需要|可以", clause[:m.start()])):'''
new = '''            and not re.search(r"必须|应|只能|需要|可以|必填", clause[:m.start()])):'''
assert old in s; s = s.replace(old, new, 1)

# ---- 6. show: location phrase ("在项目管理数据列表"/"评价列表") is the display carrier
old = '''            op_txt = op if (op and not _is_create_op(op)) else ""
            if op_txt and (not op_txt.startswith(("查看", "查询", "打开")) or op[:2] in cond):'''
new = '''            op_txt = op if (op and not _is_create_op(op)) else ""
            _loc = _show_location(br_desc)
            if _loc and not (op and op[:2] in cond):
                # 呈现位置在原文（"在项目管理数据列表提供文件整理按钮"）：查看该位置
                cond = cond or ""
                action = f"打开{_loc}并查看显示内容"
                event = f"查看{_loc}显示内容"
            elif op_txt and (not op_txt.startswith(("查看", "查询", "打开")) or op[:2] in cond):'''
assert old in s; s = s.replace(old, new, 1)
old = '''def _show_condition(desc: str) -> tuple[str, str]:'''
new = '''def _show_location(desc: str) -> str:
    """show 规则的呈现位置短语："在X页面/列表"或句首"X列表/页面"；无 → ""。"""
    d = desc or ""
    m = re.search(r"在(.{2,20}?(?:页面|列表|详情页))", d)
    if m:
        return m.group(1)
    m = re.match(r"^(.{2,12}?(?:列表|页面|详情页))", d)
    return m.group(1) if m else ""


def _show_condition(desc: str) -> tuple[str, str]:'''
assert old in s; s = s.replace(old, new, 1)

# ---- 7. legacy gate template: refuse when no LLM V-steps (When "按规则X执行操作" not executable)
old = '''    phase_table = state["phase_table"]
    cm = state["coverage_model"]
    br_desc = br.get("description", "")
    enforcement = br.get("enforcement", "mandatory")
    br_category = br.get("category", "standalone")
    br_id = br.get('constraint_id', '')
    br_restrictive = br.get('restrictive') or False'''
new = '''    phase_table = state["phase_table"]
    cm = state["coverage_model"]
    br_desc = br.get("description", "")
    enforcement = br.get("enforcement", "mandatory")
    br_category = br.get("category", "standalone")
    br_id = br.get('constraint_id', '')
    br_restrictive = br.get('restrictive') or False
    if not (signal_v_steps and signal_v_steps.get(br_id)):
        # 2026-12-17 第一性原理裁决：确定性兜底模板 When=「按规则"X"执行操作」不可
        # 执行（Then 复述规则），不成案；LLM 信号步可用时才走描述性模板。
        _refuse(state, br_id, "gate",
                f"gate 规则无 LLM 信号步且无可执行 When（{br_desc[:30]}…），拒绝建「按规则执行」同义反复案",
                "P1 add_br 绑定 gated_transition_id=<被门禁转换>（关联宿主）或拆出具体规则/kind")
        return None'''
assert old in s; s = s.replace(old, new, 1)

# ---- 8. classifier: gate + gated_transition_id (no state word) → link-only embed
old = '''                    if _pos_has:
                        candidates.append({
                            "category": "state_gate", "host_proc_type": 1,
                            "state_word": _sg_st, "negated": _sg_neg,
                            "pos_state": _pos_st, "neg_state": _neg_st,
                            "priority": 1
                        })
'''
new = '''                    if _pos_has:
                        candidates.append({
                            "category": "state_gate", "host_proc_type": 1,
                            "state_word": _sg_st, "negated": _sg_neg,
                            "pos_state": _pos_st, "neg_state": _neg_st,
                            "priority": 1
                        })
            if not _sg_hit and br.get("gated_transition_id") in {t.get("id") for t in tos}:
                # 显式绑定被门禁转换而文本无状态门禁词（BR-010「审核通过后方可
                # 用于报名」）：只做 RO 关联（覆盖/依赖可见），不改宿主 When/Then
                candidates.append({
                    "category": "br_embed", "host_proc_type": 1,
                    "host_to_id": br["gated_transition_id"],
                    "priority": 1, "link_only": True})
'''
assert old in s; s = s.replace(old, new, 1)
old = '''            if host_procs and bc.get("kind") == "auto":'''
new = '''            if host_procs and (bc.get("kind") == "auto" or bc.get("link_only")):'''
assert old in s; s = s.replace(old, new, 1)
open(S1, 'w', encoding='utf-8', newline='').write(s)

# ---- 9. gated_transition_id plumbing (P1 model/schema → P2)
patch('srs_pipeline/model.py', [
    ('''               branch_dimensions=None, restrictive=False, bound_op=None):''',
     '''               branch_dimensions=None, restrictive=False, bound_op=None,
               gated_transition_id=None):'''),
    ('''                            "restrictive": restrictive, "bound_op": bound_op})''',
     '''                            "restrictive": restrictive, "bound_op": bound_op,
                            "gated_transition_id": gated_transition_id})'''),
    ('''            "bound_op": (esc(bound_op) if bound_op else None)})''',
     '''            "bound_op": (esc(bound_op) if bound_op else None),
            "gated_transition_id": (esc(gated_transition_id) if gated_transition_id else None)})'''),
])
patch('srs_pipeline/schema.py', [
    ('''        Field("branch_dimensions", "branch_dimensions", LLM,
            derived_from="add_br 显式参数第一优先''',
     '''        Field("gated_transition_id", "gated_transition_id", LLM, required=False,
             desc="gate 类规则显式绑定的被门禁转换 id（T-xxx）：文本无状态门禁词时 S1 只做 RO 关联到该转换的用例；"
                  "XC 派生规则由 P2 自动透传 target_transition。"),
        Field("branch_dimensions", "branch_dimensions", LLM,
            derived_from="add_br 显式参数第一优先'''),
])
patch('context/generate_obligation_model.py', [
    ('''        "bound_op": br.get("bound_op"),
        "restrictive": br.get("restrictive", False),''',
     '''        "bound_op": br.get("bound_op"),
        "gated_transition_id": br.get("gated_transition_id"),
        "restrictive": br.get("restrictive", False),'''),
])

# ---- 10. pt15 data
patch('srs_data/pt_srsv15.py', [
    ('''             entities_involved=["E-LAB", "E-BMJL"], constrained_entity="E-LAB", source_ref="20.3.1实验室信息", restrictive=True,''',
     '''             entities_involved=["E-LAB", "E-BMJL"], constrained_entity="E-LAB", source_ref="20.3.1实验室信息", restrictive=True,
             gated_transition_id="T-022",  # 文本无状态词；关联被门禁的报名转换用例（XC-021~023 已表达启用前置）'''),
    ('''             kind="gate",
             desc="批量处理页面选择列中只有已上传对应文件且未提交审核的记录才可以被选定",''',
     '''             kind="show",
             desc="批量处理页面选择列中只有已上传对应文件且未提交审核的记录才可以被选定",'''),
])
s = open('srs_data/pt_srsv15.py', encoding='utf-8').read()
i = s.index('desc="用户通过表单或审核一个已存在的任务，生成一个新的审核任务，系统发送短信通知相关负责人"')
j = s.index(')', i)
print(s[i:j])
