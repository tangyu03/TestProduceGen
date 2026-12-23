# -*- coding: utf-8 -*-
"""C36 出生锚候选（pr1_clarify.md A2 机械兜底）：台账快照≠因果出生。

2026-12-23 PROC-018 复盘：缴费通知单=已发送 首现于 报名审核 行，原 t58 把
首现行动作当生产者；真产者是下一行 编制缴纳测量审核费用通知（文件附件=
缴费通知书）。C36 复现「产物行对照」的可机检信号，只提醒不裁决。"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from srs_pipeline.validate import Validator  # noqa: E402
from srs_pipeline.model import DomainModel  # noqa: E402


def _model(producer_action, producer_note, *, with_artifact_row=True):
    m = DomainModel("test")
    m.set_prohibition_config(config={"action_verbs": [], "prohibit_keywords": []})
    m.add_role("r01", "项目管理员")
    m.add_entity("E-BMJL", "报名记录", "记录",
                 state_dimensions=[{"dimension_name": "报名记录状态",
                                    "states": ["报名待审核", "报名成功"],
                                    "initial": "报名待审核", "terminal": []}])
    m.add_entity("E-JFTZ", "缴费通知单", "单据",
                 state_dimensions=[{"dimension_name": "缴费通知单状态",
                                    "states": ["未发送", "已发送"],
                                    "initial": "未发送", "terminal": ["已发送"]}])
    rows = [{"row": 1, "actions": ["报名"],
             "values": {"E-BMJL.报名记录状态": ["报名待审核"], "E-JFTZ.缴费通知单状态": ["未发送"]}},
            {"row": 2, "actions": ["报名审核"],
             "values": {"E-BMJL.报名记录状态": ["报名成功"], "E-JFTZ.缴费通知单状态": ["已发送"]}}]
    if with_artifact_row:
        rows.append({"row": 3, "actions": ["编制缴纳测量审核费用通知"], "values": {}})
    m.add_flow_table("default", rows, "19.2")
    m.add_trans(tid="t01", entity="E-BMJL", dimension="报名记录状态", frm=None, to="报名待审核",
                action="报名", role="项目管理员", preconditions=[], expected_results=[],
                traits=[], direction="forward", priority="P0", source_ref="19.2")
    m.add_trans(tid="t02", entity="E-BMJL", dimension="报名记录状态", frm="报名待审核", to="报名成功",
                action="报名审核", role="项目管理员", preconditions=[], expected_results=[],
                traits=[], direction="forward", priority="P0", source_ref="19.2")
    m.add_trans(tid="t03", entity="E-JFTZ", dimension="缴费通知单状态", frm=None, to="未发送",
                action="报名", role="能力验证参加者", preconditions=[], expected_results=[],
                traits=[], direction="forward", priority="P0", source_ref="19.2")
    m.add_trans(tid="t58", entity="E-JFTZ", dimension="缴费通知单状态", frm="未发送", to="已发送",
                action=producer_action, role="项目管理员", preconditions=[], expected_results=[],
                traits=[], direction="forward", priority="P0", source_ref="19.2",
                note={"comment": producer_note})
    return m


def _c36(m):
    v = Validator(m, {})
    v.c36_birth_anchor_candidates()
    return [i for i in v.report.issues if i.check == "C36"]


def test_snapshot_misread_on_first_appearance_row_is_flagged():
    # 缴费通知单=已发送 首现于 报名审核 行，出生挂 报名审核（不点名该单据），
    # 而下一行 编制缴纳测量审核费用通知 点名该单据 → A2 候选，且候选行排前
    found = _c36(_model("报名审核", "源自 e58；序判③"))
    assert len(found) == 1
    msg = found[0].message
    assert "E-JFTZ.缴费通知单状态=已发送" in msg and "r2" in msg
    assert "编制缴纳测量审核费用通知" in msg.split("、")[0]


def test_true_producer_named_by_artifact_row_is_not_flagged():
    # 重锚后：出生挂 编制缴纳测量审核费用通知（点名该单据）→ 不报
    assert _c36(_model("编制缴纳测量审核费用通知", "源自 e58；序判③")) == []


def test_creation_birth_and_ruling_marker_are_not_flagged():
    # 首现行的承载动作无非创建转换（已发送 仅由他行动作产出）→ 不报；
    # 带 A2 裁决标记的转换 note → 视为已裁决，不报
    m = _model("报名审核", "A2：快照，真产者 tXX（2026-12-23 裁决）")
    assert _c36(m) == []
    m2 = _model("报名审核", "源自 e58；序判③", with_artifact_row=False)
    # 无产物行候选：首现行动作既不点名、也无他行点名 → 机械层无信号（A4 人工）
    assert _c36(m2) == []
