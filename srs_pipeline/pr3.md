
# 需求文档 → Python DSL 转换

阅读策略：§0–§1 执行前通读；§2 决策树共 13 条，遇到对应情境时回查该条，不预读；§3 为执行序列与交付自查；§4、§5 落盘时对照。每条规则只出现一次，写在它的决策点上；决策条目（R1–R13）与执行序列解耦，登记册引用条目号定位。

## §0 契约

输出：`srs_data/<文档名>.py`，单 `build()`，头为 add_event 序列。骨架逐字保留（含两注释段位）：

```python
"""<文档名> 需求数据。"""
from srs_pipeline import DomainModel, N, attr, op, precond, state_ref

# ===== 角色别名归并 =====
# <规范名> ← <原文称谓>（出处章节；同域依据）

def build() -> DomainModel:
    m = DomainModel(source="<文件名，无则填 未命名文档>", document_scope="<章节号清单>")
    # ===== 事件台账（§1）=====
    m.set_prohibition_config(config={...})
    # Step 1→4
    # ===== 裁决登记册 =====
    # [D1] 冲突：<原文两方信号> | 裁决：<结果> | 引用：<R条目号>
    return m
```

编号：事件 e01…、转换 t01…、XC x01…、BR b01…、invalid i01…、角色 r01…、登记册 D1…；实体 ID 为 `E-{2~6字母}`；角色引用一律用 name。API 全用关键字参数，`state_ref` 三参同型可位置式。

角色与归并：name 为原文逐字；system 不入 roles；无执行者标 readonly。归并仅限同一功能语句或同一章节内指称同一主体的两称，规范名后注同域依据。跨章节出现的管理类称谓（管理用户、管理人员、使用人员等）不并入单一名下，按出现章节归属既有角色或分立注册，歧义入登记册。门户角色（公众客户）与业务主体角色（参加者、机构、实验室）不归并。actor、role、note.role 一律写规范名；actor 以流程表行语境为准，不得凭职责章节改写流程表 actor；引入“XX确认”类二次环节须有原文语句支撑。

source_ref：非空、子项号真实、复合引用以`；`分隔；仅允许原文真实章节号与标题词，禁止自造编号体系（FR-XXX 类）。document_scope 缺省取全文编号闭包，排除章节须列清单加理由；回访校验范围含注释引用的章节。

标注：推断与依据成对落盘——状态值入维度 `inferred` 加 note 依据；attr/op 用 `N(inferred=True, comment=…)`；转换/结构/BR 入 note。口径冲突不构成矛盾时写 `note={"ambiguity": "…"}` 并列。判定自报：direction 注命中级次，结构注 a/b/c/d，分支注型别①②③，BR restrictive 注命中原词。

异常：critical（枚举缺失无推据、核心矛盾不可取舍）时立即停止，仅输出中断 JSON；其余 minor 假设填充加 inferred。断点锚点：`断点位置: Step {N} | 已完成: {…} | 下一个待处理: {…}`。

回写：发现新动词、新角色、操作归属变化，就地追加调用，注释标来源 Step；action_verbs 追加去重，permission 同角色取并集。

铁律：文档即数据，矛盾即 critical；空值缺省 `[]`；不脑补——无据不立，有据推断必标，证据不足时保孤岛或随原文分组，不强行闭合；字符原样转录；裁决留痕——凡按优先序或缺省读法裁决冲突，登记册必有对应条目；豁免成文——执行序列某步零调用时，豁免理由必须成文并入登记册。

## §1 阅读协议（进文档前通读，逐行逐列过表）

落点判定，按序命中即止：

- ① 动作使某主体情形空间变化 → 记事件；变化落在其他实体上 → 记那个实体。
- ② 仅创建记录且该实体无状态面 → 非事件，转③。
- ③ 无情形落点 → 用户可执行操作入 operations；约束措辞入 BR；系统行为（定时、自动触发）入 BR（notification/timing）。
- 事件仅变更属性 → 不立状态，入 operations。
- ④ 幂等操作 → 见 R9。

