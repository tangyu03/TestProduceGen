"""Phase 1c patch 1: TO host skips action-echo expected_results (P2-merged CRUD EO er)."""
p = 'nodes/s1_generation.py'
s = open(p, encoding='utf-8').read()
old = """                    for er in to.get('expected_results', []) or []:
                        er_text = str(er).strip()
                        # 翻状态句跳过：元组复述由上方「状态流转」Then 承担（_FLIP_SENT_RE 注）
                        if er_text and er_text != f"状态转换为{to_state}" \\
                                and not _FLIP_SENT_RE.search(er_text):"""
new = """                    _to_action = str(to.get("action") or to.get("name") or "")
                    for er in to.get('expected_results', []) or []:
                        er_text = str(er).strip()
                        # 翻状态句跳过：元组复述由上方「状态流转」Then 承担（_FLIP_SENT_RE 注）；
                        # 操作名回声（P2 并入的同动作 CRUD EO 的 er "发票开具"）不成 Then
                        if er_text and er_text != f"状态转换为{to_state}" \\
                                and not _FLIP_SENT_RE.search(er_text) \\
                                and not _is_echo_text(er_text, _to_action):"""
assert s.count(old) == 1, s.count(old)
s = s.replace(old, new, 1)
open(p, 'w', encoding='utf-8', newline='').write(s)
print('ok')
