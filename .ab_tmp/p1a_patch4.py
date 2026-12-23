"""Phase 1a patch 4: fixes after first PT017 run."""
p = 'nodes/s1_generation.py'
s = open(p, encoding='utf-8').read()


def rep(old, new, count=1):
    global s
    assert old in s, old[:80]
    s = s.replace(old, new, count)


# 1. classifier: reject → always standalone template (Type6 host alignment on template
#    actions "尝试执行从X到Y的操作" is unreliable; rule×op is its own atomic unit)
rep('''            elif kind == "reject":
                # reject 类若已有同实体的 Type6 负向案，则把拒绝断言并入；
                # 否则独立 reject 模板（构造期解析被约束操作，解析失败拒绝建案）。
                _ops = _resolve_rule_ops(br, constrained, br_entities, cm, _zh, kind)
                _it = next((ro for ro in ro_by_type.get("invalid_transition", [])
                            if ro["entity"] == constrained
                            or ro["entity"] in br_entities), None)
                if _it and _ops:
                    candidates.append({
                        "category": "negative_test", "host_proc_type": 6,
                        "host_ro_id": _it["id"], "priority": 1, "kind": kind,
                        "ops": sorted(o["op"] for o in _ops)})
            candidates.append({"category": "standalone", "host_proc_type": 7,
                               "priority": 9, "kind": kind})
''', '''            # reject：独立 reject 模板（规则×被约束操作是独立原子单元；Type6
            # 负向案的 when.action 是"尝试执行从X到Y的操作"模板串，无法按操作
            # 对齐并入）。被约束操作在模板层解析，失败拒绝建案并告警。
            candidates.append({"category": "standalone", "host_proc_type": 7,
                               "priority": 9, "kind": kind})
''')

# auto: multi-host link (classifier records host_to_ids)
rep('''            if kind == "auto":
                # auto 类优先并入复述同一效果的转换案（T-088 连续输错密码锁定
                # = BR-002 的可执行形态）；无宿主 → 独立 auto 模板。
                _host = _find_auto_host_to(br, tos, br_entities)
                if _host:
                    candidates.append({
                        "category": "br_embed", "host_proc_type": 1,
                        "host_to_id": _host["id"], "priority": 1, "kind": kind})
''', '''            if kind == "auto":
                # auto 类优先并入复述同一效果的转换案（T-088 连续输错密码锁定
                # = BR-002 的可执行形态；复合效果规则可挂多个宿主，如 BR-013
                # → T-018 台账记入 + T-085 到期提醒）；无宿主 → 独立 auto 模板。
                _hosts = _find_auto_host_tos(br, tos, br_entities)
                if _hosts:
                    candidates.append({
                        "category": "br_embed", "host_proc_type": 1,
                        "host_to_ids": [h["id"] for h in _hosts],
                        "host_to_id": _hosts[0]["id"], "priority": 1, "kind": kind})
''')
rep('''def _find_auto_host_to(br: dict, tos: list[dict], br_entities: list[str]) -> dict | None:
    """auto 规则的可执行宿主：效果与规则重合（≥2）的转换，取重合度最高者。"""
    desc = br.get("description", "") or ""
    best, best_score = None, 0
    for to in tos:
        if to.get("entity") not in br_entities:
            continue
        sc = _auto_host_score(desc, to)
        if sc > best_score:
            best, best_score = to, sc
    return best if best_score >= 2 else None
''', '''def _find_auto_host_tos(br: dict, tos: list[dict], br_entities: list[str]) -> list[dict]:
    """auto 规则的可执行宿主：效果与规则重合（≥2）的转换；取最高重合度
    的全部（复合效果规则有多个宿主时同分并列），只做 RO 关联不追加 Then。"""
    desc = br.get("description", "") or ""
    scored = [(_auto_host_score(desc, to), to) for to in tos if to.get("entity") in br_entities]
    best = max((sc for sc, _ in scored), default=0)
    return [to for sc, to in scored if best >= 2 and sc == best]
''')

