# -*- coding: utf-8 -*-
"""相位锚迁移手术：散文锚 → stage_hint 声明（翻状态/出生句清洗的配套回填）。

根因：S1 _effect_state_phase 从 op expected_results 散文解析效果状态锚 op 案
相位（「操作发生在哪个业务阶段由其效果决定」）。翻状态/出生句手术清掉散文 =
拔掉锚 → op 案塌落 dep_state_phase_map.min_phase（P0），文档序劣化。

修法（第一性）：相位事实搬家到声明字段——builder op() 增补
stage_hint={"min_phase": N}，N = 被清散文曾经给出的锚（被清句 + 现存句在现行
相位表下的 max 效果相位，忠实复原手术前行为）。S1 只上提不前移，无副作用。

2026-12-17 v2 重写（编制结果报告对账事故后）：
  1. **活表化**：相位表从 pt15_output.json engine_state 读取
     （phase_table / dep_state_phase_map / primary_entity），不再硬编码——
     表随文档演化，硬编码副本必然漂移；
  2. **skip-if-has-hint 盲区拆除**：旧版对已有 stage_hint 的 op 直接 continue，
     导致 存量 anchor_state(3) 独赢、被清散文旧锚(5) 丢失（编制结果报告/
     通知单 P5→P3 事故）。v2 对带 hint 的 op 改为**对账审计**：散文旧锚
     （PRE_DROPPED + 现存句重算）> 现有 hint 有效锚时报告 UPGRADE 缺口
     （S1 双键 max 语义下应补 min_phase，手工落 builder——声明层修复走
     正规渠道，本脚本不代写存量 hint）；
  3. PRE_DROPPED 是 v2/v3 手术被清句的唯一存活记录，保留为手术登记表。
默认预览，--apply 落盘（仅对无 hint 的 op 插入新声明）。
"""
import ast, json, re, sys

# v2/v3 手术被清句原文（op 名 → 被清 ER 项）。受理用户测量审核报名 双胞：
# ER 空变体（EO-CRU-004）承载 预通知 出生句；报名记录创建变体锚=0 无需 hint。
PRE_DROPPED = {
    "设计方案编制": ["项目状态变为待开始"],
    "能力验证计划发布": ["项目状态变为报名中", "预通知状态初始为未发送"],
    "能力验证预通知": ["项目状态变为进行中", "报名记录状态变为结果待提交",
                  "预通知状态变为已发送/待确认"],
    "接收能力验证计划并确认": ["预通知状态变为已确认"],
    "样品核查": ["样品状态变为已核查、待发样"],
    "样品领用登记": ["预通知状态变为待审核", "样品状态初始为待核查"],
    "样品发放,作业指导书发送": ["样品状态变为已发样", "报名记录样品状态变为待收样"],
    "编制结果报告": ["项目状态变为报告审核中", "报名记录状态变为报告/证书审核中"],
    "编制结果通知单": ["报名记录状态变为报告/证书审核中"],
    "项目验收总结": ["项目状态变为已结束"],
    "记录归档": ["项目状态变为已结束"],
    "撤销报名": ["报名记录状态变为已撤销"],
    "缴费": ["费用状态变为已缴费"],
    "发票开具": ["发票状态变为已开票"],
    "参加者测试与结果提交": ["报名记录状态变为结果已提交", "样品状态变为已还样、待核查/无需还样"],
    "参加者测试与结果提交，返样": ["报名记录状态变为结果已提交"],
    "结果报告回收": ["样品状态变为已核查（测量审核）"],
    "提交结果报告": ["报名记录状态变为结果已提交"],
    "发放结果报告和证书": ["报名记录状态变为报告/证书已发布"],
    "接收样品": ["报名记录样品状态变为已收样"],
    "评价": ["评价状态变为评价中"],
    "修改实验室信息": ["实验室状态变为待审核"],
    "停用实验室": ["实验室状态变为停用"],
    "启用实验室": ["实验室状态变为启用"],
    "受理用户测量审核报名:空ER": ["预通知状态初始为未发送"],
    "实验室审核": ["实验室状态变更为启用", "实验室状态变更为退回修改"],
}
# 排除：修改实验室信息 的 pre=4 来自「待审核」跨维度歧义命中
# （E-XM.预通知状态.待审核=4 压过自身 E-LAB.实验室状态.待审核=0）——正则事故
# 非文档真值；其自身锚=0 与 fallback 相等，无需 hint。
# 设计方案编制/撤销报名：锚=0 与 fallback 相等，no-op。
SKIP = {"修改实验室信息", "设计方案编制", "撤销报名"}
# 手工校正：接收能力验证计划并确认 的 pre=5 来自 E-PJ.评价状态.已确认=5
# 跨维度事故命中；自身维度锚 E-XM.预通知状态.已确认=3（行9 首现）。
MANUAL = {"接收能力验证计划并确认": 3}

_EFFECT_STATE_RE = re.compile(
    r'状态(?:变(?:为|更)?|初始化为|推进(?:为|至|到)?)(?:为|至|到|成)?([^；;，,。]+)')

ENGINE_OUTPUT = "pt15_output.json"


def load_tables():
    """活表：引擎 state（P3 产物的 engine_state）——单一事实源，无硬编码副本。"""
    with open(ENGINE_OUTPUT, encoding="utf-8") as f:
        eng = (json.load(f).get("engine_state") or {})
    pt = eng.get("phase_table") or {}
    if "state_to_phase" in pt:
        pt = pt["state_to_phase"]
    dep = eng.get("dep_state_phase_map") or {}
    primary = eng.get("primary_entity") or ""
    cand = {}
    for dim, m in (pt or {}).items():
        for s, p in m.items():
            cand.setdefault(s, []).append((f"phase_table.{dim}", int(p)))
    for ent, dims in dep.items():
        for dim, m in dims.items():
            for s, p in m.items():
                cand.setdefault(s, []).append((f"dep.{ent}.{dim}", int(p)))
    return cand, pt, dep, primary


