# -*- coding: utf-8 -*-
"""翻状态句清洗方案生成器：clause 级手术，输出计划不落盘 builder"""
import json, re, sys

FLIP = re.compile(r"(变为|转为|变成|流转|进入|置于)")
SUFFIX = re.compile(r"(完成|完毕|通过|后)+$")


def segments(item):
    return re.split(r"([；;，,。])", item)


def is_flip(seg, dim):
    return dim in seg and FLIP.search(seg)


def clean_item(item, dim, action, role):
    """返回 (new_item or None, reason)"""
    if not is_flip(item, dim):
        return item, "keep"
    segs = segments(item)
    kept, out = [], ""
    for i in range(0, len(segs), 2):
        txt = segs[i]
        sep = segs[i + 1] if i + 1 < len(segs) else ""
        if is_flip(txt, dim):
            continue  # 翻状态子句丢弃
        out += txt + sep
    new = out.rstrip("；;，,。")
    if not new:
        return None, "drop-empty"
    # 触发复述残句：去掉 action/role/后缀 后为空 → 丢弃
    res = new.replace(action, "").replace(role or "\x00", "")
    res = SUFFIX.sub("", res).strip("，,；;后")
    if len(res) <= 1:
        return None, "drop-restate"
    return new, "strip-flip"


def scan(path, label):
    d = json.load(open(path, encoding="utf-8"))
    trs = d["state_and_flow"]["transitions"]
    plan, empties, changed = [], [], 0
    for t in trs:
        dim = t.get("dimension") or ""
        action = t.get("action") or ""
        role = t.get("role") or ""
        ers = t.get("expected_results") or []
        new_ers, reasons = [], []
        for er in ers:
            ni, why = clean_item(er, dim, action, role)
            reasons.append(f"{why}:{(er or '')[:30]}")
            if ni:
                new_ers.append(ni)
        if new_ers != ers:
            changed += 1
            plan.append((t["id"], action, ers, new_ers, reasons))
            if not new_ers:
                empties.append((t["id"], action))
    print(f"== {label}: 变更转换 {changed} 条，清空 {len(empties)} 条")
    for tid, action, old, new, reasons in plan:
        print(f"  {tid} [{action}]")
        for o, n, r in zip(old, new + ["<DROPPED>"] * len(old), reasons):
            mark = "  =" if o == n else "  ->"
            print(f"    {mark} [{r}] {o[:55]}")
            if o != n and n != "<DROPPED>":
                print(f"        新: {n[:55]}")
        if not new:
            print("    ==> expected_results 清空")
    print(f"  清空清单: {[e[0] for e in empties]}")


scan("pt15_structured.json", "pt15")
print()
scan("PT017_structured.json", "PT017")
