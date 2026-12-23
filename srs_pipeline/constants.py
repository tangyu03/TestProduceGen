"""全部枚举常量集中于此。prompt 修订（如新增 trait、direction）时只改本文件。"""
import re

OP_CATEGORIES = ("session", "ui", "file", "query", "crud", "config")
# time：时间边界前置（如「载体持有时间到期前12小时」）。trans.traits 的
# time_sensitive 不再手写，由 add_trans 从 time 前置派生（2026-12-17 第一性原理
# 裁决：PT017 t06/t30/t63 手标 time_sensitive 却无任何时间边界，产出 6 个 bogus
# 边界/过期用例；trait 必须有可执行的时间前置背书）。
PRECOND_TYPES = ("state_ref", "event_ref", "constraint", "time")
TRAITS = ("audit", "rollback", "branch", "time_sensitive", "data_constraint")
DIRECTIONS = ("forward", "backward", "lateral", "resume")
PRIORITIES = ("P0", "P1", "P2")
RELATION_TYPES = ("composition", "reference", "hierarchy", "self_reference")
CARDINALITIES = ("1:N", "1:1", "M:N")                      # 永不 N:1
OWNERSHIP_DIMS = ("business_ownership", "management_dimension", "configuration_source")
TRIGGER_SOURCES = ("cross_entity", "action", "expected_results",
                   "desc", "business_rule", "bidi_coupling")
BR_CATEGORIES = ("validation", "computation", "authorization",
                 "timing", "notification", "usability", "display","restrictive")
# 规则的可观测形态（闭集，P1 显式声明，不由 category 词检推导——2026-12-17
# 第一性原理裁决）。S1 按 kind 选模板，不再从描述文本猜"是否禁令"：
#   reject  违规操作被拒绝（校验/授权/完整性）→ When=尝试违规操作, Then=拒绝+状态不变
#   confirm 操作须经确认才生效（删除/退出确认）→ When=执行操作, Then=确认提示; 确定→生效/取消→不生效
#   auto    条件触发的系统自动动作（定时/计数/事件）→ When=系统触发, Then=效果
#   compute 派生值/公式 → Then=计算口径（oracle）
#   show    界面呈现（字段/标识/菜单/提示内容）→ When=打开页面, Then=元素可见
#   gate    状态门禁可用性（E 处于 S 时操作 O 受约束 C）→ Given=S, When=O, Then=C
BR_KINDS = ("reject", "confirm", "auto", "compute", "show", "gate")
# 拦截性 kind（restrictive 的派生源）：reject/confirm/gate 三类规则对操作有拦截/门禁语义。
BR_INTERCEPTIVE_KINDS = ("reject", "confirm", "gate")
BR_ENFORCEMENTS = ("mandatory", "conditional")
ENTITY_TYPES = ("core", "managed")
TAGS = ("approvable", "multi-state", "expirable", "collaborative", "configurable",
       "foundation")  # foundation：基础数据实体（实验室/标准库），S3 前置实体带据此整带前置（2026-12-15 用户裁决）
CONFIDENCE = ("high", "medium", "low")
RESERVED_ROLES = ("system", "系统")                        # 4.3：保留角色(英/中)，引用校验豁免

# 铁律8：trigger_source 优先级（索引小者优先级高，去重仅升级不降级）
TRIGGER_PRIORITY = {name: i for i, name in enumerate(TRIGGER_SOURCES)}

# Step 2 联动约束：composition↔business_ownership，reference↔configuration_source
OWNERSHIP_BY_RELATION = {"composition": "business_ownership",
                         "reference": "configuration_source"}

# 铁律14：局部标签形态（t01/t07a/tp01/p04/u01/o01/s01/x01/b01/i01 等），
# 编号移交前数据文件统一用此形态；编号移交（_assign_ids）按此改写交叉引用。
# 中文需求文本中"小写字母+数字"几乎必是标签，误伤可忽略。
# 词界：不可用 \b——CJK 是 Unicode 词字符，「源自e01」中 自→e 无 \b 词界，
# 标签紧跟中文时匹配不出（v10 全写「源自e01」→ C27 133 条假误报）。用负向
# 断言（前后非 ASCII 字母/数字），CJK/标点/空格/串首均放行，仍拒 xe01/e012。
LOCAL_LABEL = re.compile(r"(?<![A-Za-z0-9])[a-z]{1,3}\d{2,3}[a-z]?(?![A-Za-z0-9])")

# 事件标签形态（validate_llm fail-fast；e01/e03b…）。[etxbi] 为可被引用的
# 局部标签前缀全集（event/transition/xc/br/invalid），事件 id 仅用 e。
EVENT_LABEL = re.compile(r"[etxbi]\d{2,3}[a-z]?")

# Step 5 XC 四来源分类（add_xc 的 xc_source 枚举；desc 前缀由框架按此生成）
XC_SOURCES = ("镜像", "4.5判", "联动", "分支差异")

# 最终 desc 形态（前缀 + 注入标签 + 语义内容，单一真相源）。{label} 由 assemble
# 在 _assign_ids 改写后注入正式号：
#   镜像/分支差异 → target_transition（消费者/持有跨实体前置条件的转换，与 C04 同源）
#   联动          → source_transition（触发联动的生产者，与手工数据同源）
#   4.5判         → 无 label
XC_DESC_TPL = {
    "镜像":    "镜像 {label} {desc}",
    "4.5判":   "由 Step 4.5 约束-因果鉴别确认：{desc}",
    "联动":    "联动: {label}{desc}",
    "分支差异": "分支[{label}]{desc}",
}

# 旧数据（golden 冻结）desc 前缀 → (来源, 剥掉前缀后语义) 的向后兼容正则表。
# 命中即反推 xc_source 并剥掉前缀+残留"T-tXX"标签，供 assemble 统一重建。
XC_LEGACY_RE = (
    ("镜像",  re.compile(r"^镜像\s*(?:T-?)?[a-z]?\d+[a-z]?\s*")),
    ("4.5判", re.compile(r"^由\s*Step\s*4\.\d\s*约束-因果鉴别确认[：:]?\s*")),
    ("联动",  re.compile(r"^联动:?\s*(?:T-?)?[a-z]?\d+[a-z]?\s*")),
    ("分支差异", re.compile(r"^分支\[.*?\]\s*")),
)
