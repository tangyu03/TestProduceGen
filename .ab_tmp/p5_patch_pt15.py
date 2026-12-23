# -*- coding: utf-8 -*-
"""pt15 数据层重构补丁（2026-12-22 用户裁决 PROC-049/055/056/060/063/069/082/083）。
按行号整段替换（行号基于补丁前文件），每段 assert 首行锚文本，防止错位。"""
import io, sys

P = r"C:\Users\15831\Documents\code\TestProduceGen\srs_data\pt_srsv15.py"
src = io.open(P, encoding="utf-8", newline="").read()
nl = "\r\n" if "\r\n" in src else "\n"
L = src.split(nl)


OPS = []


def rep(a, b, anchor, new):
    """登记 1-based 闭区间 [a,b] 替换（应用时自底向上，先行号不漂移），先断言第 a 行含 anchor。"""
    OPS.append((a, b, anchor, new))


# ── 事件：E-XM 样品状态 ──
rep(34, 51, "E-XM 项目 / 样品状态", """    # —— E-XM 项目 / 样品状态（§19.3「验证项目状态/样品状态」：待核查，已核查——项目级样品状态面。流程表样品状态列混载报名记录级值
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
    #      结果报告回收→已核查 为台账快照（再核查复用 e13）""")

# ── e27 ──
rep(61, 62, "e27", """    # e27：报名成功→结果待提交 的因果动作=样品发放,作业指导书发送（参加者收到样品与指导书后方可测试提交；两分支流程表结果待提交值在样品发放行仍在；
    #      预通知行的首现为台账位——2026-12-22 用户裁决 PROC-056：预通知不是结果待提交的原因，亦不以项目样品待核查为门禁）
    m.add_event(eid="e27", entity="E-BMJL", dimension="报名记录状态", action="样品发放,作业指导书发送", actor="项目管理员", precondition="报名成功", consequence="结果待提交", source_ref="19.1实施阶段；19.2实施阶段")""")

# ── 事件：E-BMJL 通知状态 ──
rep(73, 92, "预通知状态（§19.3枚举行", """    # —— E-BMJL 报名记录 / 通知状态（§19.3枚举行「通知状态」归「报名记录状态」组；流程表列名「预通知状态」。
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
    m.add_event(eid="e45", entity="E-BMJL", dimension="通知状态", action="接收能力验证计划并确认", actor="能力验证参加者", precondition="已发送", consequence="已确认", source_ref="19.4能力验证参加者工作流程分析")""")

# ── 事件：报名记录样品状态（93-98）──
rep(93, 93, "报名记录样品状态（§19.3枚举：待发样", """    # —— E-BMJL 报名记录 / 报名记录样品状态（§19.3枚举：待发样、待收样、已收样、已确认；已还样/无需还样为流程表台账推导值）——""")
rep(96, 96, "e48：inferred", """    # e48：inferred——流程表无本面列，由§19.3枚举＋样品发放行推导（流程表「已发样」为本面 待收样 的台账用词）""")
# 在 e49 之后追加 e73/e74（e49 现为第 98 行，未移动）
rep(98, 98, 'eid="e49"', """    m.add_event(eid="e49", entity="E-BMJL", dimension="报名记录样品状态", action="接收样品", actor="能力验证参加者", precondition="待收样", consequence="已收样", source_ref="19.4能力验证参加者工作流程分析")
    # e73/e74（eid 续号与 t73/t74 对应，保持 t50–t62 编号稳定）：2026-12-22 用户裁决（PROC-083）——还样的触发不是结果提交，而是独立操作「归还样品」（§19.4）；
    #      19.1结果提交行样品状态列「已还样、待核查/无需还样」：已还样由归还样品产生，无需还样为测试完成后无需归还的替代结局
    m.add_event(eid="e73", entity="E-BMJL", dimension="报名记录样品状态", action="归还样品", actor="能力验证参加者", precondition="已收样", consequence="已还样", source_ref="19.4能力验证参加者工作流程分析；19.1实施阶段")
    m.add_event(eid="e74", entity="E-BMJL", dimension="报名记录样品状态", action="参加者测试与结果提交", actor="能力验证参加者", precondition="已收样", consequence="无需还样", source_ref="19.1实施阶段")""")

# ── 实体 E-XM ──
rep(177, 177, 'm.add_entity(id="E-XM"', """    m.add_entity(id="E-XM", name="项目", desc="能力验证/测量审核业务项目，承载项目状态与样品状态两个状态面（§19.3状态类型列「验证项目状态」组；通知状态为报名记录级状态面，归E-BMJL承载——2026-12-22 用户裁决）", type="core",""")
rep(197, 203, '"dimension_name": "样品状态"', """                     {"dimension_name": "样品状态", "states": ["待核查", "已核查"],
                      "initial": "待核查", "terminal": [], "inferred": [],
                      "note": {"comment": "枚举§19.3「验证项目状态/样品状态」行：待核查，已核查——项目级样品状态面；2026-12-22 用户裁决（PROC-049）：项目上的样品与报名记录样品不是一个含义，流程表样品状态列混载的记录级值（待发样/已发样/已还样/无需还样）归 E-BMJL.报名记录样品状态承载，不入本维；出生动作=样品制备（能力验证，§11）/样品领用登记（测量审核），19.1缴费行「待核查」为台账快照；归还样品回流待核查后复用样品核查再核查（19.2回收行「已核查」为再核查快照，不立转换）"}},""")