1. 单元格三态记账：每个非空状态单元格必为其一——落点（add_event）、门禁（写入对应转换 precondition，含同实体他维度，门禁不因同实体而豁免）、驻留无涉（note 记理由）。交付自查附逐列覆盖声明。
2. 顿号（“值A、值B”）为同一动作的先后快照，处置见 R8；斜杠（“值A/值B”）为或语义分支，逐值拆行，拆行值须为该动作直接落点；后继态例外见第 5 条。
3. 空单元格为该列此阶段持续未变，非无状态。
4. 后续动作的 frm 取推导链当前值，禁止取列内最近可见值直跳。
5. 后继态例外：斜杠拆行值为撤销、作废、退回类后继态时，不得立为第二出生行（frm=None），回推真实 frm；原文未单列动作时 inferred 加动作入 operations。
6. precondition 取值：无内容填“初始”；其余为自身状态值，或自身状态值加 `E-ID.状态值`（跨主体门禁，含同实体他维度；门禁值＝产出该状态的动作 consequence，拆行时取对应分支行）。
7. 聚合级铁律：同一动作同时影响聚合级与记录级状态面时，聚合级 precondition 须含记录行前置值；例外：记录行前置为“初始”（同动作共创建）。
8. 创建缺失 → minor 补创建事件，inferred 写依据。
9. 一维度仅一个 initial（平行流程双出生见 R12）；每个已建模维度有 frm=None 创建转换，零转换维度为枚举备份或孤岛声明；自环事件仅落业务对象维度，行内他列未变值按门禁写入 precondition。

## §2 决策树

每条格式：触发（你正面对什么）→ 裁决（含例外）→ 落盘（产物去向）。

R1 状态面归属
触发：为某状态列或枚举建维，须定承载实体。
裁决：优先序为 ① 流程表该列首现行的动作承载主体（时序检查：首现早于某实体创建动作，该实体不可能承载）；② 原文枚举表分组主体；③ 语义最近的既有实体。①②冲突时按①建维，②写入 note.ambiguity 并列，登记册留痕。枚举维度经裁决由他实体承载，建维 note 注明“并入/自 E-XXX 迁入”。
落盘：1.4 维度；归属终检在 R7-⑤，发现不一致回修本条并同步登记册。

R2 实体拆分准入
触发：考虑把某状态面升格为独立实体。
裁决：默认随枚举分组，不拆。流程表列名不构成独立实体证据，列名仅为状态面命名。拆分须同时满足至少两项：① 有独立创建动作（不等于宿主创建动作）；② 存在性可选或基数非 1:1；③ 有独立查询或维护入口。1:1 随宿主共创建且无独立创建动作的状态面为内嵌状态面，禁止升格；判(b) 仅限文档以独立名词单列的单据对象。拆与不拆均记登记册。
落盘：1.2 分组；1.5 判(b) 受本条前置约束。

R3 值分合与命名
触发：推导维度值域。
裁决：Accept(S)＝以 S 为前置可执行的动作集合（含跨主体门禁命中）。Accept 相异 → 分立；相同则逐动作比后果，后果异则分立、全同则合并；皆空比终局语义。命名序：枚举原词 > 散见原词（note 注出处）> 语义命名（inferred 成对标注）。纯 inferred 维度附加义务：note 附 Accept 对照；终态命名取原文操作动词完成态（“状态关闭”→已关闭）；创建动作多候选时 ambiguity 并列禁单选。states 顺序＝原文枚举序。
落盘：1.4 维度 states/inferred/note。

R4 分支维度注册
触发：遇到取值维度（斜杠分支、选择控件措辞、隐式列维度），考虑注册。
裁决：准入判据为可锚定转换——影响状态机路径或转换结果（转换结果含 expected_results 措辞与计算口径随取值不同，非仅路径）。三型：① 配置型（is_config 属性，创建时定、互斥、影响后续）；② 运行时选择型（“根据…选择”、选择控件措辞如“审核结果：通过/退回修改”）；③ 隐式分支（表格列维度、多 BR 共同体现）。禁窄读：“落点值不作分支值”指禁止把目标状态本身注册为维度；文档命名的选择维度其值导致落点分立时属②型，应注册。纯查询筛选仅作实体属性。注册前逐 value 查台账锚点，无锚点则降属性或补最小链。
落盘：Step 2 add_branch_dimension。互锁为三向：
  1) 转换层声明 branch_values 或 branch_dimension 的维度必须在此注册；
  2) 未注册维度的转换不得携带 branch_values；
  3) 注册为“转换结果”impact_scope 的维度，其承载转换必须按 R12 结果差异型落盘（expected_results 逐值“若{维度}={值}，则…”，traits 含 branch，不声明 branch_values）。
