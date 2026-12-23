
t = {}
r1 = f" [cross: {','.join(t.get('cross_refs', []))}]"
r2 = f" [cross: {','.join(t.get('cross_refs') or [])]}"
print('both OK', repr(r1), repr(r2))
