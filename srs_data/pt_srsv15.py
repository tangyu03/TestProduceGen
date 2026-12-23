"""网数中心能力验证服务平台升级维护项目-需求分析与设计 需求数据（pr2 v15）。"""
from srs_pipeline import DomainModel, N, attr, op, precond, state_ref

# ===== 文档类型：增量升级 =====
# 依据（动词形态）：「本次升级新增/调整/增加…」遍布功能章节——20.2「本次升级优化调整了通知公告、常见问题、待办事项」、
# 20.4「本次升级新增的『实验室管理』『标准库管理』两个新的模块」、20.5/20.6「本次升级对……三个模块做出了功能调整」、
# 20.7「本次升级将对项目列表内的功能作出调整」、20.9「本次升级从易用性与实用性角度对流程审批进行了深度优化」、
# 20.10「本次升级新增缴费信息模块」；并指称既有系统（20.5「在原有基础上增加了文件归集……等能力」）。
# 影响：critical 边界按决策表出口 5；状态面准入按增量阈值（a/b/d 任一，或 c 1 处＋明确状态词）；scope 收缩至升级相关章节。

# ===== 角色别名归并 =====
# 系统管理人员 ← 系统管理员（出处：20.4.4.1「只有系统管理员和项目管理员可以查看」，发送记录页面挂 20.4 系统管理菜单，
#   与 5/17 系统管理人员系统管理职责同指；跨章节归并的类推裁决见登记册 D6）
# 管理人员 ← 管理用户（出处：20.5.3 与 20.5.3.2/20.6.3 与 20.6.3.2 同章同指——「管理用户对报名信息操作后……增加短信提醒功能」）
# 其余称谓（机构/管理用户/超级管理员等）跨章节出现且无同章同指证据，分立注册为独立角色（r20/r21 等）。

