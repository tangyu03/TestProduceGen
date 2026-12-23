"""Print rule-kind cases compactly: python -X utf8 .ab_tmp/rule_cases.py PT017 [pt15 ...]"""
import json
import sys

for pre in sys.argv[1:]:
    out = json.load(open(f"{pre}_output.json", encoding="utf-8"))
    model = json.load(open(f"{pre}_coverage_obligations.json", encoding="utf-8"))
    brk = {b.get("id"): b.get("kind") for b in model["constraint_obligations"] if "kind" in b}
    brd = {b.get("id"): b.get("description", "") for b in model["constraint_obligations"] if "kind" in b}
    print("=" * 30, pre, len(out["procedures"]), "cases")
    for p in out["procedures"]:
        if p.get("obligation_type") != 8:  # RULE
            continue
        kinds = sorted({brk.get(s, "?") for s in p.get("source_ids", []) if s in brk})
        print(f"\n[{p['temp_id']}] {p.get('title','')[:60]}  kinds={kinds} src={p['source_ids']} emb={p.get('embedded_brs')} rt={p.get('risk_trait','')} tc={p.get('time_control')}")
        for g in p.get("givens") or []:
            print(f"   G[{g.get('given_type')}] {g.get('target','')}={g.get('state','')} :: {g.get('description','')[:90]}")
        w = p.get("when") or {}
        print(f"   W actor={w.get('actor')} event={w.get('event','')[:80]} | action={w.get('action','')[:60]}")
        for t in p.get("thens") or []:
            print(f"   T[{t.get('kind')}] {t.get('expectation','')[:100]}")
        print("   hints:", p.get("operation_hints"))
