# -*- coding: utf-8 -*-
"""splice 损伤原地复原——术中 offset() 把 ast 字节 col 当字符位导致的错位拼接逆转。

损伤机理：ER/注释节点被 [true_start+L, true_end+L') 错位替换（L=行前中文 UTF-8
字节超额，L'=L+节点内字节超额），吞掉 traits/direction 乃至下一调用头部
（t06 注释吞约 480 字符吃掉 t07 头部+前置+ER 行）。

复原算法：按 HEAD 调用序锁步扫描损坏文件——
  · 非站点节点： intact 校验后推进游标；
  · 站点节点： L 由行前缀字节超额确定性求出 → N 起点 = node_start+L →
    resume = node_start+L+len(N)（错位拼接的确定性边界）→ 回拼
    node_orig + H[h_ge:h_ge+L']；
  · 被前序尾部覆盖（consumed）的站点整体跳过。
真值：ER = <doc>_structured.json（逐字透传已验证）；t06 注释（会话重锚+标记位
双改）从术中 N 剥 FLIP_MARK 反解；其余注释 = HEAD。默认预览，--apply 落盘。
"""
import ast, json, re, subprocess, sys

FLIP_MARK = ("；2026-12-17 第一性原理裁决：翻状态句已清——翻状态断言由渲染期自"
             " action/from/to 合成（C35 禁手写），本转换无元组外结果，"
             "expected_results 置空")
FLIP_RE = re.compile(r"(变为|转为|变成|流转|进入|置于)")
TAIL_STRIP = "，,；;后"


def excess(s):
    return len(s.encode("utf-8")) - len(s)


def norm(v):
    return "None" if v in (None, "None") else v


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
    if not dim or dim not in item or not FLIP_RE.search(item):
        return item, "keep"
    segs = re.split(r"([；;])", item)
    out = ""
    for i in range(0, len(segs), 2):
        txt = segs[i]
        sep = segs[i + 1] if i + 1 < len(segs) else ""
        if dim in txt and FLIP_RE.search(txt):
            st = flip_start(txt, dim)
            if st < 0:
                continue
            txt = txt[:st].rstrip(TAIL_STRIP)
            if not txt:
                continue
        out += txt + sep
    new = out.rstrip(TAIL_STRIP)
    return (new, "strip") if new else (None, "drop")


def clean_ers(items, dim):
    new, changed = [], False
    for it in items:
        ni, _ = clean_item(it, dim)
        if ni != it:
            changed = True
        if ni:
            new.append(ni)
    return new, changed


def byte2char(line, bcol):
    acc = 0
    for i, ch in enumerate(line):
        if acc >= bcol:
            return i
        acc += len(ch.encode("utf-8"))
    return len(line)


def parse_calls(h):
    """HEAD 解析 → 按文件序的调用清单（ER/comment 节点 char 域跨度 + 值）"""
    tree = ast.parse(h)
    lines = h.splitlines(keepends=True)
    starts = [0]
    for l in lines:
        starts.append(starts[-1] + len(l))

    def P(lineno, bcol):
        return starts[lineno - 1] + byte2char(lines[lineno - 1].rstrip("\r\n"), bcol)

    calls = []
    for node in ast.walk(tree):
        if not (isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)
                and node.func.attr == "add_trans"):
            continue
        kw = {k.arg: k.value for k in node.keywords if k.arg}
        ent = kw["entity"].value
        dim = kw["dimension"].value
        frm = kw["frm"].value if isinstance(kw.get("frm"), ast.Constant) else None
        to = kw["to"].value
        act = kw["action"].value
        er = kw.get("expected_results")
        er_span = er_vals = None
        if isinstance(er, ast.List):
            er_span = (P(er.lineno, er.col_offset), P(er.end_lineno, er.end_col_offset))
            er_vals = [n.value for n in er.elts if isinstance(n, ast.Constant)]
        cmt_span = cmt_val = None
        note = kw.get("note")
        if isinstance(note, ast.Dict):
            for k, v in zip(note.keys, note.values):
                if isinstance(k, ast.Constant) and k.value == "comment" \
                        and isinstance(v, ast.Constant):
                    cmt_span = (P(v.lineno, v.col_offset), P(v.end_lineno, v.end_col_offset))
                    cmt_val = v.value
        calls.append({
            "tid": kw["tid"].value, "key": (ent, dim, norm(frm), to, act),
            "dim": dim, "lineno": node.lineno,
            "er_span": er_span, "er_vals": er_vals,
            "cmt_span": cmt_span, "cmt_val": cmt_val,
        })
    calls.sort(key=lambda c: c["lineno"])
    return calls