# ── E-XM 操作 ──
# 207 之后插入 样品制备；208 计划发布；209 受理；211 作业指导书；212 能力验证预通知；212 后插入 测量审核预通知；213 审核；214 接收确认；215 核查；216 领用登记；217 发放
rep(207, 217, 'op(name="设计方案编制"', """                     op(name="设计方案编制", category="crud", expected_results=[], source_ref="19.1方案设计阶段；19.2方案设计阶段", note=N(role=["策划人员"], comment="能力验证分支为项目状态出生动作，测量审核分支为报名中→待开始推进（R12平行流程型）；对应转换 t01；t04；2026-12-17 第一性原理裁决：纯翻状态操作——翻状态断言由渲染期自关联转换元组合成（C35 禁手写），expected_results 置空")),
                     op(name="样品制备", category="crud", expected_results=[], stage_hint={"anchor_state": {"entity": "E-XM", "dimension": "项目状态", "state": "待开始"}}, source_ref="19.1方案设计阶段；11样品制备人员", note=N(role=["样品制备人员"], comment="§11样品制备人员：编制样品制备方案，执行样品制备；§19.1方案设计阶段含样品制备方案；项目级样品状态出生动作（2026-12-22 用户裁决 PROC-049：缴费不是项目级样品状态变化的原因，19.1缴费行「待核查」为台账快照）；方案设计阶段执行，锚项目待开始；对应转换 t11；纯出生句操作——出生断言由渲染期自关联转换元组合成（C35 禁手写），expected_results 置空")),
                     op(name="能力验证计划发布", category="crud", expected_results=["发布能力验证计划通知或邀请函"], stage_hint={"anchor_state": {"entity": "E-XM", "dimension": "项目状态", "state": "待开始"}, "min_phase": 1}, source_ref="19.1实施阶段", note=N(role=["项目管理员"], comment="文件附件：能力验证计划通知或邀请函；19.1预通知状态列首现 未发送 为记录创建前的聚合级台账快照（通知状态为报名记录级，出生挂报名 t35——2026-12-22 裁决）；对应转换 t02；min_phase=1 迁自被清散文锚「项目状态变为报名中」(P1)")),
                     op(name="受理用户测量审核报名", category="crud", expected_results=[], source_ref="19.2项目准备阶段", note=N(role=["项目管理员"], comment="同动作共创建：通知状态随本动作建立（R6同动作拆行；2026-12-22 裁决通知状态归报名记录级）；项目状态出生已重锚新建项目（t03，2026-12-14 用户裁决：报名中与是否有用户报名无关，首行报名中为台账快照）；报名记录/缴费通知单出生见E-BMJL/E-JFTZ同名op；对应转换 t36（跨实体：E-BMJL.通知状态）；2026-12-17 第一性原理裁决：纯出生句操作——出生断言由渲染期自关联转换元组合成（C35 禁手写），expected_results 置空")),
                     op(name="任务通知书编制", category="file", expected_results=["任务通知书生成"], source_ref="19.1项目准备阶段；19.2项目准备阶段", note=N(role=["策划人员"], comment="category①file：产出任务通知书文件；无状态落点按落点判定③入operations")),
                     op(name="作业指导书编制", category="crud", expected_results=["作业指导书生成", "生成一个新的审核任务"], stage_hint={"anchor_state": {"entity": "E-BMJL", "dimension": "通知状态", "state": "未发送"}, "min_phase": 1}, source_ref="19.2实施阶段；3.2角色权限；20.9.1.3增加任务提醒", note=N(role=["策划人员"], comment="产制作业指导书文件并提请预通知审核（§3.2审核类型含通知审核；§20.9.1.3「生成一个新的审核任务」逐字），兼迁移通知状态按落点判定归crud；2026-12-22 用户裁决（PROC-055）：待审核的是预通知（§7技术主管审核能力验证计划邀请函或通知），其进入审核的因果动作=本动作——19.2领用登记行「待审核」为台账快照位；对应转换 t37（跨实体：E-BMJL.通知状态）；min_phase=1 取通知状态出生后首位（未发送=P0，2026-12-22 按新维 fa 复算）")),
                     op(name="能力验证预通知", category="crud", expected_results=[], stage_hint={"min_phase": 2}, source_ref="19.1实施阶段", note=N(role=["项目管理员"], comment="文件附件：预通知、用户信息表；对应转换 t05；t40；t41（跨实体：E-BMJL.通知状态——2026-12-22 裁决通知状态为报名记录级；t27 已重锚 样品发放,作业指导书发送；测量审核分支发送动作按分支命名 测量审核预通知）；「已发送/待确认」同格同阶段，经 add_state_alias 并入「待确认」（序 6.6，P2 归一化）；2026-12-17 第一性原理裁决：纯翻状态操作——翻状态断言由渲染期自关联转换元组合成（C35 禁手写），expected_results 置空；min_phase=2 迁自被清散文锚「项目状态变为进行中」(P2，t05 进行中为表维追加秩；2026-12-22 复算，原 P2 锚「报名记录状态变为结果待提交」已随 t27 迁出)")),
                     op(name="测量审核预通知", category="crud", expected_results=[], stage_hint={"min_phase": 2}, source_ref="19.2实施阶段；20.6.2.2", note=N(inferred=True, role=["项目管理员"], comment="inferred 动作名：19.2流程表第10行动作逐字为「能力验证预通知」（文档沿用能力验证用语；附件列为「预通知」，§20.6.2.2/§20.6.3.1测量审核参加者侧亦称「预通知文件」），2026-12-22 用户裁决（PROC-060）：测量审核分支按分支命名，转录层照录原词并追加本推断动作（C33 ⑤）；对应转换 t06；t42；t43（跨实体：E-BMJL.通知状态）；纯翻状态操作——翻状态断言由渲染期自关联转换元组合成（C35 禁手写），expected_results 置空；min_phase=2 迁自被清散文锚「项目状态变为进行中」(P2)")),
                     op(name="审核预通知", category="crud", expected_results=["预通知审核退回或审核通过"], source_ref="19.2实施阶段", note=N(inferred=True, role=["技术主管"], comment="inferred：'待审核/退回/已审核'或语义回推，§7技术主管审核能力验证计划邀请函或通知——审核对象=预通知（2026-12-22 用户裁决 PROC-055/069：待审核/退回/已审核均为报名记录的通知状态）；对应转换 t38；t39（跨实体：E-BMJL.通知状态）")),
                     op(name="接收能力验证计划并确认", category="crud", expected_results=[], stage_hint={"anchor_state": {"entity": "E-BMJL", "dimension": "通知状态", "state": "待确认"}, "min_phase": 2}, source_ref="19.4能力验证参加者工作流程分析", note=N(role=["能力验证参加者"], comment="确认交互但迁移通知状态（§19.4接收确认→流程表已确认落点），按落点判定归crud；对应转换 t44；t45（跨实体：E-BMJL.通知状态；别名声明后与 t44 同签名，P2 归一化去重）；2026-12-22 用户裁决（PROC-082）：确认的是报名记录的通知接收，非项目级状态（登记册D1修订废止）；参加者侧确认动作；2026-12-17 第一性原理裁决：纯翻状态操作——翻状态断言由渲染期自关联转换元组合成（C35 禁手写），expected_results 置空；min_phase=2 取效果态已确认的相位（19.1第10行首现=秩2；2026-12-22 通知状态迁 E-BMJL 后按新维 fa 复算，原 P3 锚随旧维失效）")),
                     op(name="样品核查", category="crud", expected_results=[], stage_hint={"min_phase": 1}, source_ref="19.1实施阶段；19.2实施阶段", note=N(role=["样品制备人员"], comment="产出核查记录表；对应转换 t13；2026-12-17 第一性原理裁决：纯翻状态操作——翻状态断言由渲染期自关联转换元组合成（C35 禁手写），expected_results 置空；min_phase=1 迁自被清散文锚「样品状态变为已核查」(P1，2026-12-22 按项目级两值维 fa 复算；原「、待发样」为记录级值已迁出)")),
                     op(name="样品领用登记", category="crud", expected_results=[], stage_hint={"anchor_state": {"entity": "E-XM", "dimension": "项目状态", "state": "待开始"}, "min_phase": 1}, source_ref="19.2实施阶段", note=N(role=["样品管理员"], comment="测量审核分支项目样品出生动作（出入库登记）；对应转换 t12（t37 通知进入审核已重锚 作业指导书编制，2026-12-22 裁决 PROC-055）；2026-12-17 第一性原理裁决：纯出生句操作——出生断言由渲染期自关联转换元组合成（C35 禁手写），expected_results 置空；min_phase=1 取锚态项目待开始的相位（19.2第7行=秩1；原 P4 锚「预通知状态变为待审核」已随 t37 迁出）")),
                     op(name="样品发放,作业指导书发送", category="crud", expected_results=[], stage_hint={"anchor_state": {"entity": "E-BMJL", "dimension": "报名记录样品状态", "state": "待发样"}, "min_phase": 2}, source_ref="19.1实施阶段；19.2实施阶段", note=N(role=["项目管理员"], comment="文件附件：快递单号或者软件访问路径；对应转换 t27；t48（跨实体：E-BMJL报名记录状态 结果待提交——2026-12-22 用户裁决 PROC-056 重锚自能力验证预通知；E-BMJL报名记录样品状态 待收样）；2026-12-17 第一性原理裁决：纯翻状态操作——翻状态断言由渲染期自关联转换元组合成（C35 禁手写），expected_results 置空；min_phase=2 取效果态结果待提交的相位（2026-12-22 复算，原 P3 锚「样品状态变为已发样」为记录级值已迁出）")),""")