违反任一 → 回修。

R5 孤岛与无出边处置
触发：枚举值无事件覆盖（无入边且非 initial），或值无出边。
裁决：先回查阶段叙述、职责、功能章节。补边准入四情形，任一成立即可，均 confidence=medium 加登记册留痕：
  A 语句双条件——语句含状态变化动词，且可定位流程位置（阶段名或行序锚点）；仅职责描述无位置时不补，职责句可能是既有状态的另一措辞。
  B 功能引用可达性——状态值被功能章节作为操作前置或筛选条件引用（如“为已结束的项目记录提供文件整理”），该值必有可达路径，按枚举序补最小链。
  C 平行状态面映射——另一实体的同阶段状态面在该行有落点，且本维度枚举含语义对应值，补同阶段映射链。
  D 阶段名锚——流程表阶段标题与枚举值语义对应，该阶段首行的动作承载入边。
四情形皆无 → 孤岛保留。补边 note 注来源情形（A–D）；职责来源一律 medium。无出边值（非终态同样适用）三选一：补链、入 terminal、孤岛标注入登记册；“里程碑快照”注释不构成第四选项。文档具名终态但有出边时，以推导为准加 note。
关联禁令：按钮可见性与系统异步提示，触发条件为另一实体既有状态时，以 op 加 stage_hint 承载，不立状态机；无用户可执行动作、自动完结的瞬时态且无枚举行支撑时，不入状态空间（落点③排除）。
**生命周期锚定义务**：crud EO 无 covered_by 且同动作无转换时必须携带 stage_hint 落点（声明义务见 pr2 §5 operations 粒度）；缺锚定的 crud EO 进评审队列（stage_hint_gap），其用例 Given/阶段按 anchor_state 推进。
落盘：§1 补 add_event，或 1.4 孤岛 note。

R6 同动作多状态面
触发：一个动作同时改变多个状态面。
裁决：拆多条 add_event，action 与 actor 相同，关联由转换 note 互引承载。
落盘：§1 add_event ×N。

R7 创建转换五查
触发：写 frm=None 转换前（frm=None 仅限创建转换，to 为 initial 或平行流程分支出生值）。
① 伴随前置：判(b) 实体的创建转换携指向父实体已存在态的 state_ref，锚点指向父实体实际持有该状态处；父状态由本动作同批建立时不携前置，note 自报“同动作共创建”。
② 多面出生：创建转换 to 只覆盖本维度 initial；同动作建立同实体他维度出生值时，本条 expected_results 逐面声明“{维度名}初始为{值}”，只写在承载出生动作的创建转换上。
③ 单据身份：见 R10。
④ 分支归属：见 R12。
⑤ 首现动作终检：action 为该状态面首现动作。平行流程型各分支表独立判定首现行——各表内该状态列首个非空行即该分支的出生锚点，action 取该行动作；分支表内该列全空时，该分支出生值由本分支创建动作的多面出生承载，不镜像他分支出生动作。首现早于本实体创建动作时，归属应按 R1 改判，回修加登记册。
落盘：3.1 add_trans。

R8 顿号快照
触发：登记快照“值A、值B”。
裁决：缺省链式读法——值A 为动作直接落点（frm→A），值B 为同动作后续驻留（A→B），两条边同 action 同 actor；值B 的入边 frm 为值A，禁止取推导链前值。值B 与相邻后继行起始值一致且后继行有独立动作时，A→B 边可改归后继行承载，action 取后继行，note 记归属；相邻行均无呼应时，A→B 边留本行动作。禁止双 frm 平行读法（同 frm 双出边制造死端）。跨列或跨状态面的顿号（两值属不同维度）不适用本条，按 R6 多面拆分。
落盘：§1 事件加 3.1 两条链式转换。

