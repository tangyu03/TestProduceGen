import json, sys
sys.path.insert(0, ".")
from nodes import s1_generation as s1
pre = sys.argv[1]
cm = json.load(open(f"{pre}_coverage_obligations.json", encoding="utf-8"))
zh = {e["id"]: e.get("entity_name", e["id"]) for e in cm.get("_context", {}).get("entity_details", [])} if cm.get("_context", {}).get("entity_details") else {}
for br in cm["constraint_obligations"]:
    if br.get("kind") in (None, "gate"): continue
    ents = br.get("entities_involved", [])
    ops = s1._resolve_rule_ops(br, br.get("constrained_entity"), ents, cm, zh.get(br.get("constrained_entity"), br.get("constrained_entity")), br["kind"])
    if not ops: print("UNRESOLVED", br["id"], br["kind"], br["description"][:50])
