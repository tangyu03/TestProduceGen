# 需求文档 → Python DSL 转换

## §0 元契约

**规则体系与优先序**：铁律 > 判定规则（R1–R14）> 编码规则（§5）> 示例（§7）。示例只演示结构，词汇一律可替换。

**规则唯一出处**：
- 运行时规则：每条规则一个 ID、一个规范位置；他处与规范位置表述不一致时，以规范位置为准。
- 维护者约束（非运行时）：他处只引用（如"见 R7②"），禁止复述；新增规则须先指定规范位置。

**判定规则五段式与快慢路径**：R 条目可按「判据 → 证据 → 消歧 → 缺省 → 登记」书写（R1、R5 为范例，其余条目按需采用，不强制贴标签）。五段是规则的结构，不是每个案例的仪式——判据命中且各证据序一致时直接落盘（快路径）；仅当证据序冲突、证据无法定位或存在多候选时进入消歧与登记（慢路径）。

**不确定性出口决策表**（唯一规范位置；他处只引用表号）：

| # | 情形 | 处置 | 产物 | 登记类型 |
|---|---|---|---|---|
| 1 | 原文双方信号冲突且可取舍 | 按高优先证据取舍 | 取舍结果落盘 | `信号冲突` |
| 2 | 情形未被任何 R 覆盖 | 类推最接近规则 | 类推结果落盘 | `规则缺位`（裁决栏写「类推自 R<n>，差异：<…>」） |
| 3 | 多候选同等强度、证据不足 | 并列落盘 | A/B 均保留 | `信号冲突`（裁决栏写「并列保留 A/B」） |
| 4 | 口径不一致不构成矛盾 | 不改判定 | `note={"ambiguity": "…"}` | 不登记 |
| 5 | 增量文档未描述的基础状态 | 不判 critical | 标 `out_of_scope` | `豁免` |
| 6 | 继续执行会产生系统性错误产物 | critical 中断 | — | — |
| 7 | 框架 C 码回喂 | 修复类（C03/C08/C12/C31）按 §6.1 修至清零，不中断；error 类（C15/C32）修复失败 → critical | 修正产物 | 按需 |

出口 3 是通用许可，适用于 actor、归属、读法、创建动作等一切多候选判定。出口 6 仅两类：枚举缺失且无任何推据；核心矛盾不可取舍。单点矛盾优先并列保留，不得以中断代替裁决。出口 7 分两类：修复类 C 码（C03 锚点降级/C08 组合降级/C12/C31 分支回填）走 §6.1 修复回路，不中断、不适用出口 6；error 类（C15 引文造假/C32 状态面挂错实体）修复失败才由 assemble 按 critical 中断。

**登记校准**（写登记册前自测，防滥用与闲置）：
- 异读测试：换一个称职读者是否可能做出不同选择？不可能 → 不登记。
- 指条测试：任何偏离规则字面的处理，能否指出所遵循的那一款？指不出 → 必须登记 `规则缺位`。

**标注成对**：推断与依据必须同现——状态值入维度 `inferred` + note 依据；op 用 `N(inferred=True, comment=…)`；转换/结构/BR 入 `note={"inferred": True, "comment": "依据…"}`。有据推断必标，无据不立。

**骨架**（逐字保留）：

```python
"""<文档名> 需求数据。"""
from srs_pipeline import DomainModel, N, attr, op, precond, state_ref

# ===== 文档类型：<全新建设 | 增量升级>（依据：<动词形态证据>）=====

# ===== 角色别名归并 =====
# <规范名> ← <原文称谓>（出处章节）

def build() -> DomainModel:
    m = DomainModel(source="<文件名>", document_scope="<scope，语法见 §5.6>")
    # ===== 序 0 相位配置（可选：流程表主维）=====
    # ===== 事件台账（序 1）=====
    m.set_prohibition_config(config={...})
    # 序 2 词表（上行）；序 3 角色（add_role / add_permission）
    # ===== 序 5→7（实体 / 结构 / 分支）；序 7b 流程表（add_flow_table）=====
    # ===== 序 8 转换；序 8b 状态别名（add_state_alias，解释类裁决落点）=====
    # ===== op-转换关联（R14，序 9）=====
    # 序 10 因果、序 11 约束
    # ===== 裁决登记册 =====
    # [D1] 类型：… | 情形：… | 裁决：… | 引用：…
    return m
```

**编号**：事件 e01…、转换 t01…（同根后缀 t02b）、XC x01…、BR b01…、invalid i01…、角色 r01…、登记册 D1…；实体 ID `E-{2~6字母}`；角色引用一律 name；API 全关键字参数（`state_ref` 三参可位置式）。全文统一用「序 N」指代 §4 执行序列的步骤号，不使用 Step。

**铁律**：文档即数据；矛盾按 §0 决策表处置；空值缺省 `[]`；字符原样转录（弯引号与箭头的转写规则唯一出处见 §5.7）；无据不立、有据推断必标；**不得为消除校验告警补造数据**。

**输入契约（pr1 前置；规范位置本段，pr1_clarify.md 为清单规格唯一出处）**：转录以裁决清单（pr1_clarify.md 产物，条目 [An]，文件 `srs_data/<builder名>.ledger.md`）为前置输入——清单全部条目有裁决态后方可动笔（序 1 之前）。已裁决项按裁决落盘：**解释类裁决落机制声明**（如状态合并落 add_state_alias）、结构类裁决落对应结构（出生重锚等）；**转录层忠实照录文档原值（事件/转换/流程表按原文逐值照立），禁止以改写转录的方式落实解释**。转录中新增歧义按 pr1_clarify.md §5 回环追加清单，受影响结构暂停落盘。存量已转录文档无清单的，其登记册 Dn 即历史裁决记录，不补录。

## §1 执行总则（agent 协议）

**1.1 文档类型检查点**（动笔前唯一前置判断，一问定型）：本文档是全新建设还是增量升级？证据 = 动词形态（"系统应…" vs "本次升级新增…"）+ 是否指称既有系统。影响三处：① critical 边界——增量文档未描述的基础状态走决策表出口 5；② 状态面准入阈值（见 §2.2）；③ scope 默认——增量文档 scope 收缩至升级章节，排除清单附理由。

