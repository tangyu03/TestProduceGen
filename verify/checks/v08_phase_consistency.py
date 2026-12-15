"""V08 相位一致性（first-appearance 独立复算 oracle 版）。

第一性原理重构（plan imperative-petting-dove）：旧版 V08 自持 BFS 最长路 +
终端拉满 + STRICT_FORWARD 派生语义，与 P2 旧语义同构——两个推导会在同格
斜杠对（如 §19.1 报名行「报名待审核/已撤销」）上互相打架，oracle 失去独立
性。本版改为**独立第二实现**的 fa 复算 oracle：

  - 从 _context.flow_tables（P1 add_flow_table 逐格转录的行事实）独立重推
    全维度全分支的 first-appearance 相位——不 import P2 函数，语义相同、
    代码独立，才有 oracle 价值；
  - 断言①：state_info[*].phase_mapping == 复算 fa（全局）；
  - 断言②：phase_mapping_by_branch == 复算 fa（逐流程分支；叙述维不建
    by_branch，表维缺列分支的回退全局副本同构可比）；
  - 断言③：每条转换过程的执行相位 ≥ max(fa[from], fa[to])（fa 语义下过程
    相位只允许被 前置/谓词/第三态引用 三类 raise-only 机制合法抬升；低于
    max 锚即相位锚丢失——B1 报名退回错序的根因类别）。高于 base 记 hygiene
    观察（合法抬升，聚类裁决时复核）；
  - 断言④（告警）：相位塌缩（≥3 态全同相位）降为 note——fa 下小维度均匀
    秩（如 E-BZ {启用0,停用1} 之外的费用/发票 2 态机）属合法推导。

  - 终端拉满断言删除：fa 下终态可取任意行秩（已撤销=P0 合法——撤销发生在
    报名行）；STRICT_FORWARD 删除：to 首现 < from 首现的再生产边合法
    （结果退回修改 P4 → 结果已提交 P3，执行相位由 max 规则承载）。
  - 动态目标（to 以 "$" 开头）不参与比对；Type1 post_state 非空检查保留。
"""
from models.schema import ObligationType

from .base import CheckResult, get_procedures

CHECK_ID = "V08"

_DYNAMIC_PREFIX = "$"


def _flow_branches(flow_tables: list) -> list:
    """流程分支值（P1 flow_tables 登记序，首表=主分支）。"""
    return [ft.get("branch", "") for ft in (flow_tables or [])
            if ft.get("branch", "") and ft.get("branch", "") != "default"]


def _col_rows(key: str, flow_tables: list, branch: str = "") -> list:
    """维度列 key 在（指定分支的）流程表中的取值行序列 [[values]...]。

    与 P2 的 _col_rows_for 同语义、独立实现：branch 为空时取第一张含该列
    的表（主分支）；指定分支时只看该分支的表（可能为空）。"""
    for ft in flow_tables or []:
        if branch and ft.get("branch", "") != branch:
            continue
        rows = [list((r.get("values") or {}).get(key) or [])
                for r in (ft.get("rows") or [])
                if (r.get("values") or {}).get(key)]
        if branch or rows:
            return rows
    return []


