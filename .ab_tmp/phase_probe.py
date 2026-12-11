# -*- coding: utf-8 -*-
"""相位映射机制离线探针：跑 S0 的确定性计算，dump phase_table / dep_state_phase_map。"""
import json
import sys
sys.path.insert(0, r'C:\Users\15831\Documents\code\TestProduceGen')

from nodes.s0_topology import _compute_s0_deterministic

cm_path = sys.argv[1] if len(sys.argv) > 1 else 'pt15_coverage_obligations.json'
with open(cm_path, encoding='utf-8') as f:
    cm_data = json.load(f)
raw = cm_data.get('coverage_model')
coverage_model = raw if raw is not None else cm_data

warnings = []
result = _compute_s0_deterministic(coverage_model, warnings)

pt = result.get('phase_table') or {}
print('== primary_entity:', result.get('primary_entity'))
print('== primary_dimension:', pt.get('primary_dimension'))
print('== phase_names:', pt.get('phase_names'))
print('== phase_table.state_to_phase:')
print(json.dumps(pt.get('state_to_phase'), ensure_ascii=False, indent=1))

print()
print('== dep_state_phase_map:')
dspm = result.get('dep_state_phase_map') or {}
for ent in sorted(dspm):
    print(' ', ent)
    for dim, m in sorted(dspm[ent].items()):
        print('   ', dim, json.dumps(m, ensure_ascii=False))

print()
print('== entity_parent:', json.dumps(result.get('entity_parent'), ensure_ascii=False))
print('== dependent_entities:', result.get('dependent_entities'))
print('== topology_levels:', json.dumps(result.get('topology_levels'), ensure_ascii=False))

pb = result.get('phase_table_by_branch') or {}
for br, t in sorted(pb.items()):
    print()
    print(f'== phase_table_by_branch[{br}]:')
    print(json.dumps(t.get('state_to_phase'), ensure_ascii=False, indent=1))