def json_truth(json_path):
    d = json.load(open(json_path, encoding="utf-8"))
    q = {}
    for x in d["state_and_flow"]["transitions"]:
        key = (x["entity"], x["dimension"], norm(x.get("from")), x["to"], x["action"])
        q.setdefault(key, []).append(x["expected_results"])
    return q


def measure_tail(c, h, h_ge, resume, tid=""):
    """实测吞尾长度 X：resume 后的存活原文片段到 HEAD 延续区反查（取首匹配，吞尾有界）。"""
    cont = h[h_ge:]
    for flen in (200, 120, 80, 60, 300):
        frag = c[resume:resume + flen]
        if len(frag) < 40:
            break
        x = cont.find(frag)
        if 0 <= x <= 2000:
            return x
    raise SystemExit(f"{tid}: 吞尾反查失败 frag={c[resume:resume+60]!r}")


def restore(path, json_path, apply, key_overrides=None, er_exceptions=(),
            cmt_exceptions=()):
    c = open(path, encoding="utf-8", newline="").read().replace("\r\n", "\n")
    h = subprocess.run(["git", "show", "HEAD:" + path],
                       capture_output=True).stdout.decode("utf-8").replace("\r\n", "\n")
    calls = parse_calls(h)
    queue = json_truth(json_path)

    # 真值装配：ER 用 JSON（元组队列按序消费），并断言与 HEAD 逐字一致（例外见 er_exceptions）
    TRUTH_ER_EXCEPTIONS = set(er_exceptions)
    # 会话合法改动不在 HEAD 的元组键（pt15: t06 重锚改了 action）
    LEGIT_KEY_OVERRIDES = key_overrides or {}
    for call in calls:
        if call["tid"] in LEGIT_KEY_OVERRIDES:
            call["key"] = LEGIT_KEY_OVERRIDES[call["tid"]]
        got = queue.get(call["key"], [])
        if not got:
            raise SystemExit(f"[{path}] JSON 无匹配元组: {call['tid']} {call['key']}")
        call["truth_ers"] = got.pop(0)
        if call["tid"] not in TRUTH_ER_EXCEPTIONS:
            if json.dumps(call["truth_ers"], ensure_ascii=False) != \
                    json.dumps(call["er_vals"], ensure_ascii=False):
                raise SystemExit(f"[{path}] {call['tid']} JSON≠HEAD ER，需人工核对")

    # 站点判定
    leftovers = {k: len(v) for k, v in queue.items() if v}
    assert not leftovers, f"JSON 队列未清空: {leftovers}"
    for call in calls:
        call["new_ers"], call["er_changed"] = clean_ers(call["truth_ers"], call["dim"])
        call["emptied"] = call["er_changed"] and not call["new_ers"]

    # C 侧复原
    edits = []           # (c_start, c_end, replacement)
    cursor = 0
    covered_h = -1       # 已被前序 T 覆盖的 H 位置（前序站点吞尾终点）
    last_tail = ""       # 最近一次复原的吞尾文本（pending，tid 上下文可能只在此）
    n_er, n_cmt, n_skip = 0, 0, 0

    for call in calls:
        # —— ER 节点 ——
        if call["er_span"]:
            h_gs, h_ge = call["er_span"]
            node_orig = json.dumps(call["truth_ers"], ensure_ascii=False)
            assert "\n" not in node_orig, f"{call['tid']}: 多行 ER 未支持"
            if h_gs < covered_h:
                n_skip += 1                    # 节点（全部/部分）已被前序尾部复原
            elif not call["er_changed"]:
                p = c.find(node_orig, cursor)
                assert p >= cursor, f"{call['tid']}: intact ER 未找到"
                assert c.rfind(f'tid="{call["tid"]}"', max(cursor, p - 3000), p) >= 0 \
                    or call["tid"] in last_tail, \
                    f"{call['tid']}: intact ER 缺 tid 上下文（疑似误配）"
                cursor = p + len(node_orig)
            else:
                N = "[" + ", ".join(json.dumps(x, ensure_ascii=False)
                                    for x in call["new_ers"]) + "]"
                p = cursor
                while True:
                    p = c.find("expected_results=", p)
                    assert p >= 0, f"{call['tid']}: ER 锚耗尽"
                    ns = p + len("expected_results=")
                    line_start = c.rfind("\n", 0, ns) + 1
                    L = excess(c[line_start:ns])
                    if c[ns:ns + L] == node_orig[:L] and c[ns + L:ns + L + len(N)] == N:
                        break
                    p = ns                     # 候选不匹配（op 等），继续扫
                resume = ns + L + len(N)
                X = measure_tail(c, h, h_ge, resume, call["tid"])
                edits.append((ns, resume, node_orig + h[h_ge:h_ge + X]))
                cursor = resume
                covered_h = max(covered_h, h_ge + X)
                last_tail = h[h_ge:h_ge + X]
                n_er += 1
                print(f"  {call['tid']}: ER 复原 (L={L}, 实测吞尾{X}字符)")
        # —— 注释节点（仅清空标记位）——
        if call["cmt_span"] and call["emptied"]:
            h_gs, h_ge = call["cmt_span"]
            if h_gs < covered_h:
                n_skip += 1
            else:
                p = cursor
                while True:
                    p = c.find('"comment": ', p)
                    assert p >= 0, f"{call['tid']}: 注释锚耗尽"
                    ns = p + len('"comment": ')
                    line_start = c.rfind("\n", 0, ns) + 1
                    L = excess(c[line_start:ns])
                    N_start = ns + L
                    if c[N_start:N_start + 1] != '"':
                        p = ns
                        continue
                    mark_end = c.find('expected_results 置空"', N_start)
                    if mark_end < 0 or mark_end - N_start > 6000:
                        p = ns
                        continue
                    N_text = c[N_start:mark_end + len('expected_results 置空"')]
                    try:
                        value = json.loads(N_text)
                    except Exception:
                        p = ns
                        continue
                    if not value.endswith(FLIP_MARK):
                        p = ns
                        continue
                    break
                comment_orig = value[:-len(FLIP_MARK)]
                node_orig = json.dumps(comment_orig, ensure_ascii=False)
                assert "\n" not in node_orig, f"{call['tid']}: 多行注释未支持"
                if call["tid"] not in cmt_exceptions:
                    assert node_orig == json.dumps(call["cmt_val"], ensure_ascii=False), \
                        f"{call['tid']}: 反解注释≠HEAD，需人工核对"
                assert c[ns:ns + L] == node_orig[:L], \
                    f"{call['tid']}: 注释前缀不匹配 L={L}"
                resume = N_start + len(N_text)
                X = measure_tail(c, h, h_ge, resume, call["tid"])
                edits.append((ns, resume, node_orig + h[h_ge:h_ge + X]))
                cursor = resume
                covered_h = max(covered_h, h_ge + X)
                last_tail = h[h_ge:h_ge + X]
                n_cmt += 1
                print(f"  {call['tid']}: 注释复原 (L={L}, 实测吞尾{X}字符)")

    print(f"== {path}: ER 复原 {n_er}，注释复原 {n_cmt}，被覆盖跳过 {n_skip}，"
          f"游标 {cursor}/{len(c)}")
    if apply:
        for s, e, rep in sorted(edits, reverse=True):
            c = c[:s] + rep + c[e:]
        open(path, "w", encoding="utf-8", newline="").write(c)
        print("  已写盘")
    return len(edits)


if __name__ == "__main__":
    apply = "--apply" in sys.argv
    n1 = restore("srs_data/pt_srsv15.py", "pt15_structured.json", apply,
                 key_overrides={"t06": ("E-XM", "项目状态", "待开始", "进行中",
                                        "能力验证预通知")},
                 er_exceptions=("t60",), cmt_exceptions=("t06",))
    n2 = restore("srs_data/CASC-STEC-PT017.py", "PT017_structured.json", apply)
    print(f"合计 {n1 + n2} 处{'已落盘' if apply else '（预览）'}")
