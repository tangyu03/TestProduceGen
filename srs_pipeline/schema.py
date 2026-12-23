"""字段注册表：LLM 层（DSL 参数）与框架层（输出 JSON）的单一事实源。

每对象一张 Field 表。写者语义（written_by）：
- LLM           LLM 写，框架不改。
- LLM_MUTATED   LLM 写，框架改写。mutation_conditions 区分改写时机：
                None      = 总是改写（如编号移交，_assign_ids 无条件执行）；
                "<C0X>"   = 条件性改写（仅在对应校验器触发时）；
                "_assign_ids" = 引用改写（编号移交的一部分，条件触发由调用结构决定）。
- FRAMEWORK     LLM 无名字（dsl=None），纯框架加工字段。

rename_reason（dsl≠out 的两类性质，避免维护时混为一谈）：
- py_keyword    参数名≠输出键纯为语法规避（frm→from），与框架行为无关、永不改变。
- id_transfer   局部标签→正式编号，属 _assign_ids 的加工行为。

约束：add_* 方法必须从 validate_llm 校验参数；凡 add_* 用到而注册表未登记的参数、
凡登记为 required 而未传的参数、凡枚举不合法，一律 fail-fast 报错——改 add_*
的人必须同步改本表，否则校验失败。反向校验脚本见 scripts/verify_schema.py。
"""
from __future__ import annotations

from .constants import (BR_CATEGORIES, BR_ENFORCEMENTS, BR_INTERCEPTIVE_KINDS,
                        BR_KINDS, CARDINALITIES, CONFIDENCE, DIRECTIONS,
                        ENTITY_TYPES, EVENT_LABEL, OWNERSHIP_DIMS, PRIORITIES,
                        RELATION_TYPES, TAGS, TRAITS, TRIGGER_SOURCES, XC_SOURCES)

LLM = "llm"
LLM_MUTATED = "llm_mutated"
FRAMEWORK = "framework"


class Field:
    __slots__ = ("dsl", "out", "written_by", "rename_reason",
                 "mutation_conditions", "enum", "required", "required_when",
                 "derived_from", "desc")

    def __init__(self, out, dsl=None, written_by=LLM, rename_reason=None,
                 mutation_conditions=None, enum=None, required=False,
                 required_when=None, derived_from=None, desc=""):
        self.out = out                    # 输出 JSON 键
        self.dsl = dsl                    # LLM 侧参数名；None = 纯框架字段
        self.written_by = written_by
        self.rename_reason = rename_reason
        self.mutation_conditions = mutation_conditions
        self.enum = enum
        self.required = required
        self.required_when = required_when   # callable(params)->bool；非 None 时覆盖 required
        self.derived_from = derived_from
        self.desc = desc

    @property
    def is_framework(self) -> bool:
        return self.written_by == FRAMEWORK

    def __repr__(self):
        return (f"<Field {self.out} dsl={self.dsl!r} {self.written_by}"
                f"{(' mc='+self.mutation_conditions) if self.mutation_conditions else ''}>")


# ---- 对象注册表：out 键 → Field ----
# 一级字段表。嵌套子结构（state_dimensions/operations/preconditions/branches）
# 在主表 desc 注明；子键的改写（如 operations[].note.comment、
# branches[].target_transition 的引用改写）标在父字段的 mutation_conditions。