# ── 实体 E-BMJL ──
rep(234, 234, 'm.add_entity(id="E-BMJL"', """    m.add_entity(id="E-BMJL", name="报名记录", desc="参加者报名形成的业务记录，承载报名记录状态、报名记录样品状态、通知状态、费用状态、发票状态五个状态面（§19.3报名记录状态组含通知状态行；2026-12-22 用户裁决通知状态归报名记录级，登记册D1修订的项目级承载废止）", type="core",""")
rep(249, 251, '"dimension_name": "报名记录样品状态"', """                     {"dimension_name": "报名记录样品状态", "states": ["待发样", "待收样", "已收样", "已确认", "已还样", "无需还样"],
                      "initial": "待发样", "terminal": ["已还样", "无需还样"], "inferred": ["已还样", "无需还样"],
                      "note": {"comment": "枚举§19.3报名记录样品状态行（待发样、待收样、已收样、已确认）；已还样/无需还样为§19.1结果提交行样品状态列台账推导值（inferred，成对标注：note即依据）——2026-12-22 用户裁决（PROC-083）：还样是独立操作「归还样品」（§19.4），已还样由其产生，无需还样随结果提交；已确认为孤岛——回查§19.3/§19.4，接收样品语句止于已收样，无样品确认语句，不立事件"}},
                     {"dimension_name": "通知状态", "states": ["未发送", "待确认", "待审核", "退回", "已审核", "已批准", "已发送", "已确认"],
                      "initial": "未发送", "terminal": ["已确认"], "inferred": ["已发送", "已确认"],
                      "note": {"comment": "枚举§19.3「报名记录状态/通知状态」行——报名记录级状态面（2026-12-22 用户裁决：通知状态归报名记录，登记册D1修订的项目级承载废止），流程表列名「预通知状态」；出生值未发送随报名记录创建（报名/受理用户测量审核报名），19.1计划发布行与19.2发票开具行的「未发送」为记录创建前的聚合级台账快照；已发送/已确认为流程表台账推导值；已批准为孤岛——回查§19.3枚举与§6实验室负责人'批准能力验证计划邀请函或通知'职责，无流程表落点语句，不立事件；「已发送」经 add_state_alias 声明并入「待确认」（转录照录、P2 归一化，见序 6.6）", "ambiguity": "参加者侧确认动作名沿用§19.4「接收能力验证计划并确认」，测量审核分支原文未另名（§19.5为图片），两分支共用同一动作"}},""")