**1.2 推理序 ≠ 成文序**：成文按骨架序；推理按下列草稿序，草稿不输出：
① 状态空间表——通读后先定实体 ID、维度、states、initial（R1–R3 在此完成）；
② 事件清单——逐表逐行列事件，核对每条 (entity, dimension) 已在草稿①中，不在则回补①再继续；
③ 体量估算（见 1.3）；
④ 按骨架成文，成文过程中发现漏事件可回补，但已定义的实体/维度不回改——确需改判时登记册留痕后改。

**1.3 体量估算与分片决策**（写第一个字之前完成）：事件数 ≈ 全部流程表非空状态单元格数；转换数 ≈ 事件数 × 1.2。合计超 150 条或预估输出超限 → 启用 §6.3 分片协议，禁止写到中途再补救。

**1.4 检索义务**（下列判断必须以全文检索结果为据，禁止凭已读内容回忆；检索词与命中结论记入工作草稿，不入产物）：

| 判断 | 检索动作 |
|---|---|
| 状态面准入（语句类证据计数） | 检索状态值原词，统计非同一功能复述的命中处 |
| 孤岛回查（R5） | 检索该状态值，逐条核对命中句是否含状态变化动词、可否定位于流程位置 |
| 顿号/斜杠消歧（§2.3） | 分别检索两值，核对是否独立成格/独立成句；检索后继行动作词 |
| 角色称谓归并（序 3） | 检索每个称谓，统计出现章节，判定同章同指还是跨章分立 |
| 首现覆盖（R7⑤） | 检索动作词，定位其在流程表首次出现行 |
| 台账正向完备（§2.5） | 检索全部状态变化语句，逐条指认事件或排除理由 |
| 分支信号回查（R4） | 检索「支持…两种」「根据…选择」「…方式」「…类型」等句式（含功能章节，不限于流程表），逐条判定注册分支维度、降属性或排除 |
| 禁用词可定位 | 检索每个拟入表 prohibit_keyword 的原词，原文未命中则不入表 |

允许仅凭局部语境判断的：落点判定①–②、direction、priority、restrictive、op category。

**1.5 source_ref 取值序**：① 文档自带稳定 ID（需求编号如 FR-XX、用例 ID、表格行号）→ ② 章节号 → ③ 章节号+标题词。禁止新造文档中不存在的编号；复合引用以 `；` 分隔；目录与正文章节号不一致时取正文真实章节号。XC 的 source_ref 取其 source_transition 所指转换的 ref。**复合引用书写序**：章节号 token 置首、稳定 ID 居次，形如 `"20.4.1.2实验室审核；FR-LAB-02"`——框架按 `；` 拆分后逐 token 匹配 scope，FR- 置首会因无章节 token 被判越界。

**1.6 图示规则**：图示与文字冲突 → 以可定位的文字为准；图内独有信息 → `ambiguity` 登记，注明"图示来源"。

## §2 阅读协议

**2.0 术语定义**（本节三条为全文唯一出处）：
- **快照读法**：同一动作使状态链式推进，值 A 为直接落点（frm→A），值 B 为同动作的后续驻留（A→B，同 action/actor）。
- **并列读法**：值 A、值 B 为同一单元格内的两个可选落点，互斥或各自独立成句，不构成先后关系；按 R6 拆事件。
- **双 frm 平行读法**（禁止）：对同一单元格的两个值分别立两条 frm 相同的转换，即把一个落点读成两个平行起点。正确路径为 §2.3 消歧后落快照链或并列描述。
- **自环跳级**：转换 frm==to（状态值不变）但按流程语义属于推进；direction 判 forward 并标 inferred（R11 ⑤）。

**2.1 落点判定**（按序命中即止）：
① 动作使某主体情形空间变化 → 记事件（落在其他实体则记那个实体）；
② 无情形落点 → 用户操作入 operations，约束措辞入 BR，系统行为（定时/自动）入 BR（notification/timing/performance）。
事件仅变更属性 → 不立状态，入 operations。

**2.2 状态面准入**（文档类型感知）：
- 证据类型：a 枚举表行 / b 流程表列直给 / c 状态变化语句 / d 功能章节作为操作前置或筛选条件引用。
- 全新文档：a 或 b，或 c ≥2 处（非同一功能复述，按 §1.4 检索计数）。
- 增量文档：a、b、d 任一，或 c 1 处 + 明确状态词（标 inferred 依据）。

**2.3 单元格与并列符消歧**（逐表局部执行，无全局断言；唯第〇步为全局核对）：
- 空单元格三义——持续未变（缺省）/ 与本行无关 / 该阶段不适用。消歧：查同行他列、查原始合并范围（HTML rowspan/colspan 展开后的空白不等于无状态）、查阶段叙述；无法消歧按缺省并 ambiguity 登记。
- **第〇步（全局值域核对，顿号/斜杠通用，先于各符第一步）**：两值与该维度官方值域声明（枚举表行/值域声明）对照——任一值未被值域收录、且维度限定检索无其独立参与状态变化的语句 → 本格升格全局歧义项（pr1 清单 [An]，类型 A1，见 pr1_clarify.md §2），禁局部拆行/并列定案；清单未建时按 §0 输入契约回补裁决后再落盘。该值有独立 c 类语句 → 不是合并歧义，是值域缺口（pr1 A7）。
- 顿号"值A、值B"：第一步（检索），两值是否在文档他处独立成格/成句 → 是则判并列读法（按 R6 拆事件）；第二步，相邻后继行起始值是否等于值 B → 是则快照读法成立；第三步，无法消歧 → 缺省快照，ambiguity 登记"顿号读法存疑"。
- 斜杠"值A/值B"：第一步，两值互斥 → 或语义分支，逐值拆行，拆行值须为直接落点；第二步，值 B 为撤销/作废/退回类后继态 → 不得立为第二出生行，回推真实 frm，动作未单列时 inferred 补动作入 operations；第三步，无法消歧 → 缺省或语义，ambiguity 登记。
- 禁止双 frm 平行读法（定义见 §2.0）。

**2.4 聚合级铁律**（唯一出处）：聚合级 = 结构关系中父实体一侧，记录级 = 子实体一侧。同一动作同时改变父子两侧状态面时，父侧转换 precondition 必须含子侧前置值（`自身状态值；E-子.状态值`，门禁落 state_ref 全锚点）。例外：子侧前置为"初始"（同动作共创建）→ 不适用，按 R7① 处理。

**2.5 台账正向完备**（交付前按 §1.4 检索执行）：原文每个状态变化语句都能指到一条事件，或给出落点①–②的排除理由。