def anchor_phase(er_items, cand):
    """忠实移植 S1 _effect_state_phase 的命中逻辑（max 效果相位）。"""
    hits = []
    for er in er_items or []:
        for m in _EFFECT_STATE_RE.finditer(str(er)):
            phrase = m.group(1).strip()
            best = None
            for s, entries in cand.items():
                if phrase.startswith(s) and (best is None or len(s) > len(best[0])):
                    best = (s, entries)
            if best:
                for src, p in best[1]:
                    hits.append(p)
    return max(hits) if hits else None


def hint_effective(kw, pt, dep, primary, cand):
    """存量 hint 的有效锚（S1 _apply_stage_hint 双键 max 语义）。"""
    h = kw["stage_hint"]
    if not isinstance(h, ast.Dict):
        return None
    vals = {}
    for k, v in zip(h.keys, h.values):
        if isinstance(k, ast.Constant):
            vals[k.value] = v
    eff = []
    a = vals.get("anchor_state")
    if isinstance(a, ast.Dict):
        av = {k.value: v.value for k, v in zip(a.keys, a.values)
              if isinstance(k, ast.Constant) and isinstance(v, ast.Constant)}
        st = str(av.get("state") or "").strip()
        ent = av.get("entity")
        dim = av.get("dimension")
        ph = None
        if ent == primary and dim:
            ph = (pt.get(dim) or {}).get(st)
        elif dim:
            ph = ((dep.get(ent) or {}).get(dim) or {}).get(st)
        else:
            cands = [int(p) for src, p in cand.get(st, [])]
            ph = min(cands) if cands else None
        if ph is not None:
            eff.append(int(ph))
    if vals.get("min_phase") is not None and isinstance(vals["min_phase"], ast.Constant):
        try:
            eff.append(int(vals["min_phase"].value))
        except (TypeError, ValueError):
            pass
    return max(eff) if eff else None


def surgery(path, apply, pt, dep, primary, cand):
    src_b = open(path, "rb").read()
    tree = ast.parse(src_b.decode("utf-8"))
    lines = src_b.splitlines(keepends=True)

    def offset(lineno, col):
        return sum(len(l) for l in lines[:lineno - 1]) + col

    reps, gaps = [], []
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue
        f = node.func
        fname = f.attr if isinstance(f, ast.Attribute) else (f.id if isinstance(f, ast.Name) else "")
        if fname != "op":
            continue
        kw = {k.arg: k.value for k in node.keywords if k.arg}
        ers_node = kw.get("expected_results")
        if not isinstance(ers_node, ast.List):
            continue
        name = kw.get("name")
        name = name.value if isinstance(name, ast.Constant) else "?"
        cur = [n.value for n in ers_node.elts if isinstance(n, ast.Constant)]
        pre_key = f"{name}:空ER" if not cur else name
        dropped = PRE_DROPPED.get(pre_key) or PRE_DROPPED.get(name, [])
        pre = anchor_phase((cur or []) + dropped, cand)

        if "stage_hint" in kw:                     # v2：对账审计，不再跳过
            eff = hint_effective(kw, pt, dep, primary, cand)
            if name in MANUAL:
                pre = MANUAL[name]                 # 手工校正同样适用对账（跨维度事故锚）
            if pre is not None and (eff is None or pre > eff):
                gaps.append((name, node.lineno, eff, pre))
                print(f"  [UPGRADE 缺口] {name} (L{node.lineno}): "
                      f"hint有效锚={eff} < 散文旧锚={pre} —— 应补 min_phase={pre}"
                      "（S1 双键 max 语义；声明层修复走 builder 正规渠道）")
            continue
        if name in SKIP:
            continue
        if name in MANUAL:
            n = MANUAL[name]
        elif pre is None or (cur and anchor_phase(cur, cand) is not None
                             and anchor_phase(cur, cand) >= pre):
            continue                     # 锚完好或散文无信号，不动
        else:
            n = pre
        reps.append((offset(ers_node.end_lineno, ers_node.end_col_offset),
                     f', stage_hint={{"min_phase": {n}}}',
                     f"{name} (L{node.lineno}) post={anchor_phase(cur, cand)} pre={pre}"))
        print(f"  {name} (L{node.lineno}): post锚={anchor_phase(cur, cand)} "
              f"pre锚={pre} -> stage_hint min_phase={n}")

    print(f"== {path}: 可插入 {len(reps)} 处 / 对账缺口 {len(gaps)} 处")
    if apply and reps:
        for pos, text, _ in sorted(reps, key=lambda x: -x[0]):
            src_b = src_b[:pos] + text.encode("utf-8") + src_b[pos:]
        open(path, "wb").write(src_b)
        print("  已写盘")
    return len(reps), len(gaps)


Constant_str = ast.Constant          # noqa: E302 (占位防 NameError)


if __name__ == "__main__":
    apply = "--apply" in sys.argv
    cand, pt, dep, primary = load_tables()
    print(f"活表载入：engine_state 相位表 {len(cand)} 状态值 / dep {len(dep)} 实体 / "
          f"主实体={primary or '?'}")
    n, g = surgery("srs_data/pt_srsv15.py", apply, pt, dep, primary, cand)
    print(f"合计 插入{n} 处{'已落盘' if apply else '（预览）'} / 缺口{g} 处")