# E-BMJL 操作：260 报名；261 受理；268 结果提交；269 返样；270 回收；273 接收样品后插入 归还样品
rep(260, 261, 'op(name="报名"', """                     op(name="报名", category="crud", expected_results=["报名记录创建"], source_ref="19.1实施阶段", note=N(role=["能力验证参加者"], comment="文件附件：报名表；跨主体门禁E-XM.报名中/E-LAB.启用（§20.3.1）；同动作共创建五面：报名记录状态/报名记录样品状态/通知状态/费用状态/发票状态（t22/t46/t35/t50/t53，R7①同动作共创建免携）")),
                     op(name="受理用户测量审核报名", category="crud", expected_results=["报名记录创建"], source_ref="19.2项目准备阶段", note=N(role=["项目管理员"], comment="同动作共创建：报名记录/缴费通知单/通知状态随本动作建立（t23/t36/t47/t51/t54/t57）；项目状态出生已重锚 新建项目/t03（2026-12-14 裁决：首行报名中为台账快照非本动作结果）；对应转换 t23；t36；t47；t51；t54；t57")),""")
rep(268, 270, 'op(name="参加者测试与结果提交"', """                     op(name="参加者测试与结果提交", category="crud", expected_results=[], stage_hint={"anchor_state": {"entity": "E-BMJL", "dimension": "报名记录状态", "state": "结果待提交"}, "min_phase": 4}, source_ref="19.1实施阶段", note=N(role=["能力验证参加者"], comment="文件附件：测试结果，报名表盖章版；对应转换 t28；t74（无需还样，本实体记录级）；2026-12-17 第一性原理裁决：纯翻状态操作——翻状态断言由渲染期自关联转换元组合成（C35 禁手写），expected_results 置空；min_phase=4 取效果态最大相位（结果已提交 P3、无需还样 P4 叙述维；2026-12-22 复算，原「样品状态变为已还样」项目级锚已退役）")),
                     op(name="参加者测试与结果提交，返样", category="crud", expected_results=[], stage_hint={"min_phase": 3}, source_ref="19.2实施阶段", note=N(role=["能力验证参加者"], comment="测量审核动作逐字含'，返样'，与能力验证拆行；对应转换 t29；t15（跨实体：E-XM项目样品状态回流待核查）；2026-12-17 第一性原理裁决：纯翻状态操作——翻状态断言由渲染期自关联转换元组合成（C35 禁手写），原手写句「样品返样待核查」清除，expected_results 置空；min_phase=3 迁自被清散文锚「报名记录状态变为结果已提交」(P3)")),
                     op(name="结果报告回收", category="crud", expected_results=["结果已提交或结果退回修改"], source_ref="19.1报告编制和结果通知；19.2报告编制和结果通知", note=N(role=["项目管理员"], comment="接收参加者提交的结果报告（§10物品管理）；19.2回收行样品状态=已核查为归还样品再核查的台账快照（再核查复用样品核查 t13），不立转换（2026-12-22）"), stage_hint={"anchor_state": {"entity": "E-BMJL", "dimension": "报名记录状态", "state": "结果已提交"}}),""")
rep(273, 273, 'op(name="接收样品"', """                     op(name="接收样品", category="crud", expected_results=[], stage_hint={"min_phase": 2}, source_ref="19.4能力验证参加者工作流程分析", note=N(role=["能力验证参加者"], comment="逐字：接收样品：参加者接收样品；2026-12-17 第一性原理裁决：纯翻状态操作——翻状态断言由渲染期自关联转换元组合成（C35 禁手写），expected_results 置空；min_phase=2 迁自被清散文锚「报名记录样品状态变为已收样」(P2)")),
                     op(name="归还样品", category="crud", expected_results=[], stage_hint={"anchor_state": {"entity": "E-BMJL", "dimension": "报名记录样品状态", "state": "已收样"}, "min_phase": 3}, source_ref="19.4能力验证参加者工作流程分析", note=N(inferred=True, role=["能力验证参加者"], comment="§19.4逐字「归还样品：参加者归还样品」——独立于结果提交的还样操作（2026-12-22 用户裁决 PROC-083：还样的触发不是结果提交）；同动作双落点：记录级 t73（已收样→已还样）、项目级 t14（跨实体：E-XM.样品状态 已核查→待核查回流再核查）；纯翻状态操作——翻状态断言由渲染期自关联转换元组合成（C35 禁手写），expected_results 置空；min_phase=3 取效果态已还样的叙述维相位")),""")

# ── 流程表 19.1 ──
rep(476, 477, '"row": 3', """        {"row": 3, "actions": ["能力验证计划发布"],
         "note": {"comment": "预通知状态列首现 未发送：记录创建前的聚合级台账快照（通知状态为报名记录级，出生挂报名行 t35；2026-12-22 裁决）"},
         "values": {"E-XM.项目状态": ["报名中"], "E-BMJL.通知状态": ["未发送"]}},""")
rep(487, 489, '"row": 6', """        {"row": 6, "actions": ["缴费"],
         "note": {"comment": "缴费行「待核查」为项目级样品状态台账快照（出生挂样品制备 t11；缴费不是项目样品状态变化的原因，2026-12-22 用户裁决 PROC-049）"},
         "values": {"E-XM.样品状态": ["待核查"],
                    "E-BMJL.费用状态": ["已缴费"]}},""")
rep(493, 495, '"row": 8', """        {"row": 8, "actions": ["能力验证预通知"],
         "values": {"E-BMJL.通知状态": ["已发送", "待确认"],  # 原文同格斜杠对「已发送/待确认」逐值拆录（同格同阶段，序 6.6 别名声明并入待确认）
                    "E-BMJL.报名记录状态": ["结果待提交"]}},""")  # 结果待提交首现于本行为台账位，因果动作=样品发放（t27，2026-12-22）
rep(496, 497, '"row": 9', """        {"row": 9, "actions": ["样品核查"],
         "note": {"comment": "格原文『已核查、待发样』：已核查为项目级样品状态；待发样为报名记录样品状态台账值（E-BMJL.报名记录样品状态，叙述型维度不入列，出生=报名 t46）"},
         "values": {"E-XM.样品状态": ["已核查"]}},""")
