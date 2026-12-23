# -*- coding: utf-8 -*-
"""C32 维度出生行序：流程表首行是快照不是出生（2026-12-14 裁决），不得误报；
记录创建前的跨实体行取值是聚合级台账快照（2026-12-22 裁决），同样不报。"""
import sys
import os
from types import SimpleNamespace

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from srs_pipeline.signals import audit_dimension_birth  # noqa: E402


def _model():
    return SimpleNamespace(
        entities=[{"id": "E-XM", "state_dimensions": [
            {"dimension_name": "项目状态", "states": ["待开始", "报名中"]}]}],
        transitions=[
            {"entity": "E-XM", "dimension": "项目状态", "action": "新建项目", "from": "", "id": "T-003"},
            {"entity": "E-XM", "dimension": "项目状态", "action": "设计方案编制", "from": "", "id": "T-010"},
            {"entity": "E-XM", "dimension": "项目状态", "action": "受理用户测量审核报名", "from": "报名中", "id": "T-020"},
        ])


def _table(rows):
    head = "<tr><td>阶段</td><td>动作</td><td>项目状态</td></tr>"
    body = "".join("<tr>" + "".join(f"<td>{c}</td>" for c in r) + "</tr>" for r in rows)
    return "## 19.3 测量审核流程\n<table>" + head + body + "</table>\n"


def test_first_row_snapshot_is_not_birth():
    # 列首现于首行（受理报名，值 报名中），创建动作 设计方案编制 在第 2 行 → 快照，不报
    doc = _table([["准备", "受理用户测量审核报名", "报名中"], ["设计", "设计方案编制", "待开始"]])
    assert audit_dimension_birth(_model(), doc) == []


def test_mid_table_first_seen_before_creation_is_reported():
    # 列首现于第 2 行的非创建动作（受理报名，归属本实体 E-XM），创建动作在第 3 行
    # → 本实体生命周期行早于创建动作，出生点后移，应报（实体创建行豁免只覆盖跨实体行）
    doc = _table([["准备", "任务通知书编制", ""], ["准备", "受理用户测量审核报名", "报名中"],
                  ["设计", "设计方案编制", "待开始"]])
    issues = audit_dimension_birth(_model(), doc)
    assert len(issues) == 1 and "受理用户测量审核报名" in issues[0] and "19.3" in issues[0]


def _record_model():
    # 记录级实体：通知状态由受理报名创建、报名记录状态由报名创建、费用状态由缴费通知单开具推进；
    # 项目实体（E-XM）的 计划发布 是作用于项目的跨实体动作
    return SimpleNamespace(
        entities=[{"id": "E-BMJL", "state_dimensions": [
            {"dimension_name": "通知状态", "states": ["未发送", "待确认"]},
            {"dimension_name": "报名记录状态", "states": ["报名待审核", "报名成功"]},
            {"dimension_name": "费用状态", "states": ["未缴费", "已缴费"]}]},
            {"id": "E-XM", "state_dimensions": [
                {"dimension_name": "项目状态", "states": ["待开始", "报名中"]}]}],
        transitions=[
            {"entity": "E-BMJL", "dimension": "通知状态", "action": "受理用户测量审核报名", "from": "", "id": "T-036"},
            {"entity": "E-BMJL", "dimension": "报名记录状态", "action": "报名", "from": "", "id": "T-022"},
            {"entity": "E-BMJL", "dimension": "费用状态", "action": "缴费通知单开具", "from": "已缴费", "id": "T-027"},
            {"entity": "E-XM", "dimension": "项目状态", "action": "能力验证计划发布", "from": "待开始", "id": "T-002"},
        ])


def _record_table(rows):
    head = "<tr><td>阶段</td><td>动作</td><td>预通知状态</td></tr>"
    body = "".join("<tr>" + "".join(f"<td>{c}</td>" for c in r) + "</tr>" for r in rows)
    return "## 19.1 能力验证流程\n<table>" + head + body + "</table>\n"


def test_first_seen_before_entity_creation_row_is_snapshot():
    # 19.1 形态：预通知状态列首现于 计划发布 行（第 2 行，记录尚未创建），实体创建动作 报名
    # 在后一行 → 跨实体的聚合级台账快照，不报（2026-12-22 裁决：通知状态归报名记录级，
    # 台账快照≠因果出生）
    doc = _record_table([["准备", "设计方案编制", ""], ["准备", "能力验证计划发布", "未发送"],
                         ["准备", "报名", "未发送"], ["实施", "能力验证预通知", "待确认"]])
    assert audit_dimension_birth(_record_model(), doc) == []


def test_first_seen_after_entity_creation_before_dimension_creation_is_reported():
    # 实体已由 报名（第 1 行）创建，但本维度创建动作 受理报名 在第 3 行，列首现于第 2 行的
    # 非创建动作 → 仍是出生点后移，应报（实体创建行豁免只覆盖记录创建前的快照）
    doc = _record_table([["准备", "报名", ""], ["准备", "发票开具", "未发送"],
                         ["准备", "受理用户测量审核报名", ""]])
    issues = audit_dimension_birth(_record_model(), doc)
    assert len(issues) == 1 and "发票开具" in issues[0] and "受理用户测量审核报名" in issues[0]


def test_first_seen_by_same_entity_action_before_creation_is_reported():
    # 列首现行早于实体创建行，但首现行动作归属本实体（缴费通知单开具作用于报名记录）
    # → 是记录自身生命周期行，不是聚合级快照；首现早于维度创建动作 仍应报
    doc = _record_table([["准备", "能力验证计划发布", ""], ["准备", "缴费通知单开具", "未发送"],
                         ["准备", "报名", "未发送"], ["准备", "受理用户测量审核报名", ""]])
    issues = audit_dimension_birth(_record_model(), doc)
    assert len(issues) == 1 and "缴费通知单开具" in issues[0] and "受理用户测量审核报名" in issues[0]
