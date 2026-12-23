"""V06 超时机制声明(模型推导版)：时间触发型义务的用例必须声明 time_control。

第一性原理："哪些用例需要 time_control"从模型推导(单一真相源),而非
case_spec.time_control.events_requiring 关键词(那会误伤"设置超时"配置操作、
"待办任务说明"等仅提及"超时"字样的非时间触发用例)。判据与 S1 生成器共用
context/time_control.py(同 entity_operators.py/co_derivation.py 的共享派生
规则——生成器与闸门不能漂移)：
  - transition_obligations 中 risk_traits 含 time_sensitive 的 TO
  - constraint_obligations 中 category==timing(或 desc 含超时/时限)的 BR

这些义务被引用(source_ids)的用例必须声明 time_control.mechanism ∈
allowed_mechanisms(测试策略,来自 case_spec.time_control)或 status=="planned"。

S1 生成器已从时效语义填充 time_control(见 _derive_time_mechanism)；dedup
合并并集 source_ids 时,即使存活的兄弟用例本身非时效,只要并集引用时效义务,
也必须保留该声明。
"""
from .base import CheckResult, get_procedures
from context.time_control import needs_time_control_ids

CHECK_ID = "V06"


def check(output: dict, spec: dict) -> CheckResult:
    res = CheckResult(check_id=CHECK_ID, severity="warning", suspected_stage="S1",
                      suspected_files=["nodes/s1_generation.py"])
    model = output.get("_model")
    if not model:
        res.skip("no coverage model passed (--model); skipping model-derived V06")
        return res

    allowed = set((spec or {}).get("time_control", {}).get("allowed_mechanisms", []))
    needs = needs_time_control_ids(model)
    if not needs:
        res.skip("model has no time-sensitive obligations")
        return res

    # link-only 嵌入（auto 规则挂复述同一效果的 Type1 宿主，只做 RO 关联）
    # 是覆盖链接，不是宿主的时效义务：embedded_brs 里的 BR 对应的 RO 不计
    _cid_to_ro = {r.get("constraint_id"): r.get("id") for r in model.get("constraint_obligations", []) or []
                  if r.get("constraint_id")}
    missing = 0
    for p in get_procedures(output):
        srcs = set(p.get("source_ids", []) or [])
        _linked = {_cid_to_ro[c] for c in p.get("embedded_brs", []) or [] if c in _cid_to_ro}
        if not ((srcs & needs) - _linked):
            continue
        decl = p.get("time_control") or {}
        ok = decl.get("mechanism") in allowed or decl.get("status") == "planned"
        if not ok:
            missing += 1
            res.fail({"temp_id": p.get("temp_id"),
                      "source_ids": sorted(srcs & needs)[:5],
                      "declared": decl or None,
                      "allowed": sorted(allowed)})

    res.note = f"time obligations={len(needs)}, missing time_control={missing}"
    return res