rep(498, 500, '"row": 10', """        {"row": 10, "actions": ["样品发放,作业指导书发送"],
         "note": {"comment": "格原文『已发样』为报名记录样品状态台账用词（§19.3枚举值 待收样，t48），不入项目级样品状态列"},
         "values": {"E-BMJL.通知状态": ["已确认"]}},""")
rep(501, 503, '"row": 11', """        {"row": 11, "actions": ["参加者测试与结果提交"],
         "note": {"comment": "格原文『已还样、待核查/无需还样』：已还样/无需还样为报名记录样品状态值（t73/t74）；待核查为项目级回流值（归还样品 t14）"},
         "values": {"E-XM.样品状态": ["待核查"],
                    "E-BMJL.报名记录状态": ["结果已提交"]}},""")

# ── 流程表 19.2 ──
rep(530, 532, '"row": 5', """        {"row": 5, "actions": ["发票开具"],
         "note": {"comment": "预通知状态列首现 未发送：聚合级台账快照（记录级出生挂受理报名 t36；2026-12-22 裁决）"},
         "values": {"E-BMJL.通知状态": ["未发送"],
                    "E-BMJL.发票状态": ["已开票"]}},""")
rep(536, 538, '"row": 8', """        {"row": 8, "actions": ["样品领用登记"],
         "note": {"comment": "通知状态 待审核 为台账快照位：进入审核的因果动作=作业指导书编制（t37，2026-12-22 裁决 PROC-055），领用登记不是原因"},
         "values": {"E-XM.样品状态": ["待核查"],
                    "E-BMJL.通知状态": ["待审核"]}},""")
rep(539, 540, '"row": 9', """        {"row": 9, "actions": ["作业指导书编制"],
         "values": {"E-BMJL.通知状态": ["退回", "已审核"]}},""")
rep(541, 543, '"row": 10', """        {"row": 10, "actions": ["能力验证预通知", "测量审核预通知"],
         "note": {"comment": "推断动作：本行动作逐字为『能力验证预通知』（文档沿用能力验证用语，附件列为『预通知』），测量审核分支按分支命名追加『测量审核预通知』（2026-12-22 用户裁决 PROC-060；C33 ⑤）"},
         "values": {"E-BMJL.通知状态": ["已发送", "待确认"],  # 原文同格斜杠对「已发送/待确认」逐值拆录（同格同阶段，序 6.6 别名声明并入待确认）
                    "E-BMJL.报名记录状态": ["结果待提交"]}},""")
rep(544, 545, '"row": 11', """        {"row": 11, "actions": ["样品核查"],
         "note": {"comment": "格原文『已核查、待发样』：已核查为项目级样品状态；待发样为报名记录样品状态台账值（叙述型维度不入列）"},
         "values": {"E-XM.样品状态": ["已核查"]}},""")
rep(546, 548, '"row": 12', """        {"row": 12, "actions": ["样品发放,作业指导书发送"],
         "note": {"comment": "格原文『已发样』为报名记录样品状态台账用词（待收样，t48），不入项目级样品状态列"},
         "values": {"E-BMJL.通知状态": ["已确认"]}},""")
rep(549, 550, '"row": 13', """        {"row": 13, "actions": ["参加者测试与结果提交，返样"],
         "values": {"E-XM.样品状态": ["待核查"],
                    "E-BMJL.报名记录状态": ["结果已提交"]}},""")
rep(551, 552, '"row": 14', """        {"row": 14, "actions": ["结果报告回收"],
         "note": {"comment": "样品状态 已核查 为归还样品再核查的台账快照（再核查复用 t13，不立转换；2026-12-22）"},
         "values": {"E-XM.样品状态": ["已核查"],
                    "E-BMJL.报名记录状态": ["结果退回修改"]}},""")

# ── 别名 ──
rep(571, 573, 'm.add_state_alias(', """    m.add_state_alias(entity="E-BMJL", dimension="通知状态", alias="已发送", canonical="待确认",
                      source_ref="19.1实施阶段；19.2实施阶段；20.5通知状态枚举",
                      note={"comment": "2026-12-15 用户裁决：流程表「已发送/待确认」同格同阶段（发送者/接收者双视角），§20.5/§19.3 官方枚举值域无「已发送」——并入「待确认」单一状态；2026-12-22 维度随通知状态归报名记录级（E-BMJL.通知状态）"})""")