**事件格式**：`add_event(eid, entity, dimension, action, actor, precondition, consequence, source_ref)`。action 原文逐字；consequence 在情形空间取值，停留原情形落为自环；一事件仅一个 (entity, dimension)；precondition 无内容填 `"初始"`，其余为自身状态值或 `自身状态值；E-ID.状态值`。

## §3 判定树

（各条适用 §0 快慢路径：证据序一致直接落盘；冲突/无法定位/多候选才走消歧与登记。）

**R1 状态面归属**
- 判据：承载主体 = 使该状态变化的动作所作用的业务对象。
- 证据序：① 流程表该列首现行的动作承载主体（首现早于某实体创建动作 → 该实体不可能承载）；② 原文枚举表分组主体；③ 语义最近实体。
- 消歧：两序冲突 → 按高优先序建维、低优先序入 ambiguity，走决策表出口 1；①在平行分支间指向不同主体 → 按分支分别判定，指向主体无包含关系 → 各自独立建实体并登记"平行分支承载互斥"；有包含关系 → 按③统一并登记。
- 缺省：三序均无法定位 → 保孤岛。
- 登记：偏离①②③字面顺序必登记。落盘序 5，终检 R7⑤。

**R2 实体拆分**：默认随枚举分组不拆；流程表列名不是独立实体证据。拆分须同时满足 ≥2 项——独立创建动作 / 存在性可选或非 1:1 / 独立查询或维护入口。1:1 共创建且无独立创建动作的状态面为内嵌，禁止升格；判 (b) 仅限以独立名词单列的单据对象。拆与不拆均登记。落盘序 4。

**R3 值分合与命名**：Accept(S) = 以 S 为前置可执行的动作集合（含跨主体门禁）。Accept 异 → 分立；相同比后果，异分立、全同合并；皆空比终局语义。命名：枚举原词 > 散见原词（note 出处）> 语义命名。多候选且证据不足 → 禁单选，走决策表出口 3。states 按原文枚举序；值域 = 枚举表值 ∪ 台账推导值。落盘序 5。

**R4 分支注册**：准入 = 可锚定转换（影响状态机路径或转换结果）。三型：① 配置型；② 运行时选择型（"根据…选择"）——**包括不改变状态路径、仅改变计分口径/展示/结果的维度**（如"支持分值和权重两种评价方式"）：仍须注册，impact_scope 取"转换结果"，相关转换按 R12 结果差异型落盘；禁止以"不改路径"为由降为属性；③ 隐式分支（表格列维度、多 BR 共同体现）。禁止目标状态本身作维度；纯查询筛选、角色差异仅作属性/role。逐 value 查台账锚点，无锚点 → 降属性或按 scope 补最小链。落盘序 7，三向互锁：转换层用到的分支维度必须已注册 / 未注册维度不得带 branch_values / impact_scope 为"转换结果"的维度其转换必须按结果差异型落盘。

**R5 孤岛与无出边**：枚举值无入边（非 initial）或无出边 → 按 §1.4 检索回查阶段叙述、职责、功能章节。补边准入（任一成立）：A 含状态变化动词且可定位流程位置（仅职责无位置不补）；B 状态值被功能章节作为操作前置/筛选条件引用 → 按枚举序补最小链；C 另一实体同阶段状态面在该行有落点且枚举含对应值 → 补映射链；D 阶段标题语义对应 → 该阶段首行动作承载入边。**补边转换的 confidence 落点**：`add_trans` 无 confidence 形参，统一写入 `note={"inferred": True, "comment": "R5 补边（A/B/C/D），confidence=medium"}`；补边系 R5 本身覆盖的行为，不立登记册条目（指条测试指向 R5，异读测试无分歧）。皆无 → 孤岛保留，note 记三要素（回查章节 + 命中语句 + 不立依据）。无出边值三选一：补链 / 入 terminal / 孤岛标注；具名终态但有出边 → 以推导为准加 note。关联禁令：按钮可见性、异步提示的触发条件为另一实体既有状态 → op 加 stage_hint 承载，不立状态机。落盘序 1 或 5。

**R6 同动作多状态面**：拆多条 add_event，action/actor 相同，转换 note 互引。落盘序 1。

**R7 创建转换六查**（frm=None 仅限创建转换）：
- ① 伴随创建前置：判 (b) 实体的创建转换携指向父实体已存在态的 state_ref；父状态由本动作同批建立 → 不携，note 自报「同动作共创建」。composition 子实体的拆行创建转换按 J9 三出路之一落盘：携父门禁 state_ref / note 自报「同动作共创建」（父状态同批建立时）/ 同动作已在父实体存在（框架自动识别）。
- ② 多面出生值唯一承载：同动作拆出多条创建转换时，多面出生值集中写在首条创建转换（按流程表列序取第一），expected_results 逐面写「{维度名}初始为{值}」（面名照维度注册名）；其余拆行只写本面，note 注「多面出生见 tXX」。**兼容条款**：若框架按动作聚合校验出生值（J10），各拆行须回填同动作全部出生值声明，note 仍注「多面出生见 tXX」。
- ③④ 见 R10、R12。
- ⑤ 首现动作：action 为该状态面首现动作（按 §1.4 检索定位）；平行流程各分支表独立判定首现行（该列全空则由本分支创建动作的多面出生承载）；首现早于本实体创建动作 → 按 R1 改判并登记。
- ⑥ **initial 创建转换**：每个维度的 initial 必须有 `frm=None` 的创建转换；流程表首现即有值的维度，按⑤各分支独立判定首现动作并补建（各携 branch_values，initial 由文档首现分支承载，另一分支注「平行分支创建，initial 承载见 tXX」）。
- 平行分支双创建：同一维度两分支创建落点不同时，initial 取文档首现分支落点；另一分支创建转换保留（frm=None，携 branch_values），走决策表出口 1。落盘序 8。

**R8 顿号/斜杠**：见 §2.3（唯一出处）。跨维度的顿号按 R6。

**R9 幂等操作**：有独立状态迁移语句 → 按 R6 登记；否则 op 承载（note 注"仅首次经 XX 转换"），不立自环事件。

**R10 单据身份**：转换建立或承载分支实义单据，或同 action 跨分支不同 frm → note 声明 doc_identity，expected_results 用「〈实义单据〉〈载体词〉〈动作〉」；action 沿用系统功能词不改名；载体类别词只标识单据类别，不标识具体单据。落盘序 8。

