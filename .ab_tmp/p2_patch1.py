"""Phase 2 patch 1: hints carry only executor actions (no 核对… assertions, which
duplicate Then); compound-action echo; renderer Then subject rule (primary dimension
only drops subject; effect-only self-loop uses entity as subject); 步骤N: prefix
strip; title sentinel-prefix strip broadened."""


def patch(path, pairs):
    s = open(path, encoding='utf-8').read()
    for old, new in pairs:
        assert s.count(old) == 1, (path, old[:80], s.count(old))
        s = s.replace(old, new, 1)
    open(path, 'w', encoding='utf-8', newline='').write(s)


patch('nodes/s1_generation.py', [
# ---- compound-action echo
('''    t = (text or "").strip()
    o = (op_name or "").strip()
    if not t or not o:
        return False
    return t in {o, o + "完成", o + "成功", "完成" + o, "执行" + o, o + "操作"} or (
        o in t and len(t) <= len(o) + 3)''',
'''    t = (text or "").strip()
    o = (op_name or "").strip()
    if not t or not o:
        return False
    # 复合动作（"样品发放,作业指导书发送"）的任一子步骤同样是回声
    for part in [o] + [p.strip() for p in re.split(r"[，,、]", o) if p.strip()]:
        if t in {part, part + "完成", part + "成功", "完成" + part,
                 "执行" + part, part + "操作"} or (part in t and len(t) <= len(part) + 3):
            return True
    return False'''),
# ---- confirm hints
('''            hints = [f"导航至{zh}页面", f"执行{op}，先选择取消核对未执行，再执行并选择确定核对生效"]''',
'''            # 操作提示只写执行者动作（两轮：取消 / 确定）；"核对…"断言由 Then 承担
            hints = [f"导航至{zh}页面", f"执行{op}并选择取消，再重新执行并选择确定"]'''),
# ---- compute hints
('''            hints = [f"导航至{zh}页面", f"按规则准备输入数据，执行{op}，核对计算结果"]''',
'''            hints = [f"导航至{zh}页面"]'''),
# ---- show hints
('''            hints = [f"导航至{zh}页面"] + ([f"执行{op_txt}，核对页面显示内容"] if op_txt
                                          else ["核对页面显示内容与规则描述一致"])''',
'''            hints = [f"导航至{zh}页面"]'''),
# ---- auto op-trigger hints: navigate to the observed entity's page
('''                hints = [f"导航至{eo_zh}页面", f"执行{top}后核对{zh}记录内容"]''',
'''                hints = [f"导航至{eo_zh}页面"] + ([f"导航至{zh}页面"] if zh != eo_zh else [])'''),
# ---- schedule hints
('''            hints = [f"构造触发条件（{trig}）",
                     ("等待系统自动处理（或手动触发定时任务）后核对结果" if tc
                      else "核对系统自动处理的结果")]''',
'''            hints = [f"构造触发条件（{trig}）"] + (
                ["等待系统自动处理（或手动触发定时任务）"] if tc else [])'''),
# ---- reject hints
('''        hints = ([f"导航至{zh}页面", f"在{op}表单中按规则填入违规值并提交，核对拒绝提示"] if _is_create_op(op)
                 else [f"导航至{zh}页面", f"按规则构造前置数据后尝试{op}，核对操作被拒绝且状态未变"])
        if g["authz_neg"]:
            hints = [f"以{actor}身份登录", f"尝试{op}，核对访问被拒绝"]''',
'''        # 前置数据由 Given 陈述、违规输入与尝试动作已在 When action，拒绝断言在
        # Then——提示只留导航 / 以低权限身份登录两类执行者动作
        hints = [f"导航至{zh}页面"]
        if g["authz_neg"]:
            hints = [f"导航至{zh}页面", f"以{actor}身份登录"]'''),
])

patch('main.py', [
# ---- 步骤N: prefix strip in When steps
('''                when_steps = [h for h in op_hints]
                if not tautological_rule:''',
'''                # 复合动作子步骤行 "步骤1：X"：有序列表已编号，剥掉内嵌序号标签
                when_steps = [re.sub(r"^步骤\\d+[：:]\\s*", "", h) for h in op_hints]
                if not tautological_rule:'''),
# ---- title: sentinel-prefix strip whenever an existence sentinel/restatement given exists
('''        mgmt_fallback_givens = [
            g for g in (proc.get("givens") or [])
            if g.get("state", "") == "存在"
            and re.sub(r"^\\[实例 \\d+\\]\\s*", "", g.get("description", "") or "") == "操作入口可用"
        ]
        is_mgmt_fallback = bool(mgmt_fallback_givens) and len(mgmt_fallback_givens) == len(proc.get("givens") or [])''',
'''        # 2026-12-18：存在哨兵（"操作入口可用"）与无锚实体的 "{实体}已存在" 复述
        # （state="存在"）都不是被测条件；只要用例带这类 Given，标题里同源的
        # 条件短语（"X存在时，" / "X存在且"）一并剥除，不再要求"全部 Given 都是哨兵"
        is_mgmt_fallback = any(
            g.get("state", "") == "存在" for g in (proc.get("givens") or []))'''),
('''        if is_mgmt_fallback:
            title = re.sub(r"^(?:操作入口可用|[^，]+存在)时，", "", title)''',
'''        if is_mgmt_fallback:
            title = re.sub(r"^(?:操作入口可用|[^，]+?存在)时，", "", title)
            title = re.sub(r"^(?:操作入口可用|[^，]{1,16}?已?存在)且", "", title)'''),
])
print('ok')