def build() -> DomainModel:
    m = DomainModel(source="网数中心能力验证服务平台升级维护项目-需求分析与设计", document_scope="§3.2；§5–§18；§19–§20；排除：§1–§2（背景与目标，无状态机证据）、§3.1/§3.3–§3.7（设计与非功能要求，性能类按反例2不入状态机）、§4（架构叙述，与§3.2重复）、§20.1（需求说明综述）、§20.2（首页：通知公告new标识/常见问题/待办事项，纯展示无状态落点，按落点判定②排除）；§20.8统计分析保留在scope（20.8.1.2『进行中的项目』为R5回查佐证、20.8.3.1列表字段为属性出处）但纯查询无状态落点不入台账；平行流程差异：§19.1能力验证与§19.2测量审核为同一状态面组的平行生命周期（创建动作互异、推进落点次序互逆，登记册D5），§20.5/§20.6为两侧功能镜像章节；§19.5为纯图片无文字可定位信息（图示规则：无独有可定位文字，不立数据）；附注：目录章节号为6/7/8而正文真实章节号为19/20，source_ref一律取正文真实章节号")
    # ===== 序 1 事件台账 =====
    # —— E-XM 项目 / 项目状态（§19.1/§19.2 流程表 + §19.3 枚举；实体名取文档功能语境称谓「项目」（§19.3标题/流程表列名/项目管理），「验证项目状态」仅为§19.3状态类型类别标签；平行流程型：能力验证创建=设计方案编制、测量审核创建=新建项目，落点次序互逆，登记册 D5）——
    m.add_event(eid="e01", entity="E-XM", dimension="项目状态", action="设计方案编制", actor="策划人员", precondition="初始", consequence="待开始", source_ref="19.1方案设计阶段")
    m.add_event(eid="e02", entity="E-XM", dimension="项目状态", action="能力验证计划发布", actor="项目管理员", precondition="待开始", consequence="报名中", source_ref="19.1实施阶段")
    m.add_event(eid="e03", entity="E-XM", dimension="项目状态", action="新建项目", actor="项目管理员", precondition="初始", consequence="报名中", source_ref="20.5.1.5项目新增表单；19.2项目准备阶段")
    m.add_event(eid="e04", entity="E-XM", dimension="项目状态", action="设计方案编制", actor="策划人员", precondition="报名中", consequence="待开始", source_ref="19.2方案设计阶段")
    # e05/e06：inferred——流程表项目状态列自实施阶段中段起不再标注报名中/待开始，按§19.1/§19.2实施阶段与§19.3枚举「进行中」对应落点（§20.8.1.2「进行中的项目」统计指标佐证）；e06 原锚样品领用登记，2026-12-17 用户裁决重锚能力验证预通知：§19.2 领用登记行项目状态列空白、进行中全列未出现，预通知行（第10行）预通知状态=已发送/待确认、报名记录状态=结果待提交首现，R12 与 t05 同动作同口径
    m.add_event(eid="e05", entity="E-XM", dimension="项目状态", action="能力验证预通知", actor="项目管理员", precondition="报名中", consequence="进行中", source_ref="19.1实施阶段")
    m.add_event(eid="e06", entity="E-XM", dimension="项目状态", action="测量审核预通知", actor="项目管理员", precondition="待开始", consequence="进行中", source_ref="19.2实施阶段")
    # e07/e08：聚合级铁律（§2.4）示例——聚合级前置须为「进行中；E-BMJL.结果已提交」
    m.add_event(eid="e07", entity="E-XM", dimension="项目状态", action="编制结果报告", actor="策划人员", precondition="进行中；E-BMJL.结果已提交", consequence="报告审核中", source_ref="19.1报告编制和结果通知")
    m.add_event(eid="e08", entity="E-XM", dimension="项目状态", action="编制结果通知单", actor="策划人员", precondition="进行中；E-BMJL.结果已提交", consequence="报告审核中", source_ref="19.2报告编制和结果通知")
    # e09/e10：inferred——§19.1「项目验收总结……结束：流程的终点」/§19.2「归档阶段：文件收集，记录归档。结束：流程的终点」＋§19.3枚举「已结束」；§20.5.1.1「已结束的项目」引用佐证
    m.add_event(eid="e09", entity="E-XM", dimension="项目状态", action="项目验收总结", actor="策划人员", precondition="报告审核中", consequence="已结束", source_ref="19.1项目验收总结")
    m.add_event(eid="e10", entity="E-XM", dimension="项目状态", action="记录归档", actor="策划人员", precondition="报告审核中", consequence="已结束", source_ref="19.2归档阶段")
    # —— E-XM 项目 / 样品状态（§19.3「验证项目状态/样品状态」：待核查，已核查——项目级样品状态面。流程表样品状态列混载报名记录级值
    #    （待发样/已发样/已还样/无需还样，§19.3归「报名记录样品状态」行），2026-12-22 用户裁决（PROC-049/083）：项目上的样品与报名记录样品
    #    不是一个含义——记录级值归 E-BMJL.报名记录样品状态，本维只承载项目级两值）——
    # e11：能力验证分支项目样品出生挂 样品制备（§11样品制备人员「编制样品制备方案，执行样品制备」；§19.1方案设计阶段含样品制备方案）；
    #      19.1缴费行「待核查」为台账快照——缴费不是项目级样品状态变化的原因（2026-12-22 用户裁决 PROC-049；台账快照≠因果出生）
    m.add_event(eid="e11", entity="E-XM", dimension="样品状态", action="样品制备", actor="样品制备人员", precondition="初始", consequence="待核查", source_ref="19.1方案设计阶段；11样品制备人员")
    # e12：测量审核分支项目样品出生挂 样品领用登记（19.2领用登记行首现；出入库登记即样品进入项目）
    m.add_event(eid="e12", entity="E-XM", dimension="样品状态", action="样品领用登记", actor="样品管理员", precondition="初始", consequence="待核查", source_ref="19.2实施阶段")
    # e13：待核查→已核查，样品核查（两分支流程表同现；原 e14「待发样」为记录级值，退役）
    m.add_event(eid="e13", entity="E-XM", dimension="样品状态", action="样品核查", actor="样品制备人员", precondition="待核查", consequence="已核查", source_ref="19.1实施阶段；19.2实施阶段")
    # e14：inferred——归还样品使项目样品回流待核查（§19.4「归还样品：参加者归还样品」为独立操作；19.1结果提交行「已还样、待核查/无需还样」中的 待核查 即回流值）
    m.add_event(eid="e14", entity="E-XM", dimension="样品状态", action="归还样品", actor="能力验证参加者", precondition="已核查", consequence="待核查", source_ref="19.4能力验证参加者工作流程分析；19.1实施阶段")
    # e15：测量审核「参加者测试与结果提交，返样」行样品状态=待核查直给（19.2第13行；返样回流再核查，第14行回收行=已核查为再核查快照）
    m.add_event(eid="e15", entity="E-XM", dimension="样品状态", action="参加者测试与结果提交，返样", actor="能力验证参加者", precondition="已核查", consequence="待核查", source_ref="19.2实施阶段")
    # e16–e21 退役（2026-12-22 重构）：已发样/已还样/无需还样为记录级值迁 E-BMJL（t48/t73/t74）；结果提交→已还样 改为独立操作 归还样品（e14/e73）；
    #      结果报告回收→已核查 为台账快照（再核查复用 e13）
    # —— E-BMJL 报名记录 / 报名记录状态（§19.3枚举9值）——
    m.add_event(eid="e22", entity="E-BMJL", dimension="报名记录状态", action="报名", actor="能力验证参加者", precondition="初始；E-XM.报名中", consequence="报名待审核", source_ref="19.1实施阶段")
    # e23：受理报名同动作使E-XM.项目状态出生「报名中」，父状态门禁由本动作同批建立，不携（同动作共创建，R7①豁免）
    m.add_event(eid="e23", entity="E-BMJL", dimension="报名记录状态", action="受理用户测量审核报名", actor="项目管理员", precondition="初始", consequence="报名待审核", source_ref="19.2项目准备阶段")
    # e24：inferred——「报名待审核/已撤销」斜杠或语义，已撤销为撤销类后继态不立第二出生行，回推触发动作=撤销报名（原文未单列，动作入operations）
    m.add_event(eid="e24", entity="E-BMJL", dimension="报名记录状态", action="撤销报名", actor="能力验证参加者", precondition="报名待审核", consequence="已撤销", source_ref="19.1实施阶段")
    # e25/e26：「报名退回/成功」斜杠或语义逐值拆行，分支值=报名审核结果（通过/退回修改，§20.5.3.2命名）
    m.add_event(eid="e25", entity="E-BMJL", dimension="报名记录状态", action="报名审核", actor="项目管理员", precondition="报名待审核", consequence="报名成功", source_ref="19.1实施阶段")
    m.add_event(eid="e26", entity="E-BMJL", dimension="报名记录状态", action="报名审核", actor="项目管理员", precondition="报名待审核", consequence="报名退回", source_ref="19.1实施阶段")
    # e27：报名成功→结果待提交 的因果动作=样品发放,作业指导书发送（参加者收到样品与指导书后方可测试提交；两分支流程表结果待提交值在样品发放行仍在；
    #      预通知行的首现为台账位——2026-12-22 用户裁决 PROC-056：预通知不是结果待提交的原因，亦不以项目样品待核查为门禁）
    m.add_event(eid="e27", entity="E-BMJL", dimension="报名记录状态", action="样品发放,作业指导书发送", actor="项目管理员", precondition="报名成功", consequence="结果待提交", source_ref="19.1实施阶段；19.2实施阶段")
    m.add_event(eid="e28", entity="E-BMJL", dimension="报名记录状态", action="参加者测试与结果提交", actor="能力验证参加者", precondition="结果待提交", consequence="结果已提交", source_ref="19.1实施阶段")
    m.add_event(eid="e29", entity="E-BMJL", dimension="报名记录状态", action="参加者测试与结果提交，返样", actor="能力验证参加者", precondition="结果待提交", consequence="结果已提交", source_ref="19.2实施阶段")
    # e30：「结果已提交/结果退回修改」斜杠拆行：结果退回修改为退回类后继态，回推触发动作=结果报告回收环节的测试结果审核退回（§20.5.3.2），真实frm=结果已提交
    m.add_event(eid="e30", entity="E-BMJL", dimension="报名记录状态", action="结果报告回收", actor="项目管理员", precondition="结果已提交", consequence="结果退回修改", source_ref="19.1报告编制和结果通知")
    # e31：inferred——结果退回修改出边：退回后参加者重新提交，§19.4「提交结果报告」步骤
    m.add_event(eid="e31", entity="E-BMJL", dimension="报名记录状态", action="提交结果报告", actor="能力验证参加者", precondition="结果退回修改", consequence="结果已提交", source_ref="19.4能力验证参加者工作流程分析")
    # e32/e33：记录级（聚合级e07/e08前置携本面结果已提交）
    m.add_event(eid="e32", entity="E-BMJL", dimension="报名记录状态", action="编制结果报告", actor="策划人员", precondition="结果已提交", consequence="报告/证书审核中", source_ref="19.1报告编制和结果通知")
    m.add_event(eid="e33", entity="E-BMJL", dimension="报名记录状态", action="编制结果通知单", actor="策划人员", precondition="结果已提交", consequence="报告/证书审核中", source_ref="19.2报告编制和结果通知")
    m.add_event(eid="e34", entity="E-BMJL", dimension="报名记录状态", action="发放结果报告和证书", actor="项目管理员", precondition="报告/证书审核中", consequence="报告/证书已发布", source_ref="19.1报告编制和结果通知")
    # —— E-BMJL 报名记录 / 通知状态（§19.3枚举行「通知状态」归「报名记录状态」组；流程表列名「预通知状态」。
    #    2026-12-22 用户裁决（PROC-055/060/069/082）：通知状态是报名记录级状态面，登记册D1修订的项目级承载废止；
    #    19.1计划发布行/19.2发票开具行的「未发送」为记录创建前的聚合级台账快照，记录级出生挂报名/受理报名（同动作共创建）——
    # e35/e36：出生值未发送随报名记录创建建立
    m.add_event(eid="e35", entity="E-BMJL", dimension="通知状态", action="报名", actor="能力验证参加者", precondition="初始", consequence="未发送", source_ref="19.1实施阶段")
    m.add_event(eid="e36", entity="E-BMJL", dimension="通知状态", action="受理用户测量审核报名", actor="项目管理员", precondition="初始", consequence="未发送", source_ref="19.2项目准备阶段")
    # e37：未发送→待审核——测量审核分支通知提交审核的因果动作=作业指导书编制（策划人员编制并提请技术主管审核：§3.2审核类型含通知审核、§20.9.1.3生成审核任务）；
    #      19.2领用登记行「待审核」为台账快照位（领用登记不是通知进入审核的原因，2026-12-22 用户裁决 PROC-055：待审核的是预通知）
    m.add_event(eid="e37", entity="E-BMJL", dimension="通知状态", action="作业指导书编制", actor="策划人员", precondition="未发送", consequence="待审核", source_ref="19.2实施阶段；3.2角色权限；20.9.1.3增加任务提醒")
    # e38/e39：inferred——「待审核/退回/已审核」或语义回推审核动作（§7技术主管：审核能力验证计划邀请函或通知），动作入operations
    m.add_event(eid="e38", entity="E-BMJL", dimension="通知状态", action="审核预通知", actor="技术主管", precondition="待审核", consequence="退回", source_ref="19.2实施阶段")
    m.add_event(eid="e39", entity="E-BMJL", dimension="通知状态", action="审核预通知", actor="技术主管", precondition="待审核", consequence="已审核", source_ref="19.2实施阶段")
    # e40/e41：能力验证无审核环节直发，frm=未发送；「已发送/待确认」斜杠或语义逐值拆行（两值经 add_state_alias 声明并入「待确认」，转录层忠实照录——P2 入口归一化）
    m.add_event(eid="e40", entity="E-BMJL", dimension="通知状态", action="能力验证预通知", actor="项目管理员", precondition="未发送", consequence="已发送", source_ref="19.1实施阶段")
    m.add_event(eid="e41", entity="E-BMJL", dimension="通知状态", action="能力验证预通知", actor="项目管理员", precondition="未发送", consequence="待确认", source_ref="19.1实施阶段")
    # e42/e43：测量审核经审核后发送，frm=已审核；动作名按分支命名「测量审核预通知」（inferred：19.2第10行动作逐字沿用「能力验证预通知」，附件列为「预通知」；
    #      2026-12-22 用户裁决 PROC-060：测量审核分支为什么有能力验证预通知——文档沿用用语，按分支命名）；斜杠或语义逐值拆行（别名声明同 e40/e41）
    m.add_event(eid="e42", entity="E-BMJL", dimension="通知状态", action="测量审核预通知", actor="项目管理员", precondition="已审核", consequence="已发送", source_ref="19.2实施阶段")
    m.add_event(eid="e43", entity="E-BMJL", dimension="通知状态", action="测量审核预通知", actor="项目管理员", precondition="已审核", consequence="待确认", source_ref="19.2实施阶段")
    # e44/e45：inferred——流程表样品发放行通知状态=已确认，回推§19.4「接收能力验证计划并确认」步骤；e45覆盖「已发送/待确认」并存的系统侧现值（别名声明后与 e44 同签名，P2 归一化去重）
    m.add_event(eid="e44", entity="E-BMJL", dimension="通知状态", action="接收能力验证计划并确认", actor="能力验证参加者", precondition="待确认", consequence="已确认", source_ref="19.4能力验证参加者工作流程分析")
    m.add_event(eid="e45", entity="E-BMJL", dimension="通知状态", action="接收能力验证计划并确认", actor="能力验证参加者", precondition="已发送", consequence="已确认", source_ref="19.4能力验证参加者工作流程分析")
    # —— E-BMJL 报名记录 / 报名记录样品状态（§19.3枚举：待发样、待收样、已收样、已确认；已还样/无需还样为流程表台账推导值）——
    m.add_event(eid="e46", entity="E-BMJL", dimension="报名记录样品状态", action="报名", actor="能力验证参加者", precondition="初始", consequence="待发样", source_ref="19.1实施阶段")
    m.add_event(eid="e47", entity="E-BMJL", dimension="报名记录样品状态", action="受理用户测量审核报名", actor="项目管理员", precondition="初始", consequence="待发样", source_ref="19.2项目准备阶段")
    # e48：inferred——流程表无本面列，由§19.3枚举＋样品发放行推导（流程表「已发样」为本面 待收样 的台账用词）
    m.add_event(eid="e48", entity="E-BMJL", dimension="报名记录样品状态", action="样品发放,作业指导书发送", actor="项目管理员", precondition="待发样", consequence="待收样", source_ref="19.1实施阶段")
    m.add_event(eid="e49", entity="E-BMJL", dimension="报名记录样品状态", action="接收样品", actor="能力验证参加者", precondition="待收样", consequence="已收样", source_ref="19.4能力验证参加者工作流程分析")
    # e73/e74（eid 续号与 t73/t74 对应，保持 t50–t62 编号稳定）：2026-12-22 用户裁决（PROC-083）——还样的触发不是结果提交，而是独立操作「归还样品」（§19.4）；
    #      19.1结果提交行样品状态列「已还样、待核查/无需还样」：已还样由归还样品产生，无需还样为测试完成后无需归还的替代结局
    m.add_event(eid="e73", entity="E-BMJL", dimension="报名记录样品状态", action="归还样品", actor="能力验证参加者", precondition="已收样", consequence="已还样", source_ref="19.4能力验证参加者工作流程分析；19.1实施阶段")
    m.add_event(eid="e74", entity="E-BMJL", dimension="报名记录样品状态", action="参加者测试与结果提交", actor="能力验证参加者", precondition="已收样", consequence="无需还样", source_ref="19.1实施阶段")
    # —— E-BMJL 报名记录 / 费用状态（§19.3枚举：待缴费、已缴费）——
    m.add_event(eid="e50", entity="E-BMJL", dimension="费用状态", action="报名", actor="能力验证参加者", precondition="初始", consequence="待缴费", source_ref="19.1实施阶段")
    m.add_event(eid="e51", entity="E-BMJL", dimension="费用状态", action="受理用户测量审核报名", actor="项目管理员", precondition="初始", consequence="待缴费", source_ref="19.2项目准备阶段")
    m.add_event(eid="e52", entity="E-BMJL", dimension="费用状态", action="缴费", actor="能力验证参加者", precondition="待缴费", consequence="已缴费", source_ref="19.1实施阶段")
    # —— E-BMJL 报名记录 / 发票状态（§19.3枚举：待开票、已开票）——
    m.add_event(eid="e53", entity="E-BMJL", dimension="发票状态", action="报名", actor="能力验证参加者", precondition="初始", consequence="待开票", source_ref="19.1实施阶段")
    m.add_event(eid="e54", entity="E-BMJL", dimension="发票状态", action="受理用户测量审核报名", actor="项目管理员", precondition="初始", consequence="待开票", source_ref="19.2项目准备阶段")
    # e55：流程表费用状态列「已缴费/未缴费」两口径并列（开票不强制已缴费，登记册D9），未对费用状态设门禁
    m.add_event(eid="e55", entity="E-BMJL", dimension="发票状态", action="发票开具", actor="财务管理人员", precondition="待开票", consequence="已开票", source_ref="19.1实施阶段")
    # —— E-JFTZ 缴费通知单 / 缴费通知单状态（流程表「缴费通知单」列；§19.3无此枚举，纯台账推导值）——
    m.add_event(eid="e56", entity="E-JFTZ", dimension="缴费通知单状态", action="报名", actor="能力验证参加者", precondition="初始", consequence="未发送", source_ref="19.1实施阶段")
    m.add_event(eid="e57", entity="E-JFTZ", dimension="缴费通知单状态", action="受理用户测量审核报名", actor="项目管理员", precondition="初始", consequence="未发送", source_ref="19.2项目准备阶段")
    # 2026-12-23 用户裁决（PROC-018）：缴费通知单由项目管理员手动编制发送，并非报名审核自动触发——
    # 19.1/19.2 报名审核行「缴费通知单=已发送」是台账快照（台账快照≠因果出生）；真实出生动作
    # = 19.2 第 3 行「编制缴纳测量审核费用通知」（文件附件=缴费通知书）；19.1 无对应行，能力验证
    # 分支动作名取 §10 项目管理员通知管理职责「发送缴费通知」逐字（inferred，e75/t75）。
    m.add_event(eid="e58", entity="E-JFTZ", dimension="缴费通知单状态", action="编制缴纳测量审核费用通知", actor="项目管理员", precondition="未发送", consequence="已发送", source_ref="19.2项目准备阶段")
    m.add_event(eid="e75", entity="E-JFTZ", dimension="缴费通知单状态", action="发送缴费通知", actor="项目管理员", precondition="未发送", consequence="已发送", source_ref="10项目管理员通知管理：发送缴费通知")
    # —— E-PJ 评价 / 评价状态（无§19.3枚举；状态面准入：§20.7.1.3「项目评价状态关闭」＋退回修改「开启下一轮评价」＋§20.7.1.2评价流程，≥2处状态变化语句）——
    # e59：inferred——新建项目选择评价人员时建立评价（§20.7.1），评价状态出生待评价
    m.add_event(eid="e59", entity="E-PJ", dimension="评价状态", action="新建项目", actor="项目管理员", precondition="初始", consequence="待评价", source_ref="20.7.1项目列表")
    m.add_event(eid="e60", entity="E-PJ", dimension="评价状态", action="评价人员进行评价", actor="评价人员", precondition="待评价；E-BMJL.结果已提交", consequence="评价中", source_ref="20.7.1.2协同评价")
    m.add_event(eid="e61", entity="E-PJ", dimension="评价状态", action="结果确认", actor="评价组长", precondition="评价中", consequence="已确认", source_ref="20.7.1.3评价确认")
    # e62：自环——退回修改保存历史结果并开启下一轮评价，状态停留评价中
    m.add_event(eid="e62", entity="E-PJ", dimension="评价状态", action="退回修改", actor="评价组长", precondition="评价中", consequence="评价中", source_ref="20.7.1.3评价确认")
    # —— E-LAB 实验室 / 实验室状态（§20.3.1枚举行直给：待审核、启用、停用、退回修改；§20.4.1.1查询选项同位置作「已退回」，两口径并列）——
    m.add_event(eid="e63", entity="E-LAB", dimension="实验室状态", action="新增实验室信息", actor="机构", precondition="初始", consequence="待审核", source_ref="20.3.1实验室信息")
    # e64/e65：inferred——审核对象含「机构提交的新增或修改的实验室信息」（§20.4.1.2），修改后重新提交审核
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
    # ===== 序 2 词表 =====
    m.set_prohibition_config(config={
        "action_verbs": ["编制", "发布", "受理", "报名", "审核", "批准", "缴费", "开具", "发放", "发送", "核查", "领用", "登记", "提交", "回收", "评价", "统计", "确认", "退回", "归档", "新增", "修改", "删除", "上传", "下载", "导出", "导入", "整理", "查询", "验收", "签章"],
        "prohibit_keywords": ["不能同时为空", "不能查看和修改", "不能为大于", "不允许删除", "不可以删除", "不可被选择", "不可恢复"],
    })
    # 回写（来源序3推导动作与§20操作动词，追加去重）：撤销/启用/停用/接收/另存/退款/审批为推导与操作动词，无判别力词根（操作/处理/进行）未入；'不允许从/不可以从'经J2回喂原文无定位（§4序11零登记裁决见D7）从词表移除，'不可恢复'由b19携带source_ref定位（§3.6）；'选择'为BR-009「停用的标准库…不可被选择」的真实被禁操作动词（§20.4标准库选择）
    m.add_action_verbs(verbs=["撤销", "启用", "停用", "接收", "另存", "退款", "审批", "领用", "选择"])
    m.add_prohibit_keywords(keywords=["不可被选择"])
    # F2-C 回喂（2026-12-09）：P3 分类链需要逐字禁止词锚定 BR-017（20.5.1.3
    # 项目批量操作"才可以被选定"）——prohibit_keywords 直通 negative_test
    # 生成违例专案，否则 b17 沦为宿主 proc 断言（crud_constraint 吸收）。
    m.add_prohibit_keywords(keywords=["才可以被选定"])
    # ===== 相位脊柱（2026-12-22 用户裁决 PROC-063/069 根因修复）=====
    # 两分支流程表的项目状态列是文档自带的阶段脊柱（报名中→待开始→进行中→报告/证书审核中→
    # 已发布）；通知/样品/报名记录各列取值行数不同（19.2 通知列 5 行、样品列 2 行），列内
    # 首现秩跨列不可比——通知链被抬到 P3/P4 排到样品发放、结果提交之后。声明脊柱后表维
    # 相位=出生动作行的主维相位，同行多列同相位，行内先后由叙事钟与依赖决定。
    m.set_phase_config({"spine": ["E-XM", "项目状态"]})
    # ===== 序 3 角色（来源：§5–§18用户角色分析 ∪ §3.2角色权限；别名归并见文件头注释段）=====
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
    # 回写（来源序1：E-LAB/E-JFTZ事件推导发现新执行者，注释标来源序）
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
    # ===== 序 4 实体与状态维度 =====
    m.add_entity(id="E-XM", name="项目", desc="能力验证/测量审核业务项目，承载项目状态与样品状态两个状态面（§19.3状态类型列「验证项目状态」组；通知状态为报名记录级状态面，归E-BMJL承载——2026-12-22 用户裁决）", type="core",
                 tags=["approvable", "collaborative", "configurable", "multi-state"],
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
                      "note": {"comment": "枚举§19.3状态类型「验证项目状态」下项目状态行，states顺序=原文枚举顺序；进行中/报告审核中/已结束的出生动作见台账e05-e10注释（inferred推导）；两分支创建转换落点次序互逆为平行流程型（R12），后续推进转换均声明branch_values（登记册D5）"}},
                     {"dimension_name": "样品状态", "states": ["待核查", "已核查"],
                      "initial": "待核查", "terminal": [], "inferred": [],
                      "note": {"comment": "枚举§19.3「验证项目状态/样品状态」行：待核查，已核查——项目级样品状态面；2026-12-22 用户裁决（PROC-049）：项目上的样品与报名记录样品不是一个含义，流程表样品状态列混载的记录级值（待发样/已发样/已还样/无需还样）归 E-BMJL.报名记录样品状态承载，不入本维；出生动作=样品制备（能力验证，§11）/样品领用登记（测量审核），19.1缴费行「待核查」为台账快照；归还样品回流待核查后复用样品核查再核查（19.2回收行「已核查」为再核查快照，不立转换）"}},
                 ],
                 operations=[
                     op(name="新建项目", category="crud", expected_results=["项目新增表单提交，项目信息保存（含监督员字段）"], source_ref="20.5.1.5项目新增表单增加监督员", note=N(role=["项目管理员"], comment="新建时选择评价人员，第一个被选择的评价人员默认为评价组长（§20.7.1）；同动作建立评价（E-PJ出生，J9经t59自报同动作共创建）；测量审核分支项目状态出生挂本动作对应转换t03（2026-12-14 用户裁决重锚；状态断言由 T-003 分支用例承载，CRUD 用例分支中性不重复状态语义——2026-12-15 复盘 PROC-003）"), form_fields=["监督员(下拉框，可以为空，导出项目通知书时填充到对应位置（§20.5.1.5）)", "技术主管(项目人员信息区域，备选人有且仅有一个时默认填充（§20.5.1.6）)", "实验室负责人(项目人员信息区域，备选人有且仅有一个时默认填充（§20.5.1.6）)", "授权签字人(项目人员信息区域，备选人有且仅有一个时默认填充（§20.5.1.6）)", "子领域常用测试项(检测项目录入区域「另存常用」按钮，常用项名称文件输入框必填（§20.5.1.7）)"]),
                     op(name="设计方案编制", category="crud", expected_results=[], source_ref="19.1方案设计阶段；19.2方案设计阶段", note=N(role=["策划人员"], comment="能力验证分支为项目状态出生动作，测量审核分支为报名中→待开始推进（R12平行流程型）；对应转换 t01；t04；2026-12-17 第一性原理裁决：纯翻状态操作——翻状态断言由渲染期自关联转换元组合成（C35 禁手写），expected_results 置空")),
                     op(name="样品制备", category="crud", expected_results=[], stage_hint={"anchor_state": {"entity": "E-XM", "dimension": "项目状态", "state": "待开始"}}, source_ref="19.1方案设计阶段；11样品制备人员", note=N(role=["样品制备人员"], comment="§11样品制备人员：编制样品制备方案，执行样品制备；§19.1方案设计阶段含样品制备方案；项目级样品状态出生动作（2026-12-22 用户裁决 PROC-049：缴费不是项目级样品状态变化的原因，19.1缴费行「待核查」为台账快照）；方案设计阶段执行，锚项目待开始；对应转换 t11；纯出生句操作——出生断言由渲染期自关联转换元组合成（C35 禁手写），expected_results 置空")),
                     op(name="能力验证计划发布", category="crud", expected_results=["发布能力验证计划通知或邀请函"], stage_hint={"anchor_state": {"entity": "E-XM", "dimension": "项目状态", "state": "待开始"}}, source_ref="19.1实施阶段", note=N(role=["项目管理员"], comment="文件附件：能力验证计划通知或邀请函；19.1预通知状态列首现 未发送 为记录创建前的聚合级台账快照（通知状态为报名记录级，出生挂报名 t35——2026-12-22 裁决）；对应转换 t02；原min_phase=1（2026-12-22 退役：EO 相位由关联转换下限单源推导）迁自被清散文锚「项目状态变为报名中」(P1)")),
                     op(name="受理用户测量审核报名", category="crud", expected_results=[], source_ref="19.2项目准备阶段", note=N(role=["项目管理员"], comment="同动作共创建：通知状态随本动作建立（R6同动作拆行；2026-12-22 裁决通知状态归报名记录级）；项目状态出生已重锚新建项目（t03，2026-12-14 用户裁决：报名中与是否有用户报名无关，首行报名中为台账快照）；报名记录/缴费通知单出生见E-BMJL/E-JFTZ同名op；对应转换 t36（跨实体：E-BMJL.通知状态）；2026-12-17 第一性原理裁决：纯出生句操作——出生断言由渲染期自关联转换元组合成（C35 禁手写），expected_results 置空")),
                     op(name="任务通知书编制", category="file", expected_results=["任务通知书生成"], source_ref="19.1项目准备阶段；19.2项目准备阶段", note=N(role=["策划人员"], comment="category①file：产出任务通知书文件；无状态落点按落点判定③入operations")),
                     op(name="作业指导书编制", category="crud", expected_results=["作业指导书生成", "生成一个新的审核任务"], stage_hint={"anchor_state": {"entity": "E-BMJL", "dimension": "通知状态", "state": "未发送"}}, source_ref="19.2实施阶段；3.2角色权限；20.9.1.3增加任务提醒", note=N(role=["策划人员"], comment="产制作业指导书文件并提请预通知审核（§3.2审核类型含通知审核；§20.9.1.3「生成一个新的审核任务」逐字），兼迁移通知状态按落点判定归crud；2026-12-22 用户裁决（PROC-055）：待审核的是预通知（§7技术主管审核能力验证计划邀请函或通知），其进入审核的因果动作=本动作——19.2领用登记行「待审核」为台账快照位；对应转换 t37（跨实体：E-BMJL.通知状态）；原min_phase=1（2026-12-22 退役：EO 相位由关联转换下限单源推导）取通知状态出生后首位（未发送=P0，2026-12-22 按新维 fa 复算）")),
                     op(name="能力验证预通知", category="crud", expected_results=[], source_ref="19.1实施阶段", note=N(role=["项目管理员"], comment="文件附件：预通知、用户信息表；对应转换 t05；t40；t41（跨实体：E-BMJL.通知状态——2026-12-22 裁决通知状态为报名记录级；t27 已重锚 样品发放,作业指导书发送；测量审核分支发送动作按分支命名 测量审核预通知）；「已发送/待确认」同格同阶段，经 add_state_alias 并入「待确认」（序 6.6，P2 归一化）；2026-12-17 第一性原理裁决：纯翻状态操作——翻状态断言由渲染期自关联转换元组合成（C35 禁手写），expected_results 置空；原min_phase=2（2026-12-22 退役：EO 相位由关联转换下限单源推导）迁自被清散文锚「项目状态变为进行中」(P2，t05 进行中为表维追加秩；2026-12-22 复算，原 P2 锚「报名记录状态变为结果待提交」已随 t27 迁出)")),
                     op(name="测量审核预通知", category="crud", expected_results=[], stage_hint={"anchor_state": {"entity": "E-BMJL", "dimension": "通知状态", "state": "已审核"}}, source_ref="19.2实施阶段；20.6.2.2", note=N(inferred=True, role=["项目管理员"], comment="inferred 动作名：19.2流程表第10行动作逐字为「能力验证预通知」（文档沿用能力验证用语；附件列为「预通知」，§20.6.2.2/§20.6.3.1测量审核参加者侧亦称「预通知文件」），2026-12-22 用户裁决（PROC-060）：测量审核分支按分支命名，转录层照录原词并追加本推断动作（C33 ⑤）；对应转换 t06；t42；t43（跨实体：E-BMJL.通知状态）；anchor_state=通知已审核 为 t42/t43 的真实前置（预通知经审核后发送，2026-12-22 补）；纯翻状态操作——翻状态断言由渲染期自关联转换元组合成（C35 禁手写），expected_results 置空；原min_phase=2（2026-12-22 退役：EO 相位由关联转换下限单源推导）迁自被清散文锚「项目状态变为进行中」(P2)，实际相位由关联转换下限按测量审核视图抬至 P3（S1 linked_transition_floor，2026-12-22）")),
                     op(name="审核预通知", category="crud", expected_results=["预通知审核退回或审核通过"], source_ref="19.2实施阶段", note=N(inferred=True, role=["技术主管"], comment="inferred：'待审核/退回/已审核'或语义回推，§7技术主管审核能力验证计划邀请函或通知——审核对象=预通知（2026-12-22 用户裁决 PROC-055/069：待审核/退回/已审核均为报名记录的通知状态）；对应转换 t38；t39（跨实体：E-BMJL.通知状态）")),
                     op(name="接收能力验证计划并确认", category="crud", expected_results=[], stage_hint={"anchor_state": {"entity": "E-BMJL", "dimension": "通知状态", "state": "待确认"}}, source_ref="19.4能力验证参加者工作流程分析", note=N(role=["能力验证参加者"], comment="确认交互但迁移通知状态（§19.4接收确认→流程表已确认落点），按落点判定归crud；对应转换 t44；t45（跨实体：E-BMJL.通知状态；别名声明后与 t44 同签名，P2 归一化去重）；2026-12-22 用户裁决（PROC-082）：确认的是报名记录的通知接收，非项目级状态（登记册D1修订废止）；参加者侧确认动作；2026-12-17 第一性原理裁决：纯翻状态操作——翻状态断言由渲染期自关联转换元组合成（C35 禁手写），expected_results 置空；原min_phase=2（2026-12-22 退役：EO 相位由关联转换下限单源推导）取效果态已确认的相位（19.1第10行首现=秩2；2026-12-22 通知状态迁 E-BMJL 后按新维 fa 复算，原 P3 锚随旧维失效）")),
                     op(name="样品核查", category="crud", expected_results=[], source_ref="19.1实施阶段；19.2实施阶段", note=N(role=["样品制备人员"], comment="产出核查记录表；对应转换 t13；2026-12-17 第一性原理裁决：纯翻状态操作——翻状态断言由渲染期自关联转换元组合成（C35 禁手写），expected_results 置空；原min_phase=1（2026-12-22 退役：EO 相位由关联转换下限单源推导）迁自被清散文锚「样品状态变为已核查」(P1，2026-12-22 按项目级两值维 fa 复算；原「、待发样」为记录级值已迁出)")),
                     op(name="样品领用登记", category="crud", expected_results=[], stage_hint={"anchor_state": {"entity": "E-XM", "dimension": "项目状态", "state": "待开始"}}, source_ref="19.2实施阶段", note=N(role=["样品管理员"], comment="测量审核分支项目样品出生动作（出入库登记）；对应转换 t12（t37 通知进入审核已重锚 作业指导书编制，2026-12-22 裁决 PROC-055）；2026-12-17 第一性原理裁决：纯出生句操作——出生断言由渲染期自关联转换元组合成（C35 禁手写），expected_results 置空；原min_phase=1（2026-12-22 退役：EO 相位由关联转换下限单源推导）取锚态项目待开始的相位（19.2第7行=秩1；原 P4 锚「预通知状态变为待审核」已随 t37 迁出）")),
                     op(name="样品发放,作业指导书发送", category="crud", expected_results=[], stage_hint={"anchor_state": {"entity": "E-BMJL", "dimension": "报名记录样品状态", "state": "待发样"}}, source_ref="19.1实施阶段；19.2实施阶段", note=N(role=["项目管理员"], comment="文件附件：快递单号或者软件访问路径；对应转换 t27；t48（跨实体：E-BMJL报名记录状态 结果待提交——2026-12-22 用户裁决 PROC-056 重锚自能力验证预通知；E-BMJL报名记录样品状态 待收样）；2026-12-17 第一性原理裁决：纯翻状态操作——翻状态断言由渲染期自关联转换元组合成（C35 禁手写），expected_results 置空；原min_phase=2（2026-12-22 退役：EO 相位由关联转换下限单源推导）取效果态结果待提交的相位（2026-12-22 复算，原 P3 锚「样品状态变为已发样」为记录级值已迁出）")),
                     op(name="编制结果报告", category="crud", expected_results=["报告、结果通知生成"], source_ref="19.1报告编制和结果通知", note=N(role=["策划人员"], comment="产出报告、结果通知文件，兼迁移项目状态（流程表编制结果报告行=报告审核中），按落点判定归crud；对应转换 t07（t32挂E-BMJL同名op）；原min_phase=5（2026-12-22 退役：EO 相位由关联转换下限单源推导）迁自被清散文锚「报名记录状态变为报告/证书审核中」(P5)，2026-12-17 对账补迁——存量 anchor_state(3) 是入口状态锚，散文旧锚(5)才是效果锚"), stage_hint={"anchor_state": {"entity": "E-BMJL", "dimension": "报名记录状态", "state": "结果已提交"}}),
                     op(name="编制结果通知单", category="crud", expected_results=["结果通知单生成"], source_ref="19.2报告编制和结果通知", note=N(role=["策划人员"], comment="产出结果通知单文件，兼迁移项目状态与报名记录状态（t08/t33），按落点判定归crud；对应转换 t08；t33；原min_phase=5（2026-12-22 退役：EO 相位由关联转换下限单源推导）迁自被清散文锚「报名记录状态变为报告/证书审核中」(P5)，2026-12-17 对账补迁——存量 anchor_state(3) 是入口状态锚，散文旧锚(5)才是效果锚"), stage_hint={"anchor_state": {"entity": "E-BMJL", "dimension": "报名记录状态", "state": "结果已提交"}}),
                     op(name="技术主管审核报告", category="crud", expected_results=["报告、结果通知审核完成"], source_ref="19.1报告编制和结果通知；19.2报告编制和结果通知", note=N(role=["技术主管"], comment="无对应转换（审批动作不迁移状态面，审批链经t34的event_ref前置承载，§19.1报告编制和结果通知；§20.9.1.3任务提醒由BR承载）"), stage_hint={"anchor_state": {"entity": "E-XM", "dimension": "项目状态", "state": "报告审核中"}}),
                     op(name="授权签字人批准", category="crud", expected_results=["报告、结果通知批准"], source_ref="19.1报告编制和结果通知", note=N(role=["授权签字人"], comment="批准使用认可标识（§8）；无独立状态落点"), stage_hint={"anchor_state": {"entity": "E-XM", "dimension": "项目状态", "state": "报告审核中"}}),
                     op(name="编制证书", category="crud", expected_results=["证书生成"], source_ref="19.1报告编制和结果通知", note=N(role=["项目管理员"], comment="项目管理员编制证书项目，技术主管审核，实验室负责人批准"), stage_hint={"anchor_state": {"entity": "E-XM", "dimension": "项目状态", "state": "报告审核中"}}),
                     op(name="实验室负责人批准证书", category="crud", expected_results=["证书批准"], source_ref="19.1报告编制和结果通知", note=N(role=["实验室负责人"], comment="签发能力验证合格证书（§6）"), stage_hint={"anchor_state": {"entity": "E-XM", "dimension": "项目状态", "state": "报告审核中"}}),
                     op(name="项目验收总结", category="crud", expected_results=["记录归档"], stage_hint={"anchor_state": {"entity": "E-XM", "dimension": "项目状态", "state": "报告审核中"}}, source_ref="19.1项目验收总结", note=N(role=["策划人员"], comment="项目验收总结：策划人员进行项目总结，记录归档；原min_phase=5（2026-12-22 退役：EO 相位由关联转换下限单源推导）迁自被清散文锚「项目状态变为已结束」(P5)")),
                     op(name="记录归档", category="crud", expected_results=["文件收集，记录归档"], stage_hint={"anchor_state": {"entity": "E-XM", "dimension": "项目状态", "state": "报告审核中"}}, source_ref="19.2归档阶段", note=N(inferred=True, role=["策划人员"], comment="inferred：执行者原文未单列，对称§19.1项目验收总结推断；原min_phase=5（2026-12-22 退役：EO 相位由关联转换下限单源推导）迁自被清散文锚「项目状态变为已结束」(P5)")),
                     op(name="文件整理", category="file", expected_results=["归档任务已开启，请稍后查看", "整理完成后操作列显示查看归档按钮，可查看并补充归档信息"], source_ref="20.5.1.1文件整理；20.6.1.1文件整理", note=N(role=["项目管理员"], comment="category①file：归档清单分类整理/数字化存储；'归档任务已开启'为功能文案单句不立状态面；门禁见b12"), stage_hint={"anchor_state": {"entity": "E-XM", "dimension": "项目状态", "state": "已结束"}}),
                     op(name="机构代码导入", category="file", expected_results=["报名机构的三方代码导入成功"], source_ref="20.5.1.2机构代码导入", note=N(inferred=True, role=["项目管理员"], comment="category①file：数据文件导入；expected_results原文未述，inferred补；锚定证据：§20.5.1.2『在列表的操作列，为每条记录提供代码导入按钮』——按记录导入报名机构的三方代码，机构代码属性落E-BMJL（§20.8.3.2），记录须先经报名产生（2026-12-17 用户裁决：报名后环节）"), stage_hint={"anchor_state": {"entity": "E-BMJL", "dimension": "报名记录状态", "state": "报名成功"}}),
                     op(name="批量处理", category="ui", expected_results=["跳转到报名信息批量处理页面，集中上传结果通知单与证书并批量提交审核"], source_ref="20.5.1.3项目批量操作", note=N(role=["项目管理员"], comment="category③ui：页面跳转入口；上传结果通知单/上传证书按钮按处理内容与上传状态显隐；锚定证据：上传对象=结果通知单与证书（编制结果报告/编制结果通知单产出、报告/证书审核中环节批量提交审核），报名信息批量处理页按记录操作（2026-12-17 用户裁决：结果环节）"), stage_hint={"anchor_state": {"entity": "E-BMJL", "dimension": "报名记录状态", "state": "报告/证书审核中"}}),
                     op(name="消息发送", category="session", expected_results=["消息按选择的方式进行发送"], source_ref="20.5.1.4优化消息发送功能；20.6.1.2优化消息发送功能", note=N(role=["项目管理员"], comment="category②session：交互式发送；接收人规则见b06；发送记录落E-XXJL"), stage_hint={"anchor_state": {"entity": "E-XM", "dimension": "项目状态", "state": "待开始"}}),
                     op(name="另存常用", category="config", expected_results=["常用项数据保存，常用下拉列表可选用"], source_ref="20.5.1.7；20.6.1.5；20.7.1.1", note=N(role=["项目管理员", "评价组长"], comment="category④config：常用子领域测试项组合配置；§20.5.1.7『在项目新建页面…检测项目录入区域「新增」按钮后增加「另存常用」按钮』——按钮宿主=新建项目表单，确属创建期，缺省锚宿主创建态成立（A9 处置②，2026-12-17 裁决）")),
                     op(name="查询项目", category="query", expected_results=["项目列表分页展示"], source_ref="20.5.1项目管理", note=N(role=["项目管理员"], comment="列表查询")),
                     op(name="导出项目通知书", category="file", expected_results=["导出项目通知书，监督员字段填充到对应位置"], source_ref="20.5.1.5项目新增表单增加监督员", note=N(role=["项目管理员"], comment="category①file；导出对象=项目通知书（任务通知书，§19.1 row1/§19.2 row6 文件附件），导出需通知书已编制；锚项目首个已声明状态待开始（§19.1 row2，晚于通知书编制行 row1，2026-12-17 A9 裁决）"), stage_hint={"anchor_state": {"entity": "E-XM", "dimension": "项目状态", "state": "待开始"}}),
                 ])
    m.add_entity(id="E-BMJL", name="报名记录", desc="参加者报名形成的业务记录，承载报名记录状态、报名记录样品状态、通知状态、费用状态、发票状态五个状态面（§19.3报名记录状态组含通知状态行；2026-12-22 用户裁决通知状态归报名记录级，登记册D1修订的项目级承载废止）", type="core",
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
                     {"dimension_name": "报名记录样品状态", "states": ["待发样", "待收样", "已收样", "已确认", "已还样", "无需还样"],
                      "initial": "待发样", "terminal": ["已还样", "无需还样"], "inferred": ["已还样", "无需还样"],
                      "note": {"comment": "枚举§19.3报名记录样品状态行（待发样、待收样、已收样、已确认）；已还样/无需还样为§19.1结果提交行样品状态列台账推导值（inferred，成对标注：note即依据）——2026-12-22 用户裁决（PROC-083）：还样是独立操作「归还样品」（§19.4），已还样由其产生，无需还样随结果提交；已确认为孤岛——回查§19.3/§19.4，接收样品语句止于已收样，无样品确认语句，不立事件"}},
                     {"dimension_name": "通知状态", "states": ["未发送", "待确认", "待审核", "退回", "已审核", "已批准", "已发送", "已确认"],
                      "initial": "未发送", "terminal": ["已确认"], "inferred": ["已发送", "已确认"],
                      "note": {"comment": "枚举§19.3「报名记录状态/通知状态」行——报名记录级状态面（2026-12-22 用户裁决：通知状态归报名记录，登记册D1修订的项目级承载废止），流程表列名「预通知状态」；出生值未发送随报名记录创建（报名/受理用户测量审核报名），19.1计划发布行与19.2发票开具行的「未发送」为记录创建前的聚合级台账快照；已发送/已确认为流程表台账推导值；已批准为孤岛——回查§19.3枚举与§6实验室负责人'批准能力验证计划邀请函或通知'职责，无流程表落点语句，不立事件；「已发送」经 add_state_alias 声明并入「待确认」（转录照录、P2 归一化，见序 6.6）", "ambiguity": "参加者侧确认动作名沿用§19.4「接收能力验证计划并确认」，测量审核分支原文未另名（§19.5为图片），两分支共用同一动作"}},
                     {"dimension_name": "费用状态", "states": ["待缴费", "已缴费"],
                      "initial": "待缴费", "terminal": ["已缴费"], "inferred": [],
                      "note": {"comment": "枚举§19.3费用状态行；多次付款（§20.5.2.1）不重复迁移本面；退款更新金额属性不改本面（§20.10.2.3）"}},
                     {"dimension_name": "发票状态", "states": ["待开票", "已开票"],
                      "initial": "待开票", "terminal": ["已开票"], "inferred": [],
                      "note": {"comment": "枚举§19.3发票状态行；发票分批上传（§20.10.2.2）为UI入口，同一落点"}},
                 ],
                 operations=[
                     op(name="报名", category="crud", expected_results=["报名记录创建"], source_ref="19.1实施阶段", note=N(role=["能力验证参加者"], comment="文件附件：报名表；跨主体门禁E-XM.报名中/E-LAB.启用（§20.3.1）；同动作共创建五面：报名记录状态/报名记录样品状态/通知状态/费用状态/发票状态（t22/t46/t35/t50/t53，R7①同动作共创建免携）")),
                     op(name="受理用户测量审核报名", category="crud", expected_results=["报名记录创建"], source_ref="19.2项目准备阶段", note=N(role=["项目管理员"], comment="同动作共创建：报名记录/缴费通知单/通知状态随本动作建立（t23/t36/t47/t51/t54/t57）；项目状态出生已重锚 新建项目/t03（2026-12-14 裁决：首行报名中为台账快照非本动作结果）；对应转换 t23；t36；t47；t51；t54；t57")),
                     op(name="报名审核", category="crud", expected_results=["报名成功或报名退回"], source_ref="19.1实施阶段；20.5.3.2操作节点增加用户短信通知", note=N(role=["项目管理员"], comment="分支值=报名审核结果（通过/退回修改）；对应转换 t25；t26（2026-12-23 用户裁决：缴费通知单由项目管理员手动编制发送，非报名审核自动触发——原关联 t58 已重锚 编制缴纳测量审核费用通知/发送缴费通知）")),
                     op(name="撤销报名", category="crud", expected_results=[], source_ref="19.1实施阶段", note=N(inferred=True, role=["能力验证参加者"], comment="inferred：'报名待审核/已撤销'斜杠回推撤销动作，原文未单列动作名；2026-12-17 第一性原理裁决：纯翻状态操作——翻状态断言由渲染期自关联转换元组合成（C35 禁手写），expected_results 置空")),
                     op(name="编制缴纳测量审核费用通知", category="crud", expected_results=["缴费通知书生成"], stage_hint={"anchor_state": {"entity": "E-BMJL", "dimension": "报名记录状态", "state": "报名成功"}}, source_ref="19.2项目准备阶段", note=N(role=["项目管理员"], comment="产出缴费通知书文件（19.2第3行文件附件列）并迁移缴费通知单状态（t58，跨实体：E-JFTZ），按落点判定归crud；2026-12-23 用户裁决（PROC-018）：缴费通知单由项目管理员手动编制发送，并非报名审核自动触发——19.2报名审核行「缴费通知单=已发送」为台账快照（台账快照≠因果出生）；anchor_state=报名成功 为本动作入口态（19.2第3行紧随报名审核行，通知只发给审核通过的报名记录）")),
                     op(name="发送缴费通知", category="crud", expected_results=["缴费通知书生成"], stage_hint={"anchor_state": {"entity": "E-BMJL", "dimension": "报名记录状态", "state": "报名成功"}}, source_ref="10项目管理员通知管理：发送缴费通知；19.1实施阶段", note=N(inferred=True, role=["项目管理员"], comment="inferred 动作名：19.1流程表无缴费通知单编制/发送行（报名审核行缴费通知单=已发送为台账快照），动作名取§10项目管理员通知管理「发送缴费通知」逐字；2026-12-23 用户裁决（PROC-018/038）：缴费通知单为手动发送，非报名审核自动触发；测量审核分支对应动作 编制缴纳测量审核费用通知（19.2第3行）；expected_results inferred（缴费通知书随发送生成，对称19.2第3行文件附件列）；anchor_state=报名成功 为本动作入口态；对应转换 t75（跨实体：E-JFTZ缴费通知单状态）")),
                     op(name="缴费", category="crud", expected_results=[], source_ref="19.1实施阶段；19.2实施阶段", note=N(role=["能力验证参加者"], comment="参加者根据要求进行缴费以确认参与（§19.4）；2026-12-17 第一性原理裁决：纯翻状态操作——翻状态断言由渲染期自关联转换元组合成（C35 禁手写），expected_results 置空；原min_phase=1（2026-12-22 退役：EO 相位由关联转换下限单源推导）迁自被清散文锚「费用状态变为已缴费」(P1)")),
                     op(name="上传付款单", category="file", expected_results=["付款录入表单提交，多次付款记录保存（不对付款金额进行校验限制）"], source_ref="20.5.2.1；20.6.2.1", note=N(role=["能力验证参加者"], comment="category①file；表单字段：支付方式/支付账户名称/汇款金额/付款底单/付款项目/备注"), stage_hint={"anchor_state": {"entity": "E-BMJL", "dimension": "报名记录状态", "state": "报名成功"}}),
                     op(name="发票开具", category="crud", expected_results=[], source_ref="19.1实施阶段；20.10.2.2修改发票上传功能", note=N(role=["财务管理人员"], comment="UI入口为发票上传（§20.10.2.2支持多次分批上传），同一落点；开票时间取最后一次开票时间；2026-12-17 第一性原理裁决：纯翻状态操作——翻状态断言由渲染期自关联转换元组合成（C35 禁手写），expected_results 置空；原min_phase=1（2026-12-22 退役：EO 相位由关联转换下限单源推导）迁自被清散文锚「发票状态变为已开票」(P1)")),
                     op(name="参加者测试与结果提交", category="crud", expected_results=[], stage_hint={"anchor_state": {"entity": "E-BMJL", "dimension": "报名记录状态", "state": "结果待提交"}}, source_ref="19.1实施阶段", note=N(role=["能力验证参加者"], comment="文件附件：测试结果，报名表盖章版；对应转换 t28；t74（无需还样，本实体记录级）；2026-12-17 第一性原理裁决：纯翻状态操作——翻状态断言由渲染期自关联转换元组合成（C35 禁手写），expected_results 置空；原min_phase=4（2026-12-22 退役：EO 相位由关联转换下限单源推导）取效果态最大相位（结果已提交 P3、无需还样 P4 叙述维；2026-12-22 复算，原「样品状态变为已还样」项目级锚已退役）")),
                     op(name="参加者测试与结果提交，返样", category="crud", expected_results=[], stage_hint={"anchor_state": {"entity": "E-BMJL", "dimension": "报名记录状态", "state": "结果待提交"}}, source_ref="19.2实施阶段", note=N(role=["能力验证参加者"], comment="测量审核动作逐字含'，返样'，与能力验证拆行；对应转换 t29；t15（跨实体：E-XM项目样品状态回流待核查）；2026-12-17 第一性原理裁决：纯翻状态操作——翻状态断言由渲染期自关联转换元组合成（C35 禁手写），原手写句「样品返样待核查」清除，expected_results 置空；anchor_state=结果待提交 为 t29 的真实前置（2026-12-22 补：无锚时 Given 落记录创建态 报名待审核，与能力验证侧同构）；原min_phase=3（2026-12-22 退役：EO 相位由关联转换下限单源推导）迁自被清散文锚「报名记录状态变为结果已提交」(P3)")),
                     op(name="结果报告回收", category="crud", expected_results=["结果已提交或结果退回修改"], source_ref="19.1报告编制和结果通知；19.2报告编制和结果通知", note=N(role=["项目管理员"], comment="接收参加者提交的结果报告（§10物品管理）；19.2回收行样品状态=已核查为归还样品再核查的台账快照（再核查复用样品核查 t13），不立转换（2026-12-22）"), stage_hint={"anchor_state": {"entity": "E-BMJL", "dimension": "报名记录状态", "state": "结果已提交"}}),
                     op(name="提交结果报告", category="crud", expected_results=["结果报告重新提交"], stage_hint={"anchor_state": {"entity": "E-BMJL", "dimension": "报名记录状态", "state": "结果退回修改"}}, source_ref="19.4能力验证参加者工作流程分析", note=N(inferred=True, role=["能力验证参加者"], comment="inferred：结果退回修改出边回推重新提交动作；原min_phase=3（2026-12-22 退役：EO 相位由关联转换下限单源推导）迁自被清散文锚「报名记录状态变为结果已提交」(P3)")),
                     op(name="发放结果报告和证书", category="crud", expected_results=[], stage_hint={"anchor_state": {"entity": "E-BMJL", "dimension": "报名记录状态", "state": "报告/证书审核中"}}, source_ref="19.1报告编制和结果通知；19.2报告编制和结果通知", note=N(role=["项目管理员"], comment="审批链前置经event_ref承载；2026-12-17 第一性原理裁决：纯翻状态操作——翻状态断言由渲染期自关联转换元组合成（C35 禁手写），expected_results 置空；原min_phase=6（2026-12-22 退役：EO 相位由关联转换下限单源推导）迁自被清散文锚「报名记录状态变为报告/证书已发布」(P6)")),
                     op(name="接收样品", category="crud", expected_results=[], source_ref="19.4能力验证参加者工作流程分析", note=N(role=["能力验证参加者"], comment="逐字：接收样品：参加者接收样品；2026-12-17 第一性原理裁决：纯翻状态操作——翻状态断言由渲染期自关联转换元组合成（C35 禁手写），expected_results 置空；原min_phase=2（2026-12-22 退役：EO 相位由关联转换下限单源推导）迁自被清散文锚「报名记录样品状态变为已收样」(P2)")),
                     op(name="归还样品", category="crud", expected_results=[], stage_hint={"anchor_state": {"entity": "E-BMJL", "dimension": "报名记录样品状态", "state": "已收样"}}, source_ref="19.4能力验证参加者工作流程分析", note=N(inferred=True, role=["能力验证参加者"], comment="§19.4逐字「归还样品：参加者归还样品」——独立于结果提交的还样操作（2026-12-22 用户裁决 PROC-083：还样的触发不是结果提交）；同动作双落点：记录级 t73（已收样→已还样）、项目级 t14（跨实体：E-XM.样品状态 已核查→待核查回流再核查）；纯翻状态操作——翻状态断言由渲染期自关联转换元组合成（C35 禁手写），expected_results 置空；原min_phase=3（2026-12-22 退役：EO 相位由关联转换下限单源推导）取效果态已还样的叙述维相位")),
                     op(name="下载预通知文件", category="file", expected_results=["预通知文件下载"], source_ref="20.5.2.2；20.5.3.1；20.6.2.2；20.6.3.1", note=N(role=["能力验证参加者"], comment="category①file；文件下载Tab下预通知文件下载"), stage_hint={"anchor_state": {"entity": "E-BMJL", "dimension": "报名记录状态", "state": "报名成功"}}),
                     op(name="修改财务备注", category="crud", expected_results=["财务备注保存"], source_ref="20.10.2.1项目列表增加财务备注字段", note=N(role=["财务管理人员"], comment="不改状态crud")),
                 ])
    m.add_entity(id="E-JFTZ", name="缴费通知单", desc="报名时同批创建的缴费通知单据，承载发送状态（§19.1/§19.2流程表缴费通知单列）", type="core",
                 tags=["collaborative"],
                 attributes=[],
                 state_dimensions=[
                     {"dimension_name": "缴费通知单状态", "states": ["未发送", "已发送"],
                      "initial": "未发送", "terminal": ["已发送"],
                      "inferred": ["未发送", "已发送"],
                      "note": {"comment": "§19.3无此枚举行，流程表'缴费通知单'列台账推导值（inferred，成对标注：note即依据）；已发送由项目管理员手动编制/发送产生（19.2第3行 编制缴纳测量审核费用通知；能力验证分支推断动作 发送缴费通知），报名审核行「已发送」为台账快照（2026-12-23 用户裁决）"}},
                 ],
                 operations=[])
    m.add_entity(id="E-PJ", name="评价", desc="项目评价任务，新建项目选择评价人员时建立，承载评价状态（§20.7项目评价）", type="core",
                 tags=["approvable", "collaborative"],
                 attributes=[
                     attr(name="及格分", desc="评价确认页面录入，跟随其他结果一起记录到系统（§20.7.1.3）"),
                 ],
                 state_dimensions=[
                     {"dimension_name": "评价状态", "states": ["待评价", "评价中", "已确认"],
                      "initial": "待评价", "terminal": ["已确认"],
                      "inferred": ["待评价", "评价中", "已确认"],
                      "note": {"comment": "语义命名成对标注——待评价（依据：评价任务建立后未开始评价）；评价中（依据：§20.7.1.2评价人员进行评价）；已确认（依据：§20.7.1.3确认后'项目评价状态关闭'）；状态面准入依据≥2处状态变化语句（§20.7.1.2/§20.7.1.3确认与退回修改开启下一轮）；2026-12-17 用户裁决：评价状态为E-PJ子状态维度（次级状态面，与主生命周期项目状态平行，同样品状态/预通知状态——流程表无评价状态列，唯一状态语句『项目评价状态关闭』§20.7.1.3主语是项目评价状态而非项目状态）；其迁移由业务动作承载，非UI事件"}},
                 ],
                 operations=[
                     op(name="评价", category="crud", expected_results=["评价人员进行评价", "评价人员输入或调整评价分数并提交，保存个人评价结果"], source_ref="20.7.1.2协同评价", note=N(role=["评价人员"], comment="评价人员只能对自己的评价结果进行修改（b11）；2026-12-17 用户裁决：评价状态是E-PJ子状态维度，进入评价中的触发是业务动作评价人员进行评价（流程表行动作，报告编制和结果通知阶段），非UI事件、非提交个人评价结果——提交仅保存个人评价结果，评价状态保持评价中直至组长结果确认关闭（§20.7.1.3『项目评价状态关闭』）；原min_phase=4（2026-12-22 退役：EO 相位由关联转换下限单源推导）迁自被清散文锚「评价状态变为评价中」(P4，案发句截留自 v2 手术)")),
                     op(name="结果确认", category="crud", expected_results=["确认后将当前结果正式提交为项目的最终评价结果，项目评价状态关闭"], source_ref="20.7.1.3评价确认", note=N(role=["评价组长"], comment="新建项目时第一个被选择的评价人员默认做为评价组长")),
                     op(name="退回修改", category="crud", expected_results=["当前评价结果保存为历史结果，并开启下一轮评价"], source_ref="20.7.1.3评价确认", note=N(role=["评价组长"], comment="自环：状态停留评价中")),
                     op(name="完善测试项目及评价细则", category="crud", expected_results=["完善后的测试项目数据保存"], source_ref="20.7.1.1测试项目、评价细则完善", note=N(role=["评价组长"], comment="无对应转换（评价前完善不迁移评价状态，作为t60的event_ref前置来源，§20.7.1.1）")),
                     op(name="调整细则", category="ui", expected_results=["打开评价细节完善页面，配置完成后回到本页面将会刷新本页面数据"], source_ref="20.7.1.3评价确认", note=N(role=["评价组长"], comment="category③ui；§20.7.1.3 功能区按钮（确认/保存历史/调整细则/退回修改同区），宿主=评价结果确认页面（经结果确认按钮进入，e61 前置评价中）；锚评价中（2026-12-17 A9 裁决）"), stage_hint={"anchor_state": {"entity": "E-PJ", "dimension": "评价状态", "state": "评价中"}}),
                     op(name="保存历史", category="file", expected_results=["将当前评价结果保存为历史结果"], source_ref="20.7.1.3评价确认", note=N(role=["评价组长"], comment="category①file；§20.7.1.3 功能区按钮（与调整细则/退回修改同区），宿主=评价结果确认页面，确认前保存当前评价结果；锚评价中（2026-12-17 A9 裁决）"), stage_hint={"anchor_state": {"entity": "E-PJ", "dimension": "评价状态", "state": "评价中"}}),
                     op(name="导出评价结果", category="file", expected_results=["下载评价结果"], source_ref="20.7.1.4评价结果导出", note=N(role=["评价人员"], comment="category①file；§20.7.1.3『确认后将当前结果正式提交为项目的最终评价结果』——最终评价结果落已确认（e61），§20.7.1.4 导出紧跟其后；锚已确认（2026-12-17 A9 裁决）"), stage_hint={"anchor_state": {"entity": "E-PJ", "dimension": "评价状态", "state": "已确认"}}),
                     op(name="对评价进行统计", category="file", expected_results=["生成评价统计表"], source_ref="19.1报告编制和结果通知", note=N(inferred=True, role=["统计人员", "评价人员"], comment="category①file；inferred：expected_results原文未述；与统计人员合作（§13）；统计人员无独立状态转换职责（C22理由注记）：评价状态迁移由评价人员（t60）与评价组长（t61/t62）承载，统计为纯文件产出")),
                 ])
    m.add_entity(id="E-LAB", name="实验室", desc="参加机构实验室信息，新增状态字段需经管理用户审核通过后方可用于项目报名（§20.3.1/§20.4.1）", type="core", tags=["approvable", "collaborative", "foundation"],  # +foundation：§20.4.1实验室管理=系统管理前置（desc自声明审核通过方可用于报名）；2026-12-15 用户裁决：生命周期整带前置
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
                     op(name="新增实验室信息", category="crud", expected_results=["实验室信息创建"], source_ref="20.3.1实验室信息", note=N(role=["机构"], comment="机构提交后需经管理用户审核（b10）")),
                     op(name="修改实验室信息", category="crud", expected_results=["修改提交后重新进入审核"], source_ref="20.4.1.3实验室修改", note=N(role=["机构"], comment="审核对象含机构提交的新增或修改的实验室信息（§20.4.1.2）；对应转换 t64；t65")),
                     op(name="实验室审核", category="crud", expected_results=["审核通过时为当前数据生成该数据的快照记录"], source_ref="20.4.1.2实验室审核", note=N(role=["管理用户"], comment="分支值=实验室审核结果（通过/退回修改）；退回修改必须填写审核意见（b18）；对应转换 t66；t67；原min_phase=1（2026-12-22 退役：EO 相位由关联转换下限单源推导）迁自被清散文锚「实验室状态变更为启用」(P1，与「变更为退回修改」P1 并列 max，v3 变更为盲区补刀句)")),
                     op(name="停用实验室", category="crud", expected_results=[], source_ref="20.4.1.1实验室列表与查询", note=N(role=["管理用户"], comment="停用按钮对启用状态记录显示；2026-12-17 第一性原理裁决：纯翻状态操作——翻状态断言由渲染期自关联转换元组合成（C35 禁手写），expected_results 置空；原min_phase=2（2026-12-22 退役：EO 相位由关联转换下限单源推导）迁自被清散文锚「实验室状态变为停用」(P2)")),
                     op(name="启用实验室", category="crud", expected_results=[], source_ref="20.4.1.1实验室列表与查询", note=N(role=["管理用户"], comment="启用按钮对停用状态记录显示；2026-12-17 第一性原理裁决：纯翻状态操作——翻状态断言由渲染期自关联转换元组合成（C35 禁手写），expected_results 置空；原min_phase=1（2026-12-22 退役：EO 相位由关联转换下限单源推导）迁自被清散文锚「实验室状态变为启用」(P1)")),
                     op(name="查询实验室", category="query", expected_results=["实验室列表分页展示"], source_ref="20.4.1.1实验室列表与查询", note=N(role=["管理用户"], comment="支持实验室编号/名称模糊查询与状态精确匹配")),
                 ])
    m.add_entity(id="E-BZ", name="标准库", desc="完整的、可被引用的标准集合基础数据（§20.4.2标准库管理核心概念）", type="managed", tags=["foundation"],  # §20.4.2标准库管理=系统管理基础数据；2026-12-15 用户裁决：生命周期整带前置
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
                     op(name="停用标准库", category="crud", expected_results=["确认后状态立即改变，列表刷新"], source_ref="20.4.2.5停用/启用标准库", note=N(role=["超级管理员"], comment="对启用状态的标准库显示停用按钮；对应转换 t71")),
                     op(name="启用标准库", category="crud", expected_results=["确认后状态立即改变，列表刷新"], source_ref="20.4.2.5停用/启用标准库", note=N(role=["超级管理员"], comment="对停用状态的标准库显示启用按钮；对应转换 t72")),
                     op(name="管理测试项", category="ui", expected_results=["进入该标准库的专属测试项管理界面"], source_ref="20.4.2.6进入测试项管理界面", note=N(role=["超级管理员"], comment="category③ui：页面跳转或新标签页；§20.4.2.6 从标准库列表操作列导航，对象=已创建标准库；锚启用（e70 新增标准库出生态，2026-12-17 A9 裁决；停用库管理无证据）"), stage_hint={"anchor_state": {"entity": "E-BZ", "dimension": "标准库状态", "state": "启用"}}),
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
                     op(name="导出缴费信息", category="file", expected_results=["导出符合筛选条件的所有数据"], source_ref="20.10.1缴费信息查询与管理", note=N(role=["财务管理人员"], comment="category①file；§20.10.1 列表数据=缴费/付款/发票记录（E-JFJL 无状态面）；锚费用状态=已缴费（缴费发生标志 t52，记录已存在，2026-12-17 A9 裁决）"), stage_hint={"anchor_state": {"entity": "E-BMJL", "dimension": "费用状态", "state": "已缴费"}}),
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
                     op(name="导出审批流程列表", category="file", expected_results=["导出满足当前查询条件的数据"], source_ref="20.9.1.5审批流程列表导出", note=N(inferred=True, role=["技术主管", "授权签字人", "实验室负责人"], comment="category①file；inferred：角色推断同上；§20.9.1.1 审核任务由表单/审核动作生成，指向报名记录的报告/结果通知单/证书审批件（§20.9.1.3）；锚项目状态=报告审核中（审批链环节，与技术主管审核报告 stage_hint 一致，2026-12-17 A9 裁决）"), stage_hint={"anchor_state": {"entity": "E-XM", "dimension": "项目状态", "state": "报告审核中"}}),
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
    # ===== 序 5 结构关系（四元判定首条命中，判定级次自报「判定(x)：」）=====
    m.add_structural(frm="E-XM", to="E-BMJL", relation_type="composition", cardinality="1:N", ownership_dimension="business_ownership",
                     desc="项目为报名记录的业务归属容器，项目进入报名中后开启报名记录创建（§19.1流程表报名行；§19.3报名记录状态组独立于项目状态组）", confidence="high",
                     note={"comment": "判定(c)：E-BMJL有独立创建流程（报名）且为core流程实体（type=core，有dependent E-JFTZ同动作共创建）；management_dimension复核：业务归属维度=报名记录状态，容器状态面=E-XM.项目状态（报名中开启创建）"})
    m.add_structural(frm="E-BMJL", to="E-JFTZ", relation_type="composition", cardinality="1:1", ownership_dimension="business_ownership",
                     desc="每条报名记录同动作共创建一条缴费通知单（§19.1/§19.2流程表报名行缴费通知单=未发送）", confidence="high",
                     note={"comment": "判定(b)：E-JFTZ无独立创建，报名/受理报名创建E-BMJL时自动入initial，每条报名记录必有缴费通知单；判定(b)且1:1已复核'每条A必有B'（同动作共创建成立）；management_dimension复核：缴费通知单状态，创建行编码义务见t56/t57（R7①同动作共创建自报）"})
    m.add_structural(frm="E-XM", to="E-PJ", relation_type="reference", cardinality="1:1", ownership_dimension="configuration_source",
                     desc="新建项目时选择评价人员即建立项目评价，评价组长对最终结果进行确认（§20.7.1）", confidence="medium",
                     note={"comment": "判定(d)：C17回喂改判——E-PJ存在创建转换t59（frm=None，无指向A的state_ref前置）落入独立创建分支，机械四元判定不满足(b)/(c)；共创建语义（评价随新建项目同批建立，每项目一评价）由t59 note「同动作共创建」与序10因果承载，归属引用按(d) reference+configuration_source；management_dimension复核：评价状态"})
    m.add_structural(frm="E-LAB", to="E-BMJL", relation_type="reference", cardinality="1:N", ownership_dimension="configuration_source",
                     desc="报名记录归属实验室，实验室信息经审核启用后方可用于项目报名（§20.3.1；§20.8.3.2报名信息统计列实验室名称/统一社会信用代码）", confidence="high",
                     note={"comment": "判定(d)：E-BMJL有独立创建流程且实验室非其配置/模板来源，为归属引用；management_dimension复核：实验室状态（启用为报名门禁，镜像XC由框架自t22前置补）"})
    m.add_structural(frm="E-BZ", to="E-CS", relation_type="reference", cardinality="1:N", ownership_dimension="configuration_source",
                     desc="标准库为测试项的挂接来源，子领域测试项选择数据来源于标准库（§20.4.2.6管理测试项；§20.4.3）", confidence="high",
                     note={"comment": "判定(d)：E-CS有独立创建流程（新增测试项）且非core不满足(c)；语义为包含关系，机械判定按四元首条命中(d)；management_dimension复核：标准库状态（停用不可被选择，b09）"})
    m.add_structural(frm="E-BMJL", to="E-JFJL", relation_type="reference", cardinality="1:N", ownership_dimension="configuration_source",
                     desc="缴费记录按报名编号归属报名记录，关联项目=报名编号（§20.10.2.3；§20.5.2.1付款项目字段内容为当前报名编号）", confidence="medium",
                     note={"comment": "判定(d)：E-JFJL有独立创建流程（上传付款单）且可能永不创建（未缴费无记录），inferred；management_dimension复核：无状态面，金额属性维度"})
    m.add_structural(frm="E-BMJL", to="E-TASK", relation_type="reference", cardinality="1:N", ownership_dimension="configuration_source",
                     desc="审核任务由表单或审核动作生成，指向报名记录的报告/结果通知单/证书审批件（§20.9.1.1/§20.9.1.3）", confidence="medium",
                     note={"comment": "判定(d)：E-TASK由流程事件生成且可能永不创建，inferred；management_dimension复核：无状态面（任务审批状态未枚举，状态面准入不立）"})
    # ===== 序 6 分支维度（三型注①②③于evidence，格式见§5.4）=====
    m.add_branch_dimension(dimension="项目类型", entity="E-XM", values=["能力验证", "测量审核"],
                           impact_scope="E-XM.项目状态与E-XM.样品状态生命周期、报名/实施/报告通知全链：两分支创建转换落点次序互逆（能力验证先方案设计后报名，测量审核先受理报名后方案设计），各分支推进转换均声明branch_values（R12平行流程型，登记册D5）",
                           evidence="③隐式分支：§19.1能力验证提供者流程与§19.2测量审核提供者流程平行流程表；§19.3项目状态分析两表；§20.5/§20.6功能镜像模块；§20.8.3.1项目类型下拉选项：能力验证、测量审核",
                           branches=[{"value": "能力验证", "target_transition": "设计方案编制转换（初始变为待开始）"}, {"value": "测量审核", "target_transition": "新建项目转换（初始变为报名中）"}])
    m.add_branch_dimension(dimension="报名审核结果", entity="E-BMJL", values=["通过", "退回修改"],
                           impact_scope="E-BMJL.报名记录状态路径分立：通过→报名成功（缴费/发票/预通知/结果链），退回修改→报名退回（无出边孤岛）",
                           evidence="②运行时选择型：§20.5.3.2操作节点命名通过/退回修改两情形；§19.1/§19.2流程表报名审核行'报名退回/成功'斜杠或语义",
                           branches=[{"value": "通过", "target_transition": "报名审核转换（报名待审核→报名成功）"}, {"value": "退回修改", "target_transition": "报名审核转换（报名待审核→报名退回）"}])
    m.add_branch_dimension(dimension="实验室审核结果", entity="E-LAB", values=["通过", "退回修改"],
                           impact_scope="E-LAB.实验室状态路径分立：通过→启用（方可用于项目报名），退回修改→机构修改后重新提交",
                           evidence="②运行时选择型：§20.4.1.2审核结果单选框明示通过/退回修改两选项及各自状态落点",
                           branches=[{"value": "通过", "target_transition": "实验室审核转换（待审核→启用）"}, {"value": "退回修改", "target_transition": "实验室审核转换（待审核→退回修改）"}])
    m.add_branch_dimension(dimension="评分方式", entity="E-PJ", values=["分值", "权重"],
                           impact_scope="转换结果：不影响评价状态路径（待评价→评价中→已确认同径），仅改变计分口径与成绩统计——评价录入按测试项分值或权重加权，最终得分与b15成绩区间统计口径随之差异（登记册D8）；纯计算型：评分方式不在transitions层分立（R12结果差异型共用t60，不携branch_values/traits）",
                           evidence="②运行时选择型：§20.7.1'调整评价功能，支持分值和权重两种评价方式'；§20.7.1.1项目信息展示区与§20.7.1.2评价页面均含'评分方式'字段；R4②明示计分口径维度禁止降为属性",
                           branches=[{"value": "分值", "target_transition": "评价转换（评价人员进行评价，按分值录入累加）"}, {"value": "权重", "target_transition": "评价转换（评价人员进行评价，按权重加权）"}])
    # ===== 序 6.5 流程表行事实（first-appearance 相位推导的单一事实源）=====
    # §19.1 能力验证提供者流程 / §19.2 测量审核提供者流程（MinerU markdown 逐格转录）。
    # 列映射：项目状态→E-XM.项目状态；样品状态→E-XM.样品状态；预通知状态→E-XM.预通知状态；
    # 报名记录状态→E-BMJL.报名记录状态；缴费通知单→E-JFTZ.缴费通知单状态；
    # 费用状态→E-BMJL.费用状态；发票状态→E-BMJL.发票状态（E-PJ/E-LAB/E-BZ/
    # E-BMJL.报名记录样品状态为叙述型维度，无表格列，P2 走动作步骤 fa）。
    # 转录约定：values 只记该行新出现的取值（to 态+初态出生行），from 态与
    # 上行延续值不重复记；斜杠/顿号分隔格逐值拆分；推断动作放 actions 并在
    # note 注明依据（C33 ⑤ 保证动作→行为函数）。
    ft_191 = [
        {"row": 1, "actions": ["任务通知书编制"], "values": {}},
        {"row": 2, "actions": ["设计方案编制"],
         "values": {"E-XM.项目状态": ["待开始"]}},
        {"row": 3, "actions": ["能力验证计划发布"],
         "note": {"comment": "预通知状态列首现 未发送：记录创建前的聚合级台账快照（通知状态为报名记录级，出生挂报名行 t35；2026-12-22 裁决）"},
         "values": {"E-XM.项目状态": ["报名中"], "E-BMJL.通知状态": ["未发送"]}},
        {"row": 4, "actions": ["报名", "撤销报名"],
         "note": {"comment": "撤销报名为推断动作：本行报名记录状态格『报名待审核/已撤销』斜杠对（该斜杠对在§19.1报名行与§19.2受理报名行均出现，t24裁决）"},
         "values": {"E-BMJL.报名记录状态": ["报名待审核", "已撤销"],
                    "E-JFTZ.缴费通知单状态": ["未发送"],
                    "E-BMJL.费用状态": ["待缴费"],
                    "E-BMJL.发票状态": ["待开票"]}},
        {"row": 5, "actions": ["报名审核"],
         "values": {"E-BMJL.报名记录状态": ["报名退回", "报名成功"],
                    "E-JFTZ.缴费通知单状态": ["已发送"]}},
        {"row": 6, "actions": ["缴费"],
         "note": {"comment": "缴费行「待核查」为项目级样品状态台账快照（出生挂样品制备 t11；缴费不是项目样品状态变化的原因，2026-12-22 用户裁决 PROC-049）"},
         "values": {"E-XM.样品状态": ["待核查"],
                    "E-BMJL.费用状态": ["已缴费"]}},
        {"row": 7, "actions": ["发票开具"],
         "note": {"comment": "费用状态格原文『已缴费/未缴费』；未缴费非§19.3声明值（声明值仅待缴费/已缴费），按延续值不记新出现"},
         "values": {"E-BMJL.发票状态": ["已开票"]}},
        {"row": 8, "actions": ["能力验证预通知"],
         "values": {"E-BMJL.通知状态": ["已发送", "待确认"],  # 原文同格斜杠对「已发送/待确认」逐值拆录（同格同阶段，序 6.6 别名声明并入待确认）
                    "E-BMJL.报名记录状态": ["结果待提交"]}},
        {"row": 9, "actions": ["样品核查"],
         "note": {"comment": "格原文『已核查、待发样』：已核查为项目级样品状态；待发样为报名记录样品状态台账值（E-BMJL.报名记录样品状态，叙述型维度不入列，出生=报名 t46）"},
         "values": {"E-XM.样品状态": ["已核查"]}},
        {"row": 10, "actions": ["样品发放,作业指导书发送"],
         "note": {"comment": "格原文『已发样』为报名记录样品状态台账用词（§19.3枚举值 待收样，t48），不入项目级样品状态列"},
         "values": {"E-BMJL.通知状态": ["已确认"]}},
        {"row": 11, "actions": ["参加者测试与结果提交"],
         "note": {"comment": "格原文『已还样、待核查/无需还样』：已还样/无需还样为报名记录样品状态值（t73/t74）；待核查为项目级回流值（归还样品 t14）"},
         "values": {"E-XM.样品状态": ["待核查"],
                    "E-BMJL.报名记录状态": ["结果已提交"]}},
        {"row": 12, "actions": ["结果报告回收"],
         "values": {"E-BMJL.报名记录状态": ["结果退回修改"]}},
        {"row": 13, "actions": ["评价人员进行评价"], "values": {}},
        {"row": 14, "actions": ["对评价进行统计"], "values": {}},
        {"row": 15, "actions": ["编制结果报告"],
         "values": {"E-BMJL.报名记录状态": ["报告/证书审核中"]}},
        {"row": 16, "actions": ["技术主管审核报告"], "values": {}},
        {"row": 17, "actions": ["报告、结果通知单授权签字人/证书实验室负责人批准"],
         "values": {}},
        {"row": 18, "actions": ["发放结果报告和证书"],
         "values": {"E-BMJL.报名记录状态": ["报告/证书已发布"]}},
    ]
    ft_192 = [
        {"row": 1, "actions": ["受理用户测量审核报名", "撤销报名"],
         "note": {"comment": "撤销报名为推断动作：本行报名记录状态格『报名待审核/已撤销』斜杠对（与§19.1报名行同格证据，t24裁决）；E-XM.项目状态=报名中为台账快照（受理报名的前提非结果，2026-12-14 裁决），项目状态出生挂新建项目/t03"},
         "values": {"E-XM.项目状态": ["报名中"],
                    "E-BMJL.报名记录状态": ["报名待审核", "已撤销"],
                    "E-JFTZ.缴费通知单状态": ["未发送"],
                    "E-BMJL.费用状态": ["待缴费"],
                    "E-BMJL.发票状态": ["待开票"]}},
        {"row": 2, "actions": ["报名审核"],
         "values": {"E-BMJL.报名记录状态": ["报名退回", "报名成功"],
                    "E-JFTZ.缴费通知单状态": ["已发送"]}},
        {"row": 3, "actions": ["编制缴纳测量审核费用通知"], "values": {}},
        {"row": 4, "actions": ["缴费"],
         "values": {"E-BMJL.费用状态": ["已缴费"]}},
        {"row": 5, "actions": ["发票开具"],
         "note": {"comment": "预通知状态列首现 未发送：聚合级台账快照（记录级出生挂受理报名 t36；2026-12-22 裁决）"},
         "values": {"E-BMJL.通知状态": ["未发送"],
                    "E-BMJL.发票状态": ["已开票"]}},
        {"row": 6, "actions": ["任务通知书编制"], "values": {}},
        {"row": 7, "actions": ["设计方案编制"],
         "values": {"E-XM.项目状态": ["待开始"]}},
        {"row": 8, "actions": ["样品领用登记"],
         "note": {"comment": "通知状态 待审核 为台账快照位：进入审核的因果动作=作业指导书编制（t37，2026-12-22 裁决 PROC-055），领用登记不是原因"},
         "values": {"E-XM.样品状态": ["待核查"],
                    "E-BMJL.通知状态": ["待审核"]}},
        {"row": 9, "actions": ["作业指导书编制"],
         "values": {"E-BMJL.通知状态": ["退回", "已审核"]}},
        {"row": 10, "actions": ["能力验证预通知", "测量审核预通知"],
         "note": {"comment": "推断动作：本行动作逐字为『能力验证预通知』（文档沿用能力验证用语，附件列为『预通知』），测量审核分支按分支命名追加『测量审核预通知』（2026-12-22 用户裁决 PROC-060；C33 ⑤）"},
         "values": {"E-BMJL.通知状态": ["已发送", "待确认"],  # 原文同格斜杠对「已发送/待确认」逐值拆录（同格同阶段，序 6.6 别名声明并入待确认）
                    "E-BMJL.报名记录状态": ["结果待提交"]}},
        {"row": 11, "actions": ["样品核查"],
         "note": {"comment": "格原文『已核查、待发样』：已核查为项目级样品状态；待发样为报名记录样品状态台账值（叙述型维度不入列）"},
         "values": {"E-XM.样品状态": ["已核查"]}},
        {"row": 12, "actions": ["样品发放,作业指导书发送"],
         "note": {"comment": "格原文『已发样』为报名记录样品状态台账用词（待收样，t48），不入项目级样品状态列"},
         "values": {"E-BMJL.通知状态": ["已确认"]}},
        {"row": 13, "actions": ["参加者测试与结果提交，返样"],
         "values": {"E-XM.样品状态": ["待核查"],
                    "E-BMJL.报名记录状态": ["结果已提交"]}},
        {"row": 14, "actions": ["结果报告回收"],
         "note": {"comment": "样品状态 已核查 为归还样品再核查的台账快照（再核查复用 t13，不立转换；2026-12-22）"},
         "values": {"E-XM.样品状态": ["已核查"],
                    "E-BMJL.报名记录状态": ["结果退回修改"]}},
        {"row": 15, "actions": ["评价人员进行评价"], "values": {}},
        {"row": 16, "actions": ["对评价进行统计"], "values": {}},
        {"row": 17, "actions": ["编制结果通知单"],
         "values": {"E-BMJL.报名记录状态": ["报告/证书审核中"]}},
        {"row": 18, "actions": ["技术主管审核报告"], "values": {}},
        {"row": 19, "actions": ["结果通知单授权签字人/证书实验室负责人批准"],
         "values": {}},
        {"row": 20, "actions": ["发放结果报告和证书"],
         "values": {"E-BMJL.报名记录状态": ["报告/证书已发布"]}},
    ]
    m.add_flow_table("能力验证", ft_191, "19.1能力验证提供者流程")
    m.add_flow_table("测量审核", ft_192, "19.2测量审核提供者流程")
    # ===== 序 6.6 状态别名（解释层裁决的单一声明点，不动转录）=====
    # 「已发送」并入「待确认」是解释，不是转录：文档原值照录（流程表格
    # 「已发送/待确认」逐值拆录、事件/转换按斜杠拆行照立），合并解释以
    # 本声明表达。P2 入口按声明统一归一化（states/转换端点/precond 引用/
    # 流程表 values/op 链接重映射 + 同签名转换去重）；V08 经归一化后的
    # _context 复算互证。单声明可审计、可回滚、再转录不丢。
    m.add_state_alias(entity="E-BMJL", dimension="通知状态", alias="已发送", canonical="待确认",
                      source_ref="19.1实施阶段；19.2实施阶段；20.5通知状态枚举",
                      note={"comment": "2026-12-15 用户裁决：流程表「已发送/待确认」同格同阶段（发送者/接收者双视角），§20.5/§19.3 官方枚举值域无「已发送」——并入「待确认」单一状态；2026-12-22 维度随通知状态归报名记录级（E-BMJL.通知状态）"})
    # ===== 序 8 转换（台账每事件一条，note.comment 引用事件 id；序判自报见§5.4）=====
    m.add_trans(tid="t01", entity="E-XM", dimension="项目状态", frm=None, to="待开始", action="设计方案编制", role="策划人员",
                preconditions=[], expected_results=["设计方案（能力验证分支）建立"], traits=["branch"], direction="forward", priority="P0",
                source_ref="19.1方案设计阶段", branch_values=["能力验证"],
                note={"branch_dimension": "项目类型", "doc_identity": "能力验证分支设计方案", "comment": "源自 e01；序判⓪（frm=None）forward；R7⑥：initial=待开始承载行（文档首现分支，能力验证）；R7⑤：设计方案编制为项目状态面首现动作；R7①：E-XM为顶层实体免携父state_ref；能力验证分支创建转换（与t03分立，落点次序互逆，R12平行流程型，登记册D5；J3互斥branch_values）"})
    m.add_trans(tid="t02", entity="E-XM", dimension="项目状态", frm="待开始", to="报名中", action="能力验证计划发布", role="项目管理员",
                preconditions=[precond(text="项目处于待开始状态", ptype="state_ref", ref=state_ref("E-XM", "项目状态", "待开始"))],
                expected_results=["能力验证计划通知或邀请函发布"], traits=["branch"], direction="forward", priority="P0",
                source_ref="19.1实施阶段", branch_values=["能力验证"],
                note={"branch_dimension": "项目类型", "comment": "源自 e02；序判③；R10：doc_identity=能力验证计划通知或邀请函（文件附件列，限定名落于expected_results）；R12平行流程型：能力验证分支推进转换声明branch_values"})
    m.add_trans(tid="t03", entity="E-XM", dimension="项目状态", frm=None, to="报名中", action="新建项目", role="项目管理员",
                preconditions=[], expected_results=[], traits=["branch"], direction="forward", priority="P0",
                source_ref="20.5.1.5项目新增表单；19.2项目准备阶段", branch_values=["测量审核"],
                note={"branch_dimension": "项目类型", "comment": "源自 e03；序判⓪（frm=None）forward；2026-12-14 用户裁决（PROC-015）：项目是否报名中与是否有用户报名无关——19.2 首行项目状态=报名中为台账快照（受理报名的前提非结果），出生动作自 受理用户测量审核报名 重锚 新建项目（20.5.1.5，测量审核分支创建即报名中，报名期随创建开启）；R12平行流程型保留（测量审核 报名中(row1)→待开始(row7) 次序仍与能力验证互逆，登记册D5；J3互斥branch_values）；预通知状态出生仍挂受理报名（t36，同构快照问题未裁决不动）；2026-12-17 第一性原理裁决：出生句已清——出生断言由渲染期自 action/from/to 元组合成（C35 禁手写），本转换无元组外结果，expected_results 置空"})
    m.add_trans(tid="t04", entity="E-XM", dimension="项目状态", frm="报名中", to="待开始", action="设计方案编制", role="策划人员",
                preconditions=[precond(text="项目处于报名中状态", ptype="state_ref", ref=state_ref("E-XM", "项目状态", "报名中"))],
                expected_results=["设计方案（测量审核分支）建立"], traits=["branch"], direction="forward", priority="P0",
                source_ref="19.2方案设计阶段", branch_values=["测量审核"],
                note={"branch_dimension": "项目类型", "doc_identity": "测量审核分支设计方案", "comment": "源自 e04；序判④，语义forward（测量审核先受理报名后方案设计）；测量审核分支（与t01设计方案编制创建分立，R12平行流程型）"})
    m.add_trans(tid="t05", entity="E-XM", dimension="项目状态", frm="报名中", to="进行中", action="能力验证预通知", role="项目管理员",
                preconditions=[precond(text="项目处于报名中状态", ptype="state_ref", ref=state_ref("E-XM", "项目状态", "报名中")),
                               precond(text="报名记录处于报名成功状态", ptype="state_ref", ref=state_ref("E-BMJL", "报名记录状态", "报名成功"))],
                expected_results=["能力验证预通知发送（能力验证分支直发）"], traits=["branch"], direction="forward", priority="P0",
                source_ref="19.1实施阶段", branch_values=["能力验证"],
                note={"inferred": True, "branch_dimension": "项目类型", "doc_identity": "能力验证分支预通知（直发单，无审核环节）", "comment": "源自 e05；序判③；inferred依据：流程表项目状态列自预通知行起不再标注报名中，按§19.1实施阶段与§19.3枚举'进行中'对应落点（§20.8.1.2'进行中的项目'统计指标佐证）；R12平行流程型声明branch_values；§2.4聚合级铁律（J8回喂）：聚合行补子侧门禁E-BMJL.报名成功（记录行t27前置）"})
    m.add_trans(tid="t06", entity="E-XM", dimension="项目状态", frm="待开始", to="进行中", action="测量审核预通知", role="项目管理员",
                preconditions=[precond(text="项目处于待开始状态", ptype="state_ref", ref=state_ref("E-XM", "项目状态", "待开始")),
                               precond(text="报名记录处于报名成功状态", ptype="state_ref", ref=state_ref("E-BMJL", "报名记录状态", "报名成功"))],
                expected_results=[], traits=["branch"], direction="forward", priority="P0",
                source_ref="19.2实施阶段", branch_values=["测量审核"],
                note={"inferred": True, "branch_dimension": "项目类型", "doc_identity": "测量审核分支预通知（经审核单，预通知待审核）", "comment": "源自 e06；序判③；2026-12-17 用户裁决重锚（原锚样品领用登记，其行项目状态列空白无证据）：§19.2流程表项目状态列自设计方案编制（row7 待开始）后空白、进行中全列未出现，能力验证预通知行（第10行）预通知状态=已发送/待确认、报名记录状态=结果待提交首现，为实施阶段实质推进落点；R12与t05同口径（同一流程表行，动作按分支命名 测量审核预通知——19.2第10行动作逐字沿用「能力验证预通知」，2026-12-22 用户裁决 PROC-060）；§2.4聚合级铁律（J8回喂）：聚合行补子侧门禁E-BMJL.报名成功（记录行t27前置）；2026-12-17 第一性原理裁决：翻状态句已清——翻状态断言由渲染期自 action/from/to 合成（C35 禁手写），本转换无元组外结果，expected_results 置空"})
    m.add_trans(tid="t07", entity="E-XM", dimension="项目状态", frm="进行中", to="报告审核中", action="编制结果报告", role="策划人员",
                preconditions=[precond(text="项目处于进行中状态", ptype="state_ref", ref=state_ref("E-XM", "项目状态", "进行中")),
                               precond(text="报名记录处于结果已提交状态", ptype="state_ref", ref=state_ref("E-BMJL", "报名记录状态", "结果已提交"))],
                expected_results=[], traits=["branch", "audit"], direction="forward", priority="P0",
                source_ref="19.1报告编制和结果通知", branch_values=["能力验证"],
                note={"branch_dimension": "项目类型", "comment": "源自 e07；序判③；§2.4聚合级铁律：聚合级前置=「进行中；E-BMJL.结果已提交」（跨主体门禁落state_ref）；R12；2026-12-17 第一性原理裁决：翻状态句已清——翻状态断言由渲染期自 action/from/to 合成（C35 禁手写），本转换无元组外结果，expected_results 置空"})
    m.add_trans(tid="t08", entity="E-XM", dimension="项目状态", frm="进行中", to="报告审核中", action="编制结果通知单", role="策划人员",
                preconditions=[precond(text="项目处于进行中状态", ptype="state_ref", ref=state_ref("E-XM", "项目状态", "进行中")),
                               precond(text="报名记录处于结果已提交状态", ptype="state_ref", ref=state_ref("E-BMJL", "报名记录状态", "结果已提交"))],
                expected_results=[], traits=["branch", "audit"], direction="forward", priority="P0",
                source_ref="19.2报告编制和结果通知", branch_values=["测量审核"],
                note={"branch_dimension": "项目类型", "comment": "源自 e08；序判③；§2.4聚合级；R12；2026-12-17 第一性原理裁决：翻状态句已清——翻状态断言由渲染期自 action/from/to 合成（C35 禁手写），本转换无元组外结果，expected_results 置空"})
    m.add_trans(tid="t09", entity="E-XM", dimension="项目状态", frm="报告审核中", to="已结束", action="项目验收总结", role="策划人员",
                preconditions=[precond(text="项目处于报告审核中状态", ptype="state_ref", ref=state_ref("E-XM", "项目状态", "报告审核中"))],
                expected_results=[], traits=["branch"], direction="forward", priority="P0",
                source_ref="19.1项目验收总结", branch_values=["能力验证"],
                note={"inferred": True, "branch_dimension": "项目类型", "comment": "源自 e09；序判③；inferred依据：§19.1阶段叙述'项目验收总结：策划人员进行项目总结，记录归档。结束：流程的终点'＋§19.3枚举'已结束'＋§20.5.1.1'已结束的项目'引用；R12；2026-12-17 第一性原理裁决：翻状态句已清——翻状态断言由渲染期自 action/from/to 合成（C35 禁手写），本转换无元组外结果，expected_results 置空"})
    m.add_trans(tid="t10", entity="E-XM", dimension="项目状态", frm="报告审核中", to="已结束", action="记录归档", role="策划人员",
                preconditions=[precond(text="项目处于报告审核中状态", ptype="state_ref", ref=state_ref("E-XM", "项目状态", "报告审核中"))],
                expected_results=[], traits=["branch"], direction="forward", priority="P0",
                source_ref="19.2归档阶段", branch_values=["测量审核"],
                note={"inferred": True, "branch_dimension": "项目类型", "comment": "源自 e10；序判③；inferred依据：§19.2'归档阶段：文件收集，记录归档。结束：流程的终点'；执行者原文未单列，对称§19.1推断；R12；2026-12-17 第一性原理裁决：翻状态句已清——翻状态断言由渲染期自 action/from/to 合成（C35 禁手写），本转换无元组外结果，expected_results 置空"})
    m.add_trans(tid="t11", entity="E-XM", dimension="样品状态", frm=None, to="待核查", action="样品制备", role="样品制备人员",
                preconditions=[], expected_results=[], traits=["branch"], direction="forward", priority="P0",
                source_ref="19.1方案设计阶段；11样品制备人员", branch_values=["能力验证"],
                note={"inferred": True, "branch_dimension": "项目类型", "comment": "源自 e11；序判⓪（frm=None）forward；2026-12-22 用户裁决（PROC-049）：缴费不是项目级样品状态变化的原因——19.1缴费行「待核查」为台账快照，出生锚挂真正产生样品的动作 样品制备（§11样品制备人员「编制样品制备方案，执行样品制备」；§19.1方案设计阶段含样品制备方案；台账快照≠因果出生，同 2026-12-14 t03 裁决）；R7①：E-XM为顶层实体免携父state_ref；操作节出生（样品制备不在流程表，C32 跳过）；与t12落点同值故声明branch_values；2026-12-17 第一性原理裁决：出生句已清——出生断言由渲染期自 action/from/to 元组合成（C35 禁手写），expected_results 置空"})
    m.add_trans(tid="t12", entity="E-XM", dimension="样品状态", frm=None, to="待核查", action="样品领用登记", role="样品管理员",
                preconditions=[], expected_results=[], traits=["branch"], direction="forward", priority="P0",
                source_ref="19.2实施阶段", branch_values=["测量审核"],
                note={"branch_dimension": "项目类型", "comment": "源自 e12；序判⓪（frm=None）forward；测量审核分支项目样品出生动作=样品领用登记（19.2领用登记行首现，出入库登记即样品进入项目）；R7⑥：平行分支创建，initial 承载见 t11；与t11落点同值故声明branch_values；2026-12-22 用户裁决（PROC-056）：原前置「预通知处于未发送状态」为台账邻列驻留值，非因果门禁，删除；2026-12-17 第一性原理裁决：出生句已清——出生断言由渲染期自 action/from/to 元组合成（C35 禁手写），expected_results 置空"})
    m.add_trans(tid="t13", entity="E-XM", dimension="样品状态", frm="待核查", to="已核查", action="样品核查", role="样品制备人员",
                preconditions=[precond(text="样品处于待核查状态", ptype="state_ref", ref=state_ref("E-XM", "样品状态", "待核查"))],
                expected_results=["样品核查完成"], traits=[], direction="forward", priority="P0",
                source_ref="19.1实施阶段；19.2实施阶段", branch_values=["能力验证", "测量审核"],
                note={"branch_dimension": "项目类型", "comment": "源自 e13；序判③；2026-12-22 用户裁决（PROC-063：样品核查太靠后）：流程表样品状态列的 待发样 为报名记录样品状态值，不入本维（原 t14 退役）；样品核查行两分支流程表同现，双分支共用声明双值（J13）；核查相位随相位脊柱落在流程表核查行（19.1第12行/19.2第11行：预通知之后、样品发放之前），原叙事锚 narr_anchor_action（紧跟样品出生）退役——相位脊柱校准后核查行与发放行同相位，叙事位取本行即得文档顺序（2026-12-22）"})
    m.add_trans(tid="t14", entity="E-XM", dimension="样品状态", frm="已核查", to="待核查", action="归还样品", role="能力验证参加者",
                preconditions=[precond(text="样品处于已核查状态", ptype="state_ref", ref=state_ref("E-XM", "样品状态", "已核查")),
                               precond(text="报名记录样品处于已收样状态", ptype="state_ref", ref=state_ref("E-BMJL", "报名记录样品状态", "已收样"))],  # §2.4 聚合级铁律（J8）：记录行 t73 前置
                expected_results=[], traits=["branch"], direction="backward", priority="P1",
                source_ref="19.4能力验证参加者工作流程分析；19.1实施阶段", branch_values=["能力验证"],
                note={"inferred": True, "branch_dimension": "项目类型", "comment": "源自 e14；序判④，语义backward（归还样品回流待核查再核查，与退回语义相容无冲突；J20/C13严匹配自报）；inferred：19.1结果提交行样品状态列「已还样、待核查/无需还样」中的 待核查 为项目级回流值，§19.4「归还样品：参加者归还样品」为独立于结果提交的还样操作（2026-12-22 用户裁决 PROC-083：还样的触发不是结果提交）；同动作双落点：记录级 t73（已收样→已还样）、项目级本转换；仅§19.1出现→branch_values=[能力验证]；2026-12-17 第一性原理裁决：翻状态句已清——翻状态断言由渲染期自 action/from/to 合成（C35 禁手写），expected_results 置空"})
    m.add_trans(tid="t15", entity="E-XM", dimension="样品状态", frm="已核查", to="待核查", action="参加者测试与结果提交，返样", role="能力验证参加者",
                preconditions=[precond(text="样品处于已核查状态", ptype="state_ref", ref=state_ref("E-XM", "样品状态", "已核查")),
                               precond(text="报名记录处于结果待提交状态", ptype="state_ref", ref=state_ref("E-BMJL", "报名记录状态", "结果待提交"))],  # §2.4 聚合级铁律（J8）：记录行 t29 前置
                expected_results=[], traits=["branch"], direction="backward", priority="P1",
                source_ref="19.2实施阶段", branch_values=["测量审核"],
                note={"branch_dimension": "项目类型", "comment": "源自 e15；序判④；19.2第13行「参加者测试与结果提交，返样」样品状态=待核查直给（返样回流再核查）；测量审核action逐字含'，返样'（R6）；branch_values=[测量审核]；2026-12-17 第一性原理裁决：翻状态句已清——翻状态断言由渲染期自 action/from/to 合成（C35 禁手写），expected_results 置空"})
    # t16–t21 退役（2026-12-22 重构）：t15/t16 已发样、t17–t19 已还样/无需还样（记录级值迁 E-BMJL.报名记录样品状态 t48/t73/t74）、
    # t20 返样（并入 t15 项目级回流）、t21 回收行已核查（台账快照，再核查复用 t13）
    m.add_trans(tid="t22", entity="E-BMJL", dimension="报名记录状态", frm=None, to="报名待审核", action="报名", role="能力验证参加者",
                preconditions=[precond(text="项目处于报名中状态", ptype="state_ref", ref=state_ref("E-XM", "项目状态", "报名中")),
                               precond(text="实验室处于启用状态", ptype="state_ref", ref=state_ref("E-LAB", "实验室状态", "启用"))],
                expected_results=["报名记录创建"],
                traits=["branch"], direction="forward", priority="P0",
                source_ref="19.1实施阶段", branch_values=["能力验证"],
                note={"branch_dimension": "项目类型", "comment": "源自 e22；序判⓪（frm=None）forward；R7①：判(c)免携父state_ref，跨主体门禁E-XM.报名中/E-LAB.启用落preconditions（§20.3.1'需经管理用户审核通过后方可用于项目报名'）；原「预通知处于未发送状态」前置为邻列驻留值（通知状态随本动作同批创建 t35，携之即时序倒置），2026-12-22 删除；R7②：多面出生值首条承载逐面声明（面名照维度注册名，按流程表列序，五面）；R7⑥：报名记录状态initial承载行；R7⑤：报名为报名记录状态面首现动作；R7③④不涉（无分支实义单据差异）；J3互斥branch_values（测量审核分支报名出生见t23）"})
    m.add_trans(tid="t23", entity="E-BMJL", dimension="报名记录状态", frm=None, to="报名待审核", action="受理用户测量审核报名", role="项目管理员",
                preconditions=[], expected_results=["报名记录创建"],
                traits=["branch"], direction="forward", priority="P0",
                source_ref="19.2项目准备阶段", branch_values=["测量审核"],
                note={"branch_dimension": "项目类型", "comment": "源自 e23；序判⓪（frm=None）forward；R7①豁免自报「同动作共创建」：通知状态由本动作同批建立（t36，本实体状态面，无父实体门禁；项目状态出生已重锚 新建项目/t03，2026-12-14 裁决）；R7⑥：平行分支创建，initial 承载见 t22；R7②兼容条款：多面出生值逐面声明（五面，与t36/t47/t51/t54互含）；R7⑤：受理报名为测量审核分支首现动作；J3互斥branch_values"})
    m.add_trans(tid="t24", entity="E-BMJL", dimension="报名记录状态", frm="报名待审核", to="已撤销", action="撤销报名", role="能力验证参加者",
                preconditions=[precond(text="报名记录处于报名待审核状态", ptype="state_ref", ref=state_ref("E-BMJL", "报名记录状态", "报名待审核"))],
                expected_results=[], traits=["rollback"], direction="backward", priority="P1",
                source_ref="19.1实施阶段；19.2项目准备阶段", branch_values=["能力验证", "测量审核"],
                note={"inferred": True, "branch_dimension": "项目类型", "comment": "源自 e24；序判①，语义backward（'撤销'∈①回退类例词，报名流程终止回退；J20/C13严匹配自报）；inferred：'报名待审核/已撤销'斜杠或语义，已撤销为撤销类后继态不立第二出生行，回推触发动作=撤销报名（原文未单列，动作入operations）；该斜杠对在§19.1报名行与§19.2受理报名行均出现，双分支共用声明双值（J13）；2026-12-17 第一性原理裁决：翻状态句已清——翻状态断言由渲染期自 action/from/to 合成（C35 禁手写），本转换无元组外结果，expected_results 置空"})
    m.add_trans(tid="t25", entity="E-BMJL", dimension="报名记录状态", frm="报名待审核", to="报名成功", action="报名审核", role="项目管理员",
                preconditions=[precond(text="报名记录处于报名待审核状态", ptype="state_ref", ref=state_ref("E-BMJL", "报名记录状态", "报名待审核")),
                               precond(text="报名审核结果=通过", ptype="constraint", note={"comment": "分支值条件"})],
                expected_results=["报名审核通过"], traits=["branch", "audit"], direction="forward", priority="P0",
                source_ref="19.1实施阶段", branch_values=["通过"],
                note={"branch_dimension": "报名审核结果", "doc_identity": "报名审核通过结果记录（报名记录状态面，branch_values=通过）", "comment": "源自 e25；序判③；R12路径分歧分立（与t26同action不同落点，标签同根）；branch_values=[通过]；原§2.4聚合级子侧门禁E-JFTZ.未发送（记录行t58前置）已随 t58 重锚撤销——2026-12-23 用户裁决：报名审核不产生缴费通知单发送（手动编制发送），报名审核行缴费通知单=已发送为台账快照"})
    m.add_trans(tid="t26", entity="E-BMJL", dimension="报名记录状态", frm="报名待审核", to="报名退回", action="报名审核", role="项目管理员",
                preconditions=[precond(text="报名记录处于报名待审核状态", ptype="state_ref", ref=state_ref("E-BMJL", "报名记录状态", "报名待审核")),
                               precond(text="报名审核结果=退回修改", ptype="constraint", note={"comment": "分支值条件"})],
                expected_results=["报名审核退回修改"], traits=["branch", "rollback", "audit"], direction="backward", priority="P1",
                source_ref="19.1实施阶段", branch_values=["退回修改"],
                note={"branch_dimension": "报名审核结果", "doc_identity": "报名审核退回修改结果记录（报名记录状态面，branch_values=退回修改）", "comment": "源自 e26；序判①，语义backward（to=报名退回∈①回退类，审核不通过退回参加者；J20/C13严匹配自报）；branch_values=[退回修改]；原§2.4聚合级子侧门禁E-JFTZ.未发送（记录行t58前置）已随 t58 重锚撤销——2026-12-23 用户裁决：报名审核不产生缴费通知单发送（手动编制发送）；报名退回无出边：回查§19.1/§19.2/§20.5.3.2无重新报名状态语句，穷尽后按孤岛保留"})
    m.add_trans(tid="t27", entity="E-BMJL", dimension="报名记录状态", frm="报名成功", to="结果待提交", action="样品发放,作业指导书发送", role="项目管理员",
                preconditions=[precond(text="报名记录处于报名成功状态", ptype="state_ref", ref=state_ref("E-BMJL", "报名记录状态", "报名成功"))],
                expected_results=[], traits=[], direction="forward", priority="P0",
                source_ref="19.1实施阶段；19.2实施阶段", branch_values=["能力验证", "测量审核"],
                note={"inferred": True, "branch_dimension": "项目类型", "comment": "源自 e27；序判③；2026-12-22 用户裁决（PROC-056）：报名成功→结果待提交 的因果动作重锚 样品发放,作业指导书发送（参加者收到样品与指导书后方可测试提交；两分支流程表结果待提交值在样品发放行仍在），原锚 能力验证预通知 行（19.1第8行/19.2第10行）为台账首现位非因果（台账快照≠因果出生）；原前置「项目样品处于待核查状态」为邻列驻留值，非本面门禁，删除；样品发放行两分支流程表同现（报名记录状态均=结果待提交），双分支共用声明双值（J13）；2026-12-17 第一性原理裁决：翻状态句已清——翻状态断言由渲染期自 action/from/to 合成（C35 禁手写），expected_results 置空"})
    m.add_trans(tid="t28", entity="E-BMJL", dimension="报名记录状态", frm="结果待提交", to="结果已提交", action="参加者测试与结果提交", role="能力验证参加者",
                preconditions=[precond(text="报名记录处于结果待提交状态", ptype="state_ref", ref=state_ref("E-BMJL", "报名记录状态", "结果待提交"))],
                expected_results=["测试结果提交"], traits=[], direction="forward", priority="P0",
                source_ref="19.1实施阶段", branch_values=["能力验证"],
                note={"branch_dimension": "项目类型", "comment": "源自 e28；序判③；§19.2对应行为'参加者测试与结果提交，返样'变体（t29分立，R6），本行仅§19.1出现→[能力验证]；记录级无需还样出边见 t74（2026-12-22）"})
    m.add_trans(tid="t29", entity="E-BMJL", dimension="报名记录状态", frm="结果待提交", to="结果已提交", action="参加者测试与结果提交，返样", role="能力验证参加者",
                preconditions=[precond(text="报名记录处于结果待提交状态", ptype="state_ref", ref=state_ref("E-BMJL", "报名记录状态", "结果待提交"))],
                expected_results=["测试结果提交"], traits=["branch"], direction="forward", priority="P0",
                source_ref="19.2实施阶段", branch_values=["测量审核"],
                note={"branch_dimension": "项目类型", "comment": "源自 e29；序判③；测量审核action逐字含'，返样'与t28分立（R6）；branch_values=[测量审核]"})
    m.add_trans(tid="t30", entity="E-BMJL", dimension="报名记录状态", frm="结果已提交", to="结果退回修改", action="结果报告回收", role="项目管理员",
                preconditions=[precond(text="报名记录处于结果已提交状态", ptype="state_ref", ref=state_ref("E-BMJL", "报名记录状态", "结果已提交"))],
                expected_results=["结果报告回收环节审核退回"], traits=["rollback", "audit"], direction="backward", priority="P1",
                source_ref="19.1报告编制和结果通知；19.2报告编制和结果通知", branch_values=["能力验证", "测量审核"],
                note={"inferred": True, "branch_dimension": "项目类型", "comment": "源自 e30；序判①，语义backward（to=结果退回修改∈①回退类，回收环节测试结果审核退回；J20/C13严匹配自报）；'结果已提交/结果退回修改'斜杠拆行：结果退回修改为退回类后继态，回推触发动作=结果报告回收环节的测试结果审核退回（§20.5.3.2测试结果审核：通过/退回），真实frm=结果已提交；结果报告回收行两分支流程表同现（报名记录状态均同斜杠对），双分支共用声明双值（J13）"})
    m.add_trans(tid="t31", entity="E-BMJL", dimension="报名记录状态", frm="结果退回修改", to="结果已提交", action="提交结果报告", role="能力验证参加者",
                preconditions=[precond(text="报名记录处于结果退回修改状态", ptype="state_ref", ref=state_ref("E-BMJL", "报名记录状态", "结果退回修改"))],
                expected_results=["参加者重新提交结果报告"], traits=[], direction="forward", priority="P1",
                source_ref="19.4能力验证参加者工作流程分析", branch_values=["能力验证", "测量审核"],
                note={"inferred": True, "branch_dimension": "项目类型", "comment": "源自 e31；序判④，语义forward（退回修改后重新提交为流程推进）；inferred依据：结果退回修改出边回查§19.4'提交结果报告：参加者在完成测试后，提交结果报告'；§19.4参加者流程对两分支参加者均适用，双分支共用声明双值（J13）"})
    m.add_trans(tid="t32", entity="E-BMJL", dimension="报名记录状态", frm="结果已提交", to="报告/证书审核中", action="编制结果报告", role="策划人员",
                preconditions=[precond(text="报名记录处于结果已提交状态", ptype="state_ref", ref=state_ref("E-BMJL", "报名记录状态", "结果已提交"))],
                expected_results=["结果报告编制完成"], traits=["branch", "audit"], direction="forward", priority="P0",
                source_ref="19.1报告编制和结果通知", branch_values=["能力验证"],
                note={"branch_dimension": "项目类型", "comment": "源自 e32；序判③；§2.4记录级（聚合级t07前置携本面结果已提交）；R12"})
    m.add_trans(tid="t33", entity="E-BMJL", dimension="报名记录状态", frm="结果已提交", to="报告/证书审核中", action="编制结果通知单", role="策划人员",
                preconditions=[precond(text="报名记录处于结果已提交状态", ptype="state_ref", ref=state_ref("E-BMJL", "报名记录状态", "结果已提交"))],
                expected_results=["结果通知单编制完成"], traits=["branch", "audit"], direction="forward", priority="P0",
                source_ref="19.2报告编制和结果通知", branch_values=["测量审核"],
                note={"branch_dimension": "项目类型", "comment": "源自 e33；序判③；§2.4记录级（聚合级t08）；R12"})
    m.add_trans(tid="t34", entity="E-BMJL", dimension="报名记录状态", frm="报告/证书审核中", to="报告/证书已发布", action="发放结果报告和证书", role="项目管理员",
                preconditions=[precond(text="报名记录处于报告/证书审核中状态", ptype="state_ref", ref=state_ref("E-BMJL", "报名记录状态", "报告/证书审核中")),
                               precond(text="报告与结果通知单已经技术主管审核并经授权签字人批准", ptype="event_ref"),
                               precond(text="证书已经技术主管审核并经实验室负责人批准", ptype="event_ref")],
                expected_results=["结果报告和证书发放"], traits=["audit"], direction="forward", priority="P0",
                source_ref="19.1报告编制和结果通知；19.2报告编制和结果通知", branch_values=["能力验证", "测量审核"],
                note={"branch_dimension": "项目类型", "comment": "源自 e34；序判③；审批链经event_ref表达（§19.1：技术主管审核，授权签字人批准；证书：技术主管审核，实验室负责人批准）；发放结果报告和证书行两分支流程表同现（报告/证书已发布），双分支共用声明双值（J13）"})
    m.add_trans(tid="t35", entity="E-BMJL", dimension="通知状态", frm=None, to="未发送", action="报名", role="能力验证参加者",
                preconditions=[precond(text="项目处于报名中状态", ptype="state_ref", ref=state_ref("E-XM", "项目状态", "报名中")),
                               precond(text="实验室处于启用状态", ptype="state_ref", ref=state_ref("E-LAB", "实验室状态", "启用"))],
                expected_results=[], traits=["branch"], direction="forward", priority="P0",
                source_ref="19.1实施阶段", branch_values=["能力验证"],
                note={"branch_dimension": "项目类型", "comment": "源自 e35；序判⓪（frm=None）forward；2026-12-22 用户裁决（PROC-055/060/069/082）：通知状态为报名记录级状态面（§19.3归「报名记录状态」组），登记册D1修订的项目级承载废止；出生值未发送随报名记录创建建立（同动作共创建，R7①），19.1计划发布行「未发送」为记录创建前的聚合级台账快照（C32 实体创建行豁免）；跨主体门禁与 t22 同口径（E-XM.报名中/E-LAB.启用）；R7⑥：通知状态initial承载行（文档首现分支）；J3互斥branch_values（测量审核分支出生见t36）；2026-12-17 第一性原理裁决：出生句已清——出生断言由渲染期自 action/from/to 元组合成（C35 禁手写），本转换无元组外结果，expected_results 置空"})
    m.add_trans(tid="t36", entity="E-BMJL", dimension="通知状态", frm=None, to="未发送", action="受理用户测量审核报名", role="项目管理员",
                preconditions=[], expected_results=[], traits=["branch"], direction="forward", priority="P0",
                source_ref="19.2项目准备阶段", branch_values=["测量审核"],
                note={"branch_dimension": "项目类型", "comment": "源自 e36；序判⓪（frm=None）forward；R7⑥：平行分支创建，initial 承载见 t35；2026-12-22 用户裁决：通知状态为报名记录级，随本动作与报名记录同批创建（R7①同动作共创建，无父实体门禁）；19.2发票开具行「未发送」为台账快照；J3互斥branch_values；2026-12-17 第一性原理裁决：出生句已清——出生断言由渲染期自 action/from/to 元组合成（C35 禁手写），本转换无元组外结果，expected_results 置空"})
    m.add_trans(tid="t37", entity="E-BMJL", dimension="通知状态", frm="未发送", to="待审核", action="作业指导书编制", role="策划人员",
                preconditions=[precond(text="通知处于未发送状态", ptype="state_ref", ref=state_ref("E-BMJL", "通知状态", "未发送"))],
                expected_results=["作业指导书生成", "生成一个新的审核任务"], traits=["branch"], direction="forward", priority="P1",
                source_ref="19.2实施阶段；3.2角色权限；20.9.1.3增加任务提醒", branch_values=["测量审核"],
                note={"inferred": True, "branch_dimension": "项目类型", "comment": "源自 e37；序判③；2026-12-22 用户裁决（PROC-055）：待审核的对象是预通知（§7技术主管审核能力验证计划邀请函或通知），进入审核的因果动作=作业指导书编制（策划人员编制并提请审核；§3.2审核类型含通知审核，§20.9.1.3「生成一个新的审核任务」）——原锚 样品领用登记 行的「待审核」为台账快照位，领用登记不是通知进入审核的原因；'待审核'仅§19.2流程表出现→branch_values=[测量审核]"})
    m.add_trans(tid="t38", entity="E-BMJL", dimension="通知状态", frm="待审核", to="退回", action="审核预通知", role="技术主管",
                preconditions=[precond(text="通知处于待审核状态", ptype="state_ref", ref=state_ref("E-BMJL", "通知状态", "待审核")),
                               precond(text="预通知审核结果=退回", ptype="constraint", note={"comment": "分支值条件"})],
                expected_results=["预通知审核退回"], traits=["branch", "rollback"], direction="backward", priority="P1",
                source_ref="19.2实施阶段", branch_values=["测量审核"],
                note={"inferred": True, "branch_dimension": "项目类型", "comment": "源自 e38；序判①，语义backward（to=退回∈①回退类，预通知审核退回；J20/C13严匹配自报）；inferred：'待审核/退回/已审核'或语义回推审核动作（§7技术主管：审核能力验证计划邀请函或通知），动作入operations；退回态无出边：回查§19.2/§20全文无重新提交语句，穷尽后保留；branch_values=[测量审核]"})
    m.add_trans(tid="t39", entity="E-BMJL", dimension="通知状态", frm="待审核", to="已审核", action="审核预通知", role="技术主管",
                preconditions=[precond(text="通知处于待审核状态", ptype="state_ref", ref=state_ref("E-BMJL", "通知状态", "待审核")),
                               precond(text="预通知审核结果=通过", ptype="constraint", note={"comment": "分支值条件"})],
                expected_results=["预通知审核通过"], traits=["branch", "audit"], direction="forward", priority="P0",
                source_ref="19.2实施阶段", branch_values=["测量审核"],
                note={"inferred": True, "branch_dimension": "项目类型", "comment": "源自 e39；序判③；inferred同t38；R12路径分歧分立（与t38同action不同落点）；branch_values=[测量审核]"})
    m.add_trans(tid="t40", entity="E-BMJL", dimension="通知状态", frm="未发送", to="已发送", action="能力验证预通知", role="项目管理员",
                preconditions=[precond(text="通知处于未发送状态", ptype="state_ref", ref=state_ref("E-BMJL", "通知状态", "未发送")),
                               precond(text="报名记录处于报名成功状态", ptype="state_ref", ref=state_ref("E-BMJL", "报名记录状态", "报名成功"))],
                expected_results=["能力验证预通知发送"], traits=["branch"], direction="forward", priority="P0",
                source_ref="19.1实施阶段", branch_values=["能力验证"],
                note={"branch_dimension": "项目类型", "doc_identity": "能力验证分支预通知（直发单，无审核环节）", "comment": "源自 e40；序判③；'已发送/待确认'斜杠或语义逐值拆行（e40/e41，R8）；能力验证无审核环节直发→frm=未发送；R12；branch_values=[能力验证]；同面门禁E-BMJL.报名成功（原「项目样品待核查」前置为邻列驻留值，2026-12-22 删除）；别名声明后与 t41 同签名（序 6.6，P2 归一化去重）"})
    m.add_trans(tid="t41", entity="E-BMJL", dimension="通知状态", frm="未发送", to="待确认", action="能力验证预通知", role="项目管理员",
                preconditions=[precond(text="通知处于未发送状态", ptype="state_ref", ref=state_ref("E-BMJL", "通知状态", "未发送")),
                               precond(text="报名记录处于报名成功状态", ptype="state_ref", ref=state_ref("E-BMJL", "报名记录状态", "报名成功"))],
                expected_results=["能力验证预通知发送后待参加者确认"], traits=["branch"], direction="forward", priority="P0",
                source_ref="19.1实施阶段", branch_values=["能力验证"],
                note={"branch_dimension": "项目类型", "doc_identity": "能力验证分支预通知（直发单，无审核环节）", "comment": "源自 e41；序判③；斜杠拆行；R12；branch_values=[能力验证]；同面门禁E-BMJL.报名成功"})
    m.add_trans(tid="t42", entity="E-BMJL", dimension="通知状态", frm="已审核", to="已发送", action="测量审核预通知", role="项目管理员",
                preconditions=[precond(text="通知处于已审核状态", ptype="state_ref", ref=state_ref("E-BMJL", "通知状态", "已审核")),
                               precond(text="报名记录处于报名成功状态", ptype="state_ref", ref=state_ref("E-BMJL", "报名记录状态", "报名成功"))],
                expected_results=["预通知发送"], traits=["branch"], direction="forward", priority="P0",
                source_ref="19.2实施阶段", branch_values=["测量审核"],
                note={"inferred": True, "branch_dimension": "项目类型", "doc_identity": "测量审核分支预通知（经审核发送单）", "comment": "源自 e42；序判③；测量审核经审核后发送；R12；branch_values=[测量审核]；inferred 动作名：19.2第10行动作逐字沿用「能力验证预通知」，按分支命名 测量审核预通知（2026-12-22 用户裁决 PROC-060）；同面门禁E-BMJL.报名成功（原「项目样品待核查」前置删除）；别名声明后与 t43 同签名（序 6.6，P2 归一化去重）"})
    m.add_trans(tid="t43", entity="E-BMJL", dimension="通知状态", frm="已审核", to="待确认", action="测量审核预通知", role="项目管理员",
                preconditions=[precond(text="通知处于已审核状态", ptype="state_ref", ref=state_ref("E-BMJL", "通知状态", "已审核")),
                               precond(text="报名记录处于报名成功状态", ptype="state_ref", ref=state_ref("E-BMJL", "报名记录状态", "报名成功"))],
                expected_results=["预通知发送后待参加者确认"], traits=["branch"], direction="forward", priority="P0",
                source_ref="19.2实施阶段", branch_values=["测量审核"],
                note={"inferred": True, "branch_dimension": "项目类型", "doc_identity": "测量审核分支预通知（经审核发送单）", "comment": "源自 e43；序判④，语义forward（发送后待确认是流程推进，枚举序将待确认列于已审核前）；斜杠拆行；R12；branch_values=[测量审核]；inferred 动作名同 t42；同面门禁E-BMJL.报名成功"})
    m.add_trans(tid="t44", entity="E-BMJL", dimension="通知状态", frm="待确认", to="已确认", action="接收能力验证计划并确认", role="能力验证参加者",
                preconditions=[precond(text="通知处于待确认状态", ptype="state_ref", ref=state_ref("E-BMJL", "通知状态", "待确认"))],
                expected_results=["参加者确认接收能力验证计划"], traits=[], direction="forward", priority="P0",
                source_ref="19.4能力验证参加者工作流程分析", branch_values=["能力验证", "测量审核"],
                note={"inferred": True, "branch_dimension": "项目类型", "comment": "源自 e44；序判③；inferred依据：流程表样品发放行通知状态=已确认，回推§19.4'接收能力验证计划并确认：参加者接收能力验证计划并确认'步骤；2026-12-22 用户裁决（PROC-082）：确认的是报名记录的通知接收，非项目级状态；§19.4参加者确认对两分支均适用（两流程表样品发放行通知状态均=已确认），双分支共用声明双值（J13）"})
    m.add_trans(tid="t45", entity="E-BMJL", dimension="通知状态", frm="已发送", to="已确认", action="接收能力验证计划并确认", role="能力验证参加者",
                preconditions=[precond(text="通知处于已发送状态", ptype="state_ref", ref=state_ref("E-BMJL", "通知状态", "已发送"))],
                expected_results=["参加者确认接收能力验证计划"], traits=[], direction="forward", priority="P1",
                source_ref="19.4能力验证参加者工作流程分析", branch_values=["能力验证", "测量审核"],
                note={"inferred": True, "branch_dimension": "项目类型", "comment": "源自 e45；序判③；inferred：与e44同动作，已发送为'已发送/待确认'并存的系统侧视角现值；§19.4参加者确认对两分支均适用，双分支共用声明双值（J13）；别名声明后与 t44 同签名（序 6.6，P2 归一化去重）"})
    m.add_trans(tid="t46", entity="E-BMJL", dimension="报名记录样品状态", frm=None, to="待发样", action="报名", role="能力验证参加者",
                preconditions=[precond(text="项目处于报名中状态", ptype="state_ref", ref=state_ref("E-XM", "项目状态", "报名中")),
                               precond(text="实验室处于启用状态", ptype="state_ref", ref=state_ref("E-LAB", "实验室状态", "启用"))],
                expected_results=[],
                traits=["branch"], direction="forward", priority="P0",
                source_ref="19.1实施阶段", branch_values=["能力验证"],
                note={"branch_dimension": "项目类型", "comment": "源自 e46；序判⓪（frm=None）forward；R7⑥：报名记录样品状态initial承载行；R7②兼容条款：J10聚合校验回填同动作全部出生值声明（五面），多面出生见 t22；J3互斥branch_values（测量审核分支见t47）；原「预通知处于未发送状态」前置为邻列驻留值，2026-12-22 删除；2026-12-17 第一性原理裁决：出生句已清——出生断言由渲染期自 action/from/to 元组合成（C35 禁手写），本转换无元组外结果，expected_results 置空"})
    m.add_trans(tid="t47", entity="E-BMJL", dimension="报名记录样品状态", frm=None, to="待发样", action="受理用户测量审核报名", role="项目管理员",
                preconditions=[], expected_results=[],
                traits=["branch"], direction="forward", priority="P0",
                source_ref="19.2项目准备阶段", branch_values=["测量审核"],
                note={"branch_dimension": "项目类型", "comment": "源自 e47；序判⓪（frm=None）forward；R7⑥：平行分支创建，initial 承载见 t46；R7①豁免自报「同动作共创建」：通知状态由本动作同批建立（t36，本实体状态面；项目状态出生已重锚 新建项目/t03——2026-12-14 裁决：首行报名中为台账快照非本动作结果）；R7②兼容条款：J10聚合校验回填全部出生值声明（五面），多面出生见 t23；J3互斥branch_values；2026-12-17 第一性原理裁决：出生句已清——出生断言由渲染期自 action/from/to 元组合成（C35 禁手写），本转换无元组外结果，expected_results 置空"})
    m.add_trans(tid="t48", entity="E-BMJL", dimension="报名记录样品状态", frm="待发样", to="待收样", action="样品发放,作业指导书发送", role="项目管理员",
                preconditions=[precond(text="报名记录样品处于待发样状态", ptype="state_ref", ref=state_ref("E-BMJL", "报名记录样品状态", "待发样"))],
                expected_results=["样品发放"], traits=[], direction="forward", priority="P0",
                source_ref="19.1实施阶段；19.2实施阶段", branch_values=["能力验证", "测量审核"],
                note={"inferred": True, "branch_dimension": "项目类型", "comment": "源自 e48；序判③；inferred依据：流程表无本面列，由§19.3报名记录样品状态枚举＋样品发放行推导（流程表「已发样」为本面 待收样 的台账用词）；样品发放行两分支流程表同现，双分支共用声明双值（J13）"})
    m.add_trans(tid="t49", entity="E-BMJL", dimension="报名记录样品状态", frm="待收样", to="已收样", action="接收样品", role="能力验证参加者",
                preconditions=[precond(text="报名记录样品处于待收样状态", ptype="state_ref", ref=state_ref("E-BMJL", "报名记录样品状态", "待收样"))],
                expected_results=["参加者接收样品"], traits=[], direction="forward", priority="P0",
                source_ref="19.4能力验证参加者工作流程分析", branch_values=["能力验证", "测量审核"],
                note={"branch_dimension": "项目类型", "comment": "源自 e49；序判③；§19.4逐字；已确认孤岛（回查§19.3/§19.4无样品确认语句，不立事件）；已收样出边：归还样品→已还样（t73）、结果提交→无需还样（t74，2026-12-22）；§19.4参加者流程对两分支均适用，双分支共用声明双值（J13）"})
    m.add_trans(tid="t50", entity="E-BMJL", dimension="费用状态", frm=None, to="待缴费", action="报名", role="能力验证参加者",
                preconditions=[precond(text="项目处于报名中状态", ptype="state_ref", ref=state_ref("E-XM", "项目状态", "报名中")),
                               precond(text="实验室处于启用状态", ptype="state_ref", ref=state_ref("E-LAB", "实验室状态", "启用"))],
                expected_results=[],
                traits=["branch"], direction="forward", priority="P0",
                source_ref="19.1实施阶段", branch_values=["能力验证"],
                note={"branch_dimension": "项目类型", "comment": "源自 e50；序判⓪（frm=None）forward；R7⑥：费用状态initial承载行；R7②兼容条款：J10聚合校验回填同动作全部出生值声明（五面），多面出生见 t22；J3互斥branch_values（测量审核分支见t51）；原「预通知处于未发送状态」前置为邻列驻留值，2026-12-22 删除；2026-12-17 第一性原理裁决：出生句已清——出生断言由渲染期自 action/from/to 元组合成（C35 禁手写），本转换无元组外结果，expected_results 置空"})
    m.add_trans(tid="t51", entity="E-BMJL", dimension="费用状态", frm=None, to="待缴费", action="受理用户测量审核报名", role="项目管理员",
                preconditions=[], expected_results=[],
                traits=["branch"], direction="forward", priority="P0",
                source_ref="19.2项目准备阶段", branch_values=["测量审核"],
                note={"branch_dimension": "项目类型", "comment": "源自 e51；序判⓪（frm=None）forward；R7⑥：平行分支创建，initial 承载见 t50；R7①豁免自报「同动作共创建」：通知状态由本动作同批建立（t36，本实体状态面；项目状态出生已重锚 新建项目/t03——2026-12-14 裁决：首行报名中为台账快照非本动作结果）；R7②兼容条款：J10聚合校验回填全部出生值声明（五面），多面出生见 t23；J3互斥branch_values；2026-12-17 第一性原理裁决：出生句已清——出生断言由渲染期自 action/from/to 元组合成（C35 禁手写），本转换无元组外结果，expected_results 置空"})
    m.add_trans(tid="t52", entity="E-BMJL", dimension="费用状态", frm="待缴费", to="已缴费", action="缴费", role="能力验证参加者",
                preconditions=[precond(text="费用处于待缴费状态", ptype="state_ref", ref=state_ref("E-BMJL", "费用状态", "待缴费"))],
                expected_results=["缴费完成"], traits=["audit"], direction="forward", priority="P0",
                source_ref="19.1实施阶段；19.2项目准备阶段", branch_values=["能力验证", "测量审核"],
                note={"branch_dimension": "项目类型", "comment": "源自 e52；序判③；多次付款不重复迁移本面（§20.5.2.1不对付款金额进行校验限制）；缴费行两分支流程表同现（费用状态均=已缴费），双分支共用声明双值（J13）；原聚合级 t11 前置引用随项目样品出生重锚样品制备而退役（2026-12-22）"})
    m.add_trans(tid="t53", entity="E-BMJL", dimension="发票状态", frm=None, to="待开票", action="报名", role="能力验证参加者",
                preconditions=[precond(text="项目处于报名中状态", ptype="state_ref", ref=state_ref("E-XM", "项目状态", "报名中")),
                               precond(text="实验室处于启用状态", ptype="state_ref", ref=state_ref("E-LAB", "实验室状态", "启用"))],
                expected_results=[],
                traits=["branch"], direction="forward", priority="P0",
                source_ref="19.1实施阶段", branch_values=["能力验证"],
                note={"branch_dimension": "项目类型", "comment": "源自 e53；序判⓪（frm=None）forward；R7⑥：发票状态initial承载行；R7②兼容条款：J10聚合校验回填同动作全部出生值声明（五面），多面出生见 t22；J3互斥branch_values（测量审核分支见t54）；原「预通知处于未发送状态」前置为邻列驻留值，2026-12-22 删除；2026-12-17 第一性原理裁决：出生句已清——出生断言由渲染期自 action/from/to 元组合成（C35 禁手写），本转换无元组外结果，expected_results 置空"})
    m.add_trans(tid="t54", entity="E-BMJL", dimension="发票状态", frm=None, to="待开票", action="受理用户测量审核报名", role="项目管理员",
                preconditions=[], expected_results=[],
                traits=["branch"], direction="forward", priority="P0",
                source_ref="19.2项目准备阶段", branch_values=["测量审核"],
                note={"branch_dimension": "项目类型", "comment": "源自 e54；序判⓪（frm=None）forward；R7⑥：平行分支创建，initial 承载见 t53；R7①豁免自报「同动作共创建」：通知状态由本动作同批建立（t36，本实体状态面；项目状态出生已重锚 新建项目/t03——2026-12-14 裁决：首行报名中为台账快照非本动作结果）；R7②兼容条款：J10聚合校验回填全部出生值声明（五面），多面出生见 t23；J3互斥branch_values；2026-12-17 第一性原理裁决：出生句已清——出生断言由渲染期自 action/from/to 元组合成（C35 禁手写），本转换无元组外结果，expected_results 置空"})
    m.add_trans(tid="t55", entity="E-BMJL", dimension="发票状态", frm="待开票", to="已开票", action="发票开具", role="财务管理人员",
                preconditions=[precond(text="发票处于待开票状态", ptype="state_ref", ref=state_ref("E-BMJL", "发票状态", "待开票"))],
                expected_results=["发票开具"], traits=["audit"], direction="forward", priority="P0",
                source_ref="19.1实施阶段；19.2项目准备阶段", branch_values=["能力验证", "测量审核"],
                note={"branch_dimension": "项目类型", "comment": "源自 e55；序判③；流程表费用状态列'已缴费/未缴费'两口径并列：开票不强制已缴费，未对费用状态设门禁；发票开具行两分支流程表同现（发票状态均=已开票），双分支共用声明双值（J13）", "ambiguity": "发票开具行费用状态'已缴费/未缴费'（§19.1，登记册D9）"})
    m.add_trans(tid="t56", entity="E-JFTZ", dimension="缴费通知单状态", frm=None, to="未发送", action="报名", role="能力验证参加者",
                preconditions=[], expected_results=[], traits=["branch"], direction="forward", priority="P0",
                source_ref="19.1实施阶段", branch_values=["能力验证"],
                note={"branch_dimension": "项目类型", "comment": "源自 e56；序判⓪（frm=None）forward；R7①豁免自报「同动作共创建」：判(b)父实体E-BMJL由本动作同批创建（R6同动作拆行共创建），携之即时序倒置；R7⑥：缴费通知单状态initial承载行；R7⑤：报名为缴费通知单状态面首现动作；J3互斥branch_values（测量审核分支见t57）；2026-12-17 第一性原理裁决：出生句已清——出生断言由渲染期自 action/from/to 元组合成（C35 禁手写），本转换无元组外结果，expected_results 置空"})
    m.add_trans(tid="t57", entity="E-JFTZ", dimension="缴费通知单状态", frm=None, to="未发送", action="受理用户测量审核报名", role="项目管理员",
                preconditions=[], expected_results=[], traits=["branch"], direction="forward", priority="P0",
                source_ref="19.2项目准备阶段", branch_values=["测量审核"],
                note={"branch_dimension": "项目类型", "comment": "源自 e57；序判⓪（frm=None）forward；R7①豁免自报「同动作共创建」同t56；R7⑥：平行分支创建，initial 承载见 t56；J3互斥branch_values；2026-12-17 第一性原理裁决：出生句已清——出生断言由渲染期自 action/from/to 元组合成（C35 禁手写），本转换无元组外结果，expected_results 置空"})
    m.add_trans(tid="t58", entity="E-JFTZ", dimension="缴费通知单状态", frm="未发送", to="已发送", action="编制缴纳测量审核费用通知", role="项目管理员",
                preconditions=[precond(text="缴费通知单处于未发送状态", ptype="state_ref", ref=state_ref("E-JFTZ", "缴费通知单状态", "未发送"))],
                expected_results=[], traits=[], direction="forward", priority="P0",
                source_ref="19.2项目准备阶段", branch_values=["测量审核"],
                note={"branch_dimension": "项目类型", "doc_identity": "编制缴纳测量审核费用通知发送的缴费通知单（E-JFTZ缴费通知单状态面，测量审核分支）", "comment": "源自 e58；序判③；2026-12-23 用户裁决（PROC-018）：缴费通知单由项目管理员手动编制发送（19.2第3行「编制缴纳测量审核费用通知」，文件附件=缴费通知书），并非报名审核自动触发——原锚 报名审核 系把报名审核行「缴费通知单=已发送」台账快照误作出生（台账快照≠因果出生）；两分支动作名不同（能力验证分支为推断的 发送缴费通知 t75），按 J3 真分歧拆分；翻状态断言由渲染期自 action/from/to 合成（C35 禁手写），expected_results 置空"})
    m.add_trans(tid="t75", entity="E-JFTZ", dimension="缴费通知单状态", frm="未发送", to="已发送", action="发送缴费通知", role="项目管理员",
                preconditions=[precond(text="缴费通知单处于未发送状态", ptype="state_ref", ref=state_ref("E-JFTZ", "缴费通知单状态", "未发送"))],
                expected_results=[], traits=[], direction="forward", priority="P0",
                source_ref="10项目管理员通知管理：发送缴费通知；19.1实施阶段", branch_values=["能力验证"],
                note={"inferred": True, "branch_dimension": "项目类型", "doc_identity": "发送缴费通知的缴费通知单（E-JFTZ缴费通知单状态面，能力验证分支）", "comment": "源自 e75；序判③；inferred 动作名：19.1流程表无缴费通知单编制/发送行，19.1报名审核行「缴费通知单=已发送」为台账快照（2026-12-23 用户裁决：缴费通知单为手动发送，非报名审核自动触发），动作名取§10项目管理员通知管理职责「发送缴费通知」逐字；测量审核分支对应动作 编制缴纳测量审核费用通知（t58，19.2第3行）；相位=缴费通知单列首现行（19.1第5行报名审核行）脊柱校准；翻状态断言由渲染期自 action/from/to 合成（C35 禁手写），expected_results 置空"})
    m.add_trans(tid="t59", entity="E-PJ", dimension="评价状态", frm=None, to="待评价", action="新建项目", role="项目管理员",
                preconditions=[], expected_results=[], traits=[], direction="forward", priority="P0",
                source_ref="20.7.1项目列表",
                note={"inferred": True, "comment": "源自 e59；序判⓪（frm=None）forward；R7①自报「同动作共创建：新建项目同批建立项目实例（E-XM），项目状态面出生：测量审核分支挂本动作（t03，2026-12-14 裁决重锚）、能力验证分支出生于设计方案编制（t01）——故免携父state_ref（测量审核侧同批出生携之即时序倒置，能力验证侧出生晚于本动作）」；inferred依据：新建项目时选择评价人员即建立评价（§20.7.1'新建项目时项目管理员可以选择评价人员'，第一个被选择的默认为评价组长）；R7⑥：评价状态initial承载行；R7⑤：新建项目为评价状态面首现动作；2026-12-17 第一性原理裁决：出生句已清——出生断言由渲染期自 action/from/to 元组合成（C35 禁手写），本转换无元组外结果，expected_results 置空"})
    m.add_trans(tid="t60", entity="E-PJ", dimension="评价状态", frm="待评价", to="评价中", action="评价人员进行评价", role="评价人员",
                preconditions=[precond(text="评价处于待评价状态", ptype="state_ref", ref=state_ref("E-PJ", "评价状态", "待评价")),
                               precond(text="报名记录处于结果已提交状态", ptype="state_ref", ref=state_ref("E-BMJL", "报名记录状态", "结果已提交")),
                               precond(text="评价组长已完善测试项目及评价细则", ptype="event_ref")],
                expected_results=["评价人员进行评价", "若评分方式=分值，则评价人员按各测试项分值录入评价并累加得分", "若评分方式=权重，则评价人员按各测试项权重加权计算评价"],
                traits=[], direction="forward", priority="P0",
                source_ref="20.7.1.2协同评价",
                note={"comment": "源自 e60；序判③；跨主体门禁E-BMJL.结果已提交落state_ref；评价人员只能修改自己的评价结果（b11）；R12结果差异型：评分方式分支（登记册D8）共用一条，expected_results逐值「若评分方式={值}，则…」声明计分口径，不声明branch_values；共享（能力验证/测量审核评价同规，§20.7项目评价）；2026-12-17 用户裁决：评价状态是E-PJ子状态维度，进入评价中的触发是业务动作评价人员进行评价（流程表行动作），非UI事件、非提交个人评价结果——提交仅保存，状态保持评价中直至组长结果确认关闭（§20.7.1.3）"})
    m.add_trans(tid="t61", entity="E-PJ", dimension="评价状态", frm="评价中", to="已确认", action="结果确认", role="评价组长",
                preconditions=[precond(text="评价处于评价中状态", ptype="state_ref", ref=state_ref("E-PJ", "评价状态", "评价中"))],
                expected_results=["确认后将当前结果正式提交为项目的最终评价结果，项目评价状态关闭"], traits=["audit"], direction="forward", priority="P0",
                source_ref="20.7.1.3评价确认",
                note={"comment": "源自 e61；序判③；expected_results逐字含'项目评价状态关闭'（§20.7.1.3）；评分方式差异止于计分口径（t60已按R12结果差异型声明），状态落点同值"})
    m.add_trans(tid="t62", entity="E-PJ", dimension="评价状态", frm="评价中", to="评价中", action="退回修改", role="评价组长",
                preconditions=[precond(text="评价处于评价中状态", ptype="state_ref", ref=state_ref("E-PJ", "评价状态", "评价中"))],
                expected_results=["当前评价结果保存为历史结果，并开启下一轮评价"], traits=["rollback"], direction="forward", priority="P1",
                source_ref="20.7.1.3评价确认",
                note={"inferred": True, "comment": "源自 e62；序判⑤（frm==to自环跳级，退回修改语义为保存历史并开启下一轮）"})
    m.add_trans(tid="t63", entity="E-LAB", dimension="实验室状态", frm=None, to="待审核", action="新增实验室信息", role="机构",
                preconditions=[], expected_results=["实验室信息创建"], traits=[], direction="forward", priority="P0",
                source_ref="20.3.1实验室信息",
                note={"comment": "源自 e63；序判⓪（frm=None）forward；R7⑥：实验室状态initial承载行；机构提交后需经管理用户审核通过后方可用于项目报名（b10）；R7⑤：新增实验室信息为实验室状态面首现动作"})
    m.add_trans(tid="t64", entity="E-LAB", dimension="实验室状态", frm="退回修改", to="待审核", action="修改实验室信息", role="机构",
                preconditions=[precond(text="实验室处于退回修改状态", ptype="state_ref", ref=state_ref("E-LAB", "实验室状态", "退回修改"))],
                expected_results=["修改后重新提交审核"], traits=[], direction="backward", priority="P1",
                source_ref="20.4.1.3实验室修改",
                note={"inferred": True, "comment": "源自 e64；序判④；inferred依据：审核对象含'机构提交的新增或修改的实验室信息'（§20.4.1.2），退回修改态出边回推"})
    m.add_trans(tid="t65", entity="E-LAB", dimension="实验室状态", frm="启用", to="待审核", action="修改实验室信息", role="机构",
                preconditions=[precond(text="实验室处于启用状态", ptype="state_ref", ref=state_ref("E-LAB", "实验室状态", "启用"))],
                expected_results=["启用状态下修改重新提交审核"], traits=[], direction="backward", priority="P1",
                source_ref="20.4.1.3实验室修改",
                note={"inferred": True, "comment": "源自 e65；序判④；inferred依据：修改按钮对记录可用（§20.4.1.1操作列），启用态修改后需重新审核"})
    m.add_trans(tid="t66", entity="E-LAB", dimension="实验室状态", frm="待审核", to="启用", action="实验室审核", role="管理用户",
                preconditions=[precond(text="实验室处于待审核状态", ptype="state_ref", ref=state_ref("E-LAB", "实验室状态", "待审核")),
                               precond(text="实验室审核结果=通过", ptype="constraint", note={"comment": "分支值条件"})],
                expected_results=["为当前数据生成该数据的快照记录"], traits=["branch", "audit"], direction="forward", priority="P0",
                source_ref="20.4.1.2实验室审核", branch_values=["通过"],
                note={"branch_dimension": "实验室审核结果", "comment": "源自 e66；序判③；审核通过生成快照记录（§20.4.1.2逐字）；R12路径分歧分立；branch_values=[通过]"})
    m.add_trans(tid="t67", entity="E-LAB", dimension="实验室状态", frm="待审核", to="退回修改", action="实验室审核", role="管理用户",
                preconditions=[precond(text="实验室处于待审核状态", ptype="state_ref", ref=state_ref("E-LAB", "实验室状态", "待审核")),
                               precond(text="实验室审核结果=退回修改，必须填写审核意见", ptype="constraint", note={"comment": "分支值条件"})],
                expected_results=[], traits=["branch", "rollback", "audit"], direction="backward", priority="P1",
                source_ref="20.4.1.2实验室审核", branch_values=["退回修改"],
                note={"branch_dimension": "实验室审核结果", "comment": "源自 e67；序判①，语义backward（to=退回修改∈①回退类，实验室审核退回；J20/C13严匹配自报）；退回修改必须填写审核意见（§20.4.1.2逐字，b18）；R12；branch_values=[退回修改]；2026-12-17 第一性原理裁决：出生句已清——出生断言由渲染期自 action/from/to 元组合成（C35 禁手写），本转换无元组外结果，expected_results 置空"})
    m.add_trans(tid="t68", entity="E-LAB", dimension="实验室状态", frm="启用", to="停用", action="停用实验室", role="管理用户",
                preconditions=[precond(text="实验室处于启用状态", ptype="state_ref", ref=state_ref("E-LAB", "实验室状态", "启用"))],
                expected_results=[], traits=[], direction="lateral", priority="P1",
                source_ref="20.4.1.1实验室列表与查询",
                note={"comment": "源自 e68；序判①（'停用'∈①侧挂类→lateral）；停用按钮对启用状态记录显示（§20.4.1.1）；2026-12-17 第一性原理裁决：翻状态句已清——翻状态断言由渲染期自 action/from/to 合成（C35 禁手写），本转换无元组外结果，expected_results 置空"})
    m.add_trans(tid="t69", entity="E-LAB", dimension="实验室状态", frm="停用", to="启用", action="启用实验室", role="管理用户",
                preconditions=[precond(text="实验室处于停用状态", ptype="state_ref", ref=state_ref("E-LAB", "实验室状态", "停用"))],
                expected_results=[], traits=[], direction="resume", priority="P1",
                source_ref="20.4.1.1实验室列表与查询",
                note={"comment": "源自 e69；序判①（'启用'∈①恢复类→resume）；启用按钮对停用状态记录显示；2026-12-17 第一性原理裁决：翻状态句已清——翻状态断言由渲染期自 action/from/to 合成（C35 禁手写），本转换无元组外结果，expected_results 置空"})
    m.add_trans(tid="t70", entity="E-BZ", dimension="标准库状态", frm=None, to="启用", action="新增标准库", role="超级管理员",
                preconditions=[], expected_results=["标准库创建"], traits=[], direction="forward", priority="P1",
                source_ref="20.4.2.2新增标准库",
                note={"comment": "源自 e70；序判⓪（frm=None）forward；R7⑥：标准库状态initial承载行；新增表单状态单选含启用/停用，initial取启用（停用的标准库在项目创建等环节不可被选择，b09）", "ambiguity": "创建即停用口径与initial=启用并列（§20.4.2.2）"})
    m.add_trans(tid="t71", entity="E-BZ", dimension="标准库状态", frm="启用", to="停用", action="停用标准库", role="超级管理员",
                preconditions=[precond(text="标准库处于启用状态", ptype="state_ref", ref=state_ref("E-BZ", "标准库状态", "启用"))],
                expected_results=["确认后状态立即改变，列表刷新"], traits=[], direction="lateral", priority="P2",
                source_ref="20.4.2.5停用/启用标准库",
                note={"comment": "源自 e71；序判①（'停用'∈①侧挂类→lateral）；停用的标准库在项目创建等环节不可被选择（b09）"})
    m.add_trans(tid="t72", entity="E-BZ", dimension="标准库状态", frm="停用", to="启用", action="启用标准库", role="超级管理员",
                preconditions=[precond(text="标准库处于停用状态", ptype="state_ref", ref=state_ref("E-BZ", "标准库状态", "停用"))],
                expected_results=["确认后状态立即改变，列表刷新"], traits=[], direction="resume", priority="P2",
                source_ref="20.4.2.5停用/启用标准库",
                note={"comment": "源自 e72；序判①（'启用'∈①恢复类→resume）"})
    # —— E-BMJL 报名记录样品状态 还样组（续 t46–t49；tid 续号以保持 t50–t62 编号稳定，注册序在 t49 之后保证叙述维 fa 秩 待收样<已收样<已还样<无需还样）——
    m.add_trans(tid="t73", entity="E-BMJL", dimension="报名记录样品状态", frm="已收样", to="已还样", action="归还样品", role="能力验证参加者",
                preconditions=[precond(text="报名记录样品处于已收样状态", ptype="state_ref", ref=state_ref("E-BMJL", "报名记录样品状态", "已收样"))],
                expected_results=[], traits=["branch"], direction="forward", priority="P1",
                source_ref="19.4能力验证参加者工作流程分析；19.1实施阶段", branch_values=["能力验证"],
                note={"inferred": True, "branch_dimension": "项目类型", "comment": "源自 e73；序判③；inferred：§19.4「归还样品：参加者归还样品」为独立于结果提交的还样操作（2026-12-22 用户裁决 PROC-083），19.1结果提交行样品状态列「已还样」即本面值；同动作双落点：项目级 t14（已核查→待核查）；仅§19.1出现→branch_values=[能力验证]；2026-12-17 第一性原理裁决：翻状态句已清——翻状态断言由渲染期自 action/from/to 合成（C35 禁手写），expected_results 置空"})
    m.add_trans(tid="t74", entity="E-BMJL", dimension="报名记录样品状态", frm="已收样", to="无需还样", action="参加者测试与结果提交", role="能力验证参加者",
                preconditions=[precond(text="报名记录样品处于已收样状态", ptype="state_ref", ref=state_ref("E-BMJL", "报名记录样品状态", "已收样"))],
                expected_results=[], traits=["branch"], direction="forward", priority="P1",
                source_ref="19.1实施阶段", branch_values=["能力验证"],
                note={"inferred": True, "branch_dimension": "项目类型", "comment": "源自 e74；序判③；inferred：19.1结果提交行样品状态列「已还样、待核查/无需还样」斜杠或语义——无需还样为参加者测试完成后无需归还样品的记录级值（与已还样并列的替代结局），随结果提交落本面；仅§19.1出现→branch_values=[能力验证]；2026-12-17 第一性原理裁决：翻状态句已清——翻状态断言由渲染期自 action/from/to 合成（C35 禁手写），expected_results 置空"})
    # ===== 序 9 op-转换关联（R14，转换全部落盘后逐实体对照；跨实体 note 点名目标实体）=====
    m.link_op_transition(entity="E-XM", op="新建项目", transitions=["t59", "t03"], note="跨实体：评价状态出生挂E-PJ（同动作建立评价）；测量审核分支项目状态出生挂本动作（t03，2026-12-14 裁决重锚）")
    m.link_op_transition(entity="E-XM", op="设计方案编制", transitions=["t01", "t04"])
    m.link_op_transition(entity="E-XM", op="能力验证计划发布", transitions=["t02"], note="19.1预通知状态列首现为聚合级台账快照（通知状态归E-BMJL，出生挂报名 t35——2026-12-22 裁决）")
    m.link_op_transition(entity="E-XM", op="受理用户测量审核报名", transitions=["t36"], note="跨实体：E-BMJL通知状态出生挂本动作（t36，2026-12-22 裁决通知状态归报名记录级）；报名记录/缴费通知单出生见E-BMJL/E-JFTZ同名op；项目状态出生已重锚 新建项目/t03（2026-12-14 裁决）")
    m.link_op_transition(entity="E-XM", op="能力验证预通知", transitions=["t05", "t40", "t41"], note="跨实体：E-BMJL通知状态（t40 别名声明后与 t41 同签名，P2 归一化去重——序 6.6）；项目状态推进 t05；测量审核分支发送动作=测量审核预通知（t06/t42/t43）；t27 已重锚 样品发放,作业指导书发送（2026-12-22 裁决 PROC-056）")
    m.link_op_transition(entity="E-XM", op="测量审核预通知", transitions=["t06", "t42", "t43"], note="跨实体：E-BMJL通知状态；项目状态推进 t06（测量审核分支，2026-12-17 重锚；2026-12-22 动作按分支命名）")
    m.link_op_transition(entity="E-XM", op="样品制备", transitions=["t11"])
    m.link_op_transition(entity="E-XM", op="样品核查", transitions=["t13"], note="叙事锚 narr_anchor_action（2026-12-22 裁决 PROC-063）见 t13 note")
    m.link_op_transition(entity="E-XM", op="样品领用登记", transitions=["t12"], note="项目样品状态出生（t12）；t37 通知进入审核已重锚 作业指导书编制（2026-12-22 裁决 PROC-055）")
    m.link_op_transition(entity="E-XM", op="作业指导书编制", transitions=["t37"], note="跨实体：E-BMJL通知状态（预通知提请审核，2026-12-22 裁决）")
    m.link_op_transition(entity="E-XM", op="审核预通知", transitions=["t38", "t39"], note="跨实体：E-BMJL通知状态（审核对象=预通知）")
    m.link_op_transition(entity="E-XM", op="接收能力验证计划并确认", transitions=["t44", "t45"], note="跨实体：E-BMJL通知状态（通知确认，非项目级——2026-12-22 裁决 PROC-082）")
    m.link_op_transition(entity="E-XM", op="样品发放,作业指导书发送", transitions=["t27", "t48"], note="跨实体：E-BMJL报名记录状态（结果待提交，2026-12-22 重锚）与报名记录样品状态")
    m.link_op_transition(entity="E-XM", op="编制结果报告", transitions=["t07", "t32"], note="跨实体：E-BMJL报名记录状态")
    m.link_op_transition(entity="E-XM", op="编制结果通知单", transitions=["t08", "t33"], note="跨实体：E-BMJL报名记录状态")
    m.link_op_transition(entity="E-XM", op="项目验收总结", transitions=["t09"])
    m.link_op_transition(entity="E-XM", op="记录归档", transitions=["t10"])
    m.link_op_transition(entity="E-BMJL", op="报名", transitions=["t22", "t35", "t46", "t50", "t53", "t56"], note="跨实体：E-JFTZ缴费通知单状态；同动作共创建五面（含通知状态 t35）")
    m.link_op_transition(entity="E-BMJL", op="受理用户测量审核报名", transitions=["t23", "t36", "t47", "t51", "t54", "t57"], note="跨实体：E-JFTZ缴费通知单状态；同动作共创建五面（含通知状态 t36，本实体）；项目状态出生已重锚 新建项目/t03（2026-12-14 裁决）")
    m.link_op_transition(entity="E-BMJL", op="报名审核", transitions=["t25", "t26"], note="（原跨实体 t58 缴费通知单发送已重锚 编制缴纳测量审核费用通知/发送缴费通知——2026-12-23 用户裁决：手动发送，非报名审核自动触发）")
    m.link_op_transition(entity="E-BMJL", op="编制缴纳测量审核费用通知", transitions=["t58"], note="跨实体：E-JFTZ缴费通知单状态（手动编制发送，19.2第3行；2026-12-23 用户裁决）")
    m.link_op_transition(entity="E-BMJL", op="发送缴费通知", transitions=["t75"], note="跨实体：E-JFTZ缴费通知单状态（能力验证分支手动发送，inferred 动作名取§10通知管理职责）")
    m.link_op_transition(entity="E-BMJL", op="撤销报名", transitions=["t24"])
    m.link_op_transition(entity="E-BMJL", op="缴费", transitions=["t52"], note="（原跨实体 E-XM样品状态出生 t11 已重锚样品制备，2026-12-22）")
    m.link_op_transition(entity="E-BMJL", op="发票开具", transitions=["t55"])
    m.link_op_transition(entity="E-BMJL", op="参加者测试与结果提交", transitions=["t28", "t74"], note="无需还样为本实体记录级（t74）；原跨实体 E-XM样品状态 t17–t19 已退役（2026-12-22）")
    m.link_op_transition(entity="E-BMJL", op="参加者测试与结果提交，返样", transitions=["t29", "t15"], note="跨实体：E-XM项目样品状态回流待核查（t15）")
    m.link_op_transition(entity="E-BMJL", op="结果报告回收", transitions=["t30"], note="（原跨实体 E-XM样品状态 t21 已退役：回收行已核查为再核查快照，2026-12-22）")
    m.link_op_transition(entity="E-BMJL", op="提交结果报告", transitions=["t31"])
    m.link_op_transition(entity="E-BMJL", op="发放结果报告和证书", transitions=["t34"])
    m.link_op_transition(entity="E-BMJL", op="接收样品", transitions=["t49"])
    m.link_op_transition(entity="E-BMJL", op="归还样品", transitions=["t73", "t14"], note="跨实体：E-XM项目样品状态回流待核查（t14）")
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
    # ===== 序 10 因果（R13：Q1→Q2→Q3，命中即止；同(frm,to)去重仅升级）=====
    # 回喂②（下游洞4校验发现）：E-BMJL→E-JFTZ 候选因果经 R13 鉴别全止，零调用豁免（D11）——
    #   创建初始化（t22/t23→t56/t57）＝序5判定(b) composition 1:1 的 lifecycle 语义，下游 lifecycle lane 专职承载；
    #   手动发送缴费通知单（编制缴纳测量审核费用通知→t58 / 发送缴费通知→t75）＝同动作拆行（R6/R7），
    #   由 op_link E-BMJL.编制缴纳测量审核费用通知→t58 / 发送缴费通知→t75 与 t58/t75 前置
    #   state_ref(E-JFTZ.未发送) 承载，非跨动作级联（2026-12-23 用户裁决：原锚 报名审核 为台账快照误判，已重锚）；
    #   E-XM.报名中→报名记录创建门禁已由XC x01表达（Q2不另写因果）。
    # ===== 序 11 约束（BR/invalid；restrictive 自报格式见§5.4；分支维度回写注 branch_dimension）=====
    # 回访①：因果鉴别 [待写入] 标记核销——跨实体门禁（E-XM.报名中、E-LAB.启用、E-BMJL.结果已提交、E-XM.待核查）均已由 Y 侧 transition precondition（state_ref）表达，按 R13 Q2 止于已表达，无残留标记
    # 联动 XC（生产者≠持有者；target_condition=新值）：
    m.add_xc(xid="x01", source_entity="E-XM",
             source_transition="t02", source_state="报名中",
             target_entity="E-BMJL", target_dimension="报名记录状态",
             target_transition="t22", target_condition="报名待审核",
             xc_source="联动",
             desc="项目进入报名中后联动开启报名记录创建，新记录初始化为报名待审核",
             source_ref="19.1实施阶段")
    # 4.5判说明：实验室启用方可报名（§20.3.1）已落t22/t35/t46/t50/t53的E-LAB.启用 state_ref前置（镜像XC由框架补）；E-BMJL.结果已提交→评价（§20.7.1.2）已落t60前置（镜像XC由框架补）——均按R13 Q2止于已表达，不再另立4.5判XC
    # 系统行为 BR（restrictive=True 形态：量化强制触发，note 注命中原词；enforcement 免传）：
    m.add_br(bid="b01", category="notification",
             kind="auto",
             desc="系统在每天上午9点对系统中的证书信息进行查询，如证书距到期时间等于30天则通过邮件方式对用户进行提醒，并抄送项目管理员",
             entities_involved=["E-BMJL"], source_ref="20.5.2.3；20.6.2.3", restrictive=True,
             note={"comment": "restrictive命中'每天上午9点'（量化强制触发）；category判通知；无状态落点，不入台账/operations；提醒标题=证书到期提醒，提醒内容含证书编号与到期日；§20.5.2.3与§20.6.2.3同文重复"})
    m.add_br(bid="b02", category="notification",
             kind="auto",
             desc="管理人员对用户报名项目操作后，对于需要告知用户的节点使用短信方式对用户进行通知",
             entities_involved=["E-BMJL"], source_ref="20.5.3.2；20.6.3.2", restrictive=False,
             note={"branch_dimension": "报名审核结果", "comment": "操作节点通知：报名审核（通过/退回修改）、发样通知、测试结果审核（通过/退回）、结果通知单发布，短信文案逐字见原文；报名审核结果分支（t25/t26）由本BR承载用户告知语义；与E-BMJL各转换expected_results互补，通知语义由BR承载"})
    m.add_br(bid="b03", category="notification",
             kind="auto",
             desc="用户通过表单或审核一个已存在的任务，生成一个新的审核任务，系统发送短信通知相关负责人",
             entities_involved=["E-TASK"], source_ref="20.9.1.3增加任务提醒", restrictive=False,
             bound_op="批量审核",  # 触发=审核操作生成新审核任务（无时间触发词）；效果=短信通知
             note={"comment": "任务创建提醒；短信内容：'您有一个新的xxx审核任务，请及时处理'，xxx为审核类型名称（如结果通知单审核）；无状态落点"})
    m.add_br(bid="b04", category="validation",
             kind="reject",
             desc="测试项删除时，含有子项的记录不允许删除",
             entities_involved=["E-CS"], source_ref="20.4.2.10删除测试项", restrictive=True,
             note={"comment": "restrictive命中'不允许删除'；标准库测试项删除前置校验"})
    m.add_br(bid="b05", category="validation",
             kind="reject",
             desc="子领域测试项删除前会做前置判断，存在子项的数据不可以删除",
             entities_involved=["E-CS"], source_ref="20.4.3.4删除测试项", restrictive=True,
             note={"comment": "restrictive命中'不可以删除'；与b04同规异章（§20.4.2.10/§20.4.3.4）"})
    m.add_br(bid="b06", category="validation",
             kind="reject",
             desc="消息发送页面左侧消息发送区，接收人1和接收人2不能同时为空",
             entities_involved=["E-XM"], source_ref="20.5.1.4优化消息发送功能", restrictive=True,
             note={"comment": "restrictive命中'不能同时为空'", "ambiguity": "§20.6.1.2测量审核消息发送接收人1为必填，§20.5.1.4能力验证为不能同时为空，两口径并列由框架收集"})
    m.add_br(bid="b07", category="validation",
             kind="reject",
             desc="缴费单退款的退款金额为必填，不能为大于当前缴费金额",
             entities_involved=["E-JFJL"], source_ref="20.10.2.3缴费单退款", restrictive=True,
             note={"comment": "restrictive命中'不能为大于'"})
    m.add_br(bid="b08", category="computation",
             kind="compute",
             desc="实际付款=付款金额-退款金额，多次退款金额做累加处理",
             entities_involved=["E-JFJL"], source_ref="20.10.2.3缴费单退款", restrictive=False,
             note={"comment": "退款金额使用红色字体且大于0时显示（display由UI承载）；退款后更新项目费用为实际付款金额"})
    m.add_br(bid="b09", category="validation",
             kind="reject",
             desc="停用的标准库在项目创建等环节不可被选择",
             entities_involved=["E-BZ", "E-XM"], constrained_entity="E-BZ", source_ref="20.4.2.5停用/启用标准库", restrictive=True,
             note={"comment": "restrictive命中'不可被选择'；多实体BR：操作对象=标准库，使用方=项目创建"})
    m.add_br(bid="b10", category="validation",
             kind="gate",
             desc="机构新增/修改实验室信息后需经管理用户审核通过后方可用于项目报名",
             entities_involved=["E-LAB", "E-BMJL"], constrained_entity="E-LAB", source_ref="20.3.1实验室信息", restrictive=True,
             gated_transition_id="t22",  # 局部标签：_assign_ids 按注册序改写为正式号（原手写 T-022 为位置号，转换增删后漂移——2026-12-22）；文本无状态词；关联被门禁的报名转换用例（XC-021~023 已表达启用前置）
             note={"comment": "restrictive命中'需经'；跨实体门禁已由t22/t35/t46/t50/t53的E-LAB.启用 state_ref前置表达（R13 Q2止于已表达，镜像XC由框架补）"})
    m.add_br(bid="b11", category="authorization",
             kind="reject",
             desc="评价人员只能对自己的评价结果进行修改，不能查看和修改其他评价人员的评价结果",
             entities_involved=["E-PJ"], constrained_entity="E-PJ", source_ref="20.7.1.2协同评价", restrictive=True,
             note={"role": ["评价人员"], "comment": "restrictive命中'只能'/'不能'；authorization角色放note.role"})
    m.add_br(bid="b12", category="usability",
             kind="show",
             desc="在项目管理数据列表为已结束的项目记录提供文件整理按钮",
             entities_involved=["E-XM"], source_ref="20.5.1.1；20.6.1.1", restrictive=False,
             note={"branch_dimension": "项目类型", "comment": "文件整理入口门禁：项目状态=已结束（生产者t09/t10）；项目类型两分支（能力验证§20.5.1.1/测量审核§20.6.1.1）镜像同规；'归档任务已开启'为功能文案单句不立状态面"})
    m.add_br(bid="b13", category="usability",
             kind="show",
             desc="在详情页提供消息发送按钮，未结束的项目可以进行消息发送",
             entities_involved=["E-XM"], source_ref="20.5.1.4；20.6.1.2", restrictive=False,
             note={"branch_dimension": "项目类型", "comment": "消息发送入口门禁：未结束（项目状态≠已结束）；项目类型两分支（能力验证§20.5.1.4/测量审核§20.6.1.2）镜像同规"})
    m.add_br(bid="b14", category="display",
             kind="show",
             desc="评价列表中被标记为调整状态的评价细则将显示不同的背景颜色",
             entities_involved=["E-PJ"], source_ref="20.7.1.2协同评价", restrictive=False,
             note={"comment": "category判display；纯展示规则"})
    m.add_br(bid="b15", category="computation",
             kind="compute",
             desc="成绩区间统计规则由一个低值、一个高值组成，判断规则为大于等于低值，小于高值",
             entities_involved=["E-PJ"], source_ref="20.7.1.3评价确认", restrictive=False,
             note={"branch_dimension": "评分方式", "comment": "评价组长可在调整统计规则弹窗中配置；用于动态统计报名实验室得分的区间分布；评分方式分支（分值/权重，t60计分口径）决定得分口径，本BR按该口径统计"})
    m.add_br(bid="b16", category="authorization",
             kind="reject",
             desc="信息发送记录页面只有系统管理员和项目管理员可以查看",
             entities_involved=["E-XXJL"], constrained_entity="E-XXJL", source_ref="20.4.4.1信息发送记录", restrictive=True,
             note={"role": ["系统管理人员", "项目管理员"], "comment": "restrictive命中'只有'（仅当语义）；authorization角色放note.role；'系统管理员'按§17口径归一为系统管理人员（登记册D6）"})
    m.add_br(bid="b17", category="validation",
             kind="show",
             desc="批量处理页面选择列中只有已上传对应文件且未提交审核的记录才可以被选定",
             entities_involved=["E-BMJL"], constrained_entity="E-BMJL", source_ref="20.5.1.3项目批量操作", restrictive=True,
             note={"comment": "restrictive命中'只有'（仅当语义）；批量提交审核前置；如没有选择记录将提示用户选择记录信息"})
    m.add_br(bid="b18", category="validation",
             kind="reject",
             desc="实验室审核退回修改时必须填写审核意见",
             entities_involved=["E-LAB"], constrained_entity="E-LAB", source_ref="20.4.1.2实验室审核", restrictive=True,
             note={"branch_dimension": "实验室审核结果", "comment": "restrictive命中'必须'；退回修改分支（t67）的强制输入校验；同规两处（§20.4.1.2主文与审核窗口'退回修改'选项明细逐字，评审队列br_gap即后者，不重复立BR）；选项明细另载'实验室状态变更为已退回'——与字段定义'退回修改'口径并列已注维度note ambiguity"})
    m.add_br(bid="b19", category="usability",
             kind="confirm",
             desc="删除操作时，系统可提示警示框「您确认删除记录吗？操作不可恢复！」，用户点击确认后，平台才执行删除操作",
             entities_involved=["E-CS"], constrained_entity="E-CS", source_ref="3.6可用性要求", restrictive=True,
             note={"comment": "restrictive命中'不可恢复'/'才执行'（警示框强制确认门禁：点击确认后才执行删除）；§3.6完备提示信息通用条款逐字（J2回喂定位锚）；通用删除确认要求，落点示例为测试项删除（b04/b05同域二次确认）；无状态落点"})
    # invalid：全文无"不允许/不可以从X到Y"明文状态转换禁止句，按§4序11判据零登记（"不允许删除"类为操作前置校验，归BR b04/b05；零调用豁免见登记册D7）
    # ===== 裁决登记册 =====
    # [D1] 类型：信号冲突 | 情形：§19.3枚举行名'通知状态'分组于报名记录状态组，而流程表列名'预通知状态'且该列首现于能力验证计划发布行（早于报名记录创建动作） | 裁决：按R1证据序①承载判定——通知状态并入E-BMJL.预通知状态唯一承载，记录级自报名创建起生效；列名与枚举行名差异注于维度note | 引用：R1、R2
    # [D1] 修订：C32回喂改判——预通知状态承载改锚E-XM（项目级），出生动作=能力验证计划发布（能力验证分支，19.1列首现行）/受理用户测量审核报名（测量审核分支，19.2首行）；原记录级承载裁决废止；报名/受理报名行'预通知状态=未发送'改判驻留值（t22前置门禁）；引用：R1、R2、C32
    # [D1] 再修订（2026-12-22 用户裁决 PROC-055/060/069/082）：通知状态回归报名记录级 E-BMJL.通知状态（§19.3枚举行归「报名记录状态」组），出生=报名/受理用户测量审核报名（同动作共创建）；19.1计划发布行与19.2发票开具行的「未发送」为记录创建前的聚合级台账快照（台账快照≠因果出生，C32 增实体创建行豁免）；修订版的 C32 回喂改判废止——列首现早于实体创建行是快照而非挂错实体；待审核的出生动作=作业指导书编制（预通知提请审核）；测量审核分支发送动作按分支命名 测量审核预通知；引用：R1、R2、C32
    # [D12] 类型：语义冲突 | 情形：流程表样品状态列混载项目级值（待核查/已核查，§19.3「验证项目状态/样品状态」）与报名记录级值（待发样/已发样/已还样/无需还样，§19.3「报名记录样品状态」）；缴费行首现 待核查、结果提交行首现 已还样 | 裁决（2026-12-22 用户裁决 PROC-049/083）：项目上的样品与报名记录样品不是一个含义——E-XM.样品状态只承载两值，记录级值归 E-BMJL.报名记录样品状态（叙述维）；出生/迁移锚挂因果动作（样品制备/样品领用登记→待核查，样品核查→已核查，归还样品→已还样/回流待核查），台账行只作快照转录；引用：R1、R6、§2.4
    # [D13] 类型：语义冲突 | 情形：19.1第8行/19.2第10行「能力验证预通知」行报名记录状态首现 结果待提交，样品核查行（第9/11行）位于其后 | 裁决（2026-12-22 用户裁决 PROC-056/063）：结果待提交的因果动作=样品发放,作业指导书发送（t27 重锚）；样品核查按流程表核查行定位（预通知之后、发放之前）——相位脊柱（set_phase_config.spine）使表维相位=出生动作行的主维相位，核查行与发放行同相位、叙事位取本行即得文档顺序；原「紧跟样品出生」叙事锚退役（台账行序≠因果顺序仅适用于快照列值，核查行动作本身即因果位） | 引用：R1、§5.4
    # [D14] 类型：顺序根因 | 情形：测量审核 预通知发送/确认（通知状态列首现秩 3/4）排到 样品发放（P1）、结果提交（P3）之后；能力验证 确认（P2）晚于发放（P1）——各列首现秩跨列不可比 | 裁决（2026-12-22 用户裁决 PROC-069「预通知穿插」根因）：相位脊柱校准——P1 _context.phase_config.spine 声明主维列，P2 表维 fa 按出生动作行的主维相位赋值，同行多列同相位；行内先后由 S2 叙事钟与 S3 依赖决定。未声明脊柱的数据源保持列内秩。附则：①回退生产者（归还/撤销/退回/返样）不作相位下限也不作出生行证据（已核查→待核查 回环不得抬高 待核查）；②生产者全为回退且有正向后继的回退态（结果退回修改←回收，→重提）取 from+1，使 重提/回收 排在 结果提交 之后，消除二者互为 guard 依赖被断环器乱序；③叙述维有生产动作行证据者（报名记录样品状态 待收样←样品发放行）同样按行校准，无表证状态保留动作步骤秩 | 引用：P2 _spine_apply、S0.3b
    # [D15] 类型：顺序根因 | 情形：EO 手工 min_phase（编制结果报告 5/发放 6/结果提交 4…）是旧列内秩梯的快照，相位脊柱校准后 TO 相位变化而 min_phase 不随动，EO 反而排到自身 TO 之后（P4–P6） | 裁决（2026-12-22）：EO min_phase 全部退役——EO 相位 = max(锚态相位, 关联转换下限)，关联转换下限（link_op_transition 声明，与 TO 同一解析 _resolve_phase_for_transition）是效果相位单源，脊柱校准只改 fa 即自动随动；stage_hint 只保留 anchor_state（兼管 Given 替换） | 引用：S1 _linked_transition_floor、_apply_stage_hint
    # [D2] 类型：语义优先 | 情形：t04（报名中→待开始）按R11③④枚举序判backward，与§19.2测量审核先受理报名后方案设计的流程语义冲突 | 裁决：语义forward，comment已按§5.4严匹配档自报 | 引用：R11
    # [D3] 类型：语义优先 | 情形：t31（结果退回修改→结果已提交）按R11③④枚举序判backward，与退回修改后重新提交为流程推进的语义冲突 | 裁决：语义forward，comment已按§5.4严匹配档自报 | 引用：R11
    # [D4] 类型：语义优先 | 情形：t43（已审核→待确认）按R11③④枚举序判backward（枚举序将待确认列于已审核前），与发送后待确认是流程推进的语义冲突 | 裁决：语义forward，comment已按§5.4严匹配档自报 | 引用：R11
    # [D5] 类型：信号冲突 | 情形：平行流程创建次序互逆——§19.1项目状态首现=设计方案编制（待开始），§19.2首现=受理用户测量审核报名（报名中）；R7⑥要求initial取文档首现分支 | 裁决：initial=待开始由t01承载，t03保留为测量审核分支创建转换（frm=None携branch_values）并注'平行分支创建，initial 承载见 t01'；样品状态initial同理由t11承载、t12注指 | 引用：R7⑥、R12
    # [D6] 类型：规则缺位 | 情形：§20.4.4.1'只有系统管理员和项目管理员可以查看'与§17'系统管理人员'为跨章节称谓，角色别名归并细则限定同章同指 | 裁决：类推同指判定目的归并系统管理员←系统管理人员（发送记录页面挂§20.4系统管理菜单，b16授权角色与§17系统管理职责同指），r13注册、b16/E-XXJL查询op note.role取归一名 | 引用：缺位：类推自序3角色别名归并
    # [D7] 类型：豁免 | 情形：序 11 add_invalid 零调用——全文无「不允许从X到Y/不可以从X到Y」明文状态转换禁止句（'不允许删除'类为操作前置校验，归b04/b05） | 裁决：零调用豁免 | 引用：§4 序 11 零调用处置
    # [D8] 类型：信号冲突 | 情形：§20.7.1'支持分值和权重两种评价方式'可作R3属性亦可作R4②分支维度，R4②明示计分口径维度禁止以'不改路径'为由降为属性 | 裁决：注册评分方式分支维度（impact_scope=转换结果），t60按R12结果差异型逐值声明计分口径，E-PJ不存评价方式属性 | 引用：R4、R12
    # [D9] 类型：信号冲突 | 情形：§19.1发票开具行费用状态'已缴费/未缴费'两口径并列（开票不强制已缴费），斜杠或语义读法两可 | 裁决：并列保留A/B（§2.3斜杠消歧出口3），未对费用状态设门禁，t55 note注ambiguity | 引用：§2.3、R5
    # [D10] 类型：信号冲突 | 情形：E-XM→E-PJ语义为评价随新建项目同批建立（§20.7.1，判(b)），但评价建模有独立创建转换t59（frm=None无指向A的state_ref前置），C17机械四元判定落入(d) | 裁决：从回喂改判reference+configuration_source；共创建语义由t59 note「同动作共创建」与序9 op_link（新建项目→t59）承载，不因改判丢失 | 引用：§4 序 5、C17
    # [D11] 类型：语义重复（下游洞4） | 情形：E-BMJL→E-JFTZ 同时落序5判定(b) composition 1:1（下游lifecycle lane）与序10因果（auto lane），p1因果首次流入下游义务模型后两lane各生成同边T-022→T-056的CO（causal_type auto/lifecycle跨型冲突） | 裁决：因果不写（R13命中即止，add_causal零调用豁免）——创建初始化由SR lifecycle承载；手动发送缴费通知单为同动作拆行，由op_link（E-BMJL 编制缴纳测量审核费用通知→t58 / 发送缴费通知→t75）与t58/t75前置E-JFTZ.未发送承载（2026-12-23 重锚：原 报名审核→t58 为台账快照误判） | 引用：R13、§4序5/序9、洞4校验
    return m
