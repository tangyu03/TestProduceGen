"""Step6 校验清单。每项校验对应 prompt 编号；能机械修复的自动修复并记入 report.fixes，
修复不了的报 error → 由 model.assemble 按 critical 中断（校验修复失败 → critical）。"""
from __future__ import annotations
import json
import re
from dataclasses import dataclass, field

from .constants import (DIRECTIONS, LOCAL_LABEL, OP_CATEGORIES,
                        OWNERSHIP_BY_RELATION, PRECOND_TYPES, RESERVED_ROLES,
                        TRIGGER_PRIORITY, TRIGGER_SOURCES, XC_SOURCES)
from .escape import find_forbidden, find_unescaped, esc

# 分支穿透豁免词：分支维度 impact_scope 含这些词时，transitions 层可无 branch
# 转换（纯计算/展示/筛选/查询型），BR 层仍须承载（INV-7 由 C20 硬校验）。
PURE_BRANCH_WORDS = ("纯计算", "计算型", "纯展示", "展示型",
                     "纯筛选", "筛选型", "纯查询", "查询型", "仅影响")


@dataclass
class Issue:
    check: str
    severity: str          # error | warning
    message: str
    ref: str = ""

@dataclass
class Report:
    issues: list = field(default_factory=list)
    fixes: list = field(default_factory=list)

    @property
    def errors(self):
        return [i for i in self.issues if i.severity == "error"]

    @property
    def warnings(self):
        return [i for i in self.issues if i.severity == "warning"]

    def error(self, check, message, ref=""):
        self.issues.append(Issue(check, "error", message, ref))

    def warn(self, check, message, ref=""):
        self.issues.append(Issue(check, "warning", message, ref))

    def fix(self, message):
        self.fixes.append(message)

    def print(self):
        for i in self.issues:
            suffix = f" ({i.ref})" if i.ref else ""
            print(f"[{i.severity.upper():7}] {i.check}: {i.message}{suffix}")
        for f in self.fixes:
            print(f"[FIX    ] {f}")
        print(f"校验完成: {len(self.errors)} error / "
              f"{len(self.warnings)} warning / {len(self.fixes)} autofix")

