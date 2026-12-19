p=r'C:\111\herness\core\task_protocol.py'
s=open(p,encoding='utf-8').read()
if '_T377_LEVELS' not in s:
    anchor="def _text(value: str, field: str) -> None:"
    assert s.count(anchor)==1, "anchor not found"
    helper='''# T-377 (UI audit §7): три обязательных уровня UI-приёмки (Visual / Interaction / Usability).
# Для ui_impact=yes PASS обязан явно назвать все три уровня и live CUA; скриншот/unit-тест не заменяют
# live CUA; PARTIAL/FAIL не ограничиваются (честное ограничение фиксируется текстом).
_T377_LEVELS = ("visual", "interaction", "usability")
_T377_COVERED = {
    "visual": __import__("re").compile(r"\\bvisual\\b[^\\n]{0,90}\\b(passed|covered|verified|screenshot\\w*|headless|skipped|not run|unavailable|огранич\\w*)\\b", __import__("re").I),
    "interaction": __import__("re").compile(r"\\binteraction\\b[^\\n]{0,90}\\b(passed|covered|verified|click\\w*|pointer|headless|cua|skipped|not run|unavailable|огранич\\w*)\\b", __import__("re").I),
    "usability": __import__("re").compile(r"\\busability\\b[^\\n]{0,90}\\b(passed|covered|verified|scenario\\w*|headless|skipped|not run|unavailable|огранич\\w*)\\b", __import__("re").I),
}
_T377_LIVE_CUA = __import__("re").compile(r"\\blive[ _-]?cua\\b", __import__("re").I)


def ui_acceptance_levels_missing(ui_evidence: str) -> list[str]:
    """T-377: для PASS уровнями обязательны Visual/Interaction/Usability с evidence и live CUA."""
    low = (ui_evidence or "").lower()
    missing = [lv for lv in _T377_LEVELS if not _T377_COVERED[lv].search(low)]
    issues = [f"T-377: уровень {lv} не указан с evidence" for lv in missing]
    if not _T377_LIVE_CUA.search(low):
        issues.append("T-377: PASS без live CUA (скриншот/unit-тест не заменяют live CUA)")
    if __import__("re").search(r"unit[- ]test", low) and "visual" not in _T377_LEVELS:
        issues.append("T-377: unit-тест не закрывает Visual")
    elif __import__("re").search(r"unit[- ]test", low) and not _T377_COVERED["visual"].search(low):
        issues.append("T-377: unit-тест не закрывает Visual")
    return issues


'''
    s=s.replace(anchor, helper+anchor)
    # add check inside validate after existing hashed_ui_refs check block
    old='''            if not any(ref in self.ui_evidence for ref in hashed_ui_refs):
                raise TaskProtocolError(
                    f"{self.id}: ui_evidence должен ссылаться на конкретный file/report "
                    "из evidence с SHA-256"
                )'''
    assert s.count(old)==1, "existing check not found"
    new=old+'''
            # T-377: три уровня UI-приёмки обязательны для PASS (Visual/Interaction/Usability + live CUA);
            # отсутствие live CUA не заменяется скриншотом/юнит-тестом — такой PASS отвергается.
            _t377_issues = ui_acceptance_levels_missing(self.ui_evidence or "")
            if _t377_issues:
                raise TaskProtocolError(f"{self.id}: ui_evidence PASS неполный: " + "; ".join(_t377_issues))'''
    s=s.replace(old,new)
    open(p,'w',encoding='utf-8',newline='\n').write(s)
    print("integrated")
else:
    print("already integrated")
