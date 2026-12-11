"""网数中心能力验证服务平台升级维护项目-需求分析与设计 需求数据。"""
from srs_pipeline import DomainModel, N, attr, op, precond, state_ref

# ===== 文档类型：增量升级（依据：动词形态证据——"本次升级新增/本次升级对…做出了功能调整/在原有基础上增加"，并指称既有系统"一期项目""现有功能"）=====

# ===== 角色别名归并 =====
# 评价组长 ← 评价人员（20.7.1 同章同指：新建项目时第一个被选择的评价人员默认做为评价组长）
# 财务管理人员（§5）与 财务人员（§3.2）跨章节，按角色步细则分立注册，不归并
# 能力验证参加者（§5）与 公众客户（§3.2）跨章节，门户角色与业务主体角色不归并


def build() -> DomainModel:
    m = DomainModel(
        source="网数中心能力验证服务平台升级维护项目-需求分析与设计1116.md",
        document_scope="§19；§20；§3.2；§5；§21.3（排除：§1–§2 背景与目标，无状态语义；§3.1、§3.3–§3.7 设计与非功能要求，非状态语义，可编码约束由 BR 承载；§4 架构概述，无独立状态面；§21.1–§21.2、§21.4–§21.6 非功能描述，除 21.3 外不入产物；平行流程差异注：§19.1 能力验证与 §19.2 测量审核为平行流程表，创建落点次序互逆，见 D20）")

    # ===== 事件台账（§2）=====
    m.add_event("e01", "E-XM", "项目状态", "设计方案编制", "策划人员", "初始", "待开始", "19.1能力验证提供者流程")
    m.add_event("e02", "E-XM", "项目状态", "受理用户测量审核报名", "项目管理员", "初始", "报名中", "19.2测量审核提供者流程")
    m.add_event("e03", "E-XM", "项目状态", "能力验证计划发布", "项目管理员", "待开始", "报名中", "19.1能力验证提供者流程")
    m.add_event("e04", "E-XM", "项目状态", "设计方案编制", "策划人员", "报名中", "待开始", "19.2测量审核提供者流程")
    m.add_event("e05", "E-XM", "项目状态", "样品发放,作业指导书发送", "项目管理员", "报名中", "进行中", "19.1能力验证提供者流程")
    m.add_event("e06", "E-XM", "项目状态", "编制结果报告", "策划人员", "进行中", "报告审核中", "19.1能力验证提供者流程")
    m.add_event("e07", "E-XM", "项目状态", "记录归档", "策划人员", "报告审核中", "已结束", "19.1能力验证提供者流程")
    m.add_event("e08", "E-XM", "通知状态", "样品领用登记", "样品管理员", "未发送", "待审核", "19.2测量审核提供者流程")
    m.add_event("e09", "E-XM", "通知状态", "作业指导书编制", "策划人员", "待审核", "已审核", "19.2测量审核提供者流程")
    m.add_event("e10", "E-XM", "通知状态", "作业指导书编制", "策划人员", "待审核", "退回", "19.2测量审核提供者流程")
    m.add_event("e11", "E-XM", "通知状态", "作业指导书编制", "策划人员", "退回", "待审核", "19.2测量审核提供者流程")
    m.add_event("e12", "E-XM", "通知状态", "能力验证预通知", "项目管理员", "已审核", "已发送", "19.2测量审核提供者流程")
    m.add_event("e13", "E-XM", "通知状态", "能力验证预通知", "项目管理员", "未发送", "已发送", "19.1能力验证提供者流程")
    m.add_event("e14", "E-XM", "通知状态", "能力验证预通知", "项目管理员", "已发送", "待确认", "19.1能力验证提供者流程；19.2测量审核提供者流程")
    m.add_event("e15", "E-XM", "通知状态", "样品发放,作业指导书发送", "项目管理员", "待确认", "已确认", "19.1能力验证提供者流程；19.2测量审核提供者流程")
    m.add_event("e16", "E-YP", "样品状态", "样品核查", "样品管理员", "待核查", "已核查", "19.1能力验证提供者流程；19.2测量审核提供者流程")
    m.add_event("e17", "E-YP", "样品状态", "参加者测试与结果提交", "能力验证参加者", "已核查", "待核查", "19.1能力验证提供者流程；19.2测量审核提供者流程")
    m.add_event("e18", "E-YP", "样品状态", "结果报告回收", "项目管理员", "待核查", "已核查", "19.2测量审核提供者流程")
    m.add_event("e19", "E-BMJL", "报名记录状态", "报名", "能力验证参加者", "初始", "报名待审核", "19.1能力验证提供者流程；19.2测量审核提供者流程")
    m.add_event("e20", "E-BMJL", "报名记录状态", "撤销报名", "能力验证参加者", "报名待审核", "已撤销", "19.1能力验证提供者流程")
    m.add_event("e21", "E-BMJL", "报名记录状态", "报名审核", "项目管理员", "报名待审核", "报名成功", "19.1能力验证提供者流程；19.2测量审核提供者流程")
    m.add_event("e22", "E-BMJL", "报名记录状态", "报名审核", "项目管理员", "报名待审核", "报名退回", "19.1能力验证提供者流程；19.2测量审核提供者流程")
    m.add_event("e23", "E-BMJL", "报名记录状态", "能力验证预通知", "项目管理员", "报名成功", "结果待提交", "19.1能力验证提供者流程；19.2测量审核提供者流程")
    m.add_event("e24", "E-BMJL", "报名记录状态", "参加者测试与结果提交", "能力验证参加者", "结果待提交", "结果已提交", "19.1能力验证提供者流程；19.2测量审核提供者流程")
    m.add_event("e25", "E-BMJL", "报名记录状态", "结果报告回收", "项目管理员", "结果已提交", "结果退回修改", "19.1能力验证提供者流程；19.2测量审核提供者流程")
    m.add_event("e26", "E-BMJL", "报名记录状态", "参加者测试与结果提交", "能力验证参加者", "结果退回修改", "结果已提交", "19.1能力验证提供者流程")
    m.add_event("e27", "E-BMJL", "报名记录状态", "编制结果报告", "策划人员", "结果已提交", "报告/证书审核中", "19.1能力验证提供者流程")
    m.add_event("e28", "E-BMJL", "报名记录状态", "编制结果通知单", "策划人员", "结果已提交", "报告/证书审核中", "19.2测量审核提供者流程")
    m.add_event("e29", "E-BMJL", "报名记录状态", "发放结果报告和证书", "项目管理员", "报告/证书审核中", "报告/证书已发布", "19.1能力验证提供者流程；19.2测量审核提供者流程")
    m.add_event("e30", "E-BMJL", "报名记录样品状态", "报名", "能力验证参加者", "初始", "待发样", "19.1能力验证提供者流程")
    m.add_event("e31", "E-BMJL", "报名记录样品状态", "样品发放,作业指导书发送", "项目管理员", "待发样", "已发样", "19.1能力验证提供者流程；19.2测量审核提供者流程")
    m.add_event("e32", "E-BMJL", "报名记录样品状态", "参加者测试与结果提交", "能力验证参加者", "已发样", "已还样", "19.1能力验证提供者流程")
    m.add_event("e33", "E-BMJL", "报名记录样品状态", "参加者测试与结果提交", "能力验证参加者", "已发样", "无需还样", "19.1能力验证提供者流程")
    m.add_event("e34", "E-BMJL", "费用状态", "报名", "能力验证参加者", "初始", "待缴费", "19.1能力验证提供者流程；19.2测量审核提供者流程")
    m.add_event("e35", "E-BMJL", "费用状态", "缴费", "能力验证参加者", "待缴费", "已缴费", "19.1能力验证提供者流程；19.2测量审核提供者流程")
    m.add_event("e36", "E-BMJL", "发票状态", "报名", "能力验证参加者", "初始", "待开票", "19.1能力验证提供者流程；19.2测量审核提供者流程")
    m.add_event("e37", "E-BMJL", "发票状态", "发票开具", "财务管理人员", "待开票", "已开票", "19.1能力验证提供者流程；19.2测量审核提供者流程")
    m.add_event("e38", "E-JFTZ", "单据状态", "报名", "能力验证参加者", "初始", "未发送", "19.1能力验证提供者流程；19.2测量审核提供者流程")
    m.add_event("e39", "E-JFTZ", "单据状态", "报名审核", "项目管理员", "未发送", "已发送", "19.1能力验证提供者流程；19.2测量审核提供者流程")
    m.add_event("e40", "E-LAB", "状态", "新增实验室信息", "能力验证参加者", "初始", "待审核", "20.3.1实验室信息")
    m.add_event("e41", "E-LAB", "状态", "修改实验室信息", "能力验证参加者", "启用", "待审核", "20.3.1实验室信息")
    m.add_event("e42", "E-LAB", "状态", "实验室审核", "系统管理人员", "待审核", "启用", "20.4.1.2实验室审核；FR-LAB-02")
    m.add_event("e43", "E-LAB", "状态", "实验室审核", "系统管理人员", "待审核", "已退回", "20.4.1.2实验室审核；FR-LAB-02")
    m.add_event("e44", "E-LAB", "状态", "停用", "系统管理人员", "启用", "停用", "20.4.1.1实验室列表与查询；FR-LAB-01")
    m.add_event("e45", "E-LAB", "状态", "启用", "系统管理人员", "停用", "启用", "20.4.1.1实验室列表与查询；FR-LAB-01")
    m.add_event("e46", "E-BZK", "状态", "新增标准库", "系统管理人员", "初始", "启用", "20.4.2.2新增标准库；FR-STD-02")
    m.add_event("e47", "E-BZK", "状态", "停用", "系统管理人员", "启用", "停用", "20.4.2.5停用/启用标准库；FR-STD-05")
    m.add_event("e48", "E-BZK", "状态", "启用", "系统管理人员", "停用", "启用", "20.4.2.5停用/启用标准库；FR-STD-05")
    m.add_event("e49", "E-PJ", "评价状态", "评价人员进行评价", "评价人员", "初始", "进行中", "20.7.1.2协同评价；FR-EVA-01")
    m.add_event("e50", "E-PJ", "评价状态", "结果确认", "评价组长", "进行中", "已关闭", "20.7.1.3评价确认；FR-EVA-02")
    m.add_event("e51", "E-PJ", "评价状态", "退回修改", "评价组长", "已关闭", "进行中", "20.7.1.3评价确认；FR-EVA-02")
    m.add_event("e52", "E-XM", "通知状态", "能力验证计划发布", "项目管理员", "初始", "未发送", "19.1能力验证提供者流程")
    m.add_event("e53", "E-XM", "通知状态", "发票开具", "财务管理人员", "初始", "未发送", "19.2测量审核提供者流程")
    m.add_event("e54", "E-YP", "样品状态", "缴费", "能力验证参加者", "初始", "待核查", "19.1能力验证提供者流程")
    m.add_event("e55", "E-YP", "样品状态", "样品领用登记", "样品管理员", "初始", "待核查", "19.2测量审核提供者流程")
    m.add_event("e56", "E-XM", "项目状态", "记录归档", "策划人员", "待开始", "已结束", "19.2测量审核提供者流程")

    m.set_prohibition_config(config={
        "action_verbs": ["报名", "审核", "缴费", "开票", "发样", "还样", "核查", "评价", "确认",
                          "退回", "撤销", "停用", "启用", "发布", "发放", "提交", "批准", "归档",
                          "导入", "导出", "上传", "下载", "发送", "领用"],
        "prohibit_keywords": ["不得", "禁止", "不能", "不可", "必须", "至少", "不超过", "唯一", "后方可"],
    })

    # Step 3 角色
    m.add_role(id="r01", name="能力验证参加者")
    m.add_role(id="r02", name="公众客户")
    m.add_role(id="r03", name="项目管理员")
    m.add_role(id="r04", name="策划人员")
    m.add_role(id="r05", name="技术主管")
    m.add_role(id="r06", name="授权签字人")
    m.add_role(id="r07", name="实验室负责人")
    m.add_role(id="r08", name="评价人员")
    m.add_role(id="r09", name="评价组长")
    m.add_role(id="r10", name="统计人员")
    m.add_role(id="r11", name="样品管理员")
    m.add_role(id="r12", name="样品制备人员")
    m.add_role(id="r13", name="财务管理人员")
    m.add_role(id="r14", name="财务人员")
    m.add_role(id="r15", name="系统管理人员")
    m.add_role(id="r16", name="超级管理员")
    m.add_role(id="r17", name="审核人员")

    m.add_permission("项目管理员", ["项目总览", "数据看板", "项目统计与查询", "收入统计", "统计对比", "历史项目查询", "消息发送"])
    m.add_permission("评价人员", ["导出评价结果", "评价细则完善", "另存常用"])
    m.add_permission("评价组长", ["导出评价结果", "评价细则完善", "另存常用", "保存历史", "调整统计规则"])
    m.add_permission("系统管理人员", ["管理测试项", "修改标准库", "实验室列表查询"])
    m.add_permission("能力验证参加者", ["预通知文件下载"])
    m.add_permission("财务管理人员", ["缴费信息查询"])

    # Step 5 实体
    m.add_entity(
        id="E-XM", name="项目", desc="能力验证/测量审核项目，业务归属容器",
        type="core", tags=["multi-state", "configurable", "collaborative"],
        attributes=[
            attr("项目编号", "项目唯一编号"), attr("项目名称", "项目名称"),
            attr("项目类型", "能力验证/测量审核", is_config=True),
            attr("产品类型", "系统内产品信息"), attr("所属年度", "项目所属年度"),
            attr("项目费用", "项目应收费用"), attr("监督员", "项目新增表单字段，可为空"),
            attr("技术主管", "备选人唯一时默认填充"), attr("实验室负责人", "备选人唯一时默认填充"),
            attr("授权签字人", "备选人唯一时默认填充"), attr("评分方式", "分值/权重"),
        ],
        state_dimensions=[
            {"dimension_name": "项目状态", "states": ["待开始", "报名中", "进行中", "报告审核中", "已结束"],
             "initial": "待开始", "terminal": ["已结束"], "inferred": [],
             "note": {"comment": "19.3 枚举表直给；「进行中/报告审核中/已结束」在 19.1/19.2 流程表无落点，按 R5 B 补最小链，见 D9"}},
            {"dimension_name": "通知状态",
             "states": ["未发送", "待确认", "待审核", "退回", "已审核", "已批准", "已发送", "已确认"],
             "initial": "未发送", "terminal": ["已确认"], "inferred": ["已发送", "已确认"],
             "note": {"comment": "枚举序取 19.3；「已发送/已确认」为 19.1/19.2 流程表台账推导值；「已批准」在流程表无落点，孤岛保留（回查 20.9 业务审核：仅述流程审批重构与批量审核，未给通知审核状态迁移语句；不立依据：无状态变化动词可定位流程位置）",
                       "ambiguity": "19.3 将通知状态分组于「报名记录状态」，而 19.1 该列首现于「能力验证计划发布」行（早于报名记录创建动作「报名」），按 R1① 判归 E-XM，见 D2"}},
        ],
        operations=[
            op(name="新增项目", category="crud",
               expected_results=["进入项目新增表单页面，项目人员信息区域含监督员字段"],
               source_ref="20.5.1.5项目新增表单增加监督员；FR-TEST-PLAN-05",
               note=N(role="项目管理员", comment="技术主管/实验室负责人/授权签字人备选人唯一时默认填充")),
            op(name="编辑项目", category="crud",
               expected_results=["打开项目编辑表单并保存修改内容"],
               source_ref="20.5.1项目管理", note=N(role="项目管理员")),
            op(name="文件整理", category="file",
               expected_results=["系统开启整理任务并提示“归档任务已开启，请稍后查看”"],
               source_ref="20.5.1.1文件整理；FR-TEST-PLAN-01",
               note=N(role="项目管理员", comment="按钮仅对已结束项目显示；整理完成后异步出现【查看归档】，不立状态机"),
               stage_hint={"anchor_state": {"entity": "E-XM", "dimension": "项目状态", "state": "已结束"}}),
            op(name="查看归档", category="ui",
               expected_results=["进入归档数据查看页面，可查看并补充归档信息"],
               source_ref="20.5.1.1文件整理；FR-TEST-PLAN-01", note=N(role="项目管理员")),
            op(name="上传文件", category="file",
               expected_results=["补充文件保存成功，项目阶段记为其它"],
               source_ref="20.5.1.1文件整理；FR-TEST-PLAN-01",
               note=N(role="项目管理员"), form_fields=["文件名称", "文件", "份数", "页数", "备注"]),
            op(name="打包下载", category="file",
               expected_results=["下载 zip 包，内含清单文件与按项目阶段命名的目录"],
               source_ref="20.5.1.1文件整理；FR-TEST-PLAN-01", note=N(role="项目管理员")),
            op(name="代码导入", category="file",
               expected_results=["导入报名机构的三方代码"],
               source_ref="20.5.1.2机构代码导入；FR-TEST-PLAN-02",
               note=N(role="项目管理员"), form_fields=["数据文件"]),
            op(name="批量处理", category="ui",
               expected_results=["跳转到报名信息批量处理页面，可集中上传通知单与证书并批量提交审核"],
               source_ref="20.5.1.3项目批量操作；FR-TEST-PLAN-03",
               note=N(role="项目管理员", comment="提交审核动作由 t27/t28 承载，见 link_op_transition"),
               linked_transitions=["t27", "t28"]),
            op(name="消息发送", category="crud",
               expected_results=["消息按选择的方式发送；测试按钮发送测试信息"],
               source_ref="20.5.1.4优化消息发送功能；FR-TEST-PLAN-04",
               note=N(role="项目管理员", comment="未结束的项目可进行消息发送；接收人1与接收人2不能同时为空")),
            op(name="项目总览", category="query",
               expected_results=["分页展示关键指标统计结果，点击指标可下钻至对应报表"],
               source_ref="20.8.1项目总览；FR-STA-01", note=N(role="项目管理员")),
            op(name="数据看板", category="query",
               expected_results=["以图表展示实时监控、趋势分析、区域洞察、产品类型细分数据"],
               source_ref="20.8.2.1数据看板；FR-STA-06", note=N(role="项目管理员")),
            op(name="项目统计与查询", category="query",
               expected_results=["分页展示符合条件的项目记录，点击查看跳转报名信息统计"],
               source_ref="20.8.3.1项目查询与统计；FR-STA-07", note=N(role="项目管理员")),
            op(name="收入统计", category="query",
               expected_results=["分页展示报名记录的应收、已收与到款时间"],
               source_ref="20.8.5.1收入统计；FR-STA-10", note=N(role="财务管理人员")),
            op(name="统计对比", category="query",
               expected_results=["以图表与表格展示项目数、客户数、收入、报告数对比结果"],
               source_ref="20.8.7.1统计对比；FR-STA-12", note=N(role="项目管理员")),
            op(name="历史项目查询", category="query",
               expected_results=["分页展示历史项目数据列表"],
               source_ref="20.11.1.1历史数据列表；FR-OTH-01", note=N(role="项目管理员")),
        ])

    m.add_entity(
        id="E-BMJL", name="报名记录", desc="参加者对项目的报名记录，承载报名、缴费、样品、结果与报告证书全链路状态",
        type="core", tags=["multi-state", "approvable", "collaborative", "expirable"],
        attributes=[
            attr("报名编号", "报名记录唯一编号"), attr("统一社会信用代码", "报名机构代码"),
            attr("实验室名称", "报名实验室名称"), attr("报名时间", "报名提交时间"),
            attr("实施状态", "报名记录实施进度"), attr("评价得分", "评价结果得分"),
            attr("评价结果", "评价结论"), attr("证书编号", "合格证书编号"),
        ],
        state_dimensions=[
            {"dimension_name": "报名记录状态",
             "states": ["报名待审核", "报名退回", "报名成功", "结果待提交", "结果已提交", "结果退回修改",
                         "报告/证书审核中", "报告/证书已发布", "已撤销"],
             "initial": "报名待审核", "terminal": ["报告/证书已发布", "已撤销", "报名退回"], "inferred": [],
             "note": {"comment": "19.3 枚举表直给；「报名退回」判为终态——退回后参加者重新报名将生成新的报名记录，原文未给退回后原记录复用路径"}},
            {"dimension_name": "报名记录样品状态",
             "states": ["待发样", "待收样", "已收样", "已确认", "已发样", "已还样", "无需还样"],
             "initial": "待发样", "terminal": [], "inferred": ["已发样", "已还样", "无需还样"],
             "note": {"comment": "「已发样/已还样/无需还样」为 19.1 流程表台账推导值；「待收样/已收样/已确认」在 19.1/19.2 流程表无落点，孤岛保留（回查 19.1/19.2 全表与 20.5.1.1 文件整理子表：无对应单元格；不立依据：无状态变化动词可定位流程位置）",
                       "ambiguity": "19.3 枚举表用词（待收样/已收样）与 19.1 流程表用词（已发样/已还样）不一致，并列保留，见 D4"}},
            {"dimension_name": "费用状态", "states": ["待缴费", "已缴费"],
             "initial": "待缴费", "terminal": ["已缴费"], "inferred": [],
             "note": {"comment": "19.3 枚举表直给；20.5.2.1 明确不对付款金额做校验限制，允许多次付款，故不设「部分缴费」中间态"}},
            {"dimension_name": "发票状态", "states": ["待开票", "已开票"],
             "initial": "待开票", "terminal": ["已开票"], "inferred": [],
             "note": {"comment": "19.3 枚举表直给；20.10.2.2 支持多次分批上传发票，但不改变已开票状态，故不拆分"}},
        ],
        operations=[
            op(name="上传付款单", category="file",
               expected_results=["付款录入表单提交成功，费用状态变为已缴费"],
               source_ref="20.5.2.1已报名项目增加多次付款功能；FR-TEST-PRO-01",
               note=N(role="能力验证参加者", comment="允许多次付款，不对付款金额校验限制"),
               linked_transitions=["t35"], form_fields=["支付方式", "支付账户名称", "汇款金额", "付款底单", "付款项目", "备注"]),
            op(name="预通知文件下载", category="file",
               expected_results=["点击文件连接下载预通知文件"],
               source_ref="20.5.2.2已报名项目详情页面增加预通知文件下载；FR-TEST-PRO-02",
               note=N(role="能力验证参加者")),
            op(name="结果填写与上传", category="file",
               expected_results=["提交测试结果与报名表盖章版，报名记录状态变为结果已提交"],
               source_ref="19.1能力验证提供者流程",
               note=N(role="能力验证参加者", comment="退回修改后重新提交由 t26 承载"),
               linked_transitions=["t24", "t26"]),
            op(name="修改备注", category="crud",
               expected_results=["财务备注内容保存成功"],
               source_ref="20.10.2.1项目列表增加财务备注字段；FR-FIN-02",
               note=N(role="财务管理人员"), form_fields=["报名编号", "备注"]),
            op(name="发票上传", category="file",
               expected_results=["发票上传成功并显示在发票列表中，发票状态变为已开票"],
               source_ref="20.10.2.2修改发票上传功能使其支持多次分批上传；FR-FIN-03",
               note=N(role="财务管理人员", comment="支持多次分批上传"),
               linked_transitions=["t37"], form_fields=["开票时间", "电子发票", "关联项目", "项目金额"]),
            op(name="退款", category="crud",
               expected_results=["退款记录生成，项目费用更新为实际付款金额"],
               source_ref="20.10.2.3缴费单退款；FR-FIN-04",
               note=N(role="财务管理人员", comment="无状态落点，不入台账"),
               form_fields=["退款金额", "备注"]),
        ])

    m.add_entity(
        id="E-YP", name="样品", desc="能力验证物品，具备独立制备、核查与出入库管理入口",
        type="core", tags=["collaborative"],
        attributes=[attr("样品编号", "样品唯一编号"), attr("样品名称", "样品名称"),
                    attr("制备方案", "样品制备方案"), attr("一致性测试记录", "样品一致性测试记录")],
        state_dimensions=[
            {"dimension_name": "样品状态", "states": ["待核查", "已核查"],
             "initial": "待核查", "terminal": ["已核查"], "inferred": [],
             "note": {"comment": "19.3 枚举表直给；「待发样/已发样/已还样」虽与样品相关，但 19.3 将其分列于「报名记录样品状态」，按 R1② 判归 E-BMJL，见 D4"}},
        ],
        operations=[
            op(name="样品核查", category="crud",
               expected_results=["生成核查记录表，样品状态变为已核查"],
               source_ref="19.1能力验证提供者流程",
               note=N(role="样品管理员"), linked_transitions=["t16"]),
            op(name="样品基本信息管理", category="crud",
               expected_results=["维护样品基本信息与文档"],
               source_ref="3.2功能要求（样品管理）", note=N(role="样品管理员")),
        ])

    m.add_entity(
        id="E-JFTZ", name="缴费通知单", desc="报名记录生成的缴费通知单据",
        type="managed", tags=["collaborative"],
        attributes=[attr("缴费通知书编号", "单据编号"), attr("应收金额", "项目费用")],
        state_dimensions=[
            {"dimension_name": "单据状态", "states": ["未发送", "已发送"],
             "initial": "未发送", "terminal": ["已发送"], "inferred": [],
             "note": {"comment": "19.1/19.2 流程表「缴费通知单」列直给；20.10.1 缴费信息管理提供独立查询入口，满足 R2 拆分判据"}},
        ],
        operations=[
            op(name="发送缴费通知", category="crud",
               expected_results=["缴费通知单状态变为已发送"],
               source_ref="19.1能力验证提供者流程",
               note=N(role="项目管理员"), linked_transitions=["t39"]),
            op(name="缴费信息查询", category="query",
               expected_results=["按时间、业务、发票类型维度分页展示缴费信息并支持导出"],
               source_ref="20.10.1.1缴费信息查询与管理；FR-FIN-01",
               note=N(role="财务管理人员")),
        ])

    m.add_entity(
        id="E-LAB", name="实验室", desc="参加者机构下的实验室基础信息，需审核通过后方可用于项目报名",
        type="core", tags=["approvable", "collaborative"],
        attributes=[attr("实验室名称", "实验室名称"), attr("统一社会信用代码", "机构代码"),
                    attr("CNAS", "是否获 CNAS 认可"), attr("CMA", "是否获 CMA 认可"),
                    attr("证明文件", "营业执照或其他证书材料"), attr("默认实验室", "是否默认")],
        state_dimensions=[
            {"dimension_name": "状态", "states": ["待审核", "启用", "停用", "已退回"],
             "initial": "待审核", "terminal": ["启用"], "inferred": [],
             "note": {"comment": "20.3.1/20.4.1 枚举直给；「已退回」为审核退回后的落点，退回后可修改并重新提交审核",
                       "ambiguity": "20.3.1 状态列表作「退回修改」，20.4.1.2 审核退回后状态变更为「已退回」，20.4.1.1 查询选项亦为「已退回」，取功能章节操作结果值，见 D6"}},
        ],
        operations=[
            op(name="实验室审核", category="crud",
               expected_results=["审核通过则实验室状态变为启用并生成快照记录；退回修改则状态变为已退回"],
               source_ref="20.4.1.2实验室审核；FR-LAB-02",
               note=N(role="系统管理人员", comment="退回修改时必须填写审核意见"),
               linked_transitions=["t42", "t43"]),
            op(name="修改实验室信息", category="crud",
               expected_results=["实验室信息修改成功并进入待审核"],
               source_ref="20.4.1.3实验室修改；FR-LAB-03",
               note=N(role="能力验证参加者", comment="机构侧修改后需重新审核，见 D14"),
               linked_transitions=["t41"]),
            op(name="停用", category="crud",
               expected_results=["二次确认后实验室状态立即变为停用并刷新列表"],
               source_ref="20.4.1.1实验室列表与查询；FR-LAB-01",
               note=N(role="系统管理人员"), linked_transitions=["t44"]),
            op(name="启用", category="crud",
               expected_results=["二次确认后实验室状态立即变为启用并刷新列表"],
               source_ref="20.4.1.1实验室列表与查询；FR-LAB-01",
               note=N(role="系统管理人员"), linked_transitions=["t45"]),
            op(name="实验室列表查询", category="query",
               expected_results=["按实验室编号、名称、状态组合查询并分页展示"],
               source_ref="20.4.1.1实验室列表与查询；FR-LAB-01",
               note=N(role="系统管理人员")),
        ])

    m.add_entity(
        id="E-BZK", name="标准库", desc="可被项目引用的标准集合，下设测试项与参数",
        type="core", tags=[],
        attributes=[attr("标准库编号", "标准库编号"), attr("标准库名称", "标准库名称"),
                    attr("描述", "标准库描述"), attr("创建时间", "创建时间")],
        state_dimensions=[
            {"dimension_name": "状态", "states": ["启用", "停用"],
             "initial": "启用", "terminal": ["停用"], "inferred": [],
             "note": {"comment": "20.4.2 列表字段直给；停用后不可在项目创建等环节被选择，见 BR b08"}},
        ],
        operations=[
            op(name="新增标准库", category="crud",
               expected_results=["标准库创建成功并出现在列表中"],
               source_ref="20.4.2.2新增标准库；FR-STD-02",
               note=N(role="系统管理人员"), linked_transitions=["t46"],
               form_fields=["标准库编号", "标准库名称", "状态", "描述"]),
            op(name="修改标准库", category="crud",
               expected_results=["标准库信息修改成功并刷新列表"],
               source_ref="20.4.2.3修改标准库；FR-STD-03",
               note=N(role="系统管理人员"), form_fields=["标准库编号", "标准库名称", "状态", "描述"]),
            op(name="删除标准库", category="crud",
               expected_results=["二次确认后删除该标准库"],
               source_ref="20.4.2.4删除标准库；FR-STD-04",
               note=N(role="系统管理人员")),
            op(name="停用", category="crud",
               expected_results=["二次确认后标准库状态立即变为停用并刷新列表"],
               source_ref="20.4.2.5停用/启用标准库；FR-STD-05",
               note=N(role="系统管理人员"), linked_transitions=["t47"]),
            op(name="启用", category="crud",
               expected_results=["二次确认后标准库状态立即变为启用并刷新列表"],
               source_ref="20.4.2.5停用/启用标准库；FR-STD-05",
               note=N(role="系统管理人员"), linked_transitions=["t48"]),
            op(name="管理测试项", category="ui",
               expected_results=["进入该标准库的专属测试项管理界面，以嵌套表格展示测试项及参数"],
               source_ref="20.4.2.6进入测试项管理界面；FR-TEST-01",
               note=N(role="系统管理人员")),
        ])

    m.add_entity(
        id="E-PJ", name="项目评价", desc="项目下的评价轮次记录，由评价人员协同评分、评价组长确认",
        type="core", tags=["approvable", "collaborative"],
        attributes=[attr("评价轮次", "评价轮次序号"), attr("及格分", "评价确认时录入的及格分"),
                    attr("评分方式", "分值/权重"), attr("统计规则", "成绩区间统计规则，低值与高值组成")],
        state_dimensions=[
            {"dimension_name": "评价状态", "states": ["进行中", "已关闭"],
             "initial": "进行中", "terminal": ["已关闭"], "inferred": ["进行中", "已关闭"],
             "note": {"comment": "增量文档仅 20.7.1.3 一处状态变化语句（「项目评价状态关闭」「开启下一轮评价」），按 §2.2 增量 c 1 处 + 明确状态词建维并标 inferred，见 D16"}},
        ],
        operations=[
            op(name="评价", category="crud",
               expected_results=["评价人员提交自己的评价分数，仅显示并修改本人评价结果"],
               source_ref="20.7.1.2协同评价；FR-EVA-01",
               note=N(role="评价人员"), linked_transitions=["t49"]),
            op(name="结果确认", category="crud",
               expected_results=["当前结果正式提交为项目最终评价结果，评价状态关闭"],
               source_ref="20.7.1.3评价确认；FR-EVA-02",
               note=N(role="评价组长",comment="无对应转换：保存历史仅将当前评价结果存为历史记录，不改变评价状态，无状态迁移"), linked_transitions=["t50"]),
            op(name="退回修改", category="crud",
               expected_results=["当前评价结果保存为历史结果并开启下一轮评价"],
               source_ref="20.7.1.3评价确认；FR-EVA-02",
               note=N(role="评价组长"), linked_transitions=["t51"]),
            op(name="保存历史", category="crud",
               expected_results=["当前评价结果保存为历史结果"],
               source_ref="20.7.1.3评价确认；FR-EVA-02",
               note=N(role="评价组长", comment="无对应转换：保存历史仅将当前评价结果存为历史记录，不改变评价状态，无状态迁移")),
            op(name="导出评价结果", category="file",
               expected_results=["下载评价结果文件"],
               source_ref="20.7.1.4评价结果导出；FR-EVA-03", note=N(role="评价人员")),
            op(name="评价细则完善", category="config",
               expected_results=["保存完善后的测试项目与评价细则数据"],
               source_ref="20.7.1.1测试项目、评价细则完善；FR-EVA-04",
               note=N(role="评价组长"), form_fields=["标号", "名称", "分值/权重", "说明/评分细则", "显示顺序"]),
            op(name="另存常用", category="config",
               expected_results=["将当前测试项与评价细则组合保存为常用项"],
               source_ref="20.7.1.1测试项目、评价细则完善；FR-EVA-04",
               note=N(role="评价组长"), form_fields=["名称"]),
            op(name="调整统计规则", category="config",
               expected_results=["保存成绩区间统计规则，判定规则为大于等于低值、小于高值"],
               source_ref="20.7.1.3评价确认；FR-EVA-02", note=N(role="评价组长")),
        ])

    # Step 6 结构
    m.add_structural("E-XM", "E-BMJL", "composition", "1:N", "business_ownership",
                     "项目拥有多条报名记录，报名记录随报名动作独立创建",
                     confidence="high",
                     note="判定(c)：B(报名记录)有独立创建动作「报名」且为 core；A(项目)为业务归属容器；dependent=无（文档未写报名记录下级实体）")
    m.add_structural("E-XM", "E-YP", "composition", "1:N", "business_ownership",
                     "项目下挂样品，样品有独立制备与核查动作",
                     confidence="high",
                     note="判定(c)：B(样品)有独立创建动作（样品制备方案编制与执行）且为 core；A(项目)为业务归属容器；dependent=无")
    m.add_structural("E-XM", "E-PJ", "composition", "1:N", "business_ownership",
                     "项目下挂多轮评价记录",
                     confidence="high",
                     note="判定(c)：B(项目评价)有独立创建动作「评价人员进行评价」且为 core；A(项目)为业务归属容器；dependent=无")
    m.add_structural("E-BMJL", "E-JFTZ", "composition", "1:1", "business_ownership",
                     "报名记录生成一张缴费通知单",
                     confidence="high",
                     note="判定(b)：B(缴费通知单)无独立创建动作，随报名记录创建自动入 initial，每条报名记录必有缴费通知单")
    m.add_structural("E-BZK", "E-XM", "reference", "1:N", "configuration_source",
                     "项目创建时依据标准库选择检测项目与子领域测试项",
                     confidence="medium",
                     note="判定(a)：A(标准库)为 B(项目)提供配置与分类来源且 B 独立创建；confidence=medium，依据为 20.4.2 标准库管理与 20.4.3 子领域测试项选择方式")

    # Step 7 分支
    m.add_branch_dimension(
        dimension="项目类型", entity="E-XM", values=["能力验证", "测量审核"],
        impact_scope="转换路径",
        evidence="③隐式分支：19.1 与 19.2 为平行流程表，创建落点次序互逆；20.8.3.1 项目类型下拉选项直给",
        branches=[
    {"value": "能力验证", "source_ref": "19.1能力验证提供者流程"},
    {"value": "测量审核", "source_ref": "19.2测量审核提供者流程"}
])
    m.add_branch_dimension(
        dimension="项目类型", entity="E-BMJL", values=["能力验证", "测量审核"],
        impact_scope="转换路径",
        evidence="③隐式分支：19.2 中「编制结果通知单」与 19.1 中「编制结果报告」为同一 (frm,to) 的不同动作",
        branches=[
    {"value": "能力验证", "source_ref": "19.1能力验证提供者流程"},
    {"value": "测量审核", "source_ref": "19.2测量审核提供者流程"}
])

    # Step 8 转换
    m.add_trans(tid="t01", entity="E-XM", dimension="项目状态", frm=None, to="待开始",
               action="设计方案编制", role="策划人员", preconditions=[],
               expected_results=["项目状态初始为待开始", "设计方案文件编制完成"], traits=["branch"],
               direction="forward", priority="P0", source_ref="19.1能力验证提供者流程",
               branch_values=["能力验证"],
               note={"branch_dimension": "项目类型",
                     "doc_identity": "能力验证分支：项目设计方案（项目建立后首次编制）",
                     "comment": "源自 e01；序判⓪（frm=None）；文档首现分支创建落点，initial 承载（R7 平行分支双创建）；与 t04 同 action 跨分支不同 frm，doc_identity 见本 note（R10）；见 D20"})
   
    m.add_trans(tid="t02", entity="E-XM", dimension="项目状态", frm=None, to="报名中",
               action="受理用户测量审核报名", role="项目管理员", preconditions=[],
               expected_results=["项目状态初始为报名中"], traits=["branch"],
               direction="forward", priority="P0", source_ref="19.2测量审核提供者流程",
               branch_values=["测量审核"],
               note={"branch_dimension": "项目类型", "comment": "源自 e02；平行分支创建，initial 承载见 t01，见 D20,序判⓪（frm=None）"})
    m.add_trans(tid="t03", entity="E-XM", dimension="项目状态", frm="待开始", to="报名中",
               action="能力验证计划发布", role="项目管理员",
               preconditions=[precond(text="项目处于待开始状态", ptype="state_ref",
                                      ref=state_ref("E-XM", "项目状态", "待开始"))],
               expected_results=["项目状态变为报名中"], traits=["branch"],
               direction="forward", priority="P0", source_ref="19.1能力验证提供者流程",
               branch_values=["能力验证"],
               note={"branch_dimension": "项目类型", "comment": "源自 e03；序判③"})
    m.add_trans(tid="t04", entity="E-XM", dimension="项目状态", frm="报名中", to="待开始",
               action="设计方案编制", role="策划人员",
               preconditions=[precond(text="项目处于报名中状态", ptype="state_ref",
                                      ref=state_ref("E-XM", "项目状态", "报名中"))],
               expected_results=["项目状态变为待开始", "设计方案文件编制完成"], traits=["branch"],
               direction="forward", priority="P0", source_ref="19.2测量审核提供者流程",
               branch_values=["测量审核"],
               note={"branch_dimension": "项目类型",
                     "doc_identity": "测量审核分支：项目设计方案（受理报名后编制）",
                     "comment": "源自 e04；序判④，语义forward（测量审核先受理报名后方案设计）；doc_identity 见本 note（R10）；见 D3"})

    m.add_trans(tid="t05", entity="E-XM", dimension="项目状态", frm="报名中", to="进行中",
               action="样品发放,作业指导书发送", role="项目管理员",
               preconditions=[precond(text="项目处于报名中状态", ptype="state_ref",
                                      ref=state_ref("E-XM", "项目状态", "报名中")),
                              precond(text="报名记录样品处于待发样状态", ptype="state_ref",
                                      ref=state_ref("E-BMJL", "报名记录样品状态", "待发样"))],
               expected_results=["项目状态变为进行中"], traits=["branch"],
               direction="forward", priority="P1", source_ref="19.1能力验证提供者流程",
               branch_values=["能力验证"],
               note={"branch_dimension": "项目类型", "inferred": True,
                     "comment": "源自 e05；序判③；「进行中」在流程表无落点，按 R5 B 补最小链；同动作聚合行按 §2.4 携子侧前置值（J8）；仅能力验证分支——19.2 流程表项目状态列自待开始后全空，测量审核分支归档见 t07b；见 D9"})

    m.add_trans(tid="t06", entity="E-XM", dimension="项目状态", frm="进行中", to="报告审核中",
               action="编制结果报告", role="策划人员",
               preconditions=[precond(text="项目处于进行中状态", ptype="state_ref",
                                      ref=state_ref("E-XM", "项目状态", "进行中")),
                              precond(text="报名记录处于结果已提交状态", ptype="state_ref",
                                      ref=state_ref("E-BMJL", "报名记录状态", "结果已提交"))],
               expected_results=["项目状态变为报告审核中"], traits=["branch"],
               direction="forward", priority="P1", source_ref="19.1能力验证提供者流程",
               branch_values=["能力验证"],
               note={"branch_dimension": "项目类型", "inferred": True,
                     "comment": "源自 e06；序判③；按 R5 B 补最小链；同动作聚合行按 §2.4 携子侧前置值（J8）；仅能力验证分支（测量审核对应动作为编制结果通知单，见 t28）；见 D9"})

    m.add_trans(tid="t07", entity="E-XM", dimension="项目状态", frm="报告审核中", to="已结束",
               action="记录归档", role="策划人员",
               preconditions=[precond(text="项目处于报告审核中状态", ptype="state_ref",
                                      ref=state_ref("E-XM", "项目状态", "报告审核中"))],
               expected_results=["项目状态变为已结束", "项目归档记录形成"], traits=["branch", "audit"],
               direction="forward", priority="P1", source_ref="19.1能力验证提供者流程",
               branch_values=["能力验证"],
               note={"branch_dimension": "项目类型", "inferred": True,
                     "doc_identity": "能力验证分支：项目归档记录（报告审核中结束后归档）",
                     "comment": "源自 e07；序判③；19.1 阶段叙述「项目验收总结：策划人员进行项目总结，记录归档」，按 R5 A 补边；与 t07b 同 action 跨分支不同 frm，doc_identity 见本 note（R10）；仅能力验证分支；见 D9、D9 修订"})

    m.add_trans(tid="t07b", entity="E-XM", dimension="项目状态", frm="待开始", to="已结束",
               action="记录归档", role="策划人员",
               preconditions=[precond(text="项目处于待开始状态", ptype="state_ref",
                                      ref=state_ref("E-XM", "项目状态", "待开始"))],
               expected_results=["项目状态变为已结束", "项目归档记录形成"], traits=["branch", "audit"],
               direction="forward", priority="P1", source_ref="19.2测量审核提供者流程",
               branch_values=["测量审核"],
               note={"branch_dimension": "项目类型", "inferred": True,
                     "doc_identity": "测量审核分支：项目归档记录（实施与结果通知完成后归档）",
                     "comment": "源自 e56；序判③；19.2 阶段叙述「归档阶段：文件收集，记录归档。结束：流程的终点」，按 R5 A 补边；与 t07 同 action 跨分支不同 frm，doc_identity 见本 note（R10）；见 D9 修订"})

    m.add_trans(tid="t08", entity="E-XM", dimension="通知状态", frm="未发送", to="待审核",
               action="样品领用登记", role="样品管理员",
               preconditions=[precond(text="通知处于未发送状态", ptype="state_ref",
                                      ref=state_ref("E-XM", "通知状态", "未发送"))],
               expected_results=["通知状态变为待审核"], traits=["branch"],
               direction="forward", priority="P1", source_ref="19.2测量审核提供者流程",
               branch_values=["测量审核"],
               note={"branch_dimension": "项目类型", "comment": "源自 e08；测量审核分支首现待审核落点;序判③"})
    m.add_trans(tid="t09", entity="E-XM", dimension="通知状态", frm="待审核", to="已审核",
               action="作业指导书编制", role="策划人员",
               preconditions=[precond(text="通知处于待审核状态", ptype="state_ref",
                                      ref=state_ref("E-XM", "通知状态", "待审核")),
                              precond(text="审核结果为通过", ptype="constraint",
                                      note={"comment": "分支值条件：19.2「待审核/退回/已审核」斜杠并列，见 D19"})],
               expected_results=["通知状态变为已审核"], traits=["branch", "audit"],
               direction="forward", priority="P1", source_ref="19.2测量审核提供者流程",
               branch_values=["测量审核"],
               note={"branch_dimension": "项目类型", "comment": "源自 e09；审核结果与目标状态 1:1，不注册分支维度，见 D19;序判③"})
    m.add_trans(tid="t10", entity="E-XM", dimension="通知状态", frm="待审核", to="退回",
               action="作业指导书编制", role="策划人员",
               preconditions=[precond(text="通知处于待审核状态", ptype="state_ref",
                                      ref=state_ref("E-XM", "通知状态", "待审核")),
                              precond(text="审核结果为退回", ptype="constraint",
                                      note={"comment": "分支值条件，见 D19"})],
               expected_results=["通知状态变为退回"], traits=["branch", "rollback"],
               direction="backward", priority="P1", source_ref="19.2测量审核提供者流程",
               branch_values=["测量审核"],
               note={"branch_dimension": "项目类型", "comment": "源自 e10；序判③，退回类 backward;将「序判③，退回类 backward」改为「序判③，语义backward（退回类，R11 ①）」"})
    m.add_trans(tid="t11", entity="E-XM", dimension="通知状态", frm="退回", to="待审核",
               action="作业指导书编制", role="策划人员",
               preconditions=[precond(text="通知处于退回状态", ptype="state_ref",
                                      ref=state_ref("E-XM", "通知状态", "退回"))],
               expected_results=["通知状态变为待审核"], traits=["branch"],
               direction="forward", priority="P2", source_ref="19.2测量审核提供者流程",
               branch_values=["测量审核"],
               note={"branch_dimension": "项目类型", "inferred": True,
                     "comment": "源自 e11；「退回」无出边，按 R5 补链，动作取同阶段原文动词；见 D22；序判④，语义forward（退回后重新提交审核）"})
    m.add_trans(tid="t12", entity="E-XM", dimension="通知状态", frm="已审核", to="已发送",
               action="能力验证预通知", role="项目管理员",
               preconditions=[precond(text="通知处于已审核状态", ptype="state_ref",
                                      ref=state_ref("E-XM", "通知状态", "已审核")),
                              precond(text="报名记录处于报名成功状态", ptype="state_ref",
                                      ref=state_ref("E-BMJL", "报名记录状态", "报名成功"))],
               expected_results=["通知状态变为已发送", "预通知文件发送"], traits=["branch"],
               direction="forward", priority="P0", source_ref="19.2测量审核提供者流程",
               branch_values=["测量审核"],
               note={"branch_dimension": "项目类型",
                     "doc_identity": "测量审核分支：能力验证预通知（作业指导书审核通过后发送）",
                     "comment": "源自 e12；序判③；同动作同批改变 E-BMJL 报名记录状态（R6），父侧按 §2.4 携子侧前置值；与 t13 同 action 跨分支不同 frm，doc_identity 见本 note（R10）；见 D28"})

    m.add_trans(tid="t13", entity="E-XM", dimension="通知状态", frm="未发送", to="已发送",
               action="能力验证预通知", role="项目管理员",
               preconditions=[precond(text="通知处于未发送状态", ptype="state_ref",
                                      ref=state_ref("E-XM", "通知状态", "未发送")),
                              precond(text="报名记录处于报名成功状态", ptype="state_ref",
                                      ref=state_ref("E-BMJL", "报名记录状态", "报名成功"))],
               expected_results=["通知状态变为已发送", "预通知文件发送"], traits=["branch"],
               direction="forward", priority="P0", source_ref="19.1能力验证提供者流程",
               branch_values=["能力验证"],
               note={"branch_dimension": "项目类型",
                     "doc_identity": "能力验证分支：能力验证预通知（计划发布后直接发送，无作业指导书审核环节）",
                     "comment": "源自 e13；序判③；「已发送/待确认」斜杠按 §2.3 第二步读快照；与 t12 同 action 跨分支不同 frm，doc_identity 见本 note（R10）；见 D23"})

    m.add_trans(tid="t14", entity="E-XM", dimension="通知状态", frm="已发送", to="待确认",
               action="能力验证预通知", role="项目管理员",
               preconditions=[precond(text="通知处于已发送状态", ptype="state_ref",
                                      ref=state_ref("E-XM", "通知状态", "已发送")),
                              precond(text="报名记录处于报名成功状态", ptype="state_ref",
                                      ref=state_ref("E-BMJL", "报名记录状态", "报名成功"))],
               expected_results=["通知状态变为待确认"], traits=["branch"],
               direction="forward", priority="P0",
               source_ref="19.1能力验证提供者流程；19.2测量审核提供者流程",
               branch_values=["能力验证", "测量审核"],
               note={"comment": "源自 e14；序判④，语义forward（先发送、后进入待确认）；快照第二落点（同 action/actor）；两分支共有，按 J13 显式声明全部分支值（R12 共有不声明，见 D32）；见 D23"})

    m.add_trans(tid="t15", entity="E-XM", dimension="通知状态", frm="待确认", to="已确认",
               action="样品发放,作业指导书发送", role="项目管理员",
               preconditions=[precond(text="通知处于待确认状态", ptype="state_ref",
                                      ref=state_ref("E-XM", "通知状态", "待确认")),
                              precond(text="报名记录样品处于待发样状态", ptype="state_ref",
                                      ref=state_ref("E-BMJL", "报名记录样品状态", "待发样"))],
               expected_results=["通知状态变为已确认"], traits=["branch"],
               direction="forward", priority="P0",
               source_ref="19.1能力验证提供者流程；19.2测量审核提供者流程",
               branch_values=["能力验证", "测量审核"],
               note={"comment": "源自 e15；序判③；同动作同批改变 E-BMJL 报名记录样品状态（R6），父侧按 §2.4 携子侧前置值；两分支共有，按 J13 显式声明全部分支值（见 D32）"})

    m.add_trans(tid="t16", entity="E-YP", dimension="样品状态", frm="待核查", to="已核查",
               action="样品核查", role="样品管理员",
               preconditions=[precond(text="样品处于待核查状态", ptype="state_ref",
                                      ref=state_ref("E-YP", "样品状态", "待核查"))],
               expected_results=["样品状态变为已核查"], traits=["audit", "branch"],
               direction="forward", priority="P0",
               source_ref="19.1能力验证提供者流程；19.2测量审核提供者流程",
               branch_values=["能力验证", "测量审核"],
               note={"comment": "源自 e16；序判③；「已核查、待发样」顿号按 §2.3 第一步判并列描述，已核查落 E-YP、待发样落 E-BMJL（R6 拆事件）；两分支共有，按 J13 显式声明全部分支值（见 D32）"})

    m.add_trans(tid="t17", entity="E-YP", dimension="样品状态", frm="已核查", to="待核查",
               action="参加者测试与结果提交", role="能力验证参加者",
               preconditions=[precond(text="样品处于已核查状态", ptype="state_ref",
                                      ref=state_ref("E-YP", "样品状态", "已核查"))],
               expected_results=["样品状态变为待核查"], traits=["rollback", "branch"],
               direction="backward", priority="P1",
               source_ref="19.1能力验证提供者流程；19.2测量审核提供者流程",
               branch_values=["能力验证", "测量审核"],
               note={"comment": "源自 e17；序判④，backward（还样后重新待核查）；两分支共有，按 J13 显式声明全部分支值（见 D32）"})

    m.add_trans(tid="t18", entity="E-YP", dimension="样品状态", frm="待核查", to="已核查",
               action="结果报告回收", role="项目管理员",
               preconditions=[precond(text="样品处于待核查状态", ptype="state_ref",
                                      ref=state_ref("E-YP", "样品状态", "待核查"))],
               expected_results=["样品状态变为已核查"], traits=["branch"],
               direction="forward", priority="P1", source_ref="19.2测量审核提供者流程",
               branch_values=["测量审核"],
               note={"branch_dimension": "项目类型", "comment": "源自 e18；测量审核分支「返样」后二次核查，动作与 t16 不同故分立；序判③"})

    m.add_trans(tid="t19", entity="E-BMJL", dimension="报名记录状态", frm=None, to="报名待审核",
               action="报名", role="能力验证参加者",
               preconditions=[precond(text="项目处于报名中状态", ptype="state_ref",
                                      ref=state_ref("E-XM", "项目状态", "报名中")),
                              precond(text="实验室处于启用状态", ptype="state_ref",
                                      ref=state_ref("E-LAB", "状态", "启用"))],
               expected_results=["报名记录状态初始为报名待审核", "报名记录样品状态初始为待发样",
                                  "费用状态初始为待缴费", "发票状态初始为待开票"],
               traits=["audit"], direction="forward", priority="P0",
               source_ref="19.1能力验证提供者流程；19.2测量审核提供者流程",
               note={"comment": "源自 e19；首条创建转换承载多面出生值（R7②）；父状态非本动作同批建立，故携 E-XM 门禁（R7①）；实验室门禁依据 20.3.1"})
    m.add_trans(tid="t20", entity="E-BMJL", dimension="报名记录状态", frm="报名待审核", to="已撤销",
               action="撤销报名", role="能力验证参加者",
               preconditions=[precond(text="报名记录处于报名待审核状态", ptype="state_ref",
                                      ref=state_ref("E-BMJL", "报名记录状态", "报名待审核"))],
               expected_results=["报名记录状态变为已撤销"], traits=["rollback"],
               direction="backward", priority="P1", source_ref="19.1能力验证提供者流程",
               note={"inferred": True,
                     "comment": "源自 e20；「报名待审核/已撤销」斜杠按 §2.3 第二步，已撤销为撤销类后继态不得立为第二出生行，回推 frm=报名待审核并 inferred 补动作（R9）；见 D24；序判③，语义backward（撤销类，R11 ①）"})
    m.add_trans(tid="t21", entity="E-BMJL", dimension="报名记录状态", frm="报名待审核", to="报名成功",
               action="报名审核", role="项目管理员",
               preconditions=[precond(text="报名记录处于报名待审核状态", ptype="state_ref",
                                      ref=state_ref("E-BMJL", "报名记录状态", "报名待审核")),
                              precond(text="缴费通知单处于未发送状态", ptype="state_ref",
                                      ref=state_ref("E-JFTZ", "单据状态", "未发送")),
                              precond(text="审核结果为通过", ptype="constraint",
                                      note={"comment": "分支值条件：19.1「报名退回/成功」斜杠并列，见 D19"})],
               expected_results=["报名记录状态变为报名成功"], traits=["audit"],
               direction="forward", priority="P0",
               source_ref="19.1能力验证提供者流程；19.2测量审核提供者流程",
               note={"comment": "源自 e21；序判③；同动作同批改变 E-JFTZ 单据状态（R6），聚合行按 §2.4 携子侧前置值（J8）；见 t39"})

    m.add_trans(tid="t22", entity="E-BMJL", dimension="报名记录状态", frm="报名待审核", to="报名退回",
               action="报名审核", role="项目管理员",
               preconditions=[precond(text="报名记录处于报名待审核状态", ptype="state_ref",
                                      ref=state_ref("E-BMJL", "报名记录状态", "报名待审核")),
                              precond(text="缴费通知单处于未发送状态", ptype="state_ref",
                                      ref=state_ref("E-JFTZ", "单据状态", "未发送")),
                              precond(text="审核结果为退回", ptype="constraint",
                                      note={"comment": "分支值条件，见 D19"})],
               expected_results=["报名记录状态变为报名退回"], traits=["rollback", "audit"],
               direction="backward", priority="P1",
               source_ref="19.1能力验证提供者流程；19.2测量审核提供者流程",
               note={"comment": "源自 e22；序判③，语义backward（退回类，R11 ①）；报名退回判终态；同动作同批改变 E-JFTZ 单据状态（R6），聚合行携子侧前置值（J8）；见 t39"})

    m.add_trans(tid="t23", entity="E-BMJL", dimension="报名记录状态", frm="报名成功", to="结果待提交",
               action="能力验证预通知", role="项目管理员",
               preconditions=[precond(text="报名记录处于报名成功状态", ptype="state_ref",
                                      ref=state_ref("E-BMJL", "报名记录状态", "报名成功"))],
               expected_results=["报名记录状态变为结果待提交"], traits=[],
               direction="forward", priority="P0",
               source_ref="19.1能力验证提供者流程；19.2测量审核提供者流程",
               note={"comment": "源自 e23；与 t12/t13/t14 同动作，转换 note 互引（R6） ；序判③"})
    m.add_trans(tid="t24", entity="E-BMJL", dimension="报名记录状态", frm="结果待提交", to="结果已提交",
               action="参加者测试与结果提交", role="能力验证参加者",
               preconditions=[precond(text="报名记录处于结果待提交状态", ptype="state_ref",
                                      ref=state_ref("E-BMJL", "报名记录状态", "结果待提交"))],
               expected_results=["报名记录状态变为结果已提交"], traits=["audit"],
               direction="forward", priority="P0",
               source_ref="19.1能力验证提供者流程；19.2测量审核提供者流程",
               note={"comment": "源自 e24；同动作同批改变报名记录样品状态与 E-YP 样品状态（R6），见 t32/t33/t17；序判③"})
    m.add_trans(tid="t25", entity="E-BMJL", dimension="报名记录状态", frm="结果已提交", to="结果退回修改",
               action="结果报告回收", role="项目管理员",
               preconditions=[precond(text="报名记录处于结果已提交状态", ptype="state_ref",
                                      ref=state_ref("E-BMJL", "报名记录状态", "结果已提交"))],
               expected_results=["报名记录状态变为结果退回修改"], traits=["rollback"],
               direction="backward", priority="P1",
               source_ref="19.1能力验证提供者流程；19.2测量审核提供者流程",
               note={"comment": "源自 e25；「结果已提交/结果退回修改」斜杠按 §2.3 第二步，拆为持续与新增落点，frm=结果已提交；见 D25；序判③，语义backward（退回类，R11 ①）"})
    m.add_trans(tid="t26", entity="E-BMJL", dimension="报名记录状态", frm="结果退回修改", to="结果已提交",
               action="参加者测试与结果提交", role="能力验证参加者",
               preconditions=[precond(text="报名记录处于结果退回修改状态", ptype="state_ref",
                                      ref=state_ref("E-BMJL", "报名记录状态", "结果退回修改"))],
               expected_results=["报名记录状态变为结果已提交"], traits=[],
               direction="forward", priority="P1", source_ref="19.1能力验证提供者流程",
               note={"inferred": True,
                     "comment": "源自 e26；序判④（结果退回修改后于结果已提交）判 backward，语义 forward（退回后重新提交构成循环）；见 D21"})
    m.add_trans(tid="t27", entity="E-BMJL", dimension="报名记录状态", frm="结果已提交", to="报告/证书审核中",
               action="编制结果报告", role="策划人员",
               preconditions=[precond(text="报名记录处于结果已提交状态", ptype="state_ref",
                                      ref=state_ref("E-BMJL", "报名记录状态", "结果已提交"))],
               expected_results=["报名记录状态变为报告/证书审核中"], traits=["branch", "audit"],
               direction="forward", priority="P0", source_ref="19.1能力验证提供者流程",
               branch_values=["能力验证"],
               note={"branch_dimension": "项目类型", "comment": "源自 e27；能力验证分支动作词，与 t28 同 (frm,to) 不同动作，按路径分声明；序判③"})
    m.add_trans(tid="t28", entity="E-BMJL", dimension="报名记录状态", frm="结果已提交", to="报告/证书审核中",
               action="编制结果通知单", role="策划人员",
               preconditions=[precond(text="报名记录处于结果已提交状态", ptype="state_ref",
                                      ref=state_ref("E-BMJL", "报名记录状态", "结果已提交"))],
               expected_results=["报名记录状态变为报告/证书审核中"], traits=["branch", "audit"],
               direction="forward", priority="P0", source_ref="19.2测量审核提供者流程",
               branch_values=["测量审核"],
               note={"branch_dimension": "项目类型", "comment": "源自 e28；测量审核分支动作词，与 t27 同 (frm,to) 不同动作；序判③"})
    m.add_trans(tid="t29", entity="E-BMJL", dimension="报名记录状态", frm="报告/证书审核中", to="报告/证书已发布",
               action="发放结果报告和证书", role="项目管理员",
               preconditions=[precond(text="报名记录处于报告/证书审核中状态", ptype="state_ref",
                                      ref=state_ref("E-BMJL", "报名记录状态", "报告/证书审核中"))],
               expected_results=["报名记录状态变为报告/证书已发布"], traits=["audit"],
               direction="forward", priority="P0",
               source_ref="19.1能力验证提供者流程；19.2测量审核提供者流程",
               note={"comment": "源自 e29；技术主管审核与授权签字人批准均停留原情形，按 §2.1 落点③ 不立自环事件，见 D15"})

    m.add_trans(tid="t30", entity="E-BMJL", dimension="报名记录样品状态", frm=None, to="待发样",
               action="报名", role="能力验证参加者",
               preconditions=[precond(text="项目处于报名中状态", ptype="state_ref",
                                      ref=state_ref("E-XM", "项目状态", "报名中"))],
               expected_results=["报名记录样品状态初始为待发样", "费用状态初始为待缴费", "发票状态初始为待开票"],
               traits=[], direction="forward", priority="P0", source_ref="19.1能力验证提供者流程",
               note={"comment": "源自 e30；序判⓪（frm=None）；拆行本面为报名记录样品状态，多面出生承载见 t19（R7②）；父实体 E-XM 门禁与 t19 同值（J9）；费用/发票初始值为同动作出生值，按 J10 回喂在此声明；见 D31"})

    m.add_trans(tid="t31", entity="E-BMJL", dimension="报名记录样品状态", frm="待发样", to="已发样",
               action="样品发放,作业指导书发送", role="项目管理员",
               preconditions=[precond(text="报名记录样品处于待发样状态", ptype="state_ref",
                                      ref=state_ref("E-BMJL", "报名记录样品状态", "待发样"))],
               expected_results=["报名记录样品状态变为已发样"], traits=[],
               direction="forward", priority="P0",
               source_ref="19.1能力验证提供者流程；19.2测量审核提供者流程",
               note={"comment": "源自 e31；与 t15 同动作，转换 note 互引（R6）；序判③"})
    m.add_trans(tid="t32", entity="E-BMJL", dimension="报名记录样品状态", frm="已发样", to="已还样",
               action="参加者测试与结果提交", role="能力验证参加者",
               preconditions=[precond(text="报名记录样品处于已发样状态", ptype="state_ref",
                                      ref=state_ref("E-BMJL", "报名记录样品状态", "已发样"))],
               expected_results=["报名记录样品状态变为已还样"], traits=[],
               direction="forward", priority="P1", source_ref="19.1能力验证提供者流程",
               note={"comment": "源自 e32；「已还样、待核查/无需还样」顿号与斜杠混合，按 §2.3 拆解，见 D5；序判③"})
    m.add_trans(tid="t33", entity="E-BMJL", dimension="报名记录样品状态", frm="已发样", to="无需还样",
               action="参加者测试与结果提交", role="能力验证参加者",
               preconditions=[precond(text="报名记录样品处于已发样状态", ptype="state_ref",
                                      ref=state_ref("E-BMJL", "报名记录样品状态", "已发样"))],
               expected_results=["报名记录样品状态变为无需还样"], traits=[],
               direction="forward", priority="P1", source_ref="19.1能力验证提供者流程",
               note={"comment": "源自 e33；与 t32 为互斥落点但无可注册分支维度（「是否需还样」与目标状态 1:1，触 R4 禁令），按规则缺位处理不声明 branch_values；见 D5；序判③ "})

    m.add_trans(tid="t34", entity="E-BMJL", dimension="费用状态", frm=None, to="待缴费",
               action="报名", role="能力验证参加者",
               preconditions=[precond(text="项目处于报名中状态", ptype="state_ref",
                                      ref=state_ref("E-XM", "项目状态", "报名中"))],
               expected_results=["费用状态初始为待缴费", "发票状态初始为待开票"],
               traits=[], direction="forward", priority="P0",
               source_ref="19.1能力验证提供者流程；19.2测量审核提供者流程",
               note={"comment": "源自 e34；序判⓪（frm=None）；拆行本面为费用状态，多面出生见 t19（R7②）；父门禁与 t19 同值（J9）；发票初始值按 J10 回喂声明；见 D31"})

    m.add_trans(tid="t35", entity="E-BMJL", dimension="费用状态", frm="待缴费", to="已缴费",
               action="缴费", role="能力验证参加者",
               preconditions=[precond(text="费用处于待缴费状态", ptype="state_ref",
                                      ref=state_ref("E-BMJL", "费用状态", "待缴费"))],
               expected_results=["费用状态变为已缴费"], traits=["audit"],
               direction="forward", priority="P0",
               source_ref="19.1能力验证提供者流程；19.2测量审核提供者流程",
               note={"comment": "源自 e35；20.5.2.1 允许多次付款，故本转换可重复触发而不设金额校验；序判③"})

    m.add_trans(tid="t36", entity="E-BMJL", dimension="发票状态", frm=None, to="待开票",
               action="报名", role="能力验证参加者",
               preconditions=[precond(text="项目处于报名中状态", ptype="state_ref",
                                      ref=state_ref("E-XM", "项目状态", "报名中"))],
               expected_results=["发票状态初始为待开票"], traits=[],
               direction="forward", priority="P0",
               source_ref="19.1能力验证提供者流程；19.2测量审核提供者流程",
               note={"comment": "源自 e36；序判⓪（frm=None）；拆行本面为发票状态，多面出生见 t19（R7②）；父门禁与 t19 同值（J9）"})

    m.add_trans(tid="t37", entity="E-BMJL", dimension="发票状态", frm="待开票", to="已开票",
               action="发票开具", role="财务管理人员",
               preconditions=[precond(text="发票处于待开票状态", ptype="state_ref",
                                      ref=state_ref("E-BMJL", "发票状态", "待开票"))],
               expected_results=["发票状态变为已开票"], traits=["audit"],
               direction="forward", priority="P0",
               source_ref="19.1能力验证提供者流程；19.2测量审核提供者流程",
               note={"comment": "源自 e37；19.1「发票开具」行费用状态为「已缴费/未缴费」并列，判为条件描述（开票不改变费用状态），见 D12；序判③"})

    m.add_trans(tid="t38", entity="E-JFTZ", dimension="单据状态", frm=None, to="未发送",
               action="报名", role="能力验证参加者", preconditions=[],
               expected_results=["单据状态初始为未发送"], traits=[],
               direction="forward", priority="P0",
               source_ref="19.1能力验证提供者流程；19.2测量审核提供者流程",
               note={"comment": "源自 e38；父状态由本动作同批建立，不携 state_ref（R7① 同动作共创建）"})
    m.add_trans(tid="t39", entity="E-JFTZ", dimension="单据状态", frm="未发送", to="已发送",
               action="报名审核", role="项目管理员",
               preconditions=[precond(text="缴费通知单处于未发送状态", ptype="state_ref",
                                      ref=state_ref("E-JFTZ", "单据状态", "未发送"))],
               expected_results=["单据状态变为已发送"], traits=[],
               direction="forward", priority="P0",
               source_ref="19.1能力验证提供者流程；19.2测量审核提供者流程",
               note={"comment": "源自 e39；与 t21/t22 同动作，转换 note 互引（R6）；序判③"})

    m.add_trans(tid="t40", entity="E-LAB", dimension="状态", frm=None, to="待审核",
               action="新增实验室信息", role="能力验证参加者", preconditions=[],
               expected_results=["状态初始为待审核"], traits=["audit"],
               direction="forward", priority="P0", source_ref="20.3.1实验室信息",
               note={"comment": "源自 e40；20.3.1「机构新增/修改实验室信息后需经管理用户审核通过后方可用于项目报名」；序判⓪（frm=None）"})
    m.add_trans(tid="t41", entity="E-LAB", dimension="状态", frm="启用", to="待审核",
               action="修改实验室信息", role="能力验证参加者",
               preconditions=[precond(text="实验室处于启用状态", ptype="state_ref",
                                      ref=state_ref("E-LAB", "状态", "启用"))],
               expected_results=["状态变为待审核"], traits=["rollback"],
               direction="backward", priority="P1", source_ref="20.3.1实验室信息",
               note={"inferred": True,
                     "comment": "源自 e41；20.3.1 明确「修改」亦需审核，20.4.1.3 管理侧修改未述状态变化，判机构侧修改回待审核；见 D14；序判④，backward（修改后回退至待审核）"})
    m.add_trans(tid="t42", entity="E-LAB", dimension="状态", frm="待审核", to="启用",
               action="实验室审核", role="系统管理人员",
               preconditions=[precond(text="实验室处于待审核状态", ptype="state_ref",
                                      ref=state_ref("E-LAB", "状态", "待审核")),
                              precond(text="审核结果为通过", ptype="constraint",
                                      note={"comment": "分支值条件：20.4.1.2 审核结果单选 通过/退回修改，见 D19"})],
               expected_results=["状态变为启用", "为当前数据生成快照记录"], traits=["audit"],
               direction="forward", priority="P0", source_ref="20.4.1.2实验室审核；FR-LAB-02",
               note={"comment": "源自 e42；审核通过时审核意见可为空；序判③"})
    m.add_trans(tid="t43", entity="E-LAB", dimension="状态", frm="待审核", to="已退回",
               action="实验室审核", role="系统管理人员",
               preconditions=[precond(text="实验室处于待审核状态", ptype="state_ref",
                                      ref=state_ref("E-LAB", "状态", "待审核")),
                              precond(text="审核结果为退回修改", ptype="constraint",
                                      note={"comment": "分支值条件，见 D19"})],
               expected_results=["状态变为已退回"], traits=["rollback", "audit"],
               direction="backward", priority="P1", source_ref="20.4.1.2实验室审核；FR-LAB-02",
               note={"comment": "源自 e43；退回修改时必须填写审核意见；序判③，语义backward（退回类，R11 ①）"})
    m.add_trans(tid="t44", entity="E-LAB", dimension="状态", frm="启用", to="停用",
               action="停用", role="系统管理人员",
               preconditions=[precond(text="实验室处于启用状态", ptype="state_ref",
                                      ref=state_ref("E-LAB", "状态", "启用"))],
               expected_results=["状态变为停用，列表刷新"], traits=[],
               direction="lateral", priority="P1", source_ref="20.4.1.1实验室列表与查询；FR-LAB-01",
               note={"comment": "源自 e44；侧挂类 lateral（R11 ②）"})
    m.add_trans(tid="t45", entity="E-LAB", dimension="状态", frm="停用", to="启用",
               action="启用", role="系统管理人员",
               preconditions=[precond(text="实验室处于停用状态", ptype="state_ref",
                                      ref=state_ref("E-LAB", "状态", "停用"))],
               expected_results=["状态变为启用，列表刷新"], traits=[],
               direction="resume", priority="P1", source_ref="20.4.1.1实验室列表与查询；FR-LAB-01",
               note={"comment": "源自 e45；恢复类 resume（R11 ①）"})

    m.add_trans(tid="t46", entity="E-BZK", dimension="状态", frm=None, to="启用",
               action="新增标准库", role="系统管理人员", preconditions=[],
               expected_results=["状态初始为启用"], traits=[],
               direction="forward", priority="P0", source_ref="20.4.2.2新增标准库；FR-STD-02",
               note={"comment": "源自 e46；新增表单状态为单选必填，取启用为首现落点；序判⓪（frm=None）"})
    m.add_trans(tid="t47", entity="E-BZK", dimension="状态", frm="启用", to="停用",
               action="停用", role="系统管理人员",
               preconditions=[precond(text="标准库处于启用状态", ptype="state_ref",
                                      ref=state_ref("E-BZK", "状态", "启用"))],
               expected_results=["状态变为停用，列表刷新"], traits=[],
               direction="lateral", priority="P1", source_ref="20.4.2.5停用/启用标准库；FR-STD-05",
               note={"comment": "源自 e47；侧挂类 lateral；停用后项目创建不可选择，见 BR b08；R11 ②（to 侧挂，lateral）"})
    m.add_trans(tid="t48", entity="E-BZK", dimension="状态", frm="停用", to="启用",
               action="启用", role="系统管理人员",
               preconditions=[precond(text="标准库处于停用状态", ptype="state_ref",
                                      ref=state_ref("E-BZK", "状态", "停用"))],
               expected_results=["状态变为启用，列表刷新"], traits=[],
               direction="resume", priority="P1", source_ref="20.4.2.5停用/启用标准库；FR-STD-05",
               note={"comment": "源自 e48；恢复类 resume；R11 ①（恢复类，resume）"})

    m.add_trans(tid="t49", entity="E-PJ", dimension="评价状态", frm=None, to="进行中",
               action="评价人员进行评价", role="评价人员",
               preconditions=[precond(text="项目处于进行中状态", ptype="state_ref",
                                      ref=state_ref("E-XM", "项目状态", "进行中"))],
               expected_results=["评价状态初始为进行中"], traits=[],
               direction="forward", priority="P0", source_ref="20.7.1.2协同评价；FR-EVA-01",
               note={"comment": "源自 e49；序判⓪（frm=None）；父实体 E-XM 门禁按 D9 推断链取评价阶段状态「进行中」（19.1 流程表该列空，持续未变）；新建项目时项目管理员选择评价人员，首个被选者默认为评价组长；见 D35"})

    m.add_trans(tid="t50", entity="E-PJ", dimension="评价状态", frm="进行中", to="已关闭",
               action="结果确认", role="评价组长",
               preconditions=[precond(text="评价处于进行中状态", ptype="state_ref",
                                      ref=state_ref("E-PJ", "评价状态", "进行中"))],
               expected_results=["评价状态变为已关闭", "当前结果正式提交为项目最终评价结果"], traits=["audit"],
               direction="forward", priority="P0", source_ref="20.7.1.3评价确认；FR-EVA-02",
               note={"comment": "源自 e50；「项目评价状态关闭」为该维度唯一状态变化语句，建维依据见 D16 ；序判③"})
    m.add_trans(tid="t51", entity="E-PJ", dimension="评价状态", frm="已关闭", to="进行中",
               action="退回修改", role="评价组长",
               preconditions=[precond(text="评价处于已关闭状态", ptype="state_ref",
                                      ref=state_ref("E-PJ", "评价状态", "已关闭"))],
               expected_results=["评价状态变为进行中", "当前评价结果保存为历史结果"], traits=["rollback"],
               direction="backward", priority="P1", source_ref="20.7.1.3评价确认；FR-EVA-02",
               note={"comment": "源自 e51；「开启下一轮评价」，回退类 backward；序判④，backward（回退类，R11 ①）"})
    m.add_trans(tid="t52", entity="E-XM", dimension="通知状态", frm=None, to="未发送",
               action="能力验证计划发布", role="项目管理员", preconditions=[],
               expected_results=["通知状态初始为未发送"], traits=["branch"],
               direction="forward", priority="P0", source_ref="19.1能力验证提供者流程",
               branch_values=["能力验证"],
               note={"branch_dimension": "项目类型",
                     "comment": "源自 e52；通知状态首现于 19.1 能力验证计划发布行（R7⑤ 平行流程各分支独立判定首现）；initial 由本条承载（R7 平行分支双创建）；与 t03 同动作拆行（R6），门禁见 t03；见 D28"})
    m.add_trans(tid="t52b", entity="E-XM", dimension="通知状态", frm=None, to="未发送",
               action="发票开具", role="财务管理人员",
               preconditions=[precond(text="发票处于待开票状态", ptype="state_ref",
                                      ref=state_ref("E-BMJL", "发票状态", "待开票"))],
               expected_results=["通知状态初始为未发送"], traits=["branch"],
               direction="forward", priority="P0", source_ref="19.2测量审核提供者流程",
               branch_values=["测量审核"],
               note={"branch_dimension": "项目类型",
                     "comment": "源自 e53；序判⓪（frm=None）；测量审核分支首现于 19.2 发票开具行；平行分支创建，initial 承载见 t52；同动作聚合行按 §2.4 携子侧前置值（J8）；见 D28"})

    m.add_trans(tid="t53", entity="E-YP", dimension="样品状态", frm=None, to="待核查",
               action="缴费", role="能力验证参加者",
               preconditions=[precond(text="项目处于报名中状态", ptype="state_ref",
                                      ref=state_ref("E-XM", "项目状态", "报名中"))],
               expected_results=["样品状态初始为待核查"], traits=["branch"],
               direction="forward", priority="P0", source_ref="19.1能力验证提供者流程",
               branch_values=["能力验证"],
               note={"branch_dimension": "项目类型",
                     "comment": "源自 e54；序判⓪（frm=None）；样品状态首现于 19.1 缴费行（R7⑤）；initial 由本条承载（R7 平行分支双创建）；父实体 E-XM 门禁取 19.1 缴费行项目状态「报名中」（J9）；与 t35 同动作拆行（R6）；见 D28、D35"})
    m.add_trans(tid="t53b", entity="E-YP", dimension="样品状态", frm=None, to="待核查",
               action="样品领用登记", role="样品管理员",
               preconditions=[precond(text="项目处于待开始状态", ptype="state_ref",
                                      ref=state_ref("E-XM", "项目状态", "待开始"))],
               expected_results=["样品状态初始为待核查"], traits=["branch"],
               direction="forward", priority="P0", source_ref="19.2测量审核提供者流程",
               branch_values=["测量审核"],
               note={"branch_dimension": "项目类型",
                     "comment": "源自 e55；序判⓪（frm=None）；测量审核分支首现于 19.2 样品领用登记行；平行分支创建，initial 承载见 t53；父实体 E-XM 门禁取 19.2 该行持续状态「待开始」（J9）；与 t08 同动作（R6）；见 D28、D35"})

    # ===== op-转换关联（R14）=====
    m.link_op_transition("E-BMJL", "上传付款单", ["t35"],
                         note={"comment": "action 语义为缴费，frm=待缴费、to=已缴费"})
    m.link_op_transition("E-BMJL", "发票上传", ["t37"],
                         note={"comment": "action 语义为开票，frm=待开票、to=已开票；跨实体目标 E-BMJL"})
    m.link_op_transition("E-BMJL", "结果填写与上传", ["t24", "t26"],
                         note={"comment": "首次提交走 t24，退回后重新提交走 t26"})
    m.link_op_transition("E-LAB", "实验室审核", ["t42", "t43"],
                         note={"comment": "审核结果通过走 t42，退回修改走 t43"})
    m.link_op_transition("E-LAB", "修改实验室信息", ["t41"],
                         note={"comment": "修改后回待审核"})
    m.link_op_transition("E-LAB", "停用", ["t44"])
    m.link_op_transition("E-LAB", "启用", ["t45"])
    m.link_op_transition("E-BZK", "新增标准库", ["t46"])
    m.link_op_transition("E-BZK", "停用", ["t47"])
    m.link_op_transition("E-BZK", "启用", ["t48"])
    m.link_op_transition("E-YP", "样品核查", ["t16"])
    m.link_op_transition("E-JFTZ", "发送缴费通知", ["t39"])
    m.link_op_transition("E-PJ", "评价", ["t49"])
    m.link_op_transition("E-PJ", "结果确认", ["t50"])
    m.link_op_transition("E-PJ", "退回修改", ["t51"])

    # Step 10 因果：零调用豁免，见 D7
    # Step 11 约束
    m.add_xc(xid="x01", source_entity="E-LAB", source_transition="t44", source_state="停用",
             target_entity="E-BMJL", target_transition="t19",
             target_dimension="报名记录状态",
             target_condition="报名待审核",
             desc="实验室停用后不可用于项目报名，该实验室名下的报名记录创建被阻断；"
                  "属阻断型联动：源状态变更后抑制目标实体的创建转换，而非在目标侧同步初始化状态",
             source_ref="20.4.1.1实验室列表与查询；FR-LAB-01",
             xc_source="联动")

    m.add_br(bid="b01", category="restrictive",
             desc="在网络和服务器正常运行的情况下，平台应支持至少 300 个同时在线用户数；并发 100 时，每个页面响应时间不超过 5 秒；单次报名操作成功率应达到 95%以上",
             entities_involved=["E-XM", "E-BMJL"], source_ref="21.3性能要求", restrictive=True,
             constrained_entity="E-XM",
             note={"branch_dimension": "项目类型",
                   "comment": "语义类别 performance，框架枚举无 performance，按回喂降级 restrictive，见 D27（反例集禁止 performance 塞 timing）；restrictive 命中 至少300、不超过5秒、95%以上；代表实体：E-XM，平台级性能指标为对称规则，取项目实体为代表；branch_dimension 承载说明：性能指标对能力验证与测量审核两分支同文适用，b01 的 entities_involved 同时覆盖两处项目类型注册，见 D29"})

    m.add_br(bid="b02", category="restrictive",
             desc="平台在系统设计和系统运维过程遵循等保二级并达到验收标准",
             entities_involved=["E-XM"], source_ref="21.2安全要求", restrictive=True,
             note={"comment": "语义类别 security；框架枚举无 security，降级 restrictive；restrictive 命中'遵循''达到验收标准'"})
    m.add_br(bid="b03", category="restrictive",
             desc="系统对关键操作自动记录操作者身份、时间戳、操作细节及结果，生成不可篡改的审计日志，确保所有操作均可追踪和复核",
             entities_involved=["E-XM", "E-BMJL", "E-LAB"],
             source_ref="20.11.1.2安全性相关内容优化；FR-OTH-02", restrictive=True,
             constrained_entity="E-XM",
             note={"comment": "语义类别 security（反例集：审计日志不可篡改属 security），框架枚举无 security，按回喂降级 restrictive，见 D27；restrictive 命中 不可篡改、确保；代表实体：E-XM，审计留痕为对称规则，取项目实体为代表，见 D30"})


    m.add_br(bid="b04", category="notification",
             desc="系统在每天上午9点对系统中的证书信息进行查询，证书距到期时间等于30天时通过邮件方式对用户进行提醒，并抄送项目管理员",
             entities_involved=["E-BMJL"], source_ref="20.5.2.3增加证书到期前30天提醒功能；FR-TEST-PRO-03",
             restrictive=True,
             note={"comment": "restrictive 命中「每天上午9点」（量化强制触发）；系统定时行为，无状态落点不入台账"})
    m.add_br(bid="b05", category="notification",
             desc="用户通过表单或审核一个已存在的任务生成新的审核任务时，系统发送短信通知相关负责人，内容为「您有一个新的xxx审核任务，请及时处理」",
             entities_involved=["E-BMJL"], source_ref="20.9.1.3增加任务提醒；FR-TASK-03",
             restrictive=True, note={"comment": "restrictive 命中「系统发送短信通知」"})
    m.add_br(bid="b06", category="notification",
             desc="管理人员对用户报名项目操作后，在报名审核、发样通知、测试结果审核、结果通知单发布等节点以短信方式通知用户",
             entities_involved=["E-BMJL"], source_ref="20.5.3.2操作节点增加用户短信通知；FR-TEST-PRO-05",
             restrictive=True, note={"comment": "restrictive 命中「增加短信提醒功能」；逐节点文案见原文"})
    m.add_br(bid="b07", category="validation",
             desc="机构新增或修改实验室信息后需经管理用户审核通过后方可用于项目报名",
             entities_involved=["E-LAB", "E-BMJL"], source_ref="20.3.1实验室信息",
             restrictive=True, constrained_entity="E-BMJL",
             note={"comment": "restrictive 命中「需经…后方可」；无强制例词但仍构成门禁，按 §5.3 判据判 True"})
    m.add_br(bid="b08", category="validation",
             desc="停用的标准库在项目创建等环节不可被选择",
             entities_involved=["E-BZK", "E-XM"], source_ref="20.4.2.5停用/启用标准库；FR-STD-05",
             restrictive=True, constrained_entity="E-XM",
             note={"comment": "restrictive 命中「不可」"})
    m.add_br(bid="b09", category="validation",
             desc="退款金额不能为大于当前缴费金额",
             entities_involved=["E-BMJL"], source_ref="20.10.2.3缴费单退款；FR-FIN-04",
             restrictive=True, note={"comment": "restrictive 命中「不能」"})
    m.add_br(bid="b10", category="validation",
             desc="实验室审核结果为退回修改时必须填写审核意见，审核结果为通过时审核意见可以为空",
             entities_involved=["E-LAB"], source_ref="20.4.1.2实验室审核；FR-LAB-02",
             restrictive=True, note={"comment": "restrictive 命中「必须」"})
    m.add_br(bid="b11", category="validation",
             desc="删除测试项时含有子项的记录不允许删除",
             entities_involved=["E-BZK"], source_ref="20.4.2.10删除测试项；FR-TEST-05",
             restrictive=True, note={"comment": "restrictive 命中「不允许」"})
    m.add_br(bid="b12", category="validation",
             desc="批量处理中选择列用于选定当前数据，只有已上传对应文件且未提交审核的记录才可以被选定",
             entities_involved=["E-BMJL"], source_ref="20.5.1.3项目批量操作；FR-TEST-PLAN-03",
             restrictive=True, note={"comment": "restrictive 命中「只有…才可以」"})
    m.add_br(bid="b13", category="authorization",
             desc="评价人员只能对自己的评价结果进行修改，不能查看和修改其他评价人员的评价结果",
             entities_involved=["E-PJ"], source_ref="20.7.1.2协同评价；FR-EVA-01",
             restrictive=True, note={"role": ["评价人员"], "comment": "restrictive 命中「只能」「不能」"})
    m.add_br(bid="b14", category="computation",
             desc="实际付款 = 付款金额 − 退款金额，多次退款金额做累加处理，退款后项目费用更新为实际付款金额",
             entities_involved=["E-BMJL"], source_ref="20.10.2.3缴费单退款；FR-FIN-04", restrictive=True,
             note={"comment": "restrictive命中'='（定义式等号为强制计算口径，偏离即产生错误金额；无 §5.3 例词，按判据语义优先判 True）"})
    m.add_br(bid="b15", category="timing",
             desc="平台升级改造项目需在 2025 年 11 月 15 日前完成设计、开发、测试、部署、试运行等相关工作",
             entities_involved=["E-XM"], source_ref="21.6时间要求", restrictive=True,
             note={"comment": "restrictive 命中「需要在…前完成」（X 日前类量化）"})
    m.add_br(bid="b16", category="restrictive",
             desc="平台应安全、稳定、可靠，满足 7×24 小时不间断使用要求",
             entities_involved=["E-XM"], source_ref="3.6可用性要求", restrictive=True,
             note={"comment": "语义类别 reliability；框架枚举无 reliability，降级 restrictive；restrictive 命中「应」「满足」"})
    m.add_br(bid="b17", category="display",
             desc="15 天内发布的通知在内容前标注「new」标识，超过 15 天后此标识自动隐藏",
             entities_involved=["E-XM"], source_ref="20.2.1通知公告", restrictive=True,
             note={"comment": "restrictive 命中「自动隐藏」（强制呈现规则）"})
    m.add_br(bid="b18", category="validation",
             desc="已报名项目可多次进行付款操作，系统不对付款金额进行校验限制",
             entities_involved=["E-BMJL"], source_ref="20.5.2.1已报名项目增加多次付款功能；FR-TEST-PRO-01",
             restrictive=False,
             note={"comment": "支持性规则：原文明确「不对付款金额进行校验限制」，属放开约束而非设限"})
    m.add_br(bid="b19", category="display",
             desc="退款金额使用红色字体且大于 0 时显示",
             entities_involved=["E-BMJL"], source_ref="20.10.2.3缴费单退款；FR-FIN-04",
             restrictive=True, note={"comment": "restrictive 命中「使用红色字体」（强制呈现）"})
    m.add_br(bid="b20", category="validation",
             desc="消息发送页面接收人1和接收人2不能同时为空",
             entities_involved=["E-XM"], source_ref="20.5.1.4优化消息发送功能；FR-TEST-PLAN-04",
             restrictive=True, note={"comment": "restrictive 命中「不能同时为空」"})

    # ===== 裁决登记册 =====
    # [D1] 类型：信号冲突 | 情形：19.3 枚举表将“样品状态”分组于“验证项目状态”，19.1 该列首现行动作为“缴费”（报名侧），19.2 首现行动作为“样品领用登记”（样品侧） | 裁决：平行分支承载互斥，独立建 E-YP | 引用：R1
    # [D2] 类型：信号冲突 | 情形：19.3 枚举表将“通知状态”分组于“报名记录状态”，而 19.1 该列首现于“能力验证计划发布”行，早于报名记录创建动作“报名” | 裁决：按 R1① 判归 E-XM，枚举分组入 ambiguity | 引用：R1
    # [D3] 类型：语义优先 | 情形：测量审核分支“设计方案编制”使项目状态由“报名中”落“待开始”，序判 backward | 裁决：语义 forward（先受理报名后方案设计） | 引用：R11
    # [D4] 类型：信号冲突 | 情形：19.3 枚举表“报名记录样品状态”用词为待发样/待收样/已收样/已确认，19.1 流程表“样品状态”列用词为已发样/已还样/无需还样 | 裁决：并列保留——流程表值入台账推导值，枚举值“待收样/已收样/已确认”保留为孤岛 | 引用：R3；R5
    # [D5] 类型：规则缺位 | 情形：“待核查/无需还样”为互斥落点，但“是否需还样”与目标状态 1:1，触 R4“禁止目标状态本身作维度” | 裁决：类推自 R12，按互斥落点分立 t32/t33，不声明 branch_values | 引用：缺位：类推自R12
    # [D6] 类型：信号冲突 | 情形：20.3.1 实验室状态含“退回修改”，20.4.1.2 审核退回后状态为“已退回”，20.4.1.1 查询选项为“已退回” | 裁决：取“已退回”（功能章节操作结果直给），“退回修改”入 ambiguity | 引用：R3
    # [D7] 类型：豁免 | 情形：Step 10 因果 add_causal 零调用——全文状态耦合均为同动作多面（R6）或已由 precondition 表达的门禁，R13 Q1 皆需额外操作，止于 Q2 | 裁决：零调用豁免 | 引用：§4 序 10 零调用处置；R13 Q2
    # [D8] 类型：豁免 | 情形：Step 11 invalid add_invalid 零调用——全文无明文禁止的状态转换，禁止句均作用于操作或字段校验（已入 BR） | 裁决：零调用豁免 | 引用：§4 序 11 零调用处置
    # [D9] 类型：规则缺位 | 情形：项目状态“进行中/报告审核中/已结束”在 19.1/19.2 流程表无落点，仅 19.3 枚举表与 20.8.1.2 统计下钻引用 | 裁决：类推自 R5 B，按枚举序补最小链 t05/t06/t07，动作取阶段叙述动词并标 inferred | 引用：缺位：类推自R5
    # [D10] 类型：信号冲突 | 情形：19.1“报名待审核/已撤销”斜杠并列，“已撤销”为撤销类后继态且流程表未单列撤销动作 | 裁决：按 §2.3 第二步回推 frm=报名待审核，动作 inferred 补“撤销报名”入 operations | 引用：§2.3；R9
    # [D11] 类型：信号冲突 | 情形：19.1“结果已提交/结果退回修改”斜杠并列，同行动作为“结果报告回收” | 裁决：拆为结果已提交（持续未变）与结果退回修改（新落点），frm=结果已提交 | 引用：§2.3
    # [D12] 类型：豁免 | 情形：19.1“发票开具”行费用状态为“已缴费/未缴费”并列，无状态变化动词 | 裁决：out_of_scope——判为条件描述（开票不改变费用状态），不立事件 | 引用：§2.1 落点③
    # [D13] 类型：规则缺位 | 情形：报名记录样品状态“待收样/已收样/已确认”在流程表无落点 | 裁决：孤岛保留，note 记三要素 | 引用：R5
    # [D14] 类型：信号冲突 | 情形：20.3.1 实验室“修改”后需重新审核，20.4.1.3 管理侧修改未述状态变化 | 裁决：并列保留——机构侧修改回“待审核”（t41，inferred），管理侧修改不改状态 | 引用：R3
    # [D15] 类型：豁免 | 情形：19.1“技术主管审核报告”“授权签字人批准”行报名记录状态停留“报告/证书审核中” | 裁决：持续未变，不立事件；审核动作入 operations | 引用：§2.1 落点③
    # [D16] 类型：规则缺位 | 情形：E-PJ 评价状态仅 20.7.1.3 一处状态变化语句（“项目评价状态关闭”“开启下一轮评价”） | 裁决：增量文档 c 1 处 + 明确状态词，标 inferred 建维 | 引用：§2.2
    # [D17] 类型：信号冲突 | 情形：20.9.1.4 批量审核结果为“同意/退回”，20.4.1.2 为“通过/退回修改” | 裁决：分支条件取“通过/退回”，“同意”入 ambiguity | 引用：R4
    # [D18] 类型：信号冲突 | 情形：§3.2 角色列表“公众客户”与 §5“能力验证参加者”跨章节指称同一主体 | 裁决：按角色步细则分立注册，不归并 | 引用：§4 角色步细则
    # [D19] 类型：规则缺位 | 情形：R12 要求路径分歧携 branch_values，但“审核结果”与目标状态近似 1:1，触 R4“禁止目标状态本身作维度” | 裁决：类推自 R4②，不注册分支维度，改以 precond constraint 承载分支值条件 | 引用：缺位：类推自R4
    # [D20] 类型：信号冲突 | 情形：项目状态两分支创建落点次序互逆（能力验证首现“待开始”，测量审核首现“报名中”） | 裁决：initial 取文档首现分支落点“待开始”，测量审核分支创建转换保留并携 branch_values | 引用：R7
    # [D21] 类型：语义优先 | 情形：“结果退回修改→结果已提交”序判 backward，与退回后重新提交的流程语义冲突 | 裁决：语义 forward（循环状态机） | 引用：R11
    # [D22] 类型：规则缺位 | 情形：流程表存在无出边状态值（通知状态“退回”） | 裁决：类推自 R5 补链 t11，动作取同阶段原文动词并标 inferred | 引用：缺位：类推自R5
    # [D23] 类型：信号冲突 | 情形：19.1“已发送/待确认”斜杠并列，两值非互斥 | 裁决：按 §2.3 第二步读快照，未发送→已发送（t13）与已发送→待确认（t14）同 action/actor 分立 | 引用：§2.3
    # [D24] 类型：规则缺位 | 情形：报名记录状态“已撤销”有入边但撤销动作未在流程表单列 | 裁决：类推自 R9，inferred 补动作“撤销报名”入 operations 并标 inferred | 引用：缺位：类推自R9
    # [D25] 类型：信号冲突 | 情形：19.1“结果已提交/结果退回修改”与 19.2 同格，语义为持续与新增并存 | 裁决：仅结果退回修改立转换 t25，结果已提交由 t24 承载 | 引用：§2.3
    # [D26] 类型：信号冲突 | 情形：§5.2 允许 xc_source 取“其他”并附三字段 note，而框架 add_xc 输入契约声明“XC 无 note 字段” | 裁决：三字段内联进 desc，不传 note；source_ref 收敛为 t44 的 ref | 引用：§5.2；§6.1
    # [D26] 修订：框架 xc_source 封闭枚举实为（镜像、4.5判、联动、分支差异），无“其他”档；按 §6.1 以 expected 为准降级为“联动”，补 target_transition=t19（联动要求目标转换必填），desc 保留“阻断型而非初始化型”的消歧说明
    # [D28] 类型：信号冲突 | 情形：C02 回喂显示 E-XM 通知状态与 E-YP 样品状态缺创建转换；检索 19.1/19.2，两维度首现动作在平行分支间不同——通知状态首现于能力验证计划发布（19.1）与发票开具（19.2），样品状态首现于缴费（19.1）与样品领用登记（19.2） | 裁决：按 R7⑤ 各分支独立判定首现动作，补 e52–e55 与 t52/t52b、t53/t53b 四条创建转换；initial 由文档首现分支（能力验证）承载，测量审核分支注平行分支创建；创建转换 preconditions 留空，门禁由同动作兄弟转换承载，沿 t30/t34/t36/t38 成例 | 引用：R7⑤；R7 平行分支双创建；C02
    # [D29] 类型：规则缺位 | 情形：框架 C20 要求每个已注册分支维度至少由一条 BR 的 note.branch_dimension 承载，而原文两分支并无内容互异的 BR | 裁决：类推自 §4 BR 步「涉及已注册分支维度」条款，取跨分支同文适用的 b01 承载（entities_involved 同时覆盖 E-XM 与 E-BMJL 两处注册），note.branch_dimension=项目类型并注明同文适用 | 引用：缺位：类推自§4 BR 步；C20
    # [D30] 类型：豁免 | 情形：框架 C24 要求多实体 BR 填 constrained_entity，b01/b03 为平台级对称规则，无单一操作对象 | 裁决：按回喂修法取 E-XM 为代表实体，note.comment 注明代表实体 | 引用：C24

    return m
