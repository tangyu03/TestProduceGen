# -*- coding: utf-8 -*-
"""盘点：翻状态句的触发词与 transition.action 的同源性（误报率预估）"""
import json, re, sys

UI_WORDS = ["按钮", "页面", "跳转", "点击", "弹窗", "对话框", "界面", "菜单"]
FLIP = re.compile(r"(变为|转为|变成|流转|进入|置于)")


def strip_chars(s, kill):
    return "".join(c for c in s if c not in kill)


def residual(s, dim, states, role):
    kill = set(dim + "".join(states) + (role or ""))
    return strip_chars(s.replace("状态", ""), kill).strip()


def scan(path, label):
    d = json.load(open(path, encoding="utf-8"))
    trs = d["state_and_flow"]["transitions"]
    hits, ui_hits, total_flip = [], [], 0
    for t in trs:
        dim = t.get("dimension") or ""
        states = [t.get("from") or "", t.get("to") or ""]
        role = t.get("role") or ""
        act = t.get("action") or ""
        for er in t.get("expected_results") or []:
            if not (dim in er and FLIP.search(er)):
                continue
            total_flip += 1
            # 取翻状态动词前的最后一个子句作触发短语
            m = re.search(r"([^，。；,;]*)[,，；;]" , er)
            trig = m.group(1) if m else ""
            r_trig, r_act = residual(trig, dim, states, role), residual(act, dim, states, role)
            ov = set(r_trig[i:i+2] for i in range(len(r_trig)-1)) & set(r_act[i:i+2] for i in range(len(r_act)-1))
            uw = [w for w in UI_WORDS if w in er]
            if uw:
                ui_hits.append((t["id"], act, er[:60], uw))
            elif trig and not ov:
                hits.append((t["id"], act, trig, er[:60]))
    print(f"== {label}: 翻状态句 {total_flip} 条")
    print(f"  触发词与 action 零重叠: {len(hits)}")
    for h in hits[:15]:
        print("   ", h[0], "| action:", h[1], "| 触发短语:", h[2], "| 句:", h[3])
    print(f"  含UI词: {len(ui_hits)}")
    for h in ui_hits[:10]:
        print("   ", h[0], "| action:", h[1], "| UI词:", h[3], "| 句:", h[2])


scan("pt15_structured.json", "pt15")
scan("PT017_structured.json", "PT017")
