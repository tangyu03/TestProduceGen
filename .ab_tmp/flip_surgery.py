# -*- coding: utf-8 -*-
"""翻状态句 ast 手术：转换 expected_results 清洗（2026-12-17 第一性原理裁决）。

裁决：翻状态断言 = action/from/to 元组的冗余副本，由渲染期机械合成；
散文复述必然漂移（t60「提交评价」案）。builder 存量清除 + S1 跳过 + C35 禁手写。

算法：句内按 ；分段；翻状态段在「{维度}状态?+翻转动词」处截断保留前缀叙事，
纯翻状态段整删；残句保留（零信息损失）。空列表合法（元组外结果本可为空）。
默认只打印计划；--apply 落盘 builder。
"""
import ast, json, re, sys

FLIP_RE = re.compile(r"(变为|转为|变成|流转|进入|置于)")
TAIL_STRIP = "，,；;后"


def flip_start(seg, dim):
    m = re.search(re.escape(dim) + r"(?=" + FLIP_RE.pattern + r")", seg)
    if m:
        return m.start()
    m = FLIP_RE.search(seg)
    if m:
        s = m.start()
        while s > 0 and seg[s - 2:s] == "状态":
            s -= 2
        return s
    return -1


def clean_item(item, dim):
    """返回 (new_item or None, reason)。dim 为空不判翻。"""
    if not dim or dim not in item or not FLIP_RE.search(item):
        return item, "keep"
    segs = re.split(r"([；;])", item)
    out = ""
    for i in range(0, len(segs), 2):
        txt, sep = segs[i], (segs[i + 1] if i + 1 < len(segs) else "")
        if dim in txt and FLIP_RE.search(txt):
            st = flip_start(txt, dim)
            if st < 0:
                continue
            txt = txt[:st].rstrip(TAIL_STRIP)
            if not txt:
                continue
        out += txt + sep
    new = out.rstrip(TAIL_STRIP)
    return (new, "strip-flip") if new else (None, "drop")


def surgery(path, apply):
    src_b = open(path, "rb").read()          # 字节域：ast col_offset 本就是 UTF-8 字节列
    tree = ast.parse(src_b.decode("utf-8"))
    lines = src_b.splitlines(keepends=True)

    def offset(lineno, col):
        return sum(len(l) for l in lines[:lineno - 1]) + col

    FLIP_MARK = ("；2026-12-17 第一性原理裁决：翻状态句已清——翻状态断言由渲染期自"
                 " action/from/to 合成（C35 禁手写），本转换无元组外结果，"
                 "expected_results 置空")
    reps = []  # (start, end, new_text, tid)
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue
        f = node.func
        fname = f.attr if isinstance(f, ast.Attribute) else (f.id if isinstance(f, ast.Name) else "")
        if fname != "add_trans":
            continue
        kw = {k.arg: k.value for k in node.keywords if k.arg}
        if "expected_results" not in kw:
            continue
        dim = kw.get("dimension").value if isinstance(kw.get("dimension"), ast.Constant) else ""
        tid = kw.get("tid").value if isinstance(kw.get("tid"), ast.Constant) else "?"
        ers_node = kw["expected_results"]
        if not isinstance(ers_node, ast.List):
            continue
        items = [n.value for n in ers_node.elts
                 if isinstance(n, ast.Constant) and isinstance(n.value, str)]
        new_items, changed = [], False
        for it in items:
            ni, why = clean_item(it, dim)
            if ni is None:
                changed = True
                print(f"  {tid}: DROP  [{it}]")
            elif ni != it:
                changed = True
                print(f"  {tid}: STRIP [{it}] -> [{ni}]")
            if ni:
                new_items.append(ni)
        if not changed:
            continue
        new_text = "[" + ", ".join(json.dumps(x, ensure_ascii=False) for x in new_items) + "]"
        start, end = offset(ers_node.lineno, ers_node.col_offset), offset(ers_node.end_lineno, ers_node.end_col_offset)
        reps.append((start, end, new_text, tid))
        if not new_items:
            note_node = kw.get("note")
            marked = False
            if isinstance(note_node, ast.Dict):
                for k, v in zip(note_node.keys, note_node.values):
                    if isinstance(k, ast.Constant) and k.value == "comment" \
                            and isinstance(v, ast.Constant) and isinstance(v.value, str):
                        cs, ce = offset(v.lineno, v.col_offset), offset(v.end_lineno, v.end_col_offset)
                        reps.append((cs, ce, json.dumps(v.value + FLIP_MARK, ensure_ascii=False), tid))
                        marked = True
            print(f"  ==> {tid} expected_results 清空" + ("" if marked else "（note 结构异常，标记未落）"))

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
