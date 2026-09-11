"""网数中心能力验证服务平台升级维护项目-需求分析与设计 需求数据。"""
from srs_pipeline import DomainModel, N, attr, op, precond, state_ref

def build() -> DomainModel:
    m = DomainModel(source="网数中心能力验证服务平台升级维护项目-需求分析与设计", document_scope="§3.2；§5–§18；§19.1–§19.5；§20.3–§20.11；平行流程差异：§19.1能力验证与§19.2测量审核为同一状态面组的平行生命周期（创建动作互异、推进落点次序互逆），§20.5/§20.6为两侧功能镜像章节；§20.8统计报表模块为纯查询无状态落点，按落点判定③排除不入台账")
    # ===== 事件台账（§2）=====
    # —— E-XM 验证项目 / 项目状态（§19.1/§19.2 流程表 + §19.3 枚举；平行流程型：能力验证创建=设计方案编制、测量审核创建=受理用户测量审核报名，落点次序互逆）——
    m.add_event(eid="e01", entity="E-XM", dimension="项目状态", action="设计方案编制", actor="策划人员", precondition="初始", consequence="待开始", source_ref="19.1方案设计阶段")
    m.add_event(eid="e02", entity="E-XM", dimension="项目状态", action="能力验证计划发布", actor="项目管理员", precondition="待开始", consequence="报名中", source_ref="19.1实施阶段")
    m.add_event(eid="e03", entity="E-XM", dimension="项目状态", action="受理用户测量审核报名", actor="项目管理员", precondition="初始", consequence="报名中", source_ref="19.2项目准备阶段")
    m.add_event(eid="e04", entity="E-XM", dimension="项目状态", action="设计方案编制", actor="策划人员", precondition="报名中", consequence="待开始", source_ref="19.2方案设计阶段")
    # e05/e06：inferred——流程表项目状态列自实施阶段中段起不再标注报名中/待开始，按§19.1/§19.2实施阶段与§19.3枚举"进行中"对应落点（§20.8.1.2"进行中的项目"统计指标佐证）
    m.add_event(eid="e05", entity="E-XM", dimension="项目状态", action="能力验证预通知", actor="项目管理员", precondition="报名中", consequence="进行中", source_ref="19.1实施阶段")
    m.add_event(eid="e06", entity="E-XM", dimension="项目状态", action="样品领用登记", actor="样品管理员", precondition="待开始", consequence="进行中", source_ref="19.2实施阶段")
    # e07/e08：J8聚合级铁律示例——聚合级前置须为「进行中；E-BMJL.结果已提交」
    m.add_event(eid="e07", entity="E-XM", dimension="项目状态", action="编制结果报告", actor="策划人员", precondition="进行中；E-BMJL.结果已提交", consequence="报告审核中", source_ref="19.1报告编制和结果通知")
    m.add_event(eid="e08", entity="E-XM", dimension="项目状态", action="编制结果通知单", actor="策划人员", precondition="进行中；E-BMJL.结果已提交", consequence="报告审核中", source_ref="19.2报告编制和结果通知")
    # e09/e10：inferred——§19.1"项目验收总结…结束：流程的终点"/§19.2"归档阶段：文件收集，记录归档。结束：流程的终点"＋§19.3枚举"已结束"；§20.5.1.1"已结束的项目"引用佐证
    m.add_event(eid="e09", entity="E-XM", dimension="项目状态", action="项目验收总结", actor="策划人员", precondition="报告审核中", consequence="已结束", source_ref="19.1项目验收总结")
    m.add_event(eid="e10", entity="E-XM", dimension="项目状态", action="记录归档", actor="策划人员", precondition="报告审核中", consequence="已结束", source_ref="19.2归档阶段")
    # —— E-XM 验证项目 / 样品状态（流程表样品状态列；§19.3枚举仅"待核查，已核查"，其余为台账推导值）——
    # e11：能力验证分支样品出生值随缴费行首现；J8聚合级前置「初始；E-BMJL.待缴费」
    m.add_event(eid="e11", entity="E-XM", dimension="样品状态", action="缴费", actor="能力验证参加者", precondition="初始；E-BMJL.待缴费", consequence="待核查", source_ref="19.1实施阶段")
    # e12：测量审核分支样品出生值随样品领用登记行首现；J8聚合级前置「初始；E-BMJL.未发送」
    m.add_event(eid="e12", entity="E-XM", dimension="样品状态", action="样品领用登记", actor="样品管理员", precondition="初始；E-BMJL.未发送", consequence="待核查", source_ref="19.2实施阶段")
    # e13/e14："已核查、待发样"顿号快照逐值登记落点
    m.add_event(eid="e13", entity="E-XM", dimension="样品状态", action="样品核查", actor="样品制备人员", precondition="待核查", consequence="已核查", source_ref="19.1实施阶段")
    m.add_event(eid="e14", entity="E-XM", dimension="样品状态", action="样品核查", actor="样品制备人员", precondition="待核查", consequence="待发样", source_ref="19.1实施阶段")
    # e15/e16：顿号快照两现值（已核查、待发样）在发放动作汇合落已发样，逐值拆行；J8聚合级前置携记录级E-BMJL.待发样
    m.add_event(eid="e15", entity="E-XM", dimension="样品状态", action="样品发放,作业指导书发送", actor="项目管理员", precondition="已核查；E-BMJL.待发样", consequence="已发样", source_ref="19.1实施阶段")
    m.add_event(eid="e16", entity="E-XM", dimension="样品状态", action="样品发放,作业指导书发送", actor="项目管理员", precondition="待发样；E-BMJL.待发样", consequence="已发样", source_ref="19.1实施阶段")
    # e17–e19："已还样、待核查/无需还样"顿号快照＋斜杠或语义，逐值拆行；仅§19.1出现该值组合
    m.add_event(eid="e17", entity="E-XM", dimension="样品状态", action="参加者测试与结果提交", actor="能力验证参加者", precondition="已发样；E-BMJL.结果待提交", consequence="已还样", source_ref="19.1实施阶段")
    m.add_event(eid="e18", entity="E-XM", dimension="样品状态", action="参加者测试与结果提交", actor="能力验证参加者", precondition="已发样；E-BMJL.结果待提交", consequence="待核查", source_ref="19.1实施阶段")
    m.add_event(eid="e19", entity="E-XM", dimension="样品状态", action="参加者测试与结果提交", actor="能力验证参加者", precondition="已发样；E-BMJL.结果待提交", consequence="无需还样", source_ref="19.1实施阶段")
    # e20：§19.2动作逐字含"，返样"，与e17拆行；仅§19.2出现
    m.add_event(eid="e20", entity="E-XM", dimension="样品状态", action="参加者测试与结果提交，返样", actor="能力验证参加者", precondition="已发样；E-BMJL.结果待提交", consequence="待核查", source_ref="19.2实施阶段")
    m.add_event(eid="e21", entity="E-XM", dimension="样品状态", action="结果报告回收", actor="项目管理员", precondition="待核查", consequence="已核查", source_ref="19.2报告编制和结果通知")
    # —— E-BMJL 报名记录 / 报名记录状态（§19.3枚举9值）——
    m.add_event(eid="e22", entity="E-BMJL", dimension="报名记录状态", action="报名", actor="能力验证参加者", precondition="初始；E-XM.报名中", consequence="报名待审核", source_ref="19.1实施阶段")
    # e23：受理报名同动作使E-XM.项目状态出生"报名中"，父状态门禁由本动作同批建立，不携（同动作共创建，五查①豁免）
    m.add_event(eid="e23", entity="E-BMJL", dimension="报名记录状态", action="受理用户测量审核报名", actor="项目管理员", precondition="初始", consequence="报名待审核", source_ref="19.2项目准备阶段")
    # e24：inferred——"报名待审核/已撤销"斜杠或语义，已撤销为撤销类后继态不立第二出生行，回推触发动作=撤销报名（原文未单列，动作入operations）
    m.add_event(eid="e24", entity="E-BMJL", dimension="报名记录状态", action="撤销报名", actor="能力验证参加者", precondition="报名待审核", consequence="已撤销", source_ref="19.1实施阶段")
    # e25/e26："报名退回/成功"斜杠或语义逐值拆行，分支值=报名审核结果（通过/退回修改，§20.5.3.2命名）
    m.add_event(eid="e25", entity="E-BMJL", dimension="报名记录状态", action="报名审核", actor="项目管理员", precondition="报名待审核", consequence="报名成功", source_ref="19.1实施阶段")
    m.add_event(eid="e26", entity="E-BMJL", dimension="报名记录状态", action="报名审核", actor="项目管理员", precondition="报名待审核", consequence="报名退回", source_ref="19.1实施阶段")
    # e27：行内他列驻留值E-XM.样品状态=待核查按门禁判定写入precondition
    m.add_event(eid="e27", entity="E-BMJL", dimension="报名记录状态", action="能力验证预通知", actor="项目管理员", precondition="报名成功；E-XM.待核查", consequence="结果待提交", source_ref="19.1实施阶段")
    m.add_event(eid="e28", entity="E-BMJL", dimension="报名记录状态", action="参加者测试与结果提交", actor="能力验证参加者", precondition="结果待提交", consequence="结果已提交", source_ref="19.1实施阶段")
    m.add_event(eid="e29", entity="E-BMJL", dimension="报名记录状态", action="参加者测试与结果提交，返样", actor="能力验证参加者", precondition="结果待提交", consequence="结果已提交", source_ref="19.2实施阶段")
    # e30："结果已提交/结果退回修改"斜杠拆行：结果退回修改为退回类后继态，回推触发动作=结果报告回收环节的测试结果审核退回（§20.5.3.2），真实frm=结果已提交
    m.add_event(eid="e30", entity="E-BMJL", dimension="报名记录状态", action="结果报告回收", actor="项目管理员", precondition="结果已提交", consequence="结果退回修改", source_ref="19.1报告编制和结果通知")
    # e31：inferred——结果退回修改出边：退回后参加者重新提交，§19.4"提交结果报告"步骤
    m.add_event(eid="e31", entity="E-BMJL", dimension="报名记录状态", action="提交结果报告", actor="能力验证参加者", precondition="结果退回修改", consequence="结果已提交", source_ref="19.4能力验证参加者工作流程分析")
    # e32/e33：J8记录级（聚合级e07/e08前置携本面结果已提交）
    m.add_event(eid="e32", entity="E-BMJL", dimension="报名记录状态", action="编制结果报告", actor="策划人员", precondition="结果已提交", consequence="报告/证书审核中", source_ref="19.1报告编制和结果通知")
    m.add_event(eid="e33", entity="E-BMJL", dimension="报名记录状态", action="编制结果通知单", actor="策划人员", precondition="结果已提交", consequence="报告/证书审核中", source_ref="19.2报告编制和结果通知")
    m.add_event(eid="e34", entity="E-BMJL", dimension="报名记录状态", action="发放结果报告和证书", actor="项目管理员", precondition="报告/证书审核中", consequence="报告/证书已发布", source_ref="19.1报告编制和结果通知")
    # —— E-BMJL 报名记录 / 预通知状态（§19.3枚举行"通知状态"并入本维度承载；流程表列名"预通知状态"）——
    # e35/e36：多面出生值——报名/受理报名同动作建立，五查②在t22/t23 expected_results逐面声明
    m.add_event(eid="e35", entity="E-BMJL", dimension="预通知状态", action="报名", actor="能力验证参加者", precondition="初始", consequence="未发送", source_ref="19.1实施阶段")
    m.add_event(eid="e36", entity="E-BMJL", dimension="预通知状态", action="受理用户测量审核报名", actor="项目管理员", precondition="初始", consequence="未发送", source_ref="19.2项目准备阶段")
    m.add_event(eid="e37", entity="E-BMJL", dimension="预通知状态", action="样品领用登记", actor="样品管理员", precondition="未发送", consequence="待审核", source_ref="19.2实施阶段")
    # e38/e39：inferred——"待审核/退回/已审核"或语义回推审核动作（§7技术主管：审核能力验证计划邀请函或通知），动作入operations
    m.add_event(eid="e38", entity="E-BMJL", dimension="预通知状态", action="审核预通知", actor="技术主管", precondition="待审核", consequence="退回", source_ref="19.2实施阶段")
    m.add_event(eid="e39", entity="E-BMJL", dimension="预通知状态", action="审核预通知", actor="技术主管", precondition="待审核", consequence="已审核", source_ref="19.2实施阶段")
    # e40/e41：能力验证无审核环节直发，frm=未发送；"已发送/待确认"斜杠或语义逐值拆行
    m.add_event(eid="e40", entity="E-BMJL", dimension="预通知状态", action="能力验证预通知", actor="项目管理员", precondition="未发送", consequence="已发送", source_ref="19.1实施阶段")
    m.add_event(eid="e41", entity="E-BMJL", dimension="预通知状态", action="能力验证预通知", actor="项目管理员", precondition="未发送", consequence="待确认", source_ref="19.1实施阶段")
    # e42/e43：测量审核经审核后发送，frm=已审核；斜杠或语义逐值拆行
    m.add_event(eid="e42", entity="E-BMJL", dimension="预通知状态", action="能力验证预通知", actor="项目管理员", precondition="已审核", consequence="已发送", source_ref="19.2实施阶段")
    m.add_event(eid="e43", entity="E-BMJL", dimension="预通知状态", action="能力验证预通知", actor="项目管理员", precondition="已审核", consequence="待确认", source_ref="19.2实施阶段")
    # e44/e45：inferred——流程表样品发放行预通知状态=已确认，回推§19.4"接收能力验证计划并确认"步骤；e45覆盖"已发送/待确认"并存的系统侧现值
    m.add_event(eid="e44", entity="E-BMJL", dimension="预通知状态", action="接收能力验证计划并确认", actor="能力验证参加者", precondition="待确认", consequence="已确认", source_ref="19.4能力验证参加者工作流程分析")
    m.add_event(eid="e45", entity="E-BMJL", dimension="预通知状态", action="接收能力验证计划并确认", actor="能力验证参加者", precondition="已发送", consequence="已确认", source_ref="19.4能力验证参加者工作流程分析")
    # —— E-BMJL 报名记录 / 报名记录样品状态（§19.3枚举：待发样、待收样、已收样、已确认）——
    m.add_event(eid="e46", entity="E-BMJL", dimension="报名记录样品状态", action="报名", actor="能力验证参加者", precondition="初始", consequence="待发样", source_ref="19.1实施阶段")
    m.add_event(eid="e47", entity="E-BMJL", dimension="报名记录样品状态", action="受理用户测量审核报名", actor="项目管理员", precondition="初始", consequence="待发样", source_ref="19.2项目准备阶段")
    # e48：inferred——流程表无本面列，由§19.3枚举＋§19.1样品发放行推导
    m.add_event(eid="e48", entity="E-BMJL", dimension="报名记录样品状态", action="样品发放,作业指导书发送", actor="项目管理员", precondition="待发样", consequence="待收样", source_ref="19.1实施阶段")
    m.add_event(eid="e49", entity="E-BMJL", dimension="报名记录样品状态", action="接收样品", actor="能力验证参加者", precondition="待收样", consequence="已收样", source_ref="19.4能力验证参加者工作流程分析")
    # —— E-BMJL 报名记录 / 费用状态（§19.3枚举：待缴费、已缴费）——
    m.add_event(eid="e50", entity="E-BMJL", dimension="费用状态", action="报名", actor="能力验证参加者", precondition="初始", consequence="待缴费", source_ref="19.1实施阶段")
    m.add_event(eid="e51", entity="E-BMJL", dimension="费用状态", action="受理用户测量审核报名", actor="项目管理员", precondition="初始", consequence="待缴费", source_ref="19.2项目准备阶段")
    m.add_event(eid="e52", entity="E-BMJL", dimension="费用状态", action="缴费", actor="能力验证参加者", precondition="待缴费", consequence="已缴费", source_ref="19.1实施阶段")
    # —— E-BMJL 报名记录 / 发票状态（§19.3枚举：待开票、已开票）——
    m.add_event(eid="e53", entity="E-BMJL", dimension="发票状态", action="报名", actor="能力验证参加者", precondition="初始", consequence="待开票", source_ref="19.1实施阶段")
    m.add_event(eid="e54", entity="E-BMJL", dimension="发票状态", action="受理用户测量审核报名", actor="项目管理员", precondition="初始", consequence="待开票", source_ref="19.2项目准备阶段")
    # e55：流程表费用状态列"已缴费/未缴费"两口径并列（开票不强制已缴费），未对费用状态设门禁
    m.add_event(eid="e55", entity="E-BMJL", dimension="发票状态", action="发票开具", actor="财务管理人员", precondition="待开票", consequence="已开票", source_ref="19.1实施阶段")
    # —— E-JFTZ 缴费通知单 / 缴费通知单状态（流程表"缴费通知单"列；§19.3无此枚举，纯台账推导值）——
    m.add_event(eid="e56", entity="E-JFTZ", dimension="缴费通知单状态", action="报名", actor="能力验证参加者", precondition="初始", consequence="未发送", source_ref="19.1实施阶段")
    m.add_event(eid="e57", entity="E-JFTZ", dimension="缴费通知单状态", action="受理用户测量审核报名", actor="项目管理员", precondition="初始", consequence="未发送", source_ref="19.2项目准备阶段")
    m.add_event(eid="e58", entity="E-JFTZ", dimension="缴费通知单状态", action="报名审核", actor="项目管理员", precondition="未发送", consequence="已发送", source_ref="19.1实施阶段")
    # —— E-PJ 评价 / 评价状态（无§19.3枚举；状态面准入：§20.7.1.3"项目评价状态关闭"＋退回修改"开启下一轮评价"＋§20.7.1.2评价流程，≥2处状态变化语句）——
    # e59：inferred——新建项目选择评价人员时建立评价（§20.7.1），评价状态出生待评价
    m.add_event(eid="e59", entity="E-PJ", dimension="评价状态", action="新建项目", actor="项目管理员", precondition="初始", consequence="待评价", source_ref="20.7.1项目列表")
    m.add_event(eid="e60", entity="E-PJ", dimension="评价状态", action="评价人员进行评价", actor="评价人员", precondition="待评价；E-BMJL.结果已提交", consequence="评价中", source_ref="20.7.1.2协同评价")
    m.add_event(eid="e61", entity="E-PJ", dimension="评价状态", action="结果确认", actor="评价组长", precondition="评价中", consequence="已确认", source_ref="20.7.1.3评价确认")
    # e62：自环——退回修改保存历史结果并开启下一轮评价，状态停留评价中
    m.add_event(eid="e62", entity="E-PJ", dimension="评价状态", action="退回修改", actor="评价组长", precondition="评价中", consequence="评价中", source_ref="20.7.1.3评价确认")
    # —— E-LAB 实验室 / 实验室状态（§20.3.1枚举行直给：待审核、启用、停用、退回修改；§20.4.1.1查询选项同位置作"已退回"，两口径并列）——
    m.add_event(eid="e63", entity="E-LAB", dimension="实验室状态", action="新增实验室信息", actor="机构", precondition="初始", consequence="待审核", source_ref="20.3.1实验室信息")
    # e64/e65：inferred——审核对象含"机构提交的新增或修改的实验室信息"（§20.4.1.2），修改后重新提交审核
    m.add_event(eid="e64", entity="E-LAB", dimension="实验室状态", action="修改实验室信息", actor="机构", precondition="退回修改", consequence="待审核", source_ref="20.4.1.3实验室修改")
    m.add_event(eid="e65", entity="E-LAB", dimension="实验室状态", action="修改实验室信息", actor="机构", precondition="启用", consequence="待审核", source_ref="20.4.1.3实验室修改")
    m.add_event(eid="e66", entity="E-LAB", dimension="实验室状态", action="实验室审核", actor="管理用户", precondition="待审核", consequence="启用", source_ref="20.4.1.2实验室审核")
    m.add_event(eid="e67", entity="E-LAB", dimension="实验室状态", action="实验室审核", actor="管理用户", precondition="待审核", consequence="退回修改", source_ref="20.4.1.2实验室审核")
    m.add_event(eid="e68", entity="E-LAB", dimension="实验室状态", action="停用实验室", actor="管理用户", precondition="启用", consequence="停用", source_ref="20.4.1.1实验室列表与查询")
    m.add_event(eid="e69", entity="E-LAB", dimension="实验室状态", action="启用实验室", actor="管理用户", precondition="停用", consequence="启用", source_ref="20.4.1.1实验室列表与查询")
    # —— E-BZ 标准库 / 标准库状态（§20.4.2.1枚举行直给：启用/停用）——
    # e70：新增表单状态单选含启用/停用，initial取启用（停用的标准库在项目创建等环节不可被选择，§20.4.2.5），两口径并列注ambiguity
    m.add_event(eid="e70", entity="E-BZ", dimension="标准库状态", action="新增标准库", actor="超级管理员", precondition="初始", consequence="启用", source_ref="20.4.2.2新增标准库")
    m.add_event(eid="e71", entity="E-BZ", dimension="标准库状态", action="停用标准库", actor="超级管理员", precondition="启用", consequence="停用", source_ref="20.4.2.5停用/启用标准库")
    m.add_event(eid="e72", entity="E-BZ", dimension="标准库状态", action="启用标准库", actor="超级管理员", precondition="停用", consequence="启用", source_ref="20.4.2.5停用/启用标准库")
    m.set_prohibition_config(config={
        "action_verbs": ["编制", "发布", "受理", "报名", "审核", "批准", "缴费", "开具", "发放", "发送", "核查", "领用", "登记", "提交", "回收", "评价", "统计", "确认", "退回", "归档", "新增", "修改", "删除", "上传", "下载", "导出", "导入", "整理", "查询", "验收", "签章"],
        "prohibit_keywords": ["不能同时为空", "不能查看和修改", "不能为大于", "不允许删除", "不可以删除", "不可被选择", "不可恢复", "不允许从", "不可以从"],
    })
    # 回写（来源 Step 3 推导动作与§20操作动词，追加去重）：撤销/启用/停用/接收/另存/退款/审批为推导与操作动词，无判别力词根（操作/处理/进行）未入
    m.add_action_verbs(verbs=["撤销", "启用", "停用", "接收", "另存", "退款", "审批", "领用"])
    m.add_prohibit_keywords(keywords=["不可被选择"])
    # Step 1→3
    # ===== Step 1.2 角色（来源：§5–§18用户角色分析 ∪ §3.2角色权限）=====
    m.add_role(id="r01", name="项目管理员")
    m.add_role(id="r02", name="能力验证参加者")
    m.add_role(id="r03", name="策划人员")
    m.add_role(id="r04", name="技术主管")
    m.add_role(id="r05", name="授权签字人")
    m.add_role(id="r06", name="实验室负责人")
    m.add_role(id="r07", name="评价人员")
    m.add_role(id="r08", name="评价组长")
    m.add_role(id="r09", name="统计人员")
    m.add_role(id="r10", name="样品制备人员")
    m.add_role(id="r11", name="样品管理员")
    m.add_role(id="r12", name="财务管理人员")
    m.add_role(id="r13", name="系统管理人员")
    m.add_role(id="r14", name="质量专员", readonly=True)
    m.add_role(id="r15", name="监督员", readonly=True)
    m.add_role(id="r16", name="超级管理员")
    m.add_role(id="r17", name="审核人员", readonly=True)
    m.add_role(id="r18", name="公众客户")
    m.add_role(id="r19", name="财务人员")
    # 回写（来源 Step 3：E-LAB事件推导发现新执行者，注释标来源Step）
    m.add_role(id="r20", name="机构")
    m.add_role(id="r21", name="管理用户")
    m.add_permission(role="项目管理员", operations=["查询项目", "文件整理", "消息发送", "机构代码导入", "批量处理"])
    m.add_permission(role="能力验证参加者", operations=["查询报名项目", "下载预通知文件", "上传缴费证明"])
    m.add_permission(role="策划人员", operations=["编制文件"])
    m.add_permission(role="财务管理人员", operations=["查询缴费信息", "导出缴费信息", "修改备注"])
    m.add_permission(role="财务人员", operations=["查询付款信息", "收入统计"])
    m.add_permission(role="系统管理人员", operations=["查询发送记录", "查看消息详情"])
    m.add_permission(role="超级管理员", operations=["用户角色管理", "机构管理", "内容管理", "通知管理"])
    m.add_permission(role="管理用户", operations=["查询实验室"])
    # ===== Step 1.3/1.4 实体与状态维度 =====
    m.add_entity(id="E-XM", name="验证项目", desc="能力验证/测量审核业务项目，承载项目状态与样品状态两个状态面（§19.3验证项目状态组）", type="core",
                 tags=["approvable", "multi-state", "collaborative"],
                 attributes=[
                     attr(name="项目编号", desc="项目唯一编号（§20.8.3.1列表字段）"),
                     attr(name="项目名称", desc="项目名称"),
                     attr(name="项目类型", desc="能力验证/测量审核（§20.8.3.1下拉选项）", is_config=True),
                     attr(name="产品类型", desc="项目所属产品类型（§20.8.3.1）"),
                     attr(name="所属年度", desc="项目年度"),
                     attr(name="子领域", desc="项目子领域"),
                     attr(name="依据标准", desc="项目依据标准信息"),
                     attr(name="项目费用", desc="项目费用金额"),
                     attr(name="监督员", desc="项目新增表单新增监督员字段，下拉框可以为空，导出项目通知书时填充（§20.5.1.5）"),
                     attr(name="技术主管", desc="项目人员信息字段，备选人唯一时默认填充（§20.5.1.6）"),
                     attr(name="实验室负责人", desc="项目人员信息字段，备选人唯一时默认填充（§20.5.1.6）"),
                     attr(name="授权签字人", desc="项目人员信息字段，备选人唯一时默认填充（§20.5.1.6）"),
                 ],
                 state_dimensions=[
                     {"dimension_name": "项目状态", "states": ["待开始", "报名中", "进行中", "报告审核中", "已结束"],
                      "initial": "待开始", "terminal": ["已结束"], "inferred": [],
                      "note": {"comment": "枚举§19.3验证项目状态行，states顺序=原文枚举顺序；进行中/报告审核中/已结束的出生动作见台账e05-e10注释（inferred推导）；两分支创建转换落点次序互逆为平行流程型（J13），后续推进转换均声明branch_values"}},
                     {"dimension_name": "样品状态", "states": ["待核查", "已核查", "待发样", "已发样", "已还样", "无需还样"],
                      "initial": "待核查", "terminal": ["已还样", "无需还样"],
                      "inferred": ["待发样", "已发样", "已还样", "无需还样"],
                      "note": {"comment": "枚举§19.3仅'待核查，已核查'；待发样/已发样/已还样/无需还样为§19.1/§19.2流程表样品状态列台账推导值（inferred，成对标注：note即依据）"}},
                 ],
                 operations=[
                     op(name="新建项目", category="crud", expected_results=["项目新增表单提交，项目信息保存（含监督员字段）"], source_ref="20.5.1.5项目新增表单增加监督员", note=N(role=["项目管理员"], comment="新建时选择评价人员，第一个被选择的评价人员默认为评价组长（§20.7.1）")),
                     op(name="设计方案编制", category="crud", expected_results=["项目状态变为待开始"], source_ref="19.1方案设计阶段；19.2方案设计阶段", note=N(role=["策划人员"], comment="能力验证分支为项目状态出生动作，测量审核分支为报名中→待开始推进")),
                     op(name="能力验证计划发布", category="crud", expected_results=["项目状态变为报名中，发布能力验证计划通知或邀请函"], source_ref="19.1实施阶段", note=N(role=["项目管理员"], comment="文件附件：能力验证计划通知或邀请函")),
                     op(name="任务通知书编制", category="file", expected_results=["任务通知书生成"], source_ref="19.1项目准备阶段；19.2项目准备阶段", note=N(role=["策划人员"], comment="category①file：产出任务通知书文件；无状态落点按落点判定③入operations")),
                     op(name="作业指导书编制", category="file", expected_results=["作业指导书生成"], source_ref="19.2实施阶段", note=N(role=["策划人员"], comment="category①file：产制作业指导书文件；预通知审核状态变化由E-BMJL.预通知状态承载")),
                     op(name="能力验证预通知", category="crud", expected_results=["项目状态变为进行中", "报名记录状态变为结果待提交", "预通知状态变为已发送/待确认"], source_ref="19.1实施阶段；19.2实施阶段", note=N(role=["项目管理员"], comment="文件附件：预通知、用户信息表")),
                     op(name="样品核查", category="crud", expected_results=["样品状态变为已核查、待发样"], source_ref="19.1实施阶段；19.2实施阶段", note=N(role=["样品制备人员"], comment="产出核查记录表；顿号快照逐值登记（e13/e14）")),
                     op(name="样品领用登记", category="crud", expected_results=["样品状态初始为待核查", "预通知状态变为待审核"], source_ref="19.2实施阶段", note=N(role=["样品管理员"], comment="测量审核分支样品出生动作（出入库登记）")),
                     op(name="样品发放,作业指导书发送", category="crud", expected_results=["样品状态变为已发样", "报名记录样品状态变为待收样"], source_ref="19.1实施阶段；19.2实施阶段", note=N(role=["项目管理员"], comment="文件附件：快递单号或者软件访问路径")),
                     op(name="编制结果报告", category="file", expected_results=["报告、结果通知生成", "项目状态变为报告审核中", "报名记录状态变为报告/证书审核中"], source_ref="19.1报告编制和结果通知", note=N(role=["策划人员"], comment="category①file：产出报告、结果通知文件")),
                     op(name="编制结果通知单", category="file", expected_results=["结果通知单生成", "报名记录状态变为报告/证书审核中"], source_ref="19.2报告编制和结果通知", note=N(role=["策划人员"], comment="category①file：产出结果通知单文件")),
                     op(name="技术主管审核报告", category="crud", expected_results=["报告、结果通知审核完成"], source_ref="19.1报告编制和结果通知；19.2报告编制和结果通知", note=N(role=["技术主管"], comment="无独立状态落点，审批链经t34 event_ref承载；§20.9.1.3任务提醒由BR承载")),
                     op(name="授权签字人批准", category="crud", expected_results=["报告、结果通知批准"], source_ref="19.1报告编制和结果通知", note=N(role=["授权签字人"], comment="批准使用认可标识（§8）；无独立状态落点")),
                     op(name="编制证书", category="crud", expected_results=["证书生成"], source_ref="19.1报告编制和结果通知", note=N(role=["项目管理员"], comment="项目管理员编制证书项目，技术主管审核，实验室负责人批准")),
                     op(name="实验室负责人批准证书", category="crud", expected_results=["证书批准"], source_ref="19.1报告编制和结果通知", note=N(role=["实验室负责人"], comment="签发能力验证合格证书（§6）")),
                     op(name="项目验收总结", category="crud", expected_results=["记录归档，项目状态变为已结束"], source_ref="19.1项目验收总结", note=N(role=["策划人员"], comment="项目验收总结：策划人员进行项目总结，记录归档")),
                     op(name="记录归档", category="crud", expected_results=["文件收集，记录归档，项目状态变为已结束"], source_ref="19.2归档阶段", note=N(inferred=True, role=["策划人员"], comment="inferred：执行者原文未单列，对称§19.1项目验收总结推断")),
                     op(name="文件整理", category="file", expected_results=["归档任务已开启，请稍后查看", "整理完成后操作列显示查看归档按钮，可查看并补充归档信息"], source_ref="20.5.1.1文件整理；20.6.1.1文件整理", note=N(role=["项目管理员"], comment="category①file：归档清单分类整理/数字化存储；'归档任务已开启'为功能文案单句不立状态面；门禁见b12")),
                     op(name="机构代码导入", category="file", expected_results=["报名机构的三方代码导入成功"], source_ref="20.5.1.2机构代码导入", note=N(inferred=True, role=["项目管理员"], comment="category①file：数据文件导入；expected_results原文未述，inferred补")),
                     op(name="批量处理", category="ui", expected_results=["跳转到报名信息批量处理页面，集中上传结果通知单与证书并批量提交审核"], source_ref="20.5.1.3项目批量操作", note=N(role=["项目管理员"], comment="category③ui：页面跳转入口；上传结果通知单/上传证书按钮按处理内容与上传状态显隐")),
                     op(name="消息发送", category="session", expected_results=["消息按选择的方式进行发送"], source_ref="20.5.1.4优化消息发送功能；20.6.1.2优化消息发送功能", note=N(role=["项目管理员"], comment="category②session：交互式发送；接收人规则见b06；发送记录落E-XXJL")),
                     op(name="另存常用", category="config", expected_results=["常用项数据保存，常用下拉列表可选用"], source_ref="20.5.1.7；20.6.1.5；20.7.1.1", note=N(role=["项目管理员", "评价组长"], comment="category④config：常用子领域测试项组合配置")),
                     op(name="查询项目", category="query", expected_results=["项目列表分页展示"], source_ref="20.5.1项目管理", note=N(role=["项目管理员"], comment="列表查询")),
                     op(name="导出项目通知书", category="file", expected_results=["导出项目通知书，监督员字段填充到对应位置"], source_ref="20.5.1.5项目新增表单增加监督员", note=N(role=["项目管理员"], comment="category①file")),
                 ])
    m.add_entity(id="E-BMJL", name="报名记录", desc="参加者报名形成的业务记录，承载报名记录状态、预通知状态、报名记录样品状态、费用状态、发票状态五个状态面（§19.3报名记录状态组）", type="core",
                 tags=["approvable", "multi-state", "collaborative", "expirable"],
                 attributes=[
                     attr(name="报名编号", desc="报名记录编号（§20.8.3.2）"),
                     attr(name="机构代码", desc="报名机构三方代码（§20.5.1.2代码导入）"),
                     attr(name="实验室名称", desc="报名实验室（§20.8.3.2列表字段）"),
                     attr(name="财务备注", desc="项目列表财务备注字段，管理人员可修改（§20.10.2.1）"),
                     attr(name="评价得分", desc="评价得分（§20.8.4项目查询列）"),
                     attr(name="评价结果", desc="评价结果（§20.8.4项目查询列）"),
                     attr(name="证书编号", desc="证书编号（§20.8.4项目查询列，证书到期提醒b01作用对象）"),
                 ],
                 state_dimensions=[
                     {"dimension_name": "报名记录状态", "states": ["报名待审核", "报名退回", "报名成功", "结果待提交", "结果已提交", "结果退回修改", "报告/证书审核中", "报告/证书已发布", "已撤销"],
                      "initial": "报名待审核", "terminal": ["报告/证书已发布", "已撤销"], "inferred": [],
                      "note": {"comment": "枚举§19.3报名记录状态行，states顺序=原文枚举顺序；报名退回无出边：回查§19.1/§19.2流程表、§20.5.3.2操作节点通知，无重新报名状态语句，穷尽后按孤岛保留（框架降级警告）"}},
                     {"dimension_name": "预通知状态", "states": ["未发送", "待确认", "待审核", "退回", "已审核", "已批准", "已发送", "已确认"],
                      "initial": "未发送", "terminal": ["已确认"], "inferred": ["已发送", "已确认"],
                      "note": {"comment": "§19.3枚举行'通知状态'并入本维度承载（状态面唯一承载裁决），流程表列名'预通知状态'；已发送/已确认为流程表台账推导值；已批准为孤岛——回查§19.3枚举与§6实验室负责人'批准能力验证计划邀请函或通知'职责，无流程表落点语句，不立事件；已确认出生动作经§19.4步骤回推（e44/e45）"}},
                     {"dimension_name": "报名记录样品状态", "states": ["待发样", "待收样", "已收样", "已确认"],
                      "initial": "待发样", "terminal": [], "inferred": [],
                      "note": {"comment": "枚举§19.3报名记录样品状态行；已确认为孤岛——回查§19.3/§19.4，接收样品语句止于已收样，无样品确认语句，不立事件；已收样无出边，回查穷尽后保留"}},
                     {"dimension_name": "费用状态", "states": ["待缴费", "已缴费"],
                      "initial": "待缴费", "terminal": ["已缴费"], "inferred": [],
                      "note": {"comment": "枚举§19.3费用状态行；多次付款（§20.5.2.1）不重复迁移本面；退款更新金额属性不改本面（§20.10.2.3）"}},
                     {"dimension_name": "发票状态", "states": ["待开票", "已开票"],
                      "initial": "待开票", "terminal": ["已开票"], "inferred": [],
                      "note": {"comment": "枚举§19.3发票状态行；发票分批上传（§20.10.2.2）为UI入口，同一落点"}},
                 ],
                 operations=[
                     op(name="报名", category="crud", expected_results=["报名记录创建，报名记录状态初始为报名待审核", "预通知状态初始为未发送", "费用状态初始为待缴费", "发票状态初始为待开票", "报名记录样品状态初始为待发样"], source_ref="19.1实施阶段", note=N(role=["能力验证参加者"], comment="文件附件：报名表；跨主体门禁E-XM.报名中/E-LAB.启用（§20.3.1）")),
                     op(name="受理用户测量审核报名", category="crud", expected_results=["报名记录创建，报名记录状态初始为报名待审核", "预通知状态初始为未发送", "费用状态初始为待缴费", "发票状态初始为待开票", "报名记录样品状态初始为待发样", "项目状态初始为报名中"], source_ref="19.2项目准备阶段", note=N(role=["项目管理员"], comment="同动作共创建：项目状态/报名记录/缴费通知单同批建立")),
                     op(name="报名审核", category="crud", expected_results=["报名成功或报名退回", "缴费通知单已发送"], source_ref="19.1实施阶段；20.5.3.2操作节点增加用户短信通知", note=N(role=["项目管理员"], comment="分支值=报名审核结果（通过/退回修改）")),
                     op(name="撤销报名", category="crud", expected_results=["报名记录状态变为已撤销"], source_ref="19.1实施阶段", note=N(inferred=True, role=["能力验证参加者"], comment="inferred：'报名待审核/已撤销'斜杠回推撤销动作，原文未单列动作名")),
                     op(name="编制缴纳测量审核费用通知", category="file", expected_results=["缴费通知书生成"], source_ref="19.2项目准备阶段", note=N(role=["项目管理员"], comment="category①file；无状态落点")),
                     op(name="缴费", category="crud", expected_results=["费用状态变为已缴费"], source_ref="19.1实施阶段；19.2实施阶段", note=N(role=["能力验证参加者"], comment="参加者根据要求进行缴费以确认参与（§19.4）")),
                     op(name="上传付款单", category="file", expected_results=["付款录入表单提交，多次付款记录保存（不对付款金额进行校验限制）"], source_ref="20.5.2.1；20.6.2.1", note=N(role=["能力验证参加者"], comment="category①file；表单字段：支付方式/支付账户名称/汇款金额/付款底单/付款项目/备注")),
                     op(name="发票开具", category="crud", expected_results=["发票状态变为已开票"], source_ref="19.1实施阶段；20.10.2.2修改发票上传功能", note=N(role=["财务管理人员"], comment="UI入口为发票上传（§20.10.2.2支持多次分批上传），同一落点；开票时间取最后一次开票时间")),
                     op(name="参加者测试与结果提交", category="crud", expected_results=["报名记录状态变为结果已提交", "样品状态变为已还样、待核查/无需还样"], source_ref="19.1实施阶段", note=N(role=["能力验证参加者"], comment="文件附件：测试结果，报名表盖章版")),
                     op(name="参加者测试与结果提交，返样", category="crud", expected_results=["报名记录状态变为结果已提交", "样品返样待核查"], source_ref="19.2实施阶段", note=N(role=["能力验证参加者"], comment="测量审核动作逐字含'，返样'，与能力验证拆行")),
                     op(name="结果报告回收", category="crud", expected_results=["结果已提交或结果退回修改", "样品状态变为已核查（测量审核）"], source_ref="19.1报告编制和结果通知；19.2报告编制和结果通知", note=N(role=["项目管理员"], comment="接收参加者提交的结果报告（§10物品管理）")),
                     op(name="提交结果报告", category="crud", expected_results=["结果报告重新提交，报名记录状态变为结果已提交"], source_ref="19.4能力验证参加者工作流程分析", note=N(inferred=True, role=["能力验证参加者"], comment="inferred：结果退回修改出边回推重新提交动作")),
                     op(name="发放结果报告和证书", category="crud", expected_results=["报名记录状态变为报告/证书已发布"], source_ref="19.1报告编制和结果通知；19.2报告编制和结果通知", note=N(role=["项目管理员"], comment="审批链前置经event_ref承载")),
                     op(name="审核预通知", category="crud", expected_results=["预通知审核退回或审核通过"], source_ref="19.2实施阶段", note=N(inferred=True, role=["技术主管"], comment="inferred：'待审核/退回/已审核'或语义回推，§7技术主管审核能力验证计划邀请函或通知")),
                     op(name="接收能力验证计划并确认", category="ui", expected_results=["预通知状态变为已确认"], source_ref="19.4能力验证参加者工作流程分析", note=N(role=["能力验证参加者"], comment="category③ui：确认交互")),
                     op(name="接收样品", category="crud", expected_results=["报名记录样品状态变为已收样"], source_ref="19.4能力验证参加者工作流程分析", note=N(role=["能力验证参加者"], comment="逐字：接收样品：参加者接收样品")),
                     op(name="下载预通知文件", category="file", expected_results=["预通知文件下载"], source_ref="20.5.2.2；20.5.3.1；20.6.2.2；20.6.3.1", note=N(role=["能力验证参加者"], comment="category①file；文件下载Tab下预通知文件下载")),
                     op(name="修改财务备注", category="crud", expected_results=["财务备注保存"], source_ref="20.10.2.1项目列表增加财务备注字段", note=N(role=["财务管理人员"], comment="不改状态crud")),
                 ])
    m.add_entity(id="E-JFTZ", name="缴费通知单", desc="报名时同批创建的缴费通知单据，承载发送状态（§19.1/§19.2流程表缴费通知单列）", type="core",
                 tags=[],
                 attributes=[],
                 state_dimensions=[
                     {"dimension_name": "缴费通知单状态", "states": ["未发送", "已发送"],
                      "initial": "未发送", "terminal": ["已发送"],
                      "inferred": ["未发送", "已发送"],
                      "note": {"comment": "§19.3无此枚举行，流程表'缴费通知单'列台账推导值（inferred，成对标注：note即依据）"}},
                 ],
                 operations=[])
    m.add_entity(id="E-PJ", name="评价", desc="项目评价任务，新建项目选择评价人员时建立，承载评价状态（§20.7项目评价）", type="core",
                 tags=["approvable", "collaborative"],
                 attributes=[
                     attr(name="评价方式", desc="分值和权重两种评价方式（§20.7.1）", is_config=True),
                     attr(name="及格分", desc="评价确认页面录入，跟随其他结果一起记录到系统（§20.7.1.3）"),
                 ],
                 state_dimensions=[
                     {"dimension_name": "评价状态", "states": ["待评价", "评价中", "已确认"],
                      "initial": "待评价", "terminal": ["已确认"],
                      "inferred": ["待评价", "评价中", "已确认"],
                      "note": {"comment": "语义命名成对标注——待评价（依据：评价任务建立后未开始评价）；评价中（依据：§20.7.1.2评价人员进行评价）；已确认（依据：§20.7.1.3确认后'项目评价状态关闭'）；状态面准入依据≥2处状态变化语句（§20.7.1.2/§20.7.1.3确认与退回修改开启下一轮）"}},
                 ],
                 operations=[
                     op(name="评价", category="crud", expected_results=["评价人员输入或调整评价分数并提交，评价状态变为评价中"], source_ref="20.7.1.2协同评价", note=N(role=["评价人员"], comment="评价人员只能对自己的评价结果进行修改（b11）")),
                     op(name="结果确认", category="crud", expected_results=["确认后将当前结果正式提交为项目的最终评价结果，项目评价状态关闭"], source_ref="20.7.1.3评价确认", note=N(role=["评价组长"], comment="新建项目时第一个被选择的评价人员默认做为评价组长")),
                     op(name="退回修改", category="crud", expected_results=["当前评价结果保存为历史结果，并开启下一轮评价"], source_ref="20.7.1.3评价确认", note=N(role=["评价组长"], comment="自环：状态停留评价中")),
                     op(name="完善测试项目及评价细则", category="crud", expected_results=["完善后的测试项目数据保存"], source_ref="20.7.1.1测试项目、评价细则完善", note=N(role=["评价组长"], comment="评价前完善，t60的event_ref前置来源")),
                     op(name="调整细则", category="ui", expected_results=["打开评价细节完善页面，配置完成后回到本页面将会刷新本页面数据"], source_ref="20.7.1.3评价确认", note=N(role=["评价组长"], comment="category③ui")),
                     op(name="保存历史", category="file", expected_results=["将当前评价结果保存为历史结果"], source_ref="20.7.1.3评价确认", note=N(role=["评价组长"], comment="category①file")),
                     op(name="导出评价结果", category="file", expected_results=["下载评价结果"], source_ref="20.7.1.4评价结果导出", note=N(role=["评价人员"], comment="category①file")),
                     op(name="对评价进行统计", category="file", expected_results=["生成评价统计表"], source_ref="19.1报告编制和结果通知", note=N(inferred=True, role=["统计人员", "评价人员"], comment="category①file；inferred：expected_results原文未述；与统计人员合作（§13）")),
                 ])
    m.add_entity(id="E-LAB", name="实验室", desc="参加机构实验室信息，新增状态字段需经管理用户审核通过后方可用于项目报名（§20.3.1/§20.4.1）", type="core",
                 tags=["approvable"],
                 attributes=[
                     attr(name="实验室名称", desc="实验室名称"),
                     attr(name="统一社会信用代码", desc="统一社会信用代码"),
                     attr(name="法人名称", desc="法人名称"),
                     attr(name="企业类型", desc="企业类型"),
                     attr(name="企业规模", desc="企业规模"),
                     attr(name="已获CNAS认可", desc="已获CNAS认可（§20.4.1.3修改表单）"),
                     attr(name="CNAS证书号", desc="CNAS证书号"),
                     attr(name="已获CMA认可", desc="已获CMA认可"),
                     attr(name="CMA证书编号", desc="CMA证书编号"),
                     attr(name="邮箱", desc="邮箱"),
                     attr(name="座机号码", desc="座机号码"),
                     attr(name="行政区域", desc="行政区域"),
                     attr(name="详细地址", desc="详细地址"),
                     attr(name="联系人", desc="联系人"),
                     attr(name="联系电话", desc="联系电话"),
                     attr(name="默认实验室", desc="默认实验室标识"),
                     attr(name="证明文件", desc="营业执照或其他证书材料，提示文字：请上传营业执照或其他证书材料"),
                 ],
                 state_dimensions=[
                     {"dimension_name": "实验室状态", "states": ["待审核", "启用", "停用", "退回修改"],
                      "initial": "待审核", "terminal": [], "inferred": [],
                      "note": {"comment": "枚举§20.3.1'状态包括：待审核、启用、停用、退回修改'", "ambiguity": "§20.4.1.1状态查询选项同位置作'已退回'，与字段定义'退回修改'两口径并列"}},
                 ],
                 operations=[
                     op(name="新增实验室信息", category="crud", expected_results=["实验室信息创建，实验室状态初始为待审核"], source_ref="20.3.1实验室信息", note=N(role=["机构"], comment="机构提交后需经管理用户审核（b10）")),
                     op(name="修改实验室信息", category="crud", expected_results=["修改提交后重新进入审核，实验室状态变为待审核"], source_ref="20.4.1.3实验室修改", note=N(role=["机构"], comment="审核对象含机构提交的新增或修改的实验室信息（§20.4.1.2）")),
                     op(name="实验室审核", category="crud", expected_results=["实验室状态变更为启用", "实验室状态变更为退回修改", "审核通过时为当前数据生成该数据的快照记录"], source_ref="20.4.1.2实验室审核", note=N(role=["管理用户"], comment="分支值=实验室审核结果（通过/退回修改）；退回修改必须填写审核意见")),
                     op(name="停用实验室", category="crud", expected_results=["实验室状态变为停用"], source_ref="20.4.1.1实验室列表与查询", note=N(role=["管理用户"], comment="停用按钮对启用状态记录显示")),
                     op(name="启用实验室", category="crud", expected_results=["实验室状态变为启用"], source_ref="20.4.1.1实验室列表与查询", note=N(role=["管理用户"], comment="启用按钮对停用状态记录显示")),
                     op(name="查询实验室", category="query", expected_results=["实验室列表分页展示"], source_ref="20.4.1.1实验室列表与查询", note=N(role=["管理用户"], comment="支持实验室编号/名称模糊查询与状态精确匹配")),
                 ])
    m.add_entity(id="E-BZ", name="标准库", desc="完整的、可被引用的标准集合基础数据（§20.4.2标准库管理核心概念）", type="managed",
                 tags=[],
                 attributes=[
                     attr(name="标准库编号", desc="文本输入框，必填（§20.4.2.2）"),
                     attr(name="标准库名称", desc="文本输入框，必填"),
                     attr(name="描述", desc="文本输入框，选填"),
                     attr(name="创建时间", desc="列表展示字段（§20.4.2.1）"),
                 ],
                 state_dimensions=[
                     {"dimension_name": "标准库状态", "states": ["启用", "停用"],
                      "initial": "启用", "terminal": [], "inferred": [],
                      "note": {"comment": "枚举§20.4.2.1状态（启用/停用）；initial取启用（停用的标准库在项目创建等环节不可被选择，§20.4.2.5）", "ambiguity": "新增表单状态单选允许创建即停用（§20.4.2.2），与initial=启用口径并列"}},
                 ],
                 operations=[
                     op(name="新增标准库", category="crud", expected_results=["点击提交表单，标准库创建"], source_ref="20.4.2.2新增标准库", note=N(role=["超级管理员"], comment="表单：标准库编号/名称/状态/描述")),
                     op(name="修改标准库", category="crud", expected_results=["标准库信息修改保存"], source_ref="20.4.2.3修改标准库", note=N(role=["超级管理员"], comment="编辑表单对话框")),
                     op(name="删除标准库", category="crud", expected_results=["二次确认后删除"], source_ref="20.4.2.4删除标准库", note=N(role=["超级管理员"], comment="二次确认框：确认删除标准库『XXX』？")),
                     op(name="停用标准库", category="crud", expected_results=["确认后状态立即改变，列表刷新"], source_ref="20.4.2.5停用/启用标准库", note=N(role=["超级管理员"], comment="对启用状态的标准库显示停用按钮")),
                     op(name="启用标准库", category="crud", expected_results=["确认后状态立即改变，列表刷新"], source_ref="20.4.2.5停用/启用标准库", note=N(role=["超级管理员"], comment="对停用状态的标准库显示启用按钮")),
                     op(name="管理测试项", category="ui", expected_results=["进入该标准库的专属测试项管理界面"], source_ref="20.4.2.6进入测试项管理界面", note=N(role=["超级管理员"], comment="category③ui：页面跳转或新标签页")),
                 ])
    m.add_entity(id="E-CS", name="测试项", desc="标准库下属测试项/参数，支持子项嵌套；子领域测试项由表单方式变更为选择方式，选择数据来源于标准库（§20.4.2/§20.4.3）", type="managed",
                 tags=[],
                 attributes=[
                     attr(name="标号", desc="文本输入框，必填"),
                     attr(name="名称", desc="文本输入框，必填"),
                 ],
                 state_dimensions=[],
                 operations=[
                     op(name="新增测试项", category="crud", expected_results=["表单提交，测试项保存"], source_ref="20.4.2.8新增测试项；20.4.3.3新增测试项", note=N(role=["超级管理员"], comment="标准库测试项手工新增；子领域测试项经标准库树形选择（变更后数据树做数据更新）")),
                     op(name="修改测试项", category="crud", expected_results=["系统校验后保存，刷新列表中的数据信息"], source_ref="20.4.2.9修改测试项", note=N(role=["超级管理员"], comment="逐字expected_results")),
                     op(name="删除测试项", category="crud", expected_results=["点击确定按钮进行删除操作，含有子项的记录不允许删除"], source_ref="20.4.2.10删除测试项；20.4.3.4删除测试项", note=N(role=["超级管理员"], comment="删除前置校验见b04/b05")),
                 ])
    m.add_entity(id="E-JFJL", name="缴费记录", desc="缴费/付款记录，支持多次付款与退款，退款后更新项目费用为实际付款金额（§20.10.1/§20.10.2.3/§20.5.2.1）", type="managed",
                 tags=[],
                 attributes=[
                     attr(name="支付方式", desc="下拉选择框，必填（§20.5.2.1付款录入表单）"),
                     attr(name="支付账户名称", desc="文本输入框，必填"),
                     attr(name="汇款金额", desc="文本输入框，必填，默认为项目费用金额"),
                     attr(name="付款底单", desc="文件选择框，必填"),
                     attr(name="缴费时间", desc="缴费信息列表字段（§20.10.1）"),
                     attr(name="到款日期", desc="缴费信息列表字段"),
                     attr(name="开票类型", desc="电子专票/电子普票（§20.10.1发票类型筛选）"),
                     attr(name="退款金额", desc="多次退款金额做累加处理，使用红色字体且大于0时显示（§20.10.2.3）"),
                     attr(name="实际付款", desc="付款金额-退款金额=实际付款"),
                     attr(name="管理备注", desc="用于记录退款原因等内容"),
                 ],
                 state_dimensions=[],
                 operations=[
                     op(name="缴费单退款", category="crud", expected_results=["退款金额累加记录，项目费用更新为实际付款金额"], source_ref="20.10.2.3缴费单退款", note=N(role=["财务管理人员"], comment="退款金额不能为大于当前缴费金额（b07）；退款更新金额属性不改费用状态面，豁免op-转换关联")),
                     op(name="查询缴费信息", category="query", expected_results=["缴费信息列表分页展示"], source_ref="20.10.1缴费信息查询与管理", note=N(role=["财务管理人员"], comment="支持时间维度/业务维度/发票类型维度筛选")),
                     op(name="导出缴费信息", category="file", expected_results=["导出符合筛选条件的所有数据"], source_ref="20.10.1缴费信息查询与管理", note=N(role=["财务管理人员"], comment="category①file")),
                 ])
    m.add_entity(id="E-TASK", name="审核任务", desc="流程审批任务，用户通过表单或审核一个已存在的任务时生成新的审核任务（§20.9.1流程审批）", type="managed",
                 tags=[],
                 attributes=[
                     attr(name="任务类型", desc="审核类型名称，如结果通知单审核（§20.9.1.3）"),
                     attr(name="创建时间", desc="审批流程列表查询参数（§20.9.1.5）"),
                     attr(name="审核结果", desc="同意/退回（§20.9.1.4批量审核表单）"),
                     attr(name="审核意见", desc="文本输入框，选填"),
                     attr(name="流程处理人", desc="审批顺序为提交申请时签字人的选择顺序（§20.9.1.1）"),
                 ],
                 state_dimensions=[],
                 operations=[
                     op(name="批量审核", category="crud", expected_results=["勾选任务批量提交审核结果（同意/退回）"], source_ref="20.9.1.4任务批量处理", note=N(inferred=True, role=["技术主管", "授权签字人", "实验室负责人"], comment="inferred：审批流程列表用户原文未点名角色，按§19.1报告证书审批链推断；审核结果作用于审批链文档件，本实体无状态面，豁免op-转换关联")),
                     op(name="导出审批流程列表", category="file", expected_results=["导出满足当前查询条件的数据"], source_ref="20.9.1.5审批流程列表导出", note=N(inferred=True, role=["技术主管", "授权签字人", "实验室负责人"], comment="category①file；inferred：角色推断同上")),
                 ])
    m.add_entity(id="E-XXJL", name="信息发送记录", desc="系统信息发送历史记录，内容包含发送方式、接收人、发送时间、发送人、发送结果（§20.4.4信息发送记录）", type="managed",
                 tags=[],
                 attributes=[
                     attr(name="接收号码", desc="文本输入框，模糊匹配（§20.4.4.1查询区）"),
                     attr(name="发送方式", desc="短信/邮件/站内信（下拉选项）"),
                     attr(name="发送时间", desc="时间范围选择框，精确匹配"),
                     attr(name="消息标题", desc="消息标题"),
                     attr(name="消息内容", desc="消息内容"),
                     attr(name="发送结果", desc="发送结果（§20.4.4记录内容）"),
                     attr(name="发送人", desc="发送人（§20.4.4记录内容）"),
                     attr(name="接收人", desc="接收人（§20.4.4记录内容）"),
                 ],
                 state_dimensions=[],
                 operations=[
                     op(name="查询发送记录", category="query", expected_results=["发送记录列表分页展示"], source_ref="20.4.4.1信息发送记录", note=N(role=["系统管理人员", "项目管理员"], comment="只有系统管理员和项目管理员可以查看（b16）；'系统管理员'按§17口径归一为系统管理人员")),
                     op(name="查看消息详情", category="query", expected_results=["查看消息详细内容"], source_ref="20.4.4.1信息发送记录", note=N(role=["系统管理人员", "项目管理员"], comment="操作列消息详情按钮")),
                 ])
    # ===== Step 1.5 结构关系（四元判定首条命中，注 a/b/c/d）=====
    m.add_structural(frm="E-XM", to="E-BMJL", relation_type="composition", cardinality="1:N", ownership_dimension="business_ownership",
                     desc="验证项目为报名记录的业务归属容器，项目进入报名中后开启报名记录创建（§19.1流程表报名行；§19.3报名记录状态组隶属验证项目）", confidence="high",
                     note={"comment": "四元判(c)：E-BMJL有独立创建流程（报名）且为core流程实体（type=core，有dependent E-JFTZ同动作共创建）；management_dimension复核：业务归属维度=报名记录状态，容器状态面=E-XM.项目状态（报名中开启创建）"})
    m.add_structural(frm="E-BMJL", to="E-JFTZ", relation_type="composition", cardinality="1:1", ownership_dimension="business_ownership",
                     desc="每条报名记录同动作共创建一条缴费通知单（§19.1/§19.2流程表报名行缴费通知单=未发送）", confidence="high",
                     note={"comment": "四元判(b)：E-JFTZ无独立创建，报名/受理报名创建E-BMJL时自动入initial，每条报名记录必有缴费通知单；判(b)且1:1已复核'每条A必有B'（同动作共创建成立）；management_dimension复核：缴费通知单状态，创建行编码义务见t56/t57五查①豁免注"})
    m.add_structural(frm="E-XM", to="E-PJ", relation_type="composition", cardinality="1:1", ownership_dimension="business_ownership",
                     desc="新建项目时选择评价人员即建立项目评价，评价组长对最终结果进行确认（§20.7.1）", confidence="medium",
                     note={"comment": "四元判(b)：评价随新建项目自动建立，每条项目必有评价；confidence=medium（自动建立由§20.7.1评价人员选择条款推导，inferred）；management_dimension复核：评价状态"})
    m.add_structural(frm="E-LAB", to="E-BMJL", relation_type="reference", cardinality="1:N", ownership_dimension="configuration_source",
                     desc="报名记录归属实验室，实验室信息经审核启用后方可用于项目报名（§20.3.1；§20.8.3.2报名信息统计列实验室名称/统一社会信用代码）", confidence="high",
                     note={"comment": "四元判(d)：E-BMJL有独立创建流程且实验室非其配置/模板来源，为归属引用；management_dimension复核：实验室状态（启用为报名门禁，镜像XC由框架自t22前置补）"})
    m.add_structural(frm="E-BZ", to="E-CS", relation_type="reference", cardinality="1:N", ownership_dimension="configuration_source",
                     desc="标准库为测试项的挂接来源，子领域测试项选择数据来源于标准库（§20.4.2.6管理测试项；§20.4.3）", confidence="high",
                     note={"comment": "四元判(d)：E-CS有独立创建流程（新增测试项）且非core不满足(c)；语义为包含关系，机械判定按四元首条命中(d)；management_dimension复核：标准库状态（停用不可被选择，b09）"})
    m.add_structural(frm="E-BMJL", to="E-JFJL", relation_type="reference", cardinality="1:N", ownership_dimension="configuration_source",
                     desc="缴费记录按报名编号归属报名记录，关联项目=报名编号（§20.10.2.3；§20.5.2.1付款项目字段内容为当前报名编号）", confidence="medium",
                     note={"comment": "四元判(d)：E-JFJL有独立创建流程（上传付款单）且可能永不创建（未缴费无记录），inferred；management_dimension复核：无状态面，金额属性维度"})
    m.add_structural(frm="E-BMJL", to="E-TASK", relation_type="reference", cardinality="1:N", ownership_dimension="configuration_source",
                     desc="审核任务由表单或审核动作生成，指向报名记录的报告/结果通知单/证书审批件（§20.9.1.1/§20.9.1.3）", confidence="medium",
                     note={"comment": "四元判(d)：E-TASK由流程事件生成且可能永不创建，inferred；management_dimension复核：无状态面（任务审批状态未枚举，状态面准入不立）"})
    # ===== Step 2 分支（三型注①②③于evidence）=====
    m.add_branch_dimension(dimension="项目类型", entity="E-XM", values=["能力验证", "测量审核"],
                           impact_scope="E-XM.项目状态与E-XM.样品状态生命周期、报名/实施/报告通知全链：两分支创建转换落点次序互逆（能力验证先方案设计后报名，测量审核先受理报名后方案设计），各分支推进转换均声明branch_values（J13）",
                           evidence="③隐式分支：§19.1能力验证提供者流程与§19.2测量审核提供者流程平行流程表；§19.3项目状态分析两表；§20.5/§20.6功能镜像模块；§20.8.3.1项目类型下拉选项：能力验证、测量审核",
                           branches=[{"value": "能力验证", "target_transition": "设计方案编制转换"}, {"value": "测量审核", "target_transition": "受理用户测量审核报名转换"}])
    m.add_branch_dimension(dimension="报名审核结果", entity="E-BMJL", values=["通过", "退回修改"],
                           impact_scope="E-BMJL.报名记录状态路径分立：通过→报名成功（缴费/发票/预通知/结果链），退回修改→报名退回（无出边孤岛）",
                           evidence="②运行时选择型：§20.5.3.2操作节点命名通过/退回修改两情形；§19.1/§19.2流程表报名审核行'报名退回/成功'斜杠或语义",
                           branches=[{"value": "通过", "target_transition": "报名审核转换（报名待审核→报名成功）"}, {"value": "退回修改", "target_transition": "报名审核转换（报名待审核→报名退回）"}])
    m.add_branch_dimension(dimension="实验室审核结果", entity="E-LAB", values=["通过", "退回修改"],
                           impact_scope="E-LAB.实验室状态路径分立：通过→启用（方可用于项目报名），退回修改→机构修改后重新提交",
                           evidence="②运行时选择型：§20.4.1.2审核结果单选框明示通过/退回修改两选项及各自状态落点",
                           branches=[{"value": "通过", "target_transition": "实验室审核转换（待审核→启用）"}, {"value": "退回修改", "target_transition": "实验室审核转换（待审核→退回修改）"}])
    # ===== Step 3.1 转换（台账每事件一条，note.comment 引用事件 id；direction 注⓪–⑤）=====
    m.add_trans(tid="t01", entity="E-XM", dimension="项目状态", frm=None, to="待开始", action="设计方案编制", role="策划人员",
                preconditions=[], expected_results=["项目状态初始为待开始"], traits=[], direction="forward", priority="P0",
                source_ref="19.1方案设计阶段",
                note={"comment": "源自 e01；⓪frm=None创建转换；能力验证分支创建转换（与t03受理报名创建分立，落点次序互逆，平行流程型§3.1）；五查⑤：设计方案编制为项目状态面首现动作；创建五查①：E-XM为顶层实体免携父state_ref"})
    m.add_trans(tid="t02", entity="E-XM", dimension="项目状态", frm="待开始", to="报名中", action="能力验证计划发布", role="项目管理员",
                preconditions=[precond(text="项目处于待开始状态", ptype="state_ref", ref=state_ref("E-XM", "项目状态", "待开始"))],
                expected_results=["能力验证计划通知或邀请函发布，项目状态变为报名中"], traits=["branch"], direction="forward", priority="P0",
                source_ref="19.1实施阶段", branch_values=["能力验证"],
                note={"branch_dimension": "项目类型", "comment": "源自 e02；序判③；doc_identity=能力验证计划通知或邀请函（文件附件列，J12限定名落于expected_results）；平行流程型J13：能力验证分支推进转换声明branch_values"})
    m.add_trans(tid="t03", entity="E-XM", dimension="项目状态", frm=None, to="报名中", action="受理用户测量审核报名", role="项目管理员",
                preconditions=[], expected_results=["项目状态初始为报名中"], traits=[], direction="forward", priority="P0",
                source_ref="19.2项目准备阶段",
                note={"comment": "源自 e03；⓪；测量审核分支创建转换（与t01分立，落点次序互逆）；本动作同批创建报名记录与缴费通知单（同动作拆行共创建）"})
    m.add_trans(tid="t04", entity="E-XM", dimension="项目状态", frm="报名中", to="待开始", action="设计方案编制", role="策划人员",
                preconditions=[precond(text="项目处于报名中状态", ptype="state_ref", ref=state_ref("E-XM", "项目状态", "报名中"))],
                expected_results=["项目状态变为待开始"], traits=["branch"], direction="forward", priority="P0",
                source_ref="19.2方案设计阶段", branch_values=["测量审核"],
                note={"branch_dimension": "项目类型", "comment": "源自 e04；序判④，语义forward（测量审核先受理报名后方案设计立项）；测量审核分支（与t01设计方案编制创建分立，J13）"})
    m.add_trans(tid="t05", entity="E-XM", dimension="项目状态", frm="报名中", to="进行中", action="能力验证预通知", role="项目管理员",
                preconditions=[precond(text="项目处于报名中状态", ptype="state_ref", ref=state_ref("E-XM", "项目状态", "报名中"))],
                expected_results=["项目状态变为进行中"], traits=["branch"], direction="forward", priority="P0",
                source_ref="19.1实施阶段", branch_values=["能力验证"],
                note={"inferred": True, "branch_dimension": "项目类型", "comment": "源自 e05；序判③；inferred依据：流程表项目状态列自预通知行起不再标注报名中，按§19.1实施阶段与§19.3枚举'进行中'对应落点（§20.8.1.2'进行中的项目'统计指标佐证）；J13声明branch_values"})
    m.add_trans(tid="t06", entity="E-XM", dimension="项目状态", frm="待开始", to="进行中", action="样品领用登记", role="样品管理员",
                preconditions=[precond(text="项目处于待开始状态", ptype="state_ref", ref=state_ref("E-XM", "项目状态", "待开始"))],
                expected_results=["项目状态变为进行中"], traits=["branch"], direction="forward", priority="P0",
                source_ref="19.2实施阶段", branch_values=["测量审核"],
                note={"inferred": True, "branch_dimension": "项目类型", "comment": "源自 e06；序判③；inferred依据：测量审核实施阶段（样品领用登记起）落进行中，与t05同口径；J13"})
    m.add_trans(tid="t07", entity="E-XM", dimension="项目状态", frm="进行中", to="报告审核中", action="编制结果报告", role="策划人员",
                preconditions=[precond(text="项目处于进行中状态", ptype="state_ref", ref=state_ref("E-XM", "项目状态", "进行中")),
                               precond(text="报名记录处于结果已提交状态", ptype="state_ref", ref=state_ref("E-BMJL", "报名记录状态", "结果已提交"))],
                expected_results=["项目状态变为报告审核中"], traits=["branch", "audit"], direction="forward", priority="P0",
                source_ref="19.1报告编制和结果通知", branch_values=["能力验证"],
                note={"branch_dimension": "项目类型", "comment": "源自 e07；序判③；J8聚合级铁律：聚合级前置=「进行中；E-BMJL.结果已提交」（跨主体门禁落state_ref）；J13"})
    m.add_trans(tid="t08", entity="E-XM", dimension="项目状态", frm="进行中", to="报告审核中", action="编制结果通知单", role="策划人员",
                preconditions=[precond(text="项目处于进行中状态", ptype="state_ref", ref=state_ref("E-XM", "项目状态", "进行中")),
                               precond(text="报名记录处于结果已提交状态", ptype="state_ref", ref=state_ref("E-BMJL", "报名记录状态", "结果已提交"))],
                expected_results=["项目状态变为报告审核中"], traits=["branch", "audit"], direction="forward", priority="P0",
                source_ref="19.2报告编制和结果通知", branch_values=["测量审核"],
                note={"branch_dimension": "项目类型", "comment": "源自 e08；序判③；J8聚合级；J13"})
    m.add_trans(tid="t09", entity="E-XM", dimension="项目状态", frm="报告审核中", to="已结束", action="项目验收总结", role="策划人员",
                preconditions=[precond(text="项目处于报告审核中状态", ptype="state_ref", ref=state_ref("E-XM", "项目状态", "报告审核中"))],
                expected_results=["项目状态变为已结束"], traits=["branch"], direction="forward", priority="P0",
                source_ref="19.1项目验收总结", branch_values=["能力验证"],
                note={"inferred": True, "branch_dimension": "项目类型", "comment": "源自 e09；序判③；inferred依据：§19.1阶段叙述'项目验收总结：策划人员进行项目总结，记录归档。结束：流程的终点'＋§19.3枚举'已结束'＋§20.5.1.1'已结束的项目'引用；J13"})
    m.add_trans(tid="t10", entity="E-XM", dimension="项目状态", frm="报告审核中", to="已结束", action="记录归档", role="策划人员",
                preconditions=[precond(text="项目处于报告审核中状态", ptype="state_ref", ref=state_ref("E-XM", "项目状态", "报告审核中"))],
                expected_results=["项目状态变为已结束"], traits=["branch"], direction="forward", priority="P0",
                source_ref="19.2归档阶段", branch_values=["测量审核"],
                note={"inferred": True, "branch_dimension": "项目类型", "comment": "源自 e10；序判③；inferred依据：§19.2'归档阶段：文件收集，记录归档。结束：流程的终点'；执行者原文未单列，对称§19.1推断；J13"})
    m.add_trans(tid="t11", entity="E-XM", dimension="样品状态", frm=None, to="待核查", action="缴费", role="能力验证参加者",
                preconditions=[precond(text="缴费记录处于待缴费状态", ptype="state_ref", ref=state_ref("E-BMJL", "费用状态", "待缴费"))],
                expected_results=["样品状态初始为待核查"], traits=["branch"], direction="forward", priority="P0",
                source_ref="19.1实施阶段", branch_values=["能力验证"],
                note={"branch_dimension": "项目类型", "comment": "源自 e11；⓪创建转换；J8聚合级前置「初始；E-BMJL.待缴费」；样品出生值随缴费行首现（流程表直给）；两分支出生动作不同（能力验证=缴费，测量审核=样品领用登记）且落点同值，声明branch_values防相位互相污染"})
    m.add_trans(tid="t12", entity="E-XM", dimension="样品状态", frm=None, to="待核查", action="样品领用登记", role="样品管理员",
                preconditions=[precond(text="预通知处于未发送状态", ptype="state_ref", ref=state_ref("E-BMJL", "预通知状态", "未发送"))],
                expected_results=["样品状态初始为待核查"], traits=["branch"], direction="forward", priority="P0",
                source_ref="19.2实施阶段", branch_values=["测量审核"],
                note={"branch_dimension": "项目类型", "comment": "源自 e12；⓪；J8聚合级前置「初始；E-BMJL.未发送」；与t11落点同值故声明branch_values"})
    m.add_trans(tid="t13", entity="E-XM", dimension="样品状态", frm="待核查", to="已核查", action="样品核查", role="样品制备人员",
                preconditions=[precond(text="样品处于待核查状态", ptype="state_ref", ref=state_ref("E-XM", "样品状态", "待核查"))],
                expected_results=["样品核查完成，样品状态变为已核查"], traits=[], direction="forward", priority="P0",
                source_ref="19.1实施阶段",
                note={"comment": "源自 e13；序判③；'已核查、待发样'顿号快照逐值登记落点（e13/e14同动作）"})
    m.add_trans(tid="t14", entity="E-XM", dimension="样品状态", frm="待核查", to="待发样", action="样品核查", role="样品制备人员",
                preconditions=[precond(text="样品处于待核查状态", ptype="state_ref", ref=state_ref("E-XM", "样品状态", "待核查"))],
                expected_results=["样品核查通过后进入待发样"], traits=[], direction="forward", priority="P0",
                source_ref="19.1实施阶段",
                note={"comment": "源自 e14；序判③；顿号快照逐值登记落点（与e13同动作，关联由转换note互引承载）"})
    m.add_trans(tid="t15", entity="E-XM", dimension="样品状态", frm="已核查", to="已发样", action="样品发放,作业指导书发送", role="项目管理员",
                preconditions=[precond(text="样品处于已核查状态", ptype="state_ref", ref=state_ref("E-XM", "样品状态", "已核查")),
                               precond(text="报名记录样品处于待发样状态", ptype="state_ref", ref=state_ref("E-BMJL", "报名记录样品状态", "待发样"))],
                expected_results=["样品发放完成，样品状态变为已发样"], traits=[], direction="forward", priority="P0",
                source_ref="19.1实施阶段",
                note={"comment": "源自 e15；序判③；顿号快照两现值（已核查、待发样）在发放动作汇合落已发样，逐值拆行；J8聚合级前置携E-BMJL.待发样"})
    m.add_trans(tid="t16", entity="E-XM", dimension="样品状态", frm="待发样", to="已发样", action="样品发放,作业指导书发送", role="项目管理员",
                preconditions=[precond(text="样品处于待发样状态", ptype="state_ref", ref=state_ref("E-XM", "样品状态", "待发样")),
                               precond(text="报名记录样品处于待发样状态", ptype="state_ref", ref=state_ref("E-BMJL", "报名记录样品状态", "待发样"))],
                expected_results=["样品状态变为已发样"], traits=[], direction="forward", priority="P0",
                source_ref="19.1实施阶段",
                note={"comment": "源自 e16；序判③；发放链主前置；J8聚合级"})
    m.add_trans(tid="t17", entity="E-XM", dimension="样品状态", frm="已发样", to="已还样", action="参加者测试与结果提交", role="能力验证参加者",
                preconditions=[precond(text="样品处于已发样状态", ptype="state_ref", ref=state_ref("E-XM", "样品状态", "已发样")),
                               precond(text="报名记录处于结果待提交状态", ptype="state_ref", ref=state_ref("E-BMJL", "报名记录状态", "结果待提交"))],
                expected_results=["参加者归还样品，样品状态变为已还样"], traits=["branch"], direction="forward", priority="P0",
                source_ref="19.1实施阶段", branch_values=["能力验证"],
                note={"branch_dimension": "项目类型", "comment": "源自 e17；序判③；'已还样、待核查/无需还样'顿号快照＋斜杠或语义拆行（e17-e19）；仅§19.1出现→branch_values=[能力验证]；J8聚合级前置携E-BMJL.结果待提交"})
    m.add_trans(tid="t18", entity="E-XM", dimension="样品状态", frm="已发样", to="待核查", action="参加者测试与结果提交", role="能力验证参加者",
                preconditions=[precond(text="样品处于已发样状态", ptype="state_ref", ref=state_ref("E-XM", "样品状态", "已发样")),
                               precond(text="报名记录处于结果待提交状态", ptype="state_ref", ref=state_ref("E-BMJL", "报名记录状态", "结果待提交"))],
                expected_results=["归还样品待重新核查，样品状态变为待核查"], traits=["branch"], direction="backward", priority="P1",
                source_ref="19.1实施阶段", branch_values=["能力验证"],
                note={"branch_dimension": "项目类型", "comment": "源自 e18；序判④backward（返样回核查，与退回语义相容无冲突）；branch_values=[能力验证]"})
    m.add_trans(tid="t19", entity="E-XM", dimension="样品状态", frm="已发样", to="无需还样", action="参加者测试与结果提交", role="能力验证参加者",
                preconditions=[precond(text="样品处于已发样状态", ptype="state_ref", ref=state_ref("E-XM", "样品状态", "已发样")),
                               precond(text="报名记录处于结果待提交状态", ptype="state_ref", ref=state_ref("E-BMJL", "报名记录状态", "结果待提交"))],
                expected_results=["无需归还样品，样品状态变为无需还样"], traits=["branch"], direction="forward", priority="P1",
                source_ref="19.1实施阶段", branch_values=["能力验证"],
                note={"branch_dimension": "项目类型", "comment": "源自 e19；序判③；斜杠或语义拆行；branch_values=[能力验证]"})
    m.add_trans(tid="t20", entity="E-XM", dimension="样品状态", frm="已发样", to="待核查", action="参加者测试与结果提交，返样", role="能力验证参加者",
                preconditions=[precond(text="样品处于已发样状态", ptype="state_ref", ref=state_ref("E-XM", "样品状态", "已发样")),
                               precond(text="报名记录处于结果待提交状态", ptype="state_ref", ref=state_ref("E-BMJL", "报名记录状态", "结果待提交"))],
                expected_results=["参加者返样，样品状态变为待核查"], traits=["branch"], direction="backward", priority="P0",
                source_ref="19.2实施阶段", branch_values=["测量审核"],
                note={"branch_dimension": "项目类型", "comment": "源自 e20；序判④backward；测量审核action逐字含'，返样'与t17拆行；branch_values=[测量审核]"})
    m.add_trans(tid="t21", entity="E-XM", dimension="样品状态", frm="待核查", to="已核查", action="结果报告回收", role="项目管理员",
                preconditions=[precond(text="样品处于待核查状态", ptype="state_ref", ref=state_ref("E-XM", "样品状态", "待核查"))],
                expected_results=["回收样品核查完成，样品状态变为已核查"], traits=["branch"], direction="forward", priority="P0",
                source_ref="19.2报告编制和结果通知", branch_values=["测量审核"],
                note={"branch_dimension": "项目类型", "comment": "源自 e21；序判③；仅§19.2出现→branch_values=[测量审核]"})
    m.add_trans(tid="t22", entity="E-BMJL", dimension="报名记录状态", frm=None, to="报名待审核", action="报名", role="能力验证参加者",
                preconditions=[precond(text="项目处于报名中状态", ptype="state_ref", ref=state_ref("E-XM", "项目状态", "报名中")),
                               precond(text="实验室处于启用状态", ptype="state_ref", ref=state_ref("E-LAB", "实验室状态", "启用"))],
                expected_results=["报名记录创建，报名记录状态初始为报名待审核", "预通知状态初始为未发送", "费用状态初始为待缴费", "发票状态初始为待开票", "报名记录样品状态初始为待发样"],
                traits=[], direction="forward", priority="P0",
                source_ref="19.1实施阶段",
                note={"comment": "源自 e22；⓪创建转换；五查①：E-BMJL判(c)（独立创建流程+core+有dependent E-JFTZ）免携父state_ref，跨主体门禁E-XM.报名中/E-LAB.启用落preconditions（§20.3.1'需经管理用户审核通过后方可用于项目报名'）；五查②：同动作多面出生值逐面声明（J10面名照维度注册名）；五查③：无分支实义单据差异；五查④：共享不声明branch_values（两分支报名路径各自独立action）；五查⑤：报名为报名记录状态面首现动作"})
    m.add_trans(tid="t23", entity="E-BMJL", dimension="报名记录状态", frm=None, to="报名待审核", action="受理用户测量审核报名", role="项目管理员",
                preconditions=[], expected_results=["报名记录创建，报名记录状态初始为报名待审核", "预通知状态初始为未发送", "费用状态初始为待缴费", "发票状态初始为待开票", "报名记录样品状态初始为待发样"],
                traits=[], direction="forward", priority="P0",
                source_ref="19.2项目准备阶段",
                note={"comment": "源自 e23；⓪；五查①豁免：父实体E-XM.报名中由本动作同批建立（同动作拆行共创建），携之即时序倒置，自报「同动作共创建」；五查②多面出生值逐面声明；五查⑤：受理报名为测量审核分支首现动作"})
    m.add_trans(tid="t24", entity="E-BMJL", dimension="报名记录状态", frm="报名待审核", to="已撤销", action="撤销报名", role="能力验证参加者",
                preconditions=[precond(text="报名记录处于报名待审核状态", ptype="state_ref", ref=state_ref("E-BMJL", "报名记录状态", "报名待审核"))],
                expected_results=["报名记录状态变为已撤销"], traits=["rollback"], direction="forward", priority="P1",
                source_ref="19.1实施阶段",
                note={"inferred": True, "comment": "源自 e24；序判③forward（撤销词不在①方向词表）；inferred：'报名待审核/已撤销'斜杠或语义，已撤销为撤销类后继态不立第二出生行，回推触发动作=撤销报名（原文未单列，动作入operations）"})
    m.add_trans(tid="t25", entity="E-BMJL", dimension="报名记录状态", frm="报名待审核", to="报名成功", action="报名审核", role="项目管理员",
                preconditions=[precond(text="报名记录处于报名待审核状态", ptype="state_ref", ref=state_ref("E-BMJL", "报名记录状态", "报名待审核")),
                               precond(text="报名审核结果=通过", ptype="constraint", note={"comment": "分支值条件"})],
                expected_results=["报名审核通过，报名记录状态变为报名成功"], traits=["branch", "audit"], direction="forward", priority="P0",
                source_ref="19.1实施阶段", branch_values=["通过"],
                note={"branch_dimension": "报名审核结果", "comment": "源自 e25；序判③；路径分歧分立（与t26同action不同落点，标签同根）；branch_values=[通过]"})
    m.add_trans(tid="t26", entity="E-BMJL", dimension="报名记录状态", frm="报名待审核", to="报名退回", action="报名审核", role="项目管理员",
                preconditions=[precond(text="报名记录处于报名待审核状态", ptype="state_ref", ref=state_ref("E-BMJL", "报名记录状态", "报名待审核")),
                               precond(text="报名审核结果=退回修改", ptype="constraint", note={"comment": "分支值条件"})],
                expected_results=["报名审核退回修改，报名记录状态变为报名退回"], traits=["branch", "rollback", "audit"], direction="forward", priority="P1",
                source_ref="19.1实施阶段", branch_values=["退回修改"],
                note={"branch_dimension": "报名审核结果", "comment": "源自 e26；序判③；branch_values=[退回修改]；报名退回无出边：回查§19.1/§19.2/§20.5.3.2无重新报名状态语句，穷尽后按孤岛保留"})
    m.add_trans(tid="t27", entity="E-BMJL", dimension="报名记录状态", frm="报名成功", to="结果待提交", action="能力验证预通知", role="项目管理员",
                preconditions=[precond(text="报名记录处于报名成功状态", ptype="state_ref", ref=state_ref("E-BMJL", "报名记录状态", "报名成功")),
                               precond(text="项目样品处于待核查状态", ptype="state_ref", ref=state_ref("E-XM", "样品状态", "待核查"))],
                expected_results=["能力验证预通知发送后报名记录状态变为结果待提交"], traits=[], direction="forward", priority="P0",
                source_ref="19.1实施阶段",
                note={"comment": "源自 e27；序判③；行内他列驻留值E-XM.样品状态=待核查按门禁判定写入precondition；共享（§19.1/§19.2同路径不声明branch_values）"})
    m.add_trans(tid="t28", entity="E-BMJL", dimension="报名记录状态", frm="结果待提交", to="结果已提交", action="参加者测试与结果提交", role="能力验证参加者",
                preconditions=[precond(text="报名记录处于结果待提交状态", ptype="state_ref", ref=state_ref("E-BMJL", "报名记录状态", "结果待提交"))],
                expected_results=["测试结果提交，报名记录状态变为结果已提交"], traits=[], direction="forward", priority="P0",
                source_ref="19.1实施阶段",
                note={"comment": "源自 e28；序判③；J8：聚合级E-XM.样品状态各行（t17-t19）前置携本面结果待提交"})
    m.add_trans(tid="t29", entity="E-BMJL", dimension="报名记录状态", frm="结果待提交", to="结果已提交", action="参加者测试与结果提交，返样", role="能力验证参加者",
                preconditions=[precond(text="报名记录处于结果待提交状态", ptype="state_ref", ref=state_ref("E-BMJL", "报名记录状态", "结果待提交"))],
                expected_results=["测试结果提交，报名记录状态变为结果已提交"], traits=["branch"], direction="forward", priority="P0",
                source_ref="19.2实施阶段", branch_values=["测量审核"],
                note={"branch_dimension": "项目类型", "comment": "源自 e29；序判③；测量审核action逐字含'，返样'与t28分立；branch_values=[测量审核]"})
    m.add_trans(tid="t30", entity="E-BMJL", dimension="报名记录状态", frm="结果已提交", to="结果退回修改", action="结果报告回收", role="项目管理员",
                preconditions=[precond(text="报名记录处于结果已提交状态", ptype="state_ref", ref=state_ref("E-BMJL", "报名记录状态", "结果已提交"))],
                expected_results=["结果报告回收环节审核退回，报名记录状态变为结果退回修改"], traits=["rollback", "audit"], direction="forward", priority="P1",
                source_ref="19.1报告编制和结果通知",
                note={"inferred": True, "comment": "源自 e30；序判③；'结果已提交/结果退回修改'斜杠拆行：结果退回修改为退回类后继态，回推触发动作=结果报告回收环节的测试结果审核退回（§20.5.3.2测试结果审核：通过/退回），真实frm=结果已提交；共享（§19.1/§19.2同cell）"})
    m.add_trans(tid="t31", entity="E-BMJL", dimension="报名记录状态", frm="结果退回修改", to="结果已提交", action="提交结果报告", role="能力验证参加者",
                preconditions=[precond(text="报名记录处于结果退回修改状态", ptype="state_ref", ref=state_ref("E-BMJL", "报名记录状态", "结果退回修改"))],
                expected_results=["参加者重新提交结果报告，报名记录状态变为结果已提交"], traits=[], direction="forward", priority="P1",
                source_ref="19.4能力验证参加者工作流程分析",
                note={"inferred": True, "comment": "源自 e31；序判④，语义forward（退回修改后重新提交为流程推进，语义优先）；inferred依据：结果退回修改出边回查§19.4'提交结果报告：参加者在完成测试后，提交结果报告'"})
    m.add_trans(tid="t32", entity="E-BMJL", dimension="报名记录状态", frm="结果已提交", to="报告/证书审核中", action="编制结果报告", role="策划人员",
                preconditions=[precond(text="报名记录处于结果已提交状态", ptype="state_ref", ref=state_ref("E-BMJL", "报名记录状态", "结果已提交"))],
                expected_results=["结果报告编制完成，报名记录状态变为报告/证书审核中"], traits=["branch", "audit"], direction="forward", priority="P0",
                source_ref="19.1报告编制和结果通知", branch_values=["能力验证"],
                note={"branch_dimension": "项目类型", "comment": "源自 e32；序判③；J8记录级（聚合级t07前置携本面结果已提交）；branch_values=[能力验证]"})
    m.add_trans(tid="t33", entity="E-BMJL", dimension="报名记录状态", frm="结果已提交", to="报告/证书审核中", action="编制结果通知单", role="策划人员",
                preconditions=[precond(text="报名记录处于结果已提交状态", ptype="state_ref", ref=state_ref("E-BMJL", "报名记录状态", "结果已提交"))],
                expected_results=["结果通知单编制完成，报名记录状态变为报告/证书审核中"], traits=["branch", "audit"], direction="forward", priority="P0",
                source_ref="19.2报告编制和结果通知", branch_values=["测量审核"],
                note={"branch_dimension": "项目类型", "comment": "源自 e33；序判③；J8记录级（聚合级t08）；branch_values=[测量审核]"})
    m.add_trans(tid="t34", entity="E-BMJL", dimension="报名记录状态", frm="报告/证书审核中", to="报告/证书已发布", action="发放结果报告和证书", role="项目管理员",
                preconditions=[precond(text="报名记录处于报告/证书审核中状态", ptype="state_ref", ref=state_ref("E-BMJL", "报名记录状态", "报告/证书审核中")),
                               precond(text="报告与结果通知单已经技术主管审核并经授权签字人批准", ptype="event_ref"),
                               precond(text="证书已经技术主管审核并经实验室负责人批准", ptype="event_ref")],
                expected_results=["结果报告和证书发放，报名记录状态变为报告/证书已发布"], traits=["audit"], direction="forward", priority="P0",
                source_ref="19.1报告编制和结果通知",
                note={"comment": "源自 e34；序判③；审批链经event_ref表达（§19.1：技术主管审核，授权签字人批准；证书：技术主管审核，实验室负责人批准）；共享（§19.1/§19.2同动作同路径）"})
    m.add_trans(tid="t35", entity="E-BMJL", dimension="预通知状态", frm=None, to="未发送", action="报名", role="能力验证参加者",
                preconditions=[precond(text="项目处于报名中状态", ptype="state_ref", ref=state_ref("E-XM", "项目状态", "报名中")),
                               precond(text="实验室处于启用状态", ptype="state_ref", ref=state_ref("E-LAB", "实验室状态", "启用"))],
                expected_results=["预通知状态初始为未发送"], traits=[], direction="forward", priority="P0",
                source_ref="19.1实施阶段",
                note={"comment": "源自 e35；⓪多面出生创建转换（承载动作t22同批，五查②声明落t22 expected_results一处）；流程表预通知状态列首现于能力验证计划发布行（记录创建前），按记录级承载裁决自报名记录创建起生效，口径差异注于此"})
    m.add_trans(tid="t36", entity="E-BMJL", dimension="预通知状态", frm=None, to="未发送", action="受理用户测量审核报名", role="项目管理员",
                preconditions=[], expected_results=["预通知状态初始为未发送"], traits=[], direction="forward", priority="P0",
                source_ref="19.2项目准备阶段",
                note={"comment": "源自 e36；⓪多面出生（t23同批，五查②声明落t23）；同动作共创建"})
    m.add_trans(tid="t37", entity="E-BMJL", dimension="预通知状态", frm="未发送", to="待审核", action="样品领用登记", role="样品管理员",
                preconditions=[precond(text="预通知处于未发送状态", ptype="state_ref", ref=state_ref("E-BMJL", "预通知状态", "未发送"))],
                expected_results=["预通知提交审核，预通知状态变为待审核"], traits=["branch"], direction="forward", priority="P1",
                source_ref="19.2实施阶段", branch_values=["测量审核"],
                note={"branch_dimension": "项目类型", "comment": "源自 e37；序判③；'待审核'仅§19.2流程表预通知状态列出现→branch_values=[测量审核]；inferred语境：预通知随样品领用进入审核环节"})
    m.add_trans(tid="t38", entity="E-BMJL", dimension="预通知状态", frm="待审核", to="退回", action="审核预通知", role="技术主管",
                preconditions=[precond(text="预通知处于待审核状态", ptype="state_ref", ref=state_ref("E-BMJL", "预通知状态", "待审核")),
                               precond(text="预通知审核结果=退回", ptype="constraint", note={"comment": "分支值条件"})],
                expected_results=["预通知审核退回，预通知状态变为退回"], traits=["branch", "rollback"], direction="forward", priority="P1",
                source_ref="19.2实施阶段", branch_values=["测量审核"],
                note={"inferred": True, "branch_dimension": "项目类型", "comment": "源自 e38；序判③；inferred：'待审核/退回/已审核'或语义回推审核动作（§7技术主管：审核能力验证计划邀请函或通知），动作入operations；退回态无出边：回查§19.2/§20全文无重新提交语句，穷尽后保留；branch_values=[测量审核]"})
    m.add_trans(tid="t39", entity="E-BMJL", dimension="预通知状态", frm="待审核", to="已审核", action="审核预通知", role="技术主管",
                preconditions=[precond(text="预通知处于待审核状态", ptype="state_ref", ref=state_ref("E-BMJL", "预通知状态", "待审核")),
                               precond(text="预通知审核结果=通过", ptype="constraint", note={"comment": "分支值条件"})],
                expected_results=["预通知审核通过，预通知状态变为已审核"], traits=["branch", "audit"], direction="forward", priority="P0",
                source_ref="19.2实施阶段", branch_values=["测量审核"],
                note={"inferred": True, "branch_dimension": "项目类型", "comment": "源自 e39；序判③；inferred同t38；branch_values=[测量审核]"})
    m.add_trans(tid="t40", entity="E-BMJL", dimension="预通知状态", frm="未发送", to="已发送", action="能力验证预通知", role="项目管理员",
                preconditions=[precond(text="预通知处于未发送状态", ptype="state_ref", ref=state_ref("E-BMJL", "预通知状态", "未发送")),
                               precond(text="项目样品处于待核查状态", ptype="state_ref", ref=state_ref("E-XM", "样品状态", "待核查"))],
                expected_results=["能力验证预通知发送，预通知状态变为已发送"], traits=["branch"], direction="forward", priority="P0",
                source_ref="19.1实施阶段", branch_values=["能力验证"],
                note={"branch_dimension": "项目类型", "comment": "源自 e40；序判③；'已发送/待确认'斜杠或语义逐值拆行（e40/e41）；能力验证无审核环节直发→frm=未发送；branch_values=[能力验证]"})
    m.add_trans(tid="t41", entity="E-BMJL", dimension="预通知状态", frm="未发送", to="待确认", action="能力验证预通知", role="项目管理员",
                preconditions=[precond(text="预通知处于未发送状态", ptype="state_ref", ref=state_ref("E-BMJL", "预通知状态", "未发送")),
                               precond(text="项目样品处于待核查状态", ptype="state_ref", ref=state_ref("E-XM", "样品状态", "待核查"))],
                expected_results=["能力验证预通知发送后待参加者确认，预通知状态变为待确认"], traits=["branch"], direction="forward", priority="P0",
                source_ref="19.1实施阶段", branch_values=["能力验证"],
                note={"branch_dimension": "项目类型", "comment": "源自 e41；序判③；斜杠拆行；branch_values=[能力验证]"})
    m.add_trans(tid="t42", entity="E-BMJL", dimension="预通知状态", frm="已审核", to="已发送", action="能力验证预通知", role="项目管理员",
                preconditions=[precond(text="预通知处于已审核状态", ptype="state_ref", ref=state_ref("E-BMJL", "预通知状态", "已审核")),
                               precond(text="项目样品处于待核查状态", ptype="state_ref", ref=state_ref("E-XM", "样品状态", "待核查"))],
                expected_results=["预通知发送，预通知状态变为已发送"], traits=["branch"], direction="forward", priority="P0",
                source_ref="19.2实施阶段", branch_values=["测量审核"],
                note={"branch_dimension": "项目类型", "comment": "源自 e42；序判③；测量审核经审核后发送；branch_values=[测量审核]"})
    m.add_trans(tid="t43", entity="E-BMJL", dimension="预通知状态", frm="已审核", to="待确认", action="能力验证预通知", role="项目管理员",
                preconditions=[precond(text="预通知处于已审核状态", ptype="state_ref", ref=state_ref("E-BMJL", "预通知状态", "已审核")),
                               precond(text="项目样品处于待核查状态", ptype="state_ref", ref=state_ref("E-XM", "样品状态", "待核查"))],
                expected_results=["预通知发送后待参加者确认，预通知状态变为待确认"], traits=["branch"], direction="forward", priority="P0",
                source_ref="19.2实施阶段", branch_values=["测量审核"],
                note={"branch_dimension": "项目类型", "comment": "源自 e43；序判④，语义forward（发送后待确认是流程推进，枚举序将待确认列于已审核前所致，语义优先）；斜杠拆行；branch_values=[测量审核]"})
    m.add_trans(tid="t44", entity="E-BMJL", dimension="预通知状态", frm="待确认", to="已确认", action="接收能力验证计划并确认", role="能力验证参加者",
                preconditions=[precond(text="预通知处于待确认状态", ptype="state_ref", ref=state_ref("E-BMJL", "预通知状态", "待确认"))],
                expected_results=["参加者确认接收能力验证计划，预通知状态变为已确认"], traits=[], direction="forward", priority="P0",
                source_ref="19.4能力验证参加者工作流程分析",
                note={"inferred": True, "comment": "源自 e44；序判③；inferred依据：流程表样品发放行预通知状态=已确认，回推§19.4'接收能力验证计划并确认：参加者接收能力验证计划并确认'步骤；共享（两分支同路径）"})
    m.add_trans(tid="t45", entity="E-BMJL", dimension="预通知状态", frm="已发送", to="已确认", action="接收能力验证计划并确认", role="能力验证参加者",
                preconditions=[precond(text="预通知处于已发送状态", ptype="state_ref", ref=state_ref("E-BMJL", "预通知状态", "已发送"))],
                expected_results=["参加者确认接收能力验证计划，预通知状态变为已确认"], traits=[], direction="forward", priority="P1",
                source_ref="19.4能力验证参加者工作流程分析",
                note={"inferred": True, "comment": "源自 e45；序判③；inferred：与e44同动作，已发送为'已发送/待确认'并存的系统侧视角现值"})
    m.add_trans(tid="t46", entity="E-BMJL", dimension="报名记录样品状态", frm=None, to="待发样", action="报名", role="能力验证参加者",
                preconditions=[precond(text="项目处于报名中状态", ptype="state_ref", ref=state_ref("E-XM", "项目状态", "报名中")),
                               precond(text="实验室处于启用状态", ptype="state_ref", ref=state_ref("E-LAB", "实验室状态", "启用"))],
                expected_results=["报名记录样品状态初始为待发样"], traits=[], direction="forward", priority="P0",
                source_ref="19.1实施阶段",
                note={"comment": "源自 e46；⓪多面出生创建转换（t22同批，五查②声明落t22）"})
    m.add_trans(tid="t47", entity="E-BMJL", dimension="报名记录样品状态", frm=None, to="待发样", action="受理用户测量审核报名", role="项目管理员",
                preconditions=[], expected_results=["报名记录样品状态初始为待发样"], traits=[], direction="forward", priority="P0",
                source_ref="19.2项目准备阶段",
                note={"comment": "源自 e47；⓪多面出生（t23同批）；同动作共创建"})
    m.add_trans(tid="t48", entity="E-BMJL", dimension="报名记录样品状态", frm="待发样", to="待收样", action="样品发放,作业指导书发送", role="项目管理员",
                preconditions=[precond(text="报名记录样品处于待发样状态", ptype="state_ref", ref=state_ref("E-BMJL", "报名记录样品状态", "待发样"))],
                expected_results=["样品发放后报名记录样品状态变为待收样"], traits=[], direction="forward", priority="P0",
                source_ref="19.1实施阶段",
                note={"inferred": True, "comment": "源自 e48；序判③；inferred依据：流程表无本面列，由§19.3报名记录样品状态枚举＋§19.1样品发放行推导；J8记录级（聚合级t15/t16前置携本面待发样）"})
    m.add_trans(tid="t49", entity="E-BMJL", dimension="报名记录样品状态", frm="待收样", to="已收样", action="接收样品", role="能力验证参加者",
                preconditions=[precond(text="报名记录样品处于待收样状态", ptype="state_ref", ref=state_ref("E-BMJL", "报名记录样品状态", "待收样"))],
                expected_results=["参加者接收样品，报名记录样品状态变为已收样"], traits=[], direction="forward", priority="P0",
                source_ref="19.4能力验证参加者工作流程分析",
                note={"comment": "源自 e49；序判③；§19.4逐字；已确认孤岛（回查§19.3/§19.4无样品确认语句，不立事件）；已收样无出边，回查穷尽后保留"})
    m.add_trans(tid="t50", entity="E-BMJL", dimension="费用状态", frm=None, to="待缴费", action="报名", role="能力验证参加者",
                preconditions=[precond(text="项目处于报名中状态", ptype="state_ref", ref=state_ref("E-XM", "项目状态", "报名中")),
                               precond(text="实验室处于启用状态", ptype="state_ref", ref=state_ref("E-LAB", "实验室状态", "启用"))],
                expected_results=["费用状态初始为待缴费"], traits=[], direction="forward", priority="P0",
                source_ref="19.1实施阶段",
                note={"comment": "源自 e50；⓪多面出生创建转换（t22同批，五查②声明落t22）"})
    m.add_trans(tid="t51", entity="E-BMJL", dimension="费用状态", frm=None, to="待缴费", action="受理用户测量审核报名", role="项目管理员",
                preconditions=[], expected_results=["费用状态初始为待缴费"], traits=[], direction="forward", priority="P0",
                source_ref="19.2项目准备阶段",
                note={"comment": "源自 e51；⓪多面出生（t23同批）；同动作共创建"})
    m.add_trans(tid="t52", entity="E-BMJL", dimension="费用状态", frm="待缴费", to="已缴费", action="缴费", role="能力验证参加者",
                preconditions=[precond(text="费用处于待缴费状态", ptype="state_ref", ref=state_ref("E-BMJL", "费用状态", "待缴费"))],
                expected_results=["缴费完成，费用状态变为已缴费"], traits=["audit"], direction="forward", priority="P0",
                source_ref="19.1实施阶段",
                note={"comment": "源自 e52；序判③；多次付款不重复迁移本面（§20.5.2.1不对付款金额进行校验限制）；J8记录级（聚合级t11前置携本面待缴费）"})
    m.add_trans(tid="t53", entity="E-BMJL", dimension="发票状态", frm=None, to="待开票", action="报名", role="能力验证参加者",
                preconditions=[precond(text="项目处于报名中状态", ptype="state_ref", ref=state_ref("E-XM", "项目状态", "报名中")),
                               precond(text="实验室处于启用状态", ptype="state_ref", ref=state_ref("E-LAB", "实验室状态", "启用"))],
                expected_results=["发票状态初始为待开票"], traits=[], direction="forward", priority="P0",
                source_ref="19.1实施阶段",
                note={"comment": "源自 e53；⓪多面出生创建转换（t22同批，五查②声明落t22）"})
    m.add_trans(tid="t54", entity="E-BMJL", dimension="发票状态", frm=None, to="待开票", action="受理用户测量审核报名", role="项目管理员",
                preconditions=[], expected_results=["发票状态初始为待开票"], traits=[], direction="forward", priority="P0",
                source_ref="19.2项目准备阶段",
                note={"comment": "源自 e54；⓪多面出生（t23同批）；同动作共创建"})
    m.add_trans(tid="t55", entity="E-BMJL", dimension="发票状态", frm="待开票", to="已开票", action="发票开具", role="财务管理人员",
                preconditions=[precond(text="发票处于待开票状态", ptype="state_ref", ref=state_ref("E-BMJL", "发票状态", "待开票"))],
                expected_results=["发票开具，发票状态变为已开票"], traits=["audit"], direction="forward", priority="P0",
                source_ref="19.1实施阶段",
                note={"comment": "源自 e55；序判③；流程表费用状态列'已缴费/未缴费'两口径并列：开票不强制已缴费，未对费用状态设门禁", "ambiguity": "发票开具行费用状态'已缴费/未缴费'（§19.1）"})
    m.add_trans(tid="t56", entity="E-JFTZ", dimension="缴费通知单状态", frm=None, to="未发送", action="报名", role="能力验证参加者",
                preconditions=[], expected_results=["缴费通知单状态初始为未发送"], traits=[], direction="forward", priority="P0",
                source_ref="19.1实施阶段",
                note={"comment": "源自 e56；⓪创建转换；五查①豁免：判(b)父实体E-BMJL由本动作同批创建（同动作拆行共创建），携之即时序倒置，自报「同动作共创建」；五查⑤：报名为缴费通知单状态面首现动作"})
    m.add_trans(tid="t57", entity="E-JFTZ", dimension="缴费通知单状态", frm=None, to="未发送", action="受理用户测量审核报名", role="项目管理员",
                preconditions=[], expected_results=["缴费通知单状态初始为未发送"], traits=[], direction="forward", priority="P0",
                source_ref="19.2项目准备阶段",
                note={"comment": "源自 e57；⓪；五查①豁免同t56（同动作共创建）"})
    m.add_trans(tid="t58", entity="E-JFTZ", dimension="缴费通知单状态", frm="未发送", to="已发送", action="报名审核", role="项目管理员",
                preconditions=[precond(text="缴费通知单处于未发送状态", ptype="state_ref", ref=state_ref("E-JFTZ", "缴费通知单状态", "未发送"))],
                expected_results=["报名审核后发送缴费通知单，缴费通知单状态变为已发送"], traits=["audit"], direction="forward", priority="P0",
                source_ref="19.1实施阶段",
                note={"comment": "源自 e58；序判③；共享（§19.1/§19.2报名审核行缴费通知单=已发送）；J8记录级：报名审核行聚合级E-BMJL迁移由t25/t26承载"})
    m.add_trans(tid="t59", entity="E-PJ", dimension="评价状态", frm=None, to="待评价", action="新建项目", role="项目管理员",
                preconditions=[], expected_results=["评价状态初始为待评价"], traits=[], direction="forward", priority="P0",
                source_ref="20.7.1项目列表",
                note={"inferred": True, "comment": "源自 e59；⓪创建转换；inferred依据：新建项目时选择评价人员即建立评价（§20.7.1'新建项目时项目管理员可以选择评价人员'，第一个被选择的默认为评价组长）；五查①：判(b)但父实体E-XM于本动作时点无已建模状态面（项目状态面出生于设计方案编制/受理报名），免携父state_ref并自报豁免；五查⑤：新建项目为评价状态面首现动作"})
    m.add_trans(tid="t60", entity="E-PJ", dimension="评价状态", frm="待评价", to="评价中", action="评价人员进行评价", role="评价人员",
                preconditions=[precond(text="评价处于待评价状态", ptype="state_ref", ref=state_ref("E-PJ", "评价状态", "待评价")),
                               precond(text="报名记录处于结果已提交状态", ptype="state_ref", ref=state_ref("E-BMJL", "报名记录状态", "结果已提交")),
                               precond(text="评价组长已完善测试项目及评价细则", ptype="event_ref")],
                expected_results=["评价人员提交评价，评价状态变为评价中"], traits=[], direction="forward", priority="P0",
                source_ref="20.7.1.2协同评价",
                note={"comment": "源自 e60；序判③；跨主体门禁E-BMJL.结果已提交落state_ref；评价人员只能修改自己的评价结果（b11）；共享（能力验证/测量审核评价同规，§20.7项目评价）"})
    m.add_trans(tid="t61", entity="E-PJ", dimension="评价状态", frm="评价中", to="已确认", action="结果确认", role="评价组长",
                preconditions=[precond(text="评价处于评价中状态", ptype="state_ref", ref=state_ref("E-PJ", "评价状态", "评价中"))],
                expected_results=["确认后将当前结果正式提交为项目的最终评价结果，项目评价状态关闭"], traits=["audit"], direction="forward", priority="P0",
                source_ref="20.7.1.3评价确认",
                note={"comment": "源自 e61；序判③；expected_results逐字含'项目评价状态关闭'（§20.7.1.3）"})
    m.add_trans(tid="t62", entity="E-PJ", dimension="评价状态", frm="评价中", to="评价中", action="退回修改", role="评价组长",
                preconditions=[precond(text="评价处于评价中状态", ptype="state_ref", ref=state_ref("E-PJ", "评价状态", "评价中"))],
                expected_results=["当前评价结果保存为历史结果，并开启下一轮评价"], traits=["rollback"], direction="forward", priority="P1",
                source_ref="20.7.1.3评价确认",
                note={"inferred": True, "comment": "源自 e62；自环：frm==to跳过①–④按⑤，forward＋inferred（自环无状态迁移，退回修改语义为保存历史并开启下一轮）"})
    m.add_trans(tid="t63", entity="E-LAB", dimension="实验室状态", frm=None, to="待审核", action="新增实验室信息", role="机构",
                preconditions=[], expected_results=["实验室信息创建，实验室状态初始为待审核"], traits=[], direction="forward", priority="P0",
                source_ref="20.3.1实验室信息",
                note={"comment": "源自 e63；⓪创建转换；机构提交后需经管理用户审核通过后方可用于项目报名（b10）；五查⑤：新增实验室信息为实验室状态面首现动作"})
    m.add_trans(tid="t64", entity="E-LAB", dimension="实验室状态", frm="退回修改", to="待审核", action="修改实验室信息", role="机构",
                preconditions=[precond(text="实验室处于退回修改状态", ptype="state_ref", ref=state_ref("E-LAB", "实验室状态", "退回修改"))],
                expected_results=["修改后重新提交审核，实验室状态变为待审核"], traits=[], direction="backward", priority="P1",
                source_ref="20.4.1.3实验室修改",
                note={"inferred": True, "comment": "源自 e64；序判④backward（退回修改后重报返回审核，与回退语义相容）；inferred依据：审核对象含'机构提交的新增或修改的实验室信息'（§20.4.1.2），退回修改态出边回推"})
    m.add_trans(tid="t65", entity="E-LAB", dimension="实验室状态", frm="启用", to="待审核", action="修改实验室信息", role="机构",
                preconditions=[precond(text="实验室处于启用状态", ptype="state_ref", ref=state_ref("E-LAB", "实验室状态", "启用"))],
                expected_results=["启用状态下修改重新提交审核，实验室状态变为待审核"], traits=[], direction="backward", priority="P1",
                source_ref="20.4.1.3实验室修改",
                note={"inferred": True, "comment": "源自 e65；序判④backward；inferred依据：修改按钮对记录可用（§20.4.1.1操作列），启用态修改后需重新审核"})
    m.add_trans(tid="t66", entity="E-LAB", dimension="实验室状态", frm="待审核", to="启用", action="实验室审核", role="管理用户",
                preconditions=[precond(text="实验室处于待审核状态", ptype="state_ref", ref=state_ref("E-LAB", "实验室状态", "待审核")),
                               precond(text="实验室审核结果=通过", ptype="constraint", note={"comment": "分支值条件"})],
                expected_results=["实验室状态变更为启用", "为当前数据生成该数据的快照记录"], traits=["branch", "audit"], direction="forward", priority="P0",
                source_ref="20.4.1.2实验室审核", branch_values=["通过"],
                note={"branch_dimension": "实验室审核结果", "comment": "源自 e66；序判③；审核通过生成快照记录（§20.4.1.2逐字）；branch_values=[通过]"})
    m.add_trans(tid="t67", entity="E-LAB", dimension="实验室状态", frm="待审核", to="退回修改", action="实验室审核", role="管理用户",
                preconditions=[precond(text="实验室处于待审核状态", ptype="state_ref", ref=state_ref("E-LAB", "实验室状态", "待审核")),
                               precond(text="实验室审核结果=退回修改，必须填写审核意见", ptype="constraint", note={"comment": "分支值条件"})],
                expected_results=["实验室状态变更为退回修改"], traits=["branch", "rollback", "audit"], direction="forward", priority="P1",
                source_ref="20.4.1.2实验室审核", branch_values=["退回修改"],
                note={"branch_dimension": "实验室审核结果", "comment": "源自 e67；序判③；退回修改必须填写审核意见（§20.4.1.2逐字）；branch_values=[退回修改]"})
    m.add_trans(tid="t68", entity="E-LAB", dimension="实验室状态", frm="启用", to="停用", action="停用实验室", role="管理用户",
                preconditions=[precond(text="实验室处于启用状态", ptype="state_ref", ref=state_ref("E-LAB", "实验室状态", "启用"))],
                expected_results=["实验室状态变为停用"], traits=[], direction="lateral", priority="P1",
                source_ref="20.4.1.1实验室列表与查询",
                note={"comment": "源自 e68；①'停用'→lateral；停用按钮对启用状态记录显示（§20.4.1.1）"})
    m.add_trans(tid="t69", entity="E-LAB", dimension="实验室状态", frm="停用", to="启用", action="启用实验室", role="管理用户",
                preconditions=[precond(text="实验室处于停用状态", ptype="state_ref", ref=state_ref("E-LAB", "实验室状态", "停用"))],
                expected_results=["实验室状态变为启用"], traits=[], direction="resume", priority="P1",
                source_ref="20.4.1.1实验室列表与查询",
                note={"comment": "源自 e69；①'启用'→resume；启用按钮对停用状态记录显示"})
    m.add_trans(tid="t70", entity="E-BZ", dimension="标准库状态", frm=None, to="启用", action="新增标准库", role="超级管理员",
                preconditions=[], expected_results=["标准库创建，标准库状态初始为启用"], traits=[], direction="forward", priority="P1",
                source_ref="20.4.2.2新增标准库",
                note={"comment": "源自 e70；⓪创建转换；新增表单状态单选含启用/停用，initial取启用（停用的标准库在项目创建等环节不可被选择，b09）", "ambiguity": "创建即停用口径与initial=启用并列（§20.4.2.2）"})
    m.add_trans(tid="t71", entity="E-BZ", dimension="标准库状态", frm="启用", to="停用", action="停用标准库", role="超级管理员",
                preconditions=[precond(text="标准库处于启用状态", ptype="state_ref", ref=state_ref("E-BZ", "标准库状态", "启用"))],
                expected_results=["确认后状态立即改变，列表刷新"], traits=[], direction="lateral", priority="P2",
                source_ref="20.4.2.5停用/启用标准库",
                note={"comment": "源自 e71；①'停用'→lateral；停用的标准库在项目创建等环节不可被选择（b09）"})
    m.add_trans(tid="t72", entity="E-BZ", dimension="标准库状态", frm="停用", to="启用", action="启用标准库", role="超级管理员",
                preconditions=[precond(text="标准库处于停用状态", ptype="state_ref", ref=state_ref("E-BZ", "标准库状态", "停用"))],
                expected_results=["确认后状态立即改变，列表刷新"], traits=[], direction="resume", priority="P2",
                source_ref="20.4.2.5停用/启用标准库",
                note={"comment": "源自 e72；①'启用'→resume"})
    # ===== Step 3.4 因果（Q1→Q2→Q3，命中即止；同(frm,to)去重仅升级 J11）=====
    m.add_causal(frm="E-BMJL", to="E-JFTZ",
                 desc="报名记录创建后系统自动初始化缴费通知单为未发送；报名审核后系统自动发送缴费通知单",
                 trigger="报名记录创建/报名审核后缴费通知单自动初始化与发送",
                 trigger_source="expected_results",
                 evidence_transitions=["t22", "t23", "t56", "t57", "t58"],
                 rollback_propagation=False, confidence="high",
                 note={"comment": "expected_results明写'初始为/变为'（t22/t23创建与t58发送）；Q2对照：E-XM.报名中→报名记录创建的门禁已由XC x01表达不另写因果；同动作拆行共创建配对证据见t56/t57 note"})
    # ===== op-转换关联（§3.3：转换全部落盘后逐条登记；跨实体在 note 点名目标实体）=====
    m.link_op_transition(entity="E-XM", op="新建项目", transitions=["t59"], note="跨实体：评价状态出生挂E-PJ（同动作建立评价）")
    m.link_op_transition(entity="E-XM", op="设计方案编制", transitions=["t01", "t04"])
    m.link_op_transition(entity="E-XM", op="能力验证计划发布", transitions=["t02"])
    m.link_op_transition(entity="E-XM", op="能力验证预通知", transitions=["t05", "t27", "t40", "t41", "t42", "t43"], note="跨实体：E-BMJL报名记录状态与预通知状态")
    m.link_op_transition(entity="E-XM", op="样品核查", transitions=["t13", "t14"])
    m.link_op_transition(entity="E-XM", op="样品领用登记", transitions=["t06", "t12", "t37"], note="跨实体：E-BMJL预通知状态")
    m.link_op_transition(entity="E-XM", op="样品发放,作业指导书发送", transitions=["t15", "t16", "t48"], note="跨实体：E-BMJL报名记录样品状态")
    m.link_op_transition(entity="E-XM", op="编制结果报告", transitions=["t07", "t32"], note="跨实体：E-BMJL报名记录状态")
    m.link_op_transition(entity="E-XM", op="编制结果通知单", transitions=["t08", "t33"], note="跨实体：E-BMJL报名记录状态")
    m.link_op_transition(entity="E-XM", op="项目验收总结", transitions=["t09"])
    m.link_op_transition(entity="E-XM", op="记录归档", transitions=["t10"])
    m.link_op_transition(entity="E-BMJL", op="报名", transitions=["t22", "t35", "t46", "t50", "t53", "t56"], note="跨实体：E-JFTZ缴费通知单状态")
    m.link_op_transition(entity="E-BMJL", op="受理用户测量审核报名", transitions=["t03", "t23", "t36", "t47", "t51", "t54", "t57"], note="跨实体：E-XM项目状态、E-JFTZ缴费通知单状态")
    m.link_op_transition(entity="E-BMJL", op="报名审核", transitions=["t25", "t26", "t58"], note="跨实体：E-JFTZ缴费通知单状态")
    m.link_op_transition(entity="E-BMJL", op="撤销报名", transitions=["t24"])
    m.link_op_transition(entity="E-BMJL", op="缴费", transitions=["t52", "t11"], note="跨实体：E-XM样品状态出生（J8聚合级）")
    m.link_op_transition(entity="E-BMJL", op="发票开具", transitions=["t55"])
    m.link_op_transition(entity="E-BMJL", op="参加者测试与结果提交", transitions=["t28", "t17", "t18", "t19"], note="跨实体：E-XM样品状态")
    m.link_op_transition(entity="E-BMJL", op="参加者测试与结果提交，返样", transitions=["t29", "t20"], note="跨实体：E-XM样品状态")
    m.link_op_transition(entity="E-BMJL", op="结果报告回收", transitions=["t30", "t21"], note="跨实体：E-XM样品状态")
    m.link_op_transition(entity="E-BMJL", op="提交结果报告", transitions=["t31"])
    m.link_op_transition(entity="E-BMJL", op="发放结果报告和证书", transitions=["t34"])
    m.link_op_transition(entity="E-BMJL", op="审核预通知", transitions=["t38", "t39"])
    m.link_op_transition(entity="E-BMJL", op="接收能力验证计划并确认", transitions=["t44", "t45"])
    m.link_op_transition(entity="E-BMJL", op="接收样品", transitions=["t49"])
    m.link_op_transition(entity="E-PJ", op="评价", transitions=["t60"])
    m.link_op_transition(entity="E-PJ", op="结果确认", transitions=["t61"])
    m.link_op_transition(entity="E-PJ", op="退回修改", transitions=["t62"])
    m.link_op_transition(entity="E-LAB", op="新增实验室信息", transitions=["t63"])
    m.link_op_transition(entity="E-LAB", op="修改实验室信息", transitions=["t64", "t65"])
    m.link_op_transition(entity="E-LAB", op="实验室审核", transitions=["t66", "t67"])
    m.link_op_transition(entity="E-LAB", op="停用实验室", transitions=["t68"])
    m.link_op_transition(entity="E-LAB", op="启用实验室", transitions=["t69"])
    m.link_op_transition(entity="E-BZ", op="新增标准库", transitions=["t70"])
    m.link_op_transition(entity="E-BZ", op="停用标准库", transitions=["t71"])
    m.link_op_transition(entity="E-BZ", op="启用标准库", transitions=["t72"])
    # ===== Step 4 约束 =====
    # 回访①：因果鉴别 [待写入] 标记核销——跨实体门禁（E-XM.报名中、E-LAB.启用、E-BMJL.结果已提交、E-XM.待核查）均已由 Y 侧 transition precondition（state_ref）表达，按 Q2 止于已表达，无残留 [待写入 标记
    # 联动 XC（生产者≠持有者；target_condition=新值）：
    m.add_xc(xid="x01", source_entity="E-XM",
             source_transition="t02", source_state="报名中",
             target_entity="E-BMJL", target_dimension="报名记录状态",
             target_transition="t22", target_condition="报名待审核",
             xc_source="联动",
             desc="项目进入报名中后联动开启报名记录创建，新记录初始化为报名待审核",
             source_ref="19.1实施阶段")
    # 4.5判说明：实验室启用方可报名（§20.3.1）已落t22/t35/t46/t50/t53的E-LAB.启用 state_ref前置（镜像XC由框架补）；E-BMJL.结果已提交→评价（§20.7.1.2）已落t60前置（镜像XC由框架补）——均按Q2止于已表达，不再另立4.5判XC
    # 系统行为 BR（restrictive=True 形态：量化强制触发，note 注命中原词；enforcement 免传）：
    m.add_br(bid="b01", category="notification",
             desc="系统在每天上午9点对系统中的证书信息进行查询，如证书距到期时间等于30天则通过邮件方式对用户进行提醒，并抄送项目管理员",
             entities_involved=["E-BMJL"], source_ref="20.5.2.3；20.6.2.3", restrictive=True,
             note={"comment": "restrictive命中'每天上午9点'（量化强制触发）；category判通知；无状态落点，不入台账/operations；提醒标题=证书到期提醒，提醒内容含证书编号与到期日；§20.5.2.3与§20.6.2.3同文重复"})
    m.add_br(bid="b02", category="notification",
             desc="管理人员对用户报名项目操作后，对于需要告知用户的节点使用短信方式对用户进行通知",
             entities_involved=["E-BMJL"], source_ref="20.5.3.2；20.6.3.2", restrictive=False,
             note={"comment": "操作节点通知：报名审核（通过/退回修改）、发样通知、测试结果审核（通过/退回）、结果通知单发布，短信文案逐字见原文；与E-BMJL各转换expected_results互补，通知语义由BR承载"})
    m.add_br(bid="b03", category="notification",
             desc="用户通过表单或审核一个已存在的任务，生成一个新的审核任务，系统发送短信通知相关负责人",
             entities_involved=["E-TASK"], source_ref="20.9.1.3增加任务提醒", restrictive=False,
             note={"comment": "任务创建提醒；短信内容：'您有一个新的xxx审核任务，请及时处理'，xxx为审核类型名称（如结果通知单审核）；无状态落点"})
    m.add_br(bid="b04", category="validation",
             desc="测试项删除时，含有子项的记录不允许删除",
             entities_involved=["E-CS"], source_ref="20.4.2.10删除测试项", restrictive=True,
             note={"comment": "restrictive命中'不允许删除'；标准库测试项删除前置校验"})
    m.add_br(bid="b05", category="validation",
             desc="子领域测试项删除前会做前置判断，存在子项的数据不可以删除",
             entities_involved=["E-CS"], source_ref="20.4.3.4删除测试项", restrictive=True,
             note={"comment": "restrictive命中'不可以删除'；与b04同规异章（§20.4.2.10/§20.4.3.4）"})
    m.add_br(bid="b06", category="validation",
             desc="消息发送页面左侧消息发送区，接收人1和接收人2不能同时为空",
             entities_involved=["E-XM"], source_ref="20.5.1.4优化消息发送功能", restrictive=True,
             note={"comment": "restrictive命中'不能同时为空'", "ambiguity": "§20.6.1.2测量审核消息发送接收人1为必填，§20.5.1.4能力验证为不能同时为空，两口径并列由框架收集"})
    m.add_br(bid="b07", category="validation",
             desc="缴费单退款的退款金额为必填，不能为大于当前缴费金额",
             entities_involved=["E-JFJL"], source_ref="20.10.2.3缴费单退款", restrictive=True,
             note={"comment": "restrictive命中'不能为大于'"})
    m.add_br(bid="b08", category="computation",
             desc="实际付款=付款金额-退款金额，多次退款金额做累加处理",
             entities_involved=["E-JFJL"], source_ref="20.10.2.3缴费单退款", restrictive=False,
             note={"comment": "退款金额使用红色字体且大于0时显示（display由UI承载）；退款后更新项目费用为实际付款金额"})
    m.add_br(bid="b09", category="validation",
             desc="停用的标准库在项目创建等环节不可被选择",
             entities_involved=["E-BZ", "E-XM"], constrained_entity="E-BZ", source_ref="20.4.2.5停用/启用标准库", restrictive=True,
             note={"comment": "restrictive命中'不可被选择'；多实体BR：操作对象=标准库，使用方=项目创建"})
    m.add_br(bid="b10", category="validation",
             desc="机构新增/修改实验室信息后需经管理用户审核通过后方可用于项目报名",
             entities_involved=["E-LAB", "E-BMJL"], constrained_entity="E-LAB", source_ref="20.3.1实验室信息", restrictive=True,
             note={"comment": "restrictive命中'需经'；跨实体门禁已由t22/t35/t46/t50/t53的E-LAB.启用 state_ref前置表达（Q2止于已表达，镜像XC由框架补）"})
    m.add_br(bid="b11", category="authorization",
             desc="评价人员只能对自己的评价结果进行修改，不能查看和修改其他评价人员的评价结果",
             entities_involved=["E-PJ"], constrained_entity="E-PJ", source_ref="20.7.1.2协同评价", restrictive=True,
             note={"role": ["评价人员"], "comment": "restrictive命中'只能'/'不能'；authorization角色放note.role"})
    m.add_br(bid="b12", category="usability",
             desc="在项目管理数据列表为已结束的项目记录提供文件整理按钮",
             entities_involved=["E-XM"], source_ref="20.5.1.1；20.6.1.1", restrictive=False,
             note={"comment": "文件整理入口门禁：项目状态=已结束（生产者t09/t10）；'归档任务已开启'为功能文案单句不立状态面"})
    m.add_br(bid="b13", category="usability",
             desc="在详情页提供消息发送按钮，未结束的项目可以进行消息发送",
             entities_involved=["E-XM"], source_ref="20.5.1.4；20.6.1.2", restrictive=False,
             note={"comment": "消息发送入口门禁：未结束（项目状态≠已结束）"})
    m.add_br(bid="b14", category="display",
             desc="评价列表中被标记为调整状态的评价细则将显示不同的背景颜色",
             entities_involved=["E-PJ"], source_ref="20.7.1.2协同评价", restrictive=False,
             note={"comment": "category判display；纯展示规则"})
    m.add_br(bid="b15", category="computation",
             desc="成绩区间统计规则由一个低值、一个高值组成，判断规则为大于等于低值，小于高值",
             entities_involved=["E-PJ"], source_ref="20.7.1.3评价确认", restrictive=False,
             note={"comment": "评价组长可在调整统计规则弹窗中配置；用于动态统计报名实验室得分的区间分布"})
    m.add_br(bid="b16", category="authorization",
             desc="信息发送记录页面只有系统管理员和项目管理员可以查看",
             entities_involved=["E-XXJL"], constrained_entity="E-XXJL", source_ref="20.4.4.1信息发送记录", restrictive=True,
             note={"role": ["系统管理人员", "项目管理员"], "comment": "restrictive命中'只有'（仅当语义）；authorization角色放note.role；'系统管理员'按§17口径归一为系统管理人员"})
    m.add_br(bid="b17", category="validation",
             desc="批量处理页面选择列中只有已上传对应文件且未提交审核的记录才可以被选定",
             entities_involved=["E-BMJL"], constrained_entity="E-BMJL", source_ref="20.5.1.3项目批量操作", restrictive=True,
             note={"comment": "restrictive命中'只有'（仅当语义）；批量提交审核前置；如没有选择记录将提示用户选择记录信息"})
    # invalid：全文无"不允许/不可以从X到Y"明文状态转换禁止句，按§Step4判据零登记（"不允许删除"类为操作前置校验，归BR b04/b05）
    return m