# 2. warnings plumbing: share S1's list
rep('''    cm = state["coverage_model"]
    warnings = list(state.get("warnings", []))
    errors = list(state.get("errors", []))

    # Build indices (same as V2)''', '''    cm = state["coverage_model"]
    warnings = list(state.get("warnings", []))
    # BR 分类/模板/嵌入层的告警写回同一列表（此前各层本地副本丢失）
    state["warnings"] = warnings
    errors = list(state.get("errors", []))

    # Build indices (same as V2)''')
rep('''    bds = cm.get("_context", {}).get("branch_dimensions", [])
    tos = cm.get("transition_obligations", [])
    co_constraint = indices["co_constraint"]
    eo_by_type = indices["eo_by_type"]
    ro_by_type = indices["ro_by_type"]
    entity_name_map = indices.get("entity_name_map", {})
    warnings = list(state.get("warnings", []))
''', '''    bds = cm.get("_context", {}).get("branch_dimensions", [])
    tos = cm.get("transition_obligations", [])
    co_constraint = indices["co_constraint"]
    eo_by_type = indices["eo_by_type"]
    ro_by_type = indices["ro_by_type"]
    entity_name_map = indices.get("entity_name_map", {})
    warnings = state.setdefault("warnings", [])
''')
rep('''    dep_map = state["dep_state_phase_map"]
    phase_table = state["phase_table"]
    warnings = list(state.get("warnings", []))
    total_embedded = 0''', '''    dep_map = state["dep_state_phase_map"]
    phase_table = state["phase_table"]
    warnings = state.setdefault("warnings", [])
    total_embedded = 0''')

# 7. auto embed: link-only (multi-host), no Then appends
start = s.index('''        elif bc["category"] == "br_embed":''')
end = s.index('''        elif bc["category"] == "negative_test":''')
s = s[:start] + '''        elif bc["category"] == "br_embed":
            # v29 #23b: standalone BR embedded into same-entity Type1 proc
            host_to_ids = bc.get("host_to_ids") or [bc.get("host_to_id")]
            host_procs = [p for p in procedures
                          if p["obligation_type"] == ObligationType.TRANSITION
                          and any(h in p.get("source_ids", []) for h in host_to_ids if h)
                          and p.get("risk_trait") != "audit_rejection"]
            if host_procs and bc.get("kind") == "auto":
                # auto 类并入复述同一效果的转换案（T-088 连续输错密码锁定 =
                # BR-002）：只做 RO 关联（source_ids/embedded_brs，覆盖与依赖
                # 可见），不追加 Then——宿主 Then 已陈述效果，规则其余分句
                # （如 BR-011 的 B/C 级审批路径）不属于该宿主的执行场景。
                for proc in host_procs:
                    if br_id not in proc.setdefault("embedded_brs", []):
                        proc["embedded_brs"].append(br_id)
                    if br.get("id") and br.get("id") not in proc["source_ids"]:
                        proc["source_ids"].append(br["id"])
                    total_embedded += 1
                continue

''' + s[end:]

# 3. reject group: dedupe Then text + keep text by lifecycle
rep('''        thens = []
        for b in brs:
            bid = b.get("constraint_id", "")
            clauses = [c.strip() for c in re.split(r"[；;]", b.get("description", "")) if c.strip()]
            rel = [c for c in clauses if _clause_relates(c, op)] or clauses
            for c in rel:
                _, proh = _split_cond_prohibition(c)
                thens.append(_make_then(target=ent, expectation=f"操作被拒绝：{proh}" if proh != c else f"操作被拒绝并提示：{c}",
                                        kind="prompt", br_refs=[bid]))
''', '''        thens: list[dict] = []
        _seen: dict[str, int] = {}
        for b in brs:
            bid = b.get("constraint_id", "")
            clauses = [c.strip() for c in re.split(r"[；;]", b.get("description", "")) if c.strip()]
            rel = [c for c in clauses if _clause_relates(c, op)] or clauses
            for c in rel:
                _, proh = _split_cond_prohibition(c)
                exp = f"操作被拒绝：{proh}" if proh != c else f"操作被拒绝并提示：{c}"
                if exp in _seen:  # 同操作多规则复述同一禁令 → 合并 br_refs
                    thens[_seen[exp]]["br_refs"].append(bid)
                    continue
                _seen[exp] = len(thens)
                thens.append(_make_then(target=ent, expectation=exp, kind="prompt", br_refs=[bid]))
''')
rep('''        if _is_create_op(op):
            event = f"在{op}表单中填入违反规则的字段值并提交"
            action = f"提交含违规值的{op}表单"
            keep = f"{zh}未被创建，表单数据未保存"
        else:
            event = f"尝试{op}事件"
            action = f"尝试{op}"
            keep = f"{zh}状态保持不变"
''', '''        if _is_create_op(op):
            event = f"在{op}表单中填入违反规则的字段值并提交"
            action = f"提交含违规值的{op}表单"
            keep = f"{zh}未被创建，表单数据未保存"
        else:
            event = f"尝试{op}事件"
            action = f"尝试{op}"
            _has_state = ent in ((cm.get("_context") or {}).get("state_info") or {})
            keep = f"{zh}状态保持不变" if _has_state else f"{zh}数据保持不变"
''')

