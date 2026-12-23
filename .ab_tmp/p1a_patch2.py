"""Phase 1a patch 2: rewrite _generate_type7_standalone with kind templates."""
p = 'nodes/s1_generation.py'
s = open(p, encoding='utf-8').read()

start = s.index('def _generate_type7_standalone(')
end_marker = '''# ---------------------------------------------------------------------------
# Type9 — Field Validation procedures (independent BDD scenarios)'''
end = s.index(end_marker)
old_fn = s[start:end]

new_fn = '''def _show_condition(desc: str) -> tuple[str, str]:
    """show 类规则的前置条件子句：首个以 后/时/之后 结尾的短句（"用户登录成功后"）
    → (条件句, 其余文本)；无 → ("", desc)。"""
    parts = re.split(r"[，,；;]", desc or "", maxsplit=1)
    if len(parts) == 2 and len(parts[0]) <= 20 and parts[0].endswith(("后", "时", "之后")):
        return parts[0].strip(), parts[1].strip()
    return "", (desc or "").strip()


def _split_cond_prohibition(clause: str) -> tuple[str, str]:
    """强禁令句 → (条件主语, 禁令部分)："具有流程信息的用户不能进行删除" →
    ("具有流程信息的用户", "不能进行删除")。条件主语过短（<4 字，如"留存时间
    只能填入…"）视为不可拆，返回 ("", clause)。"""
    m = re.search(r"(不可|不能|禁止|不得|不允许|无法|无权)", clause)
    if m and m.start() >= 4:
        return clause[:m.start()].strip("，,、 ", ), clause[m.start():].strip()
    return "", clause


def _clause_relates(clause: str, op_name: str) -> bool:
    """分句是否涉及本案操作（动宾前缀或其通用同义词出现在分句中）。"""
    head = (op_name or "")[:2]
    syn = {head} | {k for k, v in _CRUD_SYNONYMS.items() if v == head}
    return any(x and x in clause for x in syn)


def _pick_non_allowed_role(cm: dict, desc: str) -> str:
    """授权类 reject 规则（"只对 X 和 Y 开放"）的执行者：模型角色中不在
    允许名单内的首个业务角色（优先非管理员角色，使拒绝断言更尖锐）。"""
    roles = [r.get("name") for r in ((cm.get("_context") or {}).get("roles") or [])
             if r.get("name") and r["name"] not in desc and r["name"] not in ("系统", "system")]
    biz = [r for r in roles if "管理员" not in r]
    return (biz or roles or [""])[0]


def _auto_time_control(trigger: str) -> dict | None:
    """auto 规则的 time_control：触发条件含时间量/日程才申报（机制按语义：
    日程词→调度器触发；经过时长→时钟注入）。"""
    if not re.search(r"\\d+\\s*(?:分钟|小时|天|日|个月)|每天|每周|每月|定时|周期|到期前|工作日", trigger or ""):
        return None
    mech = ("scheduler_manual_trigger"
            if re.search(r"每天|每周|每月|定时|周期|工作日|上午|下午|\\d+\\s*点", trigger)
            else "clock_injection")
    return {"mechanism": mech, "status": "planned"}


def _generate_type7_standalone(br_classifications: list[dict], state: AgentState,
                               entity_name_map: dict | None = None,
                               signal_v_steps: dict[str, list[dict]] | None = None) -> list[dict]:
    """Generate standalone Type7 procedures from standalone BRs only.

    kind 模板（2026-12-17 第一性原理裁决）：非 gate 类规则按 P1 声明的可观测
    形态成案——reject 按 (实体, 被约束操作, 门禁态) 分组（同操作多规则 →
    同案多 Then）；confirm/compute/show/auto 单规则单案。被约束操作解析失败
    且无兜底的 reject、无触发条件的 auto 拒绝建案并告警（When 不可执行的用例
    不是用例，修法：P1 add_br 绑定 bound_op）。
    gate 类（未进嵌入链的剩余规则）沿用描述性模板 + LLM/原子拆解 Then。

    When ``signal_v_steps`` is provided, LLM-generated V-steps are used
    in place of the deterministic template decomposition (gate 类).
    """
    if signal_v_steps is None:
        signal_v_steps = {}
    phase_table = state["phase_table"]
    topo = state["topology_levels"]
    cm = state["coverage_model"]
    id_to_zh = {v: k for k, v in (entity_name_map or {}).items()}
    warnings = state.setdefault("warnings", [])

    def _shell(entity_id: str, givens: list[dict], when: dict, thens: list[dict],
               hints: list[str], source_ids: list[str], gate_state: str = "",
               time_control: dict | None = None, risk_trait: str = "",
               post_state: str = "") -> dict:
        tl = topo.get(entity_id, 0)
        res = _resolve_phase_for_non_transition(state, entity_id, obligation_type=ObligationType.RULE)
        phase, phase_basis = res["phase"], res["basis"]
        if gate_state:
            dim = _sg_dim_for_state(gate_state, entity_id, cm)
            if dim:
                gp, gb = _sg_state_phase(state, entity_id, dim, gate_state)
                if gp > phase:
                    phase, phase_basis = gp, gb
        phase_name = (phase_table.get("phase_names", [])[phase]
                      if phase < len(phase_table.get("phase_names", [])) else f"P{phase}")
        return {
            "temp_id": f"PROC-T7-{_next_gen_seq()}",
            "source_ids": source_ids,
            "entity": entity_id,
            "dimension": None,
            "obligation_type": ObligationType.RULE,
            "risk_trait": risk_trait,
            "givens": givens,
            "when": when,
            "thens": thens,
            "operation_hints": hints,
            "time_control": time_control,
            "gen_seq": _gen_seq_counter,
            "post_state": post_state or f"{entity_id}→(规则验证完成)",
            "cascade_chain": None,
            "embedded_brs": [],
            "_S2_fields": _make_S2_fields(
                phase, phase_name, phase_basis, tl, 1, 0, "rule", 6, 1, None),
            "_S3_fields": _make_S3_fields(),
            "_S4_fields": _make_S4_fields(),
        }

    def _rule_given(ent: str, br: dict) -> dict:
        return _make_given(target=ent, state="规则适用前提满足",
                           description=br.get("description", ""), given_type="rule")

    procedures: list[dict] = []
    standalone_brs = [bc for bc in br_classifications if bc["category"] == "standalone"]
    reject_groups: dict[tuple, dict] = {}

    for bc in standalone_brs:
        br = bc["br"]
        kind = bc.get("kind") or br.get("kind") or "gate"
        br_desc = br.get("description", "") or ""
        br_id = br.get("constraint_id", "")
        entities_raw = br.get("entities_involved", br.get("entities", ""))
        br_entities = _resolve_entity_names(entities_raw, entity_name_map)
        constrained = br.get("constrained_entity")
        ent = constrained or (br_entities[0] if br_entities else state.get("primary_entity", ""))
        zh = id_to_zh.get(ent, ent)
        if kind == "gate":
            # ── 既有描述性模板（未进嵌入链的 gate 类 / 旧数据）──
            proc = _generate_type7_legacy(br, state, entity_name_map, signal_v_steps,
                                          ent, zh)
            if proc:
                procedures.append(proc)
            continue

        ops = _resolve_rule_ops(br, constrained, br_entities, cm, zh, kind)
        gate_g = _rule_gate_given(ent, zh, br_desc, cm)
        gate_state = gate_g["state"] if gate_g else ""

        if kind == "reject":
            if not ops:
                warnings.append(
                    f"BR {br_id}: reject 规则无法解析被约束操作，拒绝建案"
                    f"（{br_desc[:30]}…）；修法：P1 add_br 增加 bound_op=<操作名>")
                continue
            authz_neg = bool(br.get("category") == "authorization" and _ONLY_ROLE_RE.search(br_desc))
            for o in ops:
                g = reject_groups.setdefault((ent, o["op"], gate_state), {
                    "ent": ent, "zh": zh, "op": o, "brs": [], "authz_neg": authz_neg})
                if br_id not in [b.get("constraint_id") for b in g["brs"]]:
                    g["brs"].append(br)
            continue

        if kind in ("confirm", "compute") and not ops:
            warnings.append(
                f"BR {br_id}: {kind} 规则无法解析所在操作，拒绝建案"
                f"（{br_desc[:30]}…）；修法：P1 add_br 增加 bound_op=<操作名>")
            continue
        o = ops[0] if ops else None
        op = (o or {}).get("op", "")
        actor = (o or {}).get("actor", "")

        if kind == "confirm":
            givens = []
            if gate_g:
                givens.append(gate_g)
            elif not _is_create_op(op):
                eg = _rule_existence_given(state, ent, zh)
                if eg:
                    givens.append(eg)
            m = re.search(r"[「‘'\\"]([^」’'\\"]{4,80})[」’'\\"]", br_desc)
            if not (givens and m):
                givens.append(_rule_given(ent, br))
            when = _make_when(
                target=ent, event=f"执行{op}事件",
                actor=actor or _resolve_proc_actor(cm, state, None, ent, action=f"执行{op}"),
                action=f"执行{op}")
            prompt = f"系统弹出确认提示：「{m.group(1)}」" if m else "系统弹出确认提示"
            thens = [
                _make_then(target=ent, expectation=prompt, kind="prompt", br_refs=[br_id]),
                _make_then(target=ent, expectation=f"选择取消：不执行{op}，{zh}保持当前状态",
                           kind="state", br_refs=[br_id]),
                _make_then(target=ent, expectation=f"选择确定：{op}生效",
                           kind="state", br_refs=[br_id]),
            ]
            hints = [f"导航至{zh}页面", f"执行{op}，先选择取消核对未执行，再执行并选择确定核对生效"]
            procedures.append(_shell(ent, givens, when, thens, hints,
                                     [br.get("id", br_id)], gate_state,
                                     post_state=f"{ent}→(确认后{op})"))
            continue

        if kind == "compute":
            givens = []
            if not _is_create_op(op):
                eg = _rule_existence_given(state, ent, zh)
                if eg:
                    givens.append(eg)
            if not givens:
                givens.append(_rule_given(ent, br))
            when = _make_when(
                target=ent, event=f"按规则输入数据执行{op}事件",
                actor=actor or _resolve_proc_actor(cm, state, None, ent, action=f"执行{op}"),
                action=f"按规则输入数据执行{op}")
            thens = [_rule_then(br, c, target=ent) for c in
                     [c.strip() for c in re.split(r"[；;]", br_desc) if c.strip()]] or [_rule_then(br, br_desc, ent)]
            hints = [f"导航至{zh}页面", f"按规则准备输入数据，执行{op}，核对计算结果"]
            procedures.append(_shell(ent, givens, when, thens, hints, [br.get("id", br_id)], gate_state))
            continue

        if kind == "show":
            cond, rest = _show_condition(br_desc)
            givens = []
            if gate_g:
                givens.append(gate_g)
            if cond:
                givens.append(_make_given(target=ent, state="", description=cond.rstrip("后时"),
                                          given_type="constraint"))
            if not givens:
                eg = _rule_existence_given(state, ent, zh)
                givens.append(eg or _rule_given(ent, br))
            elif cond and not gate_g and not _is_create_op(op) and op and op[:2] not in cond:
                eg = _rule_existence_given(state, ent, zh)
                if eg:
                    givens.insert(0, eg)
            op_txt = op if (op and not _is_create_op(op) and op[:2] not in cond) else ""
            action = f"打开{zh}页面" + (f"并进入{op_txt}" if op_txt else "")
            when = _make_when(
                target=ent, event=f"查看{zh}页面显示内容",
                actor=actor or _resolve_proc_actor(cm, state, None, ent, action=action),
                action=action)
            thens = [_rule_then(br, c, target=ent) for c in
                     [c.strip() for c in re.split(r"[；;]", rest) if c.strip()]]
            hints = [f"导航至{zh}页面"] + ([f"执行{op_txt}，核对页面显示内容"] if op_txt
                                          else ["核对页面显示内容与规则描述一致"])
            procedures.append(_shell(ent, givens, when, thens, hints, [br.get("id", br_id)], gate_state))
            continue

        if kind == "auto":
            pairs = _split_auto_clauses(br_desc)
            trig_pairs = [(t, e) for t, e in pairs if t]
            if not trig_pairs and ops:
                trig_pairs = [(f"执行{ops[0]['op']}", "")]
            if not trig_pairs:
                warnings.append(
                    f"BR {br_id}: auto 规则无显式触发条件且无宿主转换，拒绝建案"
                    f"（{br_desc[:30]}…）；修法：P1 为效果建转换（side_effects 复述规则）"
                    f"或 add_br 增加 bound_op=<触发操作名>")
                continue
            trig, eff = trig_pairs[0]
            givens = []
            # 条件数据分句（如/如果/当/若 …）是可构造的 Given
            for c in [c.strip() for c in re.split(r"[，,；;]", br_desc) if c.strip()]:
                if re.match(r"(?:如|如果|当|若)", c):
                    givens.append(_make_given(target=ent, state="", description=c.rstrip("，,则"),
                                              given_type="constraint"))
            eg = _rule_existence_given(state, ent, zh)
            if eg:
                givens.insert(0, eg)
            if not givens:
                givens.append(_rule_given(ent, br))
            eff_parts = [e for _, e in pairs if e]
            action = f"自动{eff_parts[0]}" if eff_parts else "系统自动处理"
            when = _make_when(
                target=ent, event=trig if trig.endswith(("后", "时")) else f"{trig}后",
                actor="系统", action=action)
            thens = [_rule_then(br, e, target=ent) for e in eff_parts]
            tc = _auto_time_control(trig)
            hints = [f"构造触发条件（{trig}）",
                     "等待系统自动处理（或手动触发定时任务）后核对结果"]
            procedures.append(_shell(ent, givens, when, thens, hints, [br.get("id", br_id)],
                                     gate_state, time_control=tc,
                                     post_state=f"{ent}→(系统自动处理完成)"))
            continue

    # ── reject 建案：同 (实体, 操作, 门禁态) 的规则合并为一案多 Then ──
    for (ent, op, gst), g in reject_groups.items():
        zh, brs = g["zh"], g["brs"]
        givens = []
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
            if cond and len(cond) >= 4:
                givens.append(_make_given(target=ent, state="", description=f"测试数据：{cond}",
                                          given_type="constraint"))
            else:
                givens.append(_rule_given(ent, b))
        if g["authz_neg"]:
            actor = _pick_non_allowed_role(cm, brs[0].get("description", ""))
        else:
            actor = g["op"].get("actor") or _resolve_proc_actor(cm, state, None, ent, action=f"尝试{op}")
        if _is_create_op(op):
            event = f"在{op}表单中填入违反规则的字段值并提交"
            action = f"提交含违规值的{op}表单"
            keep = f"{zh}未被创建，表单数据未保存"
        else:
            event = f"尝试{op}事件"
            action = f"尝试{op}"
            keep = f"{zh}状态保持不变"
        when = _make_when(target=ent, event=event, actor=actor, action=action)
        thens = []
        for b in brs:
            bid = b.get("constraint_id", "")
            clauses = [c.strip() for c in re.split(r"[；;]", b.get("description", "")) if c.strip()]
            rel = [c for c in clauses if _clause_relates(c, op)] or clauses
            for c in rel:
                _, proh = _split_cond_prohibition(c)
                thens.append(_make_then(target=ent, expectation=f"操作被拒绝：{proh}" if proh != c else f"操作被拒绝并提示：{c}",
                                        kind="prompt", br_refs=[bid]))
        thens.append(_make_then(target=ent, expectation=keep, kind="state",
                                br_refs=[b.get("constraint_id", "") for b in brs]))
        hints = ([f"导航至{zh}页面", f"在{op}表单中按规则填入违规值并提交，核对拒绝提示"] if _is_create_op(op)
                 else [f"导航至{zh}页面", f"按规则构造前置数据后尝试{op}，核对操作被拒绝且状态未变"])
        if g["authz_neg"]:
            hints = [f"以{actor}身份登录", f"尝试{op}，核对访问被拒绝"]
        procedures.append(_shell(ent, givens, when, thens, hints,
                                 [b.get("id", b.get("constraint_id", "")) for b in brs], gst,
                                 risk_trait="authz_negative" if g["authz_neg"] else "",
                                 post_state=f"{ent}→(操作被拒绝)"))

    return procedures


def _generate_type7_legacy(br: dict, state: AgentState, entity_name_map: dict | None,
                           signal_v_steps: dict, ent: str, zh: str) -> dict | None:
    """gate 类剩余规则的描述性模板（v29 Type8 主模板）：When=按规则执行，
    Then=LLM 信号步 / 原子拆解；conditional 规则只保留正面断言（负面原子
    「不满足条件时规则不触发」是非事件断言，2026-12-17 撤销）。"""
    phase_table = state["phase_table"]
    cm = state["coverage_model"]
    br_desc = br.get("description", "")
    enforcement = br.get("enforcement", "mandatory")
    br_category = br.get("category", "standalone")
    br_id = br.get('constraint_id', '')
    br_restrictive = br.get('restrictive') or False
    category_focus = {
        "authorization": "验证权限控制: 无权限者不可操作",
        "computation": "验证计算逻辑: 输入→输出正确",
        "notification": "验证通知触发: 事件产生对应消息",
        "data_integrity": "验证数据约束: 边界值有效, 越界值被拒绝",
        "timing": "验证时间约束: 触发条件满足时生效, 延迟符合预期",
        "validation": "验证数据校验: 条件满足通过, 条件不满足被拒绝",
    }.get(br_category, "")

    # v29 修复 (Type7 同义反复): restrictive BR 且能抽取出被禁止操作时,
    # 用确定性负向模板(违规场景 → 拦截断言),不再产出 When/Then 同文
    # 的"按规则X执行操作 / Then: [BR] X"。
    _type7_action_verbs = _get_action_verbs(cm)
    neg_op = (_extract_negative_op(br_desc, _type7_action_verbs) if br_restrictive else "")
    if neg_op:
        givens = [_make_given(target=ent, state="规则适用前提满足",
                              description=br_desc, given_type="rule")]
        when = _make_when(
            target=ent, event=f"尝试执行被规则禁止的{neg_op}操作",
            actor=_resolve_proc_actor(cm, state, None, ent, action=f"尝试执行{neg_op}操作"),
            action=f"尝试执行{neg_op}操作")
        thens = _build_negative_test_thens(br_id, br_desc, ent, _type7_action_verbs)
    else:
        givens = [_make_given(target=ent, state="规则适用前提满足",
                              description=f"{br_desc}", given_type="rule")]
        when = _make_when(
            target=ent, event=f"按规则\\"{br_desc}\\"执行操作事件",
            actor=_resolve_proc_actor(cm, state, None, ent,
                                      action=f"按规则\\"{br_desc}\\"执行操作"),
            action=f"按规则\\"{br_desc}\\"执行操作")
        thens: list[dict] = []

    llm_v_steps = signal_v_steps.get(br_id) if signal_v_steps else None
    if llm_v_steps:
        thens = []
        for vs in llm_v_steps:
            loc = vs.get("target", ent)
            exp = vs.get("expectation", "")
            if not exp:
                continue
            thens.append(_make_then(target=loc, expectation=exp,
                                    kind=vs.get("kind", "behavior"),
                                    br_refs=[br_id] + vs.get("br_refs", [])))
    elif not neg_op:
        atoms = _decompose_br_desc(br_id, br_desc, state.get('br_decomposition', {}))
        for sub_label, assertion in atoms:
            if enforcement == "conditional":
                focus_hint = f" ({category_focus})" if category_focus else ""
                thens.append(_make_then(
                    target=ent, expectation=f"[{sub_label}]正面: {_polish_rule_desc(assertion)}{focus_hint}",
                    kind="behavior", br_refs=[sub_label]))
            else:
                thens.append(_make_then(
                    target=ent, expectation=f"[{sub_label}] {assertion}",
                    kind="behavior", br_refs=[sub_label]))

    _is_timing_br = (br.get("category") == "timing" or "超时" in br_desc or "时限" in br_desc
                     or any(k in br_desc for k in ("每天", "每周", "每月", "定时", "周期", "次日", "工作日")))
    _br_biz_cat = br.get("category") or ""
    _rule_exec_hints = {
        "notification": ["触发对应业务动作后，核对通知/短信/邮件的接收人、内容与抄送"],
        "computation": ["按规则构造正面数据核对计算结果，再构造越界/负值数据核对拒绝或折算"],
        "authorization": ["分别以允许与不允许的角色登录，核对页面/按钮可见性与操作拦截"],
        "usability": ["按规则描述核对页面元素/交互行为的存在性与表现"],
        "display": ["按规则描述核对列表/详情字段的展示内容"],
        "validation": ["按规则构造满足条件与不满足条件的两组数据，分别核对通过与拒绝"],
    }.get(_br_biz_cat, [])
    if _is_timing_br:
        _rule_exec_hints = ["调整系统时间至触发点（或等待定时任务执行）后核对触发结果"] + _rule_exec_hints
    _rule_exec_hints = [f"导航至{ent}页面"] + _rule_exec_hints

    tl = state["topology_levels"].get(ent, 0)
    phase_res = _resolve_phase_for_non_transition(state, ent, obligation_type=ObligationType.RULE)
    phase, phase_basis = phase_res["phase"], phase_res["basis"]
    return {
        "temp_id": f"PROC-T7-{_next_gen_seq()}",
        "source_ids": [br.get("id", br.get("constraint_id", ""))],
        "entity": ent,
        "dimension": None,
        "obligation_type": ObligationType.RULE,
        "risk_trait": "",
        "givens": givens,
        "when": when,
        "thens": thens,
        "operation_hints": _rule_exec_hints,
        "time_control": ({"mechanism": "scheduler_manual_trigger", "status": "planned"}
                         if _is_timing_br else None),
        "gen_seq": _gen_seq_counter,
        "post_state": f"{ent}→(规则验证完成)",
        "cascade_chain": None,
        "embedded_brs": [],
        "_S2_fields": _make_S2_fields(
            phase, phase_table["phase_names"][phase] if phase < len(phase_table["phase_names"]) else f"P{phase}",
            phase_basis, tl, 1, 0, "rule", 6, 1, None),
        "_S3_fields": _make_S3_fields(),
        "_S4_fields": _make_S4_fields(),
    }


'''
s = s[:start] + new_fn + s[end:]
open(p, 'w', encoding='utf-8', newline='').write(s)
print("ok, replaced", len(old_fn), "chars")
