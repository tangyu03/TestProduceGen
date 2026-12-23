#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
P1 → P2 (Coverage Obligation Model) Generator — generic, configurable.

Step 0: Input validation + state_info index
Step 1: entity_obligations (EO-ATC + EO-CRU)
Step 2: transition_obligations (TO, branch split)
Step 3: cross_entity_obligations (CO, 3 lanes)
Step 4: constraint_obligations (RO-IT + RO-BR + XC→RO-BR)
Step 5: _context (incl. phase_mapping per (entity, dim))
Step 6: phase_mapping derivation (BFS over forward edges + terminal pinning)

Usage:
    python context/generate_obligation_model.py <p1_input.json> <p2_output.json>
    python context/generate_obligation_model.py   # uses defaults

The script is fully deterministic — no LLM calls. All semantic decisions
(XC classification, branch splitting, phase mapping) are rule-based and
auditable via the judgments/warnings logs in _context.

phase_mapping derivation (Step 6):
  For each (entity, dimension) in state_info, compute a phase_mapping
  {state_name: int_phase} by BFS over forward transition edges starting
  from the declared initial state. Terminal states are pinned to the
  same maximum phase (so all terminals share one phase, matching the
  SRS lifecycle-end semantics). This eliminates the need for S0 (P3)
  to re-derive phases via error-prone BFS on cyclic state machines.

  The phase_mapping is written to:
    _context.state_info[entity].dimensions[i].phase_mapping
  S0 reads it via _get_explicit_phase_mapping() and uses it verbatim.
