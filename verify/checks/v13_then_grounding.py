"""V13 Then 接地检查（Then grounding）。

教义：每条 Then 的预期结果必须可追溯到 SRS 派生文本或状态机结构——Given 可构造
/ When 可执行 / Then 可观测三要素里，Then 的"可观测"以 SRS 为唯一出处；生成层
（模板 / LLM 字段校验）只能改写、不能发明断言。2026-12-18 用例审查：字段校验
Then 由 LLM 从属性描述生成，出现"备注长度不能超过200字符"（desc: 字符；可选项）、
"已获CMA认可不能为空"（布尔字段）等无源断言——它们在 Gate 里没有任何检查器
会抓（V02 只查拒绝极性，V10 只查覆盖）。

Oracle 按 Then 形态分流（非按 proc 类型）：
  A. state 短语（"状态转换为X" / "状态流转：A→B" / "状态仍为X"）：结构接地——
     X ∈ 目标维度的状态集；A→B ∈ 该实体维度的转换集（transition_obligations）。
  B. 负面效果模板（"{实体}未被创建，表单数据未保存" / "{实体}(状态|数据)保持
     不变"）：模板接地——案内必须有限制性规则引用（RO-BR/RO-IT 于 source_ids /
     embedded_brs / br_refs）；无规则引用的"保持不变"是无源断言。
  C. 确认模板（"选择取消：…" / "选择确定：…" / "系统弹出确认提示"）：引用的
     规则原文须含 取消/确定/确认。
  D. 出生分支（"创建后{维度}为{值}"）：值 ∈ 目标维度值域（_context.branch_dimensions）。
  E. 门禁断言（"[XC-n] 门禁校验：{实体}.{维度}={状态} 为 {op} 执行前置"）：XC 存在
     且 enabler 状态一致。
  F. 字段校验（source_ids 含 FIELD-VAL-*，target "实体.属性"）：约束接地——断言的
     约束类型必须被属性 desc（_context.entity_details.attributes）蕴含：
       必填 → desc 含 必填/必选 且不含 可选/选填
       长度 N → desc 含数字 N 且含 字符/位/长度
       数字 → desc 含 数字
       枚举 → desc 含全部枚举值或含 选择/下拉/可选
       范围 M~N → desc 含 M 与 N
       唯一 → desc 含 唯一/不可重复
       文件 → desc 含 上传/文件
       裸"格式错误" → desc 须含格式线索（数字/邮箱/字母/下划线/位/格式/汉字/电话）
     desc 无任何约束线索的属性不得产生校验失败 Then。
     蕴含裁决实现与 S1 Type9 生成器共用 context/field_grounding.field_verdict（单源）。
  G. 其余 behavior/prompt 文本：剥模板包装（"操作被拒绝并提示：" / "校验失败，提示'" /
     "[BR-n] " 前缀 / 尾注 "（BR-030）"）后，归一化文本须被案内引用义务的 SRS 派生
     文本（T: action/expected_results/preconditions/side_effects；EO: description/
     expected_results；RO-BR/RO-IT: description/reason；CO/XC: trigger/desc）包含，
     或字符二元组覆盖率 ≥ 0.7（允许模板改写，不允许换义）。

豁免：pending_observable=True（SRS 只列操作未声明预期结果，S1 已显式标注"待补充"
——这是声明缺口不是造假）；案内无任何可建语料的引用（no_corpus，记 evidence 不判）。
"""
import json
import re

from .base import CheckResult, get_procedures

CHECK_ID = "V13"
_LABEL = re.compile(r"^\[(?:BR|XC|CO|RO|T|EO)-[^\]]*\]\s*")
_STATE_FLOW = re.compile(r"^状态流转[：:]?(.+?)→(.+)$")
_STATE_TO = re.compile(r"^状态(?:转换|变更|流转)为(.+)$")
_STATE_KEEP = re.compile(r"^状态(?:仍为|保持为|保持|为)(.+)$")
_NEG_TEMPLATE = re.compile(r"^(.+?)(?:未被创建，表单数据未保存|(?:状态|数据)保持不变)$")
_CONFIRM = re.compile(r"^(?:选择(?:取消|确定)[：:]|系统弹出确认提示)")
_BIRTH = re.compile(r"^创建后(.+?)为(.+)$")
_GATE = re.compile(r"^门禁校验[：:](.+?)=(.+?)\s+为\s+(.+?)\s+执行前置$")
_COVERAGE = 0.7

# 归一化 / 模板包装剥除 / 二元组覆盖率 / 字段校验蕴含裁决：与 S1 Type9 生成器
# 共用同一份实现（context/field_grounding.py），生成端与门禁端的"蕴含"判定不得分叉。
from context.field_grounding import (  # noqa: E402
    norm as _norm, coverage as _coverage, strip_wrapper as _strip_wrapper,
    field_verdict as _field_verdict,
)