**R11 direction / priority / traits**
- direction（语义类判定，例词仅提示）：
  ⓪ frm=None → forward，不再判。
  ① 回退类（退回/驳回/撤销/作废/关闭/终止/失效）→ backward；侧挂类（暂停/挂起/停用/冻结）→ lateral；恢复类（恢复/启用/重启/解冻）→ resume；自环跳级（定义见 §2.0）按⑤。
  ② to 为侧挂 → lateral；frm 为侧挂 → resume（to 侧先判，均为侧挂回①）。
  ③④ 按枚举序：frm 先于 to → forward；后于 → backward。
  ⑤ 仅自环 → forward + inferred。
  语义优先：③④与流程语义冲突（含循环状态机、平行流程创建次序互逆）→ 语义优先，走决策表出口 1 并在 comment 自报。**自报字面格式见 §5.4。**
- priority：P0 主流程必经；P1 分支/回退等必需非主路径；P2 辅助；无法判定 → P1 + inferred。
- traits：audit 留痕 / rollback 回退 / branch 分支（两型均标）/ time_sensitive 时限 / data_constraint 前置校验；超时/自动触发改状态 → role="system"（system 不入 roles，仅作转换 role 取值）。落盘序 8。

**R12 分支落盘**：路径分歧 → 分立多条，各携分支值 precondition（constraint）、`branch_values=[本条仅在的分支值]`、role 取该分支执行者、标签同根后缀（t02/t02b）、traits 含 branch、note.branch_dimension。结果差异（路径落点同，仅措辞/口径/计分方式异）→ 共用一条，expected_results 逐值「若{维度}={值}，则…」，不声明 branch_values。归属铁律：(frm,to) 仅在单分支出现 → 必须声明；两分支皆有 → 共享，**当框架要求机读时以 `branch_values=[全部已注册值]` 显式表达共享（语义等价，登记册注「全值声明即共享」）**；平行流程型（同维度多章节各有完整生命周期、创建转换落点次序互逆）各分支全部后续推进转换均须声明，仅共有收尾共享。序 7 指向：路径分歧各 value 指向分支首条（创建）转换，结果差异指向共用转换；target_transition 以 action 词为锚，同动作多转换时括注消歧。落盘序 8。

**R13 因果**：Q1 X 变直接致 Y 变？需额外操作 → 约束，标 `[待写入: 序 11 XC]`；Q2 门禁已由 Y 侧 precondition 或既有 XC 表达 → 不写因果；Q3 上级作下级门禁 → 约束并标记，下级全完成上级自动推进 → 因果。**同动作共创建的出生同步不写因果**：判(b)/(c) composition 对的创建初始化由序5 lifecycle 承载，同动作拆行联动由序9 op_link 承载，序10 仅收跨动作级联——否则下游义务模型 lifecycle/auto 两 lane 会各生成同边 CO，洞4校验拒绝（同 (enabler,dependent) 边不允许跨 causal_type 共存）。trigger_source：desc / expected_results / action / bidi_coupling；evidence_transitions 必填（desc 可空加 comment）；confidence 显式 high、推导 medium。零调用须豁免登记（格式见 §5.5）。落盘序 10。

**R14 op-转换关联**：转换全部落盘后、序 11 前，逐实体对照 ops 与 add_trans，凡有状态迁移语义的 op 逐一登记（依据 = action 语义 + frm→to）；跨实体 note 点名目标实体；全文零调用须豁免登记。落盘序 9。

## §4 执行序列

表序落位不跳步，小节 API 即落盘义务；零调用仅在下表条件成立并登记豁免时合法：

| 序 | 步 | API | 规则 | 零调用处置 |
|---|---|---|---|---|
| 0 | 相位配置 | set_phase_config（可选） | 见下「相位配置」 | 流程表仅单维或无主维列时豁免登记 |
| 1 | 台账 | add_event ×N | §2、R6 | 仅全文无状态变化语句时豁免登记 |
| 2 | 词表 | set_prohibition_config 限一次 | 动作词根（去名词成分；操作/处理/进行类不入） | 不可为零 |
| 3 | 角色 | add_role、add_permission | §1.4 检索归并 | 无角色描述时豁免登记 |
| 4 | 分组/推导 | （草稿①完成） | R1–R3 | — |
| 5 | 实体 | add_entity | 见下 | 不可为零 |
| 6 | 结构 | add_structural | 四元判定 | 单实体文档豁免登记 |
| 7 | 分支 | add_branch_dimension | R4 | 无分支维度豁免登记 |
| 7b | 流程表 | add_flow_table ×分支数 | 见下「流程表」 | 有状态转换时不可为零（缺表 P2 fa 推导硬错误） |
| 8 | 转换 | add_trans（precond/state_ref 随行） | R7–R12（含 initial 创建转换 R7⑥） | 不可为零 |
| 8b | 状态别名 | add_state_alias（解释类裁决落点） | pr1 清单解释类裁决 | 无解释类裁决时豁免登记 |
| 9 | op关联 | link_op_transition | R14 | 无状态迁移 op 时豁免登记 |
| 10 | 因果 | add_causal | R13 | 无直接因果豁免登记 |
| 11 | 约束 | add_invalid、add_xc、add_br | 见下 | invalid 无明文禁止句豁免登记 |

**流程表（序 7b）细则**：每分支一张（branch=该分支值；非分支文档 `'default'`）。rows 逐行照录文档流程表：`row`=行号（文档行序，严格递增）；`actions`=该行动作名逐字（同格斜杠对等的推断动作放行，行 note 注依据）；`values={'E-XX.维度': [该行**新出现**的取值]}`——只记新出现值（to 态与初态出生行），from 态与持续未变的空格不重复记；行 note 记快照/推断依据。产物列（文件附件/产物）不入 values，但**产物行的动作必须入 actions**（A2「产物行对照」与 C36 依赖）。source_ref=表所在章节。**台账快照≠因果出生**：values 记录的是「该值在文档中何时出现」的事实，出生锚（哪条转换 to=该值、action 取谁）按 pr1 A2 裁决另行落盘，两者不一致时以 A2 标记注明。

**相位配置（序 0）**：`set_phase_config({"spine": [entity, dimension]})` 声明流程表**主维**——贯穿全表、行序即生命周期先后的列（如 项目状态）；声明后各维 first-appearance 秩按主维行相位校准（同行多列同相位），未声明则保持列内秩（跨维不可比，仅单维流程表可接受）。多列并行且无主维的文档不声明并豁免登记。

