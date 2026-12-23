"""审查扫描：对生成的用例 JSON 做结构/语义机械对账，输出按类别分组的疑点清单。

用法: python -X utf8 .ab_tmp/review_scan.py pt15 PT017
"""
import collections
import json
import re
import sys

PLACEHOLDER_RE = re.compile(r"[{}]|None|TBD|XXX|待定|未知|nan")
NAV_RE = re.compile(r"^导航至.+页面$")
STATE_TO_RE = re.compile(r"(?:状态转换为|流转为|由.+?流转为|变更为|变为|转换为)\s*(.+)$")


def scan(prefix: str) -> None:
    out = json.load(open(f"{prefix}_output.json", encoding="utf-8"))
    model = json.load(open(f"{prefix}_coverage_obligations.json", encoding="utf-8"))
    procs = out["procedures"]
    tos = {t["id"]: t for t in model["transition_obligations"]}
    si = model["_context"]["state_info"]
    valid = {}
    for _code, v in si.items():
        for d in v["dimensions"]:
            valid[(v["entity_name"], d["dimension_name"])] = set(d["states"])
    by_id = {}
    for p in procs:
        by_id.setdefault(re.sub(r"\.\d+$", "", p["temp_id"]), p)

    F = collections.defaultdict(list)

    def add(cat, pid, detail=""):
        F[cat].append(f"{pid}: {detail}")

    def texts(p):
        yield p.get("title") or ""
        yield p.get("post_state") or ""
        for g in p.get("givens") or []:
            yield g.get("description") or ""
            yield g.get("state") or ""
        w = p.get("when") or {}
        yield w.get("event") or ""
        yield w.get("action") or ""
        for t in p.get("thens") or []:
            yield t.get("expectation") or ""
        for h in p.get("operation_hints") or []:
            yield h

    # ---- 去重键 ----
    def dup_key(p):
        g = tuple(sorted((x.get("target"), x.get("state"), x.get("given_type")) for x in p.get("givens") or []))
        w = p.get("when") or {}
        th = tuple(sorted(re.sub(r"\s", "", t.get("expectation") or "") for t in p.get("thens") or []))
        return (g, w.get("event"), w.get("action"), th)

    def when_key(p):
        w = p.get("when") or {}
        th = tuple(sorted(re.sub(r"\s", "", t.get("expectation") or "") for t in p.get("thens") or []))
        return (w.get("event"), w.get("action"), th)

    dup_groups = collections.defaultdict(list)
    near_groups = collections.defaultdict(list)
    for p in procs:
        dup_groups[dup_key(p)].append(p["temp_id"])
        near_groups[when_key(p)].append(p["temp_id"])

    for k, ids in dup_groups.items():
        if len(ids) > 1:
            F["dup_exact"].append("、".join(ids))
    for k, ids in near_groups.items():
        if len(ids) > 1:
            F["near_dup_same_when_then"].append("、".join(ids))

    for p in procs:
        pid = p["temp_id"]
        givens = p.get("givens") or []
        thens = p.get("thens") or []
        w = p.get("when") or {}
        hints = p.get("operation_hints") or []
        ent, dim = p.get("entity"), p.get("dimension")

        # A. 空子句
        if not givens:
            add("A.empty_givens", pid)
        if not thens:
            add("A.empty_thens", pid)
        if not (w.get("event") or w.get("action")):
            add("A.empty_when", pid)
        if not hints:
            add("A.empty_hints", pid, w.get("event", ""))
        if all(t.get("subsumed") for t in thens) and thens:
            add("A.all_thens_subsumed", pid)

        # B. 占位符泄漏
        for txt in texts(p):
            if PLACEHOLDER_RE.search(txt):
                add("B.placeholder", pid, txt[:80])
                break

        # C. 转换一致性：Given 入口态 vs TO.from；Then vs TO.to
        t_sources = [s for s in p.get("source_ids") or [] if s in tos]
        given_dims = {}
        for g in givens:
            tgt = g.get("target") or ""
            if "." in tgt:
                e, d = tgt.rsplit(".", 1)
                given_dims.setdefault((e, d), set()).add(g.get("state"))
        for sid in t_sources:
            to = tos[sid]
            key = (to["entity"], to["dimension"])
            # entity code -> name
            ename = si.get(to["entity"], {}).get("entity_name", to["entity"])
            key = (ename, to["dimension"])
            frm = to.get("from")
            states = given_dims.get(key, set())
            if frm is None:
                if states and "(初始)" not in states:
                    add("C.birth_given_not_initial", pid, f"{sid} from=None given={sorted(states)}")
            else:
                if states and frm not in states:
                    add("C.given_not_from", pid, f"{sid} from={frm} given={sorted(states)}")
                if not states:
                    add("C.given_dim_missing", pid, f"{sid} dim={key} givens={[g.get('target') for g in givens]}")
            to_state = to.get("to")
            if to_state:
                joined = " ".join((t.get("expectation") or "") for t in thens)
                if to_state not in joined:
                    add("C.then_not_to", pid, f"{sid} to={to_state} thens={[t.get('expectation') for t in thens][:4]}")

        # D. 非法状态值
        for g in givens:
            tgt = g.get("target") or ""
            st = g.get("state") or ""
            if g.get("given_type") in ("branch", "rule", "rule_noise", "field_data", "flow", "restatement", "constraint"):
                continue
            if st in ("", "(初始)", "存在"):
                continue
            if "." in tgt:
                e, d = tgt.rsplit(".", 1)
                vs = valid.get((e, d))
                if vs is not None and st not in vs:
                    add("D.given_state_invalid", pid, f"{tgt} = {st}")
        for t in thens:
            exp = t.get("expectation") or ""
            m = STATE_TO_RE.search(exp)
            if m and "." in (t.get("target") or ""):
                e, d = t["target"].rsplit(".", 1)
                vs = valid.get((e, d))
                if vs is not None:
                    cand = m.group(1).strip().rstrip("。")
                    if cand and cand not in vs and not any(cand.startswith(s) for s in vs):
                        add("D.then_state_invalid", pid, f"{t['target']} ~ {exp[:60]}")

        # G. 标题
        title = p.get("title") or ""
        if re.match(r"^初始状态[下时]", title):
            add("G.title_fallback_initial", pid, title[:60])
        if w.get("action") and w["action"] not in title and (w.get("event") or "") not in title:
            add("G.title_missing_action", pid, f"title={title[:50]} action={w['action']}")
        if len(title) > 70:
            add("G.title_long", pid, f"{len(title)} {title[:50]}")
        if "验证验证" in title or "的的" in title:
            add("G.title_doubled", pid, title[:60])

        # H. 执行者
        if not w.get("actor"):
            add("H.actor_missing", pid, w.get("event", ""))

        # I. Then 可观测性
        br_thens = [t for t in thens if t.get("br_refs")]
        if br_thens and all(re.search(r"不触发|不执行|无变化|保持", t.get("expectation") or "") for t in br_thens):
            add("I.br_then_only_negative", pid, " | ".join(t.get("expectation", "")[:50] for t in br_thens))
        if thens and all((t.get("kind") == "state") for t in thens if not t.get("subsumed")):
            add("I.only_state_thens", pid, " | ".join(t.get("expectation", "")[:40] for t in thens))
        if len(thens) > 7:
            add("I.thens_overloaded", pid, str(len(thens)))

        # J. 相位 vs 依赖
        ph = (p.get("_S2_fields") or {}).get("phase", 0)
        deps = (p.get("_S3_fields") or {}).get("dependencies") or []
        for d in deps:
            base = re.sub(r"\.\d+$", "", d)
            q = by_id.get(base)
            if q is None:
                add("K.dep_missing", pid, d)
                continue
            if base == re.sub(r"\.\d+$", "", pid):
                add("K.dep_self", pid, d)
            qph = (q.get("_S2_fields") or {}).get("phase", 0)
            if qph > ph:
                add("J.dep_phase_after", pid, f"dep={d} phase={qph} > self={ph}")

        # L. 跨实体 Then 未在 Given/When 引入
        introduced = {ent}
        for g in givens:
            tgt = g.get("target") or ""
            if tgt:
                introduced.add(tgt.rsplit(".", 1)[0] if "." in tgt else tgt)
        wt = w.get("target") or ""
        if wt:
            introduced.add(wt.rsplit(".", 1)[0] if "." in wt else wt)
        for t in thens:
            tgt = t.get("target") or ""
            if not tgt:
                continue
            te = tgt.rsplit(".", 1)[0] if "." in tgt else tgt
            if te not in introduced and not any(te in (g.get("description") or "") for g in givens) \
                    and te not in (w.get("event") or "") + (w.get("action") or ""):
                add("L.then_entity_unintroduced", pid, f"{tgt} :: {t.get('expectation', '')[:50]}")

        # M. 空转：Given 态 == Then 目标态
        for g in givens:
            st = g.get("state")
            tgt = g.get("target")
            for t in thens:
                if st and tgt and t.get("target") == tgt and re.fullmatch(rf"(?:状态转换为|流转为)\s*{re.escape(st)}", (t.get("expectation") or "").strip()):
                    add("M.noop_transition", pid, f"{tgt} given={st} then={t.get('expectation')}")

        # N. 时间敏感
        tc = p.get("time_control")
        ts_flag = any("time_sensitive" in (tos[s].get("risk_traits") or []) for s in t_sources)
        if ts_flag and not tc:
            add("N.time_sensitive_no_time_control", pid, ",".join(t_sources))
        if tc and not ts_flag and "超时" not in (w.get("event") or "") + (w.get("action") or ""):
            add("N.time_control_without_trait", pid, json.dumps(tc, ensure_ascii=False)[:60])

        # O. When 步骤单薄（只有导航）
        if hints and all(NAV_RE.match(h) for h in hints):
            add("O.when_nav_only", pid, w.get("event", ""))

        # S. 状态 Given 无描述
        for g in givens:
            if g.get("given_type") == "state" and not (g.get("description") or "") and g.get("state") not in ("(初始)", "存在", ""):
                add("S.given_no_desc", pid, f"{g.get('target')}={g.get('state')}")

    # ---- 渲染 md 对账 ----
    md = open(f"{prefix}_output.md", encoding="utf-8").read()
    blocks = re.split(r"^### ", md, flags=re.M)[1:]
    for b in blocks:
        pid = b.split("：", 1)[0].strip()
        if "**Given**" not in b:
            add("R.md_no_given", pid)
        if "**When**" not in b:
            add("R.md_no_when", pid)
        if "**Then**" not in b:
            add("R.md_no_then", pid)
        if "业务定位：—" in b:
            add("R.md_type_dash", pid)
        if "状态 = (初始)" in b or "None" in b:
            add("R.md_sentinel_leak", pid)

    print("=" * 20, prefix, len(procs), "cases", "=" * 20)
    print("type_label:", collections.Counter((p.get("_S2_fields") or {}).get("type_label") for p in procs))
    print("actor:", collections.Counter((p.get("when") or {}).get("actor") for p in procs).most_common(12))
    print("phase:", sorted(collections.Counter((p.get("_S2_fields") or {}).get("phase_name") for p in procs).items()))
    print("thens/case:", collections.Counter(len(p.get("thens") or []) for p in procs))
    print("givens/case:", collections.Counter(len(p.get("givens") or []) for p in procs))
    print("hints/case:", collections.Counter(len(p.get("operation_hints") or []) for p in procs))
    print("given_type:", collections.Counter(g.get("given_type") for p in procs for g in p.get("givens") or []))
    print("multi-source:", sum(1 for p in procs if len(p.get("source_ids") or []) > 1),
          "non-T sources:", collections.Counter(s.split("-")[0] if not s.startswith("T-") else "T" for p in procs for s in p.get("source_ids") or []))
    print()
    for cat in sorted(F):
        print(f"[{cat}] n={len(F[cat])}")
        for line in F[cat][:8]:
            print("    ", line)
        if len(F[cat]) > 8:
            print(f"     ... +{len(F[cat]) - 8} more")


for pre in sys.argv[1:]:
    scan(pre)