OBJECT_SCHEMA: dict[str, list[Field]] = {
    "role": [
        Field("id", "id", LLM, desc="局部标签，prompt 承诺 R-xxx 移交未实现（漂移#2）"),
        Field("name", "name", LLM, required=True),
        Field("readonly", "readonly", LLM, required=True),
    ],
    "event": [
        Field("id", "eid", LLM, required=True,
              desc="事件台账编号（e01/e03b…，保持小写无横线，不参与编号移交），"
                   "须匹配 [etxbi]\\d{2,3}[a-z]? 局部标签形态"),
        Field("entity", "entity", LLM, required=True, desc="主体映射的实体 E-XXX id"),
        Field("dimension", "dimension", LLM, required=True),
        Field("action", "action", LLM, required=True, desc="动作短语原文"),
        Field("actor", "actor", LLM, required=True, desc="执行者（角色名；system 时不登记角色）"),
        Field("precondition", "precondition", LLM, required=True, desc="前置情形；无前置传'无'"),
        Field("consequence", "consequence", LLM, required=True, desc="后果情形"),
        Field("source_ref", "source_ref", LLM, required=True, desc="来源段落/章节"),
    ],
    "permission": [
        Field("role", "role", LLM_MUTATED, required=True,
              mutation_conditions="_resolve_role_refs",
              desc="引用 add_role 的 id 或 name；assemble 归一为 name 落盘"),
        Field("operations", "operations", LLM, required=True),
    ],
    "prohibition_config": [
        Field("action_verbs", "action_verbs", LLM, required=True),
        Field("prohibit_keywords", "prohibit_keywords", LLM),
        Field("negation_prefixes", "negation_prefixes", LLM),
        Field("transition_indicators", "transition_indicators", LLM),
        Field("success_hints", "success_hints", LLM),
    ],
    "entity": [
        Field("id", "id", LLM, required=True, desc="E-{缩写}，LLM 写正式格式，框架不改"),
        Field("name", "name", LLM, required=True),
        Field("desc", "desc", LLM, required=True),
        Field("type", "type", LLM, enum=ENTITY_TYPES, required=True),
        Field("tags", "tags", LLM, enum=TAGS, desc="数组元素 ∈ TAGS"),
        Field("attributes", "attributes", LLM,
              desc="嵌套 [{name,desc,is_config}]"),
        Field("state_dimensions", "state_dimensions", LLM,
              desc="嵌套 [{dimension_name,states[],initial,terminal,note}]，"
                   "states 元素为字符串或 {value,inferred?,note?}"),
        Field("operations", "operations", LLM_MUTATED,
              mutation_conditions="_assign_ids; _resolve_role_refs",
              desc="嵌套 op(); note.comment 的引用被 _assign_ids 改写；"
                   "note.role 被 _resolve_role_refs 归一为 name"),
    ],
    "structural": [
        Field("from", written_by=LLM, rename_reason="py_keyword", required=True,
              dsl="frm"),
        Field("to", "to", LLM, required=True),
        Field("relation_type", "relation_type", LLM_MUTATED, enum=RELATION_TYPES,
              required=True, mutation_conditions="C08", desc="C08 可降级 reference"),
        Field("cardinality", "cardinality", LLM, enum=CARDINALITIES, required=True),
        Field("ownership_dimension", "ownership_dimension", LLM_MUTATED, enum=OWNERSHIP_DIMS,
              required=True, mutation_conditions="C08", desc="C08 可降级 configuration_source"),
        Field("desc", "desc", LLM, required=True),
        Field("confidence", "confidence", LLM, enum=CONFIDENCE),
        Field("note", "note", LLM),
    ],
    "branch_dimension": [
        Field("dimension", "dimension", LLM, required=True),
        Field("entity", "entity", LLM, required=True),
        Field("values", "values", LLM, required=True),
        Field("impact_scope", "impact_scope", LLM, required=True),
        Field("evidence", "evidence", LLM, required=True),
        Field("branches", "branches", LLM_MUTATED, required=True,
              mutation_conditions="_assign_ids; _backfill_semantic_branch_tt",
              desc="嵌套 [{value,target_transition,desc}]；target_transition 被改写"
                   "（_assign_ids 编号移交 + 3.3 语义回填，无唯一候选标 inferred 偏差）"),
        Field("coverage", None, FRAMEWORK, required=True,
              derived_from="_backfill_branch_coverage", desc="T/XC/BR 三层回填"),
    ],
    "trans": [
        Field("id", written_by=LLM_MUTATED, rename_reason="id_transfer",
              required=True, dsl="tid"),
        Field("entity", "entity", LLM, required=True),
        Field("dimension", "dimension", LLM, required=True),
        Field("from", written_by=LLM, rename_reason="py_keyword", dsl="frm",
              desc="创建转换可为 None"),
        Field("to", "to", LLM, required=True),
        Field("action", "action", LLM, required=True),
        Field("role", "role", LLM_MUTATED, required=True,
              mutation_conditions="_resolve_role_refs",
              desc="执行者角色（引用 add_role 的 id 或 name，校验 C01/C18 双键，"
                   "assemble 归一为 name）；协同转换写角色名列表（collaborative，glm5pr §1.3）"),
        Field("preconditions", "preconditions", LLM_MUTATED, required=True,
              mutation_conditions="C03",
              desc="嵌套 precond(); C03 可将 state_ref 降级 constraint"),
        Field("expected_results", "expected_results", LLM, required=True),
        Field("traits", "traits", LLM, enum=TRAITS, required=True),
        Field("direction", "direction", LLM, enum=DIRECTIONS, required=True),
        Field("priority", "priority", LLM, enum=PRIORITIES, required=True),
        Field("source_ref", "source_ref", LLM, required=True),
        Field("branch_values", "branch_values", LLM, required=False,
              desc="分支归属（生命周期身份）：该转换仅在哪些分支值下存在"
                   "（平行流程分立/分立型专属）。空/缺省＝无归属（共享模板："
                   "每个分支值下都实例化，或非分支转换）。P2 拆分层消费——"
                   "有归属不展开变体、直接落 branch_path；S0/S1 相位按归属"
                   "分支的 lifecycle 链取值"),
        Field("note", "note", LLM_MUTATED, mutation_conditions="C03; _assign_ids",
              desc="C03 追加降级 comment；comment 引用被 _assign_ids 改写"),
    ],
    "causal": [
        Field("from", written_by=LLM, rename_reason="py_keyword", required=True, dsl="frm"),
        Field("to", "to", LLM, required=True),
        Field("desc", "desc", LLM_MUTATED, mutation_conditions="_assign_ids",
              desc="引用被 _assign_ids 改写"),
        Field("trigger", "trigger", LLM_MUTATED, mutation_conditions="_assign_ids; C07",
              desc="引用被 _assign_ids 改写；C07 铁律8 升级时改写"),
        Field("trigger_source", "trigger_source", LLM_MUTATED, enum=TRIGGER_SOURCES,
              required=True, mutation_conditions="C07", desc="C07 铁律8 升级时改写"),
        Field("evidence_transitions", "evidence_transitions", LLM_MUTATED,
              required_when=lambda p: p.get("trigger_source") not in
              ("desc", "business_rule", "bidi_coupling"),
              mutation_conditions="_assign_ids; C07",
              desc="引用被 _assign_ids 改写；C07 铁律8 并集合并；"
                   "desc/business_rule/bidi_coupling 来源可空（comment 注明证据位置，见 validate C07）"),
        Field("rollback_propagation", "rollback_propagation", LLM),
        Field("confidence", "confidence", LLM, enum=CONFIDENCE),
        Field("note", "note", LLM),
    ],
    "invalid": [
        Field("id", written_by=LLM_MUTATED, rename_reason="id_transfer", required=True, dsl="iid"),
        Field("entity", "entity", LLM, required=True),
        Field("from", written_by=LLM, rename_reason="py_keyword", required=True, dsl="frm"),
        Field("to", "to", LLM, required=True),
        Field("reason", "reason", LLM, required=True),
        Field("source_ref", "source_ref", LLM, required=True),
    ],
    "xc": [
        Field("id", written_by=LLM_MUTATED, rename_reason="id_transfer", required=True, dsl="xid"),
        Field("source_entity", "source_entity", LLM, required=True),
        Field("source_transition", "source_transition", LLM_MUTATED, required=True,
              mutation_conditions="_assign_ids"),
        Field("source_state", "source_state", LLM, required=True),
        Field("target_entity", "target_entity", LLM, required=True),
        Field("target_transition", "target_transition", LLM_MUTATED, required=False,
              mutation_conditions="_assign_ids",
              desc="消费者转换 id（持有跨实体 state_ref 前置条件的转换）。镜像/联动必填；"
                   "分支差异可缺省。C04 补镜像时填当前转换。"),
        Field("target_dimension", "target_dimension", LLM, required=True),
        Field("target_condition", "target_condition", LLM, required=True),
        Field("desc", "desc", LLM_MUTATED, required=True, mutation_conditions="_assign_ids",
              desc="语义内容，不写来源前缀与正式标签；assemble 按 xc_source 重建前缀+注入标签"),
        Field("xc_source", "xc_source", LLM, required=False, enum=XC_SOURCES,
              desc="来源分类（镜像/4.5判/联动/分支差异），desc 前缀由框架按此生成。"
                   "旧数据缺省时 assemble 从 desc 前缀反推。"),
        Field("source_ref", "source_ref", LLM, required=True, desc="继承宿主"),
    ],
    "br": [
        Field("id", written_by=LLM_MUTATED, rename_reason="id_transfer", required=True, dsl="bid"),
        Field("category", "category", LLM, enum=BR_CATEGORIES, required=True),
        Field("kind", "kind", LLM, enum=BR_KINDS, required=True,
              desc="规则的可观测形态（闭集，S1 模板选择的唯一依据）：reject 违规操作被拒绝 / "
                   "confirm 操作须经确认才生效 / auto 条件触发的系统自动动作 / compute 派生值公式 / "
                   "show 界面呈现 / gate 状态门禁可用性。必填——不从 category 或描述文本推导"
                   "（2026-12-17 第一性原理裁决：校验类规则曾被词检当禁令渲染成「执行被禁操作」）。"),
        Field("desc", "desc", LLM, required=True),
        Field("entities_involved", "entities_involved", LLM, required=True),
        Field("constrained_entity", "constrained_entity", LLM,
              derived_from="单实体=entities_involved 唯一元素（add_br 派生）；多实体=LLM 填写，缺失 C24 报错",
              desc="运行受该规则约束的实体（谁的增删改被门禁）。单实体 BR 由 add_br 派生为唯一元素；"
                   "多实体 BR 必须显式填写增删改 subject 实体；转换/结构/UI 对称规则取任一 involved 实体并在 note 注明。"),
        Field("source_ref", "source_ref", LLM, required=True),
        Field("note", "note", LLM),
        Field("bound_op", "bound_op", LLM, required=False,
              desc="被约束操作名（或 EO id）的显式绑定——仅当规则原文不含操作词、S1 构造期"
                   "解析链（gated_transition_id → EO 操作名/动词同义 → 禁动词）全部落空时填写；"
                   "缺省由 S1 解析，解析失败拒绝建案并告警（2026-12-17 第一性原理裁决）。"),
        Field("gated_transition_id", "gated_transition_id", LLM, required=False,
             desc="gate 类规则显式绑定的被门禁转换 id（T-xxx）：文本无状态门禁词时 S1 只做 RO 关联到该转换的用例；"
                  "XC 派生规则由 P2 自动透传 target_transition。"),
        Field("branch_dimensions", "branch_dimensions", LLM,
              derived_from="add_br 显式参数第一优先；note.branch_dimension 遗留形态归一化（';'/'；'分隔、去重保序、esc）",
              desc="该 BR 治理的分支维度名列表（结构关系，非自由文本）。顶层字段，C20 覆盖/C28 钩子校验读此。"),
        Field("enforcement", None, FRAMEWORK, enum=BR_ENFORCEMENTS, required=True,
              derived_from="restrictive=True→mandatory，否则 conditional（add_br 派生）",
              desc="硬/软执行类别。由 restrictive 确定性派生（True→mandatory，False→conditional），LLM 不写。"
                   "原 signal_type=field_constraint→mandatory 显式迁移与 desc 强词推导已删（词检不可复现）。"),
        Field("restrictive", "restrictive", LLM, required=False,
              desc="拦截性规则布尔标记。kind ∈ {reject, confirm, gate} 时由 add_br 派生为 True"
                   "（kind 是更强的声明，restrictive 是其子集）；其余 kind 默认 False。"
                   "restrictive 是 enforcement 的派生源（True→mandatory，False→conditional）。"),
    ],
    "op_link": [
        Field("entity", "entity", LLM, required=True,
              desc="已登记实体 E-XXX id（C30 校验存在性）"),
        Field("op", "op", LLM, required=True,
              desc="该实体 operations 中的操作名（按 name 匹配，C30 校验并抓 op 名漂移）"),
        Field("transitions", "transitions", LLM_MUTATED, required=True,
              mutation_conditions="_assign_ids",
              desc="op→转换 tid 列表（非空字符串列表）；_assign_ids 局部→正式改写，渲染并入 op.linked_transitions"),
        Field("note", "note", LLM,
              desc="跨实体关联须点名目标实体（C30 warn）；引用进参数、注释进 note"),
    ],
    "flow_table": [
        Field("branch", "branch", LLM, required=True,
              desc="分支值名（与 branch_dimension 值对齐，C33 校验）；非分支文档传 'default'"),
        Field("source_ref", "source_ref", LLM, required=True, desc="流程表出处章节（如 §19.1）"),
        Field("rows", "rows", LLM, required=True,
              desc="嵌套 [{row:int 行号, actions:[动作名], values:{'E-XX.维度':[该行新出现取值]}, note?}]；"
                   "values 只记该行新出现的取值（to 态+初态出生行），from 态不重复记；"
                   "推断动作放 actions 并在 note 注明依据。行事实=first-appearance 相位推导"
                   "的单一事实源（C33 对账，P2 fa 推导消费）"),
    ],
    "state_alias": [
        Field("entity", "entity", LLM, required=True,
              desc="实体 id（E-XXX，须已登记；C34 校验维度归属）"),
        Field("dimension", "dimension", LLM, required=True,
              desc="该实体上的维度名（C34 校验存在）"),
        Field("alias", "alias", LLM, required=True,
              desc="被并入的状态值（文档原值，须在该维度 states 清单内——转录忠实）"),
        Field("canonical", "canonical", LLM, required=True,
              desc="并入目标（保留的状态值，须在该维度 states 清单内）"),
        Field("source_ref", "source_ref", LLM,
              desc="合并解释的文档出处（如「§19.1/§19.2 流程表同格；§20.5 枚举」）"),
        Field("note", "note", LLM, desc="裁决依据注记"),
    ],
}