# ── 转换 t11–t21 → t11–t15 ──
rep(627, 688, 'tid="t11"', """    m.add_trans(tid="t11", entity="E-XM", dimension="样品状态", frm=None, to="待核查", action="样品制备", role="样品制备人员",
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
                note={"branch_dimension": "项目类型", "narr_anchor_action": {"能力验证": "设计方案编制", "测量审核": "样品领用登记"}, "comment": "源自 e13；序判③；2026-12-22 用户裁决（PROC-063：样品核查太靠后）：流程表样品状态列的 待发样 为报名记录样品状态值，不入本维（原 t14 退役）；样品核查行两分支流程表同现，双分支共用声明双值（J13）；叙事锚 narr_anchor_action——核查紧跟项目样品出生（样品制备/领用登记）之后、预通知与发放之前执行，流程表核查行（19.1第9行/19.2第11行）是台账记录位非因果顺序，S2 叙事位取锚动作行（台账行序≠因果顺序）"})
    m.add_trans(tid="t14", entity="E-XM", dimension="样品状态", frm="已核查", to="待核查", action="归还样品", role="能力验证参加者",
                preconditions=[precond(text="样品处于已核查状态", ptype="state_ref", ref=state_ref("E-XM", "样品状态", "已核查"))],
                expected_results=[], traits=["branch"], direction="backward", priority="P1",
                source_ref="19.4能力验证参加者工作流程分析；19.1实施阶段", branch_values=["能力验证"],
                note={"inferred": True, "branch_dimension": "项目类型", "comment": "源自 e14；序判④，语义backward（归还样品回流待核查再核查，与退回语义相容无冲突；J20/C13严匹配自报）；inferred：19.1结果提交行样品状态列「已还样、待核查/无需还样」中的 待核查 为项目级回流值，§19.4「归还样品：参加者归还样品」为独立于结果提交的还样操作（2026-12-22 用户裁决 PROC-083：还样的触发不是结果提交）；同动作双落点：记录级 t73（已收样→已还样）、项目级本转换；仅§19.1出现→branch_values=[能力验证]；2026-12-17 第一性原理裁决：翻状态句已清——翻状态断言由渲染期自 action/from/to 合成（C35 禁手写），expected_results 置空"})
    m.add_trans(tid="t15", entity="E-XM", dimension="样品状态", frm="已核查", to="待核查", action="参加者测试与结果提交，返样", role="能力验证参加者",
                preconditions=[precond(text="样品处于已核查状态", ptype="state_ref", ref=state_ref("E-XM", "样品状态", "已核查"))],
                expected_results=[], traits=["branch"], direction="backward", priority="P1",
                source_ref="19.2实施阶段", branch_values=["测量审核"],
                note={"branch_dimension": "项目类型", "comment": "源自 e15；序判④；19.2第13行「参加者测试与结果提交，返样」样品状态=待核查直给（返样回流再核查）；测量审核action逐字含'，返样'（R6）；branch_values=[测量审核]；2026-12-17 第一性原理裁决：翻状态句已清——翻状态断言由渲染期自 action/from/to 合成（C35 禁手写），expected_results 置空"})
    # t16–t21 退役（2026-12-22 重构）：t15/t16 已发样、t17–t19 已还样/无需还样（记录级值迁 E-BMJL.报名记录样品状态 t48/t73/t74）、
    # t20 返样（并入 t15 项目级回流）、t21 回收行已核查（台账快照，再核查复用 t13）""")

# ── t22 前置 ──
rep(692, 692, '"E-XM", "预通知状态", "未发送"', """                               precond(text="实验室处于启用状态", ptype="state_ref", ref=state_ref("E-LAB", "实验室状态", "启用"))],""")
rep(696, 696, "源自 e22", """                note={"branch_dimension": "项目类型", "comment": "源自 e22；序判⓪（frm=None）forward；R7①：判(c)免携父state_ref，跨主体门禁E-XM.报名中/E-LAB.启用落preconditions（§20.3.1'需经管理用户审核通过后方可用于项目报名'）；原「预通知处于未发送状态」前置为邻列驻留值（通知状态随本动作同批创建 t35，携之即时序倒置），2026-12-22 删除；R7②：多面出生值首条承载逐面声明（面名照维度注册名，按流程表列序，五面）；R7⑥：报名记录状态initial承载行；R7⑤：报名为报名记录状态面首现动作；R7③④不涉（无分支实义单据差异）；J3互斥branch_values（测量审核分支报名出生见t23）"})""")
rep(701, 701, "源自 e23", """                note={"branch_dimension": "项目类型", "comment": "源自 e23；序判⓪（frm=None）forward；R7①豁免自报「同动作共创建」：通知状态由本动作同批建立（t36，本实体状态面，无父实体门禁；项目状态出生已重锚 新建项目/t03，2026-12-14 裁决）；R7⑥：平行分支创建，initial 承载见 t22；R7②兼容条款：多面出生值逐面声明（五面，与t36/t47/t51/t54互含）；R7⑤：受理报名为测量审核分支首现动作；J3互斥branch_values"})""")

# ── t27 ──
rep(721, 726, 'tid="t27"', """    m.add_trans(tid="t27", entity="E-BMJL", dimension="报名记录状态", frm="报名成功", to="结果待提交", action="样品发放,作业指导书发送", role="项目管理员",
                preconditions=[precond(text="报名记录处于报名成功状态", ptype="state_ref", ref=state_ref("E-BMJL", "报名记录状态", "报名成功"))],
                expected_results=[], traits=[], direction="forward", priority="P0",
                source_ref="19.1实施阶段；19.2实施阶段", branch_values=["能力验证", "测量审核"],
                note={"inferred": True, "branch_dimension": "项目类型", "comment": "源自 e27；序判③；2026-12-22 用户裁决（PROC-056）：报名成功→结果待提交 的因果动作重锚 样品发放,作业指导书发送（参加者收到样品与指导书后方可测试提交；两分支流程表结果待提交值在样品发放行仍在），原锚 能力验证预通知 行（19.1第8行/19.2第10行）为台账首现位非因果（台账快照≠因果出生）；原前置「项目样品处于待核查状态」为邻列驻留值，非本面门禁，删除；样品发放行两分支流程表同现（报名记录状态均=结果待提交），双分支共用声明双值（J13）；2026-12-17 第一性原理裁决：翻状态句已清——翻状态断言由渲染期自 action/from/to 合成（C35 禁手写），expected_results 置空"})""")

# ── t28 note 中对 t17-t19 的引用 ──
rep(731, 731, "源自 e28", """                note={"branch_dimension": "项目类型", "comment": "源自 e28；序判③；§19.2对应行为'参加者测试与结果提交，返样'变体（t29分立，R6），本行仅§19.1出现→[能力验证]；记录级无需还样出边见 t74（2026-12-22）"})""")

# ── t35–t49 整段 ──
rep(764, 850, 'tid="t35"', """    m.add_trans(tid="t35", entity="E-BMJL", dimension="通知状态", frm=None, to="未发送", action="报名", role="能力验证参加者",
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
                note={"branch_dimension": "项目类型", "comment": "源自 e49；序判③；§19.4逐字；已确认孤岛（回查§19.3/§19.4无样品确认语句，不立事件）；已收样出边：归还样品→已还样（t73）、结果提交→无需还样（t74，2026-12-22）；§19.4参加者流程对两分支均适用，双分支共用声明双值（J13）"})""")

