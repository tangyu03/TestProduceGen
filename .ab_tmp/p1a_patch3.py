"""Phase 1a patch 3: _embed_brs cleanup (forbidden-op template, negative atoms, auto embed)."""
p = 'nodes/s1_generation.py'
s = open(p, encoding='utf-8').read()

# (a) negative_test: no host → refuse (was: new Type6 variant with "执行被禁操作：<原文>")
start = s.index('''            if not host_procs:
                # Create new Type6 variant procedure (negative_test BR with no existing Type6)''')
end = s.index('''        elif bc["category"] == "state_gate":''')
new_a = '''            if not host_procs:
                # 2026-12-17 第一性原理裁决：无对齐宿主时不再新建「执行被禁操作：
                # <规则原文>」Type6 变体（When 不可执行；被约束操作未解析）。
                # 带操作锚的 reject 规则由分类层走独立模板；此处剩余的是 gate
                # 类/旧数据，拒绝建案并告警指明修法。
                warnings.append(
                    f"BR {br_id}: negative_test 无对齐 Type6 宿主（被禁操作 "
                    f"{_neg_op or '未解析'}），拒绝建「执行被禁操作」变体；"
                    f"带操作的规则请声明 kind=reject")
                continue

'''
s = s[:start] + new_a + s[end:]

# (b) negative atoms in embed loop
old_b = '''            elif enforcement == "conditional":
                atoms = _decompose_br_desc(br_id, br_desc, state.get('br_decomposition', {}))
                for sub_label, assertion in atoms:
                    proc["thens"].append(_make_then(
                        target=loc,
                        expectation=f"[{sub_label}]正面: {_polish_rule_desc(assertion)}",
                        kind="behavior", br_refs=[sub_label], cross_refs=cross_refs,
                    ))
                    proc["thens"].append(_make_then(
                        target=loc,
                        expectation=f"[{sub_label}]负面: 不满足条件时规则不触发",
                        kind="behavior", br_refs=[sub_label], cross_refs=cross_refs,
                    ))
'''
new_b = '''            elif enforcement == "conditional":
                # 2026-12-17 撤销负面原子：「不满足条件时规则不触发」是非事件
                # 断言，执行者无从核对（同门禁对照面撤销裁决）。
                atoms = _decompose_br_desc(br_id, br_desc, state.get('br_decomposition', {}))
                for sub_label, assertion in atoms:
                    proc["thens"].append(_make_then(
                        target=loc,
                        expectation=f"[{sub_label}]正面: {_polish_rule_desc(assertion)}",
                        kind="behavior", br_refs=[sub_label], cross_refs=cross_refs,
                    ))
'''
assert old_b in s
s = s.replace(old_b, new_b, 1)

# (c) br_embed for auto kind: RO id + non-overlapping clauses only
old_c = '''        elif bc["category"] == "br_embed":
            # v29 #23b: standalone BR embedded into same-entity Type1 proc
            host_to_id = bc.get("host_to_id")
            if host_to_id:
                host_procs = [p for p in procedures
                              if p["obligation_type"] == ObligationType.TRANSITION
                              and host_to_id in p.get("source_ids", [])
                              and p.get("risk_trait") != "audit_rejection"]
'''
new_c = '''        elif bc["category"] == "br_embed":
            # v29 #23b: standalone BR embedded into same-entity Type1 proc
            host_to_id = bc.get("host_to_id")
            if host_to_id:
                host_procs = [p for p in procedures
                              if p["obligation_type"] == ObligationType.TRANSITION
                              and host_to_id in p.get("source_ids", [])
                              and p.get("risk_trait") != "audit_rejection"]
            if host_procs and bc.get("kind") == "auto":
                # auto 类并入复述同一效果的转换案（T-088 连续输错密码锁定 =
                # BR-002）：RO id 入 source_ids/embedded_brs（覆盖/依赖可见），
                # 只追加宿主尚未陈述的分句（效果句已在宿主 Then，条件碎片
                # 「X之后/在…前」不成 Then）——不重复 Then，不改宿主 When。
                for proc in host_procs:
                    existing = [t.get("expectation", "") for t in proc.get("thens", [])]
                    existing += [(proc.get("when") or {}).get("action", ""),
                                 (proc.get("when") or {}).get("event", "")]
                    for cl in [c.strip() for c in re.split(r"[；;]", br_desc) if c.strip()]:
                        if _clause_overlaps(cl, existing) or _is_cond_fragment(cl):
                            continue
                        proc["thens"].append(_rule_then(br, cl, target=proc["entity"]))
                    if br_id not in proc.setdefault("embedded_brs", []):
                        proc["embedded_brs"].append(br_id)
                    if br.get("id") and br.get("id") not in proc["source_ids"]:
                        proc["source_ids"].append(br["id"])
                    total_embedded += 1
                continue
'''
assert old_c in s
s = s.replace(old_c, new_c, 1)

# helper _is_cond_fragment next to _clause_overlaps
old_d = '''def _clause_overlaps(text: str, others: list[str], min_len: int = 6) -> bool:
    return any(_lcs_len(text, o) >= min_len for o in others if o)
'''
new_d = '''def _clause_overlaps(text: str, others: list[str], min_len: int = 6) -> bool:
    return any(_lcs_len(text, o) >= min_len for o in others if o)


def _is_cond_fragment(clause: str) -> bool:
    """条件碎片分句（"载体登记成功之后"/"在到期前12小时"）：是效果句的
    时间/条件状语，不是可观测结果，不成 Then。"""
    c = (clause or "").strip()
    return (len(c) < 4 or c.endswith(("之后", "后", "以前", "之前", "时"))
            or re.match(r"^(?:在|如果|如|当|若)", c) is not None and "系统" not in c)
'''
assert old_d in s
s = s.replace(old_d, new_d, 1)

open(p, 'w', encoding='utf-8', newline='').write(s)
print("ok")
