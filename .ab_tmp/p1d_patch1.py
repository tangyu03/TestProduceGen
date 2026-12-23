"""Phase 1d patch 1: existence anchoring by creation transition (not topology level);
non-create ops on anchor-less entities get "{实体}已存在" restatement instead of the
"操作入口可用" sentinel (which the renderer drops → case with no Given)."""


def patch(path, pairs):
    s = open(path, encoding='utf-8').read()
    for old, new in pairs:
        assert s.count(old) == 1, (path, old[:80], s.count(old))
        s = s.replace(old, new, 1)
    open(path, 'w', encoding='utf-8', newline='').write(s)


patch('context/domain_precondition.py', [
('''不变量: 管理类实体 (topology_level 0 或 S0 隔离叶子, 专家/角色/机构/用户/
日志/配置) 保持 "=存在" 弱 Given 是合理的, 不做领域前置。S0 把隔离叶子
(如 日志) 提升到独立高层级 (leaf_level, 用于排序), 但这里显式排除 → 叶子
仍是管理类, 不进入业务生命周期。
''',
'''不变量 (2026-12-18 修订): 存在锚定的判据是「实体有创建转换 (from=None,
自身或 composition 父)」, 不再按 topology_level 判别——PT017 的 用户/导入任务/
导出任务/扫描任务 与 pt15 的 标准库/实验室/评价 都是 topology 0 却有创建
转换 (T-100 用户创建→正常 等), 其非创建操作 (编辑用户/登录/修改标准库) 同样
以实例已存在为前提, 此前被判为"管理类"只给「操作入口可用」哨兵 (渲染层丢弃
→ 用例无 Given)。无创建转换的实体 (部门/角色/日志 等纯基础数据) 仍返回 None,
S1 以 "{实体}已存在" 复述作存在前置。S0 隔离叶子 (如 日志) 显式排除。
'''),
('''    if entity not in lifecycle_entity_ids(state):
        return None
    obj_entity = entity
''',
'''    if entity in leaf_entity_ids(state):
        return None
    obj_entity = entity
'''),
('''    """业务生命周期对象 = topology_level > 0 且非隔离叶子的实体.

    数据驱动, 非名字硬编码。S0 已把 {E-PLAN:1, E-PROJ:1, E-ATT:2, E-SCORE:1}
    标为 >0; 隔离叶子 (如 日志) 虽被提到 leaf_level (>0), 但显式排除 → 仍是
    管理类, 不做领域前置。
    """''',
'''    """业务生命周期对象 = topology_level > 0 且非隔离叶子的实体.

    数据驱动, 非名字硬编码。S0 已把 {E-PLAN:1, E-PROJ:1, E-ATT:2, E-SCORE:1}
    标为 >0; 隔离叶子 (如 日志) 虽被提到 leaf_level (>0), 但显式排除 → 仍是
    管理类, 不做领域前置。

    注意 (2026-12-18): 存在锚定 (object_existence) 已改按「有创建转换」判别,
    不再查本谓词——topology 0 但有创建转换的实体 (用户/导入任务/标准库) 也
    派生存在锚。本谓词仅供 tier2_verify 等按 S0 分层统计使用。
    """'''),
])

patch('nodes/s1_generation.py', [
# VE branch
('''                givens = [_make_given(
                    target=ve_name, state="存在",
                    description=f"操作入口可用",
                )]
                # Tier 2 领域前置 (VE 分支)''',
'''                # 无创建锚：创建类 op 保留哨兵 (渲染层省略, 对象在本操作中诞生)；
                # 非创建 op 以 "{实体}已存在" 复述作存在前置 (2026-12-18 审查⑥：
                # 此前哨兵被渲染层丢弃 → 编辑/查询类用例没有任何 Given)
                _zh0 = id_to_zh.get(ve.get("original_entity") or "", ve_name)
                givens = [_make_given(
                    target=ve_name, state="存在",
                    description=("操作入口可用" if op_name.startswith(("新增", "新建", "创建"))
                                 else f"{_zh0}已存在"),
                    given_type=("state" if op_name.startswith(("新增", "新建", "创建"))
                                else "restatement"),
                )]
                # Tier 2 领域前置 (VE 分支)'''),
# non-VE branch
('''            else:
                givens = [_make_given(
                    target=entity, state="存在",
                    description="操作入口可用",
                )]
            # 2026-09 排序修复 C：stage_hint 阶段挂载（只上提不前移）。''',
'''            else:
                # 无创建锚 (部门/角色/日志 等无状态机实体)：创建类 op 保留哨兵
                # (渲染层省略)；非创建 op 以 "{实体}已存在" 复述作存在前置
                # (2026-12-18 审查⑥：哨兵被渲染层丢弃 → 用例无 Given)
                givens = [_make_given(
                    target=entity, state="存在",
                    description=("操作入口可用" if _is_creation_op
                                 else f"{entity_name}已存在"),
                    given_type=("state" if _is_creation_op else "restatement"),
                )]
            # 2026-09 排序修复 C：stage_hint 阶段挂载（只上提不前移）。'''),
])

patch('main.py', [
('''            if '分支条件' in desc:
                condition_parts.append(desc.replace('分支条件: ', ''))
            elif state and state not in ('(初始)', '(None)'):
                condition_parts.append(state)''',
'''            if '分支条件' in desc:
                condition_parts.append(desc.replace('分支条件: ', ''))
            elif state == '存在':
                # 存在哨兵：无锚实体的 "{实体}已存在" 复述可作条件；
                # 「操作入口可用」占位无信息，跳过
                if desc and desc != '操作入口可用':
                    condition_parts.append(desc)
            elif state and state not in ('(初始)', '(None)'):
                condition_parts.append(state)'''),
])
print('ok')