# ── t50/t51/t53/t54 ──
rep(854, 854, '"E-XM", "预通知状态", "未发送"', """                               precond(text="实验室处于启用状态", ptype="state_ref", ref=state_ref("E-LAB", "实验室状态", "启用"))],""")
rep(858, 858, "源自 e50", """                note={"branch_dimension": "项目类型", "comment": "源自 e50；序判⓪（frm=None）forward；R7⑥：费用状态initial承载行；R7②兼容条款：J10聚合校验回填同动作全部出生值声明（五面），多面出生见 t22；J3互斥branch_values（测量审核分支见t51）；原「预通知处于未发送状态」前置为邻列驻留值，2026-12-22 删除；2026-12-17 第一性原理裁决：出生句已清——出生断言由渲染期自 action/from/to 元组合成（C35 禁手写），本转换无元组外结果，expected_results 置空"})""")
rep(863, 863, "源自 e51", """                note={"branch_dimension": "项目类型", "comment": "源自 e51；序判⓪（frm=None）forward；R7⑥：平行分支创建，initial 承载见 t50；R7①豁免自报「同动作共创建」：通知状态由本动作同批建立（t36，本实体状态面；项目状态出生已重锚 新建项目/t03——2026-12-14 裁决：首行报名中为台账快照非本动作结果）；R7②兼容条款：J10聚合校验回填全部出生值声明（五面），多面出生见 t23；J3互斥branch_values；2026-12-17 第一性原理裁决：出生句已清——出生断言由渲染期自 action/from/to 元组合成（C35 禁手写），本转换无元组外结果，expected_results 置空"})""")
rep(872, 872, '"E-XM", "预通知状态", "未发送"', """                               precond(text="实验室处于启用状态", ptype="state_ref", ref=state_ref("E-LAB", "实验室状态", "启用"))],""")
rep(876, 876, "源自 e53", """                note={"branch_dimension": "项目类型", "comment": "源自 e53；序判⓪（frm=None）forward；R7⑥：发票状态initial承载行；R7②兼容条款：J10聚合校验回填同动作全部出生值声明（五面），多面出生见 t22；J3互斥branch_values（测量审核分支见t54）；原「预通知处于未发送状态」前置为邻列驻留值，2026-12-22 删除；2026-12-17 第一性原理裁决：出生句已清——出生断言由渲染期自 action/from/to 元组合成（C35 禁手写），本转换无元组外结果，expected_results 置空"})""")
rep(881, 881, "源自 e54", """                note={"branch_dimension": "项目类型", "comment": "源自 e54；序判⓪（frm=None）forward；R7⑥：平行分支创建，initial 承载见 t53；R7①豁免自报「同动作共创建」：通知状态由本动作同批建立（t36，本实体状态面；项目状态出生已重锚 新建项目/t03——2026-12-14 裁决：首行报名中为台账快照非本动作结果）；R7②兼容条款：J10聚合校验回填全部出生值声明（五面），多面出生见 t23；J3互斥branch_values；2026-12-17 第一性原理裁决：出生句已清——出生断言由渲染期自 action/from/to 元组合成（C35 禁手写），本转换无元组外结果，expected_results 置空"})""")

# ── t52 note 引用 ──
rep(868, 868, "源自 e52", """                note={"branch_dimension": "项目类型", "comment": "源自 e52；序判③；多次付款不重复迁移本面（§20.5.2.1不对付款金额进行校验限制）；缴费行两分支流程表同现（费用状态均=已缴费），双分支共用声明双值（J13）；原聚合级 t11 前置引用随项目样品出生重锚样品制备而退役（2026-12-22）"})""")

# ── t73/t74 追加在 t72 之后 ──
rep(971, 971, "源自 e72", """                note={"comment": "源自 e72；序判①（'启用'∈①恢复类→resume）"})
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
                note={"inferred": True, "branch_dimension": "项目类型", "comment": "源自 e74；序判③；inferred：19.1结果提交行样品状态列「已还样、待核查/无需还样」斜杠或语义——无需还样为参加者测试完成后无需归还样品的记录级值（与已还样并列的替代结局），随结果提交落本面；仅§19.1出现→branch_values=[能力验证]；2026-12-17 第一性原理裁决：翻状态句已清——翻状态断言由渲染期自 action/from/to 合成（C35 禁手写），expected_results 置空"})""")

# ── 序 9 op 链接 ──
rep(975, 982, 'op="能力验证计划发布"', """    m.link_op_transition(entity="E-XM", op="能力验证计划发布", transitions=["t02"], note="19.1预通知状态列首现为聚合级台账快照（通知状态归E-BMJL，出生挂报名 t35——2026-12-22 裁决）")
    m.link_op_transition(entity="E-XM", op="受理用户测量审核报名", transitions=["t36"], note="跨实体：E-BMJL通知状态出生挂本动作（t36，2026-12-22 裁决通知状态归报名记录级）；报名记录/缴费通知单出生见E-BMJL/E-JFTZ同名op；项目状态出生已重锚 新建项目/t03（2026-12-14 裁决）")
    m.link_op_transition(entity="E-XM", op="能力验证预通知", transitions=["t05", "t40", "t41"], note="跨实体：E-BMJL通知状态（t40 别名声明后与 t41 同签名，P2 归一化去重——序 6.6）；项目状态推进 t05；测量审核分支发送动作=测量审核预通知（t06/t42/t43）；t27 已重锚 样品发放,作业指导书发送（2026-12-22 裁决 PROC-056）")
    m.link_op_transition(entity="E-XM", op="测量审核预通知", transitions=["t06", "t42", "t43"], note="跨实体：E-BMJL通知状态；项目状态推进 t06（测量审核分支，2026-12-17 重锚；2026-12-22 动作按分支命名）")
    m.link_op_transition(entity="E-XM", op="样品制备", transitions=["t11"])
    m.link_op_transition(entity="E-XM", op="样品核查", transitions=["t13"], note="叙事锚 narr_anchor_action（2026-12-22 裁决 PROC-063）见 t13 note")
    m.link_op_transition(entity="E-XM", op="样品领用登记", transitions=["t12"], note="项目样品状态出生（t12）；t37 通知进入审核已重锚 作业指导书编制（2026-12-22 裁决 PROC-055）")
    m.link_op_transition(entity="E-XM", op="作业指导书编制", transitions=["t37"], note="跨实体：E-BMJL通知状态（预通知提请审核，2026-12-22 裁决）")
    m.link_op_transition(entity="E-XM", op="审核预通知", transitions=["t38", "t39"], note="跨实体：E-BMJL通知状态（审核对象=预通知）")
    m.link_op_transition(entity="E-XM", op="接收能力验证计划并确认", transitions=["t44", "t45"], note="跨实体：E-BMJL通知状态（通知确认，非项目级——2026-12-22 裁决 PROC-082）")
    m.link_op_transition(entity="E-XM", op="样品发放,作业指导书发送", transitions=["t27", "t48"], note="跨实体：E-BMJL报名记录状态（结果待提交，2026-12-22 重锚）与报名记录样品状态")""")