def _fa_recompute(entity: str, dim: str, states: list, initial: str,
                  transitions: list, flow_tables: list,
                  branch: str = "") -> dict:
    """first-appearance 相位独立复算（oracle 第二实现）。

    语义契约（与 P2 _derive_first_appearance_mapping 相同，代码独立）：
      表维：fa = 列取值首现行在「维度取值行序列」中的秩（0 基），
            同行多值共享秩（同格斜杠对共置）；
      叙述维（全表无列）：初态=0；状态由 (dim,action) 产出，同动作产出
            共享秩；tid 序首现；无生产者孤值 = max+1 声明序；
      表维缺口：appendage 追加（秩接续表证 max，按首次生产转换 tid 序，
            同动作分组），无生产者孤值排其后按声明序；
      分支表缺列但他分支有列：回退全局复算（与 P2 fallback_global 同构）。
    """
    key = f"{entity}.{dim}"
    declared = list(states or [])
    declared_set = set(declared)
    rows = _col_rows(key, flow_tables, branch)

    if not rows:
        if branch and _col_rows(key, flow_tables, ""):
            return _fa_recompute(entity, dim, states, initial, transitions,
                                 flow_tables, branch="")
        # 叙述维：动作步骤秩
        fa = {}
        if initial and initial in declared_set:
            fa[initial] = 0
        act_rank = {}
        next_rank = 1
        for t in transitions:
            if t.get("entity") != entity or t.get("dimension") != dim:
                continue
            to = t.get("to")
            if not isinstance(to, str) or to not in declared_set or to in fa:
                continue
            act = t.get("action") or ""
            if act not in act_rank:
                act_rank[act] = next_rank
                next_rank += 1
            fa[to] = act_rank[act]
        rank = (max(fa.values()) + 1) if fa else 0
        for s in declared:
            if s not in fa:
                fa[s] = rank
                rank += 1
        return fa

    # 表维：首现行秩（同行多值共享秩）——独立实现用「行下标去重压缩」
    first_row = {}
    for i, vs in enumerate(rows):
        for v in vs:
            if v in declared_set and v not in first_row:
                first_row[v] = i
    fa = {}
    for rk, ri in enumerate(sorted(set(first_row.values()))):
        for s, r in first_row.items():
            if r == ri:
                fa[s] = rk

    # appendage 追加 + 孤值
    first_prod = {}
    for i, t in enumerate(transitions):
        if t.get("entity") != entity or t.get("dimension") != dim:
            continue
        to = t.get("to")
        if isinstance(to, str) and to in declared_set and \
                to not in fa and to not in first_prod:
            first_prod[to] = (i, t.get("action") or "")
    pending = [s for s in declared if s not in fa]
    pending.sort(key=lambda s: (first_prod.get(s, (10 ** 9, ""))[0],
                                declared.index(s)))
    rank = (max(fa.values()) + 1) if fa else 0
    act_rank = {}
    for s in pending:
        act = first_prod.get(s, (0, ""))[1]
        if act:
            if act not in act_rank:
                act_rank[act] = rank
                rank += 1
            fa[s] = act_rank[act]
        else:
            fa[s] = rank
            rank += 1
    return fa


def _branch_of(to: dict, flow_branches: set) -> str:
    """TO 的流程分支归属（S1 _branch_value_of 同语义：branch_path 首个值，
    限定流程分支——结果型分支值（通过/退回修改）不是流程分支，落全局）。"""
    for bp in ((to or {}).get("branch_path") or []):
        v = (bp or {}).get("value")
        if v and v in flow_branches:
            return str(v)
    return ""


