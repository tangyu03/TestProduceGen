"""领域前置派生 — CRUD/查看义务的"对象实例须已存在"先决 (Tier 2).

单一事实源: 从 S0 派生的 topology_levels + leaf_entity_ids 判别业务生命周期对象
与基础数据, 从 P2 数据层的创建转换 (from=None) 派生对象存在性锚定。被 S1
(Given 生成 + 相位底) 与 S3 (Guard 7 依赖绑定) 消费, 不硬编码任何领域名词。

不变量 (2026-12-18 修订): 存在锚定的判据是「实体有创建转换 (from=None,
自身或 composition 父)」, 不再按 topology_level 判别——PT017 的 用户/导入任务/
导出任务/扫描任务 与 pt15 的 标准库/实验室/评价 都是 topology 0 却有创建
转换 (T-100 用户创建→正常 等), 其非创建操作 (编辑用户/登录/修改标准库) 同样
以实例已存在为前提, 此前被判为"管理类"只给「操作入口可用」哨兵 (渲染层丢弃
→ 用例无 Given)。无创建转换的实体 (部门/角色/日志 等纯基础数据) 仍返回 None,
S1 以 "{实体}已存在" 复述作存在前置。S0 隔离叶子 (如 日志) 显式排除。

语义 (与 DECISIONS ⑭/⑱ 一致):
  - 对实体 E 的非创建操作 (查看/修改/删除), 仅在 E 的实例已存在时语义有效。
  - "已存在" = E 的创建转换已触发 = E 处于创建转换的 to_state。
  - E-ATT (附件) 无自身创建转换 → 用 composition 父实体 (E-PROJ) 的创建转换。
"""
from __future__ import annotations

from context.constraint_fields import get_state_phase


def leaf_entity_ids(state: dict) -> set[str]:
    """S0 权威产出的隔离叶子实体 (系统配置尾部, 如 日志).

    无状态机 + 无转换 + 完全不出现在结构关系图里。S0 已把它们的
    topology_level 提到独立高层级 (leaf_level) 供排序, 此集合是其身份标签。
    """
    leaves = state.get("leaf_entity_ids", set())
    return set(leaves) if leaves else set()


def lifecycle_entity_ids(state: dict) -> set[str]:
    """业务生命周期对象 = topology_level > 0 且非隔离叶子的实体.

    数据驱动, 非名字硬编码。S0 已把 {E-PLAN:1, E-PROJ:1, E-ATT:2, E-SCORE:1}
    标为 >0; 隔离叶子 (如 日志) 虽被提到 leaf_level (>0), 但显式排除 → 仍是
    管理类, 不做领域前置。

    注意 (2026-12-18): 存在锚定 (object_existence) 已改按「有创建转换」判别,
    不再查本谓词——topology 0 但有创建转换的实体 (用户/导入任务/标准库) 也
    派生存在锚。本谓词仅供 tier2_verify 等按 S0 分层统计使用。
    """
    topo = state.get("topology_levels") or {}
    leaves = leaf_entity_ids(state)
    return {
        e for e, lvl in topo.items()
        if isinstance(lvl, int) and lvl > 0 and e not in leaves
    }


def base_data_entity_ids(state: dict) -> set[str]:
    """基础数据 = topology_level 0 实体 ∪ S0 隔离叶子 (与 lifecycle 互补).

    单一谓词, 替代散落在 s1_generation 的 `topology_level == 0` 硬编码:
    S0 把叶子提到 leaf_level 后, 叶子不再是 0, 但语义上仍是基础数据
    (管理类, 相位 P0, Type5 保留)。凡"这是否基础数据"一律查这里。
    """
    topo = state.get("topology_levels") or {}
    base = {e for e, lvl in topo.items() if isinstance(lvl, int) and lvl == 0}
    base |= leaf_entity_ids(state)
    return base


def creation_transitions(cm: dict, entity: str) -> list[dict]:
    """实体的创建转换 = from is None 的转换 (实例诞生的唯一入口)。"""
    tos = cm.get("transition_obligations", []) or []
    return [t for t in tos if t.get("entity") == entity and t.get("from") is None]


