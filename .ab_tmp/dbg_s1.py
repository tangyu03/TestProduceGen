import json, sys, importlib
sys.path.insert(0, ".")
from nodes import s0_topology, s1_generation
pre = sys.argv[1] if len(sys.argv) > 1 else "PT017"
cm = json.load(open(f"{pre}_coverage_obligations.json", encoding="utf-8"))
state = { "coverage_model_path": f"{pre}_coverage_obligations.json", "coverage_model": cm, "warnings": [], "errors": [], "primary_entity": None, "phase_table": None,
         "dep_state_phase_map": None, "topology_levels": None, "virtual_entities": None, "leaf_entity_ids": set()}
s0fn = [v for k, v in vars(s0_topology).items() if k.endswith("_node") and callable(v)][0]
state.update(s0fn(state))
out = s1_generation.s1_generation_node(state)
procs = out["procedures"]
print("S1 procs:", len(procs), "warnings:", len(out["warnings"]))
for w in out["warnings"]:
    if "BR" in w: print("  W:", w[:220])
for p in procs:
    if p["temp_id"].startswith("PROC-T7") or p["obligation_type"] == 8:
        w = p["when"]
        print(p["temp_id"], p["entity"], p["source_ids"], "|", w.get("actor"), w.get("action"), "| G:", [(g.get("given_type"), g.get("state")) for g in p["givens"]], "| T:", [t["expectation"][:30] for t in p["thens"]][:3])
