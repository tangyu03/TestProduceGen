"""Probe: Then grounding vs model text corpus — distribution of bigram overlap,
list Thens below thresholds, to calibrate V13 before writing the check."""
import json, re, sys, collections

model_name = sys.argv[1] if len(sys.argv) > 1 else "PT017"
m = json.load(open(f"{model_name}_coverage_obligations.json", encoding="utf-8"))
out = json.load(open(f"{model_name}_output.json", encoding="utf-8"))

PUNCT = re.compile(r"[\s，。；：、,.;:!！?？（）()\[\]【】'\"“”‘’<>《》\-—_/\\|·]")


def norm(s):
    return PUNCT.sub("", str(s or ""))


def bigrams(s):
    return {s[i:i + 2] for i in range(len(s) - 1)} if len(s) > 1 else {s}


# ---- corpus per obligation id
ob_text = {}
for t in m.get("transition_obligations") or []:
    parts = [t.get("action"), t.get("to"), t.get("from")]
    parts += t.get("expected_results") or []
    parts += [p.get("text") for p in (t.get("preconditions") or []) if isinstance(p, dict)]
    parts += (t.get("side_effects") or []) if isinstance(t.get("side_effects"), list) else []
    ob_text[t["id"]] = norm("".join(str(x) for x in parts if x))
for e in m.get("entity_obligations") or []:
    parts = [e.get("operation_name"), e.get("description")] + (e.get("expected_results") or [])
    ob_text[e["id"]] = norm("".join(str(x) for x in parts if x))
for c in m.get("constraint_obligations") or []:
    parts = [c.get("description"), c.get("reason"), c.get("from"), c.get("to")]
    ob_text[c["id"]] = norm("".join(str(x) for x in parts if x))
for c in m.get("cross_entity_obligations") or []:
    parts = [c.get("trigger"), c.get("desc"), c.get("dependent_condition"), c.get("enabler_state")]
    ob_text[c["id"]] = norm("".join(str(x) for x in parts if x))
state_info = m["_context"].get("state_info") or {}
entity_details = {d["id"]: d for d in m["_context"].get("entity_details") or []}
field_text = {}
for k, f in (m["_context"].get("field_registry") or {}).items():
    field_text[k] = norm("".join([str(f.get("name"))] + [str(v) for v in (f.get("values") or [])]))

# ---- Then core extraction
WRAP = [
    re.compile(r"^(?:操作被拒绝|系统拒绝(?:该)?操作|操作失败|提交被拒绝)(?:并|且)?(?:提示|显示|给出)?[：:]?"),
    re.compile(r"^校验失败[，,]?\s*提示['‘]?"),
    re.compile(r"^(?:提示|显示|系统提示)[：:]"),
    re.compile(r"^状态转换为"),
]
TAIL = [re.compile(r"[（(]\s*(?:BR|XC|CO|RO|T|EO)[^）)]*[）)]\s*$"), re.compile(r"['’]$")]


def core(exp):
    s = str(exp or "").strip()
    for r in WRAP:
        s = r.sub("", s, count=1)
    for r in TAIL:
        s = r.sub("", s).strip()
    return s


dist = collections.Counter()
low = []
kinds = collections.Counter()
for p in out["procedures"]:
    ids = list(p.get("source_ids") or [])
    for key in ("embedded_brs", "gated_transition_ids", "rule_op_refs"):
        v = p.get(key) or []
        ids += [x if isinstance(x, str) else (x.get("id") if isinstance(x, dict) else "") for x in v]
    for t in p.get("thens") or []:
        for key in ("br_refs", "cross_refs"):
            ids += [x for x in (t.get(key) or []) if isinstance(x, str)]
    ids = [i for i in ids if i]
    ent = (p.get("entity") or "").split(".")[0]
    tgt_ent = ent
    # FIELD-VAL-<实体名> 伪 id：语料 = 该实体属性描述
    attr_txt = ""
    for i in ids:
        if i.startswith("FIELD-VAL-"):
            zh = i[len("FIELD-VAL-"):]
            for eid, d in entity_details.items():
                if d.get("name") == zh or eid == zh:
                    attr_txt += norm("".join(f"{a.get('name')}{a.get('desc')}" for a in (d.get("attributes") or [])))
            for k, ftxt in field_text.items():
                if k.split(".")[-1] and norm(k.split(".")[-1]) in norm(zh):
                    attr_txt += ftxt
    corpus = "".join(ob_text.get(i, "") for i in ids if not i.startswith("FIELD-VAL-")) + attr_txt
    # states of target entity as corpus for state thens
    states_txt = ""
    for eid, info in state_info.items():
        if eid == tgt_ent or info.get("entity_name") == tgt_ent:
            for d in info.get("dimensions") or []:
                states_txt += "".join(d.get("states") or [])
    corpus_full = corpus + states_txt + norm(p.get("title") or "") + norm((p.get("when") or {}).get("action") or "")
    for t in p.get("thens") or []:
        if t.get("pending_observable"):
            kinds["pending"] += 1
            continue
        c = core(t.get("expectation"))
        kinds[t.get("kind")] += 1
        if t.get("kind") == "state":
            m1 = re.match(r"^状态流转[：:]?(\S+?)→(\S+)$", c)
            m2 = re.match(r"^状态(?:仍为|保持为|保持|为|变更为|转换为)?(\S+)$", c)
            tids = [i for i in ids if i.startswith("T-")]
            trs = [tt for tt in (m.get("transition_obligations") or []) if tt["id"] in tids]
            ok = False
            if m1:
                ok = any(tt.get("from") == m1.group(1) and tt.get("to") == m1.group(2) for tt in trs)
            elif m2:
                st = m2.group(1)
                ok = any(tt.get("to") == st or tt.get("from") == st for tt in trs) or st in states_txt
            if ok:
                dist["state_ok"] += 1
                continue
            dist["state_BAD"] += 1
            low.append((p["temp_id"], "state", t.get("expectation"), "STATE_BAD", tids))
            continue
        if not c:
            dist["empty"] += 1
            low.append((p["temp_id"], t.get("kind"), t.get("expectation"), "EMPTY", ids[:4]))
            continue
        cn = norm(c)
        if cn and cn in corpus_full:
            dist["contain"] += 1
            continue
        bg = bigrams(cn)
        cb = bigrams(corpus_full)
        cov = len(bg & cb) / max(len(bg), 1)
        b = round(cov, 1)
        dist[b] += 1
        if cov < 0.9:
            low.append((p["temp_id"], t.get("kind"), t.get("expectation"), round(cov, 2), ids[:4], sorted(bg - cb)[:12]))

print(model_name, "kinds:", dict(kinds))
print("dist:", sorted(dist.items(), key=lambda kv: str(kv[0])))
print("low (<0.9):", len(low))
for row in low[:80]:
    print("  ", row)
