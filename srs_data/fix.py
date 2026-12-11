import re, pathlib, shutil
p = pathlib.Path("srs_data/ps2.py")
s = p.read_text(encoding="utf-8")
shutil.copy(p, p.with_suffix(".py.bak"))
new, n = re.subn(r'"(FR-[^"]+?)；([^"]+)"', r'"\2；\1"', s)
p.write_text(new, encoding="utf-8")
print("replaced:", n)