**状态别名（序 8b）**：`add_state_alias(entity, dimension, alias, canonical, source_ref, note)` 只承载 pr1 清单的**解释类裁决**（同格并列值并为单一状态、跨维度同名值归一等）；转录层（states/events/transitions/flow values）照录原值不动，别名声明表达合并解释，P2 入口按声明归一化。无裁决不声明——别名是解释，不是转录。

**动词回写**：`add_action_verbs(verbs)` / `add_prohibit_keywords(keywords)` 供序 1–11 任何位置发现新词时就地追加（去重），不必回改序 2。

**config 键名**：至少含 `action_verbs` 与 `prohibit_keywords`；`negation_prefixes` 与 `success_hints` 可选（框架有缺省，缺省行为以 `model.py` docstring 为准）。

**角色步细则**：name 原文逐字；无执行者标 readonly；归并仅限同一功能语句或同一章节内指称同一主体的两称（按 §1.4 检索统计章节），写入「角色别名归并」注释段；跨章节管理类称谓分立注册；门户角色与业务主体角色不归并；外部系统/设备注册为 role 并 `note={"external": True}`，框架不支持时映射 `role="system"` 并 note 点名真实主体。permission 的 operations = 具体操作名（限 session/ui/file/query/config 及不改状态 crud）。

**回写清单**（交付前集中核对）：□ 新动词 → action_verbs；□ 新角色（含外部主体）→ add_role；□ 新分支信号 → add_branch_dimension；□ 每个已注册分支维度 → 至少一条 BR 的 note.branch_dimension 承载；□ 斜杠例外/回退动作/系统动作 → operations；□ 权限 → add_permission；□ 每个流程表行 → add_flow_table（含产物行动作）；□ pr1 解释类裁决 → add_state_alias，结构类裁决 → 对应结构 + A2 标记；□ 多维流程表的主维 → set_phase_config spine。

**分类**：core = 状态枚举/多步骤多角色/审批链/独立载体/可独立循环（交集归 core），其余 managed。tags：approvable 有审批类转换；multi-state ≥2 维度；expirable 有失效/过期转换或 BR；collaborative 多角色操作同一维度；configurable 有 is_config 属性。

**operations 粒度**：op = 一个用户可感知的独立操作（按钮/菜单入口级）；同一页面多个筛选与查询控件合并为一个 query op；批量与单条操作分立；通知语义由 BR 承载；名称实体内唯一。category 按序命中注序号：① file（上传/下载/导出/导入）② session（登录/登出）③ ui（页面导航与界面交互，无数据变更）④ config（配置变更，不改业务状态）＞ crud ＞ query。expected_results 逐字取原文可观察结果，未述补加 inferred；note.role 必填。**op 具状态迁移语义但无对应转换 → note.comment 写「无对应转换：理由」。**

**crud 生命周期锚定义务（stage_hint_gap）**：crud op 无同动作转换（全模型）且无挂接时二选一——① 实际推动生命周期 → op 声明 stage_hint（anchor_state 优先），证据=流程表阶段列/章节句写入 note.comment；② 属性操作不迁移状态 → note.comment 写「无对应转换：理由」。声明②但 expected_results 提及已知状态值（≥3字）→ J23 矛盾警告进评审队列。

**结构四元**（首条命中，成套取自同一行）：
(a) A 为 B 提供配置/模板/分类且 B 独立创建 → reference/configuration_source；
(b) B 无独立创建、随 A 创建自动入 initial、每条 A 必有 B → composition/business_ownership；
(c) B 有独立创建、为 core 且有 dependent，A 为业务归属容器 → composition/business_ownership；
(d) B 有独立创建/前置条件/可能永不创建且不满足 (a)–(c) → reference/configuration_source。
优先级即列表序（首条命中），无附加对偶优先级【维护注：原始文本此位置 token 丢失，曾推定为「(c) 先于 (d)」；与首条命中冗余，已删——回源核对如另有对偶规则再补】。修正规则：A 仅为发起人/持有人 → 降级为 reference；B 核心产出属第三方 C → 改判 C→B；判 (b) 且 1:1 → 复核「每条 A 必有 B」，可能无 B 归 (d)。cardinality 父→子；M:N 无方向动词按叙述顺序。dependent：文档直写 B 的下级实体则有，未写则无加 medium，后续揭示升。**结构 note 须按 §5.4 格式自报判定级次。**

**invalid**：仅明文禁止的状态转换。**XC**：xc_source 见 §5.2；source_transition 填达 source_state 的生产者转换；镜像可省略（框架补）；联动 target_transition 必填。**BR**：仅规范性约束句，一句一 BR；category 与 restrictive 见 §5.2/§5.3；authorization 角色入 note.role（多角色写列表）；**多实体 BR 必填 constrained_entity**（增删改 → 操作对象；对称规则 → 任一 involved 实体并在 note.comment 注明「代表实体」；平台级约束取最直接受影响实体）；**每个已注册分支维度至少由一条 BR 的 note.branch_dimensions 或 note.branch_dimension 承载**；涉及已注册分支维度 → branch_dimensions 含此维度；系统行为 BR 的 entities_involved = 作用目标实体。

**交付前自查**（分两层）：
- 可运行机械项——执行环境能跑 Python 时，必须实际执行 `build()`（枚举非法会在 build 期直接抛错，这是免费的第一轮回喂）；并逐条核数：每个事件的 (entity, dimension) 存在于实体表；每条转换 frm/to ∈ 对应 states；**每个维度的 initial 有 frm=None 创建转换**；branch_values 引用的维度已注册；每个非初态有入边或在 terminal 或有孤岛 note；每条 inferred 配对 note；每条登记册有引用；引用的 tid/eid 可定位；**流程表 row 严格递增、列键命中已登记维度、转换端点与动作出现在覆盖分支表（C33）**；**A2 候选（C36 命中）已按 pr1 取证并在 note 落 A2 标记**；**产物字符串无弯引号与箭头（§5.7）**。
- 语义自查（无机械兜底）——台账正向完备、准入判据（R2/R4/R5/状态面准入）、分支信号已按 §1.4 回查、因果鉴别（R13）、每条登记册裁决有原文依据或明示类推来源。

## §5 编码规范

**5.1 API 速查**：

