# -*- utf-8 -*-
"""Diagnose 报名退回/报名成功 ordering: dump pre-B1 topo order + B1 group."""
import sys
sys.path.insert(0, '.')
import io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')

import nodes.s3_dependency as s3mod

orig = s3mod._co_locate_same_action_groups
KEEP = {'PROC-T1-20', 'PROC-T1-21', 'PROC-T1-25', 'PROC-T1-26', 'PROC-T1-58'}

def wrapper(procedures, primary, cm, warnings):
    print('=== PRE-B1 (relevant procs) ===')
    for i, p in enumerate(procedures):
        if p['temp_id'] in KEEP:
            sk = (p.get('_S2_fields') or {}).get('sort_key')
            dep = (p.get('_S3_fields') or {}).get('dependencies')
            print(i, p['temp_id'], 'sk', sk, 'deps', dep, 'ent', p.get('entity'))
    groups = s3mod._collect_same_action_groups(cm)
    for g in groups:
        if any(t in KEEP for t in g):
            print('GROUP:', g)
    print('primary:', primary)
    r = orig(procedures, primary, cm, warnings)
    print('=== POST-B1 ===')
    for i, p in enumerate(procedures):
        if p['temp_id'] in KEEP:
            print(i, p['temp_id'])
    return r

s3mod._co_locate_same_action_groups = wrapper

from main import run_p3_pipeline
st = run_p3_pipeline('pt15_coverage_obligations.json', '.ab_tmp/dbg_preb1_out.json')
print('PIPELINE DONE')
