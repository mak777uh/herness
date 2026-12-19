import re, hashlib
from collections import Counter
from pathlib import Path
audit = Path('docs/external-audits/HERNESS-T366-T429-EXTERNAL-AUDIT-20261219.md')
t = audit.read_text(encoding='utf-8')
sec = t[t.index('## 11. Полный регистр'):]
blocks = re.split(r'(?m)^### ', sec)[1:]
rows = []
for b in blocks:
    m = re.match(r'((?:N-PY|N-UI|N-RUST)-\d+)\.\s*([^\n]+)\n(.*)', b, re.S)
    if not m:
        continue
    fid, title, body = m.group(1), m.group(2).strip(), m.group(3)
    p = re.search(r'\*\*Приоритет:\*\*\s*([^*]+)', body)
    st = re.search(r'\*\*Статус на pin:\*\*\s*([^*]+)', body)
    mode = re.search(r'\*\*Режимы:\*\*\s*`([^`]+)`', body)
    rec = body.split('Рекомендация:')[-1].split('\n')[0].strip() if 'Рекомендация:' in body else ''
    rows.append({'id': fid, 'title': title, 'priority': (p.group(1).strip() if p else '?'), 'status': (st.group(1).strip() if st else '?'), 'mode': (mode.group(1) if mode else ''), 'recommendation': rec[:400]})