```python
m = DomainModel(source, document_scope)
m.set_phase_config({"spine": [entity, dimension]})  # 序 0，可选：流程表主维；缺省保持列内秩
m.add_event(eid, entity, dimension, action, actor, precondition, consequence, source_ref)
m.set_prohibition_config(config)  # 限一次；m.add_action_verbs(verbs); m.add_prohibit_keywords(keywords)
# add_action_verbs / add_prohibit_keywords：任意序发现新词就地追加（去重）
m.add_role(id, name, readonly=False); m.add_permission(role, operations)
m.add_entity(id, name, desc, type="core", tags, attributes, state_dimensions, operations)
# 维度元素：{"dimension_name": …, "states": [...], "initial": …, "terminal": [...], "inferred": [...], "note": {...}}
m.add_structural(frm, to, relation_type, cardinality, ownership_dimension, desc, confidence="high", note=None)
m.add_branch_dimension(dimension, entity, values, impact_scope, evidence, branches)
m.add_flow_table(branch, rows, source_ref)  # 序 7b，每分支一张（非分支文档 'default'）
# rows=[{"row": 行号, "actions": [动作名逐字], "values": {"E-XX.维度": [该行新出现取值]}, "note": {...}?}]
# values 只记新出现值；产物行（文件附件）动作须入 actions；行序=文档行序（C33）
m.add_trans(tid, entity, dimension, frm, to, action, role, preconditions, expected_results, traits, direction, priority, source_ref, note=None, branch_values=None)
m.add_state_alias(entity, dimension, alias, canonical, source_ref="", note=None)  # 序 8b：仅承载 pr1 解释类裁决
m.add_causal(frm, to, desc, trigger, trigger_source, evidence_transitions=None, rollback_propagation=False, confidence="high", note=None)
m.add_invalid(iid, entity, frm, to, reason, source_ref)
m.add_xc(xid, source_entity, source_transition, source_state, target_entity, target_dimension, target_condition, desc, source_ref, target_transition=None, xc_source=None)
# 注：当前框架 add_xc 无 note 形参（输入契约：XC 无 note 字段）；兜底语义的三字段写入 desc
m.add_br(bid, category, desc, entities_involved, source_ref, restrictive=False, note=None, constrained_entity=None, branch_dimensions=None)
m.link_op_transition(entity, op, transitions, note=None)
N(inferred=False, comment="", conflict="", branch_dimension="", role=None)
attr(name, desc, is_config=False)
op(name, category, expected_results, source_ref, note=None, linked_transitions=None, stage_hint=None, form_fields=None, page=None)
# linked_transitions 与 link_op_transition 二选一，同一 op 不得两处重复
# stage_hint 二选一：{"anchor_state": {"entity","dimension","state"}} 或 {"min_phase": N}
# crud 无同动作转换且不属属性操作时必填（义务见 §5 operations 粒度；缺落点=J23 评审队列）
precond(text, ptype, ref=None, note=None); state_ref(entity, dimension, state)
```

precond ptype（先 state_ref 匹配，无法消歧才降级；跨实体同名状态按 source_ref 位置就近归属）：

| 条件 | ptype | ref | note |
|---|---|---|---|
| 状态值可匹配到 (实体, 维度)，含跨主体与同实体跨维度门禁 | state_ref | state_ref(entity,dimension,state) | 缺省 |
| 状态值无法消歧 | constraint | null | {"comment": "降级理由…"} |
| 分支维度取值条件 | constraint | null | {"comment": "分支值条件"} |
| 一次性完成信号（持续状态门禁走 state_ref） | event_ref | null | 缺省 |
| 含"不可/不得/禁止/累计/按X计算" | constraint | null | 缺省 |

**5.2 枚举分层**：**枚举值以框架 `schema.py` 为准，本节各表仅提供语义分类。** 框架未支持的类别按下列降级并留痕：BR category → `restrictive`（note 首句写「语义类别 X，框架枚举未支持，降级 restrictive」）；xc_source → 语义最近编码值（兜底语义的 semantic_label/nearest/diff 三字段写入 desc）。性能类规则禁止降级为 timing（见 §7 反例 2）。
- 封闭枚举 = 既有编码值 + 兜底值 `其他`；选 `其他` 时 note 必填 `{"semantic_label": "真实语义", "nearest": "最接近编码值", "diff": "差异"}`（框架支持「其他」时适用；不支持时按上款降级）。
- xc_source 语义分类：镜像 | 联动 | 4.5判 | 分支差异 | 其他（级联失效、互斥约束、一致性同步等）
- BR category 语义分类：validation | computation | authorization | timing | notification | usability | display | performance | security | reliability | restrictive | 其他
- relation_type：reference | composition | 其他；ownership_dimension：business_ownership | configuration_source | 其他
- traits：audit | rollback | branch | time_sensitive | data_constraint（封闭，无兜底）

**5.3 restrictive 判据**（语义优先，例词仅提示）：判据 = 对行为设置强制性边界，违反则操作不成立、被拒绝或产生违规后果。例词：必须/不得/仅当/禁止/不能/不可/不超过/应/须/需/应当/严禁/务必/至少/仅限/唯一/"X日内"类量化。反例：可/建议/支持/允许/默认。举证义务：判 True → note 注命中原词；判 False 但句子含强制色彩 → note 注"支持性规则"理由。输入校验类规则按判据判，不因含"不能"自动为 True。

**5.4 判定自报**（分宽严两档；本节给默认形态，字面以校验器回喂消息为唯一契约，回喂提示的变体形态优先于本节默认值）：
- **宽匹配档**（comment 含任一圈号 ⓪–⑤ 或「序判」即通过）：普通 direction 自报，写 `序判③` 或 `序判⓪（frm=None）`。
- **严匹配档**（完整形态「序判X，语义Y（理由）」，缺任一成分即判未自报）：仅语义改判时——direction 与枚举序推导不一致，须写 `序判④，语义forward（先受理报名后方案设计）` 这类完整句。
- 结构判定：`判定(a)：` 至 `判定(d)：`，小写字母加半角冒号；禁止「判定A：」「判定C：」等大写无冒号形态。
- restrictive：`restrictive命中'原词'`；无例词时写 `restrictive命中'='（定义式等号为强制口径）` 并附判据说明。
- 分支 evidence：`①配置型`、`②运行时选择型`、`③隐式分支`。
- op category：命中①–④注序号。

