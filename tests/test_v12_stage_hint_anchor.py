# -*- coding: utf-8 -*-
"""V12 stage_hint 锚对账 oracle 合成模型单测。

三个 fail 维度（under_anchor / state_mismatch / given_not_fired）+ over_pin
观察 + 各豁免路径。数据形态与 pt15_output.json / pt15_coverage_obligations.json
一致（engine_state.phase_table.state_to_phase 封装、_model Gate 注入）。
"""
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from verify.checks.v12_stage_hint_anchor import check  # noqa: E402


def _model(anchor_state=None):
    """合成模型：EO-A 绑定 T-1（from=S2→to=S3）与出生边 T-2；EO-B 无绑定。"""
    if anchor_state is None:
        anchor_state = {"entity": "E-1", "dimension": "状态A", "state": "S2"}
    return {
        "entity_obligations": [
            {"id": "EO-A",
             "stage_hint": {"anchor_state": anchor_state, "min_phase": 2},
             "linked_transitions": ["T-1", "T-2"]},
            {"id": "EO-B",
             "stage_hint": {"anchor_state": {"entity": "E-1", "dimension": "状态A",
                                             "state": "S1"}}},
        ],
        "transition_obligations": [
            {"id": "T-1", "entity": "E-1", "dimension": "状态A",
             "from": "S2", "to": "S3"},
            {"id": "T-2", "entity": "E-1", "dimension": "状态A",
             "from": None, "to": "S1"},          # 出生边：不参与两维对账
        ],
    }


def _output(phase, given_state, eo="EO-A", basis=None, model=None):
    return {
        "procedures": [{
            "temp_id": "PROC-001",
            "source_ids": [eo],
            "givens": [{"state": given_state, "target": "E-1.状态A"}],
            "_S2_fields": {"phase": phase,
                           "phase_basis": basis or f"stage_hint.{eo}.P{phase}"},
        }],
        "engine_state": {
            "phase_table": {"state_to_phase": {"状态A": {"S1": 1, "S2": 2, "S3": 3}}},
            "dep_state_phase_map": {},
            "primary_entity": "E-1",
        },
        "_model": model or _model(),
    }


def _fails(res):
    return [e for e in res.evidence if isinstance(e, dict) and "verdict" in e
            or (isinstance(e, dict) and e.get("check"))]


def test_v12_pass_co_located():
    """EO-A ph3 == T-1.to(S3) 引擎表相位，Given=S2=anchor → 全维通过。"""
    res = check(_output(3, "S2"), {})
    assert res.result == "pass", res.evidence
    assert res.fail_count == 0


def test_v12_under_anchor():
    """ph2 < expected 3 → under_anchor fail（编制结果报告 P5→P3 事故类别）。"""
    res = check(_output(2, "S2"), {})
    assert res.result == "fail"
    assert res.fail_count == 1
    assert res.evidence[0]["verdict"].startswith("under_anchor")


def test_v12_over_pin_observation():
    """ph4 > expected 3 → 只记 evidence 观察，不计 fail（合法入口锚并存）。"""
    res = check(_output(4, "S2"), {})
    assert res.result == "pass" and res.fail_count == 0
    assert len(res.evidence) == 1
    assert res.evidence[0]["verdict"].startswith("over_pin_observation")


def test_v12_state_mismatch():
    """anchor 指向 S1 但绑定转换 from=S2 → state_mismatch fail。

    J24 射程外的语义错：三元组可解析、相位也碰巧合理，唯身份对账能抓。"""
    m = _model(anchor_state={"entity": "E-1", "dimension": "状态A", "state": "S1"})
    res = check(_output(3, "S1", model=m), {})
    assert res.result == "fail"
    assert res.fail_count == 1
    assert res.evidence[0]["check"] == "state_mismatch"
    assert res.evidence[0]["linked_from"][0]["from"] == "S2"


def test_v12_given_not_fired():
    """anchor=S2 但 Given 残留出生态 S1（D9 替换未触发）→ given_not_fired fail。"""
    res = check(_output(3, "S1"), {})
    assert res.result == "fail"
    assert res.fail_count == 1
    assert res.evidence[0]["check"] == "given_not_fired"
    assert res.evidence[0]["given_states"] == ["S1"]      # 残留出生态，anchor=S2 缺席


def test_v12_birth_only_linkage_exempts_state_identity():
    """绑定仅出生边（from=None）→ 状态身份无对账目标豁免；相位维度同样跳过。

    EO-B：无 linked → phase 维度无 exps；此处给 EO-B 立案（given=S1=anchor）。"""
    m = _model()
    m["entity_obligations"][0]["linked_transitions"] = ["T-2"]   # 仅出生边
    res = check(_output(1, "S1", eo="EO-B", model=m), {})
    assert res.result == "pass", res.evidence
    assert res.fail_count == 0


def test_v12_exemptions():
    """data_section_defer 基础、T 寄生案、创建锚基础均不在射程。"""
    out = _output(3, "S2", basis="data_section_defer: 部门 unanchored")
    assert check(out, {}).result == "pass"

    out = _output(3, "S2")
    out["procedures"][0]["source_ids"] = ["EO-A", "T-1"]          # 寄生案
    assert check(out, {}).result == "pass"

    out = _output(3, "S2", basis="phase_table.状态A.S2")          # 创建锚语义族
    assert check(out, {}).result == "pass"


def test_v12_no_linked_transitions_skips():
    """模型整体无 linked_transitions → skip。"""
    m = _model()
    for e in m["entity_obligations"]:
        e.pop("linked_transitions", None)
    res = check(_output(3, "S2", model=m), {})
    assert res.result == "skipped"
