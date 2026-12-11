# -*- coding: utf-8 -*-
"""临时诊断：统计 pt15_output.md 中机器味模式（用后即删）。"""
import re
import sys
import io

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

t = open("pt15_output.md", encoding="utf-8").read()
print("操作事件:", t.count("操作事件"))
print("(初始):", t.count("(初始)"))
print("(None):", t.count("(None)"))
print("by 总数:", len(re.findall(r" by \S+", t)))

# When 行事件模板统计
evs = re.findall(r"^\d+\. (.+?)(?: by \S+)?(?: \[.*)?$", t, re.M)
tmpl = [e for e in evs if e.endswith("事件")]
print("以「事件」结尾的 When 步骤:", len(tmpl))
for e in sorted(set(tmpl)):
    print("  ", e, "x", tmpl.count(e))