R9 幂等操作
触发：重复执行类操作（多次付款、分批上传）。
裁决：文档有独立状态迁移语句（每次执行状态变）→ 按 R6 登记；无（重复执行状态不变，仅追加记录）→ op 承载，note 注“重复执行不改变状态，状态迁移仅首次经 XX 转换”，或约束措辞入 BR；不立自环事件、不立自环转换。
落盘：1.4 op 或 Step 4 BR。

R10 单据身份
触发：转换建立或承载分支实义单据，或跨分支共用动作且起点不同（同 action 不同 frm）。
裁决：note 声明 doc_identity＝本分支实义单据；expected_results 用限定名“〈实义单据〉〈载体词〉〈动作〉”，载体类别词（通知、申请、回执类）只标识类别不标识具体单据；动作名沿用系统功能词不改名，同 action 不同 frm 即建模平行，分支归属由 branch_values 承载。
落盘：3.1 note 与 expected_results。

R11 direction、priority、traits
触发：每条转换。
禁跳相：frm 不得跳过其间已枚举状态；枚举序与流程链冲突时按流程链，登记册留痕，direction 语义优先。
direction 首条命中：⓪ frm=None → forward；① 回退/退回→backward，暂停/停用→lateral，恢复/启用→resume，自环跳至⑤；② to 为侧挂→lateral，frm 为侧挂→resume；③ frm 先于 to → forward；④ 后于 → backward；⑤ 仅自环 → forward 加 inferred。③④与循环语义冲突时语义优先，comment 记“序判{③|④}，语义{取值}（理由）”。侧挂＝挂起/暂停/停用/恢复语义命名或被 lateral 指向的状态。
priority：P0 主流程必经；P1 分支、回退、驳回等业务必需非主路径；P2 辅助低频易用性；无法判定时 P1 加 inferred。
traits：audit 留痕、rollback 回退撤销、branch 分支（两型均标）、time_sensitive 时限、data_constraint 前置校验。system 触发（超时/自动且改状态）时 role="system"。
落盘：3.1。

R12 分支落盘形态
触发：同一动作因分支值立出不同转换。
路径分歧（中间态或落点不同）→ 分立多条：各携分支值 precondition（constraint）、branch_values=[本条仅在的分支值]、role 取该分支执行者、traits 含 branch、note.branch_dimension 为 R4 已注册维度名。
结果差异（路径落点均同，仅措辞或口径异）→ 共用一条：expected_results 逐值“若{维度}={值}，则…”，traits 含 branch，不声明 branch_values（R4 互锁第 3 项）。
归属铁律：branch_values 为转换的生命周期身份——(frm,to) 仅在单分支流程出现时必须声明；两分支皆有该动作与路径时共享不声明。平行流程型（同维度在多章节各有完整生命周期、两条创建转换落点次序互逆）：各分支全部后续推进转换均须声明，仅共有收尾动作共享；两分支动作措辞不同（如“参加者测试与结果提交”与“…，返样”）时各自声明 branch_values，动作名原样转录不归一。
落盘：3.1。Step 2 指向：路径分歧各 value 指向分支首条（创建）转换，结果差异指向共用转换；target_transition 以 action 词为锚，同动作多转换时括注 frm→to 或分支值消歧。

R13 因果鉴别
触发：Step 3.4，描述 X 变化直接致 Y 变化。
裁决：依序 Q1→Q2→Q3 命中即止。Q1：X 变直接致 Y 变？Y 需额外操作 → 约束，标记 `[待写入: Step4 XC]`。Q2：门禁已由 Y 侧 precondition 或既有 XC 表达？已表达 → 止于 Q2，不写因果不标记。Q3：上级作下级门禁 → 约束并标记；下级全完成上级自动推进 → 因果。
trigger_source：desc（显式句式“B 完成后 A 变”）、expected_results、action（preconditions 含 E1 的 state_ref）、bidi_coupling。evidence_transitions 必填局部标签，desc 可空加 comment 注位置。confidence：显式 high，推导 medium，修补不高于 medium。frm/to 为实体 ID。
落盘：3.4 add_causal；零调用须豁免成文并入登记册。

## §3 执行序列、其余落盘规则与交付自查

执行序列，表序落位；小节 API 即落盘义务，零调用为漏执行，豁免须成文加登记册：

