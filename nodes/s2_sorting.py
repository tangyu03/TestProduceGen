"""S2 Phase Assignment & Metadata Node.

Deterministic phase resolution and sort-key computation, faithfully
replicating the V2 JS engine's S2 stage.

IMPORTANT: This node does NOT sort procedures or assign final IDs.
Sorting and ID assignment happen at the end of S3 (dependency binding),
after the complete dependency graph is known. The sort_key computed here
serves as the tiebreaker within topological levels during final ordering.
"""
import copy
import json
from typing import Any
from context.domain_precondition import base_data_entity_ids, object_existence
from models.state import AgentState
from models.schema import ObligationType


def _entity_order_rank(cm: dict, topology_levels: dict, dependency_depth: dict) -> dict:
    """Entity ordering rank: 基础数据 → 主业务流 → 系统配置(尾部).

    纯投影 of S0's topology_levels (单一事实源 = S0 拓扑)。rank 不再自行推导
    "谁是基础数据/谁进尾部" (旧实现有第二套 config-tail 推导, 与 S0 判 L0 的
    逻辑重复且有漂移风险)。S0 已分类:
      - 基础数据 (拓扑 L0) → 最前
      - 主业务流 (拓扑 L1-L4) → 中间
      - 隔离叶子 (日志等, S0 提到独立 leaf_level = max+1) → 凭最高层级自然落尾
    rank 只做同层 tiebreaker: 维度丰富度 (多状态机实体领先其层级) 再
    dependency_depth (上游先于下游)。未知实体 (不在 topology_levels) → 9 落尾。

    Returns a dict keyed by entity id AND Chinese name → rank.
    """
    ctx = cm.get("_context", {})
    details = ctx.get("entity_details", []) or []
    state_info = ctx.get("state_info", {}) or {}

    rank = {}
    scored = []
    for ed in details:
        eid = ed.get("id", "")
        if not eid:
            continue
        tl = topology_levels.get(eid, 9)
        ndim = len(state_info.get(eid, {}).get("dimensions", []) or [])
        dims_lead = 0 if ndim >= 2 else 100  # multi-dim entity leads its level
        dd = dependency_depth.get(eid, 9)
        scored.append((tl, dims_lead, dd, eid))
    scored.sort()
    for i, (_, _, _, eid) in enumerate(scored):
        rank[eid] = i

    # procedures may reference entities by Chinese name — map both
    for ed in details:
        if ed.get("name"):
            rank[ed["name"]] = rank.get(ed.get("id"), 900)
    return rank


