"""Phase 1a patch 1: classifier fix + rule-kind helpers."""
p = 'nodes/s1_generation.py'
s = open(p, encoding='utf-8').read()

# ---------- fix the classifier block inserted earlier (plural resolver) ----------
old = '''            _op_res = _resolve_rule_op(br, constrained, br_entities, cm, state, _zh)
            if kind == "auto":
                _host = _find_auto_host_to(br, tos, br_entities)
                if _host:
                    candidates.append({
                        "category": "br_embed", "host_proc_type": 1,
                        "host_to_id": _host["id"], "priority": 1})
            elif kind == "reject":
                _neg_op = (_op_res or {}).get("op", "")
                its = ro_by_type.get("invalid_transition", [])
                _it = next((ro for ro in its
                            if ro["entity"] == constrained or ro["entity"] in br_entities), None)
                if _it:
                    candidates.append({
                        "category": "negative_test", "host_proc_type": 6,
                        "host_ro_id": _it["id"], "priority": 1})
            candidates.append({"category": "standalone", "host_proc_type": 7,
                               "priority": 9, "kind": kind})
            _chosen = next((c for c in candidates
                            if c.get("host_to_id") or c.get("host_ro_id")), candidates[-1])
            _chosen["br"] = br
            classifications.append(_chosen)
            continue
'''
new = '''            if kind == "auto":
                # auto 类优先并入复述同一效果的转换案（T-088 连续输错密码锁定
                # = BR-002 的可执行形态）；无宿主 → 独立 auto 模板。
                _host = _find_auto_host_to(br, tos, br_entities)
                if _host:
                    candidates.append({
                        "category": "br_embed", "host_proc_type": 1,
                        "host_to_id": _host["id"], "priority": 1, "kind": kind})
            elif kind == "reject":
                # reject 类若已有同实体的 Type6 负向案，则把拒绝断言并入；
                # 否则独立 reject 模板（构造期解析被约束操作，解析失败拒绝建案）。
                _ops = _resolve_rule_ops(br, constrained, br_entities, cm, _zh, kind)
                _it = next((ro for ro in ro_by_type.get("invalid_transition", [])
                            if ro["entity"] == constrained
                            or ro["entity"] in br_entities), None)
                if _it and _ops:
                    candidates.append({
                        "category": "negative_test", "host_proc_type": 6,
                        "host_ro_id": _it["id"], "priority": 1, "kind": kind,
                        "ops": sorted(o["op"] for o in _ops)})
            candidates.append({"category": "standalone", "host_proc_type": 7,
                               "priority": 9, "kind": kind})
            _chosen = next((c for c in candidates
                            if c.get("host_to_id") or c.get("host_ro_id")), candidates[-1])
            _chosen["br"] = br
            classifications.append(_chosen)
            continue
'''
assert old in s
s = s.replace(old, new, 1)

