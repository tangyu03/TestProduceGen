#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""字段校验 Then 的接地裁决与确定性派生 — S1 Type9 生成器与 V13 接地检查共用。

单源原则（同 sysfields.py / entity_operators.py）：「一条字段校验断言是否被属性
描述蕴含」只能有一份实现。此前 Type9 的字段校验 Then 全部来自 LLM
（nodes/field_validation.py，按属性描述生成、缓存），2026-12-18 审查发现其中混有
凭空发明的约束——"备注长度不能超过200字符"（desc: 字符；可选项）、"已获CMA认可
不能为空"（布尔）、"项目名称最长50字符"（desc: 项目名称）——Gate 里没有任何检查
器会抓。现在：

  field_verdict(core, desc)  → (grounded, rule)   蕴含裁决：必填 / 长度 / 范围 /
                                                   数字 / 唯一 / 一致 / 枚举 / 文件 /
                                                   格式 / 逐字改写；desc 无约束线索
                                                   的属性不得派生任何校验失败断言
  derive_field_thens(attr, desc) → [str]          从 desc 子句确定性派生断言（不走
                                                   LLM）；每条派生断言都必须通过
                                                   field_verdict（tests 断言）

S1 的组合策略（2026-12-18 A/B 裁决）：确定性派生 ∪ LLM 产出中通过 field_verdict
的条目，按 (target, 归一化断言) 去重，同 target 下一条包含另一条时保留更长者。
LLM 只能补充派生规则未覆盖的措辞，不能越过蕴含裁决。
"""
from __future__ import annotations

import re

_PUNCT = re.compile(r"[\s，。；：、,.;:!！?？（）()\[\]【】'\"“”‘’<>《》\-—_/\\|·]")
_WRAP = [
    re.compile(r"^(?:操作被拒绝|系统拒绝(?:该)?操作|操作失败|提交被拒绝)(?:并|且)?(?:提示|显示|给出)?[：:]?"),
    re.compile(r"^校验失败[，,]?\s*提示['‘]?"),
    re.compile(r"^(?:提示|显示|系统提示)[：:]"),
]
_TAIL = [re.compile(r"[（(]\s*(?:BR|XC|CO|RO|T|EO)[^）)]*[）)]\s*$"), re.compile(r"['’]$")]


def norm(s) -> str:
    return _PUNCT.sub("", str(s or ""))


def strip_wrapper(expectation: str) -> str:
    """剥模板包装："校验失败，提示'…'" → 核心断言。"""
    s = str(expectation or "").strip()
    for r in _WRAP:
        s = r.sub("", s, count=1)
    for r in _TAIL:
        s = r.sub("", s).strip()
    return s


def _bigrams(s: str) -> set:
    return {s[i:i + 2] for i in range(len(s) - 1)} if len(s) > 1 else {s}


def coverage(text: str, corpus: str) -> float:
    if not text:
        return 1.0
    if text in corpus:
        return 1.0
    bg, cb = _bigrams(text), _bigrams(corpus)
    return len(bg & cb) / max(len(bg), 1)


# ---------------------------------------------------------------------------
# 蕴含裁决
# ---------------------------------------------------------------------------
_OPTIONAL = re.compile(r"可选项|选填|可以为空|(?<![只不])可选(?![:：])")     # 可选:光盘… 是选项清单不是可选
_FIELD_RULES = [
    # (名称, 断言正则, 蕴含谓词 desc, 拒斥谓词 desc)
    ("required", re.compile(r"必填|不能为空|不可为空|留空"),
     lambda d: ("必填" in d or "必选" in d), lambda d: bool(_OPTIONAL.search(d))),
    ("length", re.compile(r"(?:长度|最长|超过|不超过|限制)[^0-9]{0,6}(\d+)|(\d+)\s*(?:个)?(?:字符|位)"),
     None, None),                                     # 数字比对在 field_verdict 内
    ("range", re.compile(r"(\d+)\s*[~到\-—]\s*(\d+)"), None, None),
    ("numeric", re.compile(r"应为数字|必须是数字|数字格式|只能填入[^，。；]*数字|格式[^，。；]*数字"),
     lambda d: "数字" in d, None),
    ("unique", re.compile(r"唯一|不可重复|已存在"),
     lambda d: "唯一" in d or "不可重复" in d or "重复" in d, None),
    ("consistency", re.compile(r"不一致|一致"), lambda d: "一致" in d, None),
    ("enum", re.compile(r"请选择|选择错误|有效的|取值须为"),
     lambda d: ("选择" in d or "下拉" in d or "可选" in d or "取值" in d), None),
    ("file", re.compile(r"上传|文件格式|文件大小|大小不大于"),
     lambda d: "上传" in d or "文件" in d, None),
    ("format", re.compile(r"格式|特殊字符|符号|汉字|中文|字母|邮箱|电话|手机|@|下划线|组成|位数字"),
     lambda d: any(k in d for k in ("数字", "邮箱", "字母", "下划线", "位", "格式", "汉字", "中文",
                                    "电话", "手机", "@", "符号", "yyyy", "日期", "组成")),
     None),
]
# desc 里存在约束线索才允许产生校验失败断言（"项目名称" 这种纯字段名描述不得派生）
_CUE = re.compile(r"必填|必选|可选|选填|数字|字符|唯一|重复|选择|下拉|上传|文件|格式|范围|~|-|—|/|长度|位|字母|下划线|汉字|中文|邮箱|电话|手机|取值|@|yyyy|日期|不超过|不大于|小于|大于|整数|小数|组成|一致|不能为空|标明")
_ENUM_SPLIT = re.compile(r"[、或和,，]")


_SEC_REF = re.compile(r"[（(]§[^）)]*[）)]")                 # （§20.8.3.1列表字段）
_CTRL = re.compile(r"(?:多行文本|文本|数字|文件|下拉|日期)?(?:输入框|选择框|文本框|下拉框|选择器)|单选按钮|复选框|控件|标识|字段")


def bare_desc(desc: str, attr: str) -> bool:
    """描述只是字段名/控件类型的复述（"邮箱"、"座机号码"、"默认实验室标识"、
    "文本输入框"）——没有陈述任何约束，不得派生校验失败断言。"""
    t = norm(_CTRL.sub("", _SEC_REF.sub("", desc or "")))
    return (not t) or (bool(norm(attr)) and t in norm(attr))


def rule_family(rule: str) -> str:
    """约束类型族：enum_values/enum 同族，其余按原名。用于"同属性同约束类型只留一条"。"""
    return "enum" if rule.startswith("enum") else rule


def field_verdict(core: str, desc: str, attr: str = "") -> tuple[bool, str]:
    """字段校验断言是否被属性描述蕴含。返回 (grounded, rule)。

    attr 为属性名（可选）：传入时 bare 描述（只复述字段名）直接判无约束线索。
    """
    core = strip_wrapper(core)
    d = norm(desc)
    if not _CUE.search(desc or "") or bare_desc(desc, attr):
        return False, "no_constraint_cue"
    desc_nums = set(re.findall(r"\d+(?:\.\d+)?", desc or ""))
    core_nums = set(re.findall(r"\d+(?:\.\d+)?", core))
    # 逐字子句：断言含 desc 的某个约束子句原文（"文件名必须标明文件级别"）
    cn0 = norm(core)
    for cl in re.split(r"[；;]", _SEC_REF.sub("", desc)):
        ncl = norm(cl)
        if len(ncl) >= 5 and ncl in cn0:
            return True, "verbatim_clause"
    # 逐字/高覆盖改写：断言整体（或去掉"X格式错误，"引导子句后的剩余）落在 desc 内
    if core_nums <= desc_nums:
        for cand in (core, re.sub(r"^[^，,]{1,12}?(?:格式错误|格式不正确|不正确|错误)[，,]", "", core)):
            cn = norm(cand)
            if len(cn) >= 3 and (cn in d or coverage(cn, d) >= 0.8):
                return True, "verbatim"
    for name, rx, ok, bad in _FIELD_RULES:
        if not rx.search(core):
            continue
        if name == "length":
            n = re.search(r"\d+", core)
            ok_len = bool(n and n.group(0) in desc_nums and any(k in d for k in ("字符", "位", "长度")))
            return ok_len, ("length" if ok_len else "length_unsupported")
        if name == "range":
            m = _FIELD_RULES[2][1].search(core)
            ok_r = bool(m and m.group(1) in desc_nums and m.group(2) in desc_nums)
            return ok_r, ("range" if ok_r else "range_unsupported")
        if name == "enum":
            # 枚举：断言列出的每个值都须出现在 desc（"请选择A级、B级或C级"）
            m = re.search(r"请选择(.+)$", core)
            if m:
                vals = [re.sub(r"^有效的", "", v.strip("等 ")) for v in _ENUM_SPLIT.split(m.group(1))]
                vals = [v for v in vals if v]
                if vals and all(v in desc for v in vals):
                    return True, "enum_values"
                # 断言列出的枚举值不在 desc 中 → 发明值（"请选择项目类型" 这类以字段名
                # 作占位的泛化提示除外，交由下方的选择/下拉线索裁决）
                if vals and not all(norm(v) in norm(attr) for v in vals):
                    return False, "enum_values_unsupported"
        if ok and not ok(d):
            return False, f"{name}_unsupported"
        if bad and bad(d):
            return False, f"{name}_contradicted"
        # 断言里出现的数字必须都来自 desc（"不能超过200字符" vs desc 无 200）
        if core_nums - desc_nums:
            return False, f"{name}_number_unsupported"
        return True, name
    return False, "unclassified"


# ---------------------------------------------------------------------------
# 确定性派生：desc 子句 → 断言
# ---------------------------------------------------------------------------
_NUMERIC_PAIR = re.compile(r"(\d)\s*([^\d]+)")


def _enum_values(cl: str) -> list[str] | None:
    """子句里的枚举值清单："只可选:A级、B级、C级" / "光盘、纸质等" / "同意/退回"。"""
    m = re.match(r"^(?:只可选|可选|下拉选项|取值范围)[:：](.+)$", cl)
    body = m.group(1) if m else cl
    body = re.sub(r"[（(][^）)]*[）)]\s*$", "", body).rstrip("等")
    if "/" in body and "、" not in body:
        vals = [v.strip() for v in body.split("/") if v.strip()]
    else:
        vals = [v.strip() for v in body.split("、") if v.strip()]
    if len(vals) < 2 or any(len(v) > 12 for v in vals):
        return None
    return vals


def derive_field_thens(attr: str, desc: str) -> list[str]:
    """从属性描述确定性派生校验失败断言（核心文本，不含"校验失败，提示'"包装）。

    每条断言都必须通过 field_verdict（见 tests）。desc 无约束线索 → []。
    """
    out: list[str] = []
    desc = (desc or "").strip()
    if not _CUE.search(desc) or bare_desc(desc, attr):
        return out
    text = _SEC_REF.sub("", desc)
    clauses = [c.strip() for c in re.split(r"[；;]", text) if c.strip()]
    optional_whole = bool(_OPTIONAL.search(text)) and "必填" not in text
    seen: set[str] = set()

    def add(core: str):
        if core and norm(core) not in seen and field_verdict(core, desc)[0]:
            seen.add(norm(core))
            out.append(core)

    has_range = False
    generic_numeric = ""
    for cl in clauses:
        # 条件必填："载体类别为纸质时必填项"
        m = re.match(r"^(.+?)时必填项?$", cl)
        if m:
            cond = m.group(1)
            add(f"{cond}时必填，不能为空" if cond.startswith(attr)
                else f"{cond}时{attr}必填，不能为空")
            continue
        if re.search(r"必填项?|必选", cl) and not optional_whole:
            add(f"{attr}必填，不能为空")
            continue
        # 长度
        m = re.match(r"^长度大于等于(\d+)个字符小于等于(\d+)个字符$", cl)
        if m:
            add(f"{attr}长度须在{m.group(1)}到{m.group(2)}个字符之间")
            continue
        m = re.match(r"^(?:最长)?(\d+)个字符$", cl)
        if m:
            add(f"{attr}长度不能超过{m.group(1)}字符")
            continue
        # 数值范围
        m = re.match(r"^数值范围(\d+)-(\d+)$", cl)
        if m:
            add(f"{attr}必须在{m.group(1)}到{m.group(2)}之间")
            has_range = True
            continue
        m = re.match(r"^(?:只能填入|输入)(\d+)~(\d+)之间的(?:整数|数字)$|(?:只能填入|输入)(\d+)~(\d+)数字$", cl)
        if m:
            lo, hi = m.group(1) or m.group(3), m.group(2) or m.group(4)
            add(f"{attr}只能填入{lo}到{hi}之间的数字")
            has_range = True
            continue
        m = re.search(r"不大于(\d+\s*GB)$", cl)
        if m and not cl.startswith("导出"):
            add(f"{attr}大小不大于{m.group(1)}")
            continue
        # 唯一（"备选人唯一时默认填充" 是填充时机描述，不是字段唯一约束）
        if re.fullmatch(r"(?:名称|编号)?唯一|不可重复|必填项[，,] ?唯一|必填项，唯一|[^，,]{0,8}唯一(?:编号|名称|编码|号)", cl):
            add(f"{attr}已存在，请输入唯一值")
            continue
        # 一致
        m = re.match(r"^与(.+?)一致$", cl)
        if m:
            add(f"{attr}与{m.group(1)}不一致")
            continue
        # 组成 / 包含 / 不包含
        m = re.match(r"^可以由(.+?)组成$", cl)
        if m:
            add(f"{attr}只能由{m.group(1)}组成")
            continue
        m = re.match(r"^由(.+?)组成$", cl)
        if m:
            add(f"{attr}须由{m.group(1)}组成")
            continue
        m = re.match(r"^必须包含(.+)$", cl)
        if m:
            add(f"{attr}必须包含{m.group(1)}")
            continue
        m = re.match(r"^不能包含(.+)$", cl)
        if m:
            add(f"{attr}不能包含{m.group(1)}")
            continue
        # 手机号规则
        m = re.match(r"^第一位数字(\d)，第二位数字[:：](.+)，一共(\d+)位数字$", cl)
        if m:
            add(f"{attr}须为{m.group(3)}位数字且第一位为{m.group(1)}、第二位为{m.group(2)}")
            continue
        # 日期格式
        if re.match(r"^yyyy-mm-dd( hh:mm:ss)?$", cl):
            add(f"{attr}格式不正确，正确格式为{cl}")
            continue
        # 取值范围:1系统管理员2普通用户…
        m = re.match(r"^取值范围[:：](.+)$", cl)
        if m and re.match(r"^\d", m.group(1)):
            pairs = _NUMERIC_PAIR.findall(m.group(1))
            if pairs:
                add(f"{attr}取值须为" + "/".join(f"{n}{name}" for n, name in pairs))
                continue
        # 文件名标明级别 / 选择其它时必填内容：逐字约束
        if re.match(r"^(?:文件名必须标明.+|选择.+?时.+?必须.+)$", cl):
            add(cl)                      # 子句自带主语（文件名/选择…时），不再冠属性名
            continue
        # 枚举清单（只可选:… / 可选:… / 下拉选项:… / 从…中选择 / 裸清单）
        m = re.match(r"^从(.+?)中选择$", cl)
        enum_body = m.group(1) if m else (cl if re.match(r"^(?:只可选|可选|下拉选项)[:：]", cl) else None)
        if (enum_body is None and ("、" in cl or "/" in cl) and not re.search(r"[，,：:]", cl)
                and not cl.startswith("包括")):
            enum_body = cl
        if enum_body:
            vals = _enum_values(enum_body)
            if vals:
                add(f"{attr}选择错误，请选择{'、'.join(vals)}")
                continue
        # 类型"数字"：仅在未派生出更具体的格式/范围/一致规则时作为兜底
        if cl == "数字" and not has_range:
            generic_numeric = f"{attr}格式错误，应为数字"
            continue
    if generic_numeric and not out:
        add(generic_numeric)
    return out
