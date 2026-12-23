import re
def patch(path, pairs):
    s = open(path, encoding='utf-8').read()
    for old, new in pairs:
        assert old in s, (path, old[:90])
        s = s.replace(old, new, 1)
    open(path, 'w', encoding='utf-8', newline='').write(s)


patch('srs_pipeline/schema.py', [
    ('''        Field("branch_dimensions", "branch_dimensions", LLM,''',
     '''        Field("gated_transition_id", "gated_transition_id", LLM, required=False,
             desc="gate 类规则显式绑定的被门禁转换 id（T-xxx）：文本无状态门禁词时 S1 只做 RO 关联到该转换的用例；"
                  "XC 派生规则由 P2 自动透传 target_transition。"),
        Field("branch_dimensions", "branch_dimensions", LLM,'''),
])
patch('context/generate_obligation_model.py', [
    ('''        "bound_op": br.get("bound_op"),
        "restrictive": br.get("restrictive", False),''',
     '''        "bound_op": br.get("bound_op"),
        "gated_transition_id": br.get("gated_transition_id"),
        "restrictive": br.get("restrictive", False),'''),
])

# ---- 10. pt15 data
patch('srs_data/pt_srsv15.py', [
    ('''             entities_involved=["E-LAB", "E-BMJL"], constrained_entity="E-LAB", source_ref="20.3.1实验室信息", restrictive=True,''',
     '''             entities_involved=["E-LAB", "E-BMJL"], constrained_entity="E-LAB", source_ref="20.3.1实验室信息", restrictive=True,
             gated_transition_id="T-022",  # 文本无状态词；关联被门禁的报名转换用例（XC-021~023 已表达启用前置）'''),
    ('''             kind="gate",
             desc="批量处理页面选择列中只有已上传对应文件且未提交审核的记录才可以被选定",''',
     '''             kind="show",
             desc="批量处理页面选择列中只有已上传对应文件且未提交审核的记录才可以被选定",'''),
])
s = open('srs_data/pt_srsv15.py', encoding='utf-8').read()
i = s.index('desc="用户通过表单或审核一个已存在的任务，生成一个新的审核任务，系统发送短信通知相关负责人"')
j = s.index(')', i)
print(s[i:j])
