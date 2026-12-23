# -*- coding: utf-8 -*-
"""V13 Then 接地 oracle 合成模型单测。

分流：state 短语 / 负面效果模板 / 确认模板 / 出生分支 / 门禁断言 / 字段校验约束
蕴含 / 文本接地 / pending 豁免。数据形态与 *_output.json + *_coverage_obligations.json
一致（_model 由 Gate 注入）。
"""
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from verify.checks.v13_then_grounding import check  # noqa: E402


def _model():
    return {
        "transition_obligations": [
            {"id": "T-1", "entity": "E-1", "dimension": "状态A", "from": "S1", "to": "S2",
             "action": "提交申请", "expected_results": ["申请进入审核"]},
        ],
        "entity_obligations": [
            {"id": "EO-1", "operation_name": "新增申请", "description": "进入申请页面",
             "expected_results": ["进入申请页面，可录入内容"]},
        ],
        "constraint_obligations": [
            {"id": "RO-BR-1", "constraint_id": "BR-1", "description": "删除前弹出确认提示，选择取消则不删除",
             "reason": ""},
            {"id": "RO-BR-2", "constraint_id": "BR-2", "description": "名称不能超过20字符", "reason": ""},
            {"id": "RO-IT-1", "constraint_id": "IT-1", "description": "对已归档载体无法回收", "reason": "",
             "from": "S2", "to": "S1"},
        ],
        "cross_entity_obligations": [
            {"id": "XC-1", "enabler_entity": "E-1", "enabler_dimension": "状态A",
             "enabler_state": "S2", "dependent_condition": "已归档", "trigger": "申请审核通过后载体可归档"},
        ],
        "_context": {
            "state_info": {"E-1": {"entity_name": "申请", "dimensions": [
                {"dimension_name": "状态A", "states": ["S1", "S2", "S3"]},
                {"dimension_name": "级别", "states": ["A", "B"]}]}},
            "branch_dimensions": [{"entity": "E-1", "dimension": "级别", "values": ["A", "B"]}],
            "entity_details": [{"id": "E-1", "name": "申请", "attributes": [
                {"name": "申请事由", "desc": "字符；必填项；30个字符"},
                {"name": "备注", "desc": "字符；可选项"},
                {"name": "级别", "desc": "字符；必填项；只可选:A级、B级"},
                {"name": "电话", "desc": "数字；可选项"},
                {"name": "项目名称", "desc": "项目名称"},
            ]}],
        },
    }


def _proc(thens, source_ids=("EO-1",), **kw):
    p = {"temp_id": "PROC-1", "source_ids": list(source_ids), "thens": thens,
         "givens": [], "when": {"target": "申请", "event": "新增申请", "action": "新增申请"}}
    p.update(kw)
    return {"procedures": [p], "_model": _model()}


def _then(exp, target="申请.状态A", kind="state", **kw):
    d = {"target": target, "expectation": exp, "kind": kind, "br_refs": [], "cross_refs": []}
    d.update(kw)
    return d


def _fails(res):
    return [e for e in res.evidence if isinstance(e, dict) and "verdict" in e]


# ---- A. state 短语
def test_state_phrases_grounded():
    out = _proc([_then("状态转换为S2"), _then("状态流转：S1→S2"), _then("状态仍为S3")],
                source_ids=("T-1", "RO-IT-1"))
    res = check(out, {})
    assert res.result == "pass", res.evidence


def test_state_phrase_ungrounded():
    out = _proc([_then("状态流转：S1→S3")], source_ids=("T-1",))       # 非已建模转换
    res = check(out, {})
    assert res.result == "fail" and _fails(res)[0]["check"] == "state_flow_ungrounded"
    out = _proc([_then("状态转换为S9")], source_ids=("T-1",))         # 状态不在状态集
    assert _fails(check(out, {}))[0]["check"] == "state_ungrounded"