def check(output: dict, spec: dict) -> CheckResult:
    res = CheckResult(check_id=CHECK_ID, severity="blocker", suspected_stage="P3",
                      suspected_files=["nodes/s1_generation.py (Then 模板)",
                                       "nodes/field_validation.py (LLM 字段校验)"])
    model = output.get("_model") or {}
    ctx = model.get("_context") or {}
    ob_text: dict[str, str] = {}
    transitions = []
    constraints = [c for c in (model.get("constraint_obligations") or []) if isinstance(c, dict)]
    for t in model.get("transition_obligations") or []:
        if not isinstance(t, dict) or not t.get("id"):
            continue
        transitions.append(t)
        parts = [t.get("action"), t.get("from"), t.get("to")]
        parts += [str(x) for x in (t.get("expected_results") or [])]
        parts += [p.get("text") for p in (t.get("preconditions") or []) if isinstance(p, dict)]
        parts += [s.get("effect_desc", "") if isinstance(s, dict) else str(s)
                  for s in (t.get("side_effects") or [])]
        ob_text[t["id"]] = _norm("".join(str(x) for x in parts if x))
    for e in model.get("entity_obligations") or []:
        if isinstance(e, dict) and e.get("id"):
            parts = [e.get("operation_name"), e.get("description")] + [str(x) for x in (e.get("expected_results") or [])]
            ob_text[e["id"]] = _norm("".join(str(x) for x in parts if x))
    br_raw: dict[str, str] = {}
    for c in constraints:
        if c.get("id"):
            br_raw[c["id"]] = " ".join(str(c.get(k) or "") for k in ("description", "reason"))
            ob_text[c["id"]] = _norm(br_raw[c["id"]] + str(c.get("from") or "") + str(c.get("to") or ""))
    for c in model.get("cross_entity_obligations") or []:
        if isinstance(c, dict) and c.get("id"):
            parts = [c.get(k) for k in ("trigger", "desc", "dependent_condition", "enabler_state")]
            ob_text[c["id"]] = _norm("".join(str(x) for x in parts if x))
    xc = {c["id"]: c for c in (model.get("cross_entity_obligations") or [])
          if isinstance(c, dict) and c.get("id")}
    # 标签索引：Then 前缀写的是约束号（[BR-006] / [XC-002]），模型 id 是
    # RO-BR-006 / XC-002|CO-002（pt15 的 XC 已映射为 BR，constraint_id 仍为 XC-n）
    label_text: dict[str, str] = {}
    for group in (model.get("constraint_obligations") or [], model.get("cross_entity_obligations") or [],
                  model.get("transition_obligations") or [], model.get("entity_obligations") or []):
        for c in group:
            if not isinstance(c, dict):
                continue
            txt = ob_text.get(c.get("id", ""), "")
            for key in (c.get("id"), c.get("constraint_id")):
                if key:
                    label_text.setdefault(str(key), txt)
                    label_text.setdefault("RO-" + str(key), txt)

    state_info = ctx.get("state_info") or {}
    name2id = {v.get("entity_name"): k for k, v in state_info.items() if isinstance(v, dict)}
    dims_by_ent: dict[str, dict] = {}                 # entity id → {dim: set(states)}
    for eid, info in state_info.items():
        if isinstance(info, dict):
            dims_by_ent[eid] = {d.get("dimension_name"): set(d.get("states") or [])
                                for d in (info.get("dimensions") or []) if isinstance(d, dict)}
    branch_vals: dict[str, set] = {}
    for b in ctx.get("branch_dimensions") or []:
        if isinstance(b, dict) and b.get("entity") and b.get("dimension"):
            branch_vals[f"{b['entity']}.{b['dimension']}"] = set(b.get("values") or [])

    attr_desc: dict[str, str] = {}
    for d in ctx.get("entity_details") or []:
        if not isinstance(d, dict):
            continue
        for a in d.get("attributes") or []:
            if isinstance(a, dict) and a.get("name"):
                for key in (d.get("id"), d.get("name")):
                    if key:
                        attr_desc[f"{key}.{a['name']}"] = a.get("desc") or ""

    def _ent_states(entity: str):
        eid = entity if entity in dims_by_ent else name2id.get(entity, entity)
        return eid, dims_by_ent.get(eid) or {}

    stats = {"state": 0, "template": 0, "field": 0, "text": 0, "pending_exempt": 0, "no_corpus": 0}
    for p in get_procedures(output):
        sids = [s for s in (p.get("source_ids") or []) if isinstance(s, str)]
        refs = list(sids)
        for key in ("embedded_brs", "gated_transition_ids", "rule_op_refs"):
            for x in p.get(key) or []:
                refs.append(x if isinstance(x, str) else (x.get("id") if isinstance(x, dict) else ""))
        refs = [r for r in refs if r]
        is_field = any(r.startswith("FIELD-VAL-") for r in sids)
        rule_refs = [r for r in refs if r.startswith(("RO-BR", "RO-IT"))]
        rule_text = "".join(br_raw.get(r, "") for r in rule_refs)
        corpus = "".join(ob_text.get(r, "") for r in refs)

        for t in p.get("thens") or []:
            if not isinstance(t, dict):
                continue
            if t.get("pending_observable"):
                stats["pending_exempt"] += 1
                continue
            exp = str(t.get("expectation") or "").strip()
            target = str(t.get("target") or "")
            ent_part = target.rsplit(".", 1)[0] if "." in target else target
            dim_part = target.rsplit(".", 1)[1] if "." in target else ""
            item = {"proc": p.get("temp_id"), "then": exp, "target": target}

            # F. 字段校验：约束须被属性描述蕴含
            if is_field:
                stats["field"] += 1
                desc = attr_desc.get(target, "")
                if not desc and "." in target:
                    desc = next((v for k, v in attr_desc.items()
                                 if k.endswith("." + target.rsplit(".", 1)[1])), "")
                grounded, rule = _field_verdict(exp, desc, target.rsplit(".", 1)[-1])   # 自行剥包装
                if not grounded:
                    res.fail({**item, "check": "field_ungrounded", "rule": rule,
                              "attr_desc": desc,
                              "verdict": "字段校验断言未被属性描述蕴含——LLM 发明的约束"})
                continue

            core = _strip_wrapper(exp)
            label = _LABEL.match(core)
            lab_id = ""
            if label:
                lab_id = label.group(0).strip()[1:-1].strip()
                core = core[label.end():].strip()
                corpus_t = (label_text.get(lab_id) or ob_text.get(lab_id, "")
                            or br_raw.get(lab_id, ""))
            else:
                corpus_t = corpus
            x = ((xc.get(lab_id) or next((c for c in constraints
                                       if c.get("constraint_id") == lab_id), None))
                 if lab_id.startswith(("XC-", "CO-")) else None)

            # E. 门禁断言 / XC 效果断言（"[XC-n] 维度=状态"）：状态须出现在 XC 声明里
            m = _GATE.match(core) or (re.match(r"^(.+?)=(.+)$", core) if x else None)
            if m and x:
                stats["template"] += 1
                st = m.group(2).strip()
                if st in _norm(json.dumps(x, ensure_ascii=False)):
                    continue
                res.fail({**item, "check": "gate_ungrounded",
                          "verdict": "门禁/效果断言的状态不在 XC 声明中"})
                continue
            # A. state 短语
            m = _STATE_FLOW.match(core)
            if m:
                stats["state"] += 1
                eid, dims = _ent_states(ent_part)
                ok = any(tr.get("entity") == eid and tr.get("dimension") == dim_part
                         and str(tr.get("from")) == m.group(1) and str(tr.get("to")) == m.group(2)
                         for tr in transitions) or any(
                    tr.get("entity") == eid and str(tr.get("from")) == m.group(1)
                    and str(tr.get("to")) == m.group(2) for tr in transitions)
                if not ok:
                    res.fail({**item, "check": "state_flow_ungrounded",
                              "verdict": "状态流转 A→B 不是目标实体的任何已建模转换"})
                continue
            m = _STATE_TO.match(core) or _STATE_KEEP.match(core)
            if m:
                stats["state"] += 1
                st = m.group(1).strip()
                eid, dims = _ent_states(ent_part)
                states = set().union(*dims.values()) if dims else set()
                ok = st in states or any(
                    tr.get("entity") == eid and st in (str(tr.get("to")), str(tr.get("from")))
                    for tr in transitions if tr["id"] in refs)
                if not ok:
                    res.fail({**item, "check": "state_ungrounded",
                              "verdict": "断言状态不在目标实体的状态集中"})
                continue
            # B. 负面效果模板
            m = _NEG_TEMPLATE.match(core)
            if m:
                stats["template"] += 1
                if not rule_refs:
                    res.fail({**item, "check": "neg_template_no_rule",
                              "verdict": "「未被创建/保持不变」模板无限制性规则引用——无源断言"})
                continue
            # C. 确认模板
            if _CONFIRM.match(core):
                stats["template"] += 1
                if not any(k in rule_text for k in ("取消", "确定", "确认")):
                    res.fail({**item, "check": "confirm_ungrounded",
                              "verdict": "确认/取消双分支 Then 的规则原文不含 取消/确定/确认"})
                continue
            # D. 出生分支
            m = _BIRTH.match(core)
            if m:
                stats["template"] += 1
                eid, dims = _ent_states(ent_part)
                vals = branch_vals.get(f"{eid}.{m.group(1).strip()}") or dims.get(m.group(1).strip()) or set()
                if m.group(2).strip() not in vals:
                    res.fail({**item, "check": "birth_value_ungrounded",
                              "verdict": "创建后维度值不在该维度值域中"})
                continue

            # G. 文本接地
            stats["text"] += 1
            cn = _norm(core)
            if not cn:
                continue
            if not corpus_t:
                stats["no_corpus"] += 1
                res.evidence.append({**item, "check": "no_corpus"})
                continue
            cov = _coverage(cn, corpus_t)
            if cov < _COVERAGE:
                res.fail({**item, "check": "text_ungrounded", "coverage": round(cov, 2),
                          "verdict": "Then 文本无法追溯到案内引用义务的 SRS 派生文本"})
    res.note = (f"Then 接地分流：state {stats['state']} / 模板 {stats['template']} / "
                f"字段校验 {stats['field']} / 文本 {stats['text']}；"
                f"pending_observable 豁免 {stats['pending_exempt']}，无语料 {stats['no_corpus']}")
    return res