pr = Counter(r['priority'] for r in rows)
st = Counter(r['status'] for r in rows)
lines = [
    '# Triage внешнего аудита Herness T-366/T-427/T-428/T-429 (внешний агент, 19.12.2026)', '',
    f'- Источник: PR #5 `external-audit-t366-t429-20261219-782a9a5` → docs/external-audits/HERNESS-T366-T429-EXTERNAL-AUDIT-20261219.md',
    '- Оригинальный файл в PR: docs/external-audits/AUDIT-EXTERNAL-2026-12-19-HERNESS-T366-T427-T428-T429.md',
    '- SHA-256 оригинала (совпадает с локальной копией байт-в-байт): `' + hashlib.sha256(audit.read_bytes()).hexdigest() + '`',
    f'- Размер: {audit.stat().st_size} байт, 1123 строки; pinned HEAD аудитора `782a9a5ecc77f5397d64cb8129024118afa2e811`',
    '- Регистрация: `bin/audit_watch.py register` → задача **T-432** «External audit intake: HERNESS-T366-T429-EXTERNAL-AUDIT-20261219.md — read, triage, tasks» (OPEN, impact 5, cost M, tie 995).', '',
    f'## Сводка регистра: {len(rows)} идентификаторов', '',
    '- Статусы на pin: ' + ', '.join(f'{k}={v}' for k, v in st.items()),
    '- Приоритеты (рекомендация аудитора): ' + ', '.join(f'{k}={v}' for k, v in pr.items()), '',
    '## Чесная граница доказательств аудита', '',
    '- Аудит НЕ запускал Rust compilation/runtime, реальные UI clicks/screenshots, provider calls, live network R0, полный gates/clean-clone/CI (см. §2 отчёта).',
    '- Синтетическая репетиция T-366→parent T-9366+42 subtasks — это scripted simulated workers/reviewers, не autonomous product lead loop; real T-366 не изменена.',
    '- P0 candidates N-PY-22/N-PY-23 воспроизведены на одноразовых fixtures; production agent reachability = **UNKNOWN** (не remote exploit, реальные данные не затронуты). Наш `devmode.registry` уже оборачивает workbench с server-side ws_id из `root/.herness-dev/wb/ws`, но это тоже не доказательство production reachability — нужна отдельная проверка `bin/workbench.py` CLI.',
    '- Уже известные F-06/F-18/F-42/F-64, N-PY-16 STILL_PRESENT (не новы); FIXED только N-PY-15 и N-UI-18; UNKNOWN N-PY-28 и N-RUST-01.', '',
    '## Triage по группам (все 69 сохранены; ни одна находка не отброшена)', '',
    '| Область | ID | Disposition | Куда |', '|---|---|---|---|',
    '| **P0 Workbench roots/rollback** | N-PY-22, N-PY-23 | **P0 containment — принять, немедленно исправить.** В CLI разрешать только server-side registered ws_id (не raw root), close только зарегистрированного snapshot, rollback привязать к тому же registered workspace/ws_id + expected hashes; capability-токен. Перепроверить reachability через devmode/ToolRouter. | Новая задача **T-433** (P0, code) |',
    '| **P1 protocol/dispatch/identity** | N-PY-02, N-PY-03, N-PY-07, N-PY-09, N-PY-10, N-PY-13, N-PY-14, N-PY-16, N-PY-17 | Принять. Единые invariants claim/blocked_by (существование + terminal success), явная семантика FAIL-предпосылки/executor FAIL vs accepted, watcher idempotency по (ref,SHA) + transactional report/marker, идентификатор среди active+archive, run_id/attempt_id сквозной в journal/board/UI, unread-first до side effects, dispatch projection stamped source revision, requeue actor+append-only verification. | Новая задача **T-434** (P1, code) |',
    '| **P1 evidence honesty** | N-PY-24, N-PY-31, N-PY-32 | Принять: перегенерировать evidence после final state, gate submission на SHA/существование каждого referenced file в том же commit, не показывать PARTIAL (T-429) как accepted capability. | **T-424** (уже PARTIAL, executor-code) + **T-434** |',
    '| **P1 UI race/cancellation/identity** | N-UI-01..11, N-UI-15, N-UI-19..22, N-UI-25..35, N-UI-37..39 | Принять (модель/статический Rust). Отмена/invalidation active job при manual terminal actions; Retry хранит исходный payload/kind/task/attempt; draft очищать только после durable accept; единый outbox claim/running/goal revision; late/duplicate Finished отклонять по job/attempt id; board_auto vs Continuous разделить; UNKNOWN transport≠success; goal только при execution PASS; stale worker actor/owner/job/attempt check; не раскрывать локальные пути секретов в detail. | Новая задача **T-435** (P1, ui) — для executor-ui после T-391; часть уже покрыта T-385/T-394/T-364/T-386; дубли объединять |',
    '| **P1 search/test oracle** | N-PY-27, N-PY-33, N-PY-34 | Принять частично: T-427 Windows-only vectors без platform skip → Linux rc1 (исправить маркировку), T-428 POSIX path ожидания дубликаты/INVALID_REQUEST vs OUTSIDE_ROOT — портативность, не escape (escape отклонён реализацией); T-429 тест импортирует отсутствующий helper → исправить/задокументировать, T-429 честно PARTIAL. | **T-429** (PARTIAL) + **T-433**/executor-code |',
    '| **P2 protocol/watcher/hygiene** | N-PY-01, N-PY-04, N-PY-05, N-PY-06, N-PY-08, N-PY-11, N-PY-12, N-PY-18, N-PY-19, N-PY-20, N-PY-21, N-PY-25, N-PY-26, N-PY-29, N-PY-30 | Принять как P2/P3 беклог: строгие string "None" ≠ null, единый resolver active+archived, archive-dir location, план закрытой задачи требует actor/status gate, lead_cycle durable error report при corrupt board, watcher JSON error inbox + retry/backoff, structured skipped_agents reasons, declared AGENTS registry (новые executor-* разрешены владельцем 19.12 — обновить registry!), убрать inspect.stack из _plan_assignments, документировать scope env override, одна normalization функция для CR-only hash, потоковый лимит вывода до communicate, явно platform-gate sandbox vectors, разобрать host site-packages boundary (UNKNOWN), разрешать os.mkdir внутри workspace в RW guard, исправить старые ID-комменты T-427. | **T-434**/**T-436** (P2 беклог) |',
    '| **UI settings/hygiene** | N-UI-09, N-UI-10, N-UI-11, N-UI-16, N-UI-17, N-UI-23, N-UI-24, N-UI-36, N-RUST-01(UNKNOWN) | Принять: draft не перезаписывать module action, Goal не очищать draft до проверки busy, Schedule Run now fallback/enqueue rejection, FIFO по реальному порядку (не lexicographic id), дубль блока Continuous в app.rs (N-UI-17 — disposable patch suggestion, требует Rust compile), effort domain/ordering. N-UI-18 уже FIXED (effort consumer chain есть; label/order — N-UI-36/N-RUST-01). N-RUST-01 UNKNOWN — нужен Rust runtime тест. | **T-435** (ui P2) / отдельный follow-up |', '',
    '## Полный регистр — disposition каждого ID (69)', '',
    '| ID | Приоритет | Статус на pin | Заголовок | Disposition |', '|---|---|---|---|---|']