def _to_state_phase(t: dict, state: dict) -> int:
    return (
        get_state_phase(
            t.get("entity"), t.get("dimension"), t.get("to"),
            state.get("dep_state_phase_map"), state.get("phase_table"),
        )
        or 0
    )


def _anchor_creation(cm: dict, state: dict, entity: str) -> dict | None:
    """存在性锚定创建转换: 主维度优先, 再按最早 to_state 相位, 平局按 id 升序。

    E-PROJ 有两个创建转换 (T-001 项目状态→待选入, T-013 项目阶段→开题),
    锚定在相位最早的那个 (待选入), 保证 "项目已存在" 挂在主生命周期上。

    主维度优先 (PT017 2026-08-24): E-BMJL 有 5 个创建转换 (报名记录状态→
    报名待审核, 通知状态→未发送, 样品→待发样, 费用→待缴费, 发票→待开票)。
    P2 phase_mapping 是维度内相对序 (各维度入口态都=0), 相位解析全部平局 (0),
    旧逻辑退化为 id 升序 → 选中 T-010 通知状态.未发送 —— "报名记录已存在" 挂到
    通知子维度上, 语义错误 (未发送是通知状态, 不是报名记录本身的状态机)。
    主维度优先: 主实体取 phase_table.primary_dimension, 从属取
    dep_state_phase_map 首维度, 存在性锚定落在实体主状态机 (报名待审核)。
    """
    cands = creation_transitions(cm, entity)
    if not cands:
        return None
    pt = state.get("phase_table") or {}
    dep_map = state.get("dep_state_phase_map") or {}
    if entity == pt.get("primary_entity"):
        primary_dim = pt.get("primary_dimension")
    else:
        primary_dim = next(iter((dep_map.get(entity) or {}).keys()), None)

    def _key(t: dict):
        return (0 if primary_dim is not None and t.get("dimension") == primary_dim else 1,
                _to_state_phase(t, state), t.get("id", ""))
    return sorted(cands, key=_key)[0]


def _composition_parent(cm: dict, entity: str) -> str | None:
    """composition 父实体: structural_relations 中 to==entity 的 from (子→父)。"""
    for sr in cm.get("_context", {}).get("structural_relations", []) or []:
        if sr.get("relation_type") == "composition" and sr.get("to") == entity:
            return sr.get("from")
    return None


def object_existence(cm: dict, state: dict, entity: str) -> dict | None:
    """为实体派生"对象实例须已存在"的领域前置。

    Returns None (管理类实体 / 无创建转换 / S0 未跑) 或:
      object_entity   — 须存在的对象实体 (E-ATT → 父 E-PROJ)
      object_dim      — 存在锚定维度 (锚定创建转换的维度)
      object_state    — 存在锚定状态 (锚定创建转换的 to_state)
      creation_to_id  — 锚定创建转换 id (S1 相位底查表用)
      creation_to_ids — 锚定维度上全部创建转换 id (S3 依赖绑定用,
                        T-015[a/b/c] 同维分支全绑, T-013 异维不绑)
    """
    if entity in leaf_entity_ids(state):
        return None
    obj_entity = entity
    anchor = _anchor_creation(cm, state, entity)
    if anchor is None:
        parent = _composition_parent(cm, entity)
        if parent:
            obj_entity = parent
            anchor = _anchor_creation(cm, state, parent)
    if anchor is None:
        return None
    # v15 评审：创建变体必须与锚定创建产出同一 to_state——"对象已存在"
    # 锚定在 anchor.to（如 E-XM 待开始）。同维 from=None 但 to 不同的转换
    # （如 T-003 受理测量审核报名 → 报名中）是事件转换，不是创建变体；
    # 全绑会让 CRUD 用例挂上"受理报名后项目才存在"的假前置（PROC-027）。
    same_dim = sorted(
        (t for t in creation_transitions(cm, obj_entity)
         if t.get("dimension") == anchor.get("dimension")
         and t.get("to") == anchor.get("to")),
        key=lambda t: t.get("id", ""),
    )
    return {
        "object_entity": obj_entity,
        "object_dim": anchor.get("dimension"),
        "object_state": anchor.get("to"),
        "creation_to_id": anchor.get("id"),
        "creation_to_ids": [t.get("id") for t in same_dim],
    }