# ---------- helpers before _classify_business_rules ----------
anchor = '''def _classify_business_rules(state: AgentState, indices: dict) -> list[dict]:
'''
helpers = '''# ---------------------------------------------------------------------------
# 规则 kind 模板（2026-12-17 第一性原理裁决）：kind 是 P1 显式声明的可观测形态，
# 是 S1 选模板的唯一依据（不从描述文本猜"是否禁令"）。每类 kind 对应固定的
# Given/When/Then 构造：
#   reject  Given=门禁态/对象存在/规则原文  When=尝试<被约束操作>  Then=拒绝+状态不变
#   confirm Given=对象存在                 When=执行<操作>          Then=确认提示; 取消→不执行; 确定→生效
#   auto    Given=触发条件                 When=系统触发           Then=效果（复述某转换效果时并入该转换案）
#   compute Given=对象存在                 When=执行<计算所在操作>  Then=计算口径
#   show    Given=门禁态/条件              When=打开页面查看        Then=呈现内容
#   gate    既有嵌入链 / state_gate 原子单元路径
# 被约束操作解析（构造期，逐级证据，命中即止）：
#   ⓪ P1 bound_op（规则原文不含操作词时数据层显式绑定操作名/EO id）
#   ① XC 透传 gated_transition_id → TO.action/role
#   ② 受约束实体的 EO：操作名整词出现在规则原文；规则中的通用动作动词/禁止动词
#      与操作名动宾前缀同义（修改↔编辑↔更改 等通用 CRUD 同义词）
#   ③ 禁止动词 + 实体名 → "尝试<动词><实体>"（无 EO 绑定，actor 走共享推导）
#   ④ 字段校验兜底：校验/计算/确认类规则作用于实体的写入表单——首个 crud
#      类 EO（新增/编辑），无 crud 类 EO 时取首个 EO
#   全部落空 → []：调用方拒绝建案（When 不可执行的用例不是用例），告警指明修法。
# ---------------------------------------------------------------------------
_CRUD_SYNONYMS = {"修改": "编辑", "编辑": "修改", "更改": "修改", "新增": "新建",
                  "新建": "新增", "创建": "新增", "退出": "注销", "注销": "退出"}
_CREATE_PREFIXES = ("新增", "新建", "创建")
_FIELD_FORM_KINDS = ("reject", "compute", "confirm", "show")
_ONLY_ROLE_RE = re.compile(r"只(?:对|有|能|允许|限).{0,24}?(?:可以|能|开放|查看|访问|操作|进行)")


def _is_create_op(op_name: str) -> bool:
    return any((op_name or "").startswith(p) for p in _CREATE_PREFIXES)


def _lcs_len(a: str, b: str) -> int:
    """最长公共子串长度（操作名 ≤ 10 字，O(len²) 足够）。"""
    best = 0
    for i in range(len(a)):
        for j in range(i + 1, len(a) + 1):
            if a[i:j] in b:
                best = max(best, j - i)
            else:
                break
    return best


def _resolve_rule_ops(br: dict, constrained: str | None, br_entities: list[str],
                      cm: dict, zh: str, kind: str = "") -> list[dict]:
    """被约束操作解析（见上表）。返回 [{"op", "actor", "eo"}...]，空 = 无法解析。"""
    desc = br.get("description", "") or ""
    tos = {t.get("id"): t for t in cm.get("transition_obligations", [])}
    gt = tos.get(br.get("gated_transition_id"))
    if gt:
        return [{"op": _strip_branch_suffix(gt.get("action") or ""),
                 "actor": gt.get("role") or "", "eo": None}]
    ents = [constrained] if constrained else list(br_entities)
    eos = [eo for eo in cm.get("entity_obligations", [])
           if eo.get("type") == "crud_operation" and eo.get("entity") in ents]

    def rec(eo):
        return {"op": eo.get("operation_name") or "",
                "actor": eo.get("role") or "", "eo": eo}
    # ⓪ P1 显式绑定
    bound = br.get("bound_op")
    if bound:
        hit = next((eo for eo in eos
                    if bound in (eo.get("id"), eo.get("operation_name"))), None)
        return [rec(hit)] if hit else [{"op": bound, "actor": "", "eo": None}]
    if not eos:
        return []
    # ②a 操作名整词出现在原文（新增、编辑页面… → 新增X/编辑X 两案）
    hit = [eo for eo in eos if eo.get("operation_name") and eo["operation_name"] in desc]
    if hit:
        return [rec(eo) for eo in hit[:2]]
    # ②b 通用动作动词 / 禁止动词 与操作名动宾前缀同义
    verbs = set(_extract_constrained_ops(desc, _get_action_verbs(cm)))
    neg = _extract_negative_op(desc, _get_action_verbs(cm))
    if neg:
        verbs.add(neg)
    verbs |= {v for v in _get_action_verbs(cm) if len(v) >= 2 and v in desc}
    verbs |= {v for v in _CRUD_SYNONYMS if len(v) >= 2 and v in desc}
    matched = []
    for eo in eos:
        head = (eo.get("operation_name") or "")[:2]
        if any(v[:2] == head or _CRUD_SYNONYMS.get(v[:2]) == head
               or _CRUD_SYNONYMS.get(head) == v[:2] for v in verbs if len(v) >= 2):
            matched.append(eo)
    if matched:
        return [rec(eo) for eo in matched[:2]]
    # ③ 禁止动词 + 实体名
    if neg:
        return [{"op": f"{neg}{zh}", "actor": "", "eo": None}]
    # ④ 字段校验/呈现兜底
    if kind in _FIELD_FORM_KINDS:
        crud = [eo for eo in eos if eo.get("operation_category") == "crud"]
        return [rec((crud or eos)[0])]
    return []


def _auto_host_score(br_desc: str, to: dict) -> int:
    """auto 规则与转换的效果重合度：P1 side_effects/expected_results 与规则
    原文的包含关系（3）/ 最长公共子串 ≥6（2）。纯数据对账，无关键词猜测。"""
    texts = [se.get("effect_desc", "") for se in (to.get("side_effects") or [])]
    texts += [er.get("expectation", "") if isinstance(er, dict) else str(er)
              for er in (to.get("expected_results") or [])]
    best = 0
    for t in texts:
        if not t:
            continue
        if len(t) >= 6 and (t in br_desc or br_desc in t):
            return 3
        if _lcs_len(t, br_desc) >= 6:
            best = max(best, 2)
    return best


def _find_auto_host_to(br: dict, tos: list[dict], br_entities: list[str]) -> dict | None:
    """auto 规则的可执行宿主：效果与规则重合（≥2）的转换，取重合度最高者。"""
    desc = br.get("description", "") or ""
    best, best_score = None, 0
    for to in tos:
        if to.get("entity") not in br_entities:
            continue
        sc = _auto_host_score(desc, to)
        if sc > best_score:
            best, best_score = to, sc
    return best if best_score >= 2 else None


def _split_auto_clauses(desc: str) -> list[tuple[str, str]]:
    """auto 规则分句 → [(触发条件, 系统效果)]。触发词序：显式"系统"主语
    （其前为触发条件）；"X后，Y" 时序；日程词（每天/每周/每月/定时）。
    无触发条件的效果句 → ("", 效果)。"""
    out: list[tuple[str, str]] = []
    for cl in [c.strip() for c in re.split(r"[；;]", desc or "") if c.strip()]:
        m_sys = re.search(r"系统(会|将|自动|在)", cl)
        if m_sys:
            trig = cl[:m_sys.start()].rstrip("，,、后时")
            eff = re.sub(r"^(会|将)", "", cl[m_sys.start() + 2:])
            if trig or eff:
                out.append((trig, eff))
                continue
        m_after = re.search(r"后[，,]?(.*)$", cl)
        if m_after and m_after.start() >= 3:
            out.append((cl[:m_after.start()].rstrip("，,、"), m_after.group(1).strip()))
            continue
        m_sched = re.search(r"(每[天周月][^，,]{0,8}?)(?=[，,]|对|将|向|查询|检查|执行|$)", cl)
        if m_sched:
            out.append((m_sched.group(1), cl[m_sched.end():].lstrip("，,、")))
            continue
        out.append(("", cl))
    return out


def _clause_overlaps(text: str, others: list[str], min_len: int = 6) -> bool:
    return any(_lcs_len(text, o) >= min_len for o in others if o)


def _rule_gate_given(entity_id: str, zh: str, desc: str, cm: dict) -> dict | None:
    """规则条件引用实体状态梯时的门禁态 Given（否定形态取最早另一态，
    与 state_gate 分类层同源）。"""
    sg = _extract_state_gate(desc, entity_id, cm)
    if not sg:
        return None
    st = sg["state"] if not sg["negated"] else _earliest_other_state(sg["state"], entity_id, cm)
    dim = _sg_dim_for_state(sg["state"], entity_id, cm)
    if not (st and dim):
        return None
    return _make_given(target=f"{entity_id}.{dim}", state=st,
                       description=f"{zh}处于{st}状态", given_type="state")


def _rule_existence_given(state: AgentState, entity_id: str, zh: str) -> dict | None:
    """对象存在 Given（restatement 句式），无生命周期的实体返回 None。"""
    dp = object_existence(state.get("coverage_model") or {}, state, entity_id)
    if not dp:
        return None
    return _make_given(
        target=dp["object_entity"], state=dp["object_state"],
        description=f"{zh}已存在，处于{dp['object_state']}状态",
        given_type="restatement")


def _rule_then(br: dict, text: str, target: str = "") -> dict:
    """规则 Then（约束目标断言）：conditional 规则沿用「[BR]正面:」标注，
    mandatory 直接 [BR] 前缀；渲染层折叠 id。"""
    br_id = br.get("constraint_id", "")
    pol = _polish_rule_desc(text)
    if br.get("enforcement") == "conditional":
        return _make_then(target=target, expectation=f"[{br_id}]正面: {pol}",
                          kind="behavior", br_refs=[br_id])
    return _make_then(target=target, expectation=f"[{br_id}] {pol}",
                      kind="behavior", br_refs=[br_id])


'''
assert anchor in s
s = s.replace(anchor, helpers + anchor, 1)
open(p, 'w', encoding='utf-8', newline='').write(s)
print("ok")
