"""V12 stage_hint 锚一致性（EO 独立案 vs 声明绑定转换案共置 oracle）。

教义：op 案相位由其效果决定（相位锚迁移教义——「N = 被清散文旧锚，被清句 +
现存句在现行相位表下的 max 效果相位」）。op 的声明绑定转换
（entity_obligations.linked_transitions，排除 from=None 出生边——旁产出生的
相位是出生对象自己的事，不定义 op 执行相位）的 to 态引擎表相位，就是 op
效果相位的可观测证据。stage_hint 锚定的 EO 独立案最终相位偏离该证据：

  - EO 相位 < expected：声明锚丢失。散文清洗（翻状态/出生句手术）拔掉
    _effect_state_phase 的散文锚后，存量 hint 未兜住散文旧锚——
    2026-12-17 编制结果报告/通知单 P5→P3 事故类别（迁移脚本
    skip-if-has-hint 盲区：存量 anchor_state(3) 独赢、散文旧锚(5)丢失，
    案与自身转换案分居）。fail（warning 级，verdict 复核通道）；
  - EO 相位 > expected：静默钉高或入口锚/效果锚教义并存（anchor_state 兼管
    D9 Given 替换，语义是入口状态 restatement；效果锚是 min_phase）。只记
    evidence 观察，不计 fail——已实测存在合法入口锚（EO-CRU-038）。

V12-b 入口态身份（2026-12-17 占位 Given 族防线）：anchor_state 是入口状态
锚，教义上 = 绑定转换的 from 态（9 案修全部按 T-xxx.from 取值）。anchor 的
(dimension, state) 不在自身绑定转换（排除 from=None 出生边）的
(dimension, from) 集合内 → state_mismatch fail——anchor 指错状态或状态漂移
（可解析但语义错，J24 查不出）。无具体 from 绑定（无 linked 或全出生边）豁免。

V12-c Given 落实：anchor_state 兼管 D9 Given 替换——机制失效（改 docstring
不等于改代码类别）时相位看着对、占位出生 Given 残留，叙事矛盾复发。案内
无任何 given.state == anchor state → given_not_fired fail。PT017 的
anchor_state 走 object_existence 路径（given 即出生态 = anchor 态）同样满足。

豁免：
  - phase_basis 以 data_section_defer 开头——断点③ 尾段数据节推迟是已裁决
    设计（2026-12-17 用户裁决保持现状），不在对账射程；
  - EO 无 linked_transitions（「无对应转换」声明——hint 是唯一信号，无对账
    目标）——仅相位维度豁免，V12-c Given 落实仍查；
  - EO 独立案仅认 phase_basis 以 stage_hint. 开头的案——创建锚
    （object_existence/dep min_phase）是另一语义族，创建视图相位天然低于
    效果视图（实测 EO-CRU-001/002），不对账；
  - 绑定转换未建模成案、from=None 出生边、to 态不在引擎相位表——证据缺口
    跳过该项，不武断。

数据：output['engine_state'].phase_table（主实体维度，state_to_phase 形态）/
dep_state_phase_map（从实体维度）/ primary_entity——与 S1 _apply_stage_hint
同源的全局表。不用 P2 _context.state_info 的 per-entity fa：两表推导语义
不同（编制结果报告 效果锚 5 只在主实体流程表存在）。
"""
import re

from .base import CheckResult, get_procedures

CHECK_ID = "V12"

_TID_RE = re.compile(r"^(T-\d+)")          # 与 S1 _proc_base_tids_s1 同规则
_EO_RE = re.compile(r"^EO-")