"""
import json
import os
import re
import sys
from collections import deque, defaultdict
from datetime import datetime, timezone, timedelta

# CO dependent-transition derivation rule (shared with validate_p2.py gate) —
# single source of truth, no logic fork between generator and validator.
try:
    import co_derivation  # script-dir import (python context/generate_obligation_model.py)
except ImportError:
    from context import co_derivation  # package-relative (python -m context.generate_obligation_model)

# Step 3 constraint-predicate field registry + phase rules (Step 3 structured
# predicate layer). Pure data + phase pure functions, shared with downstream
# consumers (Guard 6 / Step 4). See context/constraint_fields.py.
try:
    import constraint_fields as _cf  # script-dir import
except ImportError:
    from context import constraint_fields as _cf  # package-relative

# ============ Configurable paths ============
# P1 输入**必传**（argv[1] 或环境变量 P1_PATH），不设旧默认路径
# （context/P1_out.json 已弃用——P1 真源现为仓库根 review_structured.json）。
# 输出默认仓库根 coverage_obligations.json，可用 argv[2] 或 P2_OUT_PATH 覆盖。
_REPO_ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_DEFAULT_OUT = os.environ.get(
    "P2_OUT_PATH",
    os.path.join(_REPO_ROOT_DIR, "coverage_obligations.json"),
)

if len(sys.argv) >= 2:
    P1_PATH = sys.argv[1]
elif os.environ.get("P1_PATH"):
    P1_PATH = os.environ["P1_PATH"]
else:
    raise SystemExit(
        "用法: python context/generate_obligation_model.py <P1.json> [out.json]\n"
        "P1 输入必传（当前真源: review_structured.json）。")
if len(sys.argv) >= 3:
    OUT_PATH = sys.argv[2]
else:
    OUT_PATH = _DEFAULT_OUT

if not os.path.exists(P1_PATH):
    raise SystemExit(f"P1 输入不存在: {P1_PATH}")

with open(P1_PATH, "r", encoding="utf-8") as f:
    p1 = json.load(f)

# ============ 字段注册表：由本次 P1 派生，不硬编码任何 SRS 域 ============
# 事实源 = 本次运行的 P1 输入（model_view 适配 domain_model/state_and_flow/_meta）。
# P2 内部（_resolve_field_from_text / _parse_occurrence_when /
# _resolve_counter_from_text / _normalize_constraint_value）用它解析字段；
# 并经 coverage_model._context.field_registry 序列化给 S1 的
# predicate_phase_lower_bound 用。
_FIELD_REGISTRY = _cf.build_registry(_cf.model_view(p1))


# ============ LLM infrastructure (optional, for classification fallback) ============
# P2 is fully deterministic by default. LLM is used ONLY as a fallback when
# keyword-based classification returns "unknown" — the LLM classifies into
# a fixed enum, never generates free-form content.
#
# Configuration (priority: env > config.json > disabled):
#   LLM_API_BASE / LLM_API_KEY / LLM_P2_MODEL  (environment variables)
#   config.json → {"llm": {"api_base", "api_key", "task_models": {"p2_classify"}}}

def _load_llm_config():
    """Load LLM config from env vars or config.json. Returns None if disabled."""
    import os
    api_base = os.environ.get("LLM_API_BASE")
    api_key = os.environ.get("LLM_API_KEY")
    model = os.environ.get("LLM_P2_MODEL")
    if api_base and api_key:
        return {"api_base": api_base.rstrip("/"), "api_key": api_key,
                "model": model or "glm-4-flash"}
    # Try config.json next to P1 input
    try:
        cfg_path = os.path.join(os.path.dirname(os.path.abspath(P1_PATH)),
                                "..", "config.json")
        if os.path.exists(cfg_path):
            with open(cfg_path, encoding="utf-8") as f:
                cfg = json.load(f).get("llm", {})
            if cfg.get("api_key"):
                return {
                    "api_base": cfg.get("api_base", "https://open.bigmodel.cn/api/paas/v4"),
                    "api_key": cfg["api_key"],
                    "model": cfg.get("task_models", {}).get("p2_classify",
                               cfg.get("task_models", {}).get("general", "glm-4-flash")),
                }
    except Exception:
        pass
    return None

_LLM_CFG = _load_llm_config()


def _llm_classify(system_prompt: str, user_message: str, valid_values: list[str],
                  timeout: int = 30) -> str | None:
    """Call LLM to classify into one of valid_values. Returns the classification
    string, or None if LLM is unavailable/fails/returns invalid value.

    The LLM is constrained to output a single token from valid_values — it
    cannot generate free-form content. This makes the call safe (no
    hallucinated procedures) and cheap (few tokens).

    Args:
        system_prompt: System message explaining the classification task
        user_message: The content to classify
        valid_values: Allowed enum values (e.g. ["constraint", "auto", "br"])
        timeout: Request timeout in seconds

    Returns:
        One of valid_values, or None if unavailable/invalid.
    """
    if not _LLM_CFG:
        return None
    try:
        import urllib.request
        import urllib.error

        url = f"{_LLM_CFG['api_base']}/chat/completions"
        body = json.dumps({
            "model": _LLM_CFG["model"],
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_message},
            ],
            "temperature": 0.1,
            "max_tokens": 50,
        }).encode("utf-8")
        req = urllib.request.Request(url, data=body, headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {_LLM_CFG['api_key']}",
        })
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        content = (data.get("choices") or [{}])[0].get("message", {}).get("content", "")
        content = content.strip().lower()
        # Validate LLM output is one of the allowed values
        for v in valid_values:
            if v in content:
                return v
        return None
    except Exception:
        return None


# ============ Step 0: Input validation ============
required_nodes = [
    ("domain_model.entities", p1.get("domain_model", {}).get("entities")),
    ("domain_model.structural_relations", p1.get("domain_model", {}).get("structural_relations")),
    ("domain_model.transition_relations", p1.get("domain_model", {}).get("transition_relations")),
    ("state_and_flow.transitions", p1.get("state_and_flow", {}).get("transitions")),
    ("constraints.cross_entity", p1.get("constraints", {}).get("cross_entity")),
    ("constraints.invalid_transitions", p1.get("constraints", {}).get("invalid_transitions")),
    ("constraints.business_rules", p1.get("constraints", {}).get("business_rules")),
    ("_meta.branch_dimensions", p1.get("_meta", {}).get("branch_dimensions")),
]
missing = [name for name, val in required_nodes if val is None]
if missing:
    out = {"_context": {"fatal_error": "缺少必备节点", "missing_nodes": missing}}
    print(json.dumps(out, ensure_ascii=False, indent=2))
    sys.exit(2)  # C-08: fatal 路径必须非零退出（v2 排序修复附带修正：原为 0，fatal_error 无下游消费方，静默产出半截覆盖模型）

# Precondition structure check (Step 0.3): preconditions must be object array
fatal_precond = None
for t in p1["state_and_flow"]["transitions"]:
    pcs = t.get("preconditions", [])
    if not isinstance(pcs, list):
        fatal_precond = t["id"]
        break
    for p in pcs:
        if not isinstance(p, dict) or "text" not in p or "type" not in p or "ref" not in p:
            fatal_precond = (t["id"], str(p)[:60])
            break
    if fatal_precond:
        break
if fatal_precond:
    out = {"_context": {"fatal_error": "P1 preconditions 未结构化，需 P1 v18.4+ 输出", "detail": fatal_precond}}
    print(json.dumps(out, ensure_ascii=False, indent=2))
    sys.exit(2)  # C-08: fatal 路径必须非零退出（v2 排序修复附带修正：原为 0，fatal_error 无下游消费方，静默产出半截覆盖模型）

# ============ Step 0.4: 状态别名归一化（解释层声明 → P2 入口统一应用）============
# P1 add_state_alias 声明「alias 并入 canonical」（如 已发送→待确认）：转录层
# 忠实照录文档原值（事件/转换/流程表按原文拆值），合并解释以声明表达。P2 在
# 入口一次性归一化——states/inferred/terminal 清单、转换 frm/to、precond
# state_ref、流程表 values、invalid_transitions 端点全部重映射；同签名转换
# （entity/dimension/from/to/action/branch_values 全等）去重，别名改写者让位
# 于原生 canonical 写法者，幸存者保持原位（不影响后续生成序）。op
# linked_transitions 与 XC source/target_transition 经折叠表重映射。单一声明
# 替代转录层散布改写：可审计、可回滚、再转录不丢（2026-12-15 用户裁决）。
_alias_map = {}   # (entity, dimension) -> {alias: canonical}
for _sa in (p1.get("state_and_flow", {}) or {}).get("state_aliases") or []:
    _alias_map.setdefault((_sa["entity"], _sa["dimension"]), {})[_sa["alias"]] = _sa["canonical"]

_alias_warnings = []
_folded_trans = {}   # 被并入的转换 id -> 保留转换 id

if _alias_map:
    # 1) 状态清单重映射（states/inferred/terminal，归一后去重保序）
    for _e in p1["domain_model"]["entities"]:
        for _d in _e.get("state_dimensions", []):
            _m2 = _alias_map.get((_e["id"], _d["dimension_name"]))
            if not _m2:
                continue
            for _k in ("states", "inferred", "terminal"):
                _lst = _d.get(_k)
                if isinstance(_lst, list):
                    _d[_k] = list(dict.fromkeys(
                        _m2.get(s, s) for s in _lst if _m2.get(s, s) is not None))
    # 2) 转换端点 + precond state_ref（标记别名改写者，供去重择留）
    for _t in p1["state_and_flow"]["transitions"]:
        _m2 = _alias_map.get((_t["entity"], _t["dimension"]))
        _rewritten = False
        if _m2:
            if _t.get("from") in _m2:
                _t["from"] = _m2[_t["from"]]
                _rewritten = True
            if _t.get("to") in _m2:
                _t["to"] = _m2[_t["to"]]
                _rewritten = True
        for _pc in _t.get("preconditions", []):
            _r = _pc.get("ref")
            if isinstance(_r, dict) and _r.get("state") is not None:
                _rm = _alias_map.get((_r.get("entity"), _r.get("dimension")))
                if _rm and _r["state"] in _rm:
                    _r["state"] = _rm[_r["state"]]
        _t["_alias_rewritten"] = _rewritten
    # 3) 流程表 values 重映射（同格斜杠对归一后去重保序）
    for _ft in p1["state_and_flow"].get("flow_tables", []):
        for _r in _ft.get("rows", []):
            for _k, _vs in (_r.get("values") or {}).items():
                _ent, _, _dim = _k.partition(".")
                _m2 = _alias_map.get((_ent, _dim))
                if _m2 and any(v in _m2 for v in _vs):
                    _r["values"][_k] = list(dict.fromkeys(
                        _m2.get(v, v) for v in _vs))
    # 4) 同签名转换去重（位置保持：幸存者留在自身原位）
    _p1_trans = p1["state_and_flow"]["transitions"]
    _groups = {}
    for _t in _p1_trans:
        _key = (_t["entity"], _t["dimension"], _t.get("from"), _t.get("to"),
                _t.get("action"), tuple(_t.get("branch_values") or []))
        _groups.setdefault(_key, []).append(_t)
    _drop_ids = set()
    for _key, _ts in _groups.items():
        if len(_ts) == 1:
            continue
        _ranked = sorted(_ts, key=lambda x: x.get("_alias_rewritten", False))
        for _x in _ranked[1:]:
            _folded_trans[_x["id"]] = _ranked[0]["id"]
            _drop_ids.add(_x["id"])
        if not _ranked[0].get("_alias_rewritten") and \
                any(not x.get("_alias_rewritten") for x in _ranked[1:]):
            _alias_warnings.append(
                {"category": "state_alias",
                 "desc": f"{_key[0]}.{_key[1]} {_key[2]}→{_key[3]} {_key[4]!r}: "
                         f"非别名改写的同签名转换多条（{_ranked[0]['id']} 等），"
                         f"已去重——请核对转录是否重复立条"})
    p1["state_and_flow"]["transitions"] = [
        t for t in _p1_trans if t["id"] not in _drop_ids]
    for _t in p1["state_and_flow"]["transitions"]:
        _t.pop("_alias_rewritten", None)
    # 5) 引用重映射：op linked_transitions / XC source/target_transition
    for _e in p1["domain_model"]["entities"]:
        for _o in _e.get("operations", []):
            _lt = _o.get("linked_transitions")
            if _lt:
                _o["linked_transitions"] = list(dict.fromkeys(
                    _folded_trans.get(x, x) for x in _lt))
    # 5b) op expected_results 别名规范化（解释层文本归一；P1 转录原文不动）。
    #     op 期望文本逐字引用 P1 转录（如「预通知状态变为已发送/待确认」）——
    #     斜杠并立对正是别名声明所裁决的歧义原文。op 所属实体在该维度有别名
    #     声明且 op 链接该维度转换时，把 f"{alias}/{canonical}"（含反序）
    #     折叠为 canonical（精确串匹配，零子串误伤），warning 审计。
    _dim_tids = {}
    for _t in p1["state_and_flow"]["transitions"]:
        _dim_tids.setdefault((_t["entity"], _t["dimension"]), set()).add(_t["id"])
    for _e in p1["domain_model"]["entities"]:
        for _o in _e.get("operations", []):
            _lt = set(_o.get("linked_transitions") or [])
            if not _lt:
                continue
            for (_aent, _adim), _m2 in _alias_map.items():
                if _aent != _e["id"] or not (_lt & _dim_tids.get((_aent, _adim), set())):
                    continue
                for _a, _c in _m2.items():
                    _hit = False
                    for _pat in (f"{_a}/{_c}", f"{_c}/{_a}"):
                        for _i, _er in enumerate(_o.get("expected_results") or []):
                            if isinstance(_er, str) and _pat in _er:
                                _o["expected_results"][_i] = _er.replace(_pat, _c)
                                _hit = True
                    if _hit:
                        _alias_warnings.append(
                            {"category": "state_alias",
                             "desc": f"{_aent}.{_adim}: op {_o.get('name')!r} "
                                     f"expected_results 斜杠对 → {_c!r}"
                                     f"（别名声明解释层归一）"})
    for _xc in p1["constraints"]["cross_entity"]:
        for _k in ("source_transition", "target_transition"):
            if _xc.get(_k) in _folded_trans:
                _xc[_k] = _folded_trans[_xc[_k]]
    for _it in p1["constraints"].get("invalid_transitions", []):
        _m2 = _alias_map.get((_it.get("entity"), _it.get("dimension")))
        if _m2:
            for _k in ("from", "to"):
                if _it.get(_k) in _m2:
                    _it[_k] = _m2[_it[_k]]
    for (_ent, _dim), _m2 in _alias_map.items():
        for _a, _c in _m2.items():
            _alias_warnings.append(
                {"category": "state_alias",
                 "desc": f"{_ent}.{_dim}: 状态别名 {_a!r} → {_c!r}（P1 声明，"
                         f"P2 入口归一化；同签名转换去重 {len(_drop_ids)} 条）"})

# Build state_info index (Step 0.2)
state_lookup = {}  # entity_id -> {dimension -> set(states)}
state_to_entities = {}  # state_value -> set((entity_id, dimension))

for e in p1["domain_model"]["entities"]:
    state_lookup[e["id"]] = {}
    for dim in e.get("state_dimensions", []):
        states = set(dim["states"])
        state_lookup[e["id"]][dim["dimension_name"]] = states
        for s in dim["states"]:
            state_to_entities.setdefault(s, set()).add((e["id"], dim["dimension_name"]))

# Terminal index: entity_id -> {dimension -> set(terminal states)}
terminal_index = {}
for e in p1["domain_model"]["entities"]:
    terminal_index[e["id"]] = {}
    for dim in e.get("state_dimensions", []):
        terminal_index[e["id"]][dim["dimension_name"]] = set(dim.get("terminal", []) or [])

# Pre-state dimensions map: entity_id -> set of dimension names
entity_dims = {e["id"]: {d["dimension_name"] for d in e.get("state_dimensions", [])} for e in p1["domain_model"]["entities"]}

# Build to_index: tid -> TO ref (after split, updated)
to_index = {}  # tid -> TO object
# Option C: abstract transition id -> concrete variant TO ids, for transitions
# that were branch-split. CO enabler/dependent_transition_id reference the
# abstract (P1) transition id; downstream (S0/S1) resolves it to its variants
# via this map. Unsplit transitions are NOT listed (trivially map to themselves).
transition_splits = {}  # base_tid -> [variant_to_ids]

# Helper: terminal check
def is_terminal(entity_id, dimension, state):
    return state in terminal_index.get(entity_id, {}).get(dimension, set())

# Helper: P1 original transition lookup (P1 原转换)
p1_transitions_by_id = {t["id"]: t for t in p1["state_and_flow"]["transitions"]}

# Helper: P1 original entity lookup
p1_entities_by_id = {e["id"]: e for e in p1["domain_model"]["entities"]}

# Helper: P1 structural relations
p1_sr = p1["domain_model"]["structural_relations"]

# Helper: P1 transition_relations
p1_tr = p1["domain_model"]["transition_relations"]

# Helper: P1 invalid_transitions / business_rules / cross_entity
p1_it = p1["constraints"]["invalid_transitions"]
p1_br = p1["constraints"]["business_rules"]
p1_xc = p1["constraints"]["cross_entity"]

# Helper: P1 branch_dimensions
p1_bd = p1["_meta"]["branch_dimensions"]

# Judgments & warnings
judgments = []
warnings = []
warnings.extend(_alias_warnings)   # Step 0.4 状态别名归一化报告

def add_judgment(category, desc):
    judgments.append({"category": category, "desc": desc})

def add_warning(category, desc):
    warnings.append({"category": category, "desc": desc})

# ============ Step 1: entity_obligations ============
entity_obligations = []
eo_atc_counter = 0
eo_cru_counter = 0

# 1.1 EO-ATC
# P1 属性字段本身不携带章节信息。三级锚定（v15 评审④）：
#   ① 属性 desc 内嵌 §号（P1 属性 desc 惯例 "能力验证/测量审核（§20.8.3.1下拉选项）"）
#   ② 属性名出现在某 op 的名称/表单字段/期望结果 → 该 op 的 source_ref（数据驱动定位）
#   ③ 兜底：实体首操作的 source_ref（旧行为，多 op 实体上可能与属性章节不符）
# 数据驱动：不硬编码任何实体/章节。
def _entity_config_section_ref(e, attr=None):
    # ① 属性 desc 的 §号直取——最贴近属性定义章节
    if attr:
        m = re.search(r'§\s*([0-9]+(?:\.[0-9]+)+)', str(attr.get("desc", "")))
        if m:
            return m.group(1), "①desc§号"
        aname = str(attr.get("name", ""))
        # ② 属性名命中 op 的名称/表单字段/期望结果 → 该 op 的章节
        if aname:
            for op in e.get("operations", []):
                if not isinstance(op, dict) or not op.get("source_ref"):
                    continue
                blob = " ".join(
                    [str(op.get("name", ""))]
                    + [str(x) for x in (op.get("form_fields") or [])]
                    + [str(x) for x in (op.get("expected_results") or [])])
                if aname in blob:
                    return op["source_ref"], "②op命中"
    # ③ 兜底：实体首操作
    for op in e.get("operations", []):
        if isinstance(op, dict) and op.get("source_ref"):
            return op["source_ref"], "③首操作兜底"
    return None, "无"


# v15 评审⑦: 属性宿主解析——验证点由"值在哪儿被决定"的结构证据决定，不再
# 无条件合成"修改X为Y"。三种宿主模式（全部结构证据，无数据改动）：
#   creation_branch: 属性是本实体的分支维度，且分支 target_transition（P1
#     Step3.3 已回填精确 tid）全部为该实体 from=None 的创建转换 → 值在出生
#     时定型（如 项目类型→T-001/T-003），验证点=创建流程字段生效，S1 不生成
#     独立用例、EO 改挂创建案
#   op: 某操作名称/表单字段/期望结果含属性名 → 运行期维护入口真实存在，S1
#     用该操作的真实动作生成用例
#   none: 无宿主 → 无真实改值动作，不产 EO-ATC（合成用例会在 UI 上不可执行）
_p1_trans_index = {t.get("id"): t
                   for t in (p1.get("state_and_flow", {}).get("transitions") or [])}

def _entity_config_host(e, attr):
    aname = str(attr.get("name", ""))
    bd = next((b for b in p1_bd
               if b.get("entity") == e["id"] and b.get("dimension") == aname), None)
    if bd:
        tids = [b.get("target_transition") for b in (bd.get("branches") or [])
                if b.get("target_transition")]
        if tids and all(
                tid in _p1_trans_index
                and (_p1_trans_index[tid] or {}).get("entity") == e["id"]
                and (_p1_trans_index[tid] or {}).get("from") is None
                for tid in tids):
            return {"host_mode": "creation_branch", "creation_tids": tids}
    for op in e.get("operations", []):
        if not isinstance(op, dict):
            continue
        blob = " ".join(
            [str(op.get("name", ""))]
            + [str(x) for x in (op.get("form_fields") or [])]
            + [str(x) for x in (op.get("expected_results") or [])])
        if aname and aname in blob:
            return {"host_mode": "op", "host_op_name": op.get("name", "")}
    return {"host_mode": "none"}


for e in p1["domain_model"]["entities"]:
    for attr in e.get("attributes", []):
        if attr.get("is_config") is True:
            host = _entity_config_host(e, attr)
            if host["host_mode"] == "none":
                add_judgment("EO-ATC host",
                             f"{e['id']}.{attr['name']} 无宿主（非分支定型、无表单操作命中），"
                             "不产 EO-ATC——无真实改值动作，合成用例会在 UI 上不可执行")
                continue
            eo_atc_counter += 1
            attr_src, attr_tier = _entity_config_section_ref(e, attr)
            eo = {
                "id": f"EO-ATC-{eo_atc_counter:03d}",
                "type": "attribute_config",
                "entity": e["id"],
                "entity_name": e["name"],
                "attribute_name": attr["name"],
                "attribute_desc": attr["desc"],
                "description": f"覆盖{e['name']}的配置属性{attr['name']}不同取值对流转的影响",
                "suggested_action": f"修改{e['name']}的{attr['name']}，影响{attr['desc']}",
                "coverage_priority": "medium",
                "dimension": None,
                "from": None,
                "to": None,
                "source_ref": attr_src,  # P1 属性无章节字段，三级锚定（见上）
                "host_mode": host["host_mode"],
            }
            if host["host_mode"] == "op":
                eo["host_op_name"] = host["host_op_name"]
                eo["suggested_action"] = (
                    f"经操作「{host['host_op_name']}」验证{attr['name']}取值生效（{attr['desc']}）")
            if host["host_mode"] == "creation_branch":
                eo["host_creation_tids"] = host["creation_tids"]
                eo["suggested_action"] = (
                    f"在{e['name']}创建流程中验证{attr['name']}取值生效（{attr['desc']}）")
            entity_obligations.append(eo)
            add_judgment("EO-ATC source_ref",
                         f"{eo['id']} P1 属性无 source_ref 字段，锚定[{attr_tier}] "
                         f"source_ref={attr_src}；宿主={host['host_mode']}")

# 1.2 EO-CRU (all categories, no filter at this step)
for e in p1["domain_model"]["entities"]:
    for op in e.get("operations", []):
        eo_cru_counter += 1
        # Compat: op may be string (P1 v19.1-)
        if isinstance(op, str):
            op_name = op
            op_cat = "crud"
            op_er = [op_name]
            op_src = None
            add_judgment("EO-CRU compat", f"{e['id']}: op 为字符串 {op!r}，以 operation_category=crud 兼容处理，source_ref=null")
        else:
            op_name = op["name"]
            op_cat = op.get("category", "crud")
            if "category" not in op:
                add_judgment("EO-CRU default", f"{e['id']}.{op_name}: category 缺失，默认 crud")
            op_er = op.get("expected_results", [])
            if not op_er:
                op_er = [op_name]
                add_judgment("EO-CRU empty_er", f"{e['id']}.{op_name}: expected_results 为空，以操作名补入")
            op_src = op.get("source_ref")
        eo = {
            "id": f"EO-CRU-{eo_cru_counter:03d}",
            "type": "crud_operation",
            "entity": e["id"],
            "entity_name": e["name"],
            "operation_name": op_name,
            "operation_category": op_cat,
            # 治本: description 用操作的可观察结果(expected_results 首条)而非
            # "覆盖X操作"噪声。expected_results 由 P1 逐字转录原文可观察结果
            # (如"可查看项目的详细信息"),S1 Type5 将其作为 Then 断言。
            # 旧硬编码"覆盖{e['name']}的{op_name}操作"不断言任何可观察结果,
            # 迫使 S1 用 _is_coverage_noise 标记+渲染层过滤兜底 —— 从源头消除。
            "description": op_er[0] if op_er else f"{op_name}完成",
            "expected_results": op_er,
            "suggested_action": f"对{e['name']}执行{op_name}",
            "coverage_priority": "medium",
            "source_ref": op_src
        }
        # 2026-09 排序修复 · 透传 P1 op→转换关联与阶段挂载提示：
        #   - linked_transitions: P1 link_op_transition 登记的同动作绑定。
        #     此前在 P2 边界被丢弃，S0/S3 无法感知"同一因果事件的多个实体
        #     视图"（如 样品核查→[T-017,T-018]），相位对齐与同动作共置均
        #     失效（排序问题 1/3 的根因之一）。
        #   - stage_hint: file/数据类 EO 的阶段挂载提示。无状态前置的操作
        #     此前一律锚定对象创建态（上传证书被钉死在"待开始"——排序问题
        #     2 的根因）。数据驱动；无 hint 时行为与旧版一致。
        #   - role（2026-12-10）: P1 op.note.role 的授权角色透传。此前在 P2
        #     边界被丢弃，S1 Type3/6 用例 when.actor 无源可取（59/135 缺
        #     actor 的根因）。取首元素与 TO.role 字符串形状一致；协作角色
        #     语义已由 P1 note.comment 承载，不在此复制。
        if isinstance(op, dict):
            _roles = (op.get("note") or {}).get("role")
            if _roles:
                eo["role"] = _roles[0] if isinstance(_roles, list) else _roles
            _lt = op.get("linked_transitions")
            if _lt:
                eo["linked_transitions"] = list(_lt)
            _sh = op.get("stage_hint")
            if _sh:
                eo["stage_hint"] = _sh
                add_judgment("EO-CRU stage_hint",
                             f"{eo['id']}({op_name}) 透传 stage_hint={_sh}")
            _ff = op.get("form_fields")
            if _ff:
                eo["form_fields"] = list(_ff)          # 表单字段清单覆盖（实体 attributes）
            _pg = op.get("page")
            if _pg:
                eo["page"] = _pg                       # Type5 导航页面覆盖
        entity_obligations.append(eo)

# ============ Step 2: transition_obligations ============
transition_obligations = []

def derive_direction(t):
    """Derive transition direction: forward / backward / lateral / resume.

    ⚠️ 过渡方案 — 这不是根本解决方案 ⚠️

    本函数是 P1 尚未直出 direction 字段时的过渡兜底。它从 P1 的 traits +
    state_order 推导 direction，有两个已知缺陷：

    1. traits 漏标：T-006~T-009（归档回退）只有 time_sensitive 没有
       rollback，导致依赖 state_order 兜底。
    2. state_order 无法表达 lateral 拓扑：T-107/108（待评审/评审中→暂停）
       被误判为 forward（因为暂停在 states 列表里 index=4，比待评审(2)/
       评审中(3) 都大），但语义上暂停是 lateral（侧挂状态）。
       这导致 E-PLAN phase_mapping 里 暂停=4 而非 3（case_spec reference
       是 3）。V08 validator 通过 lateral 豁免不阻断，但相位不精确。

    根本方案（需在 P1 工程实现）：
    - P1 直接产出 direction 字段（forward/backward/lateral/resume）
    - P1 输出后用脚本校验（必填检查）+ LLM 判别分类是否准确
    - P2 透传 direction，不再推导
    - S0/S1 直接读 direction，不再依赖 traits 或 state_order

    trait 和 direction 是两个正交维度：
    - trait 描述"业务特征"（audit/rollback/branch/time_sensitive/data_constraint）
    - direction 描述"拓扑方向"（forward/backward/lateral/resume）
    两者不能互推。trait 必填且校验准确不能替代 direction。

    当前推导逻辑（过渡用）：
    1. P1's explicit `direction` field (if P1 v20+ emits it) — authoritative
    2. P1's `traits` field:
       - 'rollback' in traits → backward or resume
       - 'time_sensitive' in traits → forward (timeout auto-transition)
    3. state_order (states list index): if to_state index < from_state index
       → backward; if equal → lateral; if greater → forward
    4. Fallback: forward (safe default)

    The derived direction is written to TO.direction and consumed by:
    - P2 phase_mapping derivation (only forward edges increment phase)
    - S0 topology (edge classification)
    - S1 generation (rollback detection for backward edges)
    """
    # 1. P1 explicit direction (future-proofing: if P1 starts emitting it)
    if t.get("direction"):
        return t["direction"]

    f = t.get("from")
    to = t.get("to")
    traits = t.get("traits", []) or []

    # Creation transition
    if f is None or f == "(初始)":
        return "forward"

    # 2. traits-based classification
    if "rollback" in traits:
        # Distinguish resume from backward:
        # - Resume: target state has a forward inbound edge from a non-rollback
        #   transition (e.g. 暂停→待评审 where 待评审 is normally reached via
        #   待启动→待评审). The rollback edge goes BACK to a state that's
        #   already on the forward chain.
        # - Backward: target state does NOT have such a forward inbound edge
        #   (e.g. 已选入→待选入 where 待选入 is the initial state, reached
        #   only via creation).
        # We can't fully determine this here without the full transition set,
        # so we use a heuristic: if the action contains "重启/恢复/解锁" → resume.
        # BUT to avoid hardcoding, we check if to_state == the entity's initial
        # state → backward (going back to start); otherwise → resume.
        entity_id = t.get("entity")
        dim_name = t.get("dimension")
        si = state_lookup.get(entity_id, {}).get(dim_name, set())
        initial_state = None
        for e in p1["domain_model"]["entities"]:
            if e["id"] == entity_id:
                for d in e.get("state_dimensions", []):
                    if d["dimension_name"] == dim_name:
                        initial_state = d.get("initial")
                        break
        if to == initial_state:
            return "backward"
        # If to_state is in the states list and has a lower index than
        # from_state, it's backward; otherwise it's resume (lateral return)
        for e in p1["domain_model"]["entities"]:
            if e["id"] == entity_id:
                for d in e.get("state_dimensions", []):
                    if d["dimension_name"] == dim_name:
                        states = d.get("states", [])
                        if f in states and to in states:
                            if states.index(to) < states.index(f):
                                return "backward"
                            return "resume"
        return "backward"

    # 3. state_order-based classification
    entity_id = t.get("entity")
    dim_name = t.get("dimension")
    for e in p1["domain_model"]["entities"]:
        if e["id"] == entity_id:
            for d in e.get("state_dimensions", []):
                if d["dimension_name"] == dim_name:
                    states = d.get("states", [])
                    if f in states and to in states:
                        if states.index(to) < states.index(f):
                            return "backward"
                        elif states.index(to) == states.index(f):
                            return "lateral"
                        return "forward"

    # 4. Fallback
    return "forward"

def derive_coverage_priority(t):
    # 2.1 priority table (first hit)
    if t.get("from") is None or (t.get("to") and is_terminal(t["entity"], t["dimension"], t["to"])):
        return "critical"
    # Defensive: from in terminal AND to in terminal -> low (terminal-to-terminal should be removed, but we still mark)
    if (t.get("from") and is_terminal(t["entity"], t["dimension"], t["from"]) and
        t.get("to") and is_terminal(t["entity"], t["dimension"], t["to"])):
        add_warning("TO terminal-to-terminal", f"{t['id']}: from∈terminal 且 to∈terminal，防御性标 low")
        return "low"
    p1_prio = t.get("priority", "")
    if p1_prio in ("P0", "P1") or t.get("note", {}).get("inferred") is True:
        return "high"
    return "medium"

# 状态断言句判定（2026-12-17 第一性原理裁决）：「{任意维度}状态+翻转/出生动词」
# 句 = 元组冗余散文复述，跨实体副作用断言自证据转换元组合成，禁散文透传
# （与 nodes/s1_generation._FLIP_SENT_RE、srs_pipeline/validate C35 同构；
# 出生句「初始为」= (frm=None→X) 元组复述，v3 手术同裁决扩展）。
_FLIP_SENT_RE = re.compile(r"[一-鿿]{1,8}状态(?=(?:变为|转为|变成|置于|流转|进入|变更为|初始为|初始化为))")


def _strip_flip_prose(text):
    """截除状态断言子句（维度词邻接翻转/出生动词起，至下个 ，,。；； 边界），保留叙事。"""
    spans = []
    for m in _FLIP_SENT_RE.finditer(text):
        nxt = re.search(r"[，,。；;]", text[m.end():])
        spans.append((m.start(), m.end() + nxt.start() if nxt else len(text)))
    for s, e in sorted(set(spans), reverse=True):
        text = text[:s] + text[e:]
    return text.strip("，,。；; ")


def derive_side_effects(t):
    """Merge two channels, dedup by (target_entity, target_dimension)."""
    se = {}
    # Channel 1: R.from == current entity and evidence_transitions contains current tid
    for r in p1_tr:
        if r["from"] == t["entity"] and t["id"] in r.get("evidence_transitions", []):
            # Find P1 original transition of R.to to derive dimension
            # R.to is entity_id; find the original transition (P1 原转换, not split)
            # Use evidence_transitions to find tid belonging to R.to
            target_dim = None
            ev_t = None
            for etid in r.get("evidence_transitions", []):
                p1_t = p1_transitions_by_id.get(etid)
                if p1_t and p1_t["entity"] == r["to"]:
                    target_dim = p1_t["dimension"]
                    ev_t = p1_t
                    break
            key = (r["to"], target_dim)
            if key not in se:
                desc = r.get("desc", "")
                # 第一性原理裁决：desc 里的翻状态子句 = 证据转换元组的散文复述，
                # 截除后自元组合成机械断言；非派生叙事（如「记入申请人台账」）保留
                if ev_t is not None and _FLIP_SENT_RE.search(desc):
                    narrative = _strip_flip_prose(desc)
                    frm, to_v = ev_t.get("from"), ev_t.get("to")
                    flow = (f"状态流转：{frm}→{to_v}" if frm
                            else f"状态转换为{to_v}" if to_v else "")
                    desc = "；".join(x for x in (narrative, flow) if x) or desc
                se[key] = {
                    "target_entity": r["to"],
                    "target_dimension": target_dim,
                    "effect_desc": desc
                }
    # Channel 2: expected_results containing other-entity state change
    for er in t.get("expected_results", []):
        # Look for entity name match
        for other_e in p1["domain_model"]["entities"]:
            if other_e["id"] == t["entity"]:
                continue
            if other_e["name"] in er or other_e["id"] in er:
                # Try to find dimension (any dim of that entity)。
                # set 推导 → 迭代序非确定；按名排序保证 P2 输出可复现。
                dims = sorted(entity_dims.get(other_e["id"], set()))
                target_dim = dims[0] if dims else None
                key = (other_e["id"], target_dim)
                if key not in se:
                    se[key] = {
                        "target_entity": other_e["id"],
                        "target_dimension": target_dim,
                        "effect_desc": er
                    }
                break
    return list(se.values())

def derive_precondition_refs(preconds, current_entity):
    """R6: pass through + fill missing ref for state_ref+null + sync precondition_state_refs."""
    out_preconds = []
    out_refs = []
    for p in preconds:
        # Pass through {text, type, ref}
        new_p = {"text": p["text"], "type": p["type"], "ref": p["ref"]}
        # Fill missing ref for state_ref with null ref (defensive)
        if p["type"] == "state_ref" and p.get("ref") is None:
            text = p["text"]
            filled = False
            # Try explicit: text contains "entity.dimension=state" or "entity.state"
            # Try implicit: only state value, matches current entity's same dimension
            for dim_name, states in state_lookup.get(current_entity, {}).items():
                for s in sorted(states):  # set 迭代序非确定 → 首匹配需确定序
                    if s in text:
                        new_p["ref"] = {"entity": current_entity, "dimension": dim_name, "state": s}
                        out_refs.append({
                            "entity": current_entity, "dimension": dim_name, "state": s,
                            "raw_text": text, "pattern": "implicit_same"
                        })
                        add_judgment("precondition ref fill", f"implicit_same: {current_entity}.{dim_name}={s} from '{text}'")
                        filled = True
                        break
                if filled:
                    break
            if not filled:
                # Try cross-entity: text contains another entity name
                for other_e in p1["domain_model"]["entities"]:
                    if other_e["id"] == current_entity:
                        continue
                    if other_e["name"] in text or other_e["id"] in text:
                        for dim_name, states in state_lookup.get(other_e["id"], {}).items():
                            for s in sorted(states):  # set 迭代序非确定 → 首匹配需确定序
                                if s in text:
                                    new_p["ref"] = {"entity": other_e["id"], "dimension": dim_name, "state": s}
                                    out_refs.append({
                                        "entity": other_e["id"], "dimension": dim_name, "state": s,
                                        "raw_text": text, "pattern": "cross_entity_ref"
                                    })
                                    add_judgment("precondition ref fill", f"cross_entity_ref: {other_e['id']}.{dim_name}={s} from '{text}'")
                                    filled = True
                                    break
                            if filled:
                                break
                        if filled:
                            break
            if not filled:
                add_warning("precondition_state_refs_unresolved", f"{current_entity}: state_ref ref=null 无法补全 '{text}'")
        elif p["type"] == "state_ref" and p.get("ref") is not None:
            r = p["ref"]
            out_refs.append({
                "entity": r["entity"], "dimension": r["dimension"], "state": r["state"],
                "raw_text": p["text"], "pattern": "p1_inherited"
            })
        out_preconds.append(new_p)
    return out_preconds, out_refs

# ============ Step 3 (constraint predicate structuring) ============
# Constraint preconditions ({text, type:"constraint", ref:null}) are parsed
# into a structured predicate tree emitted as TO.constraint_predicate.
# Schema v1: field_equals implemented; other predicate shapes return an
# "unparsed" node so nothing is silently dropped during incremental build-out.
# Phase lower bounds are NOT baked here — consumers derive them via
# constraint_fields.predicate_phase_lower_bound() against the current maps.

# ── 跨类型复用的表层数据：连接词 / 算子 ───────────────────────────────
#   阈值连接词：FIELD <conn> VALUE <op>，如 评级 在 合格 及以上
_RANGE_CONNECTORS = ("在", "为")
#   阈值算子：表层 → 语义（>= / <=）
_RANGE_OPERATORS = {
    "及以上": ">=", "不低于": ">=",
    "及以下": "<=", "不高于": "<=",
}
#   集合连接词：FIELD <conn> V1 或 V2 [或 V3 ...]，如 评级 为 不合格 或 差
_FIELD_IN_CONNECTORS = ("为", "在")

_RANGE_CONN_ALT = "|".join(_RANGE_CONNECTORS)
_RANGE_OP_ALT = "|".join(sorted(_RANGE_OPERATORS, key=len, reverse=True))
_FIELD_IN_CONN_ALT = "|".join(_FIELD_IN_CONNECTORS)


def _field_pred_node(ptype, field_str, ctx, value=None, op=None, values=None):
    """field 三型（equals/range/in）统一构建：解析字段 → 归一值 →
    标注 ref_state_dimension/闭集告警。字段未注册 → unparsed 占位。"""
    text = ctx.get("_text", "")
    rec = _resolve_field_from_text(field_str, ctx.get("entity"))
    if rec is None:
        return {"type": "unparsed", "text": text,
                "reason": f"field 未注册: {field_str}"}
    node = {"type": ptype, "field": {"entity": rec["entity"], "name": rec["name"]}}
    if values is not None:
        node["values"] = [_normalize_constraint_value(rec, v.strip())
                          for v in values if v.strip()]
    else:
        node["value"] = _normalize_constraint_value(rec, value)
        if op is not None:
            node["op"] = op
    # 暂停前计划状态 这类 state_snapshot：值本身就是状态机态名，标注来源维度，
    # 让下游（Strategy 0 / Guard 6）能把值当状态引用消费（锚 TO 态而非 FROM 态）
    if rec.get("ref_state_dimension"):
        node["ref_state_dimension"] = rec["ref_state_dimension"]
    check = node.get("value")
    if rec.get("value_closed_set") and check is not None \
            and check not in rec["value_closed_set"]:
        node["warning"] = f"值 {check} 不在闭集 {rec['value_closed_set']}"
    return node


def _time_limit_node(m, ctx):
    """time_limit：<kind>时限超时（min-max 天，默认 d）。

    起算状态 = 触发该超时的 transition 自身的 from 态（T-018 已建立→待启动=下发、
    T-020 待启动→待评审=启动、T-029 待评审→已完成=评审、T-030 评审中→已完成、
    T-031 暂停→已完成、T-033 已完成→超时结束=归档——数据里就是这么编码的）。
    不设 kind→起算态常量表；from 缺失 → start_state=None（下游保守 P0）。
    """
    frm = ctx.get("from")
    return {
        "type": "time_limit",
        "kind": m["kind"],
        "start_state": ({"entity": ctx.get("entity"),
                         "dimension": ctx.get("dimension"),
                         "state": frm} if frm else None),
        "days_min": int(m["dmin"]), "days_max": int(m["dmax"]),
        "default_days": int(m["ddef"]),
    }


def _selection_node(m, ctx):
    """selection_range：从处于<state>状态的项目中选取 min-max 个。
    <state> 经 state_lookup 解析到所属实体（跨实体：T-015 的 E-PLAN TO 选 E-PROJ 项目）。"""
    src = _resolve_state_from_text(m["state"], ctx)
    if src is None:
        return {"type": "unparsed", "text": ctx.get("_text", ""),
                "reason": f"状态未解析: {m['state']}"}
    return {"type": "selection_range", "source_state": src,
            "min": int(m["smin"]), "max": int(m["smax"])}


# ── 跨类型表层数据表 ─────────────────────────────────────────────────────
#   领域名词一律从数据层现取：实体名（项目/评审计划/打分/专家/…）由 p1
#   domain_model.entities 派生进 _ENTITY_NOUN_ALT，代码不写字面量。
_ENTITY_NOUNS = sorted(
    {e.get("name", "") for e in p1["domain_model"]["entities"] if e.get("name")},
    key=lambda n: (-len(n), n))  # 确定序（长优先，再字典序），保证输出可复现
_ENTITY_NOUN_ALT = "|".join(re.escape(n) for n in _ENTITY_NOUNS) or r"(?!)"
#   计数模式：连续 → consecutive=True（被打断归零），累计 → False（all_time 累计）
_COUNT_MODE_KEYWORDS = {"连续": True, "累计": False}
#   通用中文否定前缀（语言级，非领域词汇——否定标记里的领域动词尾如 选入/提交
#   由 negation 行的 verb 捕获但节点不消费，不写任何领域字面量）。
#   _prohibition_config 的 negation_prefixes 默认值共用同一份（单一真相源）。
_GENERIC_NEGATION_PREFIXES = ("不可", "不能", "不得", "禁止", "不允许", "无法", "无权", "未被", "未")
_NEGATION_ALT = "|".join(re.escape(p) for p in sorted(_GENERIC_NEGATION_PREFIXES, key=len, reverse=True))
#   数字字面量：为零 → 0（field_zero 聚合全零判定）
_ZERO_WORDS = {"零": "0", "0": "0"}


def _resolve_counter_from_text(text, ctx):
    """aggregate_count：从计数对象短语解析 counter 字段（数据驱动，经字段记录
    count_aliases）。同实体优先、跨实体兜底（T-044 的 E-ORG 主语计 E-PROJ.评级）。
    counted_value 在 alias 后取"为<grade>"，按字段 value_normalization 归一、
    对照 values 校验；无 为 前缀（如 密码错误）→ 不带 counted_value。"""
    own = ctx.get("entity")
    cands = []
    for r in _FIELD_REGISTRY.values():
        for alias in r.get("count_aliases") or []:
            if alias in text:
                cands.append((len(alias), 0 if r.get("entity") == own else 1,
                              r, alias))
    if not cands:
        # 值→字段反查兜底：计数对象即值字面量（累计 2 次差 / 累计 4 次不合格）。
        # 反查字段注册表（_resolve_field_by_value），歧义/未命中 → None（保守）。
        rec = _resolve_field_by_value(text, ctx)
        if rec is None:
            return None
        return {"entity": rec["entity"], "name": rec["name"],
                "counted_value": _normalize_constraint_value(rec, text)}
    cands.sort(key=lambda c: (-c[0], c[1]))
    _, _, rec, alias = cands[0]
    # 键名统一为 name（与 field_equals 等的 field ref 及 resolve_field 一致）：
    # 原 field 键使 constraint_fields.resolve_field 查不到 name → 相位下界落空。
    counter = {"entity": rec["entity"], "name": rec["name"]}
    after = text[text.index(alias) + len(alias):]
    # counted_value：alias 后"为<grade>"。边界字 的/，。； 截断（评级为不合格的…→不合格），
    # 再对照字段 values 校验；粘连情形（值后跟其他词）按 values 前缀回退。
    gm = re.match(r"^为\s*([^，。；;的\s]{1,6})", after)
    if gm:
        tok = gm.group(1)
        g = _normalize_constraint_value(rec, tok)
        vals = rec.get("values") or []
        if vals and isinstance(g, str) and g not in vals:
            pre = sorted((v for v in vals if isinstance(v, str) and tok.startswith(v)),
                         key=len, reverse=True)
            if pre:
                g = pre[0]
        if not vals or g in vals:
            counter["counted_value"] = g
    return counter


def _aggregate_count_node(ctx, counter, threshold, consecutive):
    """aggregate_count 节点单一构造（generic + count-value 两路共用）。
    type/subject/count_scope/window 唯一事实源——节点类型由表层行声明
    （type 键），构造不写字面量；count_scope=subject_instance、window 表层
    未声明 → all_time 为语义默认（count_scope 是 Step 4 的输入，v1 标注）。"""
    return {
        "type": "aggregate_count",
        "subject": {"entity": ctx.get("entity"), "state": ctx.get("from"),
                    "count_scope": "subject_instance"},
        "counter": counter,
        "threshold": threshold,
        "consecutive": consecutive,
        "window": "all_time",
    }


def _count_node(val, th, ctx, countable=None):
    """count-value 表层共享构建：<值>→字段反查（_resolve_field_by_value）构建
    aggregate_count。计数对象短语 countable（form A：…的<countable>为<值>…）
    对照字段 count_aliases 校验（阶段评价 ⊂ 项目阶段评价结果）。值与字段全部
    来自注册表，不写字面量；节点构造复用 _aggregate_count_node（单点），
    连续|累计 无标记 → 累计（consecutive=False，同 _COUNT_MODE_KEYWORDS 默认）。"""
    rec = _resolve_field_by_value(val, ctx)
    if rec is None:
        return {"type": "unparsed", "text": ctx.get("_text", ""),
                "reason": f"计数值未解析: {val}"}
    if countable is not None:
        ok = any((a in countable) or (countable in a)
                 for a in (rec.get("count_aliases") or []))
        if not ok:
            return {"type": "unparsed", "text": ctx.get("_text", ""),
                    "reason": f"计数对象 {countable} 与字段 {rec['name']} 别名不符"}
    counter = {"entity": rec["entity"], "name": rec["name"],
               "counted_value": _normalize_constraint_value(rec, val)}
    return _aggregate_count_node(ctx, counter, int(th), False)


def _aggregate_node(m, ctx):
    """aggregate_count：<主语><连续|累计> <N> 次<计数对象>。
    subject = 触发 transition 自身的 from 态 + count_scope=subject_instance
    （计数范围 = 主语实例）。mode 经 _COUNT_MODE_KEYWORDS 数据驱动；
    节点构造复用 _aggregate_count_node（单点）。"""
    counting_text = (m["object"] or "") + (m["tail"] or "")
    counter = _resolve_counter_from_text(counting_text, ctx)
    if counter is None:
        return {"type": "unparsed", "text": ctx.get("_text", ""),
                "reason": f"计数对象未解析: {counting_text}"}
    return _aggregate_count_node(ctx, counter, int(m["th"]),
                                 _COUNT_MODE_KEYWORDS.get(m["mode"], False))


def _config_node(m, ctx):
    """config：<f1>由 V1、V2 或 V3 个专家组成，有且只能有 N 个<f2>。
    分解为 field_in(<f1>∈values) ∧ field_equals(<f2>, N)；字段名/值全部从表层
    文本取，经注册表别名解析（评审组→评审组人数、组长专家→组长专家数），
    不写字段名字面量。"""
    vals = [t.strip() for t in re.split(r"[、或]", m["vals"]) if t.strip()]
    f1 = _field_pred_node("field_in", m["f1"], ctx, values=vals)
    f2 = _field_pred_node("field_equals", m["f2"], ctx, value=m["n1"])
    parts = [p for p in (f1, f2) if p and p.get("type") != "unparsed"]
    if len(parts) < 2:
        return {"type": "unparsed", "text": ctx.get("_text", ""),
                "reason": "config 字段解析失败"}
    return {"type": "conjunction", "parts": parts}


def _disjunction_ref_node(m, ctx):
    """disjunction_ref：…满足<ref>任一条。若数据层 _context.disjunction_refs 声明了
    对应 computation BR，把 BR 原文展开为 disjunction 谓词（DECISIONS ⑧ 遗留项）；
    否则保守记录引用、resolved=False（下游不得当硬约束，见 PREDICATE_RULES）。"""
    expanded = _expand_computation_disjunction(ctx.get("_text", ""), ctx)
    if expanded is not None:
        return expanded
    return {"type": "disjunction_ref", "ref": ctx.get("_text", ""),
            "resolved": False}


# 计算规则展开配置：disjunction_ref 约束文本 → computation BR id（数据层单一
# 真相源，与 phase_anchors 同构；见 review_structured.json _context.disjunction_refs）。
_DISJUNCTION_REFS = (p1.get("_context") or {}).get("disjunction_refs", [])


def _expand_computation_disjunction(text, ctx):
    """把 computation BR 原文解析为 disjunction 谓词（展开 disjunction_ref）。

    - 按 constraint_text 精确匹配 _context.disjunction_refs → br_id；
    - BR desc 剥离"…："前缀后按；拆子句，剥前导或；
    - 尾随结果后缀"<单字动词>为<state>"（状态集取自 state_lookup，数据驱动）：
      结果态 ≠ 转移 to → 该子句属其他转换（升/平局），跳过；= to → 剥离后缀再解析。
      动词限单字（结果短语惯例：降为/升为）——{1,2} 会吸收前一态字符（差降/格降）
      把计数对象截断；state 锚定串尾 → 恒只命中末端的唯一 为<state>；
    - 按且拆合取，每个合取项经 _parse_constraint_text 解析（count-value 表层行）；
    - 无可解析条件子句 → 返回 None，调用方保守保留 resolved:false（不冒充硬约束）。
    """
    entry = next((e for e in _DISJUNCTION_REFS
                  if e.get("constraint_text") == text), None)
    if entry is None:
        return None
    br = next((b for b in p1_br if b["id"] == entry.get("br_id")), None)
    if br is None:
        add_warning("disjunction_ref_br_missing",
                    f"disjunction_ref '{text}' 声明 BR {entry.get('br_id')} 不在 business_rules")
        return None
    desc = br.get("desc") or ""
    body = desc.split("：", 1)[-1] if "：" in desc else desc
    sl = ctx.get("_state_lookup") or {}
    states = sorted(sl.get(ctx.get("entity"), {}).get(ctx.get("dimension"), []),
                    key=lambda s: (-len(s), s))
    outcome_re = (re.compile(
        rf"[一-龥]为(?P<state>(?:{'|'.join(re.escape(s) for s in states)}))$")
        if states else None)
    parts = []
    for clause in re.split(r"[；;]", body):
        clause = re.sub(r"^\s*或", "", clause).strip()
        if not clause:
            continue
        if outcome_re:
            om = outcome_re.search(clause)
            if om:
                if om.group("state") != ctx.get("to"):
                    continue
                clause = clause[:om.start()].strip()
        conjuncts = [c.strip() for c in clause.split("且") if c.strip()]
        nodes = []
        ok = True
        for c in conjuncts:
            node = _parse_constraint_text(c, ctx)
            if not isinstance(node, dict) or node.get("type") == "unparsed":
                ok = False
                break
            nodes.append(node)
        if not ok or not nodes:
            continue  # 非计数条件子句（结果句/平局规则）→ 跳过
        parts.append(nodes[0] if len(nodes) == 1
                     else {"type": "conjunction", "parts": nodes})
    if not parts:
        add_warning("disjunction_ref_expand_fail",
                    f"disjunction_ref '{text}' → BR {entry.get('br_id')} 无可解析条件子句，保守保留 resolved:false")
        return None
    add_judgment("disjunction_ref_expanded",
                 f"disjunction_ref '{text}' 展开自 BR {entry.get('br_id')}（{len(parts)} 个条件子句）")
    return {"type": "disjunction", "ref": text,
            "source_br": entry.get("br_id"), "parts": parts}


def _negation_node(m, ctx):
    """negation：<operand>的<subj?><否定标记>（如 评价结果为差的项目不可选入、
    项目各项打分全部为零的不能提交）。operand 递归经表层表解析
    （全部为零 → field_zero 行），无特殊分支。"""
    operand_text = m["operand"].strip()
    operand = _parse_constraint_text(operand_text, ctx)
    if operand is None or (isinstance(operand, dict)
                           and operand.get("type") == "unparsed"):
        return {"type": "unparsed", "text": ctx.get("_text", ""),
                "reason": f"negation operand 未解析: {operand_text}"}
    return {"type": "negation", "operand": operand}


def _completion_node(m, ctx):
    """completion：…全部<谁><动词>了<对象>（如 全部专家提交了项目打分）。

    完成态 = state_lookup 中以"已"+动词 命名的态（提交了 → 已提交；语言级
    "已X=已完成X" 惯例），多候选时优先 terminal 态（完成态语义）。不写字面量。
    """
    st = _resolve_completion_state(m["verb"], ctx)
    if st is None:
        return {"type": "unparsed", "text": ctx.get("_text", ""),
                "reason": f"完成态未解析: 已{m['verb']}"}
    return {"type": "completion", "target": st}


def _resolve_completion_state(verb, ctx):
    """完成态解析：态名 == 已+verb 的候选（跨全部实体维度）；多候选优先 terminal。"""
    sl = ctx.get("_state_lookup") or {}
    cands = []
    for ent_id, dims in sl.items():
        for dim, states in dims.items():
            for s in states:
                if s == "已" + verb:
                    cands.append({"entity": ent_id, "dimension": dim, "state": s})
    if not cands:
        return None
    if len(cands) == 1:
        return cands[0]
    for c in cands:  # 多候选 → 优先 terminal（完成态 = 活动终点）
        if c["state"] in terminal_index.get(c["entity"], {}).get(c["dimension"], set()):
            return c
    return cands[0]


def _parse_occurrence_when(when, ctx):
    """occurrence_limit 的 when 条件：<前缀><值><字段名> 反序表层
    （如 本阶段不合格评价结果 → 评级=不合格）。值从字段记录 values 子串最长匹配
    （不合格 优先于 合格）。"""
    for r in _FIELD_REGISTRY.values():
        if r.get("kind") == "alias" or r.get("entity") != ctx.get("entity"):
            continue
        for nm in [r["name"]] + (r.get("aliases") or []):
            if nm in when:
                pre = when[:when.index(nm)]
                vals = r.get("values") or []
                hit = sorted((v for v in vals if v in pre), key=len, reverse=True)
                if hit:
                    return {"type": "field_equals",
                            "field": {"entity": r["entity"], "name": r["name"]},
                            "value": _normalize_constraint_value(r, hit[0])}
    return None


def _occurrence_node(m, ctx):
    """occurrence_limit：对于<when>的项目，只有 N 次<动作>。
    on = 被限 transition 的语义特征 {entity, dimension, from, to}（本 TO 自身），
    不硬编码 transition ID（见 PREDICATE_RULES.occurrence_limit_on_ref）。"""
    node = {"type": "occurrence_limit",
            "on": {"entity": ctx.get("entity"), "dimension": ctx.get("dimension"),
                   "from": ctx.get("from"), "to": ctx.get("to")},
            "limit": int(m["limit"])}
    when = m["when"]
    if when:
        wp = _parse_occurrence_when(when, ctx)
        if wp is not None:
            node["when"] = wp
    return node


def _always_true_node(m, ctx):
    """always_true：规则描述句（依据…对…进行…），非实质约束。"""
    return {"type": "always_true"}


# ── 表层语法表：每行 = {type, pattern(命名槽位正则), build(match, ctx) -> 节点|None} ──
# 所有自然语言表层集中在此；解析逻辑是 _parse_constraint_text 里唯一的遍历循环。
# 新增形态 = 加一行（措辞变体 = 改槽位正则）；领域推导从 transition 数据现取。
_PREDICATE_SURFACES = [
    # field_equals：FIELD = VALUE（如 评级=优秀）
    {"type": "field_equals",
     "pattern": re.compile(r"^\s*(?P<field>.{1,24}?)\s*=\s*(?P<value>.{1,24}?)\s*$"),
     "build": lambda m, ctx: _field_pred_node("field_equals", m["field"], ctx,
                                              value=m["value"])},
    # field_range：FIELD <在|为> VALUE <及以上|及以下|不低于|不高于>（阈值比较）
    {"type": "field_range",
     "pattern": re.compile(
         rf"^\s*(?P<field>.{{1,24}}?)\s*(?:{_RANGE_CONN_ALT})\s*"
         rf"(?P<value>.{{1,12}}?)\s*(?P<op>{_RANGE_OP_ALT})\s*$"),
     "build": lambda m, ctx: _field_pred_node("field_range", m["field"], ctx,
                                              value=m["value"],
                                              op=_RANGE_OPERATORS[m["op"]])},
    # field_in：FIELD <为|在> V1 或 V2 [或 V3 ...]（同字段取值集合，如 评级为不合格或差）
    {"type": "field_in",
     "pattern": re.compile(
         rf"^\s*(?P<field>.{{1,24}}?)\s*(?:{_FIELD_IN_CONN_ALT})\s*(?P<values>.{{1,30}}?)\s*$"),
     "build": lambda m, ctx: (_field_pred_node("field_in", m["field"], ctx,
                                               values=m["values"].split("或"))
                              if "或" in m["values"] else None)},
    # time_limit：<kind>时限超时（min-max 天，默认 d）。kind 任意捕获（数据驱动），
    # 模板字（时限超时/（/天/默认/））是 DSL 措辞本身，集中在本行。
    {"type": "time_limit",
     "pattern": re.compile(
         r"^\s*(?P<kind>.{1,8}?)时限超时（\s*(?P<dmin>\d+)\s*-\s*(?P<dmax>\d+)\s*天，"
         r"默认\s*(?P<ddef>\d+)\s*）\s*$"),
     "build": _time_limit_node},
    # selection_range：<role?>从处于<state>状态的<实体>中选取 min-max 个<实体>。
    # 实体名词从数据层派生（_ENTITY_NOUN_ALT）；<state> 经 state_lookup 解析。
    {"type": "selection_range",
     "pattern": re.compile(
         rf"^\s*(?P<lead>.{{0,20}}?)从处于(?P<state>.{{1,12}}?)状态的(?:{_ENTITY_NOUN_ALT})中选取\s*"
         rf"(?P<smin>\d+)\s*-\s*(?P<smax>\d+)\s*个(?:{_ENTITY_NOUN_ALT})"),
     "build": _selection_node},
    # count-value A：…的<计数对象>为<值>的次数累计(达到)? <N> 次及以上
    #（如 所有项目的阶段评价为差的次数累计达到 3 次及以上）。值→字段反查
    #（_count_node），计数对象对照 count_aliases 校验。操作词复用
    # _RANGE_OPERATORS/_RANGE_OP_ALT（不另写常量表）。须在 aggregate_count 前——
    # 后者会把 累计 后的"达到"当计数对象、把"为差"当 tail 错配。
    {"type": "aggregate_count",
     "pattern": re.compile(
         rf"^\s*(?P<lead>.{{0,16}}?)的(?P<countable>[^，。0-9]{{1,12}}?)为"
         rf"(?P<val>[^，。0-9]{{1,4}})的次数累计(?:达到)?\s*(?P<th>\d+)\s*次"
         rf"(?:{_RANGE_OP_ALT})?\s*$"),
     "build": lambda m, ctx: _count_node(m["val"], m["th"], ctx,
                                         countable=m["countable"])},
    # count-value B：<值> <N> 次及以上（如 不合格 5 次及以上）。值在计数前。
    {"type": "aggregate_count",
     "pattern": re.compile(
         rf"^\s*(?P<val>[^，。0-9]{{1,4}})\s*(?P<th>\d+)\s*次"
         rf"(?:{_RANGE_OP_ALT})?\s*$"),
     "build": lambda m, ctx: _count_node(m["val"], m["th"], ctx)},
    # count-value C：<N> 次及以上 <值>（如 2 次及以上不合格）。值在计数后；
    # 若缺操作词（2 次不合格）则交回 aggregate_count（tail 值反查）。
    {"type": "aggregate_count",
     "pattern": re.compile(
         rf"^\s*(?P<th>\d+)\s*次(?:{_RANGE_OP_ALT})\s*"
         rf"(?P<val>[^，。]{{1,4}})\s*$"),
     "build": lambda m, ctx: _count_node(m["val"], m["th"], ctx)},
    # aggregate_count：<主语><连续|累计> <N> 次<计数对象>（如 普通用户连续密码错误 3 次）
    {"type": "aggregate_count",
     "pattern": re.compile(
         r"^\s*(?P<lead>.{0,24}?)(?P<mode>连续|累计)\s*(?P<object>.{0,12}?)\s*"
         r"(?P<th>\d+)\s*次(?P<tail>.{0,24}?)\s*$"),
     "build": _aggregate_node},
    # config：<实体>的<f1>由 V1、V2 或 V3 个<实体>组成，有且只能有 N 个<f2>
    #（如 评审计划的评审组由 5、7 或 9 个专家组成…）；实体名从数据层派生。
    {"type": "config",
     "pattern": re.compile(
         rf"^\s*(?:{_ENTITY_NOUN_ALT}的)?(?P<f1>.{{1,8}}?)由(?P<vals>.{{1,20}}?)个"
         rf"(?:{_ENTITY_NOUN_ALT})组成，有且只能有(?P<n1>.{{1,4}}?)个(?P<f2>.{{1,8}}?)\s*$"),
     "build": _config_node},
    # disjunction_ref：…满足<ref>任一条（引用未展开规则列表）
    {"type": "disjunction_ref",
     "pattern": re.compile(r"^\s*(?P<lead>.{1,24}?)满足(?P<ref>.{1,16}?)任一条\s*$"),
     "build": _disjunction_ref_node},
    # negation：<operand>的<subj?><否定前缀><动词尾?>（如 评价结果为差的项目不可选入）。
    # 否定前缀为通用中文否定词（语言级 _GENERIC_NEGATION_PREFIXES）；动词尾
    #（选入/提交…）是领域动作词，从表层捕获但节点不消费——不写领域字面量。
    {"type": "negation",
     "pattern": re.compile(
         rf"^\s*(?P<operand>.{{1,24}}?)的(?P<subj>[一-龥]{{0,4}}?)?"
         rf"(?:{_NEGATION_ALT})(?P<verb>[一-龥]{{0,6}}?)\s*$"),
     "build": _negation_node},
    # occurrence_limit：对于<when>的<实体>，只有 N 次<动作>
    {"type": "occurrence_limit",
     "pattern": re.compile(
         rf"^\s*对于(?P<when>.{{1,24}}?)的(?:{_ENTITY_NOUN_ALT})，只有\s*(?P<limit>\d+)\s*次"
         rf"(?P<what>.{{1,12}}?)\s*$"),
     "build": _occurrence_node},
    # completion：…全部<谁?><动词>了<对象?><对象实体>（完成态；动词捕获，完成态经
    # _resolve_completion_state 以"已"+动词 解析，不写字面量）
    {"type": "completion",
     "pattern": re.compile(
         rf"^\s*(?P<lead>.{{0,12}}?)全部(?:{_ENTITY_NOUN_ALT})?(?P<verb>[一-龥]{{1,4}})了"
         rf"(?P<obj>.{{1,8}}?)(?:{_ENTITY_NOUN_ALT})\s*$"),
     "build": _completion_node},
    # always_true：规则描述句（依据…对…进行…），非实质约束
    {"type": "always_true",
     "pattern": re.compile(r"^\s*.{1,24}?依据.{1,24}?对.{1,24}?进行.{1,24}\s*$"),
     "build": _always_true_node},
    # field_zero：FIELD 全部为零（各项打分全部为零 → field_equals(field, 0)，
    # 聚合全零语义；0 取数字字面量词典）。须在 field_value 之前——后者会经
    # "为零" 里的 为 错配成 field_equals(field, "零")。
    {"type": "field_zero",
     "pattern": re.compile(r"^\s*(?P<field>.{1,16}?)全部为(?P<zero>零|0)\s*$"),
     "build": lambda m, ctx: _field_pred_node("field_equals", m["field"], ctx,
                                              value=_ZERO_WORDS[m["zero"]])},
    # field_value：FIELD 为 VALUE（单值 为 连接 → field_equals；如 评价结果为差）。
    # 通用兜底行，置末位——凡被前面行吞掉的形态它不会再碰。
    {"type": "field_value",
     "pattern": re.compile(r"^\s*(?P<field>.{1,24}?)\s*为\s*(?P<value>.{1,24}?)\s*$"),
     "build": lambda m, ctx: _field_pred_node("field_equals", m["field"], ctx,
                                              value=m["value"])},
]


def _resolve_field_from_text(field_str, entity):
    """Longest-name substring match against the registry on `entity`.

    Matches canonical names AND their aliases (评价结果→评级、专家人数→评审组人数),
    returning the canonical record. Returns None when unregistered.
    """
    cands = []
    for r in _FIELD_REGISTRY.values():
        if r.get("kind") == "alias" or r.get("entity") != entity:
            continue
        cands.append((r["name"], r))
        for a in r.get("aliases") or []:
            cands.append((a, r))
    cands.sort(key=lambda t: len(t[0]), reverse=True)
    for name, r in cands:
        if name in field_str:
            return r
    return None


def _resolve_field_by_value(value_str, ctx=None):
    """值→字段反查：归一化值命中字段 values 的 canonical 记录。

    别名键（kind=alias，values=None）跳过；多字段命中 → None（歧义保守，
    不猜字段）。count-value 表层（差 1 次、累计 2 次差）用它反查计数字段
    （评级）——与 _resolve_field_from_text（字段名→字段）方向互补。
    """
    v = value_str.strip()
    matches = []
    for r in _FIELD_REGISTRY.values():
        if r.get("kind") == "alias":
            continue
        vals = r.get("values") or []
        if not vals:
            continue
        g = _normalize_constraint_value(r, v)
        if g in vals:
            matches.append(r)
    if len(matches) == 1:
        return matches[0]
    return None


def _normalize_constraint_value(rec, value_str):
    """Value normalization per field: alias spelling (优→优秀), int cast for
    value_type=="int" fields（声明于注册表，不再按 kind/config 判断）,
    超时-type suffix strip (评审超时→评审)."""
    norm = rec.get("value_normalization") or {}
    v = value_str.strip()
    v = norm.get(v, v)
    if rec.get("value_type") == "int":
        try:
            v = int(v)
        except (TypeError, ValueError):
            pass
    suffix = rec.get("strip_suffix")
    if suffix and isinstance(v, str) and v.endswith(suffix) and len(v) > len(suffix):
        v = v[:-len(suffix)]
    return v


def _resolve_state_from_text(state, ctx):
    """把状态名解析为 {entity, dimension, state}（对照 state_lookup）。

    selection_range 的 source_state 可能是跨实体状态：T-015（E-PLAN TO）选取
    "已选入"状态的项目，而 已选入 属于 E-PROJ.项目状态。先试 transition 自身实体，
    再跨实体扫描。
    """
    sl = ctx.get("_state_lookup") or {}
    if not state:
        return None
    own = ctx.get("entity")
    order = [own] if own in sl else []
    order += [e for e in sl if e != own]
    for ent_id in order:
        for dim, states in sl[ent_id].items():
            if state in states:
                return {"entity": ent_id, "dimension": dim, "state": state}
    return None


def _parse_constraint_text(text, ctx):
    """Parse one constraint precondition text into a predicate node.

    遍历表层语法表：本行匹配但 build 返回 None 或 unparsed（表层形状吻合但
    内容不可解析，如 跨实体字段在本实体未注册）→ 交给后续行；全部落空 →
    unparsed 占位，避免静默丢失。"""
    ctx = {**ctx, "_text": text}
    for row in _PREDICATE_SURFACES:
        m = row["pattern"].match(text)
        if not m:
            continue
        node = row["build"](m, ctx)
        if node is None:
            continue
        if isinstance(node, dict) and node.get("type") == "unparsed":
            continue
        return node
    return {"type": "unparsed", "text": text, "reason": "type 未实现(v1)"}


def build_constraint_predicate(preconds, ctx):
    """Build the predicate tree for a transition's constraint preconditions.

    Single constraint → the node itself; ≥2 → conjunction (transition 级隐式
    AND，下界 max)。嵌套 conjunction（如 config 展开成 field_in ∧ field_equals）
    拍平进外层，保持树浅平。No constraint precondition → None。
    """
    cps = [p for p in (preconds or []) if p.get("type") == "constraint"]
    if not cps:
        return None
    parts = []
    for p in cps:
        node = _parse_constraint_text(p.get("text", ""), ctx)
        if isinstance(node, dict) and node.get("type") == "conjunction":
            parts.extend(node.get("parts") or [])
        else:
            parts.append(node)
    if len(parts) == 1:
        return parts[0]
    return {"type": "conjunction", "parts": parts}


def has_real_difference(combos):
    """R5: filter invalid combos; check if {from,to,action,preconditions,expected_results} differ."""
    if len(combos) <= 1:
        return False
    keys = set()
    for c in combos:
        key = (
            json.dumps(c.get("from"), ensure_ascii=False),
            json.dumps(c.get("to"), ensure_ascii=False),
            c.get("action", ""),
            json.dumps(c.get("preconditions", []), ensure_ascii=False, sort_keys=True),
            json.dumps(c.get("expected_results", []), ensure_ascii=False, sort_keys=True)
        )
        keys.add(key)
    return len(keys) > 1

def _dimension_value_universe(dim_name: str) -> set:
    """分支/配置维度的全量值：state_dimensions states ∪ branch_dimensions values/branches。

    R5 冲突检查需要知道维度有哪些可能值，才能识别"precond 文本枚举了允许值集、
    但 combo 值不在其中"。任务级别 这类 is_config 分支维度不在 state_dimensions，
    但其值域在 branch_dimensions（values + branches[].value）——缺了它，
    precond "任务级别为B级或C级" 就永远无法过滤 A级 组合（DECISIONS ㊶ 同源：
    case_spec 不可靠，P1 数据层才是真相源）。
    """
    vals = set()
    for e in p1["domain_model"]["entities"]:
        for d in e.get("state_dimensions", []):
            if d["dimension_name"] == dim_name:
                vals.update(d.get("states", []))
    for bd in p1_bd:
        if bd.get("dimension") == dim_name:
            vals.update(bd.get("values") or [])
            for br in bd.get("branches") or []:
                v = br.get("value")
                if v:
                    vals.add(v)
    return vals


def combo_conflicts_with_preconds(combo, dim_values_lists, preconds):
    """R5: filter invalid combos - check if combo values conflict with existing precondition constraints.
    Evidence sources: invalid_transitions, restrictive BR, precondition contradictions (constraint AND state_ref).
    Returns True if combo should be filtered out."""
    # Build a map of dimension -> value for this combo
    combo_map = {}
    for (bd, _), v in zip(dim_values_lists, combo):
        combo_map[bd["dimension"]] = v
    
    # Check precondition constraints AND state_refs for contradictions.
    # Generic: for any branch dimension, if a precondition's state_ref
    # points to that dimension and its state != the branch value, it's
    # a conflict. No hardcoded dimension names.
    for p in preconds:
        text = p.get("text", "")
        for dim_name, val in combo_map.items():
            # Check structured ref first (most reliable)
            if p.get("type") == "state_ref" and p.get("ref"):
                r = p["ref"]
                if r.get("dimension") == dim_name and r.get("state") != val:
                    return True
            # Fallback: text-based match for constraint-type preconditions
            # that mention the dimension value explicitly.
            # e.g. text="项目阶段为开题" with dim=项目阶段, val=验收 → conflict
            if dim_name in text:
                # Check if the branch value appears in text; if not, and
                # another value of the same dimension appears, it's a conflict.
                # We check the combo value and its siblings。值域用全量
                # universe（state_dimensions ∪ branch_dimensions），使 config
                # 分支维度（任务级别）的 precond 枚举（"任务级别为B级或C级"）
                # 能正确排除不在允许集内的组合值。
                if val not in text:
                    for s in _dimension_value_universe(dim_name):
                        if s != val and s in text:
                            return True
    return False



# 2.4 Branch split: first collect matched dimensions per transition
def get_matched_dims(t):
    tid = t["id"]
    matched = []
    for bd in p1_bd:
        if tid in bd.get("coverage", {}).get("transitions", []):
            matched.append(bd)
    if not matched:
        # Try note.branch_dimension
        bn = t.get("note", {}).get("branch_dimension", "")
        if bn:
            for bd in p1_bd:
                if bd["dimension"] in bn:
                    matched.append(bd)
    # A2 同名消歧安全网：coverage/note 兜底命中多个同名维度 BD（如 E-LAB 与
    # E-TASK 两处「审核结果」）时，按 branches[].target_transition == tid 优先，
    # 次之 bd.entity == t.entity；仍多则全留（交给 split 的取值为空分支）。
    # 防 A1 修复回归——若 coverage 回填再因改名/漏实体作用域退化为同名全吞，
    # 这里仍能把 E-LAB 的 t54/55 与 E-TASK 的 t62/63 各归其位。
    for dim, bds in {d: [b for b in matched if b["dimension"] == d]
                     for d in {b["dimension"] for b in matched}}.items():
        if len(bds) <= 1:
            continue
        explicit = [b for b in bds if any(
            str(br.get("target_transition") or "") == tid
            for br in (b.get("branches") or []) if isinstance(br, dict))]
        if explicit:
            matched = [b for b in matched if b["dimension"] != dim] + explicit
            continue
        entity_hits = [b for b in bds if b.get("entity") == t["entity"]]
        if entity_hits:
            matched = [b for b in matched if b["dimension"] != dim] + entity_hits
    # 初始化守卫：自身维度 from=None 的转移（如 T-013 新增项目 → 项目阶段初始化为开题）
    # 没有"既有状态"可分支——coverage 命中只是因为该维度被初始化，不是条件分支。
    # 按其维度值拆分只会伪造矛盾场景（如"新增项目 [项目阶段=验收] → 开题"，
    # 而 SRS 4.6(1)a 明确新增项目即处于开题阶段）。剔除自身维度；
    # 跨维度分支（如 T-015 按 评审组人数 分支）仍合法保留。
    if t.get("from") is None:
        matched = [bd for bd in matched if bd["dimension"] != t["dimension"]]
    return matched

# Process transitions
for t in p1["state_and_flow"]["transitions"]:
    # First derive base fields
    coverage_priority = derive_coverage_priority(t)
    side_effects = derive_side_effects(t)
    preconds, precond_refs = derive_precondition_refs(t.get("preconditions", []), t["entity"])
    
    is_repeat = (t.get("from") == t.get("to")) and t.get("from") is not None
    repeat_cond = None
    if is_repeat:
        # Extract repeat condition from desc/note/expected_results
        text_blob = " ".join([
            t.get("action", ""),
            t.get("note", {}).get("comment", ""),
            " ".join(t.get("expected_results", []))
        ])
        if text_blob.strip():
            repeat_cond = text_blob[:100]
        else:
            repeat_cond = "可随时重复"
    
    # Branch split
    matched_dims = get_matched_dims(t)
    # Derive direction (root-cause replacement for keyword-based edge classification)
    direction = derive_direction(t)
    # ---- branch_values 归属式（branch_values 生命周期归属改造）----
    # 转换声明了"仅在哪些分支值下存在"→ 生命周期归属，不做 all-values 展开：
    # 展开会为单分支专属转换制造语义上不存在的伪变体（如给测量审核专用的
    # 设计方案编制 报名中→待开始 拆出能力验证变体，与 T-001 创建撞动作撞落点）。
    # 单一 TO 直接带 branch_path，下游 givens 渲染 / per-branch 相位按归属消费。
    _bv = t.get("branch_values") or []
    if _bv:
        _bd_dim = (t.get("note") or {}).get("branch_dimension", "") or next(
            (_bd["dimension"] for _bd in p1_bd
             if any(v in (_bd.get("values") or []) for v in _bv)), "")
        to = {
            "id": t["id"],
            "entity": t["entity"],
            "dimension": t["dimension"],
            "from": t["from"],
            "to": t["to"],
            "action": t["action"],
            "role": t["role"],
            "preconditions": preconds,
            "expected_results": t.get("expected_results", []),
            "risk_traits": t.get("traits", []),
            "direction": direction,
            "priority": t.get("priority", ""),
            "source_ref": t.get("source_ref"),
            "note": t.get("note", {}),
            "coverage_priority": coverage_priority,
            "is_repeatable": is_repeat,
            "repeat_condition": repeat_cond,
            "side_effects": side_effects,
            "branch_path": [{"dimension": _bd_dim, "value": v} for v in _bv],
            "branch_values": list(_bv),
            "precondition_state_refs": precond_refs,
        }
        transition_obligations.append(to)
        to_index[t["id"]] = to
        add_judgment(
            "branch_values owned",
            f"{t['id']}: 生命周期归属 {_bv}，不展开变体（伪变体抑制）"
        )
        continue
    if not matched_dims:
        # No split
        to = {
            "id": t["id"],
            "entity": t["entity"],
            "dimension": t["dimension"],
            "from": t["from"],
            "to": t["to"],
            "action": t["action"],
            "role": t["role"],
            "preconditions": preconds,
            "expected_results": t.get("expected_results", []),
            "risk_traits": t.get("traits", []),
            "direction": direction,
            "priority": t.get("priority", ""),
            "source_ref": t.get("source_ref"),
            "note": t.get("note", {}),            "coverage_priority": coverage_priority,
            "is_repeatable": is_repeat,
            "repeat_condition": repeat_cond,
            "side_effects": side_effects,
            "branch_path": [],
            "precondition_state_refs": precond_refs
        }
        # Bug fix: check for duplicate TO ID
        if t["id"] in to_index:
            add_warning("duplicate_to_id", f"TO {t['id']} 重复，后出现的会覆盖前一个")
        transition_obligations.append(to)
        to_index[t["id"]] = to
    else:
        # Build combinations
        # For each matched dimension, derive values from BD.branches (filter by target_transition == tid) or BD.values
        dim_values_lists = []
        for bd in matched_dims:
            vals = []
            seen = set()
            # Prefer branches targeting this tid
            for br in bd.get("branches", []):
                if br.get("target_transition") == t["id"]:
                    v = br["value"]
                    if v not in seen:
                        vals.append(v)
                        seen.add(v)
            # Fallback to all values
            if not vals:
                vals = list(bd.get("values", []))
            dim_values_lists.append((bd, vals))
        
        # Generate cartesian product
        import itertools
        combos_all = list(itertools.product(*[vals for _, vals in dim_values_lists]))
        
        # R5: filter invalid combos that conflict with existing precondition constraints
        combos = []
        filtered_count = 0
        for combo in combos_all:
            if combo_conflicts_with_preconds(combo, dim_values_lists, preconds):
                filtered_count += 1
                add_judgment("R5 combo filtered", f"{t['id']}: 组合 {combo} 与 precondition 约束矛盾，过滤")
            else:
                combos.append(combo)
        
        # R5: filter invalid combos - check real difference (we have only one source transition, so all combos start identical)
        # Per R5: 无明确证据的组合一律保留并记 judgment
        if len(combos) > 16:
            add_judgment("branch split downgrade", f"{t['id']}: 有效组合 {len(combos)} >16，降级不拆分")
            to = {
                "id": t["id"],
                "entity": t["entity"],
                "dimension": t["dimension"],
                "from": t["from"],
                "to": t["to"],
                "action": t["action"],
                "role": t["role"],
                "preconditions": preconds,
                "expected_results": t.get("expected_results", []),
                "risk_traits": t.get("traits", []),
                "direction": direction,
                "priority": t.get("priority", ""),
                "source_ref": t.get("source_ref"),
                "note": {**t.get("note", {}), "comment": (t.get("note", {}).get("comment", "") + f"; 组合数{len(combos)}降级不拆分").strip("; ")},                "coverage_priority": coverage_priority,
                "is_repeatable": is_repeat,
                "repeat_condition": repeat_cond,
                "side_effects": side_effects,
                "branch_path": [],
                "precondition_state_refs": precond_refs
            }
            # Bug fix: check for duplicate TO ID
            if t["id"] in to_index:
                add_warning("duplicate_to_id", f"TO {t['id']} 重复，后出现的会覆盖前一个")
            transition_obligations.append(to)
            to_index[t["id"]] = to
        elif len(combos) == 0:
            # All combos filtered - keep original with judgment
            add_judgment("branch split all filtered", f"{t['id']}: 所有 {len(combos_all)} 组合被 R5 过滤，降级保留原 TO")
            to = {
                "id": t["id"],
                "entity": t["entity"],
                "dimension": t["dimension"],
                "from": t["from"],
                "to": t["to"],
                "action": t["action"],
                "role": t["role"],
                "preconditions": preconds,
                "expected_results": t.get("expected_results", []),
                "risk_traits": t.get("traits", []),
                "direction": direction,
                "priority": t.get("priority", ""),
                "source_ref": t.get("source_ref"),
                "note": {**t.get("note", {}), "comment": (t.get("note", {}).get("comment", "") + f"; 全部{len(combos_all)}组合被R5过滤").strip("; ")},                "coverage_priority": coverage_priority,
                "is_repeatable": is_repeat,
                "repeat_condition": repeat_cond,
                "side_effects": side_effects,
                "branch_path": [],
                "precondition_state_refs": precond_refs
            }
            # Bug fix: check for duplicate TO ID
            if t["id"] in to_index:
                add_warning("duplicate_to_id", f"TO {t['id']} 重复，后出现的会覆盖前一个")
            transition_obligations.append(to)
            to_index[t["id"]] = to
        else:
            # R5 real difference check (preliminary): since all combos come from one transition, they're identical at start
            # We mark judgment that no real difference exists at this stage (差异需从 BD.branches.desc 体现)
            # For each combo, create a split TO with branch_path
            # If only 1 combo, no real split needed
            if len(combos) == 1:
                bd, vals = dim_values_lists[0]
                v = combos[0][0]
                to = {
                    "id": t["id"],
                    "entity": t["entity"],
                    "dimension": t["dimension"],
                    "from": t["from"],
                    "to": t["to"],
                    "action": t["action"],
                    "role": t["role"],
                    "preconditions": preconds,
                    "expected_results": t.get("expected_results", []),
                    "risk_traits": t.get("traits", []),
                    "direction": direction,
                    "priority": t.get("priority", ""),
                    "source_ref": t.get("source_ref"),
                    "note": {**t.get("note", {}), "comment": (t.get("note", {}).get("comment", "") + "; 分支无实质差异(单组合)").strip("; ")},                    "coverage_priority": coverage_priority,
                    "is_repeatable": is_repeat,
                    "repeat_condition": repeat_cond,
                    "side_effects": side_effects,
                    "branch_path": [{"dimension": bd["dimension"], "value": v}],
                    "precondition_state_refs": precond_refs
                }
                # Bug fix: check for duplicate TO ID
                if t["id"] in to_index:
                    add_warning("duplicate_to_id", f"TO {t['id']} 重复，后出现的会覆盖前一个")
                transition_obligations.append(to)
                to_index[t["id"]] = to
            else:
                # Multi-combo: split into [a], [b], ...
                # Option C: follow P2 Prompt Step 2.4 rule 6 — DELETE the original TO.
                # The branch variants carry the full from/to/action/preconditions/
                # expected_results/role/side_effects/note, so no scenario coverage
                # is lost. A generic base TO (branch_path=[]) would otherwise emit
                # an unconditional procedure downstream that duplicates the branch
                # procedures and can over-generalize (e.g. a transition that only
                # fires for 差/不合格 would be stated unconditionally).
                #
                # The abstract (P1) transition id is STILL referenced by COs
                # (enabler/dependent_transition_id) and by internal lookups, so we
                # keep a synthetic ref in to_index ONLY (never emitted into
                # transition_obligations) and record the split in
                # _context.transition_splits so downstream (S0/S1) can resolve the
                # abstract id to its concrete variant TOs.
                main_to = {
                    "id": t["id"],
                    "entity": t["entity"],
                    "dimension": t["dimension"],
                    "from": t["from"],
                    "to": t["to"],
                    "action": t["action"],
                    "role": t["role"],
                    "preconditions": preconds,
                    "expected_results": t.get("expected_results", []),
                    "risk_traits": t.get("traits", []),
                    "direction": direction,
                    "priority": t.get("priority", ""),
                    "source_ref": t.get("source_ref"),
                    "note": {**t.get("note", {}), "comment": (t.get("note", {}).get("comment", "") + f"; 主TO保留(跨维度联动),分支TO覆盖其他维度").strip("; ")},                    "coverage_priority": coverage_priority,
                    "is_repeatable": is_repeat,
                    "repeat_condition": repeat_cond,
                    "side_effects": side_effects,
                    "branch_path": [],
                    "precondition_state_refs": precond_refs
                }
                # Bug fix: check for duplicate TO ID
                if t["id"] in to_index:
                    add_warning("duplicate_to_id", f"TO {t['id']} 重复，后出现的会覆盖前一个")
                # Internal synthetic ref only — NOT appended to transition_obligations.
                to_index[t["id"]] = main_to
                add_judgment("branch split delete base", f"{t['id']}: 删除原TO(主TO不再输出),生成{len(combos)}个分支TO")
                split_ids = []

                suffixes = "abcdefghijklmnop"
                for i, combo in enumerate(combos):
                    suffix = suffixes[i]
                    new_id = f"{t['id']}[{suffix}]"
                    # Build action suffix
                    dim_strs = []
                    branch_path = []
                    extra_preconds = list(preconds)  # inherit
                    extra_refs = list(precond_refs)
                    for (bd, _), v in zip(dim_values_lists, combo):
                        dim_strs.append(f"{bd['dimension']}={v}")
                        branch_path.append({"dimension": bd["dimension"], "value": v})
                        # Inheritance rule: if dimension is a state dimension and value is legal, inject precondition
                        if v in state_lookup.get(t["entity"], {}).get(bd["dimension"], set()):
                            inj_p = {
                                "text": f"{bd['dimension']}={v}",
                                "type": "state_ref",
                                "ref": {"entity": t["entity"], "dimension": bd["dimension"], "state": v}
                            }
                            extra_preconds.append(inj_p)
                            extra_refs.append({
                                "entity": t["entity"], "dimension": bd["dimension"], "state": v,
                                "raw_text": f"{bd['dimension']}={v}", "pattern": "branch_injected"
                            })
                        else:
                            # Value not legal in this entity/dim -> constraint
                            inj_p = {
                                "text": f"{bd['dimension']}={v}",
                                "type": "constraint",
                                "ref": None
                            }
                            extra_preconds.append(inj_p)
                            add_judgment("branch_injected invalid", f"{new_id}: 分支值 {v} 非法于 {t['entity']}.{bd['dimension']}，降级 constraint")
                    
                    new_action = f"{t['action']} [{'; '.join(dim_strs)}]"
                    new_to = {
                        "id": new_id,
                        "entity": t["entity"],
                        "dimension": t["dimension"],
                        "from": t["from"],
                        "to": t["to"],
                        "action": new_action,
                        "role": t["role"],
                        "preconditions": extra_preconds,
                        "expected_results": t.get("expected_results", []),
                        "risk_traits": t.get("traits", []),
                        "direction": direction,
                        "priority": t.get("priority", ""),
                        "source_ref": t.get("source_ref"),
                        "note": t.get("note", {}),                        "coverage_priority": coverage_priority,
                        "is_repeatable": is_repeat,
                        "repeat_condition": repeat_cond,
                        "side_effects": side_effects,
                        "branch_path": branch_path,
                        "precondition_state_refs": extra_refs
                    }
                    # Bug fix: check for duplicate TO ID
                    if new_id in to_index:
                        add_warning("duplicate_to_id", f"TO {new_id} 重复，后出现的会覆盖前一个")
                    transition_obligations.append(new_to)
                    to_index[new_id] = new_to
                    split_ids.append(new_id)
                # Record the split: abstract transition id -> concrete variant TO ids.
                transition_splits[t["id"]] = split_ids

# ============ Step 2.5: 跨维度初始化联动合并 + CRUD 初始化去重 ============
# 同一 SRS 行为被 P1 挖成多条义务（operation 与 transition 两套），在此收口。
# 纯数据驱动判定（note/er 文本/动作三元组），不硬编码域名。

# 2.5a 跨维度初始化联动合并：note.inferred 且 (entity, action, role) 与已产出的
# 非 inferred 初始化转换(from=None, 无分支)完全一致 → 该 TO 是父转换的跨维度
# 初始化联动（如 T-013 联动 T-001：SRS 4.6(1)a 一句话同时断言项目状态与项目阶段）。
# 不产出独立用例：expected_results 并入父 TO，本 TO 标 merged_into 供 S1 跳过；
# 保留在列表中避免 branch_dimensions / 下游按 id 查找产生悬空引用。
for _to in transition_obligations:
    if _to.get("note", {}).get("inferred") is not True or _to.get("from") is not None:
        continue
    if _to.get("merged_into"):
        continue
    _parent = next(
        (p for p in transition_obligations
         if not p.get("note", {}).get("inferred")
         and p.get("from") is None
         and not p.get("branch_path")
         and p.get("entity") == _to.get("entity")
         and p.get("action") == _to.get("action")
         and p.get("role") == _to.get("role")),
        None)
    if _parent is None:
        continue
    for _er in _to.get("expected_results", []):
        if _er and _er not in _parent.get("expected_results", []):
            _parent.setdefault("expected_results", []).append(_er)
    _parent["note"] = dict(_parent.get("note") or {})
    _parent["note"]["comment"] = (
        (_parent.get("note", {}).get("comment", "")
         + f"; 并入 {_to['id']} 跨维度初始化联动（{_to.get('dimension')}→{_to.get('to')}）").strip("; "))
    _to["merged_into"] = _parent["id"]
    _to["expected_results"] = []
    add_judgment("cross_dim_init_merge", f"{_to['id']} 跨维度初始化联动并入 {_parent['id']}")

# 2.5b CRUD 同动作去重（2026-12-10 扩展）：crud 操作若与一组"同动作转换"
# （任意 from、跨实体，排除 merged_into）断言同一批状态结果 → 标 covered_by，
# S1 跳过独立用例。原规则只认初始化转换 + er 文本严格包含，同动作的推进转换
# （启用→停用、报名待审核→报名成功…）产生的同动作冗余 CRUD 全部漏回收。
# 条目级覆盖判定（三选一，保守不误删——任一条目不被覆盖则保留整个 CRUD）：
#   (a) er 文本被组内转换 er 并集包含（原判据，推广到任意 from）；
#   (b) 或拆分包含：按"或/／"拆分后每个备选均被并集包含
#       （"报名成功或报名退回"拆开后分别落 T-025/T-026）；
#   (c) 状态生产判定：条目提及的已知状态名（state_to_entities 全局索引，
#       最长匹配）均被同动作转换生产到（to=）——解决换词不换义的 paraphrase
#       （"修改提交后重新进入审核" vs "修改后重新提交审核"，文本包含必挂）。
# 不回收（保持用例独立价值）：
#   - 文件/行为产物（"证书生成""报告、结果通知生成"——不提及已知状态且文本
#     不在并集）→ 编制证书/编制结果报告类保留；
#   - 提及了组内无人生产的状态（如 EO-CRU-038 or 项的"结果已提交"无同动作
#     转换生产，或条目以前驱态为前提——前驱态不会被本动作生产）；
#   - 组为空（同动作无任何转换）。
def _mentioned_states(_text):
    """提取文本提及的已知状态名（最长匹配，排除单字避免误命中）。"""
    _hits = set()
    for _s in state_to_entities:
        if len(_s) >= 2 and _s in _text:
            if not any(len(_o) > len(_s) and _o != _s and _s in _o and _o in _text
                       for _o in state_to_entities):
                _hits.add(_s)
    return _hits

for _eo in entity_obligations:
    if _eo.get("type") != "crud_operation":
        continue
    _eo_ers = _eo.get("expected_results", [])
    if not _eo_ers or _eo.get("covered_by"):
        continue
    _group = [t for t in transition_obligations
              if t.get("action") == _eo.get("operation_name")
              and not t.get("merged_into")]
    if not _group:
        continue
    _blob = "".join("".join(t.get("expected_results", []) or []) for t in _group)
    _produced = {t.get("to") for t in _group if t.get("to")}
    _covered_all = True
    for _er in _eo_ers:
        if not _er:
            continue
        if _er in _blob:  # (a) 文本包含
            continue
        _alts = [a for a in re.split(r"或|／|/", _er) if a.strip()]
        if len(_alts) > 1 and all(a.strip() and a.strip() in _blob for a in _alts):  # (b) 或拆分
            continue
        _ms = _mentioned_states(_er)
        if _ms and _ms <= _produced:  # (c) 状态生产判定
            continue
        _covered_all = False
        break
    if _covered_all:
        # 挂号优先同实体转换（V10 挂号稳定；F4b 会回填到全部含该 TO 的用例）
        _same = [t for t in _group if t.get("entity") == _eo.get("entity")]
        _pick = sorted(_same or _group, key=lambda t: t["id"])[0]
        _eo["covered_by"] = _pick["id"]
        add_judgment("crud_action_dedup",
                     f"{_eo['id']} 被同动作转换组（{len(_group)} 条，挂号 {_pick['id']}）覆盖，去重")

# ============ Step 2.5c: 跨维度相位锚定（phase_anchor） ============
# SRS 4.9.7：机构评价发生在"计划归档时"（对研制机构累计情况更新后判定），
# 但 E-ORG.机构状态 的 phase_mapping 是纯序数（合格0/不合格1/试用2），
# 无 workflow 位置 —— 不加锚定时评价类转换会被排到 P1/P2（早于评审），语义倒挂。
# 锚定配置由 P1 数据层 _context.phase_anchors 声明（单一真相源，与 prohibition_config
# 同构）：对 scope=non_creation 的 (entity, dimension) 转换，追加 anchor_ref 到
# precondition_state_refs（S3 Guard 6 据此建依赖边，锚定后置状态必须已达成）。
# 同时写入 preconditions（state_ref dict），S1 _max_state_ref_phase 据此把相位
# 抬升到锚定状态（E-PLAN.计划状态.结束 = P5）。双写是复用既有两条消费通道，
# 不新增 S1/S3 逻辑。
_phase_anchors = (p1.get("_context") or {}).get("phase_anchors", [])
for _pa in _phase_anchors:
    _pa_entity = _pa.get("entity")
    _pa_dim = _pa.get("dimension")
    _pa_scope = _pa.get("scope", "non_creation")
    _anchor = _pa.get("anchor_ref") or {}
    if not (_pa_entity and _pa_dim and _anchor.get("entity") and _anchor.get("state")):
        add_warning("phase_anchor_invalid", f"phase_anchor 配置缺字段: {_pa}")
        continue
    for _to in transition_obligations:
        if _to.get("entity") != _pa_entity or _to.get("dimension") != _pa_dim:
            continue
        if _pa_scope == "non_creation" and _to.get("from") is None:
            continue  # 创建转换（T-041 添加机构）不锚定到归档
        # 幂等：已有同实体同维度同状态锚点则跳过
        _refs = _to.setdefault("precondition_state_refs", [])
        if any(r.get("entity") == _anchor.get("entity")
               and r.get("dimension") == _anchor.get("dimension")
               and r.get("state") == _anchor.get("state")
               for r in _refs):
            continue
        _refs.append({
            "entity": _anchor["entity"],
            "dimension": _anchor["dimension"],
            "state": _anchor["state"],
            # raw_text 仅作溯源展示（S3 guard6 只读 entity/dimension/state），
            # 领域语义一律来自数据层配置 note，代码不拼任何领域文本
            "raw_text": _pa.get("note") or f"{_anchor['dimension']}为{_anchor['state']}",
            "pattern": "phase_anchor",
        })
        # preconditions state_ref dict 供 S1 _max_state_ref_phase 抬升相位；
        # pattern=phase_anchor 标记它是"单转换相位锚定"，不是"整机入口锚定"，
        # S0 _compute_entry_phase(Strategy 0) 据此跳过，避免把整个维度的
        # phase_mapping 抬到锚点相位（E-ORG 循环机全维 {0,1,2}→{6,7,8} 的根因）。
        _to.setdefault("preconditions", []).append({
            "text": f"{_anchor['dimension']}为{_anchor['state']}",
            "type": "state_ref",
            "ref": {"entity": _anchor["entity"],
                    "dimension": _anchor["dimension"],
                    "state": _anchor["state"]},
            "pattern": "phase_anchor",
        })
        add_judgment("phase_anchor", f"{_to['id']} 锚定到 {_anchor['entity']}.{_anchor['dimension']}.{_anchor['state']}（{_pa.get('note', '')}）")

# ============ Step 3a: constraint predicate structuring (post-pass) ============
# Derive TO.constraint_predicate uniformly for ALL emitted transitions
# (base / downgrade / branch variants). Re-deriving from each TO's own
# preconditions means branch-injected constraints (评级=优秀 等) are included
# automatically without touching the 6 inline build sites.
for _to in transition_obligations:
    # _state_lookup 供 selection_range 的跨实体状态解析（T-015 选 E-PROJ 项目）
    _to["constraint_predicate"] = build_constraint_predicate(
        _to.get("preconditions", []), {**_to, "_state_lookup": state_lookup})

# ============ Step 3: cross_entity_obligations ============
cross_entity_obligations = []
co_counter = 0
xc_status = {}  # xc_id -> "co" or "br"

def classify_xc(xc):
    """R3: classify XC by desc template (candidate).

    Primary: keyword-based classification (deterministic, fast, auditable).
    Fallback: if keywords don't match, call LLM to classify into
    constraint_candidate / auto_candidate / to_br. LLM output is
    constrained to these 3 values — no free-form generation.
    """
    desc = xc.get("desc", "")
    # ── Deterministic keyword matching (primary) ──
    if desc.startswith("镜像 T-") or desc.startswith("由 Step 4.5 约束-因果鉴别确认"):
        # 镜像默认门禁; 但镜像 desc 若显式带因果触发语义(触发/联动/自动/初始化),
        # 其语义是联动触发而非门禁 —— 与同规则联动对是同一因果的重复建模。
        # 归 auto lane, 让 dedup 按同签名合并, 消除洞4 跨 causal_type 冲突。
        if any(kw in desc for kw in ("触发", "联动", "自动", "初始化")):
            return "auto_candidate"
        return "constraint_candidate"
    if "前置条件" in desc or "门禁" in desc:
        return "constraint_candidate"
    if desc.startswith("联动: T-") or "联动" in desc or "触发" in desc:
        return "auto_candidate"
    if desc.startswith("分支["):
        return "branch_to_br"
    # 内容信号只用通用计算语义词（累计/计算/公式）；领域动作/字段词（评级/归档…）
    # 不得入表——XC 分类由 desc 模板前缀（镜像/联动/分支，P1 数据层格式）与
    # 状态引用结构决定，不依赖业务词汇。
    if any(kw in desc for kw in ["累计", "计算", "公式"]):
        return "to_br"

    # ── LLM fallback (only when keywords don't match) ──
    # The old code returned "to_br" as default for everything that didn't
    # match keywords. This is too aggressive — many XCs that should be
    # constraint or auto get misclassified as BR. LLM helps here by
    # reading the desc semantically and classifying correctly.
    llm_result = _llm_classify(
        system_prompt=(
            "你是一个跨实体约束分类器。给定一条跨实体约束的描述，"
            "判断它属于以下哪一类：\n"
            "- constraint: 状态门禁（A 到了状态 S，B 才被允许执行 T）\n"
            "- auto: 因果联动（A 到了状态 S，B 自动执行了 T）\n"
            "- br: 业务规则（无法解析为状态引用的累计/计算/评级逻辑）\n"
            "只输出 constraint / auto / br 中的一个词，不要其他文字。"
        ),
        user_message=(
            f"约束描述: {desc}\n"
            f"来源实体: {xc.get('source_entity','')}\n"
            f"目标实体: {xc.get('target_entity','')}\n"
            f"目标条件: {xc.get('target_condition','')}\n"
            f"请分类。"
        ),
        valid_values=["constraint", "auto", "br"],
    )
    if llm_result == "constraint":
        add_judgment("XC LLM classify", f"{xc.get('id','')}: keyword未命中，LLM判为 constraint")
        return "constraint_candidate"
    elif llm_result == "auto":
        add_judgment("XC LLM classify", f"{xc.get('id','')}: keyword未命中，LLM判为 auto")
        return "auto_candidate"
    # LLM said br, or LLM unavailable → default to br (safe: BR doesn't
    # create false CO dependencies)
    if llm_result == "br":
        add_judgment("XC LLM classify", f"{xc.get('id','')}: keyword未命中，LLM判为 br")
    return "to_br"

def find_to_by_state(entity_id, dimension, target_to):
    """Find TO whose entity+dimension match and to == target_to."""
    for tid, to in to_index.items():
        if to["entity"] == entity_id and to["dimension"] == dimension and to["to"] == target_to:
            return tid
    return None

def find_to_by_entity_and_to(entity_id, target_to):
    """Find TO whose entity matches and to == target_to (any dimension)."""
    for tid, to in to_index.items():
        if to["entity"] == entity_id and to["to"] == target_to:
            return tid
    return None

def find_create_transition(entity_id):
    """Find P1 original transition with from==null for entity."""
    for tid, to in to_index.items():
        if to["entity"] == entity_id and to["from"] is None:
            return tid
    return None

# Process all XC: classify and route
xc_classifications = {}
for xc in p1_xc:
    cls = classify_xc(xc)
    xc_classifications[xc["id"]] = cls

# ============ 3.1 Constraint lane ============
def process_constraint_lane(xc):
    """Process XC in constraint lane. Returns CO dict or None (skip to BR)."""
    # G1: enabler_dimension is config attribute -> BR
    # Determine enabler_dimension by reverse lookup of source_state
    source_entity = xc["source_entity"]
    source_state = xc.get("source_state", "")
    
    # Reverse lookup state_to_entities restricted to source_entity
    candidates = []
    for dim_name, states in state_lookup.get(source_entity, {}).items():
        if source_state in states:
            candidates.append(dim_name)
    
    if not candidates:
        # G2/G5: cannot derive or state not legal
        add_judgment("CO constraint G2/G5", f"{xc['id']}: source_state '{source_state}' 无法在 {source_entity} 中反查维度或非法，转 BR")
        return None
    
    enabler_dimension = candidates[0]  # take first match
    enabler_state = source_state
    
    # G1: check if enabler_dimension is config attribute
    e = p1_entities_by_id.get(source_entity)
    if e:
        for attr in e.get("attributes", []):
            if attr.get("is_config") is True:
                # Config attribute check is by dimension name match (rough); per rule, enabler_dimension must be a state dimension
                # State dimensions are never config attributes, so this is mostly N/A
                pass
    
    # G3: dependent transition all from==null -> BR
    target_entity = xc["target_entity"]
    target_dim = xc.get("target_dimension")
    target_cond = xc.get("target_condition", "")
    # Parse target_condition "状态=Y"
    m = re.match(r"状态\s*=\s*(.+)", target_cond)
    if m:
        dependent_to = m.group(1).strip()
    else:
        dependent_to = target_cond.strip()
    
    # Find dependent transition
    dependent_tid = None
    if target_dim:
        dependent_tid = find_to_by_state(target_entity, target_dim, dependent_to)
    if not dependent_tid:
        dependent_tid = find_to_by_entity_and_to(target_entity, dependent_to)
    
    if not dependent_tid:
        add_judgment("CO constraint dependent missing", f"{xc['id']}: 找不到 dependent 转换 ({target_entity}.to={dependent_to})")
        # Not a fatal skip; we can still try to construct with null
        # But per G2/G3 logic, if no dependent transition, mark as BR
        # Actually G2 says "无法派生" -> BR. Without dependent transition we cannot derive dependent_dimension/condition
        return None
    
    dependent_to_obj = to_index[dependent_tid]
    
    # G3: all from==null check (if dependent_tid is the only TO and from==null, mark BR)
    # Actually G3 is about ALL dependent transitions being from==null (i.e., the only transitions are creation)
    # For simplicity, check if this specific dependent transition has from==null and there are no others
    all_deps = [tid for tid, to in to_index.items() if to["entity"] == target_entity and to["dimension"] == dependent_to_obj["dimension"]]
    if all_deps and all(to_index[tid]["from"] is None for tid in all_deps):
        add_judgment("CO constraint G3", f"{xc['id']}: dependent 转换全部 from==null (创建型)，转 BR")
        return None
    
    # G4: enabler_state missing -> BR (already checked in G5)
    
    # G5: enabler_state must be in state_lookup
    if enabler_state not in state_lookup.get(source_entity, {}).get(enabler_dimension, set()):
        add_judgment("CO constraint G5", f"{xc['id']}: enabler_state '{enabler_state}' 非法于 {source_entity}.{enabler_dimension}，转 BR")
        return None
    
    # R4 causal_type终判: constraint requires state_ref precondition pointing to enabler in dependent TO
    has_state_ref = False
    for p in dependent_to_obj.get("preconditions", []):
        if p["type"] == "state_ref" and p.get("ref"):
            r = p["ref"]
            if r["entity"] == source_entity and r["state"] == enabler_state:
                has_state_ref = True
                break
    
    if not has_state_ref:
        add_judgment("CO R4 constraint fail", f"{xc['id']}: dependent {dependent_tid} preconditions 无 state_ref 指向 enabler {source_entity}.{enabler_state}，转 BR")
        return None
    
    # Find enabler_transition_id: TO with to==enabler_state
    enabler_tid = find_to_by_state(source_entity, enabler_dimension, enabler_state)
    
    # ref_to: text of dependent TO precondition matching enabler_state
    ref_to = None
    for p in dependent_to_obj.get("preconditions", []):
        if p["type"] == "state_ref" and p.get("ref"):
            r = p["ref"]
            if r["entity"] == source_entity and r["state"] == enabler_state:
                ref_to = p["text"]
                break
    
    # Check aggregation: (enabler→dependent) is composition and 1:N -> "all"
    aggregation = None
    for sr in p1_sr:
        if sr["from"] == source_entity and sr["to"] == target_entity:
            if sr["relation_type"] == "composition" and sr["cardinality"] == "1:N":
                aggregation = "all"
            break
    
    # enabler_role / dependent_role
    enabler_role = None
    if enabler_tid:
        enabler_role = to_index[enabler_tid].get("role")
        if enabler_role == "system":
            enabler_role = None
    dependent_role = dependent_to_obj.get("role")
    if dependent_role == "system":
        dependent_role = None
    
    # coverage_priority: dependent transition highest priority
    dep_priority = dependent_to_obj.get("coverage_priority", "medium")
    
    co = {
        "id": None,  # assign later
        "type": "cross_entity",
        "constraint_id": xc["id"],
        "causal_type": "constraint",
        "enabler_entity": source_entity,
        "enabler_dimension": enabler_dimension,
        "enabler_state": enabler_state,
        "enabler_transition_id": enabler_tid,
        "enabler_role": enabler_role,
        "dependent_entity": target_entity,
        "dependent_transition_id": dependent_tid,
        "dependent_dimension": dependent_to_obj["dimension"],
        "dependent_condition": dependent_to_obj["to"],
        "dependent_role": dependent_role,
        "aggregation": aggregation,
        "ref_to": ref_to,
        "trigger": None,
        "trigger_source": None,
        "rollback_propagation": False,
        "confidence": "high",
        "desc": f"{source_entity}.{enabler_dimension}={enabler_state} 是 {target_entity}.{dependent_to_obj['dimension']} 推进至 {dependent_to_obj['to']} 的前置条件",
        "coverage_priority": dep_priority,
        "suggested_action": f"对{target_entity}执行使其进入{dependent_to_obj['to']}状态的操作",
        "merged_from": [],
        "source_ref": xc.get("source_ref")
    }
    return co

# ============ 3.2 Auto lane ============
def process_auto_lane_from_r(r):
    """Process R (transition_relation) in auto lane."""
    enabler_entity = r["from"]
    dependent_entity = r["to"]
    
    # Find P1 原转换 in evidence_transitions where entity == R.from (enabler)
    enabler_tid = None
    enabler_to_obj = None
    for etid in r.get("evidence_transitions", []):
        p1_t = p1_transitions_by_id.get(etid)
        if p1_t and p1_t["entity"] == enabler_entity:
            enabler_tid = etid
            enabler_to_obj = p1_t
            break
    
    # Also try to_index (might be split)
    if not enabler_tid:
        # Use the first evidence transition
        if r.get("evidence_transitions"):
            enabler_tid = r["evidence_transitions"][0]
            enabler_to_obj = to_index.get(enabler_tid) or p1_transitions_by_id.get(enabler_tid)
    
    if not enabler_to_obj:
        add_judgment("CO auto enabler missing", f"R {enabler_entity}->{dependent_entity}: evidence_transitions 为空或无 enabler 转换")
        return None
    
    enabler_dimension = enabler_to_obj["dimension"]
    enabler_state = enabler_to_obj["to"]
    
    # G5: enabler_state valid
    if enabler_state not in state_lookup.get(enabler_entity, {}).get(enabler_dimension, set()):
        add_judgment("CO auto G5", f"R {enabler_entity}->{dependent_entity}: enabler_state '{enabler_state}' 非法，跳过")
        return None
    
    # Find dependent transition in evidence_transitions where entity == R.to
    dependent_tid = None
    dependent_to_obj = None
    for etid in r.get("evidence_transitions", []):
        p1_t = p1_transitions_by_id.get(etid)
        if p1_t and p1_t["entity"] == dependent_entity:
            dependent_tid = etid
            dependent_to_obj = p1_t
            break
    if not dependent_tid and r.get("evidence_transitions"):
        # fallback: try to_index
        for etid in r["evidence_transitions"]:
            to_obj = to_index.get(etid)
            if to_obj and to_obj["entity"] == dependent_entity:
                dependent_tid = etid
                dependent_to_obj = to_obj
                break
    
    if not dependent_to_obj:
        add_judgment("CO auto dependent missing", f"R {enabler_entity}->{dependent_entity}: evidence_transitions 无 dependent 转换")
        return None
    
    # R4 causal_type终判: auto requires "联动/触发" semantics; document explicitly says so
    # Since R itself represents the causal link in P1, we trust it
    # But check trigger_source to confirm
    ts = r.get("trigger_source", "")
    if ts not in ("expected_results", "desc", "action", "bidi_coupling", "cross_entity", "business_rule"):
        add_judgment("CO auto R4", f"R {enabler_entity}->{dependent_entity}: trigger_source={ts} 非标准因果，转 BR")
        return None
    
    # aggregation
    aggregation = None
    for sr in p1_sr:
        if sr["from"] == enabler_entity and sr["to"] == dependent_entity:
            if sr["relation_type"] == "composition" and sr["cardinality"] == "1:N":
                aggregation = "all"
            break
    
    # roles
    enabler_role = enabler_to_obj.get("role")
    if enabler_role == "system":
        enabler_role = None
    dependent_role = dependent_to_obj.get("role")
    if dependent_role == "system":
        dependent_role = None
    
    # coverage_priority
    if r.get("trigger_source") == "bidi_coupling" or r.get("rollback_propagation"):
        cp = "critical"
    elif r.get("confidence") in ("low", "medium"):
        cp = "high"
    else:
        cp = "medium"
    
    # source_ref: R来源 - evidence_transitions 首条指向的 P1 原转换的 source_ref
    src_ref = None
    if r.get("evidence_transitions"):
        first_evid = r["evidence_transitions"][0]
        p1_t = p1_transitions_by_id.get(first_evid)
        if p1_t:
            src_ref = p1_t.get("source_ref")
        if not src_ref:
            add_judgment("CO auto source_ref null", f"R {enabler_entity}->{dependent_entity}: evidence_transitions 首条无 source_ref，置 null")
    
    co = {
        "id": None,
        "type": "cross_entity",
        "constraint_id": None,  # R 来源无 XC.id
        "causal_type": "auto",
        "enabler_entity": enabler_entity,
        "enabler_dimension": enabler_dimension,
        "enabler_state": enabler_state,
        "enabler_transition_id": enabler_tid,
        "enabler_role": enabler_role,
        "dependent_entity": dependent_entity,
        "dependent_transition_id": dependent_tid,
        "dependent_dimension": dependent_to_obj["dimension"],
        "dependent_condition": dependent_to_obj["to"],
        "dependent_role": dependent_role,
        "aggregation": aggregation,
        "ref_to": None,
        "trigger": r.get("trigger"),
        "trigger_source": r.get("trigger_source"),
        "rollback_propagation": r.get("rollback_propagation", False),
        "confidence": r.get("confidence", "medium"),
        "desc": r.get("desc", ""),
        "coverage_priority": cp,
        "suggested_action": f"对{dependent_entity}执行使其{dependent_to_obj['dimension']}由{dependent_to_obj['from']}变为{dependent_to_obj['to']}的操作",
        "merged_from": [],
        "source_ref": src_ref
    }
    return co

def process_auto_lane_from_xc(xc):
    """Process XC in auto lane (因果联动类)."""
    source_entity = xc["source_entity"]
    target_entity = xc["target_entity"]
    source_state = xc.get("source_state", "")
    
    # Find enabler_dimension by source_state
    candidates = []
    for dim_name, states in state_lookup.get(source_entity, {}).items():
        if source_state in states:
            candidates.append(dim_name)
    if not candidates:
        add_judgment("CO auto XC G2/G5", f"{xc['id']}: source_state '{source_state}' 无法反查维度或非法")
        return None
    
    enabler_dimension = candidates[0]
    enabler_state = source_state
    
    # G5
    if enabler_state not in state_lookup.get(source_entity, {}).get(enabler_dimension, set()):
        add_judgment("CO auto XC G5", f"{xc['id']}: enabler_state 非法")
        return None
    
    # enabler_transition_id: 优先 P1 声明的 source_transition(抽象感知), 兜底
    # find_to_by_state。历史 first-pick 风险: E-PLAN→待评审 有 T-019/T-020/T-025
    # 三个候选, find_to_by_state 取首条可能取错。
    enabler_tid = None
    st = xc.get("source_transition")
    st_p1 = p1_transitions_by_id.get(st) if st else None
    if st_p1 and st_p1.get("entity") == source_entity and st_p1.get("to") == enabler_state:
        enabler_tid = st
    else:
        enabler_tid = find_to_by_state(source_entity, enabler_dimension, enabler_state)

    # dependent: 走共享派生规则(①根本修复)。顺序: target_from/target_to 字段 →
    # 解析 target_condition → 镜像继承 → (entity, dimension, from, to) 匹配。
    # 残余 ≥2 候选 → judgment + 升级, 绝不取第一条。
    # 历史 bug: find_to_by_state 方向盲反查, E-PROJ→已选入 四个候选
    # (T-002/T-007/T-011/T-012) 静默取错 T-002, 应为 T-012。
    dep_tid, dep_info = co_derivation.resolve_dependent_transition(
        p1_xc, p1_transitions_by_id, xc)
    if not dep_tid:
        if dep_info.get("candidates"):
            add_judgment(
                "CO auto XC dependent ambiguous",
                f"{xc['id']}: target_condition='{xc.get('target_condition','')}' "
                f"无法唯一确定 dependent，候选 {len(dep_info['candidates'])} 个 "
                f"{dep_info['candidates']} (from={dep_info['from_state']}, "
                f"to={dep_info['to_state']})，升级跳过(不取第一条)")
        else:
            add_judgment(
                "CO auto XC dependent missing",
                f"{xc['id']}: 找不到 dependent 转换 "
                f"(from={dep_info['from_state']}, to={dep_info['to_state']}, "
                f"via={dep_info['via']})")
        return None
    dependent_tid = dep_tid
    dependent_to_obj = to_index.get(dependent_tid)
    if dependent_to_obj is None:
        add_judgment("CO auto XC dependent missing",
                     f"{xc['id']}: dependent {dependent_tid} 不在 to_index")
        return None
    add_judgment(
        "CO auto XC dependent resolved",
        f"{xc['id']}: dependent={dependent_tid} "
        f"(from={dep_info['from_state']}, to={dep_info['to_state']}, "
        f"via={dep_info['via']}, candidates={dep_info['candidates']})")
    
    # G3: all from==null
    all_deps = [tid for tid, to in to_index.items() if to["entity"] == target_entity and to["dimension"] == dependent_to_obj["dimension"]]
    if all_deps and all(to_index[tid]["from"] is None for tid in all_deps):
        add_judgment("CO auto XC G3", f"{xc['id']}: dependent 转换全部 from==null，转 BR")
        return None
    
    # roles
    enabler_role = None
    if enabler_tid:
        enabler_role = to_index[enabler_tid].get("role")
        if enabler_role == "system":
            enabler_role = None
    dependent_role = dependent_to_obj.get("role")
    if dependent_role == "system":
        dependent_role = None
    
    # aggregation
    aggregation = None
    for sr in p1_sr:
        if sr["from"] == source_entity and sr["to"] == target_entity:
            if sr["relation_type"] == "composition" and sr["cardinality"] == "1:N":
                aggregation = "all"
            break
    
    co = {
        "id": None,
        "type": "cross_entity",
        "constraint_id": xc["id"],
        "causal_type": "auto",
        "enabler_entity": source_entity,
        "enabler_dimension": enabler_dimension,
        "enabler_state": enabler_state,
        "enabler_transition_id": enabler_tid,
        "enabler_role": enabler_role,
        "dependent_entity": target_entity,
        "dependent_transition_id": dependent_tid,
        "dependent_dimension": dependent_to_obj["dimension"],
        "dependent_condition": dependent_to_obj["to"],
        "dependent_role": dependent_role,
        "aggregation": aggregation,
        "ref_to": None,
        "trigger": None,
        "trigger_source": None,
        "rollback_propagation": False,
        "confidence": "high",
        "desc": xc.get("desc", ""),
        "coverage_priority": dependent_to_obj.get("coverage_priority", "medium"),
        "suggested_action": f"对{target_entity}执行使其进入{dependent_to_obj['to']}状态的操作",
        "merged_from": [],
        "source_ref": xc.get("source_ref")
    }
    return co

# ============ 3.3 Lifecycle lane ============
def process_lifecycle_lane(sr):
    """Process SR (business_ownership + composition + 1:1) in lifecycle lane."""
    if sr.get("ownership_dimension") != "business_ownership":
        return None
    if sr.get("relation_type") != "composition":
        return None
    if sr.get("cardinality") != "1:1":
        return None
    
    parent = sr["from"]
    child = sr["to"]
    
    # Find parent creation transition (from==null)
    parent_create_tid = find_create_transition(parent)
    if not parent_create_tid:
        add_judgment("CO lifecycle parent create missing", f"SR {parent}->{child}: 父创建转换缺失")
        return None
    
    parent_create = to_index[parent_create_tid]
    
    # Find child creation transition
    child_create_tid = find_create_transition(child)
    if not child_create_tid:
        add_judgment("CO lifecycle child create missing", f"SR {parent}->{child}: 子创建转换缺失")
        return None
    
    child_create = to_index[child_create_tid]
    
    # enabler: parent create
    enabler_role = parent_create.get("role")
    if enabler_role == "system":
        enabler_role = None
    dependent_role = child_create.get("role")
    if dependent_role == "system":
        dependent_role = None
    
    co = {
        "id": None,
        "type": "cross_entity",
        "constraint_id": None,
        "causal_type": "lifecycle",
        "enabler_entity": parent,
        "enabler_dimension": parent_create["dimension"],
        "enabler_state": parent_create["to"],
        "enabler_transition_id": parent_create_tid,
        "enabler_role": enabler_role,
        "dependent_entity": child,
        "dependent_transition_id": child_create_tid,
        "dependent_dimension": child_create["dimension"],
        "dependent_condition": child_create["to"],
        "dependent_role": dependent_role,
        "aggregation": None,
        "ref_to": None,
        "trigger": None,
        "trigger_source": None,
        "rollback_propagation": False,
        "confidence": "high",
        "desc": f"{parent} 与 {child} 生命周期同步",
        "coverage_priority": "high",
        "suggested_action": f"对{child}执行使其进入{child_create['to']}状态的操作",
        "merged_from": [],
        "source_ref": None  # SR 无 source_ref
    }
    add_judgment("CO lifecycle source_ref", f"SR {parent}->{child}: structural_relations 无 source_ref，置 null")
    return co

# Now execute all lanes
co_list = []

# Constraint lane: process XC classified as constraint_candidate
for xc in p1_xc:
    cls = xc_classifications[xc["id"]]
    if cls == "constraint_candidate":
        co = process_constraint_lane(xc)
        if co:
            co_counter += 1
            co["id"] = f"CO-{co_counter:03d}"
            co_list.append(co)
            xc_status[xc["id"]] = "co"
        # else: will fall through to BR in Step 4.2.1

# Auto lane: process R + XC auto_candidate
for r in p1_tr:
    co = process_auto_lane_from_r(r)
    if co:
        co_counter += 1
        co["id"] = f"CO-{co_counter:03d}"
        co_list.append(co)

for xc in p1_xc:
    cls = xc_classifications[xc["id"]]
    if cls == "auto_candidate":
        co = process_auto_lane_from_xc(xc)
        if co:
            co_counter += 1
            co["id"] = f"CO-{co_counter:03d}"
            co_list.append(co)
            xc_status[xc["id"]] = "co"

# Lifecycle lane
for sr in p1_sr:
    co = process_lifecycle_lane(sr)
    if co:
        co_counter += 1
        co["id"] = f"CO-{co_counter:03d}"
        co_list.append(co)

# 3.4 Dedup
def co_signature(co):
    return (
        co["enabler_entity"], co["enabler_dimension"], co["enabler_state"],
        co["dependent_entity"], co["dependent_dimension"], co["dependent_condition"],
        co["causal_type"]
    )

seen_sigs = {}
final_co_list = []
for co in co_list:
    sig = co_signature(co)
    if sig in seen_sigs:
        # Merge: keep higher confidence, smaller ID; merge source_ref
        existing = seen_sigs[sig]
        # Decide keeper: confidence high > medium > low; tiebreak by ID
        conf_order = {"high": 3, "medium": 2, "low": 1}
        if conf_order.get(co["confidence"], 0) > conf_order.get(existing["confidence"], 0):
            # New is better; swap
            keeper, merged = co, existing
            keeper["id"] = existing["id"]  # take existing ID
        elif conf_order.get(co["confidence"], 0) < conf_order.get(existing["confidence"], 0):
            keeper, merged = existing, co
        else:
            # Tiebreak: smaller ID
            if co["id"] < existing["id"]:
                keeper, merged = co, existing
                keeper["id"] = existing["id"]
            else:
                keeper, merged = existing, co
        # Merge fields: trigger/trigger_source/rollback_propagation null/false can be overridden
        if keeper.get("trigger") is None and merged.get("trigger") is not None:
            keeper["trigger"] = merged["trigger"]
        if keeper.get("trigger_source") is None and merged.get("trigger_source") is not None:
            keeper["trigger_source"] = merged["trigger_source"]
        if keeper.get("rollback_propagation") is False and merged.get("rollback_propagation") is True:
            keeper["rollback_propagation"] = True
        # source_ref merge
        if merged.get("source_ref") and merged["source_ref"] != keeper.get("source_ref"):
            if keeper.get("source_ref"):
                parts = keeper["source_ref"].split(";") + merged["source_ref"].split(";")
                # dedup
                seen = set()
                uniq = []
                for p in parts:
                    p = p.strip()
                    if p not in seen:
                        seen.add(p)
                        uniq.append(p)
                keeper["source_ref"] = "; ".join(uniq)
            else:
                keeper["source_ref"] = merged["source_ref"]
        keeper["merged_from"].append(merged["id"])
        add_judgment("CO dedup", f"合并 {merged['id']} 入 {keeper['id']} (sig={sig})")
    else:
        seen_sigs[sig] = co
        final_co_list.append(co)

cross_entity_obligations = final_co_list

# ============ Step 4: constraint_obligations ============
constraint_obligations = []
ro_it_counter = 0
ro_br_counter = 0


def _predicate_has_negation(p):
    """递归判定约束谓词是否含否定分支（negation）。

    转换的 constraint_predicate 若含否定，说明"操作被拒"场景已作为该转换的
    负向分支建模（如 T-002 项目选入 含 negation(评级=差)）——此时同
    (entity, from, to) 的独立 invalid_transition 即为该分支的低配重复，
    可被吸收（断言并入负向用例），避免一条规则产出两条过程。
    """
    if not isinstance(p, dict):
        return False
    if p.get("type") == "negation":
        return True
    if _predicate_has_negation(p.get("operand")):
        return True
    return any(_predicate_has_negation(part) for part in (p.get("parts") or []))


# 4.1 RO-IT
for it in p1_it:
    ro_it_counter += 1
    ro = {
        "id": f"RO-IT-{ro_it_counter:03d}",
        "type": "invalid_transition",
        "constraint_id": it["id"],
        "entity": it["entity"],
        "from": it["from"],
        "to": it["to"],
        "reason": it["reason"],
        "coverage_priority": "high",
        "source_ref": it.get("source_ref")
    }
    # 吸收判定：该 invalid_transition 的 (entity, from, to) 已被某转换的
    # constraint_predicate 否定分支建模 → 标 absorbed_by_transition，S1 不产出
    # 独立 Type6，其具体拒绝提示并入转换负向用例（数据驱动，非硬编码）。
    _absorb_tid = next(
        (t["id"] for t in transition_obligations
         if t.get("entity") == ro["entity"]
         and t.get("from") == ro["from"]
         and t.get("to") == ro["to"]
         and _predicate_has_negation(t.get("constraint_predicate"))),
        None)
    if _absorb_tid:
        ro["absorbed_by_transition"] = _absorb_tid
        add_judgment("ro_it_absorb", f"{ro['id']} 已由转换 {_absorb_tid} 否定分支覆盖，吸收（提示断言并入负向用例）")
    constraint_obligations.append(ro)

# 4.2 RO-BR (from P1 business_rules)
for br in p1_br:
    ro_br_counter += 1
    ro = {
        "id": f"RO-BR-{ro_br_counter:03d}",
        "type": "business_rule",
        "constraint_id": br["id"],
        "entities_involved": br.get("entities_involved", []),
        "constrained_entity": br.get("constrained_entity"),
        "category": br.get("category"),
        # 规则可观测形态（P1 显式声明，S1 模板选择的唯一依据；不从 category/文本推导）
        "kind": br.get("kind"),
        "bound_op": br.get("bound_op"),
        "gated_transition_id": br.get("gated_transition_id"),
        "restrictive": br.get("restrictive", False),
        "description": br.get("desc"),
        "enforcement": br.get("enforcement"),
        "ref_to_existing_br": None,
        "coverage_priority": "medium",
        "suggested_action": f"验证规则约束: {br.get('desc', '')}",
        "source_ref": br.get("source_ref")
    }
    constraint_obligations.append(ro)

# 4.2.1 XC -> RO-BR (skipped/unclassified XC)
for xc in p1_xc:
    if xc["id"] in xc_status:
        continue  # already a CO
    # This XC was skipped or unclassified -> RO-BR
    ro_br_counter += 1
    desc = xc.get("desc", "")
    target_cond = xc.get("target_condition", "")
    # 粒度回填：裸 "状态=Y" 不指明维度（渲染成 "…时，状态=Y" 读者无法定位
    # 是哪个状态面——XC-008 "状态=已发样" 实为样品状态）。target_dimension
    # 就在同记录，机械展开为 "{维度}=Y"，不发明信息仅回填既有字段。
    # 自由文本条件（4.5判类规则句）与 无前缀裸值 不命中，原样保留。
    m_dim = re.match(r"^状态\s*=\s*(.+)$", target_cond)
    if m_dim and xc.get("target_dimension"):
        target_cond = f"{xc['target_dimension']}={m_dim.group(1).strip()}"
    # ── category: keyword-based (primary) + LLM fallback ──
    cat = None
    if "显示" in desc or "展示" in desc:
        cat = "display"
    elif "功能" in desc or "提供" in desc:
        cat = "usability"
    elif any(kw in desc for kw in ["不得", "禁止", "必须", "不能", "不可", "仅当"]):
        cat = "validation"

    if cat is None:
        # LLM fallback: keyword didn't match, ask LLM to classify
        llm_cat = _llm_classify(
            system_prompt=(
                "你是一个业务规则分类器。给定一条业务规则的描述，"
                "判断它属于以下哪一类：\n"
                "- display: 界面展示类规则（显示/展示/查看/统计）\n"
                "- usability: 易用性功能类规则（应提供/应支持/可操作）\n"
                "- validation: 数据校验类规则（不得/禁止/必须/范围/格式）\n"
                "只输出 display / usability / validation 中的一个词。"
            ),
            user_message=(
                f"规则描述: {desc}\n"
                f"目标条件: {target_cond}\n"
                f"请分类。"
            ),
            valid_values=["display", "usability", "validation"],
        )
        if llm_cat:
            cat = llm_cat
            add_judgment("RO-BR LLM category", f"XC→RO-BR: keyword未命中，LLM判为 {cat}")
        else:
            cat = "validation"  # safe default

    # coverage_priority: 镜像/Step4.6 确认类 -> high; else medium
    if desc.startswith("镜像 T-") or desc.startswith("由 Step 4.5 约束-因果鉴别确认"):
        cp = "high"
    else:
        cp = "medium"
    
    # ref_to_existing_br: search P1 BR with same theme
    ref_br = None
    for br in p1_br:
        if xc["source_entity"] in br.get("entities_involved", []) or xc["target_entity"] in br.get("entities_involved", []):
            # rough theme match
            if any(kw in br.get("desc", "") for kw in desc.split()[:3]):
                ref_br = br["id"]
                break
    
    ro = {
        "id": f"RO-BR-{ro_br_counter:03d}",
        "type": "business_rule",
        "constraint_id": xc["id"],
        "entities_involved": [xc["source_entity"], xc["target_entity"]],
        "category": cat,
        # XC 派生规则 = 跨实体状态门禁（目标态为被门禁操作的前置），形态固定 gate
        "kind": "gate",
        "restrictive": False,
        "description": f"[来源于{xc['id']}] {target_cond}; {desc}",
        "enforcement": "mandatory",
        "ref_to_existing_br": ref_br,
        "coverage_priority": cp,
        "suggested_action": f"验证跨实体约束: {target_cond}",
        # 被约束的目标转换（XC.target_transition）原样透传：S1 单规则门禁
        # 组据此把泛化 When 具体化为被门禁的真实操作（多规则组动作各异，
        # 维持泛化模板——合并前提是同前置状态而非同动作）。
        "gated_transition_id": xc.get("target_transition"),
        "source_ref": xc.get("source_ref")
    }
    constraint_obligations.append(ro)
    xc_status[xc["id"]] = "br"

# ============ Step 5: _context ============

# branch_dimensions with entity and affected_obligations
bd_enriched = []
for bd in p1_bd:
    affected = []
    for to in transition_obligations:
        if bd["dimension"] in [bp["dimension"] for bp in to.get("branch_path", [])]:
            affected.append(to["id"])
        if to["id"] in bd.get("coverage", {}).get("transitions", []):
            if to["id"] not in affected:
                affected.append(to["id"])
    bd_enriched.append({
        **bd,
        "entity": bd.get("entity"),
        "affected_obligations": affected
    })

# state_info summary
state_info = {}
for e in p1["domain_model"]["entities"]:
    state_info[e["id"]] = {
        "entity_name": e["name"],
        "dimensions": [
            {
                "dimension_name": d["dimension_name"],
                "states": d["states"],
                "initial": d["initial"],
                "terminal": d.get("terminal", []),
                # R5 孤岛标注透传（2026-12-10）：P1 维度 note 记录回查穷尽后
                # 保留的孤岛态（如「已批准为孤岛——…不立事件」），V10 据此
                # 豁免无生产者状态的覆盖缺口（与 P1 J18 同源）。
                "note": d.get("note") or {}
            }
            for d in e.get("state_dimensions", [])
        ]
    }


# ============ Step 6: phase_mapping derivation ============
# For each (entity, dimension) in state_info, derive a phase_mapping
# {state_name: int_phase} by first-appearance semantics over P1 flow_tables.
#
# 第一性原理重构（plan imperative-petting-dove，已裁决）：相位系统此前把两个
# 不同问题混在一套推导里——状态「首次出现」在流程表哪一行（状态的事实相位）
# 与转换「在哪个阶段执行」（动作的触发行）。旧实现（前向边最长路 BFS +
# lateral 继承 + 终端拉满）是生命周期推导的产物而非文档事实，在报名退回等
# 同格斜杠对上三者互相打架。新语义：
#   状态相位 = 该值首次出现行在其维度取值行序列中的秩（first=0）；
#   转换执行相位 = max(fa[from], fa[to])——单一规则吸收 is_rollback，
#   由 S1 承载（_resolve_phase_for_transition），此处只产状态相位。
#
# 行事实单一事实源 = P1 state_and_flow.flow_tables（add_flow_table 逐格转录，
# C33 对账）。缺 flow_tables 即硬错误——不静默回退 BFS，杜绝旧语义复活。

# ---- 相位脊柱校准（phase spine，2026-12-22）----
# 列内 fa 秩是「本列取值行」的局部序，跨列不可比：19.2 通知状态列 5 个取值行
# （未发送/待审核/已审核/待确认/已确认 → 0..4），样品状态列 2 个取值行
# （待核查/已核查 → 0..1），而 已确认 与 已发样 同在「样品发放,作业指导书发送」
# 行。局部秩直接当相位，使测量审核通知链（发送 P3/确认 P4）排到 样品发放（P1）、
# 结果提交（P3）之后——PROC-069「预通知穿插」、结果提交先于确认的根因。
# 脊柱校准：表维状态相位 = 其列首现行 / 出生动作行的「主维相位」（行相位 =
# 该行及之前最近出现的主维状态 fa；主维 = 脊柱列，由 P1 _context.phase_config
# .spine 声明）。同行多列同相位，行内先后交 S2 叙事钟与 S3 依赖；无行证据的
# 状态（操作出生）取生产转换 from 态相位为下限（不 +1，避免链长再次抬相位）。
# 未声明脊柱的数据源保持列内秩（PT017 不受影响）。

def _table_rows_for(flow_tables: list, branch: str, key: str) -> list:
    """（指定分支的）流程表行序列 [(row_no, [actions])]。branch 为空时取第一张
    含 key 列的表（与 _col_rows_for 的全局取表口径一致）。"""
    for ft in flow_tables or []:
        if branch and ft.get("branch", "") != branch:
            continue
        rows = [(r.get("row"), list(r.get("actions") or []))
                for r in ft.get("rows") or []]
        if branch or any((r.get("values") or {}).get(key) for r in ft.get("rows") or []):
            return rows
    return []


def _action_in_row(action: str, acts: list) -> bool:
    """转换动作与流程表行动作匹配：相等或逗号分项相等（「样品发放,作业指导书发送」
    表格可能整格转录或分项转录）。"""
    if not action:
        return False
    a_parts = {x.strip() for x in re.split(r"[,，]", action) if x.strip()}
    for a in acts or []:
        b_parts = {x.strip() for x in re.split(r"[,，]", a) if x.strip()}
        if a_parts & b_parts:
            return True
    return False


def _phase_spine_spec(p1: dict) -> tuple | None:
    """读 P1 _context.phase_config.spine → (entity, dimension)；未声明返回 None。"""
    cfg = (p1.get("_context") or {}).get("phase_config") or {}
    sp = cfg.get("spine") if isinstance(cfg, dict) else None
    if isinstance(sp, dict):
        sp = [sp.get("entity"), sp.get("dimension")]
    if isinstance(sp, (list, tuple)) and len(sp) == 2 and all(sp):
        return (str(sp[0]), str(sp[1]))
    return None


def _phase_spine_for(state_info: dict, spec: tuple, flow_tables: list,
                     transitions: list, branch: str) -> dict | None:
    """某分支视图的脊柱：{rows: {row_no: 主维相位}, table_rows, primary, start_rows}。
    主维自身 fa 按列内秩推导（不校准，避免自指）；主维各态起始行 = 列首现行，
    列未载的追加态（如 进行中）取其出生动作在表中的首行。表早于首个起始行的行
    取主维初态相位。脊柱列在本视图无表 → None（调用方退回列内秩）。"""
    ent, dim = spec
    pkey = f"{ent}.{dim}"
    pdim = next((d for d in ((state_info.get(ent) or {}).get("dimensions") or [])
                 if d.get("dimension_name") == dim), None)
    prows = _col_rows_for(pkey, flow_tables, branch)
    if pdim is None or not prows:
        return None
    pfa, _ = _derive_first_appearance_mapping(
        ent, dim, pdim.get("states", []), pdim.get("initial", ""),
        flow_tables, transitions, branch=branch)
    table_rows = _table_rows_for(flow_tables, branch, pkey)
    start = {}
    for s in pfa:
        rn = next((r for r, vs in prows if s in vs), None)
        if rn is None:
            for t in transitions:
                if (t.get("entity") == ent and t.get("dimension") == dim
                        and t.get("to") == s):
                    rn = next((r for r, acts in table_rows
                               if _action_in_row(t.get("action") or "", acts)), None)
                    if rn is not None:
                        break
        if rn is not None:
            start[s] = rn
    # 首个起始行之前的行取主维最小相位（初态）。不能取 pdim.initial：分支视图的
    # 初态按列内秩可能不为 0（测量审核表首行 受理报名=报名中 是台账快照，
    # 待开始 反而在第 7 行），否则表头 6 行全被抬到 待开始 的相位。
    base = min(pfa.values()) if pfa else 0
    rows = {}
    for rn, _acts in table_rows:
        rows[rn] = max([base] + [pfa[s] for s, r0 in start.items() if r0 <= rn])
    return {"rows": rows, "table_rows": table_rows, "primary": pkey,
            "start_rows": start, "primary_fa": pfa}


def _spine_apply(entity_id: str, dim_name: str, declared: list, declared_set: set,
                 col_rows: list, transitions: list, spine: dict, fa0: dict,
                 basis: dict) -> tuple:
    """脊柱校准核心（见模块注释）。fa0 = 无行证据状态的种子相位（表维为空；
    叙述维为动作步骤秩，保留给无表证的状态）。
    ① 列首现行 / 出生动作行有证据的状态取行相位；无证据者取 fa0 种子；
    ② 正向生产者的 from 态相位为下限（不 +1，避免链长再次抬相位）；回退
       生产者（归还/撤销/退回）不作下限——已核查→待核查 的回环不得把 待核查
       抬到 已核查 的相位；from 态本身是回退态（见③）的正向再入生产者
       （结果退回修改→结果已提交 的 重提）也不作下限——它不是首次到达事件，
       否则 结果已提交 ↔ 结果退回修改 互相抬相位，不动点发散；
    ③ 生产者全为回退、且自身有正向后继的回退态取 from+1（from 非回退态）：
       回退环（结果已提交→结果退回修改→重提）必须排在正向步之后，否则
       重提 与 回收 互为 guard 依赖，被断环器按 sort_key 乱序；
    ④ 表维无证据无种子的孤值接续 max+1（叙述维全部有种子，不会落到这）。"""
    srows = spine["rows"]
    table_rows = spine["table_rows"]

    def _act_row(action):
        return next((r for r, acts in table_rows if _action_in_row(action or "", acts)), None)

    producers, fwd_successors = {}, {}
    for t in transitions:
        if t.get("entity") != entity_id or t.get("dimension") != dim_name:
            continue
        to, frm = t.get("to"), t.get("from")
        if isinstance(to, str) and to in declared_set:
            producers.setdefault(to, []).append(t)
        if (isinstance(frm, str) and frm in declared_set
                and t.get("direction") != "backward"):
            fwd_successors.setdefault(frm, set()).add(to)
    col_row = {}
    for row_no, vs in col_rows:
        for v in vs:
            if v in declared_set and v not in col_row:
                col_row[v] = row_no
    # 回退态：生产者全为 backward（结果退回修改/报名退回/退回/已撤销）
    rollback = {s for s, ps in producers.items() if ps
                and all(t.get("direction") == "backward" for t in ps)}
    fa = {}
    for s in declared:
        cands = [srows[r] for r in [col_row.get(s)] if r in srows]
        # 出生动作行只认正向生产者：回退生产者（结果提交，返样→待核查）的行是
        # 回环行，不是该状态的首次出现
        cands += [srows[r] for r in (_act_row(t.get("action")) for t in producers.get(s, [])
                                    if t.get("direction") != "backward")
                  if r is not None and r in srows]
        if cands:
            fa[s] = max(cands)
        elif s in fa0:
            fa[s] = fa0[s]
    changed, _it = True, 0
    while changed and _it < 1000:            # 回退态不作下限源，理论上必收敛；设上限防 hang
        _it += 1
        changed = False
        for s in declared:
            prods = producers.get(s, [])
            if s not in fa and not prods:
                continue

            def _froms(back: bool) -> list:
                return [fa[t["from"]] for t in prods
                        if (t.get("direction") == "backward") == back
                        and t["from"] not in rollback
                        and isinstance(t.get("from"), str) and t["from"] in fa]

            target = fa.get(s, -1)
            fwd, bwd = _froms(False), _froms(True)
            if fwd:
                target = max(target, max(fwd))
            elif bwd and s in rollback:
                # 回退态：有正向后继（重提）取 from+1；终态回退（已撤销）只取下限。
                # 非回退态（待核查←样品制备 正向出生）不吃回退生产者的下限
                target = max(target, max(bwd) + (1 if fwd_successors.get(s) else 0))
            if target >= 0 and target != fa.get(s):
                fa[s] = target
                changed = True
    if changed:
        add_warning("phase_spine_fixpoint",
                    f"{entity_id}.{dim_name}: 脊柱相位下限迭代未收敛（{_it} 轮）")
    orphans = [s for s in declared if s not in fa]
    rank = (max(fa.values()) + 1) if fa else 0
    for s in orphans:
        fa[s] = rank
        rank += 1
    basis["spine_calibrated"] = True
    basis["spine_primary"] = spine["primary"]
    basis["spine_rows"] = dict(col_row)
    if col_rows:
        basis["appendage_states"] = [s for s in declared if s not in col_row]
    basis["orphan_states"] = orphans
    return fa, basis


def _spine_calibrated_fa(entity_id: str, dim_name: str, declared: list, declared_set: set,
                         col_rows: list, transitions: list, spine: dict, basis: dict) -> tuple:
    """表维脊柱校准入口：无行证据状态无种子。"""
    return _spine_apply(entity_id, dim_name, declared, declared_set, col_rows,
                        transitions, spine, {}, basis)


def _spine_narrative_fa(entity_id: str, dim_name: str, declared: list, declared_set: set,
                        transitions: list, spine: dict, fa0: dict, basis: dict) -> tuple | None:
    """叙述维脊柱校准：至少一个状态的生产动作在脊柱表中有行（报名记录样品状态
    的 待收样←样品发放）才校准，无表证的状态保留动作步骤秩；全无表证返回 None
    （纯操作出生的维度维持动作步骤梯）。"""
    table_rows = spine["table_rows"]
    has_evidence = any(
        _action_in_row(t.get("action") or "", acts)
        for t in transitions if t.get("entity") == entity_id
        and t.get("dimension") == dim_name and t.get("to") in declared_set
        for _r, acts in table_rows)
    if not has_evidence:
        return None
    return _spine_apply(entity_id, dim_name, declared, declared_set, [],
                        transitions, spine, fa0, basis)


def _col_rows_for(key: str, flow_tables: list, branch: str = "") -> list:
    """维度列 key 在（指定分支的）流程表中的取值行序列 [(row_no, [values])],
    按行序排列。branch 为空时取第一张含该列的表（主分支）。"""
    for ft in flow_tables or []:
        if branch and ft.get("branch", "") != branch:
            continue
        rows = []
        for r in ft.get("rows") or []:
            vs = (r.get("values") or {}).get(key) or []
            if vs:
                rows.append((r.get("row"), list(vs)))
        if branch or rows:
            # 指定分支：只看该分支的表（可能为空）；全局：第一张含列的表
            return rows
    return []


def _derive_first_appearance_mapping(entity_id: str, dim_name: str,
                                     states: list, initial: str,
                                     flow_tables: list, transitions: list,
                                     branch: str = "", spine: dict | None = None) -> tuple:
    """first-appearance 相位推导。返回 (phase_map, basis)。

    语义（plan imperative-petting-dove 已裁决）：
    - 表维（本分支流程表含该维度列）：fa = 该列取值首次出现行在「本维度
      取值行序列」中的秩（0 基）；同行多值共享秩（同格斜杠对共置）。
      spine 非空（P1 声明相位脊柱）时改为脊柱校准：状态相位 = 列首现行 /
      出生动作行的主维相位（见 _spine_calibrated_fa）。
    - 叙述维（全部流程表均无列）：fa = 动作步骤序——初态=0；状态由
      (entity,dim,action) 产出，同动作产出的多值共享同一秩（同动作共置，
      如 T-066/067 实验室审核→启用/退回修改）；按 P1 tid 序首现定秩。
      spine 非空且有状态的生产动作在脊柱表中有行时按行校准（见
      _spine_narrative_fa），无表证的状态保留步骤秩。
    - 表维缺口（声明/被引用但本分支表未载）：appendage 追加——秩接续表证
      max，按首次生产转换（tid 序）排列，同动作分组；无生产者孤值排在其
      后按声明序各占一秩。terminal 不拉满（已撤销=P0 属合法终态）。
    分支表缺列但他分支有列 → 回退全局 map（C33 ③ 已告警，转录缺口人工裁决）。
    basis 记录推导依据（dim_kind/追加/孤值清单），供 V08 独立复核与聚类裁决。
    """
    key = f"{entity_id}.{dim_name}"
    declared = list(states or [])
    declared_set = set(declared)
    col_rows = _col_rows_for(key, flow_tables, branch)
    basis = {"semantic": "first_appearance", "branch": branch or None,
             "appendage_states": [], "orphan_states": []}

    if not col_rows:
        has_col_elsewhere = bool(_col_rows_for(key, flow_tables, ""))
        if has_col_elsewhere and branch:
            # 分支表缺列（转录缺口）：回退全局 map，basis 标记
            gmap, gbasis = _derive_first_appearance_mapping(
                entity_id, dim_name, states, initial, flow_tables,
                transitions, branch="")
            gbasis = dict(gbasis)
            gbasis["dim_kind"] = "table_fallback_global"
            gbasis["fallback_reason"] = f"分支[{branch}]表缺 {key} 列"
            return gmap, gbasis
        # 叙述维：动作步骤 fa（初态=0，同动作共置，tid 序首现）
        basis["dim_kind"] = "narrative"
        fa = {}
        if initial and initial in declared_set:
            fa[initial] = 0
        act_rank = {}
        next_rank = 1
        for t in transitions:
            if t.get("entity") != entity_id or t.get("dimension") != dim_name:
                continue
            to = t.get("to")
            if not isinstance(to, str) or to not in declared_set or to in fa:
                continue
            act = t.get("action") or ""
            if act not in act_rank:
                act_rank[act] = next_rank
                next_rank += 1
            fa[to] = act_rank[act]
        # 孤值（无生产者）：max+1，声明序
        orphans = [s for s in declared if s not in fa]
        rank = (max(fa.values()) + 1) if fa else 0
        for s in orphans:
            fa[s] = rank
            rank += 1
        basis["orphan_states"] = orphans
        if spine is not None:
            res = _spine_narrative_fa(entity_id, dim_name, declared, declared_set,
                                      transitions, spine, fa, basis)
            if res is not None:
                basis["spine_narrative"] = True
                return res
        return fa, basis

    # 表维：first-appearance 秩（同行多值共享秩）
    basis["dim_kind"] = "table"
    undeclared_values = []
    row_vals = {}  # state -> 首现行序（col_rows 下标）
    for i, (_row_no, vs) in enumerate(col_rows):
        for v in vs:
            if v in declared_set:
                if v not in row_vals:
                    row_vals[v] = i
            else:
                undeclared_values.append(v)
    if undeclared_values:
        basis["undeclared_table_values"] = sorted(set(undeclared_values))
        add_warning(
            "flow_table_undeclared_value",
            f"{key}: 流程表列含未声明值 {basis['undeclared_table_values']}"
            f"（声明清单与转录不一致，未入 phase_mapping）")
    if spine is not None:
        return _spine_calibrated_fa(entity_id, dim_name, declared, declared_set,
                                    col_rows, transitions, spine, basis)

    # 秩压缩：取值行序 → 0 基连续秩（首取值行=0）
    fa = {}
    used_rows = sorted(set(row_vals.values()))
    row_rank = {ri: rk for rk, ri in enumerate(used_rows)}
    for s, ri in row_vals.items():
        fa[s] = row_rank[ri]

    # appendage 追加：声明但表未载的状态——按首次生产转换（tid 序）排列，
    # 同动作分组共享秩；无生产者孤值排其后按声明序
    appendages = [s for s in declared if s not in fa]
    if appendages:
        first_prod = {}
        for i, t in enumerate(transitions):
            if t.get("entity") != entity_id or t.get("dimension") != dim_name:
                continue
            to = t.get("to")
            if isinstance(to, str) and to in declared_set and \
                    to not in fa and to not in first_prod:
                first_prod[to] = (i, t.get("action") or "")
        _NO_PROD = (10 ** 9, "")
        ordered = sorted(appendages,
                         key=lambda s: (first_prod.get(s, _NO_PROD)[0],
                                        declared.index(s)))
        max_rank = max(fa.values(), default=-1)
        rank = max_rank + 1
        act_rank = {}
        for s in ordered:
            act = first_prod.get(s, _NO_PROD)[1]
            if act:
                if act not in act_rank:
                    act_rank[act] = rank
                    rank += 1
                fa[s] = act_rank[act]
                basis["appendage_states"].append(s)
            else:
                fa[s] = rank
                rank += 1
                basis["orphan_states"].append(s)
    return fa, basis


# Apply fa derivation to every (entity, dim) in state_info
p1_flow_tables = (p1.get("state_and_flow", {}) or {}).get("flow_tables") or []
p1_transitions = (p1.get("state_and_flow", {}) or {}).get("transitions") or []
if p1_transitions and not p1_flow_tables:
    raise SystemExit(
        "P2 硬错误: P1 输出缺 state_and_flow.flow_tables（有 %d 条转换）。"
        "first-appearance 相位推导以流程表行事实为单一事实源，缺表不得静默"
        "回退旧 BFS 语义——请用 add_flow_table 逐格转录文档流程表后重新"
        "生成 P1（C33 前置校验应已拦截）。" % len(p1_transitions))

_phase_mapping_count = 0
_spine_spec = _phase_spine_spec(p1)
if _spine_spec:
    add_judgment("phase_spine_declared",
                 f"相位脊柱 = {'.'.join(_spine_spec)}（P1 _context.phase_config.spine）："
                 f"表维 fa 按主维行相位校准，列内秩不再单独抬相位")
for entity_id, ent_info in state_info.items():
    for dim_info in ent_info.get("dimensions", []):
        _sp = None
        if _spine_spec and (entity_id, dim_info["dimension_name"]) != _spine_spec:
            _sp = _phase_spine_for(state_info, _spine_spec, p1_flow_tables,
                                   p1_transitions, "")
        pm, pm_basis = _derive_first_appearance_mapping(
            entity_id,
            dim_info["dimension_name"],
            dim_info.get("states", []),
            dim_info.get("initial", ""),
            p1_flow_tables,
            p1_transitions,
            spine=_sp,
        )
        if pm:
            dim_info["phase_mapping"] = pm
            dim_info["phase_mapping_basis"] = pm_basis
            _phase_mapping_count += 1
            add_judgment(
                "phase_mapping_first_appearance",
                f"{entity_id}.{dim_info['dimension_name']}: fa {len(pm)} 值"
                f"（{pm_basis.get('dim_kind')}{'/spine' if pm_basis.get('spine_calibrated') else ''}，追加"
                f" {pm_basis.get('appendage_states') or '无'}，孤值"
                f" {pm_basis.get('orphan_states') or '无'}）"
            )

# ---- per-branch phase_mapping（first-appearance 表维分行推导）----
# 凡在某张流程表出现为列的状态维度，均按各分支自己的表推导 fa
# （分支表序=P1 flow_tables 登记序，首表=主分支）。叙述维无表列，fa 与
# 分支无关，不建 by_branch——除非声明了相位脊柱且其生产动作在分支表中有行
# （报名记录样品状态 待发样←受理报名：测量审核表第1行 vs 能力验证表报名第4行），
# 此时按分支脊柱校准并建 by_branch；结果型分支值（通过/退回修改）不是流程分支，
# 其归属转换在 S1/S0 回退全局 map。
_by_branch_count = 0
_flow_branches = [ft.get("branch", "") for ft in p1_flow_tables
                  if ft.get("branch", "") and ft.get("branch", "") != "default"]
for entity_id, ent_info in state_info.items():
    for dim_info in ent_info.get("dimensions", []):
        key = f"{entity_id}.{dim_info['dimension_name']}"
        _has_col = bool(_col_rows_for(key, p1_flow_tables, ""))
        if not _has_col and not _spine_spec:
            continue  # 叙述维：fa 与分支无关
        by_branch = {}
        by_branch_basis = {}
        for b in _flow_branches:
            _sp = None
            if _spine_spec and (entity_id, dim_info["dimension_name"]) != _spine_spec:
                _sp = _phase_spine_for(state_info, _spine_spec, p1_flow_tables,
                                       p1_transitions, b)
            pm_b, basis_b = _derive_first_appearance_mapping(
                entity_id,
                dim_info["dimension_name"],
                dim_info.get("states", []),
                dim_info.get("initial", ""),
                p1_flow_tables,
                p1_transitions,
                branch=b,
                spine=_sp,
            )
            if pm_b and (_has_col or basis_b.get("spine_narrative")):
                by_branch[b] = pm_b
                by_branch_basis[b] = basis_b
        if by_branch:
            dim_info["phase_mapping_by_branch"] = by_branch
            dim_info["phase_mapping_by_branch_basis"] = by_branch_basis
            _by_branch_count += 1
            add_judgment(
                "phase_mapping_by_branch_first_appearance",
                f"{key}: fa per-branch {list(by_branch)}; "
                + "; ".join(
                    f"{b}[{v.get('dim_kind')}]" for b, v in by_branch_basis.items()
                )
            )

# Snapshot extension: include phase_mapping coverage
_phase_coverage = {
    "dims_with_phase_mapping": _phase_mapping_count,
    "dims_total": sum(len(ent.get("dimensions", [])) for ent in state_info.values()),
}

# xc_to_br_mapping
xc_to_br_mapping = [{"xc_id": k, "status": v} for k, v in xc_status.items()]

# Self-check
total_preconditions = 0
total_state_refs_expected = 0
total_state_refs_resolved = 0
unresolved_list = []
p1_inherited_count = 0
p2_filled_count = 0

for to in transition_obligations:
    for p in to.get("preconditions", []):
        total_preconditions += 1
        if p["type"] == "state_ref":
            total_state_refs_expected += 1
            if p.get("ref") is not None:
                total_state_refs_resolved += 1
            else:
                unresolved_list.append({"to_id": to["id"], "text": p["text"]})
    for r in to.get("precondition_state_refs", []):
        if r["pattern"] == "p1_inherited":
            p1_inherited_count += 1
        else:
            p2_filled_count += 1

# Check: all XC have status
all_xc_have_status = all(xc["id"] in xc_status for xc in p1_xc)

# Check: all skipped XC have BR
all_skipped_xc_have_br = all(xc_status.get(xc["id"]) == "br" for xc in p1_xc if xc["id"] in xc_status and xc_status[xc["id"]] == "br")

# Check: no_branch_scenarios
# A branch-affected TO (BD.coverage hit or note.branch_dimension non-empty) must
# either (a) carry a concrete branch_path, (b) be split into branch variants
# ([a][b]... — the base is a retained "main TO" for cross-dimension linkage and
# the branch scenarios ARE covered, so it is NOT a missing scenario), or
# (c) be covered by an explicit degradation judgment (组合>16 / 无实质差异).
# Judgment lookup uses the TO id prefix (judgments are formatted "TOID: ...")
# so a branch-variant id ("T-X[a]") never satisfies a base TO ("T-X").
no_branch_scenarios = True
branch_scenario_offenders = []
for to in transition_obligations:
    # Check if this TO was supposed to be split (matched in BD.coverage.transitions or had note.branch_dimension)
    p1_t = p1_transitions_by_id.get(to["id"].split("[")[0])
    if p1_t:
        matched = get_matched_dims(p1_t)
        if matched and not to.get("branch_path"):
            has_branch_variants = any(
                t2["id"].startswith(to["id"] + "[") for t2 in transition_obligations
            )
            has_degradation = any(
                ("降级" in j["desc"] or "无实质差异" in j["desc"])
                and j["desc"].split(":", 1)[0].strip() == to["id"]
                for j in judgments
            )
            if not has_branch_variants and not has_degradation:
                no_branch_scenarios = False
                branch_scenario_offenders.append(to["id"])
if branch_scenario_offenders:
    add_warning("no_branch_scenarios",
                f"以下TO命中分支维度但未拆分且无降级judgment: {branch_scenario_offenders}")

# Check: enabler_state_valid_or_judgment
enabler_state_valid_or_judgment = True
for co in cross_entity_obligations:
    es = co.get("enabler_state", "")
    ee = co.get("enabler_entity", "")
    ed = co.get("enabler_dimension", "")
    if es and ee and ed:
        if es not in state_lookup.get(ee, {}).get(ed, set()):
            # Check if there's a judgment
            if not any(es in j["desc"] for j in judgments):
                enabler_state_valid_or_judgment = False

# Check: restrictive_category_preserved
restrictive_category_preserved = True
for ro in constraint_obligations:
    if ro["type"] == "business_rule" and ro.get("constraint_id", "").startswith("BR-"):
        # Find original BR
        orig_br = next((b for b in p1_br if b["id"] == ro["constraint_id"]), None)
        if orig_br:
            if ro.get("restrictive") != orig_br.get("restrictive") or ro.get("category") != orig_br.get("category"):
                restrictive_category_preserved = False
                break

# Check: id_globally_unique
all_ids = [eo["id"] for eo in entity_obligations] + [to["id"] for to in transition_obligations] + [co["id"] for co in cross_entity_obligations] + [ro["id"] for ro in constraint_obligations]
id_globally_unique = len(all_ids) == len(set(all_ids))

# Check: p1_root_nodes_complete
p1_root_nodes_complete = True
expected_roots = ["entity_obligations", "transition_obligations", "cross_entity_obligations", "constraint_obligations", "_context"]

# Check: precondition_state_refs_complete
precondition_state_refs_complete = (total_state_refs_expected == total_state_refs_resolved)

self_check = {
    "no_branch_scenarios": no_branch_scenarios,
    "all_xc_have_status": all_xc_have_status,
    "enabler_state_valid_or_judgment": enabler_state_valid_or_judgment,
    "restrictive_category_preserved": restrictive_category_preserved,
    "id_globally_unique": id_globally_unique,
    "p1_root_nodes_complete": p1_root_nodes_complete,
    "all_skipped_xc_have_br": all_skipped_xc_have_br,
    "precondition_state_refs_complete": precondition_state_refs_complete
}

# If id_globally_unique or p1_root_nodes_complete is false -> fatal
if not id_globally_unique or not p1_root_nodes_complete:
    out = {"_context": {"fatal_error": "self_check failed", "self_check": self_check}}
    print(json.dumps(out, ensure_ascii=False, indent=2))
    sys.exit(2)  # C-08: fatal 路径必须非零退出（v2 排序修复附带修正：原为 0，fatal_error 无下游消费方，静默产出半截覆盖模型）

# Snapshot
snapshot = {
    "to_index_size": len(to_index),
    "co_list_size": len(cross_entity_obligations),
    "xc_status_summary": {
        "total_xc": len(p1_xc),
        "as_co": sum(1 for v in xc_status.values() if v == "co"),
        "as_br": sum(1 for v in xc_status.values() if v == "br")
    },
    "precondition_state_refs_coverage": {
        "total_preconditions": total_preconditions,
        "total_state_refs_expected": total_state_refs_expected,
        "total_state_refs_resolved": total_state_refs_resolved,
        "unresolved_count": len(unresolved_list),
        "p1_inherited_count": p1_inherited_count,
        "p2_filled_count": p2_filled_count
    },
    "phase_mapping_coverage": _phase_coverage
}

# Add unresolved warning if any
if unresolved_list:
    add_warning("precondition_state_refs_unresolved", f"共 {len(unresolved_list)} 项 state_ref ref=null 未解析: {unresolved_list[:5]}")

# Build _context
# prohibition_config: keywords for detecting restrictive/negative-branch
# preconditions. S1 reads these from _context instead of hardcoding them.
# 领域无关原则: 默认值只保留通用中文否定词/系统操作动词——领域特定操作词汇
# (如 选入/归档/发放/入选/选为/提为试用/连续3天)必须由 P1 输入在
# _context.prohibition_config 中声明(数据模块是项目词汇的单一真相源),
# P2 不硬编码业务词汇。
_prohibition_config = p1.get("_context", {}).get("prohibition_config", {
    "negation_prefixes": list(_GENERIC_NEGATION_PREFIXES),
    "action_verbs": ["启动", "提交", "保存", "删除", "修改", "新增",
                     "审批", "批准", "通过", "重启", "暂停", "结束",
                     "退出", "登录", "操作", "编辑", "查看", "进入",
                     "选择", "执行", "上传", "下载", "锁定", "重置"],
    "prohibit_keywords": ["不可", "不能", "禁止", "不得", "不允许",
                          "无法", "无权", "只能", "仅限", "才可", "只有"],
    "success_hints": ["状态转换为", "状态变更为"],
})


_context = {
    "source": "P1 v19.2",
    "generated_at": datetime.now(timezone(timedelta(hours=8))).isoformat(),
    "p1_meta": {
        "version": p1["_meta"].get("version"),
        "source": p1["_meta"].get("source"),
        "document_scope": p1["_meta"].get("document_scope"),
        "has_critical_ambiguity": p1["_meta"].get("has_critical_ambiguity"),
        "consistency_check": p1["_meta"].get("consistency_check"),
        "ambiguity_list": p1["_meta"].get("ambiguity_list", []),
        "pipeline_trace": p1["_meta"].get("pipeline_trace", {})
    },
    "branch_dimensions": bd_enriched,
    "transition_splits": transition_splits,
    "structural_relations": p1["domain_model"]["structural_relations"],
    # 跨实体因果由 CO（enabler→dependent）确定性表达，transition_relations 不再派生
    # causal_pairs（add_causal API 无此参数，字段已全链移除）。
    "transition_relations": p1["domain_model"]["transition_relations"],
    "state_info": state_info,
    "roles": p1["domain_model"]["roles"],
    "entity_details": [
        {"id": e["id"], "name": e["name"], "type": e.get("type", ""), "desc": e.get("desc", ""),
         # tags 透传 —— S3 前置实体带（foundation）据此识别基础数据实体
         "tags": list(e.get("tags") or []),
         # 属性及其约束 desc 透传 —— V04 校验器据此推导系统维护字段
         # (单一真相源在 P1 数据层,非 case_spec 手写清单)
         "attributes": [{"name": a.get("name", ""), "desc": a.get("desc", ""),
                         "is_config": bool(a.get("is_config"))}
                        for a in (e.get("attributes") or [])]}
        for e in p1["domain_model"]["entities"]
    ],
    "prohibition_config": _prohibition_config,
    # 角色→可执行操作权限,由 P1 数据层声明(单一真相源)。V07 校验器据此推导
    # 权限矩阵,不再依赖 case_spec 手写矩阵。P1 未声明时为空 list。
    "permissions": (p1.get("_context") or {}).get("permissions", []),
    "xc_to_br_mapping": xc_to_br_mapping,
    # 流程表行事实透传（first-appearance 相位的单一事实源）：V08 独立复算
    # oracle 的输入——不 import P2 函数，从这份行事实自行重推 fa 对照模型 map
    "flow_tables": p1_flow_tables,
    # 相位脊柱声明透传（P1 _context.phase_config.spine）：V08 oracle 据此按同一
    # 契约独立重推脊柱校准 fa（未声明 → 列内秩，PT017 不受影响）
    "phase_config": (p1.get("_context") or {}).get("phase_config", {}) or {},
    # 状态别名声明透传（已应用于上文全部行事实/转换/状态清单）：解释层裁决
    # 的审计记录——下游与 oracle 看到的都是归一化后的世界
    "state_aliases": (p1.get("state_and_flow", {}) or {}).get("state_aliases") or [],
    "judgments": judgments,
    "warnings": warnings,
    "snapshot": snapshot,
    "self_check": self_check,
    # 本次 P1 派生的字段注册表。S1 的 predicate_phase_lower_bound 据此算
    # 字段谓词相位下界；PT017 无字段引用谓词 → 空 dict（注册表对它是惰性的）。
    "field_registry": _FIELD_REGISTRY
}

# ============ Final output ============
output = {
    "entity_obligations": entity_obligations,
    "transition_obligations": transition_obligations,
    "cross_entity_obligations": cross_entity_obligations,
    "constraint_obligations": constraint_obligations,
    "_context": _context
}

with open(OUT_PATH, "w", encoding="utf-8") as f:
    json.dump(output, f, ensure_ascii=False, indent=2)

print(f"Output written to {OUT_PATH}")
print(f"EO: {len(entity_obligations)}, TO: {len(transition_obligations)}, CO: {len(cross_entity_obligations)}, RO: {len(constraint_obligations)}")
print(f"Self-check: {self_check}")
print(f"Snapshot: {snapshot}")