| 序 | 步 | API | 要点 |
|---|---|---|---|
| 1 | 台账 | add_event ×N | §1 加 R6/R8 |
| 2 | 词表 | set_prohibition_config，限一次 | action_verbs 为动作列词根加回写；prohibit_keywords 为复杂否定短语 |
| 3 | 角色 | add_role、add_permission | 加归并表（按 §0 限定）；operations 为具体操作名 |
| 4 | 分组/状态 | （推导） | R1–R3 |
| 5 | 实体 | add_entity | 分类：core 为状态枚举/多步骤多角色/审批链/独立载体/可独立循环，交集归 core，其余 managed。tags：approvable、multi-state(≥2维)、expirable、collaborative、configurable。op 名称实体内唯一；category 序 ①file②session③ui④config＞crud＞query；expected_results ≥1 且逐字取原文；note.role 必填规范名；通知语义由 BR 承载 |
| 6 | 结构 | add_structural | 四元判定首条命中：(a) A 为 B 提供配置/模板/分类且 B 独立创建 → reference/configuration_source；(b) B 无独立创建、A 创建时 B 自动入 initial、每条 A 必有 B → composition/business_ownership（受 R2 前置约束）；(c) B 独立创建且 core 有 dependent，A 为业务归属容器 → composition/business_ownership；(d) B 独立创建或可能永不创建且不满足(c) → reference/configuration_source。A 仅为发起人或持有人时降(d)；判(b) 且 1:1 时复核“每条 A 必有 B”，可能无 B 归(d)。dependent：文档直写则有；未写按(d) 加 medium；后续揭示升(c) 保持 medium。management_dimension 复核写 comment |
| 7 | 分支 | add_branch_dimension | R4 加三向互锁 |
| 8 | 转换 | add_trans | R7–R12；构造前提（entity 已登记、dimension 属该实体、frm/to 属 states）框架校验 |
| 9 | op关联 | link_op_transition | 时点：转换落盘后、Step 4 前；凡有状态迁移语义的 op 逐一登记，依据为 action 语义加 frm→to 方向；跨实体转换 note 点名目标实体；豁免须成文；linked_transitions 与显式登记二选一，两处全缺为漏登 |
| 10 | 因果 | add_causal | R13 |
| 11 | 约束 | add_invalid、add_xc、add_br | invalid 仅限明文禁止的状态转换。XC：xc_source 属 {镜像，联动，4.5判，分支差异}；source_transition 填生产者转换；镜像可省（框架补）；联动 target_condition 为该转换 to 新值。BR：仅规范性约束句，一句一 BR；category 默认 validation，其余 computation/authorization/timing/notification/usability/display，纯限制性为 restrictive；restrictive 判定扫描 desc 与 note.comment 中的原文引用措辞，命中任一即 True 加 note 注命中原词；authorization 角色入 note.role（规范名）；多实体必填 constrained_entity；平台级约束（性能、安全类）优先取受影响最直接的业务实体为代表，无合理代表才缺省[]；Step 2 注册维度在本步产 BR 时，branch_dimensions 含此维度；系统行为 BR 的 entities_involved 为作用目标实体 |

交付回访，逐条执行：

1. 检索 `[待写入` 标记，逐条兑现为 XC。
2. prohibit_keywords 每条短语可定位 source_ref。
3. document_scope 校验，范围含注释引用的章节。
4. 登记册完备性：冲突情形逐条确认有记录，引用的 R 条目真实存在。
5. 台账双向完备：正向——每个状态变化语句指到台账事件，或给出落点①–④排除理由；反向（⑤′）——每条转换 note 引用的 eid 须真实存在于台账且 (entity, dimension, action) 与该转换一致，“源自eXX语境”式引用（eXX 属他实体或他动作）为漏事件信号，回补 add_event 重推；link_op_transition 引用的 tid、XC 的 source_transition 同样校验真实性。
6. 逐列记账覆盖声明已附（三态：落点/门禁/驻留）。

对照执行序列表逐行核对调用非零（或豁免成文）后交付。