def check(output: dict, spec: dict) -> CheckResult:
    res = CheckResult(check_id=CHECK_ID, severity="warning", suspected_stage="P1",
                      suspected_files=["srs_data/ (builder op stage_hint 声明)",
                                       "nodes/s1_generation.py (_apply_stage_hint)"])
    model = output.get("_model") or {}
    eo_map = {e["id"]: e for e in (model.get("entity_obligations") or [])
              if isinstance(e, dict) and e.get("id")}
    linked = {e["id"]: list(e["linked_transitions"]) for e in eo_map.values()
              if e.get("linked_transitions")}
    if not linked:
        res.skip("模型无 op↔transition 声明绑定（linked_transitions）；V12 无对账目标")
        return res
    tos = {t.get("id"): t for t in (model.get("transition_obligations") or [])
           if isinstance(t, dict) and t.get("id")}

    eng = output.get("engine_state") or {}
    pt = eng.get("phase_table") or {}
    if "state_to_phase" in pt:                 # 兼容两种封装形态
        pt = pt["state_to_phase"]
    pt = pt if isinstance(pt, dict) else {}
    dep_map = eng.get("dep_state_phase_map") or {}
    primary = eng.get("primary_entity") or ""
    if not pt and not dep_map:
        res.skip("output 缺 engine_state 相位表；V12 无对账基准")
        return res

    def _to_phase(tt: dict):
        """绑定转换 to 态的引擎表相位（S1 _apply_stage_hint 同源解析）。"""
        ent, dim, st = tt.get("entity") or "", tt.get("dimension") or "", tt.get("to")
        if not dim or not st:
            return None
        if primary and ent != primary:
            return ((dep_map.get(ent) or {}).get(dim) or {}).get(st)
        v = (pt.get(dim) or {}).get(st)
        if v is None:
            return ((dep_map.get(ent) or {}).get(dim) or {}).get(st)
        return v

    for p in get_procedures(output):
        s2 = p.get("_S2_fields") or {}
        ph, basis = s2.get("phase"), s2.get("phase_basis") or ""
        if ph is None or basis.startswith("data_section_defer"):
            continue
        if not basis.startswith("stage_hint."):
            continue                             # 只对账 hint 锚定案
        sids = [s for s in (p.get("source_ids") or []) if isinstance(s, str)]
        eoids = [s for s in sids if _EO_RE.match(s)]
        if not eoids or any(s.startswith("T-") for s in sids):
            continue                             # 只对账 EO 独立案（寄生案不算）
        givens = [g for g in (p.get("givens") or []) if isinstance(g, dict)]
        for eoid in eoids:
            exps, froms = [], []
            for tid in linked.get(eoid) or []:
                tt = tos.get(tid) or {}
                if tt.get("from") is None:       # 出生边：旁产出生不定 op 相位
                    continue
                tp = _to_phase(tt)
                if tp is not None:
                    exps.append((tid, int(tp)))
                froms.append({"tid": tid, "dim": tt.get("dimension"),
                              "from": tt.get("from")})
            # V12-b/c：anchor_state 入口态身份 + Given 落实（占位 Given 族防线）
            a = ((eo_map.get(eoid) or {}).get("stage_hint") or {}).get(
                "anchor_state") or {}
            if a.get("dimension") and a.get("state"):
                aitem = {"eo": eoid, "proc": p.get("temp_id"), "basis": basis,
                         "anchor": f"{a.get('entity')}.{a['dimension']}.{a['state']}"}
                if froms and not any(f["dim"] == a["dimension"]
                                     and f["from"] == a["state"] for f in froms):
                    res.fail({**aitem, "check": "state_mismatch",
                              "verdict": "入口态与绑定转换 from 态不符——"
                                         "anchor 指错状态或状态漂移",
                              "linked_from": froms})
                elif not any(g.get("state") == a["state"] for g in givens):
                    res.fail({**aitem, "check": "given_not_fired",
                              "verdict": "anchor_state 未落实为 Given——"
                                         "D9 替换未触发，占位出生 Given 残留",
                              "given_states": [g.get("state") for g in givens]})
            if not exps:
                continue
            expected = max(v for _, v in exps)
            item = {"eo": eoid, "proc": p.get("temp_id"), "phase": ph,
                    "expected": expected, "basis": basis,
                    "linked_effects": [{"tid": t, "to_phase": v} for t, v in exps]}
            if ph < expected:
                item["verdict"] = "under_anchor（声明锚丢失——hint 未兜住绑定转换的效果相位）"
                res.fail(item)
            elif ph > expected:
                item["verdict"] = "over_pin_observation（入口锚/效果锚并存或钉高，人工复核）"
                res.evidence.append(item)

    if res.result == "pass" and res.evidence:
        res.note = (f"对账通过但有 {len(res.evidence)} 项 over_pin 观察"
                    "（入口状态锚 vs 效果锚教义并存，见 evidence）")
    return res
