
t = {}
a = f"{','.join(t.get('k', []))}"
b = f" [cross: {','.join(t.get('k', []))]}"
c = f"{','.join(t.get('k') or [])}"
d = f" [cross: {','.join(t.get('k') or [])]}"
print('all-ok', repr(a), repr(b), repr(c), repr(d))