# ---- B. 负面效果模板
def test_negative_template_needs_rule_ref():
    t = [_then("申请未被创建，表单数据未保存", target="申请", kind="state")]
    assert _fails(check(_proc(t, source_ids=("RO-BR-2", "EO-1")), {})) == []
    res = check(_proc(t, source_ids=("EO-1",)), {})
    assert _fails(res)[0]["check"] == "neg_template_no_rule"


# ---- C. 确认模板
def test_confirm_template_grounded_in_rule_text():
    t = [_then("选择取消：不执行删除，申请保持当前状态", target="申请", kind="state"),
         _then("系统弹出确认提示", target="申请", kind="prompt")]
    assert check(_proc(t, source_ids=("RO-BR-1", "EO-1")), {}).result == "pass"
    res = check(_proc(t, source_ids=("RO-BR-2", "EO-1")), {})      # BR-2 无 取消/确认
    assert _fails(res)[0]["check"] == "confirm_ungrounded"


# ---- D. 出生分支
def test_birth_branch_value_in_domain():
    t = [_then("创建后级别为A", target="申请.级别", kind="state")]
    assert check(_proc(t, source_ids=("EO-1",)), {}).result == "pass"
    res = check(_proc([_then("创建后级别为Z", target="申请.级别", kind="state")],
                      source_ids=("EO-1",)), {})
    assert _fails(res)[0]["check"] == "birth_value_ungrounded"


# ---- E. 门禁断言
def test_gate_assertion_against_xc():
    t = [_then("[XC-1] 门禁校验：状态A=S2 为 归档 执行前置", target="申请.状态A", kind="behavior",
               br_refs=["XC-1"])]
    assert check(_proc(t, source_ids=("EO-1",)), {}).result == "pass"
    t = [_then("[XC-1] 门禁校验：状态A=S1 为 归档 执行前置", target="申请.状态A", kind="behavior",
               br_refs=["XC-1"])]
    assert _fails(check(_proc(t, source_ids=("EO-1",)), {}))[0]["check"] == "gate_ungrounded"


# ---- F. 字段校验约束蕴含
def _field(thens):
    return _proc(thens, source_ids=("FIELD-VAL-E-1",))


def test_field_validation_entailment():
    ok = [_then("校验失败，提示'申请事由长度不能超过30字符'", target="申请.申请事由", kind="behavior"),
          _then("校验失败，提示'申请事由必填，不能为空'", target="申请.申请事由", kind="behavior"),
          _then("校验失败，提示'级别选择错误，请选择A级、B级'", target="申请.级别", kind="behavior"),
          _then("校验失败，提示'电话格式错误，应为数字'", target="申请.电话", kind="behavior")]
    res = check(_field(ok), {})
    assert res.result == "pass", res.evidence


def test_field_validation_hallucination_rejected():
    bad = [_then("校验失败，提示'备注长度不能超过200字符'", target="申请.备注", kind="behavior"),
           _then("校验失败，提示'备注必填，不能为空'", target="申请.备注", kind="behavior"),
           _then("校验失败，提示'项目名称不能为空'", target="申请.项目名称", kind="behavior"),
           _then("校验失败，提示'申请事由长度不能超过20字符'", target="申请.申请事由", kind="behavior")]
    res = check(_field(bad), {})
    rules = [e["rule"] for e in _fails(res)]
    assert rules == ["length_unsupported", "required_unsupported", "no_constraint_cue",
                     "length_unsupported"], rules


# ---- G. 文本接地 + 标签 + 豁免
def test_text_grounding_label_and_pending():
    t = [_then("[BR-2] 名称不能超过20字符", target="申请", kind="behavior", br_refs=["BR-2"]),
         _then("进入申请页面，可录入内容", target="申请", kind="behavior"),
         _then("设计方案编制成功（可观测结果待补充：SRS 仅列出操作，未声明预期结果）",
               target="申请", kind="behavior", pending_observable=True)]
    assert check(_proc(t, source_ids=("RO-BR-2", "EO-1")), {}).result == "pass"
    res = check(_proc([_then("系统应在 10 秒内完成审批并短信通知申请人", target="申请", kind="behavior")],
                      source_ids=("EO-1",)), {})
    assert _fails(res)[0]["check"] == "text_ungrounded"