**5.5 登记册格式**（类型四值）：
`# [Dn] 类型：{信号冲突|规则缺位|语义优先|豁免} | 情形：<原文信号或规则情形> | 裁决：<结果；多候选写"并列保留 A/B"；范围外写"out_of_scope：…"> | 引用：<R条目号；缺位写"缺位：类推自R<n>">`
**机读通道已核实**：校验器逐行扫描源码注释 `# [Dn]…`（parse_register），豁免识别 = 条目正文含 **API 名或步骤名的子串**（_exempted）；「裁决登记册」段位须存在、每条须有非空「引用」（可指步骤如「§4 序 11 零调用处置」，内容不校验）。豁免条目须四要素同现：`类型：豁免`、API 名逐字（如 add_invalid）、步骤序号、`零调用豁免`。豁免只对 warn 级缺调用有效（add_permission / add_structural / add_branch_dimension / precond / add_br / add_invalid / add_causal）；error 级缺调用（add_event / add_trans / add_role / add_entity / link_op_transition）无豁免通道，§4 零调用处置均以「确无内容」为前提。裁决改判在原条下追加「修订：…」。

**清单互引**：裁决源于 pr1 裁决清单条目的，引用栏写 `清单[An]`（如 `引用：清单[A-07]；R8`）；转录中新增歧义的条目注明 `清单[An] 转录中新增`（回环规则唯一出处 pr1_clarify.md §5）。

**5.6 document_scope 语法**：`§<起>–§<止>` 范围或 `§a；§b` 清单；排除章节列清单加理由；补读行段附注；平行流程差异注于 scope。产物 source_ref 须落在声明章节内（复合引用按 §1.5 书写序）。

**5.7 note 字段规范**：comment / ambiguity / inferred / branch_dimension / doc_identity / external / role，键名固定，不自造。
**字符集**：产物字符串（desc、expected_results、note、source_ref 等）禁用弯引号（“”‘’）与箭头（→ ← ↔）。引用用直角引号「」；转换方向写作 `frm=…、to=…`。原文中的弯引号按此规则转写，属机制契约优先于字符原样转录。

## §6 协作与降级

**6.1 框架回喂**：校验不通过收到 `[{"check", "labels", "expected"}]`，按 expected 最小修复——只改点名项及其连带依赖（台账简写、state_ref 端点、分支/引用注册、note 锚点），修补 confidence ≤ medium；根源漏事件先补 add_event 再补转换；裁决改判在登记册原条下追加「修订：…」。J 码 = 机制契约（消息自带修法）；C 码：C03 state_ref 端点降级 | C08 组合降级 | C12 crud 关联回填 | C31 分支回填偏差（按 action 词锚重写 target_transition）| C32 首现错挂 | C33 流程表行事实对账（行序/列键/端点与动作覆盖）| C34 别名声明对账 | C36 出生锚候选（pr1 A2「产物行对照」机械兜底，warn：按 A2 取证后在转换或行 note 落 A2 标记）。
**框架覆盖声明**：R 条目与框架校验冲突时，以回喂 expected 为准执行，并在登记册记 `类型：信号冲突`，写明冲突双方与取舍理由；不得以中断或沉默规避，也不得为消 warning 补造数据。当前已知冲突：R7② 唯一承载与 J10、§1.5 稳定 ID 优先与 J7 首-token 解析；R12 共有转换的机读形态见 R12 归属铁律（唯一出处）。曾列「R7① 拆行门禁与 J9」已核实消除：J9 实现自带同动作共创建豁免（note 自报 / 同动作已在父实体 / 携父 state_ref 三出路），与 R7① 现行文本对齐。框架侧修复对应检查后，应从本声明移除该条目。

**6.2 无校验器降级**：无回喂通道时执行 §4 交付前自查全项；能运行 Python 则必须实际执行 `build()` 作为第一道机械校验。

**6.3 分片协议**（§1.3 触发）：片0 骨架（实体、维度、states 词表、角色、分支）→ 各片按实体填转换与约束 → 合并片补跨片 XC/因果并汇总登记册。编号跨片延续；同 ID 实体维度取并集；各片引用前片 ID 合法。

**6.4 截断续读**：输入被截断 → 必须补读至文末再执行 §1.1；补读行段记入 document_scope 附注。断点锚点：`断点位置: 序 {N} | 已完成: {…} | 下一个待处理: {…}`。

## §7 示例（模式化，每例标注：模式｜可变｜不变）