修复（仅框架回喂触发）：最小修复，改回喂点名项及连带依赖（台账简写、state_ref 端点、分支/引用注册、note 锚点），无关段落不碰；修补 confidence 不高于 medium；根源漏事件时先补 add_event 再补转换。裁决改判时登记册不删旧条，原条下追加“修订：…”。R4 三向互锁违反时回修至三方一致，登记册留痕。分支回填偏差（meta.branch_tt_deviations 非空）按 action 词锚重写，warn 级不断中断。

## §4 API 速查

```python
m = DomainModel(source, document_scope)              # scope 缺省全文闭包
m.add_event(eid, entity, dimension, action, actor, precondition, consequence, source_ref)
m.set_prohibition_config(config)                     # 限一次
m.add_action_verbs(verbs); m.add_prohibit_keywords(keywords)
m.add_role(id, name, readonly=False); m.add_permission(role, operations)
m.add_entity(id, name, desc, type="core", tags, attributes, state_dimensions, operations)
# 维度元素：{"dimension_name":…, "states":[…], "initial":…, "terminal":[…],
#           "inferred":[…], "note":{"comment":…, "ambiguity":…}}
m.add_structural(frm, to, relation_type, cardinality, ownership_dimension, desc, confidence="high", note=None)
m.add_branch_dimension(dimension, entity, values, impact_scope, evidence, branches)
m.add_trans(tid, entity, dimension, frm, to, action, role, preconditions, expected_results,
            traits, direction, priority, source_ref, note=None, branch_values=None)
m.add_causal(frm, to, desc, trigger, trigger_source, evidence_transitions=None,
             rollback_propagation=False, confidence="high", note=None)
m.add_invalid(iid, entity, frm, to, reason, source_ref)
m.add_xc(xid, source_entity, source_transition, source_state, target_entity, target_dimension,
         target_condition, desc, source_ref, target_transition=None, xc_source)
m.add_br(bid, category, desc, entities_involved, source_ref, restrictive=False,
         note=None, constrained_entity=None, branch_dimensions=None)
m.link_op_transition(entity, op, transitions, note=None)
N(inferred=False, comment="", conflict="", branch_dimension="", role=None)
attr(name, desc, is_config=False)
op(name, category, expected_results, source_ref, note=None,
   linked_transitions=None, stage_hint=None, form_fields=None, page=None)
# stage_hint 二选一：{"anchor_state":{"entity","dimension","state"}} 或 {"min_phase":N}
#   R5 禁令：触发条件为另一实体既有状态的按钮/异步逻辑一律走此机制，不立状态机
precond(text, ptype, ref=None, note=None); state_ref(entity, dimension, state)
# 登记册与别名归并为注释段，框架不解析，供人工与回访④消费
```

precond ptype 判定：状态值可匹配 (实体，维度)（含跨主体与同实体跨维度门禁）→ state_ref 全锚点；无法消歧 → constraint 加 note 降级理由；分支值条件 → constraint 加“分支值条件”；一次性完成信号 → event_ref；含“不可/不得/禁止/累计/按X计算” → constraint。跨实体同名状态按 source_ref 位置就近归属。

## §5 示例

示例示范编码模式而非绑定词汇；示例中的裁决结论均为虚构演示，执行时以原文实际信号为准回查对应 R 条目，不因示例与原文不符而照抄示例。

