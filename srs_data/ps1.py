"""网数中心能力验证服务平台升级维护项目-需求分析与设计1116 需求数据。"""
from srs_pipeline import DomainModel, N, attr, op, precond, state_ref

# ===== 角色别名归并 =====
# 系统管理人员 ← 系统管理员（20.4.4信息发送记录，同指运维主体）
# 使用人员（20.4.1）、管理用户（20.3.1、20.5.3）为跨章节管理类称谓，不并入系统管理人员，分立注册
# 机构（20.3.1实验室信息）与能力验证参加者（5用户角色分析、19.4）分属机构主体与参加者主体，不归并
# 公众客户（3.2功能要求）与能力验证参加者（5用户角色分析）不归并（门户角色与业务主体角色）
# 超级管理员（3.2）、审核人员（3.2）、财务人员（3.2）与5用户角色分析各称谓跨章节，不归并


def build() -> DomainModel:
    # 正文章节号为19/20/21（目录为6/7/8），source_ref 一律取正文真实章节号，见登记册D13
    m = DomainModel(source="网数中心能力验证服务平台升级维护项目-需求分析与设计1116_2089153243181768704.md",
                    document_scope="1-21")

    # ===== 事件台账（§1）=====
    m.set_prohibition_config(config={
        "action_verbs": ["编制", "发布", "报名", "审核", "缴费", "开具", "核查", "发放", "发送",
                         "提交", "回收", "评价", "统计", "批准", "受理", "登记", "撤销", "退款",
                         "上传", "下载", "导出", "导入", "查询", "新增", "修改", "删除", "停用",
                         "启用", "确认", "退回", "签章", "保存", "领用"],
        "prohibit_keywords": ["不能同时为空", "不允许删除", "不可被选择", "不能为大于",
                              "不得", "禁止", "只有"],
    })

    # ---- E-XM 项目：项目状态 ----
    m.add_event(eid="e01", entity="E-XM", dimension="项目状态", action="设计方案编制",
                actor="策划人员", precondition="初始", consequence="待开始",
                source_ref="19.1能力验证提供者流程")
    m.add_event(eid="e02", entity="E-XM", dimension="项目状态", action="能力验证计划发布",
                actor="项目管理员", precondition="待开始", consequence="报名中",
                source_ref="19.1能力验证提供者流程")
    m.add_event(eid="e03", entity="E-XM", dimension="项目状态", action="受理用户测量审核报名",
                actor="项目管理员", precondition="初始", consequence="报名中",
                source_ref="19.3项目状态分析")
    m.add_event(eid="e04", entity="E-XM", dimension="项目状态", action="设计方案编制",
                actor="策划人员", precondition="报名中", consequence="待开始",
                source_ref="19.3项目状态分析")

    # ---- E-XM 项目：通知状态 ----
    m.add_event(eid="e05", entity="E-XM", dimension="通知状态", action="能力验证计划发布",
                actor="项目管理员", precondition="初始", consequence="未发送",
                source_ref="19.1能力验证提供者流程")
    m.add_event(eid="e06", entity="E-XM", dimension="通知状态", action="能力验证预通知",
                actor="项目管理员", precondition="未发送", consequence="已发送",
                source_ref="19.1能力验证提供者流程")
    m.add_event(eid="e07", entity="E-XM", dimension="通知状态", action="能力验证预通知",
                actor="项目管理员", precondition="未发送", consequence="待确认",
                source_ref="19.1能力验证提供者流程")
    m.add_event(eid="e08", entity="E-XM", dimension="通知状态", action="样品发放,作业指导书发送",
                actor="项目管理员", precondition="待确认", consequence="已确认",
                source_ref="19.1能力验证提供者流程")
    m.add_event(eid="e09", entity="E-XM", dimension="通知状态", action="样品发放,作业指导书发送",
                actor="项目管理员", precondition="已发送", consequence="已确认",
                source_ref="19.1能力验证提供者流程")
    m.add_event(eid="e10", entity="E-XM", dimension="通知状态", action="样品领用登记",
                actor="样品管理员", precondition="初始", consequence="待审核",
                source_ref="19.3项目状态分析")
    m.add_event(eid="e11", entity="E-XM", dimension="通知状态", action="作业指导书编制",
                actor="策划人员", precondition="待审核", consequence="退回",
                source_ref="19.3项目状态分析")
    m.add_event(eid="e12", entity="E-XM", dimension="通知状态", action="作业指导书编制",
                actor="策划人员", precondition="待审核", consequence="已审核",
                source_ref="19.3项目状态分析")
    m.add_event(eid="e13", entity="E-XM", dimension="通知状态", action="能力验证预通知",
                actor="项目管理员", precondition="已审核", consequence="已发送",
                source_ref="19.3项目状态分析")
    m.add_event(eid="e14", entity="E-XM", dimension="通知状态", action="能力验证预通知",
                actor="项目管理员", precondition="已审核", consequence="待确认",
                source_ref="19.3项目状态分析")

    # ---- E-XM 项目：项目评价状态 ----
    m.add_event(eid="e15", entity="E-XM", dimension="项目评价状态", action="评价人员进行评价",
                actor="评价人员", precondition="初始", consequence="开启",
                source_ref="20.7.1.2协同评价")
    m.add_event(eid="e16", entity="E-XM", dimension="项目评价状态", action="确认",
                actor="评价组长", precondition="开启", consequence="关闭",
                source_ref="20.7.1.3评价确认")
    m.add_event(eid="e17", entity="E-XM", dimension="项目评价状态", action="退回修改",
                actor="评价组长", precondition="开启", consequence="开启",
                source_ref="20.7.1.3评价确认")

    # ---- E-YP 样品：样品状态 ----
    m.add_event(eid="e18", entity="E-YP", dimension="样品状态", action="缴费",
                actor="能力验证参加者", precondition="初始", consequence="待核查",
                source_ref="19.1能力验证提供者流程")
    m.add_event(eid="e19", entity="E-YP", dimension="样品状态", action="样品核查",
                actor="样品制备人员", precondition="待核查", consequence="已核查",
                source_ref="19.1能力验证提供者流程；19.3项目状态分析")
    m.add_event(eid="e20", entity="E-YP", dimension="样品状态", action="样品核查",
                actor="样品制备人员", precondition="已核查", consequence="待发样",
                source_ref="19.1能力验证提供者流程；19.3项目状态分析")
    m.add_event(eid="e21", entity="E-YP", dimension="样品状态", action="样品发放,作业指导书发送",
                actor="项目管理员", precondition="待发样", consequence="已发样",
                source_ref="19.1能力验证提供者流程；19.3项目状态分析")
    m.add_event(eid="e22", entity="E-YP", dimension="样品状态", action="参加者测试与结果提交",
                actor="能力验证参加者", precondition="已发样", consequence="已还样",
                source_ref="19.1能力验证提供者流程")
    m.add_event(eid="e23", entity="E-YP", dimension="样品状态", action="参加者测试与结果提交",
                actor="能力验证参加者", precondition="已还样", consequence="待核查",
                source_ref="19.1能力验证提供者流程")
    m.add_event(eid="e24", entity="E-YP", dimension="样品状态", action="参加者测试与结果提交",
                actor="能力验证参加者", precondition="已还样", consequence="无需还样",
                source_ref="19.1能力验证提供者流程")
    m.add_event(eid="e25", entity="E-YP", dimension="样品状态", action="样品领用登记",
                actor="样品管理员", precondition="初始", consequence="待核查",
                source_ref="19.3项目状态分析")
    m.add_event(eid="e26", entity="E-YP", dimension="样品状态", action="参加者测试与结果提交，返样",
                actor="能力验证参加者", precondition="已发样", consequence="待核查",
                source_ref="19.3项目状态分析")
    m.add_event(eid="e27", entity="E-YP", dimension="样品状态", action="结果报告回收",
                actor="项目管理员", precondition="待核查", consequence="已核查",
                source_ref="19.3项目状态分析")

    # ---- E-BMJL 报名记录：报名记录状态 ----
    m.add_event(eid="e28", entity="E-BMJL", dimension="报名记录状态", action="报名",
                actor="能力验证参加者", precondition="初始", consequence="报名待审核",
                source_ref="19.1能力验证提供者流程")
    m.add_event(eid="e29", entity="E-BMJL", dimension="报名记录状态", action="受理用户测量审核报名",
                actor="项目管理员", precondition="初始", consequence="报名待审核",
                source_ref="19.3项目状态分析")
    m.add_event(eid="e30", entity="E-BMJL", dimension="报名记录状态", action="撤销报名",
                actor="能力验证参加者", precondition="报名待审核", consequence="已撤销",
                source_ref="19.1能力验证提供者流程；19.3项目状态分析")
    m.add_event(eid="e31", entity="E-BMJL", dimension="报名记录状态", action="报名审核",
                actor="项目管理员", precondition="报名待审核", consequence="报名成功",
                source_ref="19.1能力验证提供者流程；19.3项目状态分析")
    m.add_event(eid="e32", entity="E-BMJL", dimension="报名记录状态", action="报名审核",
                actor="项目管理员", precondition="报名待审核", consequence="报名退回",
                source_ref="19.1能力验证提供者流程；19.3项目状态分析")
    m.add_event(eid="e33", entity="E-BMJL", dimension="报名记录状态", action="能力验证预通知",
                actor="项目管理员", precondition="报名成功", consequence="结果待提交",
                source_ref="19.1能力验证提供者流程；19.3项目状态分析")
    m.add_event(eid="e34", entity="E-BMJL", dimension="报名记录状态", action="参加者测试与结果提交",
                actor="能力验证参加者", precondition="结果待提交", consequence="结果已提交",
                source_ref="19.1能力验证提供者流程")
    m.add_event(eid="e35", entity="E-BMJL", dimension="报名记录状态", action="参加者测试与结果提交，返样",
                actor="能力验证参加者", precondition="结果待提交", consequence="结果已提交",
                source_ref="19.3项目状态分析")
    m.add_event(eid="e36", entity="E-BMJL", dimension="报名记录状态", action="结果报告回收",
                actor="项目管理员", precondition="结果已提交", consequence="结果退回修改",
                source_ref="19.1能力验证提供者流程；19.3项目状态分析")
    m.add_event(eid="e37", entity="E-BMJL", dimension="报名记录状态", action="编制结果报告",
                actor="策划人员", precondition="结果已提交", consequence="报告/证书审核中",
                source_ref="19.1能力验证提供者流程")
    m.add_event(eid="e38", entity="E-BMJL", dimension="报名记录状态", action="编制结果通知单",
                actor="策划人员", precondition="结果已提交", consequence="报告/证书审核中",
                source_ref="19.3项目状态分析")
    m.add_event(eid="e39", entity="E-BMJL", dimension="报名记录状态", action="发放结果报告和证书",
                actor="项目管理员", precondition="报告/证书审核中", consequence="报告/证书已发布",
                source_ref="19.1能力验证提供者流程；19.3项目状态分析")

    # ---- E-BMJL 报名记录：费用状态 ----
    m.add_event(eid="e40", entity="E-BMJL", dimension="费用状态", action="报名",
                actor="能力验证参加者", precondition="初始", consequence="待缴费",
                source_ref="19.1能力验证提供者流程")
    m.add_event(eid="e41", entity="E-BMJL", dimension="费用状态", action="受理用户测量审核报名",
                actor="项目管理员", precondition="初始", consequence="待缴费",
                source_ref="19.3项目状态分析")
    m.add_event(eid="e42", entity="E-BMJL", dimension="费用状态", action="缴费",
                actor="能力验证参加者", precondition="待缴费；E-BMJL.报名成功", consequence="已缴费",
                source_ref="19.1能力验证提供者流程；19.3项目状态分析")

    # ---- E-BMJL 报名记录：发票状态 ----
    m.add_event(eid="e43", entity="E-BMJL", dimension="发票状态", action="报名",
                actor="能力验证参加者", precondition="初始", consequence="待开票",
                source_ref="19.1能力验证提供者流程")
    m.add_event(eid="e44", entity="E-BMJL", dimension="发票状态", action="受理用户测量审核报名",
                actor="项目管理员", precondition="初始", consequence="待开票",
                source_ref="19.3项目状态分析")
    m.add_event(eid="e45", entity="E-BMJL", dimension="发票状态", action="发票开具",
                actor="财务管理人员", precondition="待开票", consequence="已开票",
                source_ref="19.1能力验证提供者流程；19.3项目状态分析")

    # ---- E-JFTZ 缴费通知单：发送状态 ----
    m.add_event(eid="e46", entity="E-JFTZ", dimension="发送状态", action="报名",
                actor="能力验证参加者", precondition="初始", consequence="未发送",
                source_ref="19.1能力验证提供者流程")
    m.add_event(eid="e47", entity="E-JFTZ", dimension="发送状态", action="受理用户测量审核报名",
                actor="项目管理员", precondition="初始", consequence="未发送",
                source_ref="19.3项目状态分析")
    m.add_event(eid="e48", entity="E-JFTZ", dimension="发送状态", action="报名审核",
                actor="项目管理员", precondition="未发送", consequence="已发送",
                source_ref="19.1能力验证提供者流程；19.3项目状态分析")

    # ---- E-SY 实验室：实验室状态 ----
    m.add_event(eid="e49", entity="E-SY", dimension="实验室状态", action="新增实验室信息",
                actor="机构", precondition="初始", consequence="待审核",
                source_ref="20.3.1实验室信息")
    m.add_event(eid="e50", entity="E-SY", dimension="实验室状态", action="实验室审核",
                actor="使用人员", precondition="待审核", consequence="启用",
                source_ref="20.4.1.2实验室审核")
    m.add_event(eid="e51", entity="E-SY", dimension="实验室状态", action="实验室审核",
                actor="使用人员", precondition="待审核", consequence="退回修改",
                source_ref="20.4.1.2实验室审核")
    m.add_event(eid="e52", entity="E-SY", dimension="实验室状态", action="修改实验室信息",
                actor="机构", precondition="退回修改", consequence="待审核",
                source_ref="20.3.1实验室信息")
    m.add_event(eid="e53", entity="E-SY", dimension="实验室状态", action="修改实验室信息",
                actor="机构", precondition="启用", consequence="待审核",
                source_ref="20.3.1实验室信息")
    m.add_event(eid="e54", entity="E-SY", dimension="实验室状态", action="实验室停用",
                actor="使用人员", precondition="启用", consequence="停用",
                source_ref="20.4.1.1实验室列表与查询")
    m.add_event(eid="e55", entity="E-SY", dimension="实验室状态", action="实验室启用",
                actor="使用人员", precondition="停用", consequence="启用",
                source_ref="20.4.1.1实验室列表与查询")

    # ---- E-BZK 标准库：状态 ----
    m.add_event(eid="e56", entity="E-BZK", dimension="状态", action="新增标准库",
                actor="系统管理人员", precondition="初始", consequence="启用",
                source_ref="20.4.2.2新增标准库")
    m.add_event(eid="e57", entity="E-BZK", dimension="状态", action="新增标准库",
                actor="系统管理人员", precondition="初始", consequence="停用",
                source_ref="20.4.2.2新增标准库")
    m.add_event(eid="e58", entity="E-BZK", dimension="状态", action="停用标准库",
                actor="系统管理人员", precondition="启用", consequence="停用",
                source_ref="20.4.2.5停用/启用标准库")
    m.add_event(eid="e59", entity="E-BZK", dimension="状态", action="启用标准库",
                actor="系统管理人员", precondition="停用", consequence="启用",
                source_ref="20.4.2.5停用/启用标准库")

    # ===== 角色（序3）=====
    for rid, name, ro in [
        ("r01", "实验室负责人", False), ("r02", "技术主管", False), ("r03", "授权签字人", False),
        ("r04", "策划人员", False), ("r05", "项目管理员", False), ("r06", "样品制备人员", False),
        ("r07", "样品管理员", False), ("r08", "评价人员", False), ("r09", "统计人员", False),
        ("r10", "质量专员", True), ("r11", "财务管理人员", False), ("r12", "系统管理人员", False),
        ("r13", "能力验证参加者", False), ("r14", "评价组长", False), ("r15", "监督员", True),
        ("r16", "公众客户", True), ("r17", "超级管理员", False), ("r18", "审核人员", False),
        ("r19", "财务人员", False), ("r20", "使用人员", False), ("r21", "管理用户", False),
        ("r22", "机构", False),
    ]:
        m.add_role(id=rid, name=name, readonly=ro)

    m.add_permission(role="项目管理员", operations=[
        "消息发送", "文件整理", "查看归档", "上传文件", "打包下载", "机构代码导入",
        "项目批量操作", "项目总览", "数据看板", "项目统计与查询", "统计对比",
        "业务上报统计", "项目上报", "信息发送记录查询", "消息详情"])
    m.add_permission(role="系统管理人员", operations=[
        "标准库列表与查询", "新增标准库", "修改标准库", "删除标准库", "停用标准库",
        "启用标准库", "管理测试项", "信息发送记录查询", "消息详情"])
    m.add_permission(role="超级管理员", operations=["信息发送记录查询", "消息详情"])
    m.add_permission(role="能力验证参加者", operations=[
        "上传付款单", "预通知文件下载", "项目查询", "客户查询"])
    m.add_permission(role="评价人员", operations=["评价", "评价结果导出"])
    m.add_permission(role="评价组长", operations=[
        "结果确认", "保存历史", "调整细则", "评价结果导出"])
    m.add_permission(role="财务管理人员", operations=[
        "缴费信息管理", "收入统计", "发票上传", "退款", "修改备注"])
    m.add_permission(role="使用人员", operations=["实验室列表与查询", "客户查询"])
    m.add_permission(role="机构", operations=["实验室列表与查询"])

    # ===== 实体（序5）=====
    m.add_entity(
        id="E-XM", name="项目", desc="能力验证/测量审核项目，承载项目状态、通知状态与项目评价状态",
        type="core", tags=["multi-state"],
        attributes=[
            attr("项目编号", "项目唯一编号"), attr("项目名称", "项目名称"),
            attr("项目类型", "能力验证、测量审核"), attr("子领域", "项目所属子领域"),
            attr("评分方式", "分值或权重"), attr("依据标准", "项目依据标准"),
            attr("项目费用", "项目费用金额"), attr("财务备注", "项目列表财务备注字段"),
            attr("监督员", "项目人员信息区域监督员字段"),
            attr("技术主管", "项目人员信息区域技术主管"),
            attr("实验室负责人", "项目人员信息区域实验室负责人"),
            attr("授权签字人", "项目人员信息区域授权签字人"),
            attr("评价人员", "项目评价人员"), attr("所属年度", "项目所属年度"),
            attr("产品类型", "项目产品类型"),
        ],
        state_dimensions=[
            {"dimension_name": "项目状态", "states": ["待开始", "报名中", "进行中", "报告审核中", "已结束"],
             "initial": "待开始", "terminal": ["已结束"], "inferred": [],
             "note": {"comment": "19.3枚举表原文顺序；进行中、报告审核中在19.1/19.3两表均无落点，已结束仅被20.5.1.1文件整理按钮引用，三值保留孤岛不补边（R5关联禁令，见登记册D6）"}},
            {"dimension_name": "通知状态",
             "states": ["未发送", "待确认", "待审核", "退回", "已审核", "已批准", "已发送", "已确认"],
             "initial": "未发送", "terminal": ["已确认"], "inferred": ["已发送", "已确认"],
             "note": {"ambiguity": "19.3枚举表将通知状态分组于报名记录状态之下，19.1流程表预通知状态列首现于能力验证计划发布行（早于报名记录创建），按R1①归属项目（登记册D2）；19.3测量审核流程该列混用待审核/退回/已审核等审核态（登记册D14）",
                      "comment": "已发送、已确认为台账推导值；退回、已批准无出边，保留孤岛"}},
            {"dimension_name": "项目评价状态", "states": ["开启", "关闭"],
             "initial": "开启", "terminal": ["关闭"], "inferred": ["开启"],
             "note": {"inferred": True,
                      "comment": "20.7.1.3评价确认：确认后“项目评价状态关闭”，退回修改“开启下一轮评价”；开启为回推的初始值（原文未单列评价开启动作）"}},
        ],
        operations=[
            op(name="任务通知书编制", category="file",
               expected_results=["生成任务通知书文件附件"],
               source_ref="19.1能力验证提供者流程",
               note=N(role="策划人员", comment="项目准备阶段任务通知书编制，仅产出文件附件，无状态落点")),
            op(name="设计方案编制", category="file",
               expected_results=["项目状态变为待开始"],
               source_ref="19.1能力验证提供者流程；19.3项目状态分析",
               note=N(role="策划人员", comment="方案设计阶段；测量审核分支由报名中推进至待开始")),
            op(name="能力验证计划发布", category="file",
               expected_results=["项目状态变为报名中", "通知状态初始为未发送", "生成能力验证计划通知或邀请函附件"],
               source_ref="19.1能力验证提供者流程",
               note=N(role="项目管理员", comment="同动作多状态面，见R6")),
            op(name="能力验证预通知", category="file",
               expected_results=["通知状态变为已发送或待确认", "生成预通知、用户信息表附件"],
               source_ref="19.1能力验证提供者流程；19.3项目状态分析",
               note=N(role="项目管理员", comment="斜杠值按或语义分支拆行，见§1")),
            op(name="新建项目", category="crud",
               expected_results=["项目新增表单保存项目信息"],
               source_ref="20.5.1.5项目新增表单增加监督员",
               note=N(role="项目管理员", comment="5用户角色分析：项目管理员新建项目并输入项目信息")),
            op(name="消息发送", category="crud",
               expected_results=["系统验证通过后将消息按选择的方式进行发送"],
               source_ref="20.5.1.4优化消息发送功能",
               note=N(role="项目管理员", comment="按钮可见性条件为项目未结束，不立状态机")),
            op(name="文件整理", category="file",
               expected_results=["系统开启整理任务并提示“归档任务已开启，请稍后查看”"],
               source_ref="20.5.1.1文件整理",
               note=N(role="项目管理员", comment="按钮仅对已结束项目显示，异步提示不立状态机"),
               stage_hint={"anchor_state": {"entity": "E-XM", "dimension": "项目状态", "state": "已结束"}}),
            op(name="查看归档", category="file",
               expected_results=["进入归档数据查看页面，可查看并补充归档信息"],
               source_ref="20.5.1.1文件整理",
               note=N(role="项目管理员", comment="整理完成后显示该按钮")),
            op(name="上传文件", category="file",
               expected_results=["补充文件保存成功，补充文件的项目阶段为其它"],
               source_ref="20.5.1.1文件整理", note=N(role="项目管理员")),
            op(name="打包下载", category="file",
               expected_results=["下载zip格式归档包，内含清单文件与按项目阶段命名的目录"],
               source_ref="20.5.1.1文件整理", note=N(role="项目管理员")),
            op(name="机构代码导入", category="file",
               expected_results=["导入报名机构的三方代码"],
               source_ref="20.5.1.2机构代码导入", note=N(role="项目管理员")),
            op(name="项目批量操作", category="crud",
               expected_results=["跳转到报名信息批量处理页面"],
               source_ref="20.5.1.3项目批量操作", note=N(role="项目管理员")),
            op(name="选择评价人员", category="crud",
               expected_results=["新建项目时选定评价人员，第一个被选择的评价人员默认做为评价组长"],
               source_ref="20.7.1项目列表", note=N(role="项目管理员")),
            op(name="另存常用", category="crud",
               expected_results=["将测试项列表中的数据保存为常用项"],
               source_ref="20.5.1.7增加常用子领域测试项编辑能力", note=N(role="项目管理员")),
            op(name="选择常用项", category="crud",
               expected_results=["将之前保存的测试项填充到测试项表单中"],
               source_ref="20.5.1.7增加常用子领域测试项编辑能力", note=N(role="项目管理员")),
            op(name="项目总览", category="query",
               expected_results=["展示关键指标统计结果，支持点击下钻至对应报表页面"],
               source_ref="20.8.1项目总览", note=N(role="项目管理员")),
            op(name="数据看板", category="query",
               expected_results=["以图表方式展示实时监控、趋势分析、区域洞察、产品类型细分数据"],
               source_ref="20.8.2数据看板", note=N(role="项目管理员")),
            op(name="项目统计与查询", category="query",
               expected_results=["分页展示符合条件的项目数据记录"],
               source_ref="20.8.3项目统计与查询", note=N(role="项目管理员")),
            op(name="项目查询", category="query",
               expected_results=["分页展示符合条件的数据记录，含往年的历史数据"],
               source_ref="20.8.4项目查询", note=N(role="能力验证参加者")),
            op(name="统计对比", category="query",
               expected_results=["以图表和表格两种形式展示对比数据"],
               source_ref="20.8.7统计对比", note=N(role="项目管理员")),
            op(name="业务上报统计", category="query",
               expected_results=["展示多表头数据统计列表并支持导出"],
               source_ref="20.8.8业务上报统计", note=N(role="项目管理员")),
            op(name="项目上报", category="query",
               expected_results=["展示项目收入、报名数量、报告数量、证书数量统计结果"],
               source_ref="20.8.9项目上报", note=N(role="项目管理员")),
            op(name="历史项目列表", category="query",
               expected_results=["分页展示符合条件的历史数据记录"],
               source_ref="20.11.1.1历史数据列表", note=N(role="项目管理员")),
        ])

    m.add_entity(
        id="E-YP", name="样品", desc="能力验证物品/测量审核样品，承载样品状态",
        type="core", tags=[],
        attributes=[attr("样品编号", "样品编号"), attr("样品名称", "样品名称"),
                    attr("快递单号", "样品发放快递单号或软件访问路径")],
        state_dimensions=[
            {"dimension_name": "样品状态",
             "states": ["待核查", "已核查", "待发样", "已发样", "已还样", "无需还样"],
             "initial": "待核查", "terminal": ["无需还样"], "inferred": ["已发样", "已还样", "无需还样"],
             "note": {"ambiguity": "19.3枚举表样品状态仅列待核查、已核查，待发样/待收样/已收样/已确认列于报名记录样品状态；流程表样品状态列混用待发样/已发样/已还样/无需还样，按R3值域合并（登记册D1）",
                      "comment": "已发样、已还样、无需还样为台账推导值"}},
        ],
        operations=[
            op(name="样品文档管理", category="file",
               expected_results=["维护样品相关文档"],
               source_ref="3.2功能要求", note=N(role="样品管理员", comment="3.2样品管理模块功能项")),
        ])

    m.add_entity(
        id="E-BMJL", name="报名记录", desc="参加者报名记录，承载报名记录状态、费用状态、发票状态与报名记录样品状态",
        type="core", tags=["multi-state", "approvable", "expirable", "collaborative"],
        attributes=[
            attr("报名编号", "报名记录编号"), attr("实验室名称", "报名实验室名称"),
            attr("统一社会信用代码", "报名实验室统一社会信用代码"),
            attr("报名时间", "报名时间"), attr("实施状态", "项目实施状态"),
            attr("评价得分", "评价得分"), attr("评价结果", "评价结果"),
            attr("及格分", "评价结果确认页及格分"), attr("缴费金额", "付款金额"),
            attr("退款金额", "多次退款累加金额"), attr("实际付款", "付款金额减退款金额"),
            attr("管理备注", "退款原因等备注"),
        ],
        state_dimensions=[
            {"dimension_name": "报名记录状态",
             "states": ["报名待审核", "报名退回", "报名成功", "结果待提交", "结果已提交",
                        "结果退回修改", "报告/证书审核中", "报告/证书已发布", "已撤销"],
             "initial": "报名待审核", "terminal": ["已撤销", "报告/证书已发布"], "inferred": [],
             "note": {"comment": "19.3枚举表原文顺序；报名退回、结果退回修改无出边，保留孤岛（原文未给出重新提交后的落点）"}},
            {"dimension_name": "费用状态", "states": ["待缴费", "已缴费"],
             "initial": "待缴费", "terminal": ["已缴费"], "inferred": [], "note": {}},
            {"dimension_name": "发票状态", "states": ["待开票", "已开票"],
             "initial": "待开票", "terminal": ["已开票"], "inferred": [], "note": {}},
            {"dimension_name": "报名记录样品状态", "states": ["待发样", "待收样", "已收样", "已确认"],
             "initial": "待发样", "terminal": [], "inferred": [],
             "note": {"comment": "孤岛留痕三要素——回查章节：19.1、19.3、19.4、20.5；命中语句：19.4“接收样品：参加者接收样品”未给出状态值；不立依据：流程表无该维度落点、功能章节无状态变化语句，四值保留孤岛"}},
        ],
        operations=[
            op(name="上传付款单", category="crud",
               expected_results=["提交付款录入表单"],
               source_ref="20.5.2.1已报名项目增加多次付款功能",
               note=N(role="能力验证参加者",
                      comment="多次付款不改变费用状态，仅首次经“缴费”转换")),
            op(name="预通知文件下载", category="file",
               expected_results=["点击文件连接下载预通知文件"],
               source_ref="20.5.2.2已报名项目详情页面增加预通知文件下载",
               note=N(role="能力验证参加者")),
            op(name="上传结果通知单", category="file",
               expected_results=["上传结果通知单文件"],
               source_ref="20.5.1.3项目批量操作", note=N(role="项目管理员")),
            op(name="上传证书", category="file",
               expected_results=["上传证书文件"],
               source_ref="20.5.1.3项目批量操作", note=N(role="项目管理员")),
            op(name="提交审核", category="crud",
               expected_results=["对选择记录进行任务提交操作"],
               source_ref="20.5.1.3项目批量操作",
               note=N(role="项目管理员", comment="与19.1“编制结果报告”同指报告/证书审核中，见登记册D15")),
            op(name="评价", category="crud",
               expected_results=["评价人员提交本人评价结果"],
               source_ref="20.7.1.2协同评价", note=N(role="评价人员")),
            op(name="结果确认", category="crud",
               expected_results=["将当前结果正式提交为项目的最终评价结果"],
               source_ref="20.7.1.3评价确认", note=N(role="评价组长")),
            op(name="保存历史", category="crud",
               expected_results=["将当前评价结果保存为历史结果"],
               source_ref="20.7.1.3评价确认", note=N(role="评价组长")),
            op(name="调整细则", category="crud",
               expected_results=["打开评价细节完善页面，配置完成后刷新本页面数据"],
               source_ref="20.7.1.3评价确认", note=N(role="评价组长")),
            op(name="评价结果导出", category="file",
               expected_results=["下载评价结果"],
               source_ref="20.7.1.4评价结果导出", note=N(role="评价人员")),
            op(name="结果报告回收", category="file",
               expected_results=["回收参加者提交的结果报告"],
               source_ref="19.1能力验证提供者流程；19.3项目状态分析",
               note=N(role="项目管理员")),
            op(name="技术主管审核报告", category="crud",
               expected_results=["审核结果报告与结果通知单"],
               source_ref="19.1能力验证提供者流程；19.3项目状态分析",
               note=N(role="技术主管", comment="该行报名记录状态停留于报告/证书审核中，属驻留无涉，不立状态机")),
            op(name="报告、结果通知单授权签字人/证书实验室负责人批准", category="crud",
               expected_results=["批准结果报告与结果通知单"],
               source_ref="19.1能力验证提供者流程；19.3项目状态分析",
               note=N(role="授权签字人", comment="该行报名记录状态停留于报告/证书审核中，属驻留无涉，不立状态机")),
            op(name="对评价进行统计", category="crud",
               expected_results=["生成评价统计表"],
               source_ref="19.1能力验证提供者流程；19.3项目状态分析",
               note=N(role="统计人员")),
            op(name="报名信息统计", category="query",
               expected_results=["分页展示符合条件的项目报名信息"],
               source_ref="20.8.3.2报名信息统计", note=N(role="项目管理员")),
            op(name="收入统计", category="query",
               expected_results=["分页展示符合条件的收入统计数据"],
               source_ref="20.8.5收入统计", note=N(role="财务管理人员")),
            op(name="缴费信息管理", category="query",
               expected_results=["分页展示符合条件的缴费信息并支持导出"],
               source_ref="20.10.1.1缴费信息查询与管理", note=N(role="财务管理人员")),
            op(name="修改备注", category="crud",
               expected_results=["提交财务备注修改内容"],
               source_ref="20.10.2.1项目列表增加财务备注字段", note=N(role="财务管理人员")),
            op(name="发票上传", category="file",
               expected_results=["提交发票上传表单，支持多次分批上传发票"],
               source_ref="20.10.2.2修改发票上传功能使其支持多次分批上传",
               note=N(role="财务管理人员")),
            op(name="退款", category="crud",
               expected_results=["提交付款单退款表单"],
               source_ref="20.10.2.3缴费单退款", note=N(role="财务管理人员")),
            op(name="批量审核", category="crud",
               expected_results=["对勾选任务进行批量审核操作"],
               source_ref="20.9.1.4任务批量处理", note=N(role="项目管理员")),
        ])

    m.add_entity(
        id="E-JFTZ", name="缴费通知单", desc="报名记录对应的缴费通知单，承载发送状态",
        type="managed", tags=[],
        attributes=[attr("缴费通知书", "缴费通知书文件"), attr("接收人", "缴费通知接收人")],
        state_dimensions=[
            {"dimension_name": "发送状态", "states": ["未发送", "已发送"],
             "initial": "未发送", "terminal": ["已发送"], "inferred": [], "note": {}},
        ],
        operations=[
            op(name="编制缴纳测量审核费用通知", category="file",
               expected_results=["生成缴费通知书附件"],
               source_ref="19.3项目状态分析",
               note=N(role="项目管理员", comment="测量审核分支独立编制动作，无状态落点")),
        ])

    m.add_entity(
        id="E-SY", name="实验室", desc="机构实验室信息，承载实验室状态",
        type="core", tags=["approvable"],
        attributes=[
            attr("实验室名称", "实验室名称"), attr("统一社会信用代码", "统一社会信用代码"),
            attr("法人名称", "法人名称"), attr("企业类型", "企业类型"), attr("企业规模", "企业规模"),
            attr("CNAS", "已获CNAS认可及证书号"), attr("CMA", "已获CMA认可及证书编号"),
            attr("邮箱", "邮箱"), attr("座机号码", "座机号码"), attr("地址", "行政区域与详细地址"),
            attr("联系人", "联系人"), attr("联系电话", "联系电话"),
            attr("默认实验室", "是否默认实验室"), attr("证明文件", "营业执照或其他证书材料"),
        ],
        state_dimensions=[
            {"dimension_name": "实验室状态", "states": ["待审核", "启用", "停用", "退回修改"],
             "initial": "待审核", "terminal": [], "inferred": [],
             "note": {"ambiguity": "20.4.1.1查询选项与20.4.1.2审核细则使用已退回，与20.3.1状态枚举退回修改同指，按R3枚举原词命名（登记册D8）",
                      "comment": "启用、停用均有出边，无具名终态"}},
        ],
        operations=[
            op(name="实验室列表与查询", category="query",
               expected_results=["分页展示符合条件的实验室数据记录"],
               source_ref="20.4.1.1实验室列表与查询", note=N(role="使用人员")),
            op(name="实验室审核", category="crud",
               expected_results=["提交审核结果，审核通过时为当前数据生成快照记录"],
               source_ref="20.4.1.2实验室审核", note=N(role="使用人员")),
            op(name="实验室修改", category="crud",
               expected_results=["提交实验室信息修改内容"],
               source_ref="20.4.1.3实验室修改", note=N(role="使用人员")),
            op(name="实验室停用", category="crud",
               expected_results=["确认后实验室状态立即变为停用，列表刷新"],
               source_ref="20.4.1.1实验室列表与查询", note=N(role="使用人员")),
            op(name="实验室启用", category="crud",
               expected_results=["确认后实验室状态立即变为启用，列表刷新"],
               source_ref="20.4.1.1实验室列表与查询", note=N(role="使用人员")),
            op(name="客户查询", category="query",
               expected_results=["分页展示符合条件的客户统计数据"],
               source_ref="20.8.6客户查询", note=N(role="使用人员")),
        ])

    m.add_entity(
        id="E-BZK", name="标准库", desc="系统标准库基础数据，承载启用/停用状态",
        type="core", tags=[],
        attributes=[attr("标准库编号", "标准库编号"), attr("标准库名称", "标准库名称"),
                    attr("描述", "标准库描述"), attr("创建时间", "标准库创建时间")],
        state_dimensions=[
            {"dimension_name": "状态", "states": ["启用", "停用"],
             "initial": "启用", "terminal": [], "inferred": [],
             "note": {"ambiguity": "20.4.2.2新增标准库状态单选框含启用、停用两个必填选项，创建落点双候选并列，未单选（R3）",
                      "comment": "启用、停用互为出边，无具名终态"}},
        ],
        operations=[
            op(name="标准库列表与查询", category="query",
               expected_results=["分页展示符合条件的标准库数据记录"],
               source_ref="20.4.2.1标准库列表与查询", note=N(role="系统管理人员")),
            op(name="新增标准库", category="crud",
               expected_results=["提交标准库新增表单"],
               source_ref="20.4.2.2新增标准库", note=N(role="系统管理人员")),
            op(name="修改标准库", category="crud",
               expected_results=["提交标准库修改表单"],
               source_ref="20.4.2.3修改标准库",
               note=N(role="系统管理人员", comment="修改表单含状态单选框，可经修改变更标准库状态")),
            op(name="删除标准库", category="crud",
               expected_results=["二次确认后删除标准库信息"],
               source_ref="20.4.2.4删除标准库", note=N(role="系统管理人员")),
            op(name="停用标准库", category="crud",
               expected_results=["二次确认后状态立即改变，列表刷新"],
               source_ref="20.4.2.5停用/启用标准库", note=N(role="系统管理人员")),
            op(name="启用标准库", category="crud",
               expected_results=["二次确认后状态立即改变，列表刷新"],
               source_ref="20.4.2.5停用/启用标准库", note=N(role="系统管理人员")),
            op(name="管理测试项", category="ui",
               expected_results=["跳转或打开新标签页进入该标准库的专属测试项管理界面"],
               source_ref="20.4.2.6进入测试项管理界面", note=N(role="系统管理人员")),
        ])

    m.add_entity(
        id="E-CSX", name="测试项", desc="标准库下的测试项及其参数，支持子级测试项",
        type="managed", tags=[],
        attributes=[attr("标号", "测试项标号"), attr("名称", "测试项名称"),
                    attr("分值/权重", "测试项分值或权重"), attr("说明/评分细则", "说明或评分细则"),
                    attr("显示顺序", "控制数据展示顺序")],
        state_dimensions=[],
        operations=[
            op(name="测试项列表与结构展示", category="query",
               expected_results=["以展开的嵌套表格展示该标准库下所有测试项及其参数"],
               source_ref="20.4.2.7测试项列表与结构展示", note=N(role="系统管理人员")),
            op(name="新增测试项", category="crud",
               expected_results=["提交测试项新增表单"],
               source_ref="20.4.2.8新增测试项", note=N(role="系统管理人员")),
            op(name="修改测试项", category="crud",
               expected_results=["系统校验后保存并刷新列表中的数据信息"],
               source_ref="20.4.2.9修改测试项", note=N(role="系统管理人员")),
            op(name="删除测试项", category="crud",
               expected_results=["二次确认后删除测试项"],
               source_ref="20.4.2.10删除测试项", note=N(role="系统管理人员")),
        ])

    m.add_entity(
        id="E-ZLY", name="子领域", desc="项目子领域，测试项以选择方式来源于标准库",
        type="managed", tags=[],
        attributes=[attr("子领域名称", "子领域名称")],
        state_dimensions=[],
        operations=[
            op(name="子领域测试项管理", category="ui",
               expected_results=["进入该子领域的专属测试项管理界面"],
               source_ref="20.4.3.1进入测试项管理界面", note=N(role="系统管理人员")),
            op(name="子领域新增测试项", category="crud",
               expected_results=["系统校验后保存，新标准库出现在列表中"],
               source_ref="20.4.3.3新增测试项", note=N(role="系统管理人员")),
            op(name="子领域删除测试项", category="crud",
               expected_results=["删除数据，存在子项的数据不可删除"],
               source_ref="20.4.3.4删除测试项", note=N(role="系统管理人员")),
        ])

    m.add_entity(
        id="E-XXJL", name="信息发送记录", desc="系统信息发送历史记录",
        type="managed", tags=[],
        attributes=[attr("接收号码", "接收号码"), attr("发送方式", "短信、邮件、站内信"),
                    attr("发送时间", "发送时间"), attr("发送人", "发送人"),
                    attr("发送结果", "发送结果"), attr("消息标题", "消息标题"),
                    attr("消息内容", "消息内容")],
        state_dimensions=[],
        operations=[
            op(name="信息发送记录查询", category="query",
               expected_results=["查询并展示信息发送记录"],
               source_ref="20.4.4.1信息发送记录", note=N(role="系统管理人员")),
            op(name="消息详情", category="query",
               expected_results=["查看消息详细内容"],
               source_ref="20.4.4.1信息发送记录", note=N(role="系统管理人员")),
        ])

    # ===== 结构（序6）=====
    m.add_structural(frm="E-XM", to="E-BMJL", relation_type="composition",
                     cardinality="1:N", ownership_dimension="business_ownership",
                     desc="项目下的报名记录随报名创建并归属项目",
                     note={"comment": "判定(c)：报名记录有独立创建（报名/受理用户测量审核报名）、为core且有下级实体缴费通知单，项目为业务归属容器"})
    m.add_structural(frm="E-BMJL", to="E-JFTZ", relation_type="composition",
                     cardinality="1:1", ownership_dimension="business_ownership",
                     desc="报名记录创建后缴费通知单同批初始化为未发送",
                     note={"comment": "判定(b)：缴费通知单在能力验证分支无独立创建、随报名记录同批入initial；判(b)且1:1，复核“每条报名记录必有缴费通知单”成立；测量审核分支另有“编制缴纳测量审核费用通知”动作，差异记登记册D7"})
    m.add_structural(frm="E-XM", to="E-YP", relation_type="reference",
                     cardinality="1:N", ownership_dimension="configuration_source",
                     desc="项目样品及其状态",
                     note={"comment": "判定(d)：样品有独立创建（样品制备）、可能永不创建，无下级实体不满足(c)"})
    m.add_structural(frm="E-BZK", to="E-CSX", relation_type="reference",
                     cardinality="1:N", ownership_dimension="configuration_source",
                     desc="标准库下的测试项及参数",
                     note={"comment": "判定(d)：测试项有独立创建（新增测试项），非core且无下级实体"})
    m.add_structural(frm="E-BZK", to="E-ZLY", relation_type="reference",
                     cardinality="1:N", ownership_dimension="configuration_source",
                     desc="标准库为子领域提供测试项数据源",
                     note={"comment": "判定(a)：子领域测试项改为选择方式，数据来源于标准库，子领域独立创建"})

    # ===== 分支（序7）=====
    m.add_branch_dimension(
        dimension="项目类型", entity="E-XM", values=["能力验证", "测量审核"],
        impact_scope="转换路径",
        evidence="③ 隐式分支：19.1能力验证提供者流程与19.3项目状态分析中的测量审核流程表按项目类型分列两张平行流程表，创建转换落点次序互逆；20.8统计分析以项目类型（能力验证、测量审核）为筛选维度",
        branches=[{"value": "能力验证", "source_ref": "19.1能力验证提供者流程"},
                  {"value": "测量审核", "source_ref": "19.3项目状态分析"}])

    # ===== 转换（序8）=====
    # ---- E-XM 项目状态 ----
    m.add_trans(tid="t01", entity="E-XM", dimension="项目状态", frm=None, to="待开始",
                action="设计方案编制", role="策划人员", preconditions=[],
                expected_results=["项目状态变为待开始"], traits=[], direction="forward",
                priority="P0", source_ref="19.1能力验证提供者流程", branch_values=["能力验证"],
                note={"doc_identity": "设计方案", "comment": "源自e01；R7⑤首现动作，创建转换frm=None"})
    m.add_trans(tid="t02", entity="E-XM", dimension="项目状态", frm="待开始", to="报名中",
                action="能力验证计划发布", role="项目管理员",
                preconditions=[precond(text="项目处于待开始状态", ptype="state_ref",
                                       ref=state_ref("E-XM", "项目状态", "待开始"))],
                expected_results=["项目状态变为报名中"], traits=[], direction="forward",
                priority="P0", source_ref="19.1能力验证提供者流程", branch_values=["能力验证"],
                note={"comment": "源自e02；序判③；与t05同动作多状态面（R6）"})
    m.add_trans(tid="t03", entity="E-XM", dimension="项目状态", frm=None, to="报名中",
                action="受理用户测量审核报名", role="项目管理员", preconditions=[],
                expected_results=["项目状态变为报名中"], traits=[], direction="forward",
                priority="P0", source_ref="19.3项目状态分析", branch_values=["测量审核"],
                note={"comment": "源自e03；R7⑤首现动作，创建转换frm=None"})
    m.add_trans(tid="t04", entity="E-XM", dimension="项目状态", frm="报名中", to="待开始",
                action="设计方案编制", role="策划人员",
                preconditions=[precond(text="项目处于报名中状态", ptype="state_ref",
                                       ref=state_ref("E-XM", "项目状态", "报名中"))],
                expected_results=["项目状态变为待开始"], traits=[], direction="forward",
                priority="P0", source_ref="19.3项目状态分析", branch_values=["测量审核"],
                note={"doc_identity": "设计方案",
                      "comment": "源自e04；序判backward（待开始先于报名中），语义forward（测量审核分支先受理报名后进入方案设计，项目按流程推进），见登记册D3"})

    # ---- E-XM 通知状态 ----
    m.add_trans(tid="t05", entity="E-XM", dimension="通知状态", frm=None, to="未发送",
                action="能力验证计划发布", role="项目管理员", preconditions=[],
                expected_results=["通知状态变为未发送"], traits=[], direction="forward",
                priority="P0", source_ref="19.1能力验证提供者流程", branch_values=["能力验证"],
                note={"comment": "源自e05；R7⑤首现动作，创建转换frm=None；与t02同动作多状态面（R6）"})
    m.add_trans(tid="t06", entity="E-XM", dimension="通知状态", frm="未发送", to="已发送",
                action="能力验证预通知", role="项目管理员",
                preconditions=[precond(text="通知处于未发送状态", ptype="state_ref",
                                       ref=state_ref("E-XM", "通知状态", "未发送"))],
                expected_results=["通知状态变为已发送"], traits=["branch"], direction="forward",
                priority="P1", source_ref="19.1能力验证提供者流程", branch_values=["能力验证"],
                note={"comment": "源自e06；序判③；斜杠“已发送/待确认”按或语义分支拆行"})
    m.add_trans(tid="t07", entity="E-XM", dimension="通知状态", frm="未发送", to="待确认",
                action="能力验证预通知", role="项目管理员",
                preconditions=[precond(text="通知处于未发送状态", ptype="state_ref",
                                       ref=state_ref("E-XM", "通知状态", "未发送"))],
                expected_results=["通知状态变为待确认"], traits=["branch"], direction="forward",
                priority="P1", source_ref="19.1能力验证提供者流程", branch_values=["能力验证"],
                note={"comment": "源自e07；序判③；斜杠分支拆行"})
    m.add_trans(tid="t08", entity="E-XM", dimension="通知状态", frm="待确认", to="已确认",
                action="样品发放,作业指导书发送", role="项目管理员",
                preconditions=[precond(text="通知处于待确认状态", ptype="state_ref",
                                       ref=state_ref("E-XM", "通知状态", "待确认"))],
                expected_results=["通知状态变为已确认"], traits=[], direction="forward",
                priority="P0", source_ref="19.1能力验证提供者流程；19.3项目状态分析",
                note={"comment": "源自e08；序判③；两分支共有(frm,to)，不声明branch_values（R12）"})
    m.add_trans(tid="t09", entity="E-XM", dimension="通知状态", frm="已发送", to="已确认",
                action="样品发放,作业指导书发送", role="项目管理员",
                preconditions=[precond(text="通知处于已发送状态", ptype="state_ref",
                                       ref=state_ref("E-XM", "通知状态", "已发送"))],
                expected_results=["通知状态变为已确认"], traits=["branch"], direction="forward",
                priority="P1", source_ref="19.1能力验证提供者流程；19.3项目状态分析",
                note={"comment": "源自e09；序判③；与t08同动作多frm（斜杠前置态两分支）"})
    m.add_trans(tid="t10", entity="E-XM", dimension="通知状态", frm=None, to="待审核",
                action="样品领用登记", role="样品管理员", preconditions=[],
                expected_results=["通知状态变为待审核"], traits=[], direction="forward",
                priority="P0", source_ref="19.3项目状态分析", branch_values=["测量审核"],
                note={"comment": "源自e10；R7⑤首现动作，创建转换frm=None"})
    m.add_trans(tid="t11", entity="E-XM", dimension="通知状态", frm="待审核", to="退回",
                action="作业指导书编制", role="策划人员",
                preconditions=[precond(text="通知处于待审核状态", ptype="state_ref",
                                       ref=state_ref("E-XM", "通知状态", "待审核"))],
                expected_results=["通知状态变为退回"], traits=["rollback"], direction="backward",
                priority="P1", source_ref="19.3项目状态分析", branch_values=["测量审核"],
                note={"comment": "源自e11；序判forward（待审核先于退回），语义backward（退回为驳回类后继态），见登记册D5"})
    m.add_trans(tid="t12", entity="E-XM", dimension="通知状态", frm="待审核", to="已审核",
                action="作业指导书编制", role="策划人员",
                preconditions=[precond(text="通知处于待审核状态", ptype="state_ref",
                                       ref=state_ref("E-XM", "通知状态", "待审核"))],
                expected_results=["通知状态变为已审核"], traits=[], direction="forward",
                priority="P0", source_ref="19.3项目状态分析", branch_values=["测量审核"],
                note={"comment": "源自e12；序判③"})
    m.add_trans(tid="t13", entity="E-XM", dimension="通知状态", frm="已审核", to="已发送",
                action="能力验证预通知", role="项目管理员",
                preconditions=[precond(text="通知处于已审核状态", ptype="state_ref",
                                       ref=state_ref("E-XM", "通知状态", "已审核"))],
                expected_results=["通知状态变为已发送"], traits=["branch"], direction="forward",
                priority="P1", source_ref="19.3项目状态分析", branch_values=["测量审核"],
                note={"comment": "源自e13；序判③"})
    m.add_trans(tid="t14", entity="E-XM", dimension="通知状态", frm="已审核", to="待确认",
                action="能力验证预通知", role="项目管理员",
                preconditions=[precond(text="通知处于已审核状态", ptype="state_ref",
                                       ref=state_ref("E-XM", "通知状态", "已审核"))],
                expected_results=["通知状态变为待确认"], traits=["branch"], direction="forward",
                priority="P1", source_ref="19.3项目状态分析", branch_values=["测量审核"],
                note={"comment": "源自e14；序判backward（待确认先于已审核），语义forward（审核后进入发送确认），见登记册D4"})

    # ---- E-XM 项目评价状态 ----
    m.add_trans(tid="t15", entity="E-XM", dimension="项目评价状态", frm=None, to="开启",
                action="评价人员进行评价", role="评价人员", preconditions=[],
                expected_results=["项目评价状态变为开启"], traits=[], direction="forward",
                priority="P0", source_ref="20.7.1.2协同评价",
                note={"inferred": True,
                      "comment": "源自e15；原文未单列评价开启动作，由20.7.1.3“开启下一轮评价”回推，创建转换frm=None"})
    m.add_trans(tid="t16", entity="E-XM", dimension="项目评价状态", frm="开启", to="关闭",
                action="确认", role="评价组长",
                preconditions=[precond(text="项目评价处于开启状态", ptype="state_ref",
                                       ref=state_ref("E-XM", "项目评价状态", "开启"))],
                expected_results=["将当前结果正式提交为项目的最终评价结果，项目评价状态关闭"],
                traits=["audit"], direction="forward", priority="P0",
                source_ref="20.7.1.3评价确认",
                note={"comment": "源自e16；序判③；确认正式提交最终评价结果"})
    m.add_trans(tid="t17", entity="E-XM", dimension="项目评价状态", frm="开启", to="开启",
                action="退回修改", role="评价组长",
                preconditions=[precond(text="项目评价处于开启状态", ptype="state_ref",
                                       ref=state_ref("E-XM", "项目评价状态", "开启"))],
                expected_results=["将当前评价结果保存为历史结果，并开启下一轮评价"],
                traits=["rollback"], direction="forward", priority="P1",
                source_ref="20.7.1.3评价确认",
                note={"comment": "源自e17；自环，序判forward加inferred；退回修改语义为开启下一轮评价"})

    # ---- E-YP 样品状态 ----
    m.add_trans(tid="t18", entity="E-YP", dimension="样品状态", frm=None, to="待核查",
                action="缴费", role="能力验证参加者", preconditions=[],
                expected_results=["样品状态变为待核查"], traits=[], direction="forward",
                priority="P0", source_ref="19.1能力验证提供者流程", branch_values=["能力验证"],
                note={"comment": "源自e18；R7⑤首现动作，创建转换frm=None；执行者按行语境记能力验证参加者（原文未单列样品侧动作）"})
    m.add_trans(tid="t19", entity="E-YP", dimension="样品状态", frm="待核查", to="已核查",
                action="样品核查", role="样品制备人员",
                preconditions=[precond(text="样品处于待核查状态", ptype="state_ref",
                                       ref=state_ref("E-YP", "样品状态", "待核查"))],
                expected_results=["样品状态变为已核查"], traits=[], direction="forward",
                priority="P0", source_ref="19.1能力验证提供者流程；19.3项目状态分析",
                note={"comment": "源自e19；序判③；R8顿号“已核查、待发样”直接落点"})
    m.add_trans(tid="t20", entity="E-YP", dimension="样品状态", frm="已核查", to="待发样",
                action="样品核查", role="样品制备人员",
                preconditions=[precond(text="样品处于已核查状态", ptype="state_ref",
                                       ref=state_ref("E-YP", "样品状态", "已核查"))],
                expected_results=["样品状态变为待发样"], traits=[], direction="forward",
                priority="P0", source_ref="19.1能力验证提供者流程；19.3项目状态分析",
                note={"comment": "源自e20；R8顿号后续驻留，与t19同action/actor"})
    m.add_trans(tid="t21", entity="E-YP", dimension="样品状态", frm="待发样", to="已发样",
                action="样品发放,作业指导书发送", role="项目管理员",
                preconditions=[precond(text="样品处于待发样状态", ptype="state_ref",
                                       ref=state_ref("E-YP", "样品状态", "待发样"))],
                expected_results=["样品状态变为已发样"], traits=[], direction="forward",
                priority="P0", source_ref="19.1能力验证提供者流程；19.3项目状态分析",
                note={"comment": "源自e21；序判③；两分支共有(frm,to)，不声明branch_values（R12）"})
    m.add_trans(tid="t22", entity="E-YP", dimension="样品状态", frm="已发样", to="已还样",
                action="参加者测试与结果提交", role="能力验证参加者",
                preconditions=[precond(text="样品处于已发样状态", ptype="state_ref",
                                       ref=state_ref("E-YP", "样品状态", "已发样"))],
                expected_results=["样品状态变为已还样"], traits=[], direction="forward",
                priority="P0", source_ref="19.1能力验证提供者流程", branch_values=["能力验证"],
                note={"comment": "源自e22；R8顿号“已还样、待核查/无需还样”直接落点"})
    m.add_trans(tid="t23", entity="E-YP", dimension="样品状态", frm="已还样", to="待核查",
                action="参加者测试与结果提交", role="能力验证参加者",
                preconditions=[precond(text="样品处于已还样状态", ptype="state_ref",
                                       ref=state_ref("E-YP", "样品状态", "已还样"))],
                expected_results=["样品状态变为待核查"], traits=["branch"], direction="forward",
                priority="P1", source_ref="19.1能力验证提供者流程", branch_values=["能力验证"],
                note={"comment": "源自e23；R8顿号后续驻留，斜杠“待核查/无需还样”分支"})
    m.add_trans(tid="t24", entity="E-YP", dimension="样品状态", frm="已还样", to="无需还样",
                action="参加者测试与结果提交", role="能力验证参加者",
                preconditions=[precond(text="样品处于已还样状态", ptype="state_ref",
                                       ref=state_ref("E-YP", "样品状态", "已还样"))],
                expected_results=["样品状态变为无需还样"], traits=["branch"], direction="forward",
                priority="P1", source_ref="19.1能力验证提供者流程", branch_values=["能力验证"],
                note={"comment": "源自e24；斜杠分支拆行"})
    m.add_trans(tid="t25", entity="E-YP", dimension="样品状态", frm=None, to="待核查",
                action="样品领用登记", role="样品管理员", preconditions=[],
                expected_results=["样品状态变为待核查"], traits=[], direction="forward",
                priority="P0", source_ref="19.3项目状态分析", branch_values=["测量审核"],
                note={"comment": "源自e25；R7⑤首现动作，创建转换frm=None"})
    m.add_trans(tid="t26", entity="E-YP", dimension="样品状态", frm="已发样", to="待核查",
                action="参加者测试与结果提交，返样", role="能力验证参加者",
                preconditions=[precond(text="样品处于已发样状态", ptype="state_ref",
                                       ref=state_ref("E-YP", "样品状态", "已发样"))],
                expected_results=["样品状态变为待核查"], traits=[], direction="forward",
                priority="P0", source_ref="19.3项目状态分析", branch_values=["测量审核"],
                note={"comment": "源自e26；序判③"})
    m.add_trans(tid="t27", entity="E-YP", dimension="样品状态", frm="待核查", to="已核查",
                action="结果报告回收", role="项目管理员",
                preconditions=[precond(text="样品处于待核查状态", ptype="state_ref",
                                       ref=state_ref("E-YP", "样品状态", "待核查"))],
                expected_results=["样品状态变为已核查"], traits=[], direction="forward",
                priority="P0", source_ref="19.3项目状态分析", branch_values=["测量审核"],
                note={"comment": "源自e27；序判③"})

    # ---- E-BMJL 报名记录状态 ----
    m.add_trans(tid="t28", entity="E-BMJL", dimension="报名记录状态", frm=None, to="报名待审核",
                action="报名", role="能力验证参加者", preconditions=[],
                expected_results=["报名记录状态变为报名待审核", "费用状态初始为待缴费", "发票状态初始为待开票"],
                traits=[], direction="forward", priority="P0",
                source_ref="19.1能力验证提供者流程", branch_values=["能力验证"],
                note={"comment": "源自e28；R7⑤首现动作，创建转换frm=None；R7②同动作共创建费用状态、发票状态"})
    m.add_trans(tid="t29", entity="E-BMJL", dimension="报名记录状态", frm=None, to="报名待审核",
                action="受理用户测量审核报名", role="项目管理员", preconditions=[],
                expected_results=["报名记录状态变为报名待审核", "费用状态初始为待缴费", "发票状态初始为待开票"],
                traits=[], direction="forward", priority="P0",
                source_ref="19.3项目状态分析", branch_values=["测量审核"],
                note={"comment": "源自e29；R7⑤首现动作，创建转换frm=None；R7②同动作共创建"})
    m.add_trans(tid="t30", entity="E-BMJL", dimension="报名记录状态", frm="报名待审核", to="已撤销",
                action="撤销报名", role="能力验证参加者",
                preconditions=[precond(text="报名记录处于报名待审核状态", ptype="state_ref",
                                       ref=state_ref("E-BMJL", "报名记录状态", "报名待审核"))],
                expected_results=["报名记录状态变为已撤销"], traits=["rollback"], direction="backward",
                priority="P1", source_ref="19.1能力验证提供者流程；19.3项目状态分析",
                note={"inferred": True,
                      "comment": "源自e30；19.1“报名待审核/已撤销”斜杠值为撤销类后继态，不立为第二出生行，回推frm=报名待审核；撤销动作原文未单列，按inferred补op与转换（登记册D10）"})
    m.add_trans(tid="t31", entity="E-BMJL", dimension="报名记录状态", frm="报名待审核", to="报名成功",
                action="报名审核", role="项目管理员",
                preconditions=[precond(text="报名记录处于报名待审核状态", ptype="state_ref",
                                       ref=state_ref("E-BMJL", "报名记录状态", "报名待审核"))],
                expected_results=["报名记录状态变为报名成功"], traits=["audit"], direction="forward",
                priority="P0", source_ref="19.1能力验证提供者流程；19.3项目状态分析",
                note={"comment": "源自e31；序判③；审核结果为通过分支，两分支共有(frm,to)"})
    m.add_trans(tid="t32", entity="E-BMJL", dimension="报名记录状态", frm="报名待审核", to="报名退回",
                action="报名审核", role="项目管理员",
                preconditions=[precond(text="报名记录处于报名待审核状态", ptype="state_ref",
                                       ref=state_ref("E-BMJL", "报名记录状态", "报名待审核"))],
                expected_results=["报名记录状态变为报名退回"], traits=["audit", "rollback"],
                direction="backward", priority="P1",
                source_ref="19.1能力验证提供者流程；19.3项目状态分析",
                note={"comment": "源自e32；审核结果为退回分支；报名退回无出边，保留孤岛"})
    m.add_trans(tid="t33", entity="E-BMJL", dimension="报名记录状态", frm="报名成功", to="结果待提交",
                action="能力验证预通知", role="项目管理员",
                preconditions=[precond(text="报名记录处于报名成功状态", ptype="state_ref",
                                       ref=state_ref("E-BMJL", "报名记录状态", "报名成功"))],
                expected_results=["报名记录状态变为结果待提交"], traits=[], direction="forward",
                priority="P0", source_ref="19.1能力验证提供者流程；19.3项目状态分析",
                note={"comment": "源自e33；序判③；两分支共有(frm,to)"})
    m.add_trans(tid="t34", entity="E-BMJL", dimension="报名记录状态", frm="结果待提交", to="结果已提交",
                action="参加者测试与结果提交", role="能力验证参加者",
                preconditions=[precond(text="报名记录处于结果待提交状态", ptype="state_ref",
                                       ref=state_ref("E-BMJL", "报名记录状态", "结果待提交"))],
                expected_results=["报名记录状态变为结果已提交"], traits=[], direction="forward",
                priority="P0", source_ref="19.1能力验证提供者流程", branch_values=["能力验证"],
                note={"comment": "源自e34；序判③"})
    m.add_trans(tid="t35", entity="E-BMJL", dimension="报名记录状态", frm="结果待提交", to="结果已提交",
                action="参加者测试与结果提交，返样", role="能力验证参加者",
                preconditions=[precond(text="报名记录处于结果待提交状态", ptype="state_ref",
                                       ref=state_ref("E-BMJL", "报名记录状态", "结果待提交"))],
                expected_results=["报名记录状态变为结果已提交"], traits=[], direction="forward",
                priority="P0", source_ref="19.3项目状态分析", branch_values=["测量审核"],
                note={"comment": "源自e35；序判③；与t34同(frm,to)不同action，两分支各有"})
    m.add_trans(tid="t36", entity="E-BMJL", dimension="报名记录状态", frm="结果已提交", to="结果退回修改",
                action="结果报告回收", role="项目管理员",
                preconditions=[precond(text="报名记录处于结果已提交状态", ptype="state_ref",
                                       ref=state_ref("E-BMJL", "报名记录状态", "结果已提交"))],
                expected_results=["报名记录状态变为结果退回修改"], traits=["rollback"],
                direction="backward", priority="P1",
                source_ref="19.1能力验证提供者流程；19.3项目状态分析",
                note={"comment": "源自e36；斜杠“结果已提交/结果退回修改”拆行，结果已提交为驻留；结果退回修改无出边，保留孤岛"})
    m.add_trans(tid="t37", entity="E-BMJL", dimension="报名记录状态", frm="结果已提交", to="报告/证书审核中",
                action="编制结果报告", role="策划人员",
                preconditions=[precond(text="报名记录处于结果已提交状态", ptype="state_ref",
                                       ref=state_ref("E-BMJL", "报名记录状态", "结果已提交"))],
                expected_results=["报名记录状态变为报告/证书审核中"], traits=[], direction="forward",
                priority="P0", source_ref="19.1能力验证提供者流程", branch_values=["能力验证"],
                note={"doc_identity": "结果报告",
                      "comment": "源自e37；序判③；单据身份为结果报告与结果通知"})
    m.add_trans(tid="t38", entity="E-BMJL", dimension="报名记录状态", frm="结果已提交", to="报告/证书审核中",
                action="编制结果通知单", role="策划人员",
                preconditions=[precond(text="报名记录处于结果已提交状态", ptype="state_ref",
                                       ref=state_ref("E-BMJL", "报名记录状态", "结果已提交"))],
                expected_results=["报名记录状态变为报告/证书审核中"], traits=[], direction="forward",
                priority="P0", source_ref="19.3项目状态分析", branch_values=["测量审核"],
                note={"doc_identity": "结果通知单",
                      "comment": "源自e38；序判③；单据身份为结果通知单"})
    m.add_trans(tid="t39", entity="E-BMJL", dimension="报名记录状态", frm="报告/证书审核中", to="报告/证书已发布",
                action="发放结果报告和证书", role="项目管理员",
                preconditions=[precond(text="报名记录处于报告/证书审核中状态", ptype="state_ref",
                                       ref=state_ref("E-BMJL", "报名记录状态", "报告/证书审核中"))],
                expected_results=["报名记录状态变为报告/证书已发布"], traits=["audit"],
                direction="forward", priority="P0",
                source_ref="19.1能力验证提供者流程；19.3项目状态分析",
                note={"doc_identity": "结果报告与合格证书",
                      "comment": "源自e39；序判③；两分支共有收尾转换，不声明branch_values（R12）"})

    # ---- E-BMJL 费用状态 ----
    m.add_trans(tid="t40", entity="E-BMJL", dimension="费用状态", frm=None, to="待缴费",
                action="报名", role="能力验证参加者", preconditions=[],
                expected_results=["费用状态变为待缴费", "报名记录状态初始为报名待审核", "发票状态初始为待开票"],
                traits=[], direction="forward", priority="P0",
                source_ref="19.1能力验证提供者流程", branch_values=["能力验证"],
                note={"comment": "源自e40；R7⑤首现动作，创建转换frm=None；R7②同动作共创建"})
    m.add_trans(tid="t41", entity="E-BMJL", dimension="费用状态", frm=None, to="待缴费",
                action="受理用户测量审核报名", role="项目管理员", preconditions=[],
                expected_results=["费用状态变为待缴费", "报名记录状态初始为报名待审核", "发票状态初始为待开票"],
                traits=[], direction="forward", priority="P0",
                source_ref="19.3项目状态分析", branch_values=["测量审核"],
                note={"comment": "源自e41；R7⑤首现动作，创建转换frm=None；R7②同动作共创建"})
    m.add_trans(tid="t42", entity="E-BMJL", dimension="费用状态", frm="待缴费", to="已缴费",
                action="缴费", role="能力验证参加者",
                preconditions=[precond(text="费用状态为待缴费", ptype="state_ref",
                                       ref=state_ref("E-BMJL", "费用状态", "待缴费")),
                               precond(text="报名记录状态为报名成功", ptype="state_ref",
                                       ref=state_ref("E-BMJL", "报名记录状态", "报名成功"))],
                expected_results=["费用状态变为已缴费"], traits=[], direction="forward",
                priority="P0", source_ref="19.1能力验证提供者流程；19.3项目状态分析",
                note={"comment": "源自e42；序判③；同实体他维度门禁（R6同动作多状态面，与t18互引）"})

    # ---- E-BMJL 发票状态 ----
    m.add_trans(tid="t43", entity="E-BMJL", dimension="发票状态", frm=None, to="待开票",
                action="报名", role="能力验证参加者", preconditions=[],
                expected_results=["发票状态变为待开票", "报名记录状态初始为报名待审核", "费用状态初始为待缴费"],
                traits=[], direction="forward", priority="P0",
                source_ref="19.1能力验证提供者流程", branch_values=["能力验证"],
                note={"comment": "源自e43；R7⑤首现动作，创建转换frm=None；R7②同动作共创建"})
    m.add_trans(tid="t44", entity="E-BMJL", dimension="发票状态", frm=None, to="待开票",
                action="受理用户测量审核报名", role="项目管理员", preconditions=[],
                expected_results=["发票状态变为待开票", "报名记录状态初始为报名待审核", "费用状态初始为待缴费"],
                traits=[], direction="forward", priority="P0",
                source_ref="19.3项目状态分析", branch_values=["测量审核"],
                note={"comment": "源自e44；R7⑤首现动作，创建转换frm=None；R7②同动作共创建"})
    m.add_trans(tid="t45", entity="E-BMJL", dimension="发票状态", frm="待开票", to="已开票",
                action="发票开具", role="财务管理人员",
                preconditions=[precond(text="发票状态为待开票", ptype="state_ref",
                                       ref=state_ref("E-BMJL", "发票状态", "待开票"))],
                expected_results=["发票状态变为已开票", "生成发票附件"], traits=["audit"],
                direction="forward", priority="P0",
                source_ref="19.1能力验证提供者流程；19.3项目状态分析",
                note={"comment": "源自e45；序判③；该行费用状态单元格为“已缴费/未缴费”，属门禁而非落点，原文未区分，记 ambiguity"})

    # ---- E-JFTZ 发送状态 ----
    m.add_trans(tid="t46", entity="E-JFTZ", dimension="发送状态", frm=None, to="未发送",
                action="报名", role="能力验证参加者", preconditions=[],
                expected_results=["发送状态变为未发送"], traits=[], direction="forward",
                priority="P0", source_ref="19.1能力验证提供者流程", branch_values=["能力验证"],
                note={"comment": "源自e46；R7⑤首现动作，创建转换frm=None；R7①同动作共创建，不携父实体state_ref"})
    m.add_trans(tid="t47", entity="E-JFTZ", dimension="发送状态", frm=None, to="未发送",
                action="受理用户测量审核报名", role="项目管理员", preconditions=[],
                expected_results=["发送状态变为未发送"], traits=[], direction="forward",
                priority="P0", source_ref="19.3项目状态分析", branch_values=["测量审核"],
                note={"comment": "源自e47；R7⑤首现动作，创建转换frm=None；R7①同动作共创建，不携父实体state_ref"})
    m.add_trans(tid="t48", entity="E-JFTZ", dimension="发送状态", frm="未发送", to="已发送",
                action="报名审核", role="项目管理员",
                preconditions=[precond(text="缴费通知单处于未发送状态", ptype="state_ref",
                                       ref=state_ref("E-JFTZ", "发送状态", "未发送"))],
                expected_results=["发送状态变为已发送"], traits=[], direction="forward",
                priority="P0", source_ref="19.1能力验证提供者流程；19.3项目状态分析",
                note={"comment": "源自e48；序判③；报名退回分支是否发送原文未区分，记 ambiguity"})

    # ---- E-SY 实验室状态 ----
    m.add_trans(tid="t49", entity="E-SY", dimension="实验室状态", frm=None, to="待审核",
                action="新增实验室信息", role="机构", preconditions=[],
                expected_results=["实验室状态变为待审核"], traits=[], direction="forward",
                priority="P0", source_ref="20.3.1实验室信息",
                note={"comment": "源自e49；R7⑤首现动作，创建转换frm=None"})
    m.add_trans(tid="t50", entity="E-SY", dimension="实验室状态", frm="待审核", to="启用",
                action="实验室审核", role="使用人员",
                preconditions=[precond(text="实验室处于待审核状态", ptype="state_ref",
                                       ref=state_ref("E-SY", "实验室状态", "待审核"))],
                expected_results=["实验室状态变更为启用"], traits=["audit"], direction="forward",
                priority="P0", source_ref="20.4.1.2实验室审核",
                note={"comment": "源自e50；序判③；审核结果为通过分支"})
    m.add_trans(tid="t51", entity="E-SY", dimension="实验室状态", frm="待审核", to="退回修改",
                action="实验室审核", role="使用人员",
                preconditions=[precond(text="实验室处于待审核状态", ptype="state_ref",
                                       ref=state_ref("E-SY", "实验室状态", "待审核"))],
                expected_results=["实验室状态变更为退回修改"], traits=["audit", "rollback"],
                direction="backward", priority="P1", source_ref="20.4.1.2实验室审核",
                note={"comment": "源自e51；审核结果为退回修改分支，原文表述为“已退回”，命名见登记册D8"})
    m.add_trans(tid="t52", entity="E-SY", dimension="实验室状态", frm="退回修改", to="待审核",
                action="修改实验室信息", role="机构",
                preconditions=[precond(text="实验室处于退回修改状态", ptype="state_ref",
                                       ref=state_ref("E-SY", "实验室状态", "退回修改"))],
                expected_results=["实验室状态变为待审核"], traits=[], direction="backward",
                priority="P1", source_ref="20.3.1实验室信息",
                note={"comment": "源自e52；序判backward（退回修改后于待审核），语义为重新提交审核"})
    m.add_trans(tid="t53", entity="E-SY", dimension="实验室状态", frm="启用", to="待审核",
                action="修改实验室信息", role="机构",
                preconditions=[precond(text="实验室处于启用状态", ptype="state_ref",
                                       ref=state_ref("E-SY", "实验室状态", "启用"))],
                expected_results=["实验室状态变为待审核"], traits=[], direction="backward",
                priority="P1", source_ref="20.3.1实验室信息",
                note={"comment": "源自e53；序判backward，语义为修改后重新审核"})
    m.add_trans(tid="t54", entity="E-SY", dimension="实验室状态", frm="启用", to="停用",
                action="实验室停用", role="使用人员",
                preconditions=[precond(text="实验室处于启用状态", ptype="state_ref",
                                       ref=state_ref("E-SY", "实验室状态", "启用"))],
                expected_results=["实验室状态变为停用"], traits=[], direction="lateral",
                priority="P1", source_ref="20.4.1.1实验室列表与查询",
                note={"comment": "源自e54；序判②（停用类动作）"})
    m.add_trans(tid="t55", entity="E-SY", dimension="实验室状态", frm="停用", to="启用",
                action="实验室启用", role="使用人员",
                preconditions=[precond(text="实验室处于停用状态", ptype="state_ref",
                                       ref=state_ref("E-SY", "实验室状态", "停用"))],
                expected_results=["实验室状态变为启用"], traits=[], direction="resume",
                priority="P1", source_ref="20.4.1.1实验室列表与查询",
                note={"comment": "源自e55；序判②（启用类动作）"})

    # ---- E-BZK 状态 ----
    m.add_trans(tid="t56", entity="E-BZK", dimension="状态", frm=None, to="启用",
                action="新增标准库", role="系统管理人员", preconditions=[],
                expected_results=["标准库状态变为启用"], traits=[], direction="forward",
                priority="P0", source_ref="20.4.2.2新增标准库",
                note={"comment": "源自e56；R7⑤首现动作，创建转换frm=None；创建落点双候选并列，见R3"})
    m.add_trans(tid="t57", entity="E-BZK", dimension="状态", frm="启用", to="停用",
                action="新增标准库", role="系统管理人员", preconditions=[],
                expected_results=["标准库状态变为停用"], traits=[], direction="forward",
                priority="P0", source_ref="20.4.2.2新增标准库",
                note={"comment": "源自e57；创建落点双候选并列（状态单选框必填），未单选"})
    m.add_trans(tid="t58", entity="E-BZK", dimension="状态", frm="启用", to="停用",
                action="停用标准库", role="系统管理人员",
                preconditions=[precond(text="标准库处于启用状态", ptype="state_ref",
                                       ref=state_ref("E-BZK", "状态", "启用"))],
                expected_results=["标准库状态变为停用"], traits=[], direction="lateral",
                priority="P1", source_ref="20.4.2.5停用/启用标准库",
                note={"comment": "源自e58；序判②（停用类动作）"})
    m.add_trans(tid="t59", entity="E-BZK", dimension="状态", frm="停用", to="启用",
                action="启用标准库", role="系统管理人员",
                preconditions=[precond(text="标准库处于停用状态", ptype="state_ref",
                                       ref=state_ref("E-BZK", "状态", "停用"))],
                expected_results=["标准库状态变为启用"], traits=[], direction="resume",
                priority="P1", source_ref="20.4.2.5停用/启用标准库",
                note={"comment": "源自e59；序判②（启用类动作）"})

    # ===== op-转换关联（R14）=====
    m.link_op_transition(entity="E-XM", op="设计方案编制", transitions=["t01", "t04"],
                         note={"comment": "两分支同action不同frm，跨分支关联"})
    m.link_op_transition(entity="E-XM", op="能力验证计划发布", transitions=["t02", "t05"],
                         note={"comment": "同动作多状态面（项目状态、通知状态）"})
    m.link_op_transition(entity="E-XM", op="能力验证预通知",
                         transitions=["t06", "t07", "t13", "t14"],
                         note={"comment": "斜杠分支拆行后的四条转换"})
    m.link_op_transition(entity="E-BMJL", op="提交审核", transitions=["t37", "t38"],
                         note={"comment": "批量提交审核与编制结果报告/结果通知单同指报告/证书审核中（登记册D15）"})
    m.link_op_transition(entity="E-BMJL", op="结果报告回收", transitions=["t36"],
                         note={"comment": "结果退回修改分支"})
    m.link_op_transition(entity="E-BMJL", op="评价", transitions=["t15"],
                         note={"comment": "跨实体：目标为E-XM项目评价状态"})
    m.link_op_transition(entity="E-BMJL", op="结果确认", transitions=["t16"],
                         note={"comment": "跨实体：目标为E-XM项目评价状态"})
    m.link_op_transition(entity="E-SY", op="实验室审核", transitions=["t50", "t51"],
                         note={"comment": "审核结果通过/退回修改两分支"})
    m.link_op_transition(entity="E-SY", op="实验室修改", transitions=["t52", "t53"],
                         note={"comment": "修改后重新进入待审核"})
    m.link_op_transition(entity="E-SY", op="实验室停用", transitions=["t54"])
    m.link_op_transition(entity="E-SY", op="实验室启用", transitions=["t55"])
    m.link_op_transition(entity="E-BZK", op="新增标准库", transitions=["t56", "t57"],
                         note={"comment": "创建落点双候选并列"})
    m.link_op_transition(entity="E-BZK", op="停用标准库", transitions=["t58"])
    m.link_op_transition(entity="E-BZK", op="启用标准库", transitions=["t59"])
    m.link_op_transition(entity="E-BZK", op="修改标准库", transitions=["t58", "t59"],
                         note={"comment": "修改表单含状态单选框，可经修改变更标准库状态"})

    # ===== 因果（序10）：零调用豁免，见登记册D12 =====

    # ===== 约束（序11）=====
    # add_invalid：全文无明文禁止的状态转换句，零调用豁免，见登记册D11

    m.add_xc(xid="x01", source_entity="E-BMJL", source_transition="t31", source_state="报名成功",
             target_entity="E-JFTZ", target_dimension="发送状态", target_condition="已发送",
             desc="报名审核通过后联动发送缴费通知单", source_ref="19.1能力验证提供者流程；19.3项目状态分析",
             target_transition="t48", xc_source="联动")
    m.add_xc(xid="x02", source_entity="E-BMJL", source_transition="t42", source_state="已缴费",
             target_entity="E-YP", target_dimension="样品状态", target_condition="待核查",
             desc="报名缴费后联动将样品置为待核查", source_ref="19.1能力验证提供者流程",
             target_transition="t18", xc_source="联动")
    m.add_xc(xid="x03", source_entity="E-XM", source_transition="t02", source_state="报名中",
             target_entity="E-BMJL", target_dimension="报名记录状态", target_condition="报名待审核",
             desc="项目处于报名中状态后方可报名，新报名记录初始化为报名待审核",
             source_ref="19.1能力验证提供者流程", target_transition="t28", xc_source="4.5判")

    m.add_br(bid="b01", category="validation",
             desc="机构新增/修改实验室信息后需经管理用户审核通过后方可用于项目报名",
             entities_involved=["E-SY"], source_ref="20.3.1实验室信息", restrictive=True,
             constrained_entity="E-SY",
             note={"role": "管理用户", "comment": "restrictive命中“需经…方可”"})
    m.add_br(bid="b02", category="validation",
             desc="实验室审核结果为通过时，审核意见可以为空",
             entities_involved=["E-SY"], source_ref="20.4.1.2实验室审核",
             note={"comment": "非限制性，允许为空"})
    m.add_br(bid="b03", category="validation",
             desc="实验室审核结果为退回修改时，必须填写审核意见",
             entities_involved=["E-SY"], source_ref="20.4.1.2实验室审核", restrictive=True,
             constrained_entity="E-SY", note={"comment": "restrictive命中“必须填写”"})
    m.add_br(bid="b04", category="computation",
             desc="审核结果为通过时，为当前数据生成该数据的快照记录",
             entities_involved=["E-SY"], source_ref="20.4.1.2实验室审核",
             note={"comment": "系统行为，无状态落点"})
    m.add_br(bid="b05", category="validation",
             desc="停用的标准库在项目创建等环节不可被选择",
             entities_involved=["E-BZK", "E-XM"], source_ref="20.4.2.5停用/启用标准库",
             restrictive=True, constrained_entity="E-BZK",
             note={"comment": "restrictive命中“不可被选择”"})
    m.add_br(bid="b06", category="validation",
             desc="含有子项的测试项记录不允许删除",
             entities_involved=["E-CSX"], source_ref="20.4.2.10删除测试项",
             restrictive=True, constrained_entity="E-CSX",
             note={"comment": "restrictive命中“不允许删除”"})
    m.add_br(bid="b07", category="validation",
             desc="存在子项的子领域测试项数据不可以删除",
             entities_involved=["E-ZLY"], source_ref="20.4.3.4删除测试项",
             restrictive=True, constrained_entity="E-ZLY",
             note={"comment": "restrictive命中“不可以删除”"})
    m.add_br(bid="b08", category="authorization",
             desc="只有系统管理员和项目管理员可以查看信息发送记录",
             entities_involved=["E-XXJL"], source_ref="20.4.4.1信息发送记录",
             restrictive=True, constrained_entity="E-XXJL",
             note={"role": "系统管理员、项目管理员", "comment": "restrictive命中“只有…可以”"})
    m.add_br(bid="b09", category="validation",
             desc="只有已上传对应文件且未提交审核的记录才可以被选定",
             entities_involved=["E-BMJL"], source_ref="20.5.1.3项目批量操作",
             restrictive=True, constrained_entity="E-BMJL",
             note={"comment": "restrictive命中“只有…才”"})
    m.add_br(bid="b10", category="validation",
             desc="消息发送时接收人1和接收人2不能同时为空",
             entities_involved=["E-XM"], source_ref="20.5.1.4优化消息发送功能",
             restrictive=True, constrained_entity="E-XM",
             note={"comment": "restrictive命中“不能同时为空”"})
    m.add_br(bid="b11", category="computation",
             desc="项目状态为待开始、报名中时接收人1实验室列表为所有实验室，其他状态为报名实验室",
             entities_involved=["E-XM"], source_ref="20.5.1.4优化消息发送功能",
             note={"comment": "按项目状态取值的计算规则"})
    m.add_br(bid="b12", category="validation",
             desc="已报名项目可多次进行付款操作，不对付款金额进行校验限制",
             entities_involved=["E-BMJL"], source_ref="20.5.2.1已报名项目增加多次付款功能",
             note={"comment": "放宽型约束，非强制措辞","branch_dimension":"项目类型"})
    m.add_br(bid="b13", category="notification",
             desc="系统每天上午9点对系统中的证书信息进行查询，证书距到期时间等于30天时通过邮件方式对用户进行提醒，并抄送项目管理员",
             entities_involved=["E-BMJL"], source_ref="20.5.2.3增加证书到期前30天提醒功能",
             restrictive=True, note={"comment": "restrictive命中“每天上午9点”“30天”"})
    m.add_br(bid="b14", category="notification",
             desc="管理用户对报名信息操作后，在报名审核、发样通知、测试结果审核、结果通知单发布节点使用短信方式对用户进行通知",
             entities_involved=["E-BMJL"], source_ref="20.5.3.2操作节点增加用户短信通知",
             note={"comment": "无强制措辞"})
    m.add_br(bid="b15", category="authorization",
             desc="评价人员只能对自己的评价结果进行修改，不能查看和修改其他评价人员的评价结果",
             entities_involved=["E-BMJL"], source_ref="20.7.1.2协同评价",
             restrictive=True, constrained_entity="E-BMJL",
             note={"role": "评价人员", "comment": "restrictive命中“只能”“不能”"})
    m.add_br(bid="b16", category="computation",
             desc="新建项目时第一个被选择的评价人员默认做为评价组长",
             entities_involved=["E-XM"], source_ref="20.7.1项目列表",
             note={"comment": "默认值规则，无强制措辞"})
    m.add_br(bid="b17", category="notification",
             desc="用户通过表单或审核一个已存在的任务生成新的审核任务后，系统发送短信通知相关负责人，短信内容为“您有一个新的xxx审核任务，请及时处理”",
             entities_involved=["E-BMJL"], source_ref="20.9.1.3增加任务提醒",
             note={"comment": "系统行为，无强制措辞"})
    m.add_br(bid="b18", category="validation",
             desc="退款金额不能为大于当前缴费金额",
             entities_involved=["E-BMJL"], source_ref="20.10.2.3缴费单退款",
             restrictive=True, constrained_entity="E-BMJL",
             note={"comment": "restrictive命中“不能为大于”"})
    m.add_br(bid="b19", category="computation",
             desc="多次退款金额做累加处理，退款金额使用红色字体且大于0时显示",
             entities_involved=["E-BMJL"], source_ref="20.10.2.3缴费单退款",
             note={"comment": "计算规则"})
    m.add_br(bid="b20", category="computation",
             desc="实际付款=付款金额-退款金额",
             entities_involved=["E-BMJL"], source_ref="20.10.2.3缴费单退款",
             note={"comment": "计算规则"})
    m.add_br(bid="b21", category="validation",
             desc="系统对关键操作实施留痕机制，自动记录操作者的身份、时间戳、操作细节及结果，生成不可篡改的审计日志",
             entities_involved=["E-XM", "E-BMJL"], source_ref="20.11.1.2安全性相关内容优化",constrained_entity="E-BMJL",
             restrictive=True, note={"comment": "restrictive命中“不可篡改”；平台级约束"})
    m.add_br(bid="b22", category="timing",
             desc="并发100时，每个页面响应时间不超过5秒",
             entities_involved=["E-XM"], source_ref="21.3性能要求", restrictive=True,
             note={"comment": "restrictive命中“不超过”"})
    m.add_br(bid="b23", category="timing",
             desc="单次报名操作成功率应达到95%以上",
             entities_involved=["E-BMJL"], source_ref="21.3性能要求", restrictive=True,
             note={"comment": "restrictive命中量化“95%以上”"})

    # ===== 裁决登记册 =====
    # [D1] 冲突：19.3枚举表将“样品状态”分组于“验证项目状态”（②项目），19.1流程表“样品状态”列首现行为“缴费”（动作承载主体为报名记录，①） | 裁决：①在19.1/19.3两分支分别指向报名记录与样品侧，互斥不可统一，按R1③语义最近实体独立建E-YP样品 | 引用：R1、R2
    # [D2] 冲突：19.1“预通知状态”列首现于“能力验证计划发布”行（①项目），19.3枚举表将“通知状态”分组于“报名记录状态”（②报名记录） | 裁决：按R1①建维于E-XM，②入ambiguity | 引用：R1
    # [D3] 冲突：19.3测量审核流程“受理用户测量审核报名”先置项目状态“报名中”，“设计方案编制”后置“待开始”，与19.3枚举序（待开始先于报名中）相反 | 裁决：t04序判backward，语义forward | 引用：R11
    # [D4] 冲突：E-XM通知状态t14“已审核→待确认”按枚举序（待确认先于已审核）为backward，流程语义为审核后进入发送确认 | 裁决：语义forward | 引用：R11
    # [D5] 冲突：E-XM通知状态t11“待审核→退回”按枚举序为forward，“退回”为驳回类后继态 | 裁决：语义backward | 引用：R11
    # [D6] 冲突：19.3枚举“项目状态”含“进行中”“报告审核中”，19.1/19.3两表均无落点；“已结束”仅被20.5.1.1文件整理按钮引用 | 裁决：三值保留孤岛不补边，已结束由op stage_hint承载按钮可见性 | 引用：R5
    # [D7] 冲突：19.1“缴费通知单”列以独立名词单列且有状态值，19.3测量审核另有“编制缴纳测量审核费用通知”动作 | 裁决：按R2拆分E-JFTZ，结构判(b)（能力验证分支随报名记录同批创建），差异记ambiguity | 引用：R2
    # [D8] 冲突：20.3.1实验室状态枚举为“退回修改”，20.4.1.1查询选项与20.4.1.2审核细则为“已退回” | 裁决：按R3枚举原词命名“退回修改”，“已退回”入ambiguity | 引用：R3
    # [D9] 冲突：19.1/19.3为同维度双章节平行流程且创建转换落点次序互逆（能力验证先项目后报名记录，测量审核相反） | 裁决：按R12平行流程型，单分支(frm,to)声明branch_values，共有(frm,to)不声明 | 引用：R12
    # [D10] 冲突：19.1“报名”行报名记录状态为“报名待审核/已撤销”斜杠，“已撤销”为撤销类后继态 | 裁决：不立为第二出生行，回推frm=报名待审核，撤销动作未单列按inferred补op与转换 | 引用：§1斜杠规则、R9
    # [D11] 冲突：序11要求add_invalid调用，全文无明文禁止的状态转换句 | 裁决：add_invalid零调用豁免 | 引用：§3 invalid
    # [D12] 冲突：序10要求add_causal调用，全文状态推进均由用户动作承载，无“X变直接致Y变”的自动推进语句（证书到期提醒、任务提醒为定时通知，由BR承载） | 裁决：add_causal零调用豁免 | 引用：R13
    # [D13] 冲突：目录章节号为6/7/8，正文为19/20/21 | 裁决：source_ref一律取正文真实章节号 | 引用：§0 source_ref
    # [D14] 冲突：19.3“预通知状态”列在测量审核流程中出现“待审核/退回/已审核”等审核态，与19.1“未发送/已发送/待确认/已确认”发送态混用 | 裁决：合并入E-XM通知状态维度，值域取枚举∪台账推导值，差异记ambiguity | 引用：R3
    # [D15] 冲突：20.5.1.3“提交审核”批量操作与19.1“编制结果报告”均指向“报告/证书审核中” | 裁决：op提交审核关联t37/t38，note点名 | 引用：R14
    return m
