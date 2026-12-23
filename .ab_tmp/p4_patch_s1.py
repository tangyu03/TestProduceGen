# -*- coding: utf-8 -*-
"""Phase 4: wire deterministic ∪ grounded-LLM field Thens into S1 Type9."""
p = 'nodes/s1_generation.py'
s = open(p, encoding='utf-8').read()

pairs = [
# imports
('''from context.sysfields import sys_maintained_pairs
''',
'''from context.sysfields import sys_maintained_pairs
from context.field_grounding import derive_field_thens, field_verdict, norm as _fg_norm, strip_wrapper
'''),
# docstring + setup
('''    BDD structure:
        Given: 实体处于可编辑状态（如"实验室信息录入页面"）
        When:  提交含违规值的表单
        Then:  [多个字段校验失败的可观察结果]
    """
    phase_table = state["phase_table"]
    topo = state["topology_levels"]
    dep_map = state["dep_state_phase_map"]
    primary = state["primary_entity"]
    ves = state.get("virtual_entities", {})
    constraint_steps = indices.get("constraint_steps", {})
''',
'''    BDD structure:
        Given: 实体处于可编辑状态（如"实验室信息录入页面"）
        When:  提交含违规值的表单
        Then:  [多个字段校验失败的可观察结果]

    Then 来源（2026-12-18 A/B 裁决，单源 context/field_grounding.py）：
      正源 = 属性描述子句的确定性派生（derive_field_thens）；
      补充 = LLM 条目（nodes/field_validation.py）中通过蕴含裁决（field_verdict）
      的条目，且只在其约束类型尚未被派生覆盖时加入——LLM 只能补充措辞，不能
      发明约束。被裁决拒绝的 LLM 条目记入 refused_obligations（kind=
      field_ungrounded）留痕；一个实体若无任何接地断言则不建 Type9 案并告警。
    """
    phase_table = state["phase_table"]
    topo = state["topology_levels"]
    dep_map = state["dep_state_phase_map"]
    primary = state["primary_entity"]
    ves = state.get("virtual_entities", {})
    constraint_steps = indices.get("constraint_steps", {})
'''),
('''    cm = state.get("coverage_model", {})
    sys_pairs = sys_maintained_pairs(cm.get("_context", {}).get("entity_details", []))

    for entity_id, field_thens in constraint_steps.items():
        if not field_thens:
            continue
''',
'''    cm = state.get("coverage_model", {})
    entity_details = cm.get("_context", {}).get("entity_details", [])
    sys_pairs = sys_maintained_pairs(entity_details)
    attr_desc_by_ent: dict[str, dict[str, str]] = {}
    for ed in entity_details:
        if isinstance(ed, dict) and ed.get("id"):
            attr_desc_by_ent[ed["id"]] = {
                a.get("name", ""): a.get("desc") or ""
                for a in ed.get("attributes") or [] if isinstance(a, dict)}

    # 实体 → 全部候选条目：确定性派生（正源）在前，LLM 条目（待裁决，带 _llm 标记）在后
    candidates: dict[str, list[dict]] = {}
    for entity_id, descs in attr_desc_by_ent.items():
        derived = []
        for attr, desc in descs.items():
            for core in derive_field_thens(attr, desc):
                derived.append({"target": f"{entity_id}.{attr}",
                                "expectation": f"校验失败，提示'{core}'",
                                "kind": "behavior", "br_refs": [], "cross_refs": []})
        candidates[entity_id] = derived
    for entity_id, llm_thens in constraint_steps.items():
        candidates.setdefault(entity_id, []).extend(
            {**t, "_llm": True} for t in llm_thens if isinstance(t, dict))

    for entity_id, field_thens in candidates.items():
        if not field_thens:
            continue
        descs = attr_desc_by_ent.get(entity_id, {})
'''),
# merge after sys-field filter
('''        if not filtered_thens:
            continue  # All fields were system-maintained, skip this entity
        field_thens = filtered_thens
''',
'''        if not filtered_thens:
            continue  # All fields were system-maintained, skip this entity
        # LLM 条目蕴含裁决；与派生结果按 (属性, 约束类型) 及归一化包含关系合并
        merged: list[dict] = []
        derived_rules: set[tuple[str, str]] = set()
        cores: dict[tuple[str, str], str] = {}
        n_derived = n_llm = n_added = n_subsumed = n_rejected = 0
        for t in filtered_thens:
            attr_part = t.get("target", "").rpartition(".")[2]
            core = strip_wrapper(t.get("expectation", ""))
            grounded, rule = field_verdict(core, descs.get(attr_part, ""))
            cn = _fg_norm(core)
            if t.get("_llm"):
                n_llm += 1
                if not grounded:
                    n_rejected += 1
                    reason = f"字段校验断言「{core}」未被属性描述蕴含（{rule}）"
                    state.setdefault("warnings", []).append(
                        f"Type9 {entity_id}.{attr_part}: {reason}，已剔除")
                    state.setdefault("refused_obligations", []).append(
                        {"id": f"FIELD-VAL-{entity_id}.{attr_part}", "kind": "field_ungrounded",
                         "reason": f"{reason}；desc：{descs.get(attr_part, '')}",
                         "fix": "补写属性描述中的该约束，或删除此断言"})
                    continue
                if ((attr_part, rule) in derived_rules
                        or any(k[0] == attr_part and (cn in c or c in cn) for k, c in cores.items())):
                    n_subsumed += 1
                    continue
                n_added += 1
            else:
                n_derived += 1
                derived_rules.add((attr_part, rule))
            cores[(attr_part, cn)] = cn
            merged.append({k: v for k, v in t.items() if k != "_llm"})
        field_thens = merged
        if n_llm:
            state.setdefault("warnings", []).append(
                f"Type9 {entity_id}: 字段校验 确定性派生 {n_derived} 条；LLM 条目 {n_llm} 条中"
                f"补充 {n_added}、已被派生覆盖 {n_subsumed}、蕴含拒绝 {n_rejected}")
        if not field_thens:
            state.setdefault("warnings", []).append(
                f"Type9 {entity_id}: 属性描述无任何可接地的校验约束，不建字段校验案")
            continue
'''),
]
for old, new in pairs:
    assert s.count(old) == 1, (old[:70], s.count(old))
    s = s.replace(old, new, 1)
open(p, 'w', encoding='utf-8', newline='').write(s)
print("ok")
