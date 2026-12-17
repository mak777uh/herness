from pathlib import Path
p = Path(r"C:\111\herness-lab\ISSUES.md")
s = p.read_text(encoding="utf-8")
if "T-171" not in s:
    s += """

## T-171 — OPT-021 architecture decision (herness-dev, 16.12 23:59)

- **T-171 (decision, PASS):** по evidence T-162/T-164/T-167 (reread-цикл настоящий; prompt-only и ReadOnceLink не помогли) рекомендован **путь B** — host-side task decomposition/scope guard вне sealed (ограниченные подзадачи <=3, один файл/раздел, provenance, синтез; Phase 0 только temp) как минимальный безопасный. **Путь A** — штатный sealed successor/R17 для dedup-read в loopmod — только fallback после явного решения владельца/лида и полного W03/W18 successor-процесса; T-171 sealed R16/R17/loopmod не менял. Design: docs/OPT-021-ARCH-DECISION.md; prereg E-0194 lab/prereg/OPT-021-DECOMPOSITION-R1.json (критерии 2/2 B1/B5 complete с цитатами, 0 stall/steps/truncated, calls<=24, seconds<=300). B-прототип не реализован/live не прогонялся; OPT-021 остаётся OPEN до проверки B или одобренного A. Активные 8791/8790/GUI/ключи/intake/state не тронуты.
"""
    p.write_text(s, encoding="utf-8")
    print("ISSUES appended T-171")
else:
    print("T-171 already in ISSUES")