class Validator:
    def __init__(self, model, output):
        self.m = model
        self.out = output
        self.report = Report()
        self._extra = []
        self.entities = {e["id"]: e for e in model.entities}
        # role 引用键: 转换的 role 用角色名(与 Step 4.3 的 name 逐字对齐, prompt
        # Step 0.5/4.1),C01 同时接受角色 ID 与角色名;system 为保留角色。
        self.role_ids = ({r["id"] for r in model.roles}
                         | {r["name"] for r in model.roles}
                         | set(RESERVED_ROLES))
        self.trans = {t["id"]: t for t in model.transitions}
        self.dims = {(e["id"], d["dimension_name"]): d
                     for e in model.entities for d in e["state_dimensions"]}
        # 侧挂状态 = lateral 转换的 to，同时记录来源转换 id 供 C13 定位
        # （键=状态名，值=标记它的 lateral 转换 id；dict 的 in 默认查 key）
        self.lateral_states = {t["to"]: t["id"] for t in model.transitions
                               if t["direction"] == "lateral"}
        # J14：数据模块源码（登记册为注释，框架本不解析；仅在定位栈中找
        # build() 帧取源码，找不到即静默跳过）
        self._src = None
        self._reg_text = None

    @staticmethod
    def _hint(obj, problem, fix, example=""):
        """统一报错模板：对象定位｜问题｜修法｜示例。"""
        msg = f"{obj}: {problem}。修法：{fix}"
        if example:
            msg += f"。示例：{example}"
        return msg

    def register_check(self, fn):
        """扩展点：项目自定义校验 fn(validator, report)，在内置 13 项之后执行。"""
        self._extra.append(fn)
        return fn

    def run_all(self) -> Report:
        for c in (self.c01_reference_integrity, self.c02_state_structure,
                  self.c03_precondition_structure, self.c04_mirror_integrity,
                  self.c04b_mirror_role_swap,
                  self.c05_branch_penetration, self.c06_structural_consistency,
                  self.j11_causal_uniqueness, self.c07_causal_consistency,
                  self.c08_composition_sync,
                  self.c09_cross_module, self.c10_char_safety,
                  self.c11_null_spec, self.c12_operations, self.c13_direction,
                  self.c14_expected_direction, self.c16_state_whitelist,
                  self.c17_structural_cd_review, self.c18_inv_operations_role,
                  self.c20_inv_branch_br_coverage,
                  self.c21_inv_label_refs, self.c22_inv_role_coverage,
                  self.c23_inv_xc_desc_prefix, self.c24_inv_br_constrained_entity,
                  self.c25_inv_mirror_target_transition,
                  self.c26_inv_event_entity, self.c27_inv_event_coverage,
                  self.c28_inv_branch_br_hook, self.c29_inv_op_ref_entity,
                  self.c30_inv_op_link, self.c31_inv_branch_tt_deviation,
                  self.c33_flow_tables, self.c34_state_aliases,
                  self.c35_flip_sentence, self.c36_birth_anchor_candidates):
            c()
        for c in (self.j01_landed_apis, self.j02_reference_resolution,
                  self.j03_single_birth, self.j04_first_occurrence_coverage,
                  self.j05_op_transition_hooks, self.j06_orphan_trace,
                  self.j07_schema_compliance, self.j08_pair_gate,
                  self.j09_companion_creation,
                  self.j12_document_identity, self.j13_branch_ownership,
                  self.j14_register_trace, self.j15_self_report,
                  self.j16_inferred_pairing, self.j17_identifier_shape,
                  self.j18_no_in_edge, self.j19_xc_contract,
                  self.j20_direction_reconcile, self.j21_tag_reconcile,
                  self.j22_event_reference, self.j23_stage_hint_gap,
                  self.j24_stage_hint_contract):
            c()
        for fn in self._extra:
            fn(self, self.report)
        return self.report

    # ---- 机制契约 J1-J13 ----
    def _j1_record(self, name):
        return self.m.api_calls.get(name, 0)

    def j01_landed_apis(self):
        """J1：执行序列各节在有可登记内容时至少一次真实调用。

        真实调用由 DomainModel 在 add_* 校验通过后登记，避免把“集合为空
        但调用失败”误判为已落盘。带明确内容信号的缺调用为 error；只有
        推导性信号（如多实体可能无结构关系）降为 warning。
        """
        r = self.report
        m = self.m
        if self._j1_record("add_event") == 0 and m.transitions:
            r.error("J1", self._hint(
                "§2 事件台账", "有状态转换但 add_event 零调用",
                "先补 add_event 台账，再补对应转换"), "add_event")
        if self._j1_record("set_prohibition_config") == 0 and \
                (m.events or m.transitions):
            r.error("J1", self._hint(
                "1.0 词表", "set_prohibition_config 零调用",
                "调用一次 m.set_prohibition_config(config=...)"), "set_prohibition_config")
        non_system_roles = {x for t in m.transitions
                            for x in (t["role"] if isinstance(t["role"], (list, tuple))
                                      else [t["role"]])
                            if x not in RESERVED_ROLES}
        if self._j1_record("add_role") == 0 and non_system_roles:
            r.error("J1", self._hint(
                "1.1 角色", f"转换使用角色 {sorted(non_system_roles)} 但 add_role 零调用",
                "先 add_role 登记角色"), "add_role")
        if self._j1_record("add_permission") == 0 and any(
                e["operations"] for e in m.entities) \
                and not self._exempted("add_permission", "权限"):
            r.warn("J1", self._hint(
                "1.1 权限", "实体已有 operations 但 add_permission 零调用",
                "按角色补 add_permission；确无权限章节则在裁决登记册写豁免条目"),
                "add_permission")
        if self._j1_record("add_entity") == 0 and (m.events or m.transitions):
            r.error("J1", self._hint(
                "1.4 实体", "有台账/转换但 add_entity 零调用",
                "先 add_entity 建承载实体"), "add_entity")
        if self._j1_record("add_structural") == 0 and len(m.entities) > 1 \
                and not self._exempted("add_structural", "结构关系"):
            r.warn("J1", self._hint(
                "1.5 结构关系", "多实体但 add_structural 零调用",
                "复核是否存在归属/引用关系；确无则在裁决登记册写排除依据"), "add_structural")
        branch_like = any("branch" in t.get("traits", []) for t in m.transitions)
        if self._j1_record("add_branch_dimension") == 0 and branch_like \
                and not self._exempted("add_branch_dimension", "分支维度"):
            r.warn("J1", self._hint(
                "Step2 分支", "有 branch 转换但 add_branch_dimension 零调用",
                "注册分支维度或删除误标 branch 的 traits"), "add_branch_dimension")
        if self._j1_record("add_trans") == 0 and m.events:
            r.error("J1", self._hint(
                "3.1 转换", "有事件台账但 add_trans 零调用",
                "为每条事件状态面补 add_trans"), "add_trans")
        stateful_ops = self._j5_stateful_ops()
        if self._j1_record("link_op_transition") == 0 and stateful_ops:
            r.error("J1", self._hint(
                "3.3 op-转换关联",
                f"有状态迁移 op {len(stateful_ops)} 个但 link_op_transition 零调用",
                "补 link_op_transition 或在 op.note 明写豁免理由"),
                "link_op_transition")
        if self._j1_record("add_trans") and not any(
                t["preconditions"] for t in m.transitions) \
                and not self._exempted("precond", "前置"):
            r.warn("J1", self._hint(
                "3.2 前置构造", "已有转换但 precond/state_ref 全部为空",
                "复核创建/门禁前置；确无则在裁决登记册写豁免条目"), "precond")
        step5 = (self._j1_record("add_invalid")
                 + self._j1_record("add_xc") + self._j1_record("add_br"))
        # 「豁免成文」：推导性缺调用的唯一合法豁免 = 登记册有条目点名该 API/步骤
        if step5 == 0 and m.transitions:
            if not self._exempted("add_br", "BR", "约束"):
                r.warn("J1", self._hint(
                    "Step4 约束", "invalid/XC/BR 三类均零调用",
                    "回访原文补充约束；确无约束则在裁决登记册写豁免条目"), "add_br")
        elif self._j1_record("add_br") == 0 and m.transitions \
                and not self._exempted("add_br", "BR"):
            r.warn("J1", self._hint(
                "Step4 BR", "add_br 零调用且登记册无豁免",
                "回访原文补充规范性约束句；确无则在裁决登记册写豁免条目"), "add_br")
        if self._j1_record("add_invalid") == 0 and m.transitions \
                and not self._exempted("add_invalid", "invalid"):
            r.warn("J1", self._hint(
                "Step4 invalid", "add_invalid 零调用且登记册无豁免",
                "原文无明文禁止的状态转换时，在裁决登记册写豁免条目"), "add_invalid")
        if self._j1_record("add_causal") == 0 and m.transitions \
                and not self._exempted("add_causal", "因果"):
            r.warn("J1", self._hint(
                "3.4 因果", "add_causal 零调用且登记册无豁免",
                "过 Q1→Q2→Q3 鉴别补 add_causal；皆止于 Q2 时在裁决登记册写豁免条目"),
                "add_causal")

    def j02_reference_resolution(self):
        """J2：产物内引用端点与来源可定位。"""
        r = self.report
        for t in self.m.transitions:
            d = self.dims.get((t["entity"], t["dimension"]))
            if d is None:
                continue        # C01 已报实体/维度缺失
            for state in (t["from"], t["to"]):
                if state is not None and state not in d["states"]:
                    r.error("J2", self._hint(
                        t["id"], f"转换端点 {state!r} 不在维度值域",
                        "修正 frm/to 或补 states"), t["id"])
            for p in t["preconditions"]:
                if p.get("type") != "state_ref" or not isinstance(p.get("ref"), dict):
                    continue
                ref = p["ref"]
                d = self.dims.get((ref.get("entity"), ref.get("dimension")))
                if d is None or ref.get("state") not in d["states"]:
                    r.error("J2", self._hint(
                        t["id"], f"state_ref 三元组不可定位：{ref!r}",
                        "改为实际持有该状态的 entity.dimension.state"), t["id"])
        actor_ids = ({x["name"] for x in self.m.roles} | set(RESERVED_ROLES))
        for e in self.m._events.values():
            if e["actor"] not in actor_ids:
                r.error("J2", self._hint(
                    e["id"], f"actor {e['actor']!r} 不在角色 name 中",
                    "改为 add_role 的 name 或 system"), e["id"])
        branch_values = {b["value"] for d in self.m.branch_dimensions
                         for b in d["branches"] if b.get("value")}
        for t in self.m.transitions:
            bad = [v for v in t.get("branch_values", []) if v not in branch_values]
            if bad:
                r.error("J2", self._hint(
                    t["id"], f"branch_values 不在分支值域: {bad}",
                    "改为 add_branch_dimension 的 value，或先注册分支维度"), t["id"])
        for link in self.m.op_links:
            bad = [tid for tid in link["transitions"] if tid not in self.trans]
            if bad:
                r.error("J2", self._hint(
                    f"{link['entity']}.{link['op']}",
                    f"link_op_transition 目标不存在: {bad}",
                    "改为已声明转换的 tid"), link["entity"])
        artifacts = []
        for e in self.m.entities:
            for o in e["operations"]:
                artifacts.append((o, self._flatten(o)))
        for coll in (self.m.transitions, self.m.business_rules,
                     self.m.invalid_transitions, self.m.cross_entity):
            for x in coll:
                artifacts.append((x, self._flatten(x)))
        for kw in self.m.prohibition_config.get("prohibit_keywords", []):
            if not any(kw in text and item.get("source_ref")
                       for item, text in artifacts):
                r.warn("J2", self._hint(
                    f"prohibit_keyword[{kw!r}]",
                    "未在带 source_ref 的产物内容中定位",
                    "核对原文；保留时在 BR/precondition/invalid 内容中保留原句并携带 source_ref"),
                    kw)
        all_text = " ".join(filter(None, (
            self._flatten(self.m.meta),
            *(self._flatten(x) for x in self.m.transitions),
            *(self._flatten(x) for x in self.m.business_rules),
            *(self._flatten(x) for x in self.m.cross_entity),
            *(self._flatten(x) for x in self.m.invalid_transitions))))
        if "[待写入" in all_text:
            r.error("J2", self._hint(
                "交付产物", "残留 [待写入 标记",
                "逐条兑现为 add_xc/add_br 或删除未兑现标记"), "[待写入")

    def j03_single_birth(self):
        """J3：单次出生；平行流程的互斥分支身份可合法分立。"""
        r = self.report
        by_dim = {}
        for t in self.m.transitions:
            by_dim.setdefault((t["entity"], t["dimension"]), []).append(t)
        for key, ts in by_dim.items():
            creates = [t for t in ts if t["from"] is None]
            for i, a in enumerate(creates):
                for b in creates[i + 1:]:
                    av, bv = set(a.get("branch_values") or []), \
                        set(b.get("branch_values") or [])
                    if not av or not bv or (av & bv):
                        r.error("J3", self._hint(
                            f"{key[0]}.{key[1]}",
                            f"同一维度重复 frm=None 出生：{a['id']} / {b['id']}",
                            "仅互斥 branch_values 可分立；否则合并为一行创建或迁移到真实 frm"),
                            f"{a['id']}|{b['id']}")
        for e in self.m.entities:
            for d in e["state_dimensions"]:
                states = d.get("states", [])
                if len(states) != len(set(states)):
                    r.error("J3", self._hint(
                        f"{e['id']}.{d['dimension_name']}", "states 含重复值",
                        "去重，或合并同义状态并在 note 说明"), e["id"])

    def j04_first_occurrence_coverage(self):
        """J4：每条事件的首现动作在其状态面有对应转换。"""
        r = self.report
        first = {}
        for e in self.m._events.values():
            key = (e["entity"], e["dimension"], e["action"])
            first.setdefault(key, e["id"])
        trans_actions = {(t["entity"], t["dimension"], t["action"])
                         for t in self.m.transitions}
        for key, eid in sorted(first.items()):
            if key not in trans_actions:
                r.error("J4", self._hint(
                    eid, f"首现动作 {key[2]!r} 在 {key[0]}.{key[1]} 无转换",
                    "补对应 add_trans，并 note 源自该事件"), eid)

    def _j5_stateful_ops(self):
        result = []
        for e in self.m.entities:
            actions = {t["action"] for t in self.m.transitions
                       if t["entity"] == e["id"]}
            for o in e["operations"]:
                explicit_none = "无对应转换" in (o.get("note") or {}).get("comment", "")
                if (o.get("category") == "crud" or o["name"] in actions) \
                        and not explicit_none:
                    result.append((e, o))
        return result

    def j05_op_transition_hooks(self):
        """J5：状态迁移 op 至少有内联 linked_transitions 或 §3.3 登记。"""
        linked = {(x["entity"], x["op"]) for x in self.m.op_links
                  if x.get("transitions")}
        for e, o in self._j5_stateful_ops():
            if (e["id"], o["name"]) in linked or o.get("linked_transitions"):
                continue
            self.report.warn("J5", self._hint(
                f"{e['id']}.{o['name']}",
                "状态迁移 op 的 linked_transitions 与 link_op_transition 均为空",
                "补 link_op_transition 或声明 stage_hint（生命周期落点在别实体时，"
                "证据=流程表阶段列）；确属属性操作则在 note.comment 写'无对应转换'及理由"),
                o["name"])

    def j06_orphan_trace(self):
        """J6：零转换维度保留孤岛三要素。"""
        by_dim = {(t["entity"], t["dimension"]) for t in self.m.transitions}
        for e in self.m.entities:
            for d in e["state_dimensions"]:
                if (e["id"], d["dimension_name"]) in by_dim:
                    continue
                text = self._flatten(d.get("note")) or ""
                has_section = any(k in text for k in ("回查", "章节", "§"))
                has_statement = any(k in text for k in ("命中", "语句", "原文"))
                has_reason = any(k in text for k in ("不立", "依据", "理由", "豁免"))
                if not (has_section and has_statement and has_reason):
                    self.report.warn("J6", self._hint(
                        f"{e['id']}.{d['dimension_name']}",
                        "孤岛维度 note 缺回查章节/命中语句/不立依据三要素",
                        "补齐三要素，或回 §2 补事件/转换"), d["dimension_name"])

    def j07_schema_compliance(self):
        """J7：列表形态、词表调用/键、枚举和 source_ref 作用域。"""
        r = self.report
        count = self._j1_record("set_prohibition_config")
        if count != 1:
            r.error("J7", self._hint(
                "prohibition_config", f"set_prohibition_config 调用 {count} 次",
                "限调一次；增量动词走 add_action_verbs/add_prohibit_keywords"),
                "set_prohibition_config")
        cfg = self.m.prohibition_config or {}
        if cfg and set(cfg) != {"action_verbs", "prohibit_keywords"}:
            r.error("J7", self._hint(
                "prohibition_config", f"config 键集非法: {sorted(cfg)}",
                "仅保留 action_verbs 与 prohibit_keywords 两键"), "config")
        from .schema import validate_output
        for t in self.m.transitions:
            for msg in validate_output("trans", t):
                r.error("J7", self._hint(t["id"], msg, "按 schema 注册表补字段"))
        for x in self.m.cross_entity:
            for msg in validate_output("xc", x):
                r.error("J7", self._hint(x["id"], msg, "按 schema 注册表补字段"))
        for b in self.m.business_rules:
            for msg in validate_output("br", b):
                r.error("J7", self._hint(b["id"], msg, "按 schema 注册表补字段"))
        for rel in self.m.structural_relations:
            for msg in validate_output("structural", rel):
                r.error("J7", self._hint(
                    f"{rel['from']}→{rel['to']}", msg, "按 schema 注册表补字段"))
        list_shapes = []
        for e in self.m.entities:
            ref = e["id"]
            list_shapes += [("tags", e.get("tags"), ref),
                            ("attributes", e.get("attributes"), ref),
                            ("state_dimensions", e.get("state_dimensions"), ref),
                            ("operations", e.get("operations"), ref)]
            for d in e["state_dimensions"]:
                dim_ref = f"{ref}.{d['dimension_name']}"
                list_shapes += [("states", d.get("states"), dim_ref),
                                ("terminal", d.get("terminal"), dim_ref),
                                ("inferred", d.get("inferred"), dim_ref)]
        for t in self.m.transitions:
            list_shapes += [("preconditions", t.get("preconditions"), t["id"]),
                            ("expected_results", t.get("expected_results"), t["id"]),
                            ("traits", t.get("traits"), t["id"]),
                            ("branch_values", t.get("branch_values"), t["id"])]
        for d in self.m.branch_dimensions:
            list_shapes += [("values", d.get("values"), d["dimension"]),
                            ("branches", d.get("branches"), d["dimension"])]
        for p in self.m.permissions:
            list_shapes += [("operations", p.get("operations"), p.get("role", ""))]
        for rel in self.m.transition_relations:
            list_shapes += [("evidence_transitions",
                             rel.get("evidence_transitions"),
                             f"{rel['from']}→{rel['to']}")]
        for name, val, ref in list_shapes:
            if not isinstance(val, list):
                r.error("J7", self._hint(
                    ref, f"列表字段 {name} 未显式赋值为 []/list",
                    "补空列表或改为列表"), ref)
        scope = self.m.meta.get("document_scope") or ""
        if scope:
            for item in (self.m.events + self.m.transitions
                         + self.m.invalid_transitions + self.m.cross_entity
                         + self.m.business_rules):
                if item.get("source_ref") and not self._source_ref_in_scope(
                        item["source_ref"], scope):
                    r.warn("J7", self._hint(
                        item.get("id", "event"),
                        f"source_ref {item['source_ref']!r} 未落在 document_scope",
                        "改用 document_scope 内章节号，或扩展 document_scope"),
                        item.get("id", ""))
        for e in self.m.entities:
            for o in e["operations"]:
                if o.get("source_ref") and not self._source_ref_in_scope(
                        o["source_ref"], scope):
                    r.warn("J7", self._hint(
                        f"{e['id']}.{o['name']}",
                        f"source_ref {o['source_ref']!r} 未落在 document_scope",
                        "改用 document_scope 内章节号，或扩展 document_scope"),
                        f"{e['id']}.{o['name']}")

    def _source_ref_in_scope(self, source_ref, scope):
        m = re.match(r"\s*§?\s*(\d+(?:\.\d+)?)", str(source_ref))
        if not m:
            return str(source_ref) in str(scope)
        ref = m.group(1)
        for lo, hi in re.findall(
                r"§?\s*(\d+(?:\.\d+)?)\s*[–—-]\s*§?\s*(\d+(?:\.\d+)?)", str(scope)):
            try:
                chapter = int(float(ref.split(".")[0]))
                if int(float(lo)) <= chapter <= int(float(hi)):
                    return True
            except ValueError:
                pass
        for tok in re.findall(r"§?\s*(\d+(?:\.\d+)?)", str(scope)):
            if ref == tok or ref.startswith(tok + "."):
                return True
        return False

    def j08_pair_gate(self):
        """J8：聚合/记录同动作时，聚合行须含记录实体 state_ref 门禁。"""
        r = self.report
        parents = {(x["from"], x["to"]) for x in self.m.structural_relations
                   if x.get("relation_type") == "composition"
                   and x.get("ownership_dimension") == "business_ownership"}
        by_action = {}
        for t in self.m.transitions:
            by_action.setdefault(t["action"], []).append(t)
        for action, ts in by_action.items():
            for parent, child in parents:
                aggregate = [t for t in ts if t["entity"] == parent]
                records = [t for t in ts if t["entity"] == child]
                if not aggregate or not records:
                    continue
                record_refs = {((p.get("ref") or {}).get("dimension"),
                                (p.get("ref") or {}).get("state"))
                               for t in records for p in t.get("preconditions", [])
                               if p.get("type") == "state_ref"
                               and (p.get("ref") or {}).get("entity") == child}
                if not record_refs:
                    continue
                for t in aggregate:
                    gated = any(
                        p.get("type") == "state_ref"
                        and (p.get("ref") or {}).get("entity") == child
                        and ((p.get("ref") or {}).get("dimension"),
                             (p.get("ref") or {}).get("state")) in record_refs
                        for p in t.get("preconditions", []))
                    if not gated:
                        r.warn("J8", self._hint(
                            t["id"],
                            f"聚合/记录动作 {action!r} 的聚合行缺 {child} state_ref 门禁",
                            "在聚合行前置补 state_ref(child,record_dimension,记录行前置值)"),
                            t["id"])

    def j09_companion_creation(self):
        """J9：判 (b) 子实体创建须有父实体 state_ref；同动作共创建豁免。"""
        r = self.report
        comps = [x for x in self.m.structural_relations
                 if x.get("relation_type") == "composition"
                 and x.get("ownership_dimension") == "business_ownership"]
        for rel in comps:
            parent, child = rel["from"], rel["to"]
            parent_actions = {t["action"] for t in self.m.transitions
                              if t["entity"] == parent}
            creates = [t for t in self.m.transitions
                       if t["entity"] == child and t["from"] is None]
            for t in creates:
                note = self._flatten(t.get("note")) or ""
                if "同动作共创建" in note or t["action"] in parent_actions:
                    continue
                if any(p.get("type") == "state_ref"
                       and (p.get("ref") or {}).get("entity") == parent
                       for p in t.get("preconditions", [])):
                    continue
                r.warn("J9", self._hint(
                    t["id"],
                    f"composition {parent}→{child} 的创建行缺父实体 state_ref "
                    "且未自报同动作共创建",
                    "补 state_ref(parent,...) 或在 note.comment 写'同动作共创建'及父行锚点"),
                    t["id"])

    def j11_causal_uniqueness(self):
        """J11：同 (frm,to) 只保留一条 add_causal；重复只能升级合并。"""
        r = self.report
        seen = set()
        for rel in self.m.transition_relations:
            key = (rel["from"], rel["to"])
            if key in seen:
                r.warn("J11", self._hint(
                    f"因果 {key[0]}→{key[1]}", "同 (frm,to) 重复 add_causal",
                    "合并到首条并升级 trigger_source/合并 evidence，不新增行"),
                    f"{key[0]}|{key[1]}")
            seen.add(key)

    def j12_document_identity(self):
        """J12：同 action 跨互斥分支组且 from 集不同，须 note.doc_identity。"""
        r = self.report
        groups = {}
        for t in self.m.transitions:
            if t.get("branch_values"):
                groups.setdefault(t["action"], []).append(t)
        for action, ts in groups.items():
            for i, a in enumerate(ts):
                for b in ts[i + 1:]:
                    av, bv = set(a["branch_values"]), set(b["branch_values"])
                    if av.isdisjoint(bv) and len({a["from"], b["from"]}) > 1:
                        for t in (a, b):
                            if not (t.get("note") or {}).get("doc_identity"):
                                r.warn("J12", self._hint(
                                    t["id"],
                                    f"action {action!r} 跨互斥分支且 from 不同，缺 note.doc_identity",
                                    "在 note 补本分支实义单据身份，并限定 expected_results"),
                                    t["id"])

    def j13_branch_ownership(self):
        """J13：平行流程同维度多出生时，后续推进转换须声明 branch_values。"""
        r = self.report
        by_dim = {}
        for t in self.m.transitions:
            by_dim.setdefault((t["entity"], t["dimension"]), []).append(t)
        for key, ts in by_dim.items():
            creates = [t for t in ts if t["from"] is None]
            owned = [set(t.get("branch_values") or []) for t in creates]
            parallel = len(creates) > 1 and all(owned) and all(
                owned[i].isdisjoint(owned[j])
                for i in range(len(owned)) for j in range(i + 1, len(owned)))
            if not parallel:
                continue
            for t in ts:
                if t["from"] is not None and not t.get("branch_values"):
                    r.warn("J13", self._hint(
                        t["id"],
                        f"平行流程 {key[0]}.{key[1]} 的推进转换未声明 branch_values",
                        "按所属分支补 branch_values，避免另一分支相位链成环"), t["id"])

    # ---- J14-J22：prompt 自查条目机械化（原「交付回访 / 判定自报 / 豁免成文」）----
    # 原先写在 prompt 里让 LLM 自查的机械项，改为框架核验 + J 通道回喂；prompt 只留
    # 无机械兜底的语义项（准入/台账正向完备/因果鉴别）。
    _BACK_WORDS = ("回退", "返回", "驳回", "退回")
    _LATERAL_WORDS = ("暂停", "挂起", "停用")
    _RESUME_WORDS = ("重启", "恢复", "启用")
    _LEVEL_MARK = re.compile(r"[⓪①②③④⑤]|序判")
    _QUAD_MARK = re.compile(r"[（(]\s*[abcd]\s*[)）]|判\s*[abcd](?![A-Za-z])")
    _STRONG_WORDS = re.compile(r"必须|不得|禁止|不允许|不可以|不能|不可")
    _ENTITY_ID = re.compile(r"^E-[A-Za-z]{2,6}$")
    _SELF_MADE_REF = re.compile(r"^[A-Za-z]{1,5}-\d")      # 自造编号（FR-001 类）
    _REGISTER_ENTRY = re.compile(r"#\s*\[D(\d+)\](.*)")
    _MAX_R = 14

    def _data_source(self):
        """数据模块源码（登记册/别名归并是注释，只能读源码）。定位调用栈中的
        build() 帧取所在模块源码；取不到（REPL/exec）返回空串，相关检查静默跳过。"""
        if self._src is None:
            src = ""
            try:
                import inspect
                from .model import DomainModel
                for fr in inspect.stack():
                    # 只认数据模块的 build()：其模块全局域导入了 DomainModel
                    # （inspect/linecache 等标准库内部也有名为 build 的帧）
                    if fr.function != "build" or \
                            fr.frame.f_globals.get("DomainModel") is not DomainModel:
                        continue
                    src = inspect.getsource(inspect.getmodule(fr.frame) or fr.frame)
                    break
            except (OSError, TypeError):
                src = ""
            self._src = src or ""
        return self._src

    @classmethod
    def parse_register(cls, src):
        """裁决登记册注释段 → (条目正文文本, [(D号, R号|None, 是否有引用)])。
        引用可指 R 条目（校验范围），也可指执行步骤/§节（豁免条目常见，不校验）。"""
        text, entries = [], []
        for line in (src or "").splitlines():
            m = cls._REGISTER_ENTRY.match(line.strip())
            if not m:
                continue
            body = m.group(2).strip()
            text.append(body)
            r = re.search(r"引用[：:]\s*(.*)$", body)
            target = r.group(1).strip() if r else ""
            rn = re.match(r"R(\d+)$", target)
            entries.append((int(m.group(1)), int(rn.group(1)) if rn else None,
                            bool(target)))
        return "\n".join(text), entries

    def _register_text(self):
        if self._reg_text is None:
            self._reg_text = self.parse_register(self._data_source())[0]
        return self._reg_text

    def _exempted(self, *keys):
        """豁免成文：登记册条目点名该 API 或步骤名即视为已豁免。
        源码不可得（REPL/exec/CLI 后置 assemble，栈中无 build 帧）时登记册
        不可见，与 J14 一致按「静默跳过」语义放行——不可见≠未豁免。"""
        text = self._register_text()
        if not text:
            return True
        return any(k in text for k in keys)

    def j14_register_trace(self):
        """J14：裁决留痕/豁免成文——登记册段位在、条目引用的 R 条目真实存在、
        语义改判有留痕。"""
        src = self._data_source()
        if not src:
            return
        r = self.report
        text, entries = self.parse_register(src)
        self._reg_text = text
        if "裁决登记册" not in src:
            r.warn("J14", self._hint(
                "build()", "缺「裁决登记册」注释段位",
                "骨架注释段位逐字保留；无裁决时保留段位并注明「无」",
                "# ===== 裁决登记册 ====="), "build")
        for d, rn, has_ref in entries:
            if not has_ref:
                r.warn("J14", self._hint(
                    f"登记册[D{d}]", "缺「引用：R条目号」（或豁免所指的步骤）",
                    f"补 引用：R1–R{self._MAX_R} 之一"), f"D{d}")
            elif rn is not None and not 1 <= rn <= self._MAX_R:
                r.warn("J14", self._hint(
                    f"登记册[D{d}]", f"引用的 R{rn} 不存在",
                    f"改为 R1–R{self._MAX_R}"), f"D{d}")
        overrides = [t["id"] for t in self.m.transitions
                     if t["from"] is not None
                     and "语义" in (self._flatten(t.get("note")) or "")]
        if overrides and not entries:
            r.warn("J14", self._hint(
                "裁决登记册",
                f"{len(overrides)} 条转换按语义优先改判 direction（如 {overrides[0]}）"
                "但登记册零条目",
                "按「[Dn] 冲突：… | 裁决：… | 引用：R条目号」补留痕",
                "[D9] 冲突：序判④ vs 流程语义 | 裁决：语义forward | 引用：R11"),
                "裁决登记册")

    def j15_self_report(self):
        """J15：判定自报——结构四元级次、direction 命中级次、分支三型、
        BR restrictive 命中原词；反向抓「desc 有强制措辞但 restrictive 缺省」。"""
        r = self.report
        for rel in self.m.structural_relations:
            if not self._QUAD_MARK.search(self._flatten(rel.get("note")) or ""):
                r.warn("J15", self._hint(
                    f"结构 {rel['from']}→{rel['to']}", "note 未注四元判定级次",
                    "在 note.comment 写「判定(b)：…」", "判定(b)：B 无独立创建…"),
                    rel["to"])
        for t in self.m.transitions:
            if not self._LEVEL_MARK.search(self._flatten(t.get("note")) or ""):
                r.warn("J15", self._hint(
                    t["id"], "note 未注 direction 命中级次",
                    "comment 写命中级次；语义改判写「序判④，语义forward（理由）」",
                    "源自 e03；③"), t["id"])
        for b in self.m.business_rules:
            comment = self._flatten(b.get("note")) or ""
            if b.get("restrictive") and "命中" not in comment:
                r.warn("J15", self._hint(
                    b["id"], "restrictive=True 但 note 未注命中的强制原词",
                    "note.comment 写「restrictive命中'必须'」",
                    "restrictive命中'必须'"), b["id"])
            if not b.get("restrictive") and self._STRONG_WORDS.search(b.get("desc") or ""):
                r.warn("J15", self._hint(
                    b["id"], "desc 含强制措辞但 restrictive 缺省 False",
                    "强制约束置 restrictive=True 并在 note 注命中原词；"
                    "支持性规则在 note 说明不属强制的理由"), b["id"])
        for d in self.m.branch_dimensions:
            if not re.search(r"[①②③]", d.get("evidence") or ""):
                r.warn("J15", self._hint(
                    f"分支维度[{d['dimension']}]", "evidence 未注三型序号",
                    "evidence 写「②；运行时选择型：…」"), d["dimension"])

    @staticmethod
    def _has_basis(note):
        """推断依据只认 note.comment（note 经 N() 归一后恒有 inferred 键，
        不能用展平文本判空）。"""
        return bool(isinstance(note, dict) and (note.get("comment") or "").strip())

    def j16_inferred_pairing(self):
        """J16：推断与依据成对——inferred 非空必有依据，inferred 值必在 states。"""
        r = self.report
        for e in self.m.entities:
            for d in e["state_dimensions"]:
                ref = f"{e['id']}.{d['dimension_name']}"
                inferred = d.get("inferred") or []
                for s in inferred:
                    if s not in d["states"]:
                        r.error("J16", self._hint(
                            ref, f"inferred 值[{s}]不在 states",
                            "补入 states 或移出 inferred"), e["id"])
                if inferred and not self._has_basis(d.get("note")):
                    r.warn("J16", self._hint(
                        ref, "维度 inferred 非空但 note 无依据",
                        "note 写推断依据",
                        "note={\"comment\": \"文档未枚举，据…语义命名\"}"), e["id"])
            for o in e["operations"]:
                note = o.get("note") or {}
                if note.get("inferred") and not self._has_basis(note):
                    r.warn("J16", self._hint(
                        f"{e['id']}.{o['name']}", "op 标 inferred 但无 comment",
                        "N(inferred=True, comment=\"依据…\")"), o["name"])
        for coll in (self.m.transitions, self.m.structural_relations,
                     self.m.transition_relations, self.m.business_rules):
            for x in coll:
                note = x.get("note") or {}
                if isinstance(note, dict) and note.get("inferred") \
                        and not self._has_basis(note):
                    r.warn("J16", self._hint(
                        x.get("id", f"{x.get('from')}→{x.get('to')}"),
                        "标 inferred 但 note 无依据",
                        "note={\"inferred\": True, \"comment\": \"依据…\"}"),
                        x.get("id", ""))

    def j17_identifier_shape(self):
        """J17：编号不重复、实体 ID 形态、source_ref 非自造编号体系。"""
        r = self.report
        for dup in self.m._dup_ids:
            kind, label = dup.split(":", 1)
            r.error("J17", self._hint(
                f"{kind}[{label}]", "编号重复（编号移交后引用会指向错误条目）",
                "改为唯一编号"), label)
        for e in self.m.entities:
            if not self._ENTITY_ID.fullmatch(e["id"]):
                r.warn("J17", self._hint(
                    e["id"], "实体 ID 非 E-{2~6字母} 形态", "改为 E-XXX"), e["id"])
        refs = [(x["id"], x.get("source_ref"))
                for coll in (self.m.events, self.m.transitions,
                             self.m.invalid_transitions, self.m.cross_entity,
                             self.m.business_rules) for x in coll]
        refs += [(f"{e['id']}.{o['name']}", o.get("source_ref"))
                 for e in self.m.entities for o in e["operations"]]
        for owner, s in refs:
            if s and self._SELF_MADE_REF.match(s):
                r.warn("J17", self._hint(
                    owner, f"source_ref {s!r} 疑自造编号体系",
                    "仅用原文真实章节号与标题词，如 20.4.1.2实验室审核"), owner)

    def j18_no_in_edge(self):
        """J18：非 initial 状态须有入边；无入边先回查补事件，穷尽后才可孤岛标注
        （维度 note 留回查痕迹即视为已回查）。零转换维度由 J6 兜底。"""
        r = self.report
        landed = {}
        for t in self.m.transitions:
            if t["to"] is not None:
                landed.setdefault((t["entity"], t["dimension"]), set()).add(t["to"])
        for e in self.m.entities:
            for d in e["state_dimensions"]:
                key = (e["id"], d["dimension_name"])
                if key not in landed:
                    continue
                note = self._flatten(d.get("note")) or ""
                traced = any(k in note for k in ("回查", "孤岛", "枚举但无事件覆盖"))
                for s in d["states"]:
                    if s == d["initial"] or s in landed[key] or traced:
                        continue
                    r.warn("J18", self._hint(
                        f"{key[0]}.{key[1]}", f"状态[{s}]非 initial 且无入边",
                        "先回查阶段叙述/职责/功能章节补事件；穷尽无语句才孤岛标注，"
                        "并在维度 note 记回查章节＋命中语句＋不立依据"), key[0])

    def j19_xc_contract(self):
        """J19：XC 生产者契约——source_transition 是达 source_state 的生产者转换；
        联动 XC 的 target_transition 必填。"""
        r = self.report
        for x in self.m.cross_entity:
            if x.get("xc_source") == "联动" and not x.get("target_transition"):
                r.warn("J19", self._hint(
                    x["id"], "联动 XC 缺 target_transition",
                    "填消费该联动的转换；target_condition＝该转换的 to 新值"), x["id"])
            prod = self.trans.get(x["source_transition"])
            if prod is None:
                continue            # 引用不存在由 C01 报，不重复
            if prod["entity"] != x["source_entity"] or prod["to"] != x["source_state"]:
                r.warn("J19", self._hint(
                    x["id"],
                    f"source_transition={x['source_transition']} 不是达 "
                    f"{x['source_entity']} 状态[{x['source_state']}] 的生产者转换"
                    f"（该转换 to={prod['to']!r}）",
                    "改填 to=source_state 的生产者转换"), x["id"])

    def _expected_direction(self, t):
        """按 prompt R11 规则推导 direction：创建→forward；动作词→backward/
        lateral/resume；自环→forward；侧挂；否则按枚举序。端点不在值域返回 None。"""
        if t["from"] is None:
            return "forward"
        a = t.get("action") or ""
        if any(w in a for w in self._BACK_WORDS):
            return "backward"
        if any(w in a for w in self._LATERAL_WORDS):
            return "lateral"
        if any(w in a for w in self._RESUME_WORDS):
            return "resume"
        if t["from"] == t["to"]:
            return "forward"
        if t["to"] in self.lateral_states:
            return "lateral"
        if t["from"] in self.lateral_states:
            return "resume"
        d = self.dims.get((t["entity"], t["dimension"]))
        if not d or t["from"] not in d["states"] or t["to"] not in d["states"]:
            return None
        return "forward" if d["states"].index(t["from"]) < d["states"].index(t["to"]) \
            else "backward"

    def j20_direction_reconcile(self):
        """J20：声明 direction 与 R11 规则推导对账。note 含「语义」＝已按语义优先
        改判并留痕，合法差异不报。"""
        r = self.report
        for t in self.m.transitions:
            expected = self._expected_direction(t)
            if expected is None or t.get("direction") == expected:
                continue
            if "语义" in (self._flatten(t.get("note")) or ""):
                continue
            r.warn("J20", self._hint(
                t["id"],
                f"direction={t['direction']!r} 与规则推导 {expected!r} 不一致"
                f"（{t['from']}→{t['to']}，action={t['action']!r}）",
                f"改为 {expected}；确属语义冲突则保留并在 comment 写"
                f"「序判X，语义{t['direction']}（理由）」"), t["id"])

    def j21_tag_reconcile(self):
        """J21：可确定性推导的 tags 与产物对账（multi-state/configurable 精确；
        approvable/collaborative/expirable 为单向「应标未标」）。"""
        r = self.report
        for e in self.m.entities:
            tags = set(e.get("tags") or [])
            trans = [t for t in self.m.transitions if t["entity"] == e["id"]]
            expected = set()
            if len(e["state_dimensions"]) >= 2:
                expected.add("multi-state")
            if any(a.get("is_config") for a in e.get("attributes") or []):
                expected.add("configurable")
            if any("审批" in (t.get("action") or "") for t in trans):
                expected.add("approvable")
            if any(w in (t.get("to") or "") or w in (t.get("action") or "")
                   for t in trans for w in ("失效", "过期")):
                expected.add("expirable")
            by_dim = {}
            for t in trans:
                roles = t["role"] if isinstance(t["role"], (list, tuple)) else [t["role"]]
                by_dim.setdefault(t["dimension"], set()).update(roles)
            if any(len(roles) >= 2 for roles in by_dim.values()):
                expected.add("collaborative")
            extra = {"multi-state", "configurable"} & (tags - expected)
            missing = expected - tags
            if extra or missing:
                r.warn("J21", self._hint(
                    e["id"], f"tags={sorted(tags)} 与推导 {sorted(expected)} 不一致"
                    f"（应删={sorted(extra) or '无'}，应补={sorted(missing) or '无'}）",
                    "按 tags 判据修正"), e["id"])

    def j22_event_reference(self):
        """J22：转换 note 引用的事件须与本转换 (entity, dimension, action) 一致
        （回访⑤′）。「源自eXX语境」式引用＝该转换自身缺台账事件。"""
        r = self.report
        events = self.m._events
        for t in self.m.transitions:
            note = self._flatten(t.get("note")) or ""
            if not note or "inferred" in note:
                continue        # 状态机闭环转换：C27 已豁免反向检查
            refs = set(LOCAL_LABEL.findall(note)) & set(events)
            if refs and not any(
                    events[eid]["entity"] == t["entity"]
                    and events[eid]["dimension"] == t["dimension"]
                    and events[eid]["action"] == t["action"] for eid in refs):
                r.warn("J22", self._hint(
                    t["id"],
                    f"note 引用事件 {sorted(refs)} 与本转换 "
                    f"({t['entity']}, {t['dimension']}, {t['action']!r}) 不一致",
                    "为本转换补 add_event(eid, 同 entity/dimension/action) 并引用之；"
                    "他实体事件只作门禁语境时不作为「源自」引用"), t["id"])

    def j23_stage_hint_gap(self):
        """J23：属性操作豁免与状态语义矛盾——crud op 声明「无对应转换」（豁免 J5）
        但 expected_results 提及已知状态值（≥3字，最长匹配）且无任何锚定路径
        （无 stage_hint、无挂接、无同动作转换）→ 实际推动生命周期却无阶段锚定。
        二选一：声明 stage_hint（证据=流程表阶段列/章节句）或修正豁免声明。"""
        r = self.report
        act_names = {t["action"] for t in self.m.transitions if t.get("action")}
        linked = {(x["entity"], x["op"]) for x in self.m.op_links
                  if x.get("transitions")}
        states = []
        for e in self.m.entities:
            for d in e["state_dimensions"]:
                states.extend(s for s in d["states"] if len(s) >= 3)
        states.sort(key=len, reverse=True)
        for e in self.m.entities:
            for o in e["operations"]:
                if o.get("category") != "crud" or o.get("stage_hint"):
                    continue
                if o.get("linked_transitions") or o["name"] in act_names \
                        or (e["id"], o["name"]) in linked:
                    continue
                if "无对应转换" not in (o.get("note") or {}).get("comment", ""):
                    continue        # 未声明豁免 → J5 已警告，不重复
                blob = "".join(o.get("expected_results") or [])
                hit = next((s for s in states if s in blob), None)
                if hit is None:
                    continue
                r.warn("J23", self._hint(
                    f"{e['id']}.{o['name']}",
                    f"声明「无对应转换」但 expected_results 提及状态值[{hit}]，"
                    "且无 stage_hint/挂接/同动作转换——实际推动生命周期却无阶段锚定",
                    "二选一：声明 stage_hint（anchor_state 落点，证据=流程表阶段列"
                    "/章节句写入 note.comment）；或修正豁免声明"), e["id"])

    def j24_stage_hint_contract(self):
        """J24：stage_hint 声明契约——hint 是散文清洗后 op 案的唯一相位锚，
        写错即静默 no-op（案塌落创建锚，排序事故；2026-12-17 编制结果报告
        P5→P3 同类）。
          ① 形态：dict，键 ⊆ {anchor_state, min_phase}；两键可并存
            （并存取 max，S1 _apply_stage_hint 语义）；
          ② min_phase：int（bool 不算）且 ≥0；
          ③ anchor_state：state 非空；三元组必须可解析——entity 缺省归属
            op 宿主实体，dimension 须属该实体，state 须在该 dimension.states；
            解析失败 = error（S1 _apply_stage_hint 对解析失败静默返回原相位，
            hint 无效无告警）。
        相位值的教义级一致性（效果锚 vs 入口锚）由 Gate V12 对账，此处只管
        声明可解析——P1 尚无相位表。
        """
        r = self.report
        ent_obj = {e2["id"]: e2 for e2 in self.m.entities}
        for e in self.m.entities:
            for o in e["operations"]:
                h = o.get("stage_hint")
                if h is None:
                    continue
                tag = f"{e['id']}.{o['name']}"
                if not isinstance(h, dict):
                    r.error("J24", self._hint(
                        tag, "stage_hint 非字典——S1 将静默忽略整个提示",
                        "改为 {anchor_state: {...}} 或 {min_phase: N}"), e["id"])
                    continue
                bad = set(h) - {"anchor_state", "min_phase"}
                if bad:
                    r.error("J24", self._hint(
                        tag, f"stage_hint 未知键 {sorted(bad)}"
                        "（有效键：anchor_state/min_phase）",
                        "修正键名；未知键被 S1 忽略即静默 no-op"), e["id"])
                mp = h.get("min_phase")
                if mp is not None and (isinstance(mp, bool)
                                       or not isinstance(mp, int) or mp < 0):
                    r.error("J24", self._hint(
                        tag, f"min_phase={mp!r} 非 ≥0 整数",
                        "min_phase 是相位下限声明，取被清散文旧锚（引擎相位表值）"),
                        e["id"])
                a = h.get("anchor_state")
                if a is None:
                    continue
                if not isinstance(a, dict) or not str(a.get("state") or "").strip():
                    r.error("J24", self._hint(
                        tag, "anchor_state 缺 state 或非字典",
                        "anchor_state 须含 state；entity/dimension 缺省归属宿主实体"),
                        e["id"])
                    continue
                ent_id = a.get("entity") or e["id"]
                dim = a.get("dimension")
                st = str(a["state"]).strip()
                te = ent_obj.get(ent_id)
                if te is None:
                    r.error("J24", self._hint(
                        tag, f"anchor_state.entity[{ent_id}] 未建模",
                        f"已登记实体: {sorted(ent_obj)}"), e["id"])
                    continue
                if dim is None:
                    if not any(st in d["states"] for d in te["state_dimensions"]):
                        r.error("J24", self._hint(
                            tag, f"anchor_state.state[{st}] 不在实体[{ent_id}]"
                            "任何维度的 states 中——S1 解析失败即静默 no-op",
                            "核对状态名拼写，或补声明 dimension"), e["id"])
                    continue
                d = self.dims.get((ent_id, dim))
                if d is None:
                    r.error("J24", self._hint(
                        tag, f"anchor_state.dimension[{dim}] 不属于实体[{ent_id}]",
                        f"{ent_id} 已建模维度: "
                        f"{[dd['dimension_name'] for dd in te['state_dimensions']]}"),
                        e["id"])
                elif st not in d["states"]:
                    r.error("J24", self._hint(
                        tag, f"anchor_state.state[{st}] 不在 {ent_id}.{dim}"
                        ".states 中",
                        f"{ent_id}.{dim} 已建模状态: {d['states']}"), e["id"])

    # 1. 引用完整性
    def c01_reference_integrity(self):
        r = self.report
        declared_roles = sorted({x["name"] for x in self.m.roles})
        for t in self.m.transitions:
            d = self.dims.get((t["entity"], t["dimension"]))
            if t["entity"] not in self.entities:
                r.error("C01", self._hint(
                    t["id"], f"引用未建模实体 {t['entity']}",
                    "核对实体 ID 拼写或补建 add_entity",
                    f"已登记实体: {sorted(self.entities)}"), t["id"])
            elif d is None:
                r.error("C01", self._hint(
                    t["id"], f"引用未建模维度 {t['entity']}.{t['dimension']}",
                    "在该实体 state_dimensions 中补建该维度"), t["id"])
            else:
                for s in (t["from"], t["to"]):
                    if s is not None and s not in d["states"]:
                        r.error("C01", self._hint(
                            t["id"], f"状态[{s}]不在 {t['dimension']} 的 states 中",
                            "将该状态补入 states，或修正 from/to 取值"), t["id"])
            roles = t["role"] if isinstance(t["role"], (list, tuple)) else [t["role"]]
            if any(x not in self.role_ids for x in roles):
                bad = [x for x in roles if x not in self.role_ids]
                r.error("C01", self._hint(
                    t["id"], f"引用未收录角色 {bad}",
                    "角色须先 add_role 登记，或用 system",
                    f"已登记角色: {declared_roles}"), t["id"])
        for x in self.m.cross_entity:
            if x["source_transition"] not in self.trans:
                r.error("C01", self._hint(
                    x["id"], f"XC 引用不存在的转换 {x['source_transition']}",
                    "改为已存在转换的局部标签/正式号",
                    f"已登记转换: {sorted(self.trans)}"), x["id"])
            tt = x.get("target_transition")
            if tt and tt not in self.trans:
                r.error("C01", self._hint(
                    x["id"], f"XC 引用不存在的消费者转换 {tt}",
                    "改为已存在转换的局部标签/正式号",
                    f"已登记转换: {sorted(self.trans)}"), x["id"])
            for eid in (x["source_entity"], x["target_entity"]):
                if eid not in self.entities:
                    r.error("C01", self._hint(
                        x["id"], f"XC 引用未建模实体 {eid}",
                        "核对实体 ID 或补建 add_entity",
                        f"已登记实体: {sorted(self.entities)}"), x["id"])
        for b in self.m.business_rules:
            for eid in b["entities_involved"]:
                if eid not in self.entities:
                    r.error("C01", self._hint(
                        b["id"], f"BR 引用未建模实体 {eid}",
                        "核对实体 ID 或补建 add_entity",
                        f"已登记实体: {sorted(self.entities)}"), b["id"])
        for rel in self.m.structural_relations + self.m.transition_relations:
            for eid in (rel["from"], rel["to"]):
                if eid not in self.entities:
                    r.error("C01", self._hint(
                        f"关系 {rel['from']}→{rel['to']}", f"引用未建模实体 {eid}",
                        "核对实体 ID 或补建 add_entity",
                        f"已登记实体: {sorted(self.entities)}"))

    # 2. 状态结构（铁律10）
    def c02_state_structure(self):
        r = self.report
        by_dim = {}
        for t in self.m.transitions:
            by_dim.setdefault((t["entity"], t["dimension"]), []).append(t)
        for key, d in self.dims.items():
            ts, terminal = by_dim.get(key, []), set(d["terminal"])
            if not ts:
                # 声明但零转换 = 枚举备份/未建模孤岛（glm5pr:94 孤岛处置）：
                # 非状态机，铁律10 创建转换/出边检查对空机不适用 → 降级警告。
                r.warn("C02", f"{key[0]}.{key[1]} 声明但零转换（非状态机，枚举备份或遗漏建模）")
                continue
            if not any(t["from"] is None and t["to"] == d["initial"] for t in ts):
                r.error("C02", self._hint(
                    f"{key[0]}.{key[1]}", f"初始状态[{d['initial']}]无创建转换",
                    "补一条 frm=None 的创建转换",
                    f"add_trans(frm=None, to='{d['initial']}', …)"))
            outs = {t["from"] for t in ts if t["from"] is not None}
            for s in d["states"]:
                if s not in terminal and s not in outs:
                    r.warn("C02", f"{key[0]}.{key[1]} 非终态[{s}]无出边（4.4①）")
            for t in list(ts):
                if t["from"] in terminal:
                    if t["from"] == t["to"]:
                        continue  # 自环豁免：属性操作同状态自环（glm5pr:87/:128/:131），
                                  # 不离开终态、不构成终态出边；删除会连带 C27 事件消费断链
                    if t["to"] in terminal:
                        self.m.transitions.remove(t)
                        r.fix(f"C02 铁律10: 移除终态间转换 {t['id']}"
                              f"（{t['from']}→{t['to']}），原数据应标 conflict")
                    elif "rollback" in t["traits"]:
                        r.warn("C02", f"rollback 转换的 from 为终态[{t['from']}]", t["id"])
                    else:
                        if t["from"] in d["terminal"]:
                            d["terminal"].remove(t["from"])
                            r.fix(
                                f"C02: {key[0]}.{key[1]} 终态[{t['from']}]有出边"
                                f"（转换 {t['id']}: {t['from']}→{t['to']}），"
                                f"已从 terminal 移除该状态（states/转换保持不变）"
                            )

    # 3. preconditions 结构（铁律12）
    def c03_precondition_structure(self):
        r = self.report
        for t in self.m.transitions:
            for p in t["preconditions"]:
                if not isinstance(p, dict) or not p.get("text"):
                    r.error("C03", self._hint(
                        t["id"], "precondition 必须为含非空 text 的对象",
                        "补 text 字段"), t["id"])
                    continue
                ptype = p.get("type")
                if ptype not in PRECOND_TYPES:
                    r.error("C03", self._hint(
                        t["id"], f"precondition type 非法: {ptype!r}",
                        "改为 PRECOND_TYPES 之一", f"合法值: {PRECOND_TYPES}"), t["id"])
                    continue
                if ptype == "state_ref":
                    ref = p.get("ref")
                    d = self.dims.get((ref.get("entity"), ref.get("dimension"))) \
                        if isinstance(ref, dict) else None
                    if d is None or ref.get("state") not in d["states"]:
                        p["type"], p["ref"] = "constraint", None
                        c = t["note"].get("comment", "")
                        t["note"]["comment"] = (c + "；" if c else "") + \
                            "state_ref 无法解析，降级 constraint（4.2.1）"
                        # 锚点笔误显式告警（warning 不断中断）：非法端点说明+修法。
                        # 契约句（glm5pr 1.5 (b)）落地后拆行创建转换的 state_ref
                        # 必须指向父实体实际持有该状态的维度；此处降级即断伴随证据。
                        if isinstance(ref, dict):
                            ent, dim, st = ref.get("entity"), \
                                ref.get("dimension"), ref.get("state")
                            if d is None:
                                owned = sorted({dd for (ee, dd) in self.dims
                                                if ee == ent})
                                why = f"端点非法: {ent}.{dim}（{ent} 已建模维度={owned}）"
                            else:
                                why = (f"状态非法: {ent}.{dim} 无状态 {st!r}"
                                       f"（合法={d['states']}）")
                            r.warn("C03",
                                   f"{t['id']} 前置[{p['text'][:24]}…] {why}；"
                                   f"已降级 constraint 自动修复。修法：ref 指向实际"
                                   f"持有该状态的实体维度（如项目状态在 E-XM 而非 "
                                   f"E-PJ）", t["id"])
                        else:
                            r.warn("C03",
                                   f"{t['id']} 前置[{p['text'][:24]}…] state_ref 的 "
                                   f"ref 缺失/非对象，已降级 constraint 自动修复。"
                                   f"修法：补 ref 指向实际持有该状态的实体维度",
                                   t["id"])
                elif p.get("ref") is not None:
                    p["ref"] = None
                    r.fix(f"C03: {t['id']} {ptype} 的 ref 已置空")

    # 4. 镜像完整性（缺失则补）
    def c04_mirror_integrity(self):
        r = self.report
        # 覆盖判定按消费者侧去重：target_transition 记录「哪个转换持有跨实体
        # 前置条件」（手动 XC 与 C04 补全同语义）；source_transition 统一为
        # 生产者转换。旧版按 source_transition 去重会把手动 XC 的生产者 id
        # 与消费者 t["id"] 比较，误判每条手动 XC 未覆盖而重复补镜像。
        covered = {x["target_transition"] for x in self.m.cross_entity
                   if x.get("target_transition")}
        # 多消费者天然支持：同一 (source_entity, source_state, target_entity) 的
        # 消费者共享一个镜像 XC（如 struct x03 覆盖 t07-t10——它们都持有「评审
        # 计划状态=结束」这一跨实体前置状态）。XC 无 source_dimension 字段，故取
        # 三元组作最细粒度；golden 反向数据（source=消费者）不命中此集，走上面
        # 的 target_transition 去重。
        covered_refs = {(x["source_entity"], x["source_state"], x["target_entity"])
                        for x in self.m.cross_entity}
        for rel in self.m.transition_relations:
            covered.update(rel["evidence_transitions"])
        seq = len(self.m.cross_entity)
        for t in self.m.transitions:
            for p in t["preconditions"]:
                if p["type"] == "state_ref" and p.get("ref") \
                        and p["ref"]["entity"] != t["entity"] and t["id"] not in covered \
                        and (p["ref"]["entity"], p["ref"]["state"], t["entity"]) \
                            not in covered_refs:
                    seq += 1
                    xid = f"XC-{seq:03d}"
                    # 反查生产者：source_entity 上到达 source_state 的转换
                    # （与 P2 find_to_by_state 同语义，first-match）。
                    _cands = [tp for tp in self.m.transitions
                              if tp["entity"] == p["ref"]["entity"]
                              and tp["dimension"] == p["ref"]["dimension"]
                              and tp["to"] == p["ref"]["state"]]
                    # 自环（from==to，如到期提醒）不建立状态，有真生产者时避开
                    _real = [tp for tp in _cands if tp["from"] != tp["to"]]
                    producer = ((_real or _cands) or [None])[0]
                    producer = producer["id"] if producer else None
                    # target_condition 填消费者转换的状态语境：正常转换填 from
                    # （前置态读法，语料惯例）；出生转换 from=None，填出生值 to
                    # ——盲填 from 曾产出 "状态=None"（XC-020/021/022、XC-005），
                    # S1 渲染泄漏 "目标：状态=None"，P2 共享派生
                    # parse_target_condition 把 "状态=Y" 当 to_state，
                    # is_aggregate_target("None") 直接跳过派生。与手动 XC-001
                    # （出生转换条件=出生值）惯例一致。
                    cond_state = t["from"] if t["from"] is not None else t["to"]
                    self.m.cross_entity.append({
                        "id": xid, "source_entity": p["ref"]["entity"],
                        "source_transition": producer or t["id"],
                        "source_state": p["ref"]["state"],
                        "target_entity": t["entity"],
                        "target_transition": t["id"],
                        "target_dimension": t["dimension"],
                        "target_condition": f"状态={cond_state}",
                        "desc": f"precondition'{p['text']}'",
                        "xc_source": "镜像",
                        "source_ref": t["source_ref"]})   # 输入契约：继承宿主
                    covered.add(t["id"])
                    r.fix(f"C04: 补镜像 {xid}（源自 {t['id']} 的跨实体前置条件）")

    # 4b. 镜像字段角色换位（self-mirror 修复）
    def c04b_mirror_role_swap(self):
        """镜像 XC 字段角色倒置修复：source_transition == target_transition
        （self-mirror）。合法镜像的 source 侧是使能者（生产者转换+其状态），
        target 侧是消费者（持有跨实体前置条件的转换+其状态语境）；转换不能
        消费自身前置。LLM 抽取可能把两侧填反（如载体归档任务 XC-001：两侧都
        指向 T-019，使能者信息（载体/已登记）落在 target_* 字段，cond=已登记
        是使能者状态）——J19 因两侧自洽（同一转换既当生产者又当消费者）而
        漏检。修复：字段换位 + 按 C04 惯例重导 target_condition，全部取值
        来自既有记录与转换，不发明信息。"""
        r = self.report
        for x in self.m.cross_entity:
            st, tt = x.get("source_transition"), x.get("target_transition")
            if x.get("xc_source") != "镜像" or not st or st != tt:
                continue
            # 倒置形态：使能者信息在 target_* 字段，消费者即 source_transition
            enabler_entity = x.get("target_entity")
            m = re.match(r"状态\s*=\s*(.+)", x.get("target_condition", "") or "")
            enabler_state = m.group(1).strip() if m else None
            consumer_tid = st
            ct = self.trans.get(consumer_tid)
            if not enabler_entity or not enabler_state or ct is None:
                r.warn("C04b", self._hint(
                    x["id"], "self-mirror 镜像记录无法机械换位"
                    f"（target_entity={x.get('target_entity')!r}, "
                    f"target_condition={x.get('target_condition')!r}）",
                    "人工改写为合法镜像：source=使能者(生产者+状态)，"
                    "target=消费者转换+状态语境"), x["id"])
                continue
            _cands = [tp for tp in self.m.transitions
                      if tp["entity"] == enabler_entity
                      and tp["to"] == enabler_state]
            # 自环（from==to，如到期提醒）不建立状态，有真生产者时避开
            _real = [tp for tp in _cands if tp["from"] != tp["to"]]
            _pick = (_real or _cands or [None])[0]
            producer = _pick["id"] if _pick else None
            cond_state = ct["from"] if ct["from"] is not None else ct["to"]
            x.update({
                "source_entity": enabler_entity,
                "source_transition": producer or consumer_tid,
                "source_state": enabler_state,
                "target_entity": ct["entity"],
                "target_transition": consumer_tid,
                "target_dimension": ct["dimension"],
                "target_condition": f"状态={cond_state}"})
            r.fix(f"C04b: {x['id']} self-mirror 字段角色换位重建"
                  f"（source={enabler_entity}/{enabler_state}←{producer}，"
                  f"target={consumer_tid} cond=状态={cond_state}）")

    # 5. 分支穿透
    def c05_branch_penetration(self):
        """分支穿透三层覆盖。transitions 层豁免纯计算/展示/筛选型维度
        （prompt：仅影响计算/展示的分支维度转换层无 branch 转换属合法，
        impact_scope 注明即可）；BR 层必填（INV-7 由 C20 硬校验）。
        cross_entity 层不设检查：分支差异 XC 可缺省（仅存在分支差异约束时写）。"""
        r = self.report
        for d in self.m.branch_dimensions:
            cov = d.get("coverage") or {}
            impact = d.get("impact_scope") or ""
            pure = any(w in impact for w in PURE_BRANCH_WORDS)
            if not cov.get("transitions") and not pure:
                r.warn("C05", self._hint(
                    f"分支维度[{d['dimension']}]", "在 transitions 层无体现",
                    "有 branch 转换则补 traits=['branch']；若属纯计算/展示/筛选型，"
                    "在 impact_scope 注明 '纯计算/纯展示/纯筛选' 等字样",
                    f"impact_scope='…；纯筛选型，不影响任何状态流转'"))
            if not cov.get("business_rules"):
                r.warn("C05", self._hint(
                    f"分支维度[{d['dimension']}]", "在 business_rules 层无体现",
                    "建/改一条 BR，在 note.branch_dimension 填维度名",
                    f"m.add_br(..., note={{\"branch_dimension\": \"{d['dimension']}\"}})"))
        # cross_entity 层：分支差异 XC 可缺省，不设检查

    # 6. structural 一致性
    def c06_structural_consistency(self):
        r = self.report
        for rel in self.m.structural_relations:
            tag = f"{rel['from']}→{rel['to']}"
            if rel["cardinality"] == "N:1":
                r.error("C06", self._hint(
                    tag, "cardinality 为 N:1（方向必须父→子）",
                    "调换 frm/to，或改为 1:N / M:N"))
            expect = OWNERSHIP_BY_RELATION.get(rel["relation_type"])
            if expect and rel["ownership_dimension"] != expect:
                r.error("C06", self._hint(
                    tag, f"违反联动约束：{rel['relation_type']} 应配 {expect}",
                    "修正 relation_type 或 ownership_dimension 使成套",
                    "合法配对仅 composition↔business_ownership、"
                    "reference↔configuration_source"))
            if rel["ownership_dimension"] == "management_dimension" \
                    and "复核" not in rel["note"].get("comment", ""):
                r.warn("C06", f"{tag} 为 management_dimension 但缺复核结论")

    # 7. transition_relations 一致性（铁律8 去重仅升级）
    def c07_causal_consistency(self):
        r = self.report
        seen = {}
        for rel in list(self.m.transition_relations):
            key = (rel["from"], rel["to"])
            if not rel.get("trigger"):
                r.error("C07", self._hint(
                    f"因果 {key[0]}→{key[1]}", "缺 trigger",
                    "补充触发描述（原文句式）"))
            if rel["trigger_source"] not in TRIGGER_SOURCES:
                r.error("C07", self._hint(
                    f"因果 {key[0]}→{key[1]}", f"trigger_source={rel['trigger_source']!r} 非法",
                    "改为 TRIGGER_SOURCES 之一", f"合法值: {TRIGGER_SOURCES}"))
            ev = rel["evidence_transitions"]
            # bidi_coupling 同 desc/business_rule: 双向同步可无单一转换证据
            # (如 E-EXP↔E-USER 操作级同步,实体无状态机),note.comment 注明
            # 证据位置即可(4.5);否则按证据必填处理。
            if rel["trigger_source"] in ("desc", "business_rule", "bidi_coupling"):
                if not ev and not rel["note"].get("comment"):
                    r.warn("C07", f"{key[0]}→{key[1]} 证据为空且未注明证据位置（4.5）")
            elif not ev:
                r.error("C07", self._hint(
                    f"因果 {key[0]}→{key[1]}", "evidence_transitions 必填（4.5）",
                    "填驱动方转换的局部标签/正式号"))
            if rel["trigger_source"] == "bidi_coupling" and not any(
                    s["from"] == rel["to"] and s["to"] == rel["from"]
                    for s in self.m.structural_relations):
                r.error("C07", self._hint(
                    f"因果 {key[0]}→{key[1]}", "bidi_coupling 缺反向结构关系",
                    "补一条反向 structural 关系",
                    f"add_structural(frm='{key[1]}', to='{key[0]}', …)"))
            if key in seen:                                    # 铁律8：去重，仅升级
                old = seen[key]
                if TRIGGER_PRIORITY[rel["trigger_source"]] < \
                        TRIGGER_PRIORITY[old["trigger_source"]]:
                    old["trigger_source"] = rel["trigger_source"]
                    old["trigger"] = rel["trigger"]
                old["evidence_transitions"] = sorted(
                    set(old["evidence_transitions"]) | set(ev))
                self.m.transition_relations.remove(rel)
                r.fix(f"C07 铁律8: 去重 {key[0]} 至 {key[1]}，"
                      f"保留 trigger_source={old['trigger_source']}")
            else:
                seen[key] = rel

    # 8. composition 同步性（违反则降级 reference）
    def c08_composition_sync(self):
        for rel in self.m.structural_relations:
            if rel["relation_type"] == "composition" \
                    and rel["ownership_dimension"] == "business_ownership":
                a, b = rel["from"], rel["to"]
                creates = [t for t in self.m.transitions
                           if t["entity"] == b and t["from"] is None]
                if not creates:
                    continue
                # A-ref 存在性门：任一创建转换门控于 A → 组合证据成立（伴随/归属），
                # 第三方前置一律视为业务门禁（如 E-LAB.启用），不降级。与 C17 的
                # driven_by_a 同判据但各自独立实现——C08 只需裸存在性，不继承 C17
                # 的 (b) 同源探针语义（探针专判伴随创建，混入会把归属判成 (b)）。
                gated_by_a = any(
                    p["type"] == "state_ref" and p.get("ref")
                    and p["ref"]["entity"] == a
                    for t in creates for p in t["preconditions"])
                if gated_by_a:
                    continue
                ext = [p for t in creates for p in t["preconditions"]
                       if p["type"] == "state_ref" and p.get("ref")
                       and p["ref"]["entity"] not in (a, b)]
                if ext:
                    rel["relation_type"] = "reference"
                    rel["ownership_dimension"] = "configuration_source"
                    note = rel.get("note")
                    if not isinstance(note, dict):
                        note, rel["note"] = {}, note or {}
                    c = note.get("comment", "")
                    note["comment"] = (c + "；" if c else "") + \
                        "C08 降级 reference（B 创建未门控于 A，依赖第三方后期状态）"
                    self.report.fix(f"C08: {a} 至 {b} 降级 reference（B 创建依赖 "
                                    f"{ext[0]['ref']['entity']} 的后期状态）")

    # 9. 跨模块对账
    def c09_cross_module(self):
        r = self.report
        for coll in (self.m.transitions, self.m.invalid_transitions,
                     self.m.cross_entity, self.m.business_rules):
            ids = [x["id"] for x in coll]
            for i in sorted({i for i in ids if ids.count(i) > 1}):
                r.error("C09", f"编号重复: {i}")
        # 按起讫边分组，组内 action 不一致时做区分性检查
        by_edge = {}
        for t in self.m.transitions:
            key = (t["entity"], t["dimension"], t["from"], t["to"])
            by_edge.setdefault(key, []).append(t)
        for key, ts in by_edge.items():
            actions = {t["action"] for t in ts}
            if len(actions) <= 1:
                continue
            if not self._variants_distinguishable(ts):
                r.warn("C09",
                       f"同起讫转换动作不一致：{' / '.join(sorted(actions))}",
                       ts[0]["id"])

    @staticmethod
    def _extract_refs(t):
        """提取 precondition 中 state_ref 的 (entity, dimension, state) 三元组集合。"""
        return {(p["ref"]["entity"], p["ref"]["dimension"], p["ref"]["state"])
                for p in t["preconditions"]
                if p["type"] == "state_ref" and isinstance(p.get("ref"), dict)}

    def _variants_distinguishable(self, ts):
        """同起讫多动作转换是否可被 role 或 state_ref 区分为独立路径。"""
        def _roles(t):
            r = t["role"]
            return set(r) if isinstance(r, (list, tuple)) else {r}
        for i, a in enumerate(ts):
            for b in ts[i + 1:]:
                if a["action"] == b["action"]:
                    continue
                if _roles(a) != _roles(b):
                    continue              # role 集合不同 → 可区分，跳过
                if self._extract_refs(a) != self._extract_refs(b):
                    continue              # state_ref 不同 → 可区分，跳过
                return False              # role 和 state_ref 都相同 → 不可区分
        return True

    # 10. 字符安全（铁律4，等效 json.loads 验证）
    def c10_char_safety(self):
        r = self.report
        try:
            json.loads(json.dumps(self.out, ensure_ascii=False))
        except (TypeError, ValueError) as e:
            r.error("C10", f"JSON 序列化往返失败: {e}")
            return
        hits = find_forbidden(self.out)
        if hits:
            r.error("C10", f"残留箭头/弯引号 {len(hits)} 处，如 {hits[0][0]!r}"
                           f"（{hits[0][1]}…）")
        hits = find_unescaped(self.out)
        if hits:
            r.error("C10", f"残留未转义 <>& {len(hits)} 处，如 {hits[0][0]!r}"
                           f"（{hits[0][1]}…）")

    # 11. 空值规范（source_ref 豁免铁律9，必须非空）
    def c11_null_spec(self):
        r = self.report

        def need(obj, ref):
            if not obj.get("source_ref"):
                r.error("C11", self._hint(
                    ref, "source_ref 必须非空",
                    "补充原文定位引用",
                    "格式: 章节号（子项号），如 20.4.1.2（1）；20.5.1.3"))

        for e in self.m.entities:
            for o in e["operations"]:
                need(o, f"{e['id']}.{o['name']}")
        for coll in (self.m.transitions, self.m.cross_entity,
                     self.m.invalid_transitions, self.m.business_rules):
            for x in coll:
                need(x, x["id"])

    # 12. operations 完整性（铁律13 + 4.4⑤）
    def c12_operations(self):
        r = self.report
        nonstate = {"session", "ui", "file", "query", "config"}
        # 流程表行动作全集：出现在流程表行的操作有行位证据（该行的状态列
        # 即其环节）；不在任何行的 §20.x 功能调整操作必须显式声明环节锚。
        _ft_acts = {a for ft in (getattr(self.m, "flow_tables", None) or [])
                    for row in (ft.get("rows") or [])
                    for a in (row.get("actions") or [])}
        for e in self.m.entities:
            seen, actions = set(), {t["action"] for t in self.m.transitions
                                    if t["entity"] == e["id"]}
            for o in e["operations"]:
                ref = f"{e['id']}.{o['name']}"
                if o["category"] not in OP_CATEGORIES:
                    r.error("C12", self._hint(
                        ref, f"category 非法: {o['category']!r}",
                        "改为 OP_CATEGORIES 之一", f"合法值: {OP_CATEGORIES}"))
                if not o.get("expected_results") and \
                        "expected_results 置空" not in \
                        (((o.get("note") or {}).get("comment")) or ""):
                    # 2026-12-17 第一性原理裁决：纯翻状态操作 ER 清空合法（翻状态
                    # 断言由关联转换元组承载），仅无标记的意外空置报错
                    r.error("C12", self._hint(
                        ref, "expected_results 至少 1 条",
                        "补充可观察结果（含提示语）；原文未述以操作名短语补 + inferred"))
                if o["name"] in seen:
                    r.error("C12", f"同实体同名操作重复", ref)
                seen.add(o["name"])
                if o["category"] in nonstate and o["name"] in actions:
                    r.warn("C12", "无状态操作疑似误入 transitions（铁律13）", ref)
                # 环节锚检查（2026-12-17）：无状态落点操作缺省锚宿主实体创建态
                # （P0）——「对其他实体记录的后续环节操作」（机构代码导入/
                # 批量处理类）会静默错位到项目初期。stage_hint 与流程表行
                # 证据二者必居其一，把缺省锚从静默默认变成显式声明；查询类
                # 仅需对象存在，创建态缺省恒成立，豁免；A9 处置②（note 载明
                # 「确属创建期」的表单区操作，如另存常用）显式豁免。
                if (o["category"] in nonstate and o["category"] != "query"
                        and not o.get("stage_hint") and o["name"] not in _ft_acts
                        and "确属创建期" not in (o["note"].get("comment") or "")):
                    r.warn("C12", self._hint(
                        ref, "无状态落点操作未声明环节锚（stage_hint）且无流程表行证据",
                        "缺省锚宿主实体创建态（P0），对记录的后续环节操作会错位",
                        "补 stage_hint={anchor_state:…}（锚对象实体的状态）"
                        "或在 note 注明确属创建期"))
                if o["category"] == "crud":
                    # 4.4⑤ 回填两种合法形态: ①局部标签引用(如 "对应转换 t01;tp01",
                    # 铁律14 编号一律局部标签, 或框架改写后的 T-xxx); ②显式注明
                    # "无对应转换"及理由。二者皆满足即视为已回填。
                    comment = o["note"].get("comment", "")
                    _has_trans_ref = bool(re.search(
                        r"(?<![A-Za-z])(?:T-\d+|[tpou][a-z]*\d+)(?![A-Za-z])",
                         comment))
                    _has_explicit_none = "无对应转换" in comment
                    if not _has_trans_ref and not _has_explicit_none:
                        # 定位提示：候选转换 = 同实体上动作同名 / expected_result
                        # 与前提文本或结果一致的转换（正式号；P2 侧对应其 TO）。
                        # 纯数据驱动、无领域词。空 → 属性操作，提示"无对应转换"。
                        er0 = (o.get("expected_results") or [""])[0]
                        hits = [t for t in self.m.transitions
                                if t["entity"] == e["id"]
                                and (o["name"] == t.get("action")
                                     or (er0 and (er0 in [p.get("text") or ""
                                                          for p in t.get("preconditions") or []]
                                                  or er0 in (t.get("expected_results") or []))))]
                        if len(hits) == 1:
                            c = o["note"].get("comment") or ""
                            o["note"]["comment"] = f"{c}；对应转换 {hits[0]['id']}".lstrip("；")
                            r.fix(f"C12: 自动回填 {ref} → {hits[0]['id']}")
                        elif not hits:
                            c = o["note"].get("comment") or ""
                            o["note"]["comment"] = f"{c}；无对应转换（属性操作）".lstrip("；")
                            r.fix(f"C12: 未命中候选，自动标注 {ref} 为属性操作")
                        else:
                            ids = "、".join(t["id"] for t in hits[:4])
                            r.warn("C12", self._hint(
                                ref, f"crud 操作命中多条候选转换 [{ids}]",
                                "合并入口类，人工在 comment 指定对应转换",
                                f"note=N(..., comment=\"对应转换 {'；'.join(t['id'] for t in hits[:4])}\")"))

    # 13. direction 完整性
    def c13_direction(self):
        r = self.report
        for t in self.m.transitions:
            d = t.get("direction")
            if d not in DIRECTIONS:
                r.error("C13", self._hint(
                    t["id"], f"direction 缺失或非法: {d!r}",
                    "改为 DIRECTIONS 之一", f"合法值: {DIRECTIONS}"), t["id"])
                continue
            if t["from"] is None and d != "forward":
                t["direction"] = "forward"
                r.fix(f"C13: {t['id']} 创建转换 direction 已强制为 forward")
            if d == "resume" and t["from"] not in self.lateral_states:
                r.error("C13", self._hint(
                    t["id"], f"resume 的 from[{t['from']}]非侧挂状态",
                    "from 须为被 lateral 转换标记的状态",
                    f"当前侧挂状态: {sorted(self.lateral_states)}"), t["id"])
            if d == "backward":
                dim = self.dims.get((t["entity"], t["dimension"]))
                if dim and t["from"] in dim["states"] and t["to"] in dim["states"]:
                    comment = t["note"].get("comment", "")
                    semantic_override = any(
                        w in comment for w in ("环状机", "语义优先", "语义backward",
                                   "语义 backward", "语义优先backward"))
                    if dim["states"].index(t["to"]) >= dim["states"].index(t["from"]) \
                        and not semantic_override:
                        r.warn("C13", "backward 但 to 索引不小于 from，"
                          "且未注明环状机/语义优先", t["id"])

        resumes = {t["from"] for t in self.m.transitions if t["direction"] == "resume"}
        for s, src_id in self.lateral_states.items():
            if s in resumes:
                continue
            has_out = any(t["from"] == s for t in self.m.transitions)
            if has_out:
                r.warn("C13", f"侧挂状态[{s}]无 resume 返回边"
                      f"（由 {src_id} 标记为 lateral）", src_id)
            # 无出边的终态侧挂（如已撤销）无需 resume：无返回路径属设计语义，豁免

    def c14_expected_direction(self):
        """expected_results 中"由X变为Y"与 from/to 对账（抓 T-003 类笔误）。"""
        pat = re.compile(r"由(.{1,12}?)变为(.{1,12}?)(?=[（(，。；;]|$)")
        for t in self.m.transitions:
            for e in t["expected_results"]:
                hit = pat.search(e)
                if not hit:
                    continue
                if t["from"] and hit.group(1) != t["from"]:
                    self.report.warn("C14", f"结果文本起态[{hit.group(1)}]≠"
                                            f"from[{t['from']}]", t["id"])
                if t["to"] and not hit.group(2).startswith(t["to"]):
                    self.report.warn("C14", f"结果文本讫态[{hit.group(2)}]≠"
                                            f"to[{t['to']}]", t["id"])

    # 17. structural (c)/(d) 判定一致性复核（4.4 框架兜底窄版）
    def c17_structural_cd_review(self):
        """composition+business_ownership 的 B 若满足独立创建且非被持有
        → warning 疑似应判 (d) reference。仅单向：B 属 (b)（创建依赖 A）或 (c)
        （被 A 持有）时豁免。(c) 的"A 为业务归属容器"语义无法直接机械判定，
        用两个代理信号：① B 自身为某 composition 的 frm（有 dependent）；
        ② A 的删除约束涉及 B（A 不可在有 B 时删除，如"机构下无项目才可删除"），
        ② 比 ① 更贴近归属本质，覆盖"叶子实体被容器持有"场景。B 的 core/managed
        类型不参与豁免——容器信号本身即可判定（如 E-YH 为 managed 但被 E-JG
        持有且自身也是 E-XTRG 的 frm）。反向（reference 但 B 实为 (c)）同依赖
        "A 为业务归属容器"语义，机械不可判，不做。C08 已处理创建依赖第三方后期
        状态的另一条降级路径，本检查补充"独立创建"分支。"""
        r = self.report
        # B 是否有独立创建流程：存在 from=None 且其 precondition 不 state_ref 指向 A
        # （指向 A 说明 B 是 A 的产物，属 (b) composition，豁免）。
        creates = {}
        for t in self.m.transitions:
            if t["from"] is None:
                creates.setdefault(t["entity"], []).append(t)
        # B 是否有 dependent：B 是否作为某 composition 的 frm（被其他实体挂靠）
        comp_frms = {rel["from"] for rel in self.m.structural_relations
                     if rel["relation_type"] == "composition"}
        for rel in self.m.structural_relations:
            if not (rel["relation_type"] == "composition"
                    and rel["ownership_dimension"] == "business_ownership"):
                continue
            a, b = rel["from"], rel["to"]
            creates_b = creates.get(b) or []
            if not creates_b:
                continue                                  # 无独立创建 → (b) 豁免
            driven_by_a = any(
                p["type"] == "state_ref" and p.get("ref")
                and p["ref"]["entity"] == a
                for t in creates_b for p in t["preconditions"])
            if driven_by_a:
                continue                                  # 创建依赖 A → (b) 豁免
            if self._c17_bonded_by_shared_event(a, creates_b):
                continue            # 探针：B 创建与 A 同源事件（拆行）→ (b) 豁免
            be = self.entities.get(b)
            b_type = be["type"] if be else None
            if b in comp_frms or self._a_is_container(a, b):
                continue                                  # 满足 (c) → 豁免
            r.warn("C17",
                   f"结构关系 {a}→{b} 为 composition+business_ownership，"
                   f"但 B 有独立创建流程[{', '.join(t['id'] for t in creates_b)}]"
                   f"且不满足 (c)（type={b_type}，有 dependent={b in comp_frms}，"
                   f"comp_frms={sorted(comp_frms)}），疑似应判 (d) reference"
                   f"+configuration_source（Step 2）",
                   rel.get("desc", f"{a}→{b}"))

    def _c17_bonded_by_shared_event(self, a, creates_b):
        """收紧探针（契约句的框架侧兜底）：B 的创建转换（frm=None）与父实体 A 的
        某转换共享 同 action＋同 source_ref 段（同源事件＝拆行），判伴随创建 (b)。

        门＝driven_by_a 失败即启用（强信号缺位），不限空前置——wrong-anchor 的
        state_ref 经 C03 降级为 constraint 后前置非空，空前置门会漏，故此门按
        driven_by_a 失败判定。warn 级静默：只消 C17 误报，不吞 error。
        自灭代码：契约句落地后拆行创建转换携带指向 A 的 state_ref，driven_by_a
        先命中，本探针自然无对象（退场机制＝数据符合契约）。"""
        a_pairs = {(t["action"], t.get("source_ref"))
                   for t in self.m.transitions if t["entity"] == a}
        if not a_pairs:
            return False
        return any((t["action"], t.get("source_ref")) in a_pairs
                   for t in creates_b)

    def _a_is_container(self, a, b):
        """A 是否为 B 的业务归属容器（C17 (c) 豁免代理②）：A 的删除约束涉及 B。
        首选结构判定——删除类 BR 的 entities_involved 同时含 A 与 B（如 b46
        "机构下无项目、无用户才可删除" 列 E-JG/E-XM/E-YH），无需文本匹配；
        兜底——A 的删除类 crud op 的 expected_results 文本含 B 的实体名
        （覆盖删除 op 尚无配对 BR 的场景）。数据驱动，无硬编码实体名。"""
        # ① 删除类 BR：entities_involved 结构判定
        for br in self.m.business_rules:
            inv = br.get("entities_involved", [])
            if a in inv and b in inv and "删除" in br.get("desc", ""):
                return True
        # ② 删除类 crud op：expected_results 文本兜底
        b_name = (self.entities.get(b) or {}).get("name", "")
        if not b_name:
            return False
        a_entity = self.entities.get(a)
        if a_entity:
            for op in a_entity.get("operations", []):
                if "删除" not in op.get("name", ""):
                    continue
                if any(b_name in text for text in op.get("expected_results", [])):
                    return True
        return False

    def c16_state_whitelist(self):
        """状态值/顺序与原文枚举对账（铁律2 的机器版，替代一切'禁止改名'补丁）。
        三级判定：不在任何枚举但出现在原文其他位置 → warning（合理推断）；
        经 inferred 显式声明的推断态 → warning（如 E-SCORE 隐式初态'未打分'）；
        全文查无此值且未声明 → error（改写漂移，如'正常'之于'未锁定'）。"""
        if not getattr(self.m, "evidence", None):
            return
        from .evidence import best_enum_match
        for e in self.m.entities:
            for d in e["state_dimensions"]:
                span, covered = best_enum_match(d["states"], self.m.evidence)
                missing = [s for s in d["states"] if s not in covered]
                declared = set(d.get("inferred", []) or [])
                for s in missing:
                    if s in declared:
                        self.report.warn(
                            "C16", f"{e['id']}.{d['dimension_name']} 状态[{s}]"
                                   f"原文无逐字状态名，但已在 inferred 声明"
                                   f"为合理推断", e["id"])
                    elif s in (self.m.doc_text or ""):
                        self.report.warn(
                            "C16", f"{e['id']}.{d['dimension_name']} 状态[{s}]"
                                   f"不在原文枚举行中（全文其他位置出现，"
                                   f"请确认是推断值）", e["id"])
                    else:
                        self.report.error(
                            "C16", self._hint(
                                f"{e['id']}.{d['dimension_name']} 状态[{s}]",
                                "在原文全文中不存在",
                                "状态值必须逐字取自原文；确需保留则在 inferred 声明",
                                "inferred=[...] + note.comment 写依据"), e["id"])
                if span and not missing:
                    ordered = [v for v in span.values if v in set(d["states"])]
                    if d["states"] != ordered:
                        self.report.warn(
                            "C16", f"{e['id']}.{d['dimension_name']} states 顺序"
                                   f"与原文枚举不一致：{d['states']} ≠ {ordered}",
                            e["id"])

    # ============ C18-C23：glm5pr §6 全局不变量机器化 ============
    # 吸收自 validate_srs.py（C11/C8/C6/C2/C1/C7）。豁免集只含 RESERVED_ROLES，
    # 不追加项目角色名（项目角色一律进 add_role 声明）；标签形态与 XC 前缀取自
    # constants 单一事实源，不内联硬编码。
    # 正式号（编号移交后形态）：T-065 / XC-010 / BR-023 / IT-002
    _FORMAL_LABEL = re.compile(r"\b(?:T|XC|BR|IT)-\d{3}[a-z]?\b")

    @staticmethod
    def _flatten(obj):
        """递归展平 note/comment 为文本，用于局部标签扫描。"""
        if obj is None:
            return ""
        if isinstance(obj, str):
            return obj
        if isinstance(obj, dict):
            return " ".join(Validator._flatten(v) for v in obj.values())
        if isinstance(obj, list):
            return " ".join(Validator._flatten(v) for v in obj)
        return str(obj)

    @staticmethod
    def _is_cjk(ch):
        """汉字判断：CJK 统一表意文字 U+4E00–U+9FFF。

        \\b 对汉字无效，词界须显式界定。上下界用转义字面量书写而非实际汉字：
        U+9FFF 是 CJK 统一表意文字区最后一个码位，字形极罕见，多数
        字体/GBK 控制台渲染为方块，源码中易被误读为乱码，故写成
        \\u4e00/\\u9fff（ASCII 转义，任何字体恒可读）。"""
        return "\u4e00" <= ch <= "\u9fff"

    @staticmethod
    def _value_hit(text, value):
        """分支值在文本中的命中强度：2=独立词、1=复合词内子串、0=未命中。

        CJK 无词界（\b 对汉字失效），「退回」会子串命中「退回修改」「审核退回」。
        独立词以两侧非汉字界定（标点/空格/引号/行界）；只有子串命中返回 1，
        供候选排序降权，不参与接受/拒绝判定。"""
        if not value:
            return 0
        found = False
        i = 0
        while True:
            j = text.find(value, i)
            if j < 0:
                break
            found = True
            before = text[j - 1] if j > 0 else " "
            after = text[j + len(value)] if j + len(value) < len(text) else " "
            if not Validator._is_cjk(before) and not Validator._is_cjk(after):
                return 2
            i = j + 1
        return 1 if found else 0

    def c18_inv_operations_role(self):
        """INV-6/R-OPROLE：每条 operation 的 note 必须含 role（单角色字符串或
        多角色列表），且逐一命中已声明角色或保留角色。缺失 → entity_obligations
        actor 为空，静默退化。角色引用按 add_role 的 id 或 name 双键解析
        （与 C01 同源：转换侧 C01 已双键，operation 侧对齐）。"""
        declared = ({r["id"] for r in self.m.roles}
                    | {r["name"] for r in self.m.roles}
                    | set(RESERVED_ROLES))
        role_names = sorted({r["name"] for r in self.m.roles})
        for e in self.m.entities:
            for o in e["operations"]:
                ref = f"{e['id']}.{o['name']}"
                note = o.get("note")
                if not isinstance(note, dict) or "role" not in note:
                    self.report.error(
                        "C18", self._hint(
                            ref, "operation 缺 note.role",
                            "在 op 的 note 加 role 字段（取 add_role 的 name 或 system）",
                            f"note=N(role=\"项目管理员\") 或 note=N(role=[\"a\",\"b\"])；"
                            f"已登记角色: {role_names}"))
                    continue
                roles = note["role"]
                for r in ([roles] if isinstance(roles, str) else roles):
                    if r not in declared:
                        self.report.error(
                            "C18", self._hint(
                                ref, f"note.role 引用未声明角色 {r!r}",
                                "改为已登记角色（add_role 的 id 或 name）或 system",
                                f"已登记角色: {role_names}"))

    def c20_inv_branch_br_coverage(self):
        """INV-7：每个分支维度须在 ≥1 条 BR 的 note.branch_dimension 出现。

        报错时按文本钩子（独立值词 > 维度名 > 复合词内子串 > 仅实体重叠）列出
        候选载体，防"随便挑一条 BR 挂上"的挂错；无候选时判别两态——维度值
        全为该维度标注转换的落点态（如 样品归还方式 已还样/无需还样 = T-021/
        T-022 的 to）→ 状态落点维度（glm5pr:110「状态落点值不作分支值，落点
        差异经转换分立承载」），应撤销声明而非补 BR；否则 → 该维度可能本不应
        为分支维度。实体重叠只是弱候选：分支是流程级决策点，后果可合法传导到
        下游实体（pt_srsv6 b24 项目类型→E-TASK 即证），不能作为强信号。
        复合词子串（如「退回修改」含「退回」）可能只是值词碰撞，弱于维度名。"""
        br_dims = {d for b in self.m.business_rules
                   for d in (b.get("branch_dimensions") or [])}
        for d in self.m.branch_dimensions:
            if d["dimension"] in br_dims:
                continue
            name = d["dimension"]
            vals = [x["value"] for x in d["branches"] if x.get("value")]
            landing = {t["to"] for t in self.m.transitions
                       if isinstance(t.get("note"), dict)
                       and name in re.split(r"[;；]",
                                            t["note"].get("branch_dimension", ""))}
            is_landing = (bool(vals) and bool(landing)
                          and all(v in landing for v in vals))
            cands = []
            for b in self.m.business_rules:
                text = (b.get("desc") or "") + " " + self._flatten(b.get("note"))
                hit = max((self._value_hit(text, v) for v in vals), default=0)
                if hit >= 2:
                    cands.append((3, b["id"]))      # 独立词命中
                elif name in text:
                    cands.append((2, b["id"]))
                elif hit == 1:
                    cands.append((1, b["id"]))      # 复合词内子串（如「退回修改」含「退回」）
                elif d["entity"] in b.get("entities_involved", []):
                    cands.append((0, b["id"]))
            cands.sort(key=lambda x: -x[0])
            top = ", ".join(
                f"{bid}" + ("[值]" if s == 3 else "[名]" if s == 2
                            else "[词]" if s == 1 else "[实体]")
                for s, bid in cands[:6])
            if top:
                fix = "建/改一条 BR 并在 note 挂 branch_dimension"
                example = (f"候选承载: {top}; "
                           f"m.add_br(..., note={{\"branch_dimension\": \"{name}\"}})")
            elif is_landing:
                fix = (f"撤销 add_branch_dimension 声明（values={vals} 均等于"
                       f"标注转换落点态 {sorted(landing)}，分歧已由转换分立承载，"
                       f"非分支维度）")
                example = "glm5pr:110 状态落点值不作分支值；落点差异经转换分立承载"
            else:
                fix = "建/改一条 BR 并在 note 挂 branch_dimension"
                example = ("无（全库 BR 无该维度名/分支值/实体钩子，"
                           "该维度可能本不应为分支维度）")
            self.report.error(
                "C20", self._hint(
                    f"分支维度[{name}]", "无任何 BR 的 note.branch_dimension 承载",
                    fix, example),
                d["entity"])

    def c21_inv_label_refs(self):
        """INV-4：note/comment 中的标签引用须指向已存在条目。正式号（T-xxx…
        编号移交后形态）直查 valid；残存局部标签 = 未映射/已删除条目的引用
        （_assign_ids 已全域改写，残留即失联），报错。扫描面含 operation
        comment（C12 回填引用所在）。"""
        valid = ({t["id"] for t in self.m.transitions}
                 | {x["id"] for x in self.m.cross_entity}
                 | {b["id"] for b in self.m.business_rules}
                 | {i["id"] for i in self.m.invalid_transitions}
                 | {r["id"] for r in self.m.roles}
                 | set(self.m._events))
        scanned = []
        for t in self.m.transitions:
            scanned.append((t["id"], self._flatten(t.get("note"))))
        for e in self.m.entities:
            for o in e["operations"]:
                scanned.append((f"{e['id']}.{o['name']}",
                                self._flatten(o.get("note"))))
        for x in self.m.cross_entity:
            scanned.append((x["id"], self._flatten(x.get("desc"))))
        for b in self.m.business_rules:
            scanned.append((b["id"], self._flatten(b.get("note"))))
        for i in self.m.invalid_transitions:
            scanned.append((i["id"], self._flatten(i.get("reason"))))
        for rel in self.m.transition_relations + self.m.structural_relations:
            scanned.append((f"rel:{rel['from']}→{rel['to']}",
                            self._flatten(rel.get("note"))))
        for src, text in scanned:
            text = text or ""
            for ref in self._FORMAL_LABEL.findall(text):
                if ref not in valid:
                    self.report.error(
                        "C21", f"{src} 引用不存在的正式号 {ref!r}（INV-4）")
            for ref in LOCAL_LABEL.findall(text):
                if ref not in valid:
                    self.report.error(
                        "C21", f"{src} 引用未映射的局部标签 {ref!r}（INV-4）")

    def c22_inv_role_coverage(self):
        """INV-1：承担转换型职责的角色须在 transitions.role ≥1 次。转换型语义
        用项目自声明的 action_verbs 判定（角色名含动词且 0 次 → 强警告），零内联
        硬编码；note 说明无转换职责可豁免，故不升 error。"""
        verbs = list(self.m.prohibition_config.get("action_verbs") or [])
        used = set()
        for _t in self.m.transitions:
            _r = _t["role"]
            used |= set(_r) if isinstance(_r, (list, tuple)) else {_r}
        for r in self.m.roles:
            if r["name"] in RESERVED_ROLES or r["readonly"]:
                continue
            if r["name"] not in used and r["id"] not in used:   # 双键：引用可用 id 或 name
                if any(v in r["name"] for v in verbs):
                    self.report.warn(
                        "C22", self._hint(
                            f"角色[{r['name']}]", "名含转换动词但 transitions.role 0 次",
                            "若确无转换职责，在相关 note 说明理由"))
                else:
                    self.report.warn(
                        "C22", f"角色[{r['name']}]在 transitions.role 0 次"
                               f"（crud-only 可接受，INV-1）")

    def c23_inv_xc_desc_prefix(self):
        """INV-8/XC：desc 来源分类须显式（xc_source ∈ 四来源）。desc 前缀现由
        assemble 按 xc_source 生成，不再作为来源判定依据。"""
        for x in self.m.cross_entity:
            if x.get("xc_source") not in XC_SOURCES:
                self.report.warn(
                    "C23", self._hint(
                        x["id"], f"XC 缺来源分类 xc_source（应在 {XC_SOURCES} 内）",
                        "显式传 xc_source 之一", f"合法值: {XC_SOURCES}"))

    def c25_inv_mirror_target_transition(self):
        """INV-XC：镜像类 XC 必须持有跨实体前置条件，即 target_transition 非空
        （记录「哪个转换持有该前置条件」，C04 补全与手动镜像同语义）。"""
        for x in self.m.cross_entity:
            if x.get("xc_source") == "镜像" and not x.get("target_transition"):
                self.report.error(
                    "C25", self._hint(
                        x["id"], "镜像 XC 缺 target_transition",
                        "填持有该跨实体前置条件的消费者转换（局部标签/正式号）"),
                    x["id"])

    def c24_inv_br_constrained_entity(self):
        """INV-BR/constrained_entity：BR 的受约束实体须显式、合法且一致。

        运行受 BR 门禁的实体是确定性宿主选择的基础（S1 crud/negative_test 依赖）。
        - 缺失：多实体 BR 未填（单实体已由 add_br 派生，恒有值）
        - 不在 entities_involved：声明了非本 BR 涉及的实体
        - 未建模：引用不存在的实体 ID
        - 单实体错位：与唯一元素不一致（防御 add_br 派生逻辑未来的改动）
        """
        for b in self.m.business_rules:
            bid = b["id"]
            ce = b.get("constrained_entity")
            inv = b.get("entities_involved", [])
            if ce in (None, ""):
                # 提示自带 entities_involved，作者免翻文件定位（BR 正式号↔数据文件局部标签）
                ex = (f"entities_involved={inv}；示例: constrained_entity={inv[0]!r}"
                      if inv else f"entities_involved={inv}")
                self.report.error(
                    "C24", self._hint(
                        f"BR[{bid}]", "缺 constrained_entity",
                        "增删改门禁→填操作对象实体；对称规则→取任一 involved 实体"
                        "并在 note.comment 注明'代表实体'",
                        ex))
            elif ce not in inv:
                self.report.error(
                    "C24", self._hint(
                        f"BR[{bid}]", f"constrained_entity={ce!r} 不在 "
                                      f"entities_involved={inv} 中",
                        "改为 involved 实体之一", f"involved: {inv}"))
            elif ce not in self.entities:
                self.report.error(
                    "C24", self._hint(
                        f"BR[{bid}]", f"constrained_entity={ce!r} 引用未建模实体",
                        "改为已登记实体", f"已登记实体: {sorted(self.entities)}"))
            elif len(inv) == 1 and ce != inv[0]:
                self.report.error(
                    "C24", self._hint(
                        f"BR[{bid}]", f"单实体 BR constrained_entity={ce!r} "
                                      f"≠ 唯一元素 {inv[0]!r}",
                        "与唯一元素保持一致", f"应填: {inv[0]}"))

    def c26_inv_event_entity(self):
        """F15：事件台账主体列映射的实体须已登记。台账是转换推导的唯一输入，
        主体未建模 → 转换 entity 落空、下游不可用。"""
        registered = {e["id"] for e in self.m.entities}
        for eid, ev in self.m._events.items():
            if ev["entity"] not in registered:
                self.report.error(
                    "C26", self._hint(
                        f"事件[{eid}]", f"主体映射实体 {ev['entity']!r} 未建模",
                        "改为已登记实体 id", f"已登记: {sorted(registered)}"),
                    eid)

    def c27_inv_event_coverage(self):
        """F10：台账双向覆盖——每事件被 ≥1 产物（转换/结构·因果关系的 note）消费，
        每转换 note 引用 ≥1 事件 id。inferred 转换（状态机闭环、无台账事件对应，
        note.comment 含「inferred」）豁免反向检查。台账完备性是根本职责，无机械兜底。"""
        event_ids = set(self.m._events)
        if not event_ids:
            return
        consumed: set[str] = set()
        reverse_bad: list[str] = []
        for t in self.m.transitions:
            note = self._flatten(t.get("note")) or ""
            refs = set(LOCAL_LABEL.findall(note)) & event_ids
            consumed |= refs
            if not refs and "inferred" not in note:
                reverse_bad.append(t["id"])
        for rel in self.m.transition_relations + self.m.structural_relations:
            consumed |= set(LOCAL_LABEL.findall(self._flatten(rel.get("note")))) & event_ids
        for eid, ev in self.m._events.items():
            if eid not in consumed:
                self.report.error(
                    "C27", self._hint(
                        f"事件[{eid}]",
                        f"{ev['entity']}.{ev['dimension']} 的 {ev['action']!r} "
                        f"未被任何转换/关系 note 消费",
                        "确认该事件对应的转换已建且 note.comment 引用其 id"))
        for tid in reverse_bad:
            self.report.error(
                "C27", self._hint(
                    f"转换[{tid}]", "note 未引用任何事件 id",
                    "note.comment 引用其来源事件 id（如「源自 e03」）；"
                    "状态机闭环转换在 note 注明 inferred 豁免"))

    def c28_inv_branch_br_hook(self):
        """INV-7 挂错疑似：已挂 branch_dimensions 的 BR，其文本（desc/note）
        应含该维度名或某分支值作钩子（分支语义的文本证据），且维度须已声明。
        纯包含匹配、确定性。两个子案均 warn（非 error）——无钩子存在合法静默
        关联（b23 评分方式 即证，作者声明但文本无声），悬空标签是历史误用
        （struct_srs b30/b33 把 E-JG 状态维度写进 branch_dimension 键）。
        局限：维度间值词冲突时无法区分（审核任务结果/报名审核结果 共用
        「退回」措辞），子串命中即放行——此为语义歧义，超出确定性包含匹配。"""
        dims = {d["dimension"]: d for d in self.m.branch_dimensions}
        for b in self.m.business_rules:
            for tag in (b.get("branch_dimensions") or []):
                if tag not in dims:
                    self.report.warn("C28", self._hint(
                        b["id"], f"branch_dimensions={tag!r} 未声明为分支维度"
                                 "（挂错疑似）",
                        "改挂已声明的分支维度，或删该参数（状态维度引用不走此键）",
                        f"已声明: {sorted(dims) or '无'}"))
                    continue
                vals = [x["value"] for x in dims[tag]["branches"] if x.get("value")]
                text = (b.get("desc") or "") + " " + self._flatten(b.get("note"))
                if (not any(self._value_hit(text, v) for v in vals)
                        and tag not in text):
                    self.report.warn("C28", self._hint(
                        b["id"], f"挂 {tag!r} 但文本无该维度名/分支值钩子（挂错疑似）",
                        "复核归属：desc/note 补分支钩子，或改挂正确维度"))

    def c29_inv_op_ref_entity(self):
        """INV：op note 里的转换引用须落在本实体；跨实体引用必须在 note 点名目标实体。
        （v9 6 处 crud 关联串号的根因=引用了孪生审核机 E-TASK/E-SYS 的转换；合法跨实体
        例：E-XM 文件整理→t52 E-WJD，note 已写明'触发 E-WJD 创建'。）不存在的引用由
        C21 报，不重复。"""
        for e in self.m.entities:
            for o in e["operations"]:
                text = self._flatten(o.get("note")) or ""
                for ref in LOCAL_LABEL.findall(text):
                    t = self.trans.get(ref)
                    if t is None:
                        continue            # 不存在由 C21 报，不重复
                    if t["entity"] != e["id"] and t["entity"] not in text:
                        self.report.warn("C29", self._hint(
                            f"{e['id']}.{o['name']} 引用转换 {ref!r}",
                            f"该转换属于 {t['entity']} 非本实体，且 note 未点名该实体",
                            "改引用本实体的匹配转换；确系跨实体则 note 写明目标实体"))

    def c30_inv_op_link(self):
        """INV：结构化 op→转换关联（link_op_transition）校验，C29 的结构化版。
        C29 保持扫 legacy note 文本，本通道校验 op_links 列表（双通道并行）：
        entity 已登记（error）；op 存在于该 entity.operations（按 name 匹配，
        error，顺带抓 op 名漂移）；每个 tid 已声明（error，C21 的结构化版）；
        tid 属他实体且 note 未点名该实体（warn，C29 的结构化版）。"""
        entity_ids = set(self.entities)
        for link in self.m.op_links:
            eid, op = link["entity"], link["op"]
            if eid not in entity_ids:
                self.report.error("C30", self._hint(
                    f"op_link.entity={eid!r}", "该实体未登记",
                    "改为已登记实体 E-XXX id"))
                continue
            ops = {o["name"] for o in self.entities[eid]["operations"]}
            if op not in ops:
                self.report.error("C30", self._hint(
                    f"{eid}.{op!r} 关联 op 不存在",
                    f"{eid} 的 operations 无名为 {op!r} 的操作（op 名漂移？）",
                    "改为 add_entity operations 中实际存在的操作名"))
            text = self._flatten(link.get("note")) or ""
            for ref in link["transitions"]:
                t = self.trans.get(ref)
                if t is None:
                    self.report.error("C30", self._hint(
                        f"{eid}.{op} 关联转换 {ref!r}",
                        "该 tid 未声明（不存在，或 _assign_ids 未改写为正式号）",
                        "改引已声明转换的局部/正式标签"))
                    continue
                if t["entity"] != eid and t["entity"] not in text:
                    self.report.warn("C30", self._hint(
                        f"{eid}.{op} 关联转换 {ref!r}",
                        f"该转换属于 {t['entity']} 非本实体，且 note 未点名该实体",
                        "改关联本实体的匹配转换；确系跨实体则 note 写明目标实体"))

    def c31_inv_branch_tt_deviation(self):
        """INV：分支 target_transition 语义回填偏差（meta.branch_tt_deviations）。

        回填无唯一候选（0/多候选）→ 记偏差 + inferred=True，P2 走 all-values 兜底
        （优雅降级合法，故 warn 级不断中断）。偏差＝LLM 写了匹配器解不开的描述，
        属 §5 回喂可修（改写描述即解）；此前仅 UserWarning（不入 CLI warning 计数、
        不进报告），本检查把它搬进报告使其可数、--strict 可门禁。"""
        for d in self.m.meta.get("branch_tt_deviations", []):
            self.report.warn("C31", self._hint(
                f"分支维度[{d['dimension']}] 值[{d['value']}] 的 target_transition"
                f"「{d['target_transition']}」",
                f"语义回填无唯一候选（{d['reason']}），已记偏差(inferred=True)，"
                f"P2 精确匹配将失败（走 all-values 兜底）",
                "改写描述为动作词锚定形态（如「xxx转换（frm变为to）」），"
                "使其唯一命中该维度实体的转换"))

    def c33_flow_tables(self):
        """C33：流程表行事实对账（first-appearance 相位推导的单一事实源）。

        有状态转换必须有流程表（缺表 P2 fa 推导即硬错误，此处前置拦截）。
        表内容规则：
        ① 形状：row 为整数且严格递增（行序=文档行序，fa 秩按表序取）；
        ② 列键：values 键 'E-XX.维度' 须命中已登记 (实体, 维度)；
        ③ 取值覆盖：转换端点状态必须出现在其覆盖分支表的对应维度列
           （端点缺行=转录缺口，fa 推导无法定位）；
        ④ 动作覆盖：转换 action 必须出现在覆盖分支表的某行（fa 按动作定行）；
        ⑤ 动作唯一：同分支表内同名 action 不得跨行（动作→行须为函数）；
        ⑥ 分支对齐：表 branch ∈ 分支值∪{'default'}；分支专属转换的每个
           表分支值都必须有对应表；
        ⑦ 初态首行（warn）：维度列首个取值行应含 initial——分支入口态不同
           （如测量审核入口=报名中）属合法差异，交人工裁决；
        ⑧ 声明值无列（warn）：states 声明值在全部流程表中无任何列——未被
           转换引用则惰性无害，被引用时由③升级为 error。

        转换的分支覆盖判定：branch_values 为空＝共享（覆盖全部表）；非空时
        与表分支值相交的值决定覆盖表（其他分支维度的值如「通过」不触发表
        覆盖，转换仍属全表共享）。字符串比较两侧统一 esc（转换端点/动作
        落盘为原文，流程表写入期已 esc）。"""
        tables = self.m.flow_tables
        # 流程分支值域：流程表 branch 所属的 BD 的全部值（表自身枚举的分支 +
        # 同 BD 的兄弟值）。结果型 BD（报名审核结果/实验室审核结果/评分方式）
        # 的值不是流程分支——其值不进 flow_expected，归属转换按全表共享处理。
        bd_value_sets = [{b.get("value") for b in d.get("branches", [])
                          if b.get("value")}
                         for d in self.m.branch_dimensions]
        all_bd_values = set().union(*bd_value_sets) if bd_value_sets else set()
        table_branches = {ft.get("branch", "") for ft in tables}
        if tables and table_branches - {"default"}:
            expected_branches = set(table_branches)
            for vs in bd_value_sets:
                if vs & table_branches:
                    expected_branches |= vs
        elif tables:
            expected_branches = {"default"}
        else:
            expected_branches = all_bd_values or {"default"}
        table_by_branch = {}
        for ft in tables:
            br = ft.get("branch", "")
            if br in table_by_branch:
                self.report.error("C33", self._hint(
                    f"流程表 branch={br!r}", "重复登记同名分支表",
                    "每分支一张表，删除重复 add_flow_table"))
                continue
            table_by_branch[br] = ft
        if self.m.transitions and not tables:
            self.report.error("C33", self._hint(
                "流程表", "有状态转换但 add_flow_table 零调用",
                "从文档流程表逐行转录登记（add_flow_table(branch, rows, "
                "source_ref)；values 只记该行新出现取值）；first-appearance "
                "相位推导以行事实为单一事实源，缺表 P2 将硬错误"))
            return
        if not tables:
            return
        for br in expected_branches:
            if br not in table_by_branch:
                # 流程分支缺表：仅当存在归属该分支的转换时才是致命缺口
                scoped = [t["id"] for t in self.m.transitions
                          if br in (t.get("branch_values") or [])]
                if scoped:
                    self.report.error("C33", self._hint(
                        f"流程表 branch={br!r}",
                        f"该分支有专属转换 {scoped[:6]}"
                        f"{'…' if len(scoped) > 6 else ''} 但无对应流程表",
                        "补登记该分支的流程表，或将转换改为共享/调整 branch_values"))
        # ①② 形状与列键
        dim_keys = set(self.dims)
        for ft in tables:
            br = ft["branch"]
            if br not in expected_branches:
                self.report.error("C33", self._hint(
                    f"流程表 branch={br!r}",
                    f"不在分支值∪{{'default'}} 内（已知分支值 {sorted(expected_branches)}）",
                    "branch 改为分支维度值；非分支文档传 'default'"))
            rows = ft.get("rows") or []
            prev = None
            for r in rows:
                row_no = r.get("row")
                if not isinstance(row_no, int) or isinstance(row_no, bool):
                    self.report.error("C33", self._hint(
                        f"流程表[{br}] row={row_no!r}", "行号须为整数",
                        "row 字段写文档行号（整数，严格递增）"))
                    row_no = None
                elif prev is not None and row_no <= prev:
                    self.report.error("C33", self._hint(
                        f"流程表[{br}] row={row_no}",
                        f"行号非递增（前一行 {prev}）",
                        "rows 按文档行序排列，fa 秩按表序取"))
                prev = row_no
                for k, vs in (r.get("values") or {}).items():
                    ent, _, dim = str(k).partition(".")
                    if (ent, dim) not in dim_keys:
                        self.report.error("C33", self._hint(
                            f"流程表[{br}] 行{row_no} 列键{k!r}",
                            "未命中已登记 (实体, 维度)（实体 id 或维度名漂移）",
                            "键写 add_entity 的 id + state_dimensions 的 "
                            "dimension_name，如 'E-XM.项目状态'"))
                if not (r.get("actions") or []):
                    self.report.warn("C33", self._hint(
                        f"流程表[{br}] 行{row_no}",
                        "行无任何动作（fa 无法把动作锚到该行）",
                        "补 actions（文档该行的动作短语；推断动作在 note 注明）"))
        if not any(t.get("branch_values") for t in self.m.transitions):
            pass  # 全共享文档：逐转换覆盖判定在下方执行
        # ⑤ 同表动作跨行（逐表一次，独立于转换循环）
        for ft in tables:
            rows_map = {}
            for r in ft.get("rows") or []:
                for a in r.get("actions") or []:
                    rows_map.setdefault(a, []).append(r.get("row"))
            for a, rws in rows_map.items():
                if len(set(rws)) > 1:
                    self.report.error("C33", self._hint(
                        f"流程表[{ft['branch']}] 动作[{a}]",
                        f"同分支表内跨行出现（行 {rws}）",
                        "动作→行须为函数（fa 按动作定行）；同格多动作合法，"
                        "跨行同名须改用文档原词区分"))
        # ③④⑥ 转换 ↔ 表对账
        all_col_keys = set()
        for ft in tables:
            for r in ft.get("rows") or []:
                all_col_keys.update((r.get("values") or {}).keys())
        for t in self.m.transitions:
            key = f"{t['entity']}.{t['dimension']}"
            bvs = [v for v in (t.get("branch_values") or [])
                   if v in expected_branches]
            if bvs:
                missing_tables = [v for v in bvs if v not in table_by_branch]
                if missing_tables:
                    self.report.error("C33", self._hint(
                        f"转换 {t['id']}", f"分支值 {missing_tables} 无对应流程表",
                        "补登记该分支流程表，或调整转换 branch_values"))
                covering = [table_by_branch[v] for v in bvs
                            if v in table_by_branch]
            else:
                covering = list(table_by_branch.values())
            if not covering:
                continue
            if key not in all_col_keys:
                # 叙述型维度（无任何流程表列）：fa 走动作步骤推导（P2），逐表
                # 对账不适用——端点覆盖由 P2 缺生产者检查兜底。
                continue
            for ft in covering:
                br = ft["branch"]
                col_states = set()
                action_rows = set()
                for r in ft.get("rows") or []:
                    action_rows.update(r.get("actions") or [])
                    col_states.update((r.get("values") or {}).get(key) or [])
                if not col_states:
                    # 该维度在其他分支表有列、本分支表漏列（转录缺口）
                    self.report.warn("C33", self._hint(
                        f"流程表[{br}]", f"维度 {key!r} 有转换但本分支表无列",
                        f"补 {key} 维度列（该维度在本分支流程表中的行）；"
                        "fa 推导该分支将回退全局 map"))
                    continue
                for state in (t.get("from"), t.get("to")):
                    if state is None:
                        continue
                    if esc(state) not in col_states:
                        self.report.warn("C33", self._hint(
                            f"流程表[{br}] 维度列 {key!r}",
                            f"转换 {t['id']} 端点状态[{esc(state)}] 无行记录",
                            f"若文档该分支表确实记载[{esc(state)}]则补行；"
                            "确属叙述态（如进行中/已结束）则忽略——P2 按叙述"
                            "步骤追加其 fa，S1 该分支缺值时回退全局 map"))
                if esc(t.get("action", "")) not in action_rows:
                    self.report.warn("C33", self._hint(
                        f"流程表[{br}]", f"转换 {t['id']} 动作"
                        f"[{esc(t.get('action', ''))}] 无行记录",
                        "叙述动作（表格未列，如 再提交/审核预通知）属合法——"
                        "其执行相位由 max(fa(from),fa(to)) 承载；若文档表格"
                        "实际有此行则补 actions（推断动作在 note 注明依据）"))
        # ⑦ 初态首行（warn 级：分支入口态差异属合法，人工裁决）
        for ft in tables:
            first_rows = {}
            for r in ft.get("rows") or []:
                for k in (r.get("values") or {}):
                    if k not in first_rows:
                        first_rows[k] = r
            for k, r in first_rows.items():
                d = self.dims.get(tuple(str(k).split(".", 1)))
                if d and d.get("initial") and \
                        esc(d["initial"]) not in (r.get("values") or {}).get(k, []):
                    self.report.warn("C33", self._hint(
                        f"流程表[{ft['branch']}] 维度列 {k!r} 首行",
                        f"不含初态[{esc(d['initial'])}]（首行为"
                        f" {list((r.get('values') or {}).get(k, []))}）",
                        "初态出生行应记入首个取值行；分支入口态确实不同"
                        "（如平行流程直达报名中）则复核后忽略本告警"))
        # ⑧ 声明值无列（warn，仅表列维度——叙述型维度的 fa 走动作步骤推导，
        # 其状态由 P2 缺生产者检查兜底，不在此对账）
        all_cols = {}
        for ft in tables:
            for r in ft.get("rows") or []:
                for k, vs in (r.get("values") or {}).items():
                    all_cols.setdefault(k, set()).update(vs)
        for (ent, dim), d in self.dims.items():
            k = f"{ent}.{dim}"
            if k not in all_cols:
                continue
            col = all_cols[k]
            for s in d.get("states", []):
                sv = s["value"] if isinstance(s, dict) else s
                if esc(sv) not in col:
                    self.report.warn("C33", self._hint(
                        f"维度 {k}", f"声明状态[{esc(sv)}] 在全部流程表无列",
                        "叙述态（如进行中/已结束/已批准）合法——P2 按叙述步骤"
                        "追加其 fa；若文档表格实际记载则补行"))

    def c34_state_aliases(self):
        """C34：状态别名声明对账（解释层声明，转录层不动）。

        ① (entity, dimension) 必须是已声明维度；② alias ≠ canonical 且两端
        均在该维度 states 清单内（转录忠实的前提——别名值必须先被照录）；
        ③ alias 值应实际出现在转录中（流程表列或该维度转换端点），零出现
        的声明是悬空解释（warn）。"""
        for sa in self.m.state_aliases:
            ent, dim = sa["entity"], sa["dimension"]
            alias, canonical = sa["alias"], sa["canonical"]
            d = self.dims.get((ent, dim))
            if d is None:
                self.report.error("C34", self._hint(
                    f"state_alias[{ent}.{dim}] {alias!r}→{canonical!r}",
                    "实体/维度未声明",
                    "add_state_alias 的 entity/dimension 必须指向已登记实体的"
                    "已声明状态维度"))
                continue
            states = {s["value"] if isinstance(s, dict) else s
                      for s in d.get("states", [])}
            if alias == canonical:
                self.report.error("C34", self._hint(
                    f"state_alias[{ent}.{dim}]",
                    f"alias 与 canonical 同值（{alias!r}）",
                    "别名声明表达「A 并入 B」的合并解释，两端必须不同"))
            for v, role in ((alias, "alias"), (canonical, "canonical")):
                if v not in states:
                    self.report.error("C34", self._hint(
                        f"state_alias[{ent}.{dim}] {alias!r}→{canonical!r}",
                        f"{role} [{v!r}] 不在该维度 states 清单内",
                        "转录层须先忠实照录文档原值（states 清单含两值），"
                        "解释合并才由别名声明表达"))
            # ③ 悬空声明检查：alias 应在转录（流程表列/转换端点）实际出现
            appears = False
            for ft in self.m.flow_tables:
                for r in ft.get("rows") or []:
                    if alias in (r.get("values") or {}).get(f"{ent}.{dim}", []):
                        appears = True
                        break
                if appears:
                    break
            if not appears:
                appears = any(
                    (t.get("entity"), t.get("dimension")) == (ent, dim)
                    and alias in (t.get("from"), t.get("to"))
                    for t in self.m.transitions)
            if not appears:
                self.report.warn("C34", self._hint(
                    f"state_alias[{ent}.{dim}] {alias!r}",
                    "别名值在流程表列与转换端点均无出现",
                    "转录未照录该值而声明并入——声明悬空；核对文档原格，"
                    "确无此值则删除本声明"))

    def c35_flip_sentence(self):
        """C35：状态断言句禁手写（2026-12-17 第一性原理裁决）。

        转换 expected_results 中出现「{任意维度}状态+翻转/出生动词」句 =
        action/from/to 元组的冗余散文复述——含跨维度复述（任务转换 ER 复述载体
        元组）与出生句「初始为」（(frm=None→X) 元组复述，v3 手术同裁决扩展）；
        状态断言由渲染期自元组合成（S1「状态流转」Then），builder 手写必然漂移
        （t60「提交评价」案、PROC-010 出生句寄生案）。note.comment 标注
        逐字/verbatim 的文档引文豁免。属性操作（op）的 ER 状态声明是属性变更的
        合法表达，不在本检查范围（C12 管辖）。"""
        flip_re = re.compile(r"[一-鿿]{1,8}状态(?=(?:变为|转为|变成|置于|流转|进入|变更为|初始为|初始化为))")
        for t in self.m.transitions:
            comment = ((t.get("note") or {}).get("comment")) or ""
            if "逐字" in comment or "verbatim" in comment:
                continue
            for er in t.get("expected_results") or []:
                er_text = str(er)
                if flip_re.search(er_text):
                    self.report.error("C35", self._hint(
                        f"transition[{t.get('id')}] expected_results {er_text[:40]!r}",
                        "状态断言句手写（维度词+翻转/出生动词，含跨维度复述）",
                        "删除该句：状态断言由渲染期自 action/from/to 合成，"
                        "expected_results 只留元组外可观察结果"))

    def c36_birth_anchor_candidates(self):
        """C36：出生锚候选提醒（pr1_clarify.md A2 的机械兜底，warn）。

        台账快照≠因果出生：列值 V 在行 R 首现 ≠ R 行动作产生 V（2026-12-14
        PROC-015 / 2026-12-23 PROC-018 同类误判）。因果语义无法机检，这里只
        复现 A2 的可机检信号「产物行对照」：
        ① V 首现行 R 的承载动作不点名该状态面（与维度名/实体名/值名的最长
           公共子串 <2 字）；
        ② 同文档另有行动作点名该状态面（产物行候选，如 编制缴纳测量审核
           费用通知 vs 缴费通知单）；
        ③ 数据层把 V 的非创建出生挂在 R 行动作上（该动作有 frm≠None、to=V
           的转换）——创建出生（frm=None，R7⑥）不检。
        行 note 或该转换 note 含 A2 裁决标记（A2/快照/裁决/台账）视为已裁决。
        命中只提醒按 A2 核对（产物列、操作描述），不是裁决。"""
        def lcs(a, b):
            best = 0
            for i in range(len(a)):
                for j in range(len(b)):
                    k = 0
                    while i + k < len(a) and j + k < len(b) and a[i + k] == b[j + k]:
                        k += 1
                    best = max(best, k)
            return best

        names = {e.get("id"): str(e.get("name") or "") for e in self.m.entities}
        marker = re.compile(r"A2|快照|裁决|台账")
        producers = {}
        creators = set()
        for t in self.m.transitions:
            if t.get("to"):
                if t.get("from") is None:
                    creators.add((t["entity"], t["action"]))
                else:
                    producers.setdefault((t["entity"], t["dimension"], t["to"]), []).append(t)
        all_rows = [(ft.get("branch", ""), r) for ft in self.m.flow_tables
                    for r in ft.get("rows") or []]
        for ft in self.m.flow_tables:
            seen = set()
            for r in ft.get("rows") or []:
                for key, vals in (r.get("values") or {}).items():
                    ent, _, dim = key.partition(".")
                    for v in vals:
                        if (key, v) in seen:
                            continue
                        seen.add((key, v))
                        acts = r.get("actions") or []
                        hits = [t for t in producers.get((ent, dim, v), [])
                                if t["action"] in acts]
                        if not hits:
                            continue
                        facets = {dim[:-2] if dim.endswith("状态") else dim,
                                  names.get(ent, ""), v} - {""}

                        def names_it(a):
                            return max(lcs(a, n) for n in facets) >= 2
                        if any(names_it(t["action"]) for t in hits):
                            continue
                        # 产物行候选排除创建行动作（创建动作天然点名实体，不构成对照）；
                        # 同表行排前（产物行多在同一张表内）
                        cands = []
                        for idx, (br, rw) in enumerate(all_rows):
                            if rw is r:
                                continue
                            for a in (rw.get("actions") or []):
                                if (ent, a) in creators or not names_it(a):
                                    continue
                                cands.append((0 if br == ft.get("branch", "") else 1, idx,
                                              f"{br or 'default'}表 r{rw['row']}「{a}」"))
                        if not cands:
                            continue
                        others = [c[2] for c in sorted(cands)]
                        notes = [str(((r.get("note") or {}).get("comment")) or "")]
                        notes += [str(((t.get("note") or {}).get("comment")) or "")
                                  for t in hits]
                        if any(marker.search(n) for n in notes):
                            continue
                        self.report.warn("C36", self._hint(
                            f"{key}={v} 首现行 r{r['row']} 动作 {acts}",
                            "首现行的承载动作不点名该状态面，另有点名该状态面的行："
                            + "、".join(others[:3]),
                            "按 pr1_clarify.md A2 核对产物列与操作描述：确为行承载则在"
                            "转换 note 注「A2：行承载（依据）」；系台账快照则重锚真产者"
                            "并注「A2：快照，真产者 tXX」"))
