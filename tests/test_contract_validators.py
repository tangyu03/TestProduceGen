#!/usr/bin/env python
"""J1-J13 机械契约的最小回归测试。"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from srs_pipeline.builders import op, precond, state_ref
from srs_pipeline.model import DomainModel, build_contract_feedback
from srs_pipeline.validate import Validator


def model(*, dims=None, entity_id="E-A"):
    m = DomainModel("test")
    m.set_prohibition_config(config={"action_verbs": [], "prohibit_keywords": []})
    m.add_role("r01", "执行人")
    m.add_entity(entity_id, "实体A", "测试实体",
                 state_dimensions=dims or [{
                     "dimension_name": "状态", "states": ["初始", "完成"],
                     "initial": "初始", "terminal": ["完成"]}])
    return m


def add_trans(m, tid, frm, to, action="动作", *, branch_values=None, note=None,
              dimension=None):
    m.add_trans(tid=tid, entity=m.entities[0]["id"],
                dimension=dimension or
                m.entities[0]["state_dimensions"][0]["dimension_name"],
                frm=frm, to=to, action=action, role="执行人", preconditions=[],
                expected_results=[f"{to}"], traits=[], direction="forward",
                priority="P1", source_ref="1.1", note=note,
                branch_values=branch_values)
    return m.transitions[-1]


def issues(m, method):
    v = Validator(m, {})
    getattr(v, method)()
    return v.report.issues


def test_j1_detects_missing_trans_for_landed_events():
    m = model()
    m.add_event("e01", "E-A", "状态", "动作", "执行人", "初始", "完成", "1.1")
    found = [i for i in issues(m, "j01_landed_apis")
             if i.check == "J1" and "add_trans 零调用" in i.message]
    assert found and found[0].severity == "error"


def test_j2_detects_invalid_state_ref_endpoint():
    m = model()
    t = add_trans(m, "t01", None, "初始")
    t["preconditions"] = [precond("错误端点", "state_ref",
                                  state_ref("E-A", "状态", "不存在"))]
    found = [i for i in issues(m, "j02_reference_resolution")
             if i.check == "J2" and "state_ref 三元组不可定位" in i.message]
    assert found and found[0].severity == "error"


def test_j3_allows_disjoint_parallel_birth_and_rejects_overlap():
    m = model()
    m.add_branch_dimension("项目类型", "E-A", ["A", "B"], "路径", "1.1", [
        {"value": "A", "target_transition": ""},
        {"value": "B", "target_transition": ""}])
    add_trans(m, "t01", None, "初始", branch_values=["A"])
    add_trans(m, "t02", None, "初始", action="平行出生", branch_values=["B"])
    assert not [i for i in issues(m, "j03_single_birth") if i.check == "J3"]
    add_trans(m, "t03", None, "完成", action="重叠出生", branch_values=["B"])
    found = [i for i in issues(m, "j03_single_birth")
             if i.check == "J3" and "t02 / t03" in i.message]
    assert found and found[0].severity == "error"


def test_j5_detects_unhooked_stateful_operation():
    m = model()
    m.entities[0]["operations"] = [
        op("上传", "crud", ["已上传"], "1.1", note={"role": "执行人"})]
    found = [i for i in issues(m, "j05_op_transition_hooks")
             if i.check == "J5" and "均为空" in i.message]
    assert found and found[0].severity == "warning"


def test_j7_detects_illegal_enum_value():
    m = model()
    t = add_trans(m, "t01", None, "初始")
    t["traits"].append("unsupported")
    found = [i for i in issues(m, "j07_schema_compliance")
             if i.check == "J7" and "unsupported" in i.message]
    assert found and found[0].severity == "error"


def test_j8_requires_record_gate_on_aggregate_row():
    m = model(dims=[{"dimension_name": "聚合状态",
                     "states": ["待处理", "处理中"], "initial": "待处理",
                     "terminal": []},
                    {"dimension_name": "记录状态",
                     "states": ["待处理", "处理中"], "initial": "待处理",
                     "terminal": []}])
    m.add_structural("E-A", "E-B", "composition", "1:N",
                     "business_ownership", "父子")
    m.add_entity("E-B", "实体B", "测试记录",
                 state_dimensions=[{"dimension_name": "记录状态",
                                    "states": ["待处理", "处理中"],
                                    "initial": "待处理"}])
    m.add_trans("ta", "E-A", "聚合状态", "待处理", "处理中", "动作", "执行人",
                [], ["处理中"], [], "forward", "P1", "1.1")
    m.add_trans("tr", "E-B", "记录状态", "待处理", "处理中", "动作", "执行人",
                [], ["处理中"], [], "forward", "P1", "1.1")
    aggregate, record = m.transitions
    aggregate["preconditions"] = [precond("待处理", "state_ref",
                                          state_ref("E-A", "聚合状态", "待处理"))]
    record["preconditions"] = [precond("待处理", "state_ref",
                                       state_ref("E-B", "记录状态", "待处理"))]
    found = [i for i in issues(m, "j08_pair_gate")
             if i.check == "J8" and "聚合行缺 E-B" in i.message]
    assert found and found[0].severity == "warning"


def test_j10_requires_multi_face_initial_declaration():
    m = model(dims=[{"dimension_name": "状态A", "states": ["A0", "A1"],
                     "initial": "A0", "terminal": []},
                    {"dimension_name": "状态B", "states": ["B0", "B1"],
                     "initial": "B0", "terminal": []}])
    add_trans(m, "t01", None, "A0", action="创建")
    add_trans(m, "t02", None, "B0", action="创建", dimension="状态B")
    found = [i for i in issues(m, "j10_multi_face_birth")
             if i.check == "J10" and "状态B初始为B0" in i.message]
    assert found and found[0].severity == "warning"


def test_j11_detects_duplicate_causal_pair():
    m = model()
    for _ in range(2):
        m.add_causal("E-A", "E-B", "变化", "触发", "desc")
    found = [i for i in issues(m, "j11_causal_uniqueness")
             if i.check == "J11" and "重复 add_causal" in i.message]
    assert found and found[0].severity == "warning"


def test_j12_requires_doc_identity_for_branch_reuse():
    m = model()
    add_trans(m, "t01", "初始", "完成", action="发送",
              branch_values=["A"], note={"comment": "分支A"})
    add_trans(m, "t02", "完成", "初始", action="发送",
              branch_values=["B"], note={"comment": "分支B"})
    found = [i for i in issues(m, "j12_document_identity")
             if i.check == "J12" and "doc_identity" in i.message]
    assert len(found) == 2 and found[0].severity == "warning"


def test_j13_requires_branch_values_after_parallel_birth():
    m = model()
    add_trans(m, "t01", None, "初始", branch_values=["A"])
    add_trans(m, "t02", None, "完成", action="平行出生", branch_values=["B"])
    add_trans(m, "t03", "初始", "完成", action="推进")
    found = [i for i in issues(m, "j13_branch_ownership")
             if i.check == "J13" and "未声明 branch_values" in i.message]
    assert found and found[0].severity == "warning"


def test_contract_feedback_emits_j_warning_shape():
    m = model()
    add_trans(m, "t01", None, "初始", branch_values=["A"])
    add_trans(m, "t02", None, "完成", action="平行出生", branch_values=["B"])
    add_trans(m, "t03", "初始", "完成", action="推进")
    report = Validator(m, {}).run_all()
    fb = build_contract_feedback(report)
    assert any(x["check"] == "J13" and x["labels"] == ["t03"] for x in fb)
    assert all(set(x) == {"check", "labels", "expected"} for x in fb)