```python
# R5 补边准入B（功能引用可达性）：状态值被功能章节引用 → 按枚举序补最小链
m.add_trans(tid="t33", entity="E-XM", dimension="项目状态",
            frm="报告审核中", to="已结束", action="项目验收总结", role="策划人员",
            preconditions=[precond(text="项目处于报告审核中状态", ptype="state_ref",
                                   ref=state_ref("E-XM", "项目状态", "报告审核中"))],
            expected_results=["项目总结记录归档完成，项目状态变为已结束"],
            traits=["branch"], direction="forward", priority="P0",
            source_ref="19.1能力验证提供者流程", branch_values=["能力验证"],
            note={"branch_dimension": "项目类型", "inferred": True,
                  "comment": "R5-B：'已结束'被20.5.1.1'为已结束的项目记录提供文件整理'引用→可达；"
                             "入边锚19.1'项目验收总结'阶段（R5-D）；confidence medium（登记册D17）"})

# R8 顿号链式读法：快照"已核查、待发样"→ t18(待核查→已核查) + t18b(已核查→待发样)，
# 两条边均 action=样品核查；待发样与相邻后继行（样品发放）起始值一致时，
# 已核查→待发样边可改归后继行承载，note 记归属；禁止双 frm 平行读法。

# R12 结果差异型落盘（R4 互锁第3项：注册为转换结果的维度必须逐值措辞）
m.add_trans(
    tid="t22", entity="E-PJ", dimension="评价状态",
    frm="待评价", to="评价中", action="评价人员评价", role="评价人员",
    preconditions=[
        precond(text="评价处于待评价状态", ptype="state_ref",
                ref=state_ref("E-PJ", "评价状态", "待评价")),
        precond(text="报名记录处于结果已提交状态", ptype="state_ref",
                ref=state_ref("E-BMJL", "报名记录状态", "结果已提交")),
        precond(text="评价组长已完善测试项目及评价细则", ptype="event_ref"),
    ],
    expected_results=["若评分方式=分值，则按分值累加计算得分，评价状态变为评价中",
                      "若评分方式=权重，则按权重加权计算得分，评价状态变为评价中"],
    traits=["branch"], direction="forward", priority="P0",
    source_ref="20.7.1.2协同评价",
    note={"branch_dimension": "评分方式",
          "comment": "源自 e50；③；结果差异型：落点唯一，逐值措辞承载（互锁第3项）"},
)

# R12 平行流程型：分支专属转换必须声明 branch_values，防他分支子图成环
m.add_trans(
    tid="t44", entity="E-XM", dimension="项目状态",
    frm="报名中", to="待开始", action="设计方案编制", role="策划人员",
    preconditions=[precond(text="项目处于报名中状态", ptype="state_ref",
                           ref=state_ref("E-XM", "项目状态", "报名中"))],
    expected_results=["项目状态变为待开始"],
    traits=["branch"], direction="forward", priority="P0",
    source_ref="19.3项目状态分析", branch_values=["测量审核"],
    note={"branch_dimension": "项目类型",
          "comment": "源自e44；序判④，语义forward（测量审核先受理报名后方案设计立项）；与t01创建分立"},
)

# R9 幂等 + R5 禁令：op 承载，不立自环、不立状态机
op(name="上传付款单", category="file",
   expected_results=["付款记录追加，费用状态不变"],
   source_ref="20.5.2.1已报名项目增加多次付款功能",
   note=N(role="能力验证参加者",
          comment="多次付款不改变费用状态；状态迁移仅首次经'缴费'转换"))

op(name="文件整理", category="file",
   expected_results=["系统开启整理任务并提示'归档任务已开启，请稍后查看'"],
   source_ref="20.5.1.1文件整理",
   note=N(role="项目管理员", comment="按钮可见性与异步提示逻辑，不立状态机"),
   stage_hint={"anchor_state": {"entity": "E-XM", "dimension": "项目状态", "state": "已结束"}})
```

```python
# ===== 角色别名归并 =====
# 财务管理人员 ← 财务人员（§3.2与§16同域两称，主称谓取§16）
# 系统管理人员 ← 系统管理员（20.4.4信息发送记录，同指运维主体）
# 管理用户/使用人员：跨章节出现（20.4.1.2审核、20.5.1.3批量操作、20.4.2标准库）
#   ——不并入单一名下，按出现章节归属：20.4.1.2/20.4.2→系统管理人员＋登记册注记，
#   20.5.1.3→项目管理员（登记册注记）
# 公众客户（3.2门户角色）与机构/参加者（报名主体）：不归并，分立注册

# ===== 裁决登记册 =====
# [D17] 冲突：19.3枚举项目状态含进行中/报告审核中/已结束 vs 流程表项目状态列仅前两值有落点行
#      裁决：已结束经R5-B（20.5.1.1功能引用）可达；报告审核中经R5-C（同阶段状态面映射）；
#            进行中经R5-D（实施阶段名锚）各补链，均medium | 引用：R5
# [D18] 冲突：执行序列Step 11要求调用非零 vs 全文无明文禁止的状态转换
#      裁决：add_invalid零调用豁免成文（不脑补优先） | 引用：§3 invalid定义
```