# 对象级加工（非字段改写，整条增删/合并）。反向校验脚本据此核对插桩。
OBJECT_MUTATION: dict[str, str] = {
    "trans": "C02 可整条删除终态间转换",
    "causal": "C07 铁律8 去重合并/删除",
    "xc": "C04 可自动追加镜像 XC",
    "structural": "C08 可改 relation_type/ownership_dimension（字段级已标）",
}

# 输出顶层包裹结构（_meta 与各集合）。键 → 写者/来源。
OUTPUT_WRAP: dict[str, str] = {
    "_meta": FRAMEWORK,
    "_context": FRAMEWORK,
    "domain_model": FRAMEWORK,
    "state_and_flow": FRAMEWORK,
    "constraints": FRAMEWORK,
}

META_SCHEMA: list[Field] = [
    Field("version", None, FRAMEWORK, required=True),
    Field("generated_at", None, FRAMEWORK, required=True),
    Field("source", "source", LLM, required=True),
    Field("document_scope", "document_scope", LLM),
    Field("has_critical_ambiguity", None, FRAMEWORK, required=True),
    Field("consistency_check", None, FRAMEWORK, required=True),
    Field("ambiguity_list", None, FRAMEWORK, required=True),
    Field("pipeline_trace", None, FRAMEWORK, required=True),
    Field("branch_dimensions", None, FRAMEWORK, required=True),
]