def _branch_split_expansion(procedures: list, cm: dict) -> tuple[list, list]:
    """J3 互斥·生命周期分支拆分（2026-12-14 用户裁决，PROC-063 次序依赖复盘）。

    病灶：依赖链混合互斥分支——S3 的跨分支门禁只在「双方都有生命周期归属」
    时生效，三类用例因此把给定状态的互斥分支生产者全部收成合取依赖：
      ① EO 来源用例（无 TO 源）归属 ∅ → 通配，吸收全部分支生产者
        （PROC-063: 能力验证容器 + 两侧受理生产者，任何单一项目类型都走不通）；
      ② 双分支 TO 的用例只渲染首值 branch given（_extract_branch_givens
        seen_dims 去重），TO 归属却是双值 → 外分支生产者漏入（PROC-069）；
      ③ S1-b 合成的 slash 双值 given（能力验证/测量审核）同理。

    根修（与 T-021/T-030 分支变体同规）：有效生命周期归属在同一分支维度上
    跨 ≥2 个值的用例，按分支值拆成变体——每变体携带单值 branch given，
    S3 门禁（配合 _own_branch_pairs 有效归属）据此自然剪出单分支自洽依赖
    链，双分支 TO 的两支读法也各自获得覆盖。

    归属来源三级（全部数据驱动，无硬编码维度/值）：
      1. 用例自身 branch given ∪ source_ids→TO 归属（branch_path /
         branch_values+note.branch_dimension / _synth_branch_givens）——
         并集而非替代：双分支 TO 的首值渲染用例（②）靠 TO 侧补全才会拆分；
      2. 前级皆空（EO 通配）→ 给定状态的用例级生产者（post_state 匹配，
         维度感知）自身 branch given 归属的并集；
      3. 仍空 → 不拆（真无分支语义）。

    拆分值序 = branch_dimensions 元数据 values 序。变体过滤 thens：携带
    其它分支值括注（（测量审核）等）的 then 从本变体剔除。
    """
    ctx = (cm or {}).get("_context", {}) or {}
    bds = [bd for bd in (ctx.get("branch_dimensions") or []) if bd.get("dimension")]
    bd_values = {bd["dimension"]: [str(v) for v in (bd.get("values") or []) if v]
                 for bd in bds}
    bd_owner = {bd["dimension"]: (bd.get("entity") or "") for bd in bds}
    details = ctx.get("entity_details", []) or []
    id2name = {ed.get("id"): ed.get("name") for ed in details
               if ed.get("id") and ed.get("name")}
    name2id = {v: k for k, v in id2name.items()}
    to_by_id = {t.get("id"): t for t in (cm or {}).get("transition_obligations", [])
                if t.get("id")}
    proc_by_id = {p.get("temp_id", ""): p for p in procedures}

    def _canon(ent: str) -> str:
        """实体段归一（管线内 E-id 与中文名并存，统一到 E-id 再比对）。"""
        return ent if ent in id2name else name2id.get(ent, ent)

    def _dim_of(target: str) -> str:
        return target.rsplit(".", 1)[1].strip() if "." in target else ""

    def _to_pairs(t: dict) -> dict:
        """TO 的 (维度 → 分支值集) 归属，与 S3 _to_branch_pairs 同一优先级
        （branch_values/_synth 显式声明优先，branch_path 兜底）。"""
        pairs: dict = {}
        declared = [str(v) for v in (t.get("branch_values") or []) if v]
        declared += [str(v) for v in (t.get("_synth_branch_values") or []) if v]
        if declared:
            dim = ((t.get("note") or {}).get("branch_dimension") or "").strip()
            if not dim:
                tgt = ((t.get("_synth_branch_givens") or [{}])[0].get("target") or "")
                dim = tgt.rsplit(".", 1)[1].strip() if "." in tgt else ""
            pairs.setdefault(dim, set()).update(declared)
            return {d: vs for d, vs in pairs.items() if vs}
        for bp in (t.get("branch_path") or []):
            if isinstance(bp, dict) and bp.get("dimension") and bp.get("value"):
                pairs.setdefault(str(bp["dimension"]), set()).add(str(bp["value"]))
        return {d: vs for d, vs in pairs.items() if vs}

    def _own_pairs(p: dict) -> dict:
        """用例自身 branch givens 的 (维度 → 值集)，slash 双值逐值展开。"""
        pairs: dict = {}
        for g in (p.get("givens") or []):
            if g.get("given_type") != "branch" or not g.get("state"):
                continue
            dim = _dim_of(g.get("target", "") or "")
            if dim:
                pairs.setdefault(dim, set()).update(
                    v for v in str(g["state"]).split("/") if v)
        return pairs

    def _proc_pairs(p: dict) -> dict:
        """source_ids → TO 归属并集（维度感知）。"""
        pairs: dict = {}
        for sid in (p.get("source_ids") or []):
            t = to_by_id.get(sid)
            if t is None:
                continue
            for d, vs in _to_pairs(t).items():
                pairs.setdefault(d, set()).update(vs)
        return pairs

    # 用例级生产者索引：(实体E-id, 维度, 状态) -> [temp_id]，来自 post_state
    producers: dict = {}
    for p in procedures:
        post = p.get("post_state", "") or ""
        if "→" not in post:
            continue
        pre, val = post.split("→", 1)
        if "." in pre:
            ent, dim = pre.rsplit(".", 1)
        else:
            ent, dim = pre, ""
        producers.setdefault(
            (_canon(ent.strip()), dim.strip(), val.strip()), []
        ).append(p["temp_id"])

    def _producer_pairs(p: dict) -> dict:
        """给定状态的用例级生产者归属：每个状态 given 收其生产者 own_pairs
        并集；多个 given 之间按维度相交（无归属生产者不收窄）。"""
        merged: dict = {}
        for g in (p.get("givens") or []):
            if g.get("given_type") == "branch" or not g.get("state"):
                continue
            tgt = (g.get("target", "") or "").strip()
            if "." in tgt:
                ent, dim = tgt.rsplit(".", 1)
            else:
                ent, dim = tgt, ""
            ent, dim = _canon(ent.strip()), dim.strip()
            cand_pids = producers.get((ent, dim, str(g["state"]).strip()), [])
            if not cand_pids and not dim:
                # 无维度目标：该实体该状态的唯一维度才可消歧
                dims = {d for (e, d, s) in producers
                        if e == ent and s == str(g["state"]).strip()}
                if len(dims) == 1:
                    cand_pids = producers.get((ent, next(iter(dims)),
                                               str(g["state"]).strip()), [])
            scope: dict = {}
            for pid in cand_pids:
                q = proc_by_id.get(pid)
                if q is None or q is p:
                    continue
                for d, vs in _own_pairs(q).items():
                    scope.setdefault(d, set()).update(vs)
            for d, vs in scope.items():
                if d in merged:
                    merged[d] &= vs
                else:
                    merged[d] = set(vs)
        return {d: vs for d, vs in merged.items() if vs}

    def _has_divergence_marker(p: dict) -> bool:
        """用例 thens 是否携带分支值括注（如「（测量审核）」）。只有断言
        本身按分支分化时，生产者推导的归属才是真分歧；共享操作（CRUD/
        规则/字段校验）无标记即分支中性，不拆——2026-12-15 用户裁决
        「拆分只按真正的分歧分值拆」（PROC-063 病灶复盘）。"""
        text = json.dumps(p.get("thens") or [], ensure_ascii=False)
        for vals in bd_values.values():
            for v in vals:
                if f"（{v}）" in text or f"({v})" in text:
                    return True
        return False

    out_remove: list = []
    out_add: list = []
    warnings_out: list = []
    for p in list(procedures):
        if p.get("risk_trait") == "audit_rejection":
            continue
        scope = _own_pairs(p)
        to_pairs = _proc_pairs(p)
        for d, vs in to_pairs.items():
            scope.setdefault(d, set()).update(vs)
        if not scope:
            scope = _producer_pairs(p)
            if scope and not _has_divergence_marker(p):
                # 生产者推导归属仅在 thens 携带分支值括注（真分歧）时成立；
                # 共享操作不因「给定状态有两分支生产者」而拆。
                scope = {}
        # 拆分维度：已声明分支维度且值跨 ≥2；多个候选取元数据声明序首个
        cand_dims = [d for d in bd_values if len(scope.get(d, set())) >= 2]
        if not cand_dims:
            continue
        dim = min(cand_dims, key=lambda d: list(bd_values).index(d))
        vals = [v for v in bd_values[dim] if v in scope[dim]]
        extra = sorted(scope[dim] - set(vals))
        vals = vals + extra
        if len(vals) < 2:
            continue
        owner = bd_owner.get(dim) or p.get("entity", "")
        others = [w for w in vals]
        for v in vals:
            clone = copy.deepcopy(p)
            clone["temp_id"] = f"{p['temp_id']}-{v}"
            givens = clone.setdefault("givens", [])
            tgt_given = next((g for g in givens
                              if g.get("given_type") == "branch"
                              and _dim_of(g.get("target", "") or "") == dim), None)
            if tgt_given is not None:
                tgt_given["state"] = v
                tgt_given["description"] = f"分支条件: {dim}={v}"
            else:
                givens.append({
                    "target": f"{owner}.{dim}", "state": v,
                    "description": f"分支条件: {dim}={v}",
                    "given_type": "branch",
                })
            # thens：剔除携带其它分支值括注的 then（本变体不走那条路）
            drop = [w for w in others if w != v]
            if (clone.get("thens") or []) and drop:
                kept = []
                for th in clone["thens"]:
                    txt = json.dumps(th, ensure_ascii=False)
                    if any((f"（{w}）" in txt) or (f"({w})" in txt) for w in drop):
                        continue
                    kept.append(th)
                clone["thens"] = kept
            out_add.append(clone)
        out_remove.append(p["temp_id"])
        src = "own/TO" if _own_pairs(p) or to_pairs else "生产者推导"
        warnings_out.append(
            f"S2.分支拆分: {p['temp_id']} {dim} 值域 {'/'.join(vals)}"
            f" → 拆 {len(vals)} 变体（归属来源：{src}）")

    if out_remove:
        remove_set = set(out_remove)
        procedures = [p for p in procedures if p["temp_id"] not in remove_set]
        procedures.extend(out_add)
    return procedures, warnings_out