def check(output: dict, spec: dict) -> CheckResult:
    res = CheckResult(check_id=CHECK_ID, severity="blocker", suspected_stage="P2",
                      suspected_files=["context/generate_obligation_model.py",
                                       "nodes/s1_generation.py"])
    model = output.get("_model")
    ctx = (model or {}).get("_context") or {}
    si = ctx.get("state_info") or {}
    flow_tables = ctx.get("flow_tables") or []
    tos = model.get("transition_obligations", []) or []
    if not si:
        res.skip("no coverage model passed (--model) or no state_info; skipping V08")
        return res
    if tos and not flow_tables:
        res.fail({"reason": "coverage model 缺 _context.flow_tables（有转换但无流程表）",
                  "hint": "first-appearance oracle 以行事实为单一事实源，"
                          "P1 须 add_flow_table 逐格转录（C33 前置校验）"})
        return res

    flow_branches = _flow_branches(flow_tables)
    flow_branch_set = set(flow_branches)
    hygiene = []

    # ①②: 全维度全分支 fa 复算 == state_info 相位映射
    fa_cache = {}
    for ent, info in si.items():
        if not isinstance(info, dict):
            continue
        for dim in info.get("dimensions", []) or []:
            dname = dim.get("dimension_name", "")
            states = dim.get("states", []) or []
            initial = dim.get("initial", "")
            for b in [""] + flow_branches:
                fa_cache[(ent, dname, b)] = _fa_recompute(
                    ent, dname, states, initial, tos, flow_tables, branch=b)
            pm = dim.get("phase_mapping") or {}
            oracle = fa_cache[(ent, dname, "")]
            if pm != oracle:
                res.fail({"machine": f"{ent}.{dname}", "kind": "global",
                          "reason": "phase_mapping != first-appearance oracle",
                          "model_map": pm, "oracle_map": oracle})
            has_col = bool(_col_rows(f"{ent}.{dname}", flow_tables, ""))
            pmb = dim.get("phase_mapping_by_branch") or {}
            if has_col:
                for b in flow_branches:
                    if pmb.get(b) != fa_cache[(ent, dname, b)]:
                        res.fail({"machine": f"{ent}.{dname}", "kind": f"branch[{b}]",
                                  "reason": "phase_mapping_by_branch != fa oracle",
                                  "model_map": pmb.get(b),
                                  "oracle_map": fa_cache[(ent, dname, b)]})
            elif pmb:
                hygiene.append(f"{ent}.{dname}: 叙述维（无流程表列）不应建 "
                               f"phase_mapping_by_branch（键 {list(pmb)}）")

    # ③: 转换过程执行相位 >= max(fa[from], fa[to])（raise-only 抬升合法）
    to_by_id = {t.get("id"): t for t in tos if t.get("id")}
    procs_by_source = {}
    for p in get_procedures(output):
        if p.get("obligation_type") != ObligationType.TRANSITION:
            continue
        for sid in (p.get("source_ids") or []):
            procs_by_source.setdefault(sid, []).append(p)
    for tid, t in to_by_id.items():
        ent, dname = t.get("entity"), t.get("dimension")
        dim_info = None
        for dim in ((si.get(ent) or {}).get("dimensions", []) or []):
            if dim.get("dimension_name") == dname:
                dim_info = dim
                break
        if dim_info is None:
            continue
        b = _branch_of(t, flow_branch_set)
        fa = fa_cache.get((ent, dname, b))
        if fa is None:
            fa = _fa_recompute(ent, dname, dim_info.get("states", []) or [],
                               dim_info.get("initial", ""), tos, flow_tables, branch=b)
            fa_cache[(ent, dname, b)] = fa
        f, to = t.get("from"), t.get("to")
        eps = []
        if isinstance(f, str) and f and f in fa:
            eps.append(fa[f])
        if isinstance(to, str) and to and \
                not to.startswith(_DYNAMIC_PREFIX) and to in fa:
            eps.append(fa[to])
        if not eps:
            hygiene.append(f"{tid}: 端点均不在 fa 映射（未声明态），跳过执行相位断言")
            continue
        base = max(eps)
        for p in procs_by_source.get(tid, []):
            phase = ((p.get("_S2_fields") or {}).get("phase"))
            if not isinstance(phase, (int, float)):
                res.fail({"temp_id": p.get("temp_id"), "to": tid,
                          "reason": "transition procedure phase missing",
                          "expected_min": base})
                continue
            if "foundation_band" in str((p.get("_S2_fields") or {})
                                        .get("phase_basis") or ""):
                # S3 foundation_band 整带前置（基础数据实体生命周期用例整带
                # 压到 phase 0，2026-12-15 用户裁决）：相位锚由声明覆盖，max(fa)
                # 断言对该过程豁免——oracle 只豁免声明标记的实际覆盖，不放开整类
                hygiene.append(f"{p.get('temp_id')}({tid}): foundation_band "
                               f"整带前置（phase={int(phase)} < max 锚 {base}，"
                               f"声明覆盖豁免）")
                continue
            if phase < base:
                res.fail({"temp_id": p.get("temp_id"), "to": tid,
                          "from": f, "to_state": to, "branch": b or None,
                          "reason": "procedure phase below max(fa[from],fa[to]) anchor",
                          "expected_min": base, "actual": int(phase),
                          "fa_from": fa.get(f) if isinstance(f, str) else None,
                          "fa_to": fa.get(to) if isinstance(to, str) else None})
            elif phase > base:
                hygiene.append(f"{p.get('temp_id')}({tid}): 相位 {int(phase)} > "
                               f"max 锚 {base}（raise-only 合法抬升，复核）")

    # ④: 相位塌缩（告警化）
    for ent, info in si.items():
        if not isinstance(info, dict):
            continue
        for dim in info.get("dimensions", []) or []:
            states = dim.get("states", []) or []
            pm = dim.get("phase_mapping") or {}
            vals = {pm.get(s) for s in states if s in pm}
            if len(states) >= 3 and len(vals) == 1:
                hygiene.append(f"{ent}.{dim.get('dimension_name')}: "
                               f"{len(states)} 态全部映射到同一相位（fa 下小维度"
                               f"均匀秩属合法推导，人工复核）")

    # Type1 post_state 非空
    for p in get_procedures(output):
        if p.get("obligation_type") == ObligationType.TRANSITION and \
                not (p.get("post_state") or "").strip():
            res.fail({"temp_id": p.get("temp_id"), "reason": "Type1 empty post_state"})

    if hygiene:
        res.note = "hygiene: " + " | ".join(hygiene[:10])
    return res