# ---- 两层视图 ----

def llm_fields(otype: str) -> dict[str, Field]:
    """LLM 契约视图：只含 LLM 可写参数（dsl→Field）。机制上不含 FRAMEWORK 字段。"""
    return {f.dsl: f for f in OBJECT_SCHEMA[otype]
            if f.dsl is not None and not f.is_framework}


def out_fields(otype: str) -> dict[str, Field]:
    """框架输出视图：全部 out 键→Field。"""
    return {f.out: f for f in OBJECT_SCHEMA[otype]}


# ---- LLM 参数校验（add_* fail-fast）----

def validate_llm(otype: str, params: dict) -> None:
    """校验 add_* 的 LLM 参数：未知字段 / required 缺失 / 枚举非法，任一即报错。

    - 未知字段：add_* 用到而注册表未登记（漏登记）或试图写 FRAMEWORK 字段（泄漏）。
    - required：登记为 required 的 LLM 参数必须传且非空。
    - enum：参数值必须在枚举内。
    """
    table = llm_fields(otype)
    unknown = [k for k in params if k not in table]
    if unknown:
        raise ValueError(f"[schema:{otype}] 未知参数 {unknown}（注册表未登记，"
                         f"或 LLM 侧试图写框架字段）")
    # 事件标签形状（[etxbi] 局部标签形态）：eid 自足不参与编号移交，注册即校验，
    # 保证转换/关系 note 中「源自 e01」类引用按同形可解析（F4/F10）。
    if otype == "event" and params.get("eid") is not None \
            and not EVENT_LABEL.fullmatch(str(params["eid"])):
        raise ValueError(f"[schema:event] eid 非法: {params['eid']!r}，"
                         f"须匹配局部标签形态 [etxbi]\\d{{2,3}}[a-z]?（e01/e03b…）")
    # 转换执行者：单角色名或协同角色名列表（glm5pr §1.3 collaborative）。
    # 空列表/非字符串元素 fail-fast，避免下游 C01 在 list 上崩溃。
    if otype == "trans" and params.get("role") is not None:
        role = params["role"]
        roles = role if isinstance(role, (list, tuple)) else [role]
        if not roles or any(not isinstance(x, str) or not x.strip() for x in roles):
            raise ValueError(f"[schema:trans] role 非法: {role!r}，"
                             f"须为角色名或角色名列表（协同转换，glm5pr §1.3）")
    # op_link 形状：entity/op 非空字符串；transitions 非空字符串列表
    # （tid 局部/正式号皆可，_assign_ids 改写）。
    if otype == "op_link":
        for k in ("entity", "op"):
            v = params.get(k)
            if v is not None and (not isinstance(v, str) or not v.strip()):
                raise ValueError(f"[schema:op_link] {k} 非法: {v!r}，须为非空字符串")
        ts = params.get("transitions")
        if ts is not None:
            if not isinstance(ts, (list, tuple)) or not ts \
                    or any(not isinstance(x, str) or not x.strip() for x in ts):
                raise ValueError(f"[schema:op_link] transitions 非法: {ts!r}，"
                                 f"须为非空 tid 字符串列表")
    for dsl, f in table.items():
        val = params.get(dsl)
        required = f.required_when(params) if f.required_when else f.required
        if required:
            if isinstance(val, (list, tuple, dict)):
                if val is None:
                    raise ValueError(f"[schema:{otype}] 必填参数 {dsl!r} 缺失")
            elif val in (None, ""):
                raise ValueError(f"[schema:{otype}] 必填参数 {dsl!r} 缺失或为空")
        if val is not None and f.enum:
            if isinstance(val, (list, tuple)):
                bad = [v for v in val if v not in f.enum]
                if bad:
                    raise ValueError(f"[schema:{otype}] {dsl} 元素非法: {bad}，"
                                     f"枚举 {f.enum}")
            elif val not in f.enum:
                raise ValueError(f"[schema:{otype}] {dsl} 非法: {val!r}，枚举 {f.enum}")


# ---- 输出校验（正向断言 / 下游契约）----

def validate_output(otype: str, obj: dict) -> list[str]:
    """校验一个输出对象：required 非空 + 枚举合法。返回错误列表（空=通过）。"""
    errs = []
    for f in out_fields(otype).values():
        val = obj.get(f.out)
        if f.required:
            if isinstance(val, (list, tuple, dict)):
                if val is None:
                    errs.append(f"{otype}.{f.out} 缺失（required）")
                    continue
            elif val in (None, ""):
                errs.append(f"{otype}.{f.out} 缺失或为空（required）")
                continue
        if val is not None and f.enum:
            if isinstance(val, (list, tuple)):
                bad = [v for v in val if v not in f.enum]
                if bad:
                    errs.append(f"{otype}.{f.out} 元素非法: {bad}")
            elif val not in f.enum:
                errs.append(f"{otype}.{f.out} 非法: {val!r}")
    return errs