def s2_sorting_node(state: AgentState) -> dict:
    """S2: Assign phases and compute sort_key metadata.

    1. Resolves any remaining contextual phase rules (P4-ctx) by expanding procedures
    2. Ensures all phases are non-null (fallback = 0)
    3. Sets phase_name from phase_table
    4. Computes sort_key = [phase, type_priority, entity_entry_phase, entity,
       dimension, chain_depth, topology_level, operation_lifecycle,
       dimension_priority, gen_seq]

    Final sorting (topological by dependencies, sort_key as tiebreaker)
    and sequential ID assignment happen in S3 after all dependencies are bound.
    """
    procedures = list(state.get("procedures", []))
    warnings = list(state.get("warnings", []))
    phase_table = state.get("phase_table", {})
    ctx_rules = state.get("contextual_phase_rules", {})
    dep_state_phase_map = state.get("dep_state_phase_map", {})
    entity_parent = state.get("entity_parent", {})

    # ── Resolve any unresolved contextual phase rules ──
    procs_to_remove: list[str] = []
    procs_to_add: list[dict] = []

    for proc in procedures:
        s2 = proc.get("_S2_fields", {})
        if s2.get("phase_basis") == "contextual":
            # BUGFIX: previously read s2.get("context") — but "context" stores
            # the VE human-readable description (e.g. "归属E-REG"), not the
            # contextual_phase_rules key (e.g. "E-EVAL.状态").  Use the
            # "contextual" field which is set in s1_generation._resolve_phase
            # for that purpose.  Fall back to entity.dimension if missing.
            ctx_key = s2.get("contextual") or f"{proc['entity']}.{proc.get('dimension', '')}"
            if ctx_key in ctx_rules:
                rule_set = ctx_rules[ctx_key]
                procs_to_remove.append(proc["temp_id"])

                for rule in rule_set.get("rules", []):
                    expanded = copy.deepcopy(proc)
                    expanded["temp_id"] = f"{proc['temp_id']}-{rule.get('context', '')}"
                    resolved_phase = rule.get("resolved_phase", 0)
                    expanded["_S2_fields"]["phase"] = resolved_phase
                    expanded["_S2_fields"]["phase_name"] = (
                        phase_table.get("phase_names", ["P0"])[resolved_phase]
                        if resolved_phase < len(phase_table.get("phase_names", []))
                        else f"P{resolved_phase}"
                    )
                    expanded["_S2_fields"]["phase_basis"] = f"contextual.{rule.get('context', '')}"
                    expanded["_S2_fields"]["context"] = rule.get("context")

                    # BDD: annotate the first Given's description with the context label
                    # (was: steps[0]["input"] prefix in the legacy AAA model)
                    if expanded.get("givens"):
                        ctx = rule.get('context', '')
                        if ctx:
                            expanded["givens"][0]["description"] = (
                                f"[{ctx}] {expanded['givens'][0].get('description', '')}"
                            )

                    procs_to_add.append(expanded)
            else:
                # No rule found — try upstream anchoring fallback
                # NOTE: although S1 normally sets phase=0 when phase_info["phase"]
                # is None (so the `s2.get("phase") is None` check is mostly
                # defensive), keep this branch in case S1's contract changes.
                resolved = False
                if s2.get("phase") is None:
                    parent = entity_parent.get(proc["entity"])
                    if parent and parent in dep_state_phase_map:
                        all_phases = [
                            p for dm in dep_state_phase_map[parent].values()
                            for p in dm.values()
                        ]
                        if all_phases:
                            s2["phase"] = min(all_phases)
                            s2["phase_basis"] = f"P4-ctx fallback: anchor {parent} min phase"
                            resolved = True

                if not resolved and s2.get("phase") is None:
                    s2["phase"] = 0
                    s2["phase_basis"] = "contextual_fallback_default"

    # Remove expanded originals, add expansions
    if procs_to_remove:
        procedures = [p for p in procedures if p["temp_id"] not in procs_to_remove]
        procedures.extend(procs_to_add)

    # ── J3 互斥·生命周期分支拆分 ──
    # 有效归属跨 ≥2 分支维度值的用例按值拆变体（单分支自洽依赖链），
    # 在 contextual 展开之后、finalise/sort_key 之前，使变体走同一终态化。
    procedures, split_warnings = _branch_split_expansion(
        procedures, state.get("coverage_model", {}))
    warnings.extend(split_warnings)

    # ── Finalise S2 fields and compute sort_key ──
    # Compute entity_entry_phase: the minimum phase across all states
    # in dep_state_phase_map for each entity.  This reflects when the
    # entity enters the business timeline — entities with earlier
    # entry_phase started their business flow earlier and should sort
    # before entities with later entry_phase within the same procedure phase.
    dep_map = state.get("dep_state_phase_map", {})
    entity_entry_phases: dict[str, int] = {}
    for ent, dim_maps in dep_map.items():
        all_phases = [p for dm in dim_maps.values() for p in dm.values()]
        if all_phases:
            entity_entry_phases[ent] = min(all_phases)
    # Primary entity's entry_phase = 0 (it defines the phase scale)
    primary_entity = state.get("primary_entity", "")
    if primary_entity:
        entity_entry_phases[primary_entity] = 0

    # v29 #16: topology_levels for sort_key
    # L0 entities (基础数据维护: 标准库/实验室/子领域) should sort BEFORE
    # L1 entities (主业务: 项目/报名记录) within the same phase.
    # This ensures base-data maintenance procedures (e.g. 启用标准库, 启用实验室)
    # are tested BEFORE project-creation procedures, matching the business
    # intuition that base data must exist before projects can reference it.
    topology_levels = state.get("topology_levels", {})
    dependency_depth = state.get("dependency_depth", {})

    # Build reverse map: entity_id → entity name (as appears in proc.entity)
    # S1 may translate entity IDs to Chinese names; we need both forms.
    entity_name_map: dict[str, str] = {}
    cm = state.get("coverage_model", {})
    for ed in cm.get("_context", {}).get("entity_details", []):
        eid = ed.get("id", "")
        ename = ed.get("name", "")
        if eid and ename:
            entity_name_map[eid] = ename
            entity_name_map[ename] = eid  # bidirectional

    # Entity dependency order (基础数据 → 主业务流 → 系统配置尾部): pure projection
    # of S0's topology_levels — rank only adds same-level tiebreakers (dimension
    # richness, dependency_depth).  Leaves (日志) reach the tail via S0's leaf_level.
    entity_order_rank = _entity_order_rank(cm, topology_levels, dependency_depth)

    # ── 数据段相位 (断点③ 修复): 无业务锚的数据操作整体落尾 ──
    # 无业务锚 = ot ∈ {CRUD, INVALID, RULE, FIELD_VALIDATION} 且无维度且
    # object_existence(cm, state, entity) 为 None (管理类实体/无创建转换)。
    # 判定与 S3 Guard 7 共用同一事实源 (context.domain_precondition.object_existence),
    # 数据驱动, 不硬编码实体名。此类 proc 此前以 phase 0 + 零依赖 + dim='￿'
    # 的身份插在实体流之间形成堆头 (PT017: 项目/标准库/发票/实验室 数据操作 pile-up)。
    # 抬到数据段相位 (主流程 max_phase + 1) 后, 它们在 S3 拓扑排序 (sort_key[0]=phase)
    # 中作为零依赖源最后弹出 → 主流程优先 + 尾部数据操作与规则验证段。
    # 锚定的数据操作 (如 报名记录/评价记录, object_existence 非 None) 保持原位。
    data_section_phase = (
        max((p.get("_S2_fields", {}).get("phase") or 0) for p in procedures) + 1
        if procedures else 1
    )
    _deferrable_ots = {
        ObligationType.CRUD,
        ObligationType.INVALID,
        ObligationType.RULE,
        ObligationType.FIELD_VALIDATION,
    }

    def _topo_level_for_entity(ent_name_or_id: str) -> int:
        """Look up topology_level by entity name or ID."""
        if not ent_name_or_id:
            return 9  # unknown → sort last
        tl = topology_levels.get(ent_name_or_id)
        if tl is not None:
            return tl
        # Try reverse lookup (name → id → level)
        eid = entity_name_map.get(ent_name_or_id, "")
        if eid:
            tl = topology_levels.get(eid)
            if tl is not None:
                return tl
        return 9  # unknown → sort last

    # ── 维度业务序排名 (v15 评审⑧): 同实体同相位的跨维度平局裁决 ──
    # 旧实现用维度名字符串序——Unicode 码点序 (发<报<费) 与业务无关, 曾致
    # 发票开具排在报名/缴费之前。改用维度组内最小 gen_seq: Type1 的 gen_seq
    # 即转换 tid 序 (文档抽取序≈业务叙事序), 辅助类型 gen_seq 是后续计数器
    # 天然排后。哨兵用大整数而非 '￿' 字符串——graph_algo heapq 比较
    # tuple(sort_key), Python3 int < str 抛 TypeError, 维度位必须全程同型。
    dim_flow_rank: dict[tuple[str, str], int] = {}
    for p in procedures:
        _d = p.get("dimension", "") or ""
        if _d:
            _k = (p.get("entity", "") or "", _d)
            _g = p.get("gen_seq", 0) or 0
            if _g < dim_flow_rank.get(_k, 10 ** 9):
                dim_flow_rank[_k] = _g

    for proc in procedures:
        s2 = proc.get("_S2_fields", {})

        # Ensure phase is non-null and phase_basis is non-empty (I5)
        # 基础数据判定用单一谓词 base_data_entity_ids (S0 leaf 提升到 leaf_level
        # 后不再是 0, 但仍是基础数据), 不查 `topology_level == 0` 硬编码。
        if s2.get("phase") is None:
            _ent = proc["entity"]
            _ent_id = _ent if _ent in topology_levels else entity_name_map.get(_ent, _ent)
            if _ent_id in base_data_entity_ids(state):
                s2["phase"] = 0
                s2["phase_basis"] = s2.get("phase_basis") or "P6: topology_level L0 → P0"
            else:
                s2["phase"] = 0
                s2["phase_basis"] = s2.get("phase_basis") or "fallback"

        # I5: Ensure phase_basis is never empty
        if not s2.get("phase_basis"):
            s2["phase_basis"] = f"fallback: entity={proc['entity']} phase={s2['phase']}"

        # 数据操作相位后置 (断点③): 无业务锚 (object_existence None) 的
        # CRUD/RULE/FIELD_VALIDATION/INVALID 且无维度 → 抬到数据段相位。
        # 相位抬升在 phase_name 赋值之前, 故 phase_name 自动落到 P{data_section_phase}。
        ot = proc.get("obligation_type", ObligationType.UNSPECIFIED)
        if cm and ot in _deferrable_ots:
            proc_entity = proc.get("entity", "") or ""
            raw_dim = proc.get("dimension", "") or ""
            if not raw_dim:
                _eid = (
                    proc_entity if proc_entity in topology_levels
                    else entity_name_map.get(proc_entity, proc_entity)
                )
                if object_existence(cm, state, _eid) is None:
                    s2["phase"] = data_section_phase
                    s2["phase_basis"] = (
                        f"data_section_defer: {proc_entity} unanchored "
                        f"(object_existence None)"
                    )

        # Set phase_name
        phase_names = phase_table.get("phase_names", [])
        phase = s2["phase"]
        s2["phase_name"] = phase_names[phase] if phase < len(phase_names) else f"P{phase}"

        # Build sort_key — 8-dimensional (v29 #16: +topology_level):
        # [phase, topology_level, entity_entry_phase, entity, dimension,
        #  obligation_type, dimension_priority, gen_seq]
        #
        # v29 #16: added topology_level as the 2nd dimension.
        # - L0 entities (基础数据维护: 标准库/实验室/子领域) sort BEFORE
        #   L1 entities (主业务: 项目/报名记录) within the same phase.
        # - This ensures base-data maintenance procedures are tested BEFORE
        #   project-creation procedures, matching business intuition.
        #
        # Removed (redundant with dependency DAG):
        # - chain_depth       : derived from transition_upstream_map, which is
        #                       already a hard constraint in S3 Kahn sort.
        # - operation_lifecycle: same-entity same-dim CREATE→UPDATE→DELETE is
        #                       covered by Guard 5; cross-dim has no business
        #                       necessity. Type7/8/9 vs Type1 separation is
        #                       already captured by obligation_type.
        # - type_priority     : fragmented same-type procedures into different
        #                       sort groups, breaking causal chains within a dim.
        #
        # sort_key is ONLY a tiebreaker among procedures at the same
        # topological level (whose deps are all satisfied). It must NOT
        # duplicate what the DAG already enforces.
        ot = proc.get("obligation_type", ObligationType.UNSPECIFIED)

        proc_entity = proc.get("entity", "") or ""
        # Fix B/C1: entity dependency order (基础数据 → 主业务流 → 系统配置尾部).
        # Replaces topology_level + entity_entry_phase + entity-string keys.
        ent_rank = entity_order_rank.get(proc_entity, 900)

        # Dimension: real dimensions sort by dim_flow_rank (\u7ef4\u5ea6\u4e1a\u52a1\u5e8f, \u89c1\u4e0a)
        # \u2014 \u540c\u5b9e\u4f53\u5185\u7ef4\u5ea6\u5148\u540e\u8ddf\u968f\u6587\u6863\u53d9\u4e8b\u5e8f.
        # \u65e0\u7ef4\u5ea6\u8f85\u52a9\u7528\u4f8b\uff08T6 invalid / T7 rule / T9 field-validation\uff09\u6ca1\u6709
        # \u72b6\u6001\u9636\u68af\u951a\uff0c\u552f\u4e00\u7684\u53d9\u4e8b\u951a\u662f\u5b83\u7684\u4f9d\u8d56\u94fe\uff1asentinel 0 \u8ba9\u5b83\u5728\u6700\u540e\u4e00\u4e2a
        # \u4f9d\u8d56\u5f39\u51fa\u7684\u77ac\u95f4\u5c31\u7eea\u5373\u5f39\uff08Kahn\uff09\uff0c\u8d1f\u9762/\u6821\u9a8c\u7528\u4f8b\u56e0\u6b64\u7d27\u8ddf\u5b83\u4eec\u6240\u4f5c\u7528
        # \u7684\u8bb0\u5f55\u521b\u5efa\uff0c\u800c\u4e0d\u662f\u88ab\u540c\u6ce2\u6b21\u65e0\u5173\u7ef4\u5ea6\uff08\u7f34\u8d39/\u53d1\u7968\u7b49\uff09\u63a8\u5230\u6ce2\u5c3e\u3002
        # \u6b63\u786e\u6027\u7531\u4f9d\u8d56\u8fb9\u4fdd\u8bc1\uff08\u5c31\u7eea\u524d\u4e0d\u4f1a\u5f39\u51fa\uff09\uff0ctiebreak \u53ea\u7ba1\u540c\u6ce2\u6b21\u5c55\u793a\u5e8f\u3002
        raw_dim = proc.get("dimension", "") or ""
        if raw_dim:
            dim_sort = dim_flow_rank.get((proc.get("entity", "") or "", raw_dim), 10 ** 9)
        else:
            dim_sort = 0

        s2["sort_key"] = [
            s2.get("phase", 0),
            ent_rank,  # entity dependency order (base data → main flow → config tail)
            dim_sort,
            ot,  # obligation_type: 1-7 primary, 8-9 auxiliary
            s2.get("dimension_priority", 1),
            proc.get("gen_seq", 0),
        ]

    warnings.append(
        f"S2 computed sort_key metadata for {len(procedures)} procedures "
        f"(final topological sort + ID assignment deferred to S3)"
    )

    return {
        "procedures": procedures,
        "sorted_procedures": procedures,
        "warnings": warnings,
        "current_stage": "s2",
    }