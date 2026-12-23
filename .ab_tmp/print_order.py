import json, sys
o = json.load(open(sys.argv[1] if len(sys.argv) > 1 else "pt15_output.json", encoding="utf-8"))
procs = o["procedures"]
print(len(procs), "procedures; errors:", len(o.get("errors") or []))
for p in procs:
    s2 = p["_S2_fields"]; sk = s2["sort_key"]
    w = p["when"]
    print(f"P{sk[0]} {sk[1]:3d}/{sk[2]:3d} {str(p['temp_id']):10s} {str(p['obligation_type']):3s} {str(w.get('target',''))} | {w.get('action')} | {str(p['title'])[:70]}")