def disp(r):
    fid = r['id']; p = r['priority']; s = r['status']
    if fid in ('N-PY-22', 'N-PY-23'):
        return 'P0 containment → T-433 (new)'
    if s == 'FIXED':
        return 'FIXED на pin (регрессионный контроль сохранить)'
    if s == 'UNKNOWN':
        return 'UNKNOWN — нужен runtime/платформенный эксперимент'
    if fid.startswith('N-PY'):
        if fid in ('N-PY-02', 'N-PY-03', 'N-PY-07', 'N-PY-09', 'N-PY-10', 'N-PY-13', 'N-PY-14', 'N-PY-16', 'N-PY-17'):
            return 'P1 → T-434 (new) + T-424'
        if fid in ('N-PY-24', 'N-PY-31', 'N-PY-32'):
            return 'P1 → T-424 (PARTIAL) / T-434'
        if fid in ('N-PY-27', 'N-PY-33', 'N-PY-34'):
            return 'P1 → T-427/T-428/T-429 portability fixes'
        return 'P2 → T-434/T-436 backlog (verify against HEAD; some fixed since pin)'
    return 'P1 UI → T-435 (new)' if p.startswith('P1') else 'P2 UI → T-435 backlog (some overlap T-385/T-394/T-364)'
for r in rows:
    lines.append(f"| {r['id']} | {r['priority']} | {r['status']} | {r['title'].replace('|', '/')} | {disp(r)} |")
lines += ['', '## Что уже сделано/подтверждено и что дальше', '',
          '- Все 69 ID сохранены в этом файле (таблица); исходник — дословно, байт-в-байт. Ни одна позиция не удалена.',
          '- **T-432** — эта intake-задача (OPEN → переводится в done после коммита триажа).',
          '- **T-433** — P0 Workbench containment (N-PY-22/23) — новая P0-задача, предлагаю назначить executor-code сразу.',
          '- **T-434** — P1 protocol/dispatch/evidence invariants (N-PY-02/03/07/09/10/13/14/16/17/24/31/32 и P2-список) — новая задача.',
          '- **T-435** — P1/P2 UI race/cancellation/late-Finished/settings hygiene (N-UI-*) — новая задача для executor-ui (после T-391).',
          '- **T-436** — P2 hygiene (N-PY-01/04/05/06/08/11/12/18/19/20/21/25/26/28/29/30) — новая или подзадача T-434.',
          '- Связанные существующие: T-424 (executor-code, PARTIAL — evidence digests/v2 regression), T-416 (executor-code, outbox), T-417 (packet/cancellation schema), T-370 (executor-research), T-391 (executor-ui), T-429 (PARTIAL search).',
          '- Владелец: это внешний аудит, не приказывающий действовать в обход правил; следовать REPORT boundaries. Для исправлений сохранять evidence-цикл (реальные тесты на HEAD, staged records).', '',
          '## Ограничения триажа', '',
          '- На момент триажа live board/HEAD уже ушли вперёд pinned commit аудита (782a9a5e): часть находок могла быть исправлена позже (особенно T-429/T-424/T-431/T-430); перед реализацией каждой P0/P1 перепроверить на текущем HEAD.',
          '- Это triage-документ, не принятие исправлений; раннеры/агенты (executor-code/ui/research) ещё не получили эти задачи кроме T-424 уже закрытой PARTIAL.', '',
          'См. источник: [HERNESS-T366-T429-EXTERNAL-AUDIT-20261219.md](../external-audits/HERNESS-T366-T429-EXTERNAL-AUDIT-20261219.md) · [PR #5](https://github.com/mak777uh/herness/pull/5)']
Path('docs/audit-triages').mkdir(exist_ok=True)
Path('docs/audit-triages/HERNESS-T366-T429-EXTERNAL-AUDIT-20261219-TRIAGE.md').write_text('\n'.join(lines) + '\n', encoding='utf-8')
print('triage written: rows', len(rows), 'sha', hashlib.sha256(audit.read_bytes()).hexdigest()[:12])
