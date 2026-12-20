# T-640 — AV-SHELL-EVAL-R0: синтез локальных измерений (executor-research)

Дата: 2026-12-20. Verdict: **PASS** (docs/research synthesis; no new live runs). Создан `docs/nexus/AV-SHELL-EVAL-R0.md`.

## Что в документе
- **RU-резюме владельцу**: что реально подтверждено локально (DXGI probe hardware S_OK но 0 timed frames T-619; свой Tk capture+diff+OCR T-627; клик по своей кнопке T-631; compact JSON→terminal B −39.89% байт T-626; SmolLM2 реально ответила на 6/84 вопросов T-628; NumPy toy reservoir T-630; offline contract T-633; policy-тесты T-636 + live failed), а что нет.
- **Таблица модальность vs измерено vs ограничения** по T-619/T-625/T-626/T-627/T-628/T-630/T-633/T-636/T-553/T-555/T-520/T-521.
- **Сравнение подходов**: Screenshot/CUA — только своё окно/одна мутация/один клик; AgentView/UIA — только дизайн (реальных UIA-снимков нет); screen shell terminal — только размер представления (понимание не измерено); гибрид — только гипотезы. **Никакого вывода «X лучше Y» нет.**
- **10 угроз валидности/чего не хватает**: один свой Tk-контент, нет единого протокола/парного дизайна, screenshot-CUA baseline не реализован, нет UIA-данных, T-628 6/84, разные железки/GPU quirks, байты≠токены≠качество, синтетика≠GUI, приватность захвата, нет prereg (NEXUS-01 live не исполнялся, `live_execution_authorized=false`; реальные OSWorld IDs не заявлены).
- **Что делать дальше**: owner-gated live prereg (NEXUS-01/NEXUS-02) 10–20 реальных задач с одинаковым harness/budget/prompt/grader, human baseline, negative controls; до этого — NOT CLAIMED.
- Ссылки на все локальные отчёты/evidence и GitHub path.

## Evidence
`docs/nexus/AV-SHELL-EVAL-R0.md` + sha256 исходных документов в `lab/tasks/T-640-evidence/summary.json`. Новых live-прогонов/сети/браузера нет.

## Границы
Синтез по чтению существующих отчётов/JSON/логов; часть цифр взята из отчётов как есть; live не перепроверялись; design-гипотезы NEXUS-01/02 не продвигаются как результаты; UNKNOWN перечислены явно.
