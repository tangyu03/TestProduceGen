# -*- coding: utf-8 -*-
"""翻状态句手术 v2：泛化清洗（跨维度盲区补刀）。

v1 只清转换自身维度的翻状态句；成品端到端扫描发现两类漏网：
  ① op expected_results 里的翻状态句（27 句，含案发句「评价人员进行评价，
     评价状态变为评价中」）；
  ② 转换 ER 里的跨维度复述（PT017 T-054/T-063：任务转换 ER 复述载体元组）。
逐一验证：全部翻状态目标值均已被 (维度,to) 元组收录（含复合句次目标），
零独有信息 → 全线可清。

算法（同 v1 裁决）：句内定位「{文档维度词}+翻转动词」子句，截除至下个
，,。；；边界（、 属翻转声明延续，不断句），保留其余叙事；清空则删项。
op 清空不落标记（操作 ER 空合法，事实在转换元组）。默认预览，--apply 落盘。
"""
import ast, json, re, sys

FLIP_VERBS = r"(?:变为|转为|变成|置于|流转|进入)"
MARK_OP = ("；2026-12-17 第一性原理裁决：纯翻状态操作——翻状态断言由渲染期自"
           "关联转换元组合成（C35 禁手写），expected_results 置空")
DIMS = {
    "srs_data/pt_srsv15.py": [
        "发票状态", "实验室状态", "报名记录样品状态", "报名记录状态",
        "标准库状态", "样品状态", "缴费通知单状态", "评价状态",
        "费用状态", "项目状态", "预通知状态"],
    "srs_data/CASC-STEC-PT017.py": ["任务状态", "用户状态", "载体状态"],
}


def strip_flip(item, dims):
    """截除全部翻状态子句；返回 (新文本 or None, 是否变化)。"""
    spans = []
    for dm in sorted(dims, key=len, reverse=True):
        for m in re.finditer(re.escape(dm) + r"(?=" + FLIP_VERBS + r")", item):
            start = m.start()
            nxt = re.search(r"[，,。；;]", item[m.end():])
            end = m.end() + nxt.start() if nxt else len(item)
            spans.append((start, end))
    if not spans:
        return item, False
    for s, e in sorted(set(spans), reverse=True):
        item = item[:s] + item[e:]
    new = item.strip("，,。；; ")
    return (new, True) if new else (None, True)


def surgery(path, apply):
    dims = DIMS[path]
    src_b = open(path, "rb").read()          # 字节域：ast col 本就是 UTF-8 字节列
    tree = ast.parse(src_b.decode("utf-8"))
    lines = src_b.splitlines(keepends=True)

    def offset(lineno, col):
        return sum(len(l) for l in lines[:lineno - 1]) + col

    reps = []  # (start, end, new_text, tag)
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue
        f = node.func
        fname = f.attr if isinstance(f, ast.Attribute) else \
            (f.id if isinstance(f, ast.Name) else "")
        if fname not in ("add_trans", "op"):
            continue
        kw = {k.arg: k.value for k in node.keywords if k.arg}
        ers_node = kw.get("expected_results")
        if not isinstance(ers_node, ast.List):
            continue
        tid = kw.get("tid")
        tid = tid.value if isinstance(tid, ast.Constant) else \
            (kw.get("name").value if isinstance(kw.get("name"), ast.Constant) else "?")
        items = [n.value for n in ers_node.elts
                 if isinstance(n, ast.Constant) and isinstance(n.value, str)]
        new_items, changed = [], False
        for it in items:
            ni, ch = strip_flip(it, dims)
            if ch:
                changed = True
                print(f"  {tid}: {'DROP' if ni is None else 'STRIP'} [{it}]"
                      + ("" if ni is None else f" -> [{ni}]"))
            if ni:
                new_items.append(ni)
        if not changed and not (fname == "op" and not new_items):
            continue
        if changed:
            new_text = "[" + ", ".join(json.dumps(x, ensure_ascii=False)
                                       for x in new_items) + "]"
            start = offset(ers_node.lineno, ers_node.col_offset)
            end = offset(ers_node.end_lineno, ers_node.end_col_offset)
            reps.append((start, end, new_text, f"{fname}:{tid}"))
        # 清空 op 落 doctrine 标记（builders 契约放行凭据，防意外空置）；幂等防双标
        if fname == "op" and not new_items:
            note_node = kw.get("note")
            cmt = None                                   # (node, old_value)
            if isinstance(note_node, ast.Call):
                for k in note_node.keywords:
                    if k.arg == "comment" and isinstance(k.value, ast.Constant):
                        cmt = (k.value, k.value.value)
                        break
            elif isinstance(note_node, ast.Dict):
                for k, v in zip(note_node.keys, note_node.values):
                    if isinstance(k, ast.Constant) and k.value == "comment" \
                            and isinstance(v, ast.Constant):
                        cmt = (v, v.value)
                        break
            assert cmt is not None, f"{tid}: 清空 op 的 note 无 comment 形参，需手工落标记"
            if MARK_OP in cmt[1]:
                continue
            node_s = offset(cmt[0].lineno, cmt[0].col_offset)
            node_e = offset(cmt[0].end_lineno, cmt[0].end_col_offset)
            reps.append((node_s, node_e,
                         json.dumps(cmt[1] + MARK_OP, ensure_ascii=False),
                         f"{fname}:{tid}:标记"))

    print(f"== {path}: 变更 {len(reps)} 处")
    if apply and reps:
        for start, end, new_text, _ in sorted(reps, reverse=True):
            src_b = src_b[:start] + new_text.encode("utf-8") + src_b[end:]
        open(path, "wb").write(src_b)
        print("  已写盘")
    return len(reps)


if __name__ == "__main__":
    apply = "--apply" in sys.argv
    n1 = surgery("srs_data/pt_srsv15.py", apply)
    n2 = surgery("srs_data/CASC-STEC-PT017.py", apply)
    print(f"合计 {n1 + n2} 处{'已落盘' if apply else '（预览）'}")