# 4. auto template fixes
rep('''            trig, eff = trig_pairs[0]
            givens = []''', '''            trig, eff = trig_pairs[0]
            # 效果句只取有触发条件的分句（无触发条件的分句仅作 Then）
            eff_parts = [e for t, e in pairs if e and t]
            givens = []''')
rep('''            if not givens:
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
''', '''            if not givens:
                givens.append(_rule_given(ent, br))
            action = re.split(r"[，,]", eff_parts[0])[0] if eff_parts else "系统自动处理"
            when = _make_when(
                target=ent,
                event=trig if (trig.endswith(("后", "时", "之前", "以后")) or "后如" in trig
                               or "后未" in trig) else f"{trig}后",
                actor="系统", action=action)
            # 无触发条件的分句（如 BR-031 的授权权限陈述）与效果句一并作 Then
            thens = [_rule_then(br, e, target=ent) for e in eff_parts]
            thens += [_rule_then(br, c, target=ent) for t, c in pairs if not t and c]
            tc = _auto_time_control(trig + " " + " ".join(eff_parts))
            hints = [f"构造触发条件（{trig}）",
                     ("等待系统自动处理（或手动触发定时任务）后核对结果" if tc
                      else "核对系统自动处理的结果")]
''')

# 5. show Given fallback + op action rule
rep('''            if not givens:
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
''', '''            if not givens:
                # 无门禁态/条件句：对象存在是查看类操作的真实前置（规则原文
                # 已是 Then，不再作 Given 复述）
                eg = _rule_existence_given(state, ent, zh)
                givens.append(eg or _make_given(target=ent, state="存在",
                                                description=f"{zh}已存在", given_type="restatement"))
            elif cond and not gate_g and not _is_create_op(op) and op and op[:2] not in cond:
                eg = _rule_existence_given(state, ent, zh)
                if eg:
                    givens.insert(0, eg)
            op_txt = op if (op and not _is_create_op(op) and op[:2] not in cond) else ""
            if op_txt and not op_txt.startswith(("查看", "查询", "打开")):
                # 操作本身是呈现载体（导出日志Excel）：执行操作后核对呈现
                action = f"执行{op_txt}"
                event = f"执行{op_txt}后核对显示内容"
            else:
                action = f"打开{zh}页面" + (f"并进入{op_txt}" if op_txt else "")
                event = f"查看{zh}页面显示内容"
            when = _make_when(
                target=ent, event=event,
                actor=actor or _resolve_proc_actor(cm, state, None, ent, action=action),
                action=action)
''')

# 6. compute Given
rep('''        if kind == "compute":
            givens = []
            if not _is_create_op(op):
                eg = _rule_existence_given(state, ent, zh)
                if eg:
                    givens.append(eg)
            if not givens:
                givens.append(_rule_given(ent, br))
''', '''        if kind == "compute":
            givens = []
            if _is_create_op(op):
                givens.append(_make_given(target=ent, state="",
                                          description=f"{op}表单已打开（{zh}尚未提交）",
                                          given_type="constraint"))
            else:
                eg = _rule_existence_given(state, ent, zh)
                givens.append(eg or _make_given(target=ent, state="存在",
                                                description=f"{zh}已存在", given_type="restatement"))
''')

open(p, 'w', encoding='utf-8', newline='').write(s)
print("ok")