rep(987, 988, 'op="报名"', """    m.link_op_transition(entity="E-BMJL", op="报名", transitions=["t22", "t35", "t46", "t50", "t53", "t56"], note="跨实体：E-JFTZ缴费通知单状态；同动作共创建五面（含通知状态 t35）")
    m.link_op_transition(entity="E-BMJL", op="受理用户测量审核报名", transitions=["t23", "t36", "t47", "t51", "t54", "t57"], note="跨实体：E-JFTZ缴费通知单状态；同动作共创建五面（含通知状态 t36，本实体）；项目状态出生已重锚 新建项目/t03（2026-12-14 裁决）")""")
rep(991, 991, 'op="缴费"', """    m.link_op_transition(entity="E-BMJL", op="缴费", transitions=["t52"], note="（原跨实体 E-XM样品状态出生 t11 已重锚样品制备，2026-12-22）")""")
rep(993, 995, 'op="参加者测试与结果提交"', """    m.link_op_transition(entity="E-BMJL", op="参加者测试与结果提交", transitions=["t28", "t74"], note="无需还样为本实体记录级（t74）；原跨实体 E-XM样品状态 t17–t19 已退役（2026-12-22）")
    m.link_op_transition(entity="E-BMJL", op="参加者测试与结果提交，返样", transitions=["t29", "t15"], note="跨实体：E-XM项目样品状态回流待核查（t15）")
    m.link_op_transition(entity="E-BMJL", op="结果报告回收", transitions=["t30"], note="（原跨实体 E-XM样品状态 t21 已退役：回收行已核查为再核查快照，2026-12-22）")""")
rep(998, 998, 'op="接收样品"', """    m.link_op_transition(entity="E-BMJL", op="接收样品", transitions=["t49"])
    m.link_op_transition(entity="E-BMJL", op="归还样品", transitions=["t73", "t14"], note="跨实体：E-XM项目样品状态回流待核查（t14）")""")

# ── b10 局部标签 ──
rep(1078, 1078, 'gated_transition_id="T-022"', """             gated_transition_id="t22",  # 局部标签：_assign_ids 按注册序改写为正式号（原手写 T-022 为位置号，转换增删后漂移——2026-12-22）；文本无状态词；关联被门禁的报名转换用例（XC-021~023 已表达启用前置）""")

# ── 登记册 D1 再修订 ──
rep(1128, 1128, "[D1] 修订", """    # [D1] 修订：C32回喂改判——预通知状态承载改锚E-XM（项目级），出生动作=能力验证计划发布（能力验证分支，19.1列首现行）/受理用户测量审核报名（测量审核分支，19.2首行）；原记录级承载裁决废止；报名/受理报名行'预通知状态=未发送'改判驻留值（t22前置门禁）；引用：R1、R2、C32
    # [D1] 再修订（2026-12-22 用户裁决 PROC-055/060/069/082）：通知状态回归报名记录级 E-BMJL.通知状态（§19.3枚举行归「报名记录状态」组），出生=报名/受理用户测量审核报名（同动作共创建）；19.1计划发布行与19.2发票开具行的「未发送」为记录创建前的聚合级台账快照（台账快照≠因果出生，C32 增实体创建行豁免）；修订版的 C32 回喂改判废止——列首现早于实体创建行是快照而非挂错实体；待审核的出生动作=作业指导书编制（预通知提请审核）；测量审核分支发送动作按分支命名 测量审核预通知；引用：R1、R2、C32
    # [D12] 类型：语义冲突 | 情形：流程表样品状态列混载项目级值（待核查/已核查，§19.3「验证项目状态/样品状态」）与报名记录级值（待发样/已发样/已还样/无需还样，§19.3「报名记录样品状态」）；缴费行首现 待核查、结果提交行首现 已还样 | 裁决（2026-12-22 用户裁决 PROC-049/083）：项目上的样品与报名记录样品不是一个含义——E-XM.样品状态只承载两值，记录级值归 E-BMJL.报名记录样品状态（叙述维）；出生/迁移锚挂因果动作（样品制备/样品领用登记→待核查，样品核查→已核查，归还样品→已还样/回流待核查），台账行只作快照转录；引用：R1、R6、§2.4
    # [D13] 类型：语义冲突 | 情形：19.1第8行/19.2第10行「能力验证预通知」行报名记录状态首现 结果待提交，样品核查行（第9/11行）位于其后 | 裁决（2026-12-22 用户裁决 PROC-056/063）：结果待提交的因果动作=样品发放,作业指导书发送（t27 重锚）；样品核查紧跟项目样品出生之后执行，S2 叙事位经 t13 note.narr_anchor_action 取锚动作行（台账行序≠因果顺序） | 引用：R1、§5.4""")

for a, b, anchor, new in sorted(OPS, key=lambda o: -o[0]):
    assert anchor in L[a - 1], (a, anchor, L[a - 1][:80])
    L[a - 1:b] = (new.split("\n") if new else [])
out = nl.join(L)
io.open(P, "w", encoding="utf-8", newline="").write(out)
print("patched", P, len(L), "lines")
