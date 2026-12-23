#!/usr/bin/env python
"""J1-J13 机械契约的最小回归测试。"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from srs_pipeline.builders import op, precond, state_ref
from srs_pipeline.model import DomainModel, build_contract_feedback
from srs_pipeline.validate import Report, Validator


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


# ---- J14-J22：prompt 自查条目机械化 ----

def _dims(*names):
    return [{"dimension_name": n, "states": ["初始", "完成"], "initial": "初始",
             "terminal": ["完成"]} for n in names]


def _trans(m, tid, frm, to, action, direction, comment=None, role="执行人"):
    """首实体首维度的转换；comment 注 direction 级次。"""
    e = m.entities[0]
    m.add_trans(tid=tid, entity=e["id"], dimension=e["state_dimensions"][0]["dimension_name"],
                frm=frm, to=to, action=action, role=role, preconditions=[],
                expected_results=[to], traits=[], direction=direction, priority="P1",
                source_ref="1.1", note={"comment": comment})
    return m.transitions[-1]


def test_j1_zero_call_exempted_by_register_entry():
    src = ("# ===== 裁决登记册 =====\n"
           "# [D18] 冲突：序11要求调用非零 vs 全文无明文禁止 | 裁决：add_invalid零调用豁免 | 引用：R13")
    v = Validator.__new__(Validator)
    v._src, v._reg_text = src, None
    assert v._exempted("add_invalid", "invalid")
    assert not v._exempted("add_causal", "因果")
    text, entries = Validator.parse_register(src)
    assert text.startswith("冲突：序11要求") and entries == [(18, 13, True)]
    _, entries = Validator.parse_register(
        "# [D18] 冲突：序11要求调用非零 vs 无禁止 | 裁决：add_invalid 零调用豁免 | 引用：§3 invalid")
    assert entries == [(18, None, True)]          # 步骤豁免：引用非 R 号，不校验范围


def test_j14_flags_missing_register_and_dangling_r():
    v = Validator.__new__(Validator)
    v.report = Report()
    v.m = model()
    v._src = ("def build() -> DomainModel:\n"
              "    return m\n"
              "# [D1] 冲突：甲 vs 乙 | 裁决：取甲 | 引用：R99\n"
              "# [D2] 冲突：丙 vs 丁 | 裁决：取丙\n")
    v.j14_register_trace()
    msgs = [i.message for i in v.report.issues]
    assert any("缺「裁决登记册」注释段位" in x for x in msgs)
    assert any("R99 不存在" in x for x in msgs)
    assert any("缺「引用：R条目号」" in x for x in msgs)

def test_j15_requires_self_report_marks():
    m = model(dims=_dims("状态", "维度B"))
    m.add_structural("E-A", "E-B", "composition", "1:N", "business_ownership", "父子",
                     note={"comment": "容器"})
    m.add_entity("E-B", "实体B", "记录", state_dimensions=_dims("记录状态"))
    add_trans(m, "t01", None, "初始", note={"comment": "源自 e01"})   # 缺级次
    m.add_br("b01", "validation", "gate", "必须由管理员审核", ["E-A"], "1.1",
             restrictive=True, note={"comment": "无原词"})
    # kind=show 保持 restrictive=False（非拦截性 kind），以触发 J15 反向抓「强制措辞但 restrictive 缺省」
    m.add_br("b02", "validation", "show", "名称不得超过20字", ["E-A"], "1.1")   # 缺 restrictive
    m.add_branch_dimension("类型", "E-A", ["甲", "乙"], "路径", "隐式列维度",
                           [{"value": "甲"}])
    found = [i for i in issues(m, "j15_self_report")]
    text = " ".join(i.message for i in found)
    assert "未注四元判定级次" in text and "未注 direction 命中级次" in text
    assert "未注命中的强制原词" in text and "restrictive 缺省 False" in text
    assert "evidence 未注三型序号" in text
    assert all(i.severity == "warning" for i in found)


def test_j16_inferred_needs_basis_and_states():
    m = model(dims=[{"dimension_name": "状态", "states": ["初始", "完成"],
                    "initial": "初始", "inferred": ["凭空"]}],)   # 无 note，值不在 states
    add_trans(m, "t01", None, "初始", note={"inferred": True})
    found = {i.message: i.severity for i in issues(m, "j16_inferred_pairing")}
    assert any("凭空" in k and v == "error" for k, v in found.items())
    assert any("inferred 非空但 note 无依据" in k for k in found)
    assert any("标 inferred 但 note 无依据" in k for k in found)


def test_j17_reports_duplicate_ids_and_entity_shape():
    m = model()
    m.add_event("e01", "E-A", "状态", "动作", "执行人", "初始", "完成", "1.1")
    m.add_event("e01", "E-A", "状态", "再动作", "执行人", "完成", "完成", "1.1")
    m.add_entity("EA", "实体B", "形态不合规", state_dimensions=_dims("状态"))
    add_trans(m, "t01", None, "初始")
    m.transitions[-1]["source_ref"] = "FR-001"
    found = [i for i in issues(m, "j17_identifier_shape")]
    text = " ".join(i.message for i in found)
    assert "event[e01]: 编号重复" in text
    assert "实体 ID 非 E-{2~6字母} 形态" in text and "疑自造编号体系" in text


def test_j18_flags_state_without_in_edge():
    m = model()
    add_trans(m, "t01", None, "初始")          # 完成 无入边
    assert any("状态[完成]非 initial 且无入边"
               for i in issues(m, "j18_no_in_edge"))


def test_j19_requires_producer_and_linkage_target():
    m = model()
    add_trans(m, "t01", None, "初始")
    m.add_xc("x01", "E-A", "t01", "完成", "E-B", "状态", "条件", "联动", "1.1",
             xc_source="联动")               # 缺 target，且 t01.to=初始≠source_state
    found = [i.message for i in issues(m, "j19_xc_contract")]
    assert any("联动 XC 缺 target_transition" in x for x in found)
    assert any("不是达 E-A 状态[完成] 的生产者转换" in x for x in found)


def test_j20_reconciles_declared_direction():
    m = model(dims=[{"dimension_name": "状态",
                     "states": ["初始", "进行中", "完成"], "initial": "初始"}])
    add_trans(m, "t01", None, "初始")
    _trans(m, "t02", "初始", "进行中", "回退提交", "forward")
    _trans(m, "t03", "完成", "进行中", "推进", "forward",   # 语义改判已留痕
           "序判③，语义forward（循环）")
    found = [i for i in issues(m, "j20_direction_reconcile")]
    assert [i.ref for i in found] == ["t02"]


def test_j21_reconciles_deterministic_tags():
    m = model(dims=_dims("状态", "维度B"))
    m.entities[0]["tags"] = ["approvable"]
    m.entities[0]["attributes"] = [{"name": "类型", "desc": "配置", "is_config": True}]
    _trans(m, "t01", None, "初始", "审批通过", "forward", role="甲")
    _trans(m, "t02", "初始", "完成", "复核", "forward", role="乙")
    found = [i.message for i in issues(m, "j21_tag_reconcile")]
    assert len(found) == 1
    assert "应补=['collaborative', 'configurable', 'multi-state']" in found[0]


def test_j22_flags_context_style_event_reference():
    m = model()
    m.add_event("e01", "E-B", "其他维度", "别的动作", "执行人", "初始", "完成", "1.1")
    add_trans(m, "t01", None, "初始", note={"comment": "源自e01语境"})
    found = [i for i in issues(m, "j22_event_reference")]
    assert len(found) == 1 and "不一致" in found[0].message
    m.add_event("e02", "E-A", "状态", "动作", "执行人", "初始", "初始", "1.1")
    m.transitions[0]["note"] = {"comment": "源自e02；门禁参照e01"}
    assert not issues(m, "j22_event_reference")


def test_register_source_resolved_from_build_frame():
    def build():
        # 本测试模块顶层已 import DomainModel，等价于数据模块的全局域形态
        # ===== 裁决登记册 =====
        # [D1] 冲突：全文无明文禁止转换 | 裁决：add_invalid 与 add_causal 零调用豁免 | 引用：R13
        m = DomainModel("test")
        m.set_prohibition_config(config={"action_verbs": [], "prohibit_keywords": []})
        m.add_role("r01", "执行人")
        m.add_entity("E-AAA", "实体", "测试", state_dimensions=_dims("状态"))
        m.add_event("e01", "E-AAA", "状态", "动作", "执行人", "初始", "完成", "1.1")
        _trans(m, "t01", None, "初始", "动作", "forward", "源自e01；⓪")
        _trans(m, "t02", "初始", "完成", "动作", "forward", "源自e01；③")
        return Validator(m, {}).run_all()      # 须在 build 帧内：J14 按调用栈取源码

    fb = build_contract_feedback(build())     # 登记册豁免的零调用不入回喂
    expected = [x["expected"] for x in fb]
    assert not any(x["check"] == "J14" for x in fb)
    assert not any("Step4 invalid: add_invalid 零调用且登记册无豁免" in x for x in expected)
    assert not any("add_causal 零调用且登记册无豁免" in x for x in expected)
    # 登记册未豁免 BR：三类均零的提醒仍回喂
    assert any("invalid/XC/BR 三类均零调用" in x for x in expected)


def test_j23_flags_declared_exempt_but_state_mention():
    """J23：声明「无对应转换」但 expected_results 提及≥3字状态值 → 矛盾警告。"""
    dims = [{"dimension_name": "项目状态", "states": ["待开始", "已结束"],
             "initial": "待开始", "terminal": ["已结束"]}]

    def mk_op(name, er, comment, **kw):
        return {"name": name, "category": "crud", "expected_results": er,
                "source_ref": "1.1", "note": {"role": "执行人", "comment": comment},
                **kw}

    # 命中：声明豁免 + er 提及已知状态值 + 无锚定路径
    m = model(dims=dims)
    m.entities[0]["operations"].append(
        mk_op("上传付款单", ["凭证保存，报名记录状态变为已结束"], "无对应转换：属性操作"))
    found = [i for i in issues(m, "j23_stage_hint_gap") if i.check == "J23"]
    assert len(found) == 1 and "已结束" in found[0].message

    # 不命中四种：无状态措辞 / 有 stage_hint / 有同动作转换 / 未声明豁免（J5 管）
    m2 = model(dims=dims)
    m2.entities[0]["operations"].append(
        mk_op("改备注", ["备注保存"], "无对应转换：属性操作"))
    assert not [i for i in issues(m2, "j23_stage_hint_gap") if i.check == "J23"]

    m3 = model(dims=dims)
    m3.entities[0]["operations"].append(mk_op(
        "上传付款单", ["凭证保存，状态变为已结束"], "无对应转换：属性操作",
        stage_hint={"anchor_state": {"entity": "E-A", "dimension": "项目状态",
                                     "state": "已结束"}}))
    assert not [i for i in issues(m3, "j23_stage_hint_gap") if i.check == "J23"]

    m4 = model(dims=dims)
    add_trans(m4, "t01", "待开始", "已结束", action="上传付款单")
    m4.entities[0]["operations"].append(
        mk_op("上传付款单", ["凭证保存，状态变为已结束"], "备注"))
    assert not [i for i in issues(m4, "j23_stage_hint_gap") if i.check == "J23"]


def test_j24_stage_hint_contract():
    """J24：stage_hint 声明契约——hint 写错即静默 no-op（案塌落创建锚的
    排序事故类别），形态/取值/可解析性违规必须 error。"""
    dims = [{"dimension_name": "项目状态", "states": ["待开始", "已结束"],
             "initial": "待开始", "terminal": ["已结束"]}]

    def mk(hint):
        m = model(dims=dims)
        m.entities[0]["operations"].append(
            {"name": "上传付款单", "category": "crud",
             "expected_results": ["凭证保存"], "source_ref": "1.1",
             "note": {"role": "执行人"}, "stage_hint": hint})
        return [i for i in issues(m, "j24_stage_hint_contract") if i.check == "J24"]

    # 合法：双键并存（S1 取 max 语义）+ 跨实体 anchor_state
    m = model(dims=dims)
    m.add_entity("E-B", "实体B", "记录", state_dimensions=[{
        "dimension_name": "记录状态", "states": ["待处理", "已归档"],
        "initial": "待处理", "terminal": ["已归档"]}])
    m.entities[0]["operations"].append({
        "name": "上传付款单", "category": "crud", "expected_results": ["凭证保存"],
        "source_ref": "1.1", "note": {"role": "执行人"},
        "stage_hint": {"anchor_state": {"entity": "E-B", "dimension": "记录状态",
                                        "state": "已归档"},
                       "min_phase": 6}})
    assert not [i for i in issues(m, "j24_stage_hint_contract") if i.check == "J24"]
    # entity 缺省归属宿主实体 + state 命中 → 放行
    assert not mk({"anchor_state": {"dimension": "项目状态", "state": "已结束"}})

    assert any("未知键" in i.message for i in mk({"min_phaze": 3}))
    assert any("min_phase" in i.message for i in mk({"min_phase": -1}))
    assert any("min_phase" in i.message for i in mk({"min_phase": True}))
    assert any("min_phase" in i.message for i in mk({"min_phase": "3"}))
    assert any("缺 state" in i.message
               for i in mk({"anchor_state": {"entity": "E-A"}}))
    assert any("未建模" in i.message
               for i in mk({"anchor_state": {"entity": "E-Z", "state": "已结束"}}))
    assert any("不在实体" in i.message
               for i in mk({"anchor_state": {"state": "不存在"}}))
    assert any("不属于实体" in i.message
               for i in mk({"anchor_state": {"dimension": "其他维度",
                                             "state": "已结束"}}))
    assert any("不在 E-A.项目状态" in i.message
               for i in mk({"anchor_state": {"dimension": "项目状态",
                                             "state": "凭空状态"}}))
