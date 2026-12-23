# -*- coding: utf-8 -*-
"""字段校验确定性派生 + 蕴含裁决（context/field_grounding.py）单测。

不变量：每条派生断言都必须通过 field_verdict（派生器不得发明约束）；
bare 描述（只复述字段名/控件类型）不得派生任何断言。
"""
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from context.field_grounding import (  # noqa: E402
    bare_desc, derive_field_thens, field_verdict, strip_wrapper,
)


def test_every_derived_core_is_grounded():
    fixtures = [
        ("申请事由", "字符；必填项；30个字符"),
        ("载体类别", "字符；载体类别为纸质时必填项；从纸质、光盘、U盘中选择"),
        ("登录密码", "数字；必填项；由数字、大小写字母和特殊符号组成；长度大于等于8个字符小于等于18个字符"),
        ("份数", "字符；必填项；输入1~99数字"),
        ("用户账号", "字符；必填项；可以由汉字、小写字母、数字、下划线(_)组成；不可重复；不可修改"),
        ("手机号码", "数字；必填项，唯一；第一位数字1，第二位数字:3、4、5、6、7、8、9，一共11位数字"),
        ("邮箱", "字符；必须包含@和.；不能包含中文、其它特殊符号"),
        ("角色名称", "字符；必填项，只能单选；取值范围:1系统管理员2普通用户3一级审批员"),
        ("文件列表", "字符；必填项；文件名必须标明文件级别；导出文件不大于2GB"),
        ("标准库编号", "文本输入框，必填（§20.4.2.2）"),
        ("项目类型", "能力验证/测量审核（§20.8.3.1下拉选项）"),
        ("发送方式", "短信/邮件/站内信（下拉选项）"),
        ("项目编号", "项目唯一编号"),
    ]
    for attr, desc in fixtures:
        cores = derive_field_thens(attr, desc)
        assert cores, (attr, desc)
        for c in cores:
            assert field_verdict(c, desc, attr)[0], (attr, desc, c)


def test_optional_and_bare_desc_derive_nothing():
    assert derive_field_thens("备注", "字符；可选项") == []
    assert derive_field_thens("项目名称", "项目名称") == []
    assert derive_field_thens("邮箱", "邮箱") == []
    assert derive_field_thens("座机号码", "座机号码") == []
    assert derive_field_thens("默认实验室", "默认实验室标识") == []
    assert bare_desc("文本输入框", "项目名称")
    assert not bare_desc("文本输入框，必填", "项目名称")
    # 备选人唯一时默认填充：填充时机描述，不是唯一约束
    assert derive_field_thens("技术主管", "项目人员信息字段，备选人唯一时默认填充") == []
    # "包括…" 是字段构成说明，不是枚举
    assert all("包括" not in c for c in derive_field_thens("载体信息", "字符；必填项；包括载体编号、载体名称、文件名"))


def test_specific_derivations():
    assert derive_field_thens("申请事由", "字符；必填项；30个字符") == [
        "申请事由必填，不能为空", "申请事由长度不能超过30字符"]
    assert derive_field_thens("载体类别", "载体类别为纸质时必填项") == ["载体类别为纸质时必填，不能为空"]
    assert derive_field_thens("导出方式", "字符；选择其它时必填项") == ["选择其它时导出方式必填，不能为空"]
    assert derive_field_thens("登录密码", "长度大于等于8个字符小于等于18个字符") == ["登录密码长度须在8到18个字符之间"]
    assert derive_field_thens("角色名称", "取值范围:1系统管理员2普通用户3一级审批员") == [
        "角色名称取值须为1系统管理员/2普通用户/3一级审批员"]
    assert derive_field_thens("手机号码", "第一位数字1，第二位数字:3、4、5、6、7、8、9，一共11位数字") == [
        "手机号码须为11位数字且第一位为1、第二位为3、4、5、6、7、8、9"]
    # 类型"数字"作兜底：有更具体规则时不再派生"应为数字"
    assert "登录密码格式错误，应为数字" not in derive_field_thens(
        "登录密码", "数字；必填项；由数字、大小写字母和特殊符号组成")
    assert derive_field_thens("联系电话", "数字；可选项") == ["联系电话格式错误，应为数字"]


def test_verdict_rules_and_wrapper():
    assert field_verdict("校验失败，提示'申请事由长度不能超过30字符'", "字符；必填项；30个字符", "申请事由") == (True, "length")
    assert field_verdict("备注长度不能超过200字符", "字符；可选项", "备注") == (False, "length_unsupported")
    assert field_verdict("备注必填，不能为空", "字符；可选项", "备注") == (False, "required_unsupported")
    assert field_verdict("项目名称不能为空", "项目名称", "项目名称") == (False, "no_constraint_cue")
    assert field_verdict("邮箱格式错误", "邮箱", "邮箱") == (False, "no_constraint_cue")
    assert field_verdict("级别选择错误，请选择A级、B级", "字符；只可选:A级、B级", "级别")[0]
    assert field_verdict("级别选择错误，请选择A级、B级", "字符；只可选:A级、C级", "级别") == (False, "enum_values_unsupported")
    assert field_verdict("级别选择错误，请选择A级、B级", "字符；下拉选项", "级别") == (False, "enum_values_unsupported")
    assert field_verdict("项目类型选择错误，请选择有效的项目类型", "能力验证/测量审核（§20.8.3.1下拉选项）", "项目类型")[0]
    assert strip_wrapper("校验失败，提示'名称不能为空'") == "名称不能为空"
    assert strip_wrapper("操作被拒绝并提示：金额超限（BR-030）") == "金额超限"