```python
# 模式：跨主体门禁 + 聚合级铁律｜可变：实体/维度/状态词｜不变：父侧转换携子侧前置 state_ref，一条件一 precond
m.add_trans(
    tid="t31", entity="E-XM", dimension="通知状态",
    frm="未发送", to="已发送", action="能力验证预通知", role="项目管理员",
    preconditions=[precond(text="通知处于未发送状态", ptype="state_ref",
                           ref=state_ref("E-XM", "通知状态", "未发送")),
                   precond(text="报名记录处于报名成功状态", ptype="state_ref",
                           ref=state_ref("E-BMJL", "报名记录状态", "报名成功"))],
    expected_results=["通知状态变为已发送"],
    traits=[], direction="forward", priority="P0",
    source_ref="19.1能力验证提供者流程",
    note={"comment": "源自 e06；序判③；同动作同批改变 E-BMJL 状态（R6），父侧按 §2.4 携子侧门禁"})

# 模式：R7② 多面出生值唯一承载｜不变：仅首条创建转换写多面，其余拆行注指向；composition 子实体创建行携父门禁（J9）
m.add_trans(
    tid="t28", entity="E-BMJL", dimension="报名记录状态",
    frm=None, to="报名待审核", action="报名", role="能力验证参加者",
    preconditions=[precond(text="项目处于报名中状态", ptype="state_ref",
                           ref=state_ref("E-XM", "项目状态", "报名中"))],
    expected_results=["报名记录状态变为报名待审核",
                      "费用状态初始为待缴费", "发票状态初始为待开票"],
    traits=[], direction="forward", priority="P0",
    source_ref="19.1能力验证提供者流程",
    note={"comment": "源自 e28；序判⓪（frm=None）；首条创建转换承载多面出生值（R7②）；父门禁按 J9 携带；与 t40/t43 同动作拆行"})
# t40（费用状态创建）expected_results 写「费用状态初始为待缴费」，并按 J10 回填同动作其余出生值，note 注「多面出生见 t28」

# 模式：R7⑥ initial 创建转换｜不变：frm=None、to=initial；平行分支各携 branch_values
m.add_trans(
    tid="t52", entity="E-XM", dimension="通知状态",
    frm=None, to="未发送", action="能力验证计划发布", role="项目管理员",
    preconditions=[], expected_results=["通知状态初始为未发送"],
    traits=["branch"], direction="forward", priority="P0",
    source_ref="19.1能力验证提供者流程", branch_values=["能力验证"],
    note={"branch_dimension": "项目类型",
          "comment": "源自 e52；序判⓪（frm=None）；initial 由文档首现分支承载（R7 平行分支双创建）"})

# 模式：R12 平行流程型归属｜不变：分支专属转换声明 branch_values，共有收尾可全值声明
m.add_trans(
    tid="t04", entity="E-XM", dimension="项目状态",
    frm="报名中", to="待开始", action="设计方案编制", role="策划人员",
    preconditions=[precond(text="项目处于报名中状态", ptype="state_ref",
                           ref=state_ref("E-XM", "项目状态", "报名中"))],
    expected_results=["项目状态变为待开始"],
    traits=["branch"], direction="forward", priority="P0",
    source_ref="19.2测量审核提供者流程", branch_values=["测量审核"],
    note={"branch_dimension": "项目类型",
          "comment": "源自 e04；序判④，语义forward（先受理报名后方案设计）；登记册见 D3"})

# 模式：R4② 结果差异型分支｜可变：维度与取值｜不变：共用一条转换，expected_results 逐值声明，不声明 branch_values
m.add_branch_dimension(
    dimension="评分方式", entity="E-PJ", values=["分值", "权重"],
    impact_scope="转换结果",
    evidence="②运行时选择型：20.7.1「支持分值和权重两种评价方式」",
    branches={"分值": "20.7.1.2协同评价", "权重": "20.7.1.3评价确认"})
m.add_trans(
    tid="t50", entity="E-PJ", dimension="评价状态",
    frm="进行中", to="已关闭", action="结果确认", role="评价组长",
    preconditions=[precond(text="评价处于进行中状态", ptype="state_ref",
                           ref=state_ref("E-PJ", "评价状态", "进行中"))],
    expected_results=["评价状态变为已关闭",
                      "若评分方式=分值，则得分按分值累加",
                      "若评分方式=权重，则得分按权重加权"],
    traits=["audit"], direction="forward", priority="P0",
    source_ref="20.7.1.3评价确认",
    note={"comment": "源自 e50；序判③；结果差异型（R12），不声明 branch_values"})

# 模式：XC 兜底语义的可运行写法｜可变：实体与三字段内容｜不变：语义差异必须可追溯
# 注：当前框架 xc_source 封闭枚举为（镜像、4.5判、联动、分支差异），无「其他」档。
# 需要兜底时降级为语义最近的编码值，三字段写入 desc，并在登记册留痕。
m.add_xc(xid="x07", source_entity="E-XM", source_transition="t58", source_state="停用",
         target_entity="E-BMJL", target_dimension="报名记录状态",
         target_condition="已终止", target_transition="t30",
         desc="标准库停用后引用该标准库的进行中项目需级联终止报名。"
              "语义标签：级联失效传播；最接近编码值：联动；"
              "差异：联动为创建时同步初始化目标状态，本例为变更时向下传播终止",
         source_ref="20.4.2.5停用/启用标准库", xc_source="联动")

# 模式：系统行为 BR｜不变：entities_involved=作用目标实体；restrictive 注命中原词
m.add_br(
    bid="b13", category="notification",
    desc="系统每天上午9点对系统中的证书信息进行查询，证书距到期时间等于30天时通过邮件方式对用户进行提醒，并抄送项目管理员",
    entities_involved=["E-BMJL"], source_ref="20.5.2.3", restrictive=True,
    note={"comment": "restrictive命中'每天上午9点'（量化强制触发）；无状态落点，不入台账"})

# 模式：stage_hint 承载按钮可见性（R5 关联禁令）｜不变：不立状态机
op(name="文件整理", category="file",
   expected_results=["系统开启整理任务并提示「归档任务已开启，请稍后查看」"],
   source_ref="20.5.1.1文件整理",
   note=N(role="项目管理员", comment="按钮仅对已结束项目显示，异步提示不立状态机"),
   stage_hint={"anchor_state": {"entity": "E-XM", "dimension": "项目状态", "state": "已结束"}})
```

**登记册示例**：

```python
# [D1] 类型：信号冲突 | 情形：19.3枚举表将样品状态分组于验证项目状态，19.1该列首现行动作为缴费（报名侧），19.3首现行动作为样品领用登记（样品侧） | 裁决：平行分支承载互斥，独立建 E-YP | 引用：R1
# [D9] 类型：语义优先 | 情形：19.3 项目状态序判④ vs 先受理报名后方案设计的流程语义 | 裁决：语义 forward | 引用：R11
# [D18] 类型：豁免 | 情形：序 11 add_invalid 零调用——全文无明文禁止的状态转换 | 裁决：零调用豁免 | 引用：§4 序 11 零调用处置
# [D21] 类型：规则缺位 | 情形：原文出现"互斥单据"约束，xc_source 无对应值 | 裁决：类推自 R13 Q1，xc_source 取语义最近编码值并将三字段写入 desc | 引用：缺位：类推自R13
```

**反例集**（识别错误形态）：
1. 关键词误判：desc 含"不能"但属输入校验，不得因词命中直接判业务禁令，按 §5.3 判据处理；反之"需经审核通过后方可报名"无例词命中仍应判 restrictive=True。
2. 枚举硬塞：性能需求塞 timing 属硬塞，正确为 performance（框架未支持时降级 restrictive 而非 timing）；审计日志不可篡改属 security。
3. 顿号双读法：对"已核查、待发样"同时立两条 frm=待核查 的转换属双 frm 平行读法（定义见 §2.0），禁止；正确路径为 §2.3 消歧后落快照链或并列描述。
4. 回忆代替检索：孤岛判定凭印象判"原文无相关语句"属违规，必须按 §1.4 检索后下结论。
5. 分支漏注册：把「支持分值和权重两种评价方式」仅存为 attr 属性，违反 R4②；正确为注册 impact_scope=转换结果 的分支维度，并按结果差异型在 expected_results 逐值声明。
6. 字符违规：产物字符串使用弯引号或箭头（如 frm→to），触发 C10；正确为直角引号与 `frm=…、to=…` 写法（§5.7）。
7. 为消告警补造数据：J1 要求豁免即补一条虚构 add_invalid/add_causal，违反无据不立；正确为按 §5.5 登记豁免条目。
