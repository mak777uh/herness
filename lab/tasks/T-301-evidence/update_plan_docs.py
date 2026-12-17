"""T-301 PLAN-AUDIT docs-only reconciliation: D-103..D-106 -> GOAL/ROADMAP/STATE/STATUS/queue/FEATURES/PROBLEMS/QUESTIONS/AUDIT-LOG."""
from __future__ import annotations
import json, re
from datetime import datetime
from pathlib import Path

LAB = Path(r"C:\111\herness-lab")
ROOT = Path(r"C:\111\herness")
EV = Path(r"C:\111\herness\lab\tasks\T-301-evidence")
stamp = "17.12.2026 ~21:55 МСК"
now = "2026-12-17T21:55:00+03:00"

# --- GOAL ---
p = LAB / "GOAL.md"
s = p.read_text(encoding="utf-8")
block = """
## Owner redirect 17.12.2026 — D-103…D-107, T-301 PLAN-AUDIT (актуально; старые цели сохранены)

**D-103:** аудиты — приоритет; цели разработки не жёсткие; ничего не отбрасывать; все находки/идеи/сомнения — в план.
**D-104/D-105/D-106:** направление **CELL-TOOLS-R1** — web search + coding из первых принципов, ограниченные capability-инструменты (Rust TCB, Python host glue, QEMU), Operation IR, NIG, Code Execution Jobs, Wasm/WASI/WIT; только research/аудит, **не реализация**. Addenda сохранены: `reports/CELL-TOOLS-R1-PROPOSAL.md`, `...-INGEST-PROPOSAL.md`, `...-TOOLING-FIRST-PRINCIPLES.md`.
**D-107 (17.12 21:47):** три аудита; идеи CELL-TOOLS-R1 в целом нравятся; ничего не отбрасывать без записанного обоснования; всё дельное/на проверку — в план. **T-301 = Audit 1** (план/требования/трассировка + spec; code/security claims здесь — interim evidence), **T-302 = Audit 2** (полные факты кода/безопасности), **T-303 = Audit 3** (архитектура/эксперименты/порядок), **T-304** — интеграция в план. Audit 2/3 не расширять внутри T-301; no write/shell/network.
- **Порядок lead (предв.):** S1 envelope+grep без новых полномочий → S2 apply+verify scratch (edit) → сеть позже (S3 pinned corpus → S4 snapshots+host fetch/broker); `net.send` last after crypto. Никакой реализации до отдельного owner/lead решения; write/shell/network сейчас **off**; S13/owner-gated не ослаблять; без новых агентов/ячеек/active/GUI/LLM.
- **Аудит T-301 (read-only):** подтверждены 3/8 active registry (read/list/search), 4 карточки head/list/read/search, head 2 enforced_runtime/4 declarative, list 1/5, no setrlimit, K9 taint only secret:*/network (NC-019), `/v1/net` NC-017/018 open, E-0175 active legacy. **Открытые находки:** T301-F1 webfetch SSRF/DNS rebinding (host CLI, не room); T301-F2 browser_search copies Chrome cookies/Login Data + CDP 9222 (privileged host only); K-03 SSRF-HARDEN-R1 open; HSJ3 has no generic pre/post state hashes yet; matrix covers only head/list; `cell_forge` slice2 read-only worker wording; D-103/D-104 legacy queue id collision; E-013 only local search. Все записаны в `PROBLEMS.md`/`AUDIT-LOG.md`; research spec `lab/reports/CELL-TOOLS-R1-RESEARCH-SPEC.md`.
- **План:** F-036 / E-051-cell-tools-r1 planned, queue task-98…104 pending/in_progress; старые 97 пунктов сохранены. M1 provider-bound NOT PASS, T-286 не развёрнут, E-0212 stopped, EXTERNAL-USE-1 v2 future-only не запускался, BUG-007/009 open — без изменений.
"""
if "## Owner redirect 17.12.2026 — D-103…D-107" not in s:
    first, sep, rest = s.partition("\n")
    s = first + "\n" + block + "\n" + rest
    p.write_text(s, encoding="utf-8")

# --- ROADMAP ---
p = LAB / "ROADMAP.md"
s = p.read_text(encoding="utf-8")
s = s.replace("(обновлено 17.12.2026 после T-297)", "(обновлено 17.12.2026 после T-301)")
section = """
## Owner redirect 17.12.2026 — D-103/D-104/D-105/D-106/D-107 (T-301): audits first, CELL-TOOLS-R1

**D-103:** audits first; goals may change; nothing discarded. **D-104/D-105/D-106:** CELL-TOOLS-R1 research (web search + coding from first principles; capability model; NIG; Code Execution Jobs; Operation IR; Wasm/WASI/WIT; Rust core + Python adapters + QEMU; A1–A7; taint; norm-stack). This is **research/audit only**; no implementation/activation authorized.
**D-107:** три аудита — T-301 Audit 1 (план/трассировка/spec; этот срез), T-302 Audit 2 (полные code/security claims), T-303 Audit 3 (архитектура/эксперименты/порядок), T-304 интеграция; идеи сохранять, отбрасывать только с обоснованием; T-301 не расширяет Audit 2/3.
- **Order (lead preliminary):** S1 envelope+grep (no new powers) → S2 apply+verify scratch (edit) → S3 pinned corpus → S4 snapshots+host fetch/broker (network later) → S5 composition+injection recall+A/B; `net.send` last after crypto. D-105 order (edit→net.sync→exec cargo-test→net.send) is preserved; S1/S2 first per D-106/lead, no implementation until separate approval.
- **Audit findings (all retained in PROBLEMS/AUDIT-LOG):** webfetch host CLI lacks IP/DNS/redirect guard; K-03 SSRF-HARDEN open; browser_search copies Chrome cookies/Login Data + CDP (host-only privileged); active registry 3/8 read/list/search, 4 cards; head 2 enforced_runtime/4 declarative, list 1/5, no setrlimit; HSJ3 no generic pre/post state hashes; K9 taint only secret:*/network; /v1/net NC-017/018 open; cell_forge slice2 read-only worker (not arbitrary code).
- **Queue:** new task-98…104 (CELL-TOOLS-R1 spec, S1–S5, SSRF/browser security prereq) added; old 97 items kept. **Research spec:** `lab/reports/CELL-TOOLS-R1-RESEARCH-SPEC.md`; **audit:** `lab/reports/PLAN-AUDIT-20261217-T301.md`. No write/shell/network, new agents/cells, active/GUI/raw/bank/sealed changes.
"""
if "## Owner redirect 17.12.2026 — D-103/D-104/D-105/D-106" not in s:
    marker = "## Reconciliation 17.12.2026 (T-297)"
    if marker in s:
        s = s.replace(marker, section + "\n" + marker, 1)
    else:
        header, sep, rest = s.partition("\n")
        s = header + "\n" + section + "\n" + rest
    p.write_text(s, encoding="utf-8")

# --- STATE / STATUS ---
state_block = f"""
## T-301 — PLAN-AUDIT D-103…D-106 / CELL-TOOLS-R1 ({stamp})

- **Docs-only audit/spec; no implementation, no write/shell/network, no new agents/cells, no active/GUI/LLM/raw/bank/sealed changes.** HEAD before T-301 `b7cb9fe9` (T-299); T-301 commit/CI follows evidence.
- **D-107 split:** T-301 = Audit 1 (plan/requirements/trace/spec; code/security claims below are interim evidence for T-302), T-302 = Audit 2 (full code/security), T-303 = Audit 3 (architecture/experiments/order), T-304 = plan integration. Audit 2/3 не расширяются здесь.
- **D-103/D-104/D-105/D-106** recorded in `OWNER-DIRECTIVES.md`; proposals preserved (`reports/CELL-TOOLS-R1-PROPOSAL.md`, `-INGEST-PROPOSAL.md`, `-TOOLING-FIRST-PRINCIPLES.md`). `F-036`/`E-051-cell-tools-r1` planned; queue task-98…104 added; all old 97 items preserved (D-103 no discard).
- **Code claims (read-only verified):** active registry 3/8 = read/list/search; head candidate; write/seal/netprobe quarantined; `net` separate /v1/net path absent from default grant (`BASE_TOOLS` read/list/search); 4 cards head/list/read/search; head matrix 2 enforced_runtime/4 declarative; list 1/5; no `setrlimit` in core-rs; E-0175/C-0475/C-0476 confirm; K9 taint only secret:*/network (NC-019); HSJ3 CRC chain exists but **no generic pre/post state hashes**; K-03 SSRF-HARDEN-R1 open; `/v1/net` NC-017/018 open.
- **Security findings:** T301-F1 `webfetch` host CLI no IP/allowlist/DNS-rebind/redirect guard, not room tool; T301-F2 `browser_search` copies Chrome Cookies/Login Data to C:\\111\\chrome-cdp + CDP 9222, host-only privileged; K-03 unresolved; `net.py` has start/redirect net_policy but no socket pin. Do not expose as capability; do not run browser/cookies/LLM.
- **Proposal claims:** `cell_forge` slice2 runs approved read-only worker in temp (Python guard, not OS isolation); `edit`/`apply`/`verify`/`net.sync`/`exec`/Operation IR/Wasm/SearXNG are **proposals**, not current tools; E-013 only rejects opencode-search for local search (146.2 vs 38.8 µs).
- **Next:** owner decision on S1 envelope+grep then S2 apply+verify scratch; network S3/S4 later; S5 composition/injection recall+A/B; SSRF/browser security prereg required for S4. See `PLAN-AUDIT-20261217-T301.md`, `CELL-TOOLS-R1-RESEARCH-SPEC.md`, PROBLEMS HP-21…HP-29, QUESTIONS Q-4…Q-9.
"""
p = LAB / "STATE.md"
s = p.read_text(encoding="utf-8")
if "## T-301 — PLAN-AUDIT" not in s:
    first, sep, rest = s.partition("\n")
    p.write_text(first + "\n" + state_block + "\n" + rest, encoding="utf-8")

p = LAB / "STATUS.md"
s = p.read_text(encoding="utf-8")
status_add = f"""
## T-301 audit-first / CELL-TOOLS-R1 ({stamp})

- D-103/D-104/D-105/D-106 preserved and traced; **D-107:** T-301 Audit 1, T-302 Audit 2 (code/security), T-303 Audit 3 (architecture/experiments), T-304 integration; **research only, no implementation**. F-036/E-051 planned; queue task-98…104 added; old queue retained.
- Verified read-only: active 3/8 read/list/search; 4 cards; head/list matrix 2/4 and 1/5; no setrlimit; K9 taint only secret:*/network; /v1/net NC-017/018 open; HSJ3 no pre/post hashes. Findings: webfetch SSRF (host CLI), browser_search cookies/CDP (host-only), K-03 open, cell_forge slice2 worker, D-103/D-104 legacy queue collision.
- Next: owner decides S1 envelope+grep → S2 apply+verify scratch; network later; no write/shell/network/new agents/cells/active changes. Spec/audit: `lab/reports/CELL-TOOLS-R1-RESEARCH-SPEC.md`, `PLAN-AUDIT-20261217-T301.md`; problems HP-21…29, questions Q-4…9.
"""
if "## T-301 audit-first" not in s:
    first, sep, rest = s.partition("\n")
    p.write_text(first + "\n" + status_add + "\n" + rest, encoding="utf-8")

# --- FEATURES.md add E-051 row + feature-map F-036 ---
p = LAB / "FEATURES.md"
s = p.read_text(encoding="utf-8")
if "| E-051-cell-tools-r1 |" not in s:
    row = "| E-051-cell-tools-r1 | CELL-TOOLS-R1: capability-инструменты ячейки (Capability Model, NIG, Code Execution Jobs, Operation IR, Wasm/WASI/WIT, Rust core + Python glue) | A текущие read/list/search; B hardening host tools; C typed capability/Operation IR + NIG/jobs | Q=(S,T,C,M,R,E): успех, время/раунды, calls/tokens, память, надёжность, полнота evidence; negative controls | planned | herness-dev + lead | — | research spec готов (T-301), реализации нет; D-104/105/106; S1→S2, сеть позже; lab/reports/CELL-TOOLS-R1-RESEARCH-SPEC.md |\n"
    if "## Литература" in s:
        s = s.replace("\n## Литература", "\n" + row + "\n## Литература", 1)
    else:
        s = s.rstrip() + "\n" + row
    p.write_text(s, encoding="utf-8")

p = LAB / "feature-map.json"
fm = json.loads(p.read_text(encoding="utf-8"))
if not any(f.get("id") == "F-036" for f in fm.get("features", [])):
    fm.setdefault("features", []).append({
        "id": "F-036",
        "name": "CELL-TOOLS-R1: ограниченные capability-инструменты ячейки — Capability Model, Network Intelligence Gateway, Code Execution Jobs, Operation IR, Wasm/WASI/WIT, Rust core + Python adapters + QEMU",
        "need": "GROW",
        "candidates": [
            "A текущие read/list/search (baseline)",
            "B поэтапное hardening существующих host tools (webfetch/net/browser_search)",
            "C typed capability / Operation IR + NIG + Code Execution Jobs (research)",
            "D Wasmtime/WASI/WIT components + QEMU native",
            "E Rust-only toolchain",
        ],
        "literature": [],
        "experiment": "E-051-cell-tools-r1",
        "status": "planned",
        "decision": "D-104/105/106 research only (T-301): F-036/E-051 planned; no implementation/write/shell/network; S1→S2, сеть позже; audit findings T301-F1…F9 in PROBLEMS/AUDIT-LOG; spec lab/reports/CELL-TOOLS-R1-RESEARCH-SPEC.md",
        "owner": "herness-dev + lead",
    })
    fm["updated"] = "2026-12-17"
    p.write_text(json.dumps(fm, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

# --- queue.json new items ---
p = LAB / "queue.json"
q = json.loads(p.read_text(encoding="utf-8"))
existing = {i.get("id") for i in q.get("items", [])}
new_items = [
 {"id":"task-98","title":"CELL-TOOLS-R1 research program: capability model + Network Intelligence Gateway + Code Execution Jobs + Operation IR/Wasm research spec (D-104/105/106)","impact":5,"cost":"L","status":"in_progress","owner":"herness-dev + lead","why":"D-103 audit-first/no discard; D-104/105/106 CELL-TOOLS-R1 proposal; T-301 audit+spec done, implementation/benchmarks not started; no implementation before separate owner/lead decision; S1→S2, network later; spec lab/reports/CELL-TOOLS-R1-RESEARCH-SPEC.md","tie":0},
 {"id":"task-99","title":"CELL-TOOLS-R1 S1: envelope + grep upgrade (handles, capped output, closed taxonomy; no new powers)","impact":5,"cost":"M","status":"pending","owner":"herness-dev","why":"D-106 S1; lead preliminary order S1 first; no write/shell/network/new agents/cells; needs separate prereg/approval; measure cost per accepted + rounds/task","tie":0},
 {"id":"task-100","title":"CELL-TOOLS-R1 S2: apply/edit + verify in scratch (exactly-one anchor, base_hash, journal replay, typed refusals)","impact":5,"cost":"M","status":"pending","owner":"herness-dev","why":"D-105/D-106 S2; edit first after S1; scratch only, write/room input not enabled; card+matrix+prereg required; no shell/network","tie":0},
 {"id":"task-101","title":"CELL-TOOLS-R1 S3: pinned universe / deterministic corpus search (Contour 0)","impact":5,"cost":"M","status":"pending","owner":"herness-dev + lead","why":"D-106 S3; pinned deps/docs/ZIM corpus at image build; no network; E-013 is local-search-only baseline","tie":0},
 {"id":"task-102","title":"CELL-TOOLS-R1 S4: snapshot replay + host fetch/broker (allowlist, taint net:*, SSRF K-03 controls; net.send deferred)","impact":5,"cost":"L","status":"pending","owner":"herness-dev + lead","why":"D-105/D-106 S4; network later; requires T301-F1/F2/K-03/NC-017/018 controls; no browser/cookies as room capability; net.send after crypto only","tie":0},
 {"id":"task-103","title":"CELL-TOOLS-R1 S5: composition/norm-stack checker + injection recall + A/B at equal token budget","impact":5,"cost":"L","status":"pending","owner":"herness-dev + lead","why":"D-106 S5 main research experiment; no claim before prereg/controls; risk of overclaim","tie":0},
 {"id":"task-104","title":"Security prerequisite: SSRF/DNS-rebinding hardening (K-03) + browser_search Chrome-cookie/CDP boundary audit prereg","impact":5,"cost":"M","status":"pending","owner":"herness-dev","why":"T-301 findings T301-F1/F2; webfetch host CLI has no IP/DNS/redirect guard; net.py no socket pin; K-03 SSRF-HARDEN-R1 open; browser_search copies cookies/Login Data + CDP 9222; must remain privileged host-only; no live cookie/browser calls","tie":0},
]
for it in new_items:
    if it["id"] not in existing:
        q["items"].append(it)
q["updated"] = now
p.write_text(json.dumps(q, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

# --- PROBLEMS ---
p = LAB / "PROBLEMS.md"
s = p.read_text(encoding="utf-8")
existing_nums = [int(x) for x in re.findall(r"^\| HP-(\d+) \|", s, re.M)]
n = max(existing_nums + [20]) + 1
problems = [
 ("webfetch SSRF/DNS-rebind/redirect gap (T301-F1)","core/webfetch.py: host CLI; no net_policy/IP/DNS pin/redirect check; not room tool. Do not expose; fix before S4/NIG"),
 ("K-03 SSRF-HARDEN-R1 open (T301-F2)","SSRF-R1 closed with residual N6; net_policy start/redirect check exists; no socket pin; webfetch no check; docs/AUDIT-PLAN N6 open"),
 ("browser_search Chrome profile/cookies boundary (T301-F2)","core/browser_search.py copies Cookies/Login Data/Web Data/Local State to C:\\111\\chrome-cdp + launches CDP 9222; host-only privileged; not room capability; keep out of S1–S5"),
 ("D-103/D-104 legacy queue id collision (T301-F3)","queue task-90…93 cite old D-103/D-104 (16.12); new D-103/D-104 (17.12) added; old rows preserved, use date-qualified refs; provenance debt logged"),
 ("HSJ3 lacks generic per-call pre/post state hashes (T301-F4)","HSJ3 CRC chain exists; no pre_hash/post_hash fields found; D-106 A3 is proposed, must be added by slice/prereg; not current fact"),
 ("enforcement matrix covers only head/list; no OS setrlimit (T301-F5)","head 2 enforced_runtime/4 declarative; list 1/5; read/search active legacy outside matrix; no setrlimit/RLIMIT in core-rs; no silent enforcement claim"),
 ("cell_forge slice2 read-only worker wording (T301-F6)","core/cell_forge.py run_cell executes approved read-only worker in temp; Python audit hook only, not OS isolation; no arbitrary code; proposal wording corrected"),
 ("network not globally disabled: dormant /v1/net special path (T301-F7)","registry active 3/8 read/list/search; net special-cased in registry_allows_state and /v1/net exists; BASE_TOOLS read/list/search; capability model must model net separately"),
 ("E-013 local-search only, no web retrieval benchmark (T301-F8)","E-013 decided own linear local search (146.2 vs 38.8 µs); no conclusion about web/NIG; benchmark A/B/C needed; no claim"),
 ("CELL-TOOLS-R1 scope/claims pending (T301-F9)","proposal/addenda claims independently audited; edit/apply/verify/net.sync/exec/IR/Wasm/SearXNG not implemented; no write/shell/network/new agents/cells/active changes; S1→S2, network later"),
]
for i,(name,status) in enumerate(problems):
    if f"| HP-{n+i} |" not in s:
        s = s.rstrip() + f"\n| HP-{n+i} | {name} | T-301 read-only audit; see PLAN-AUDIT-20261217-T301.md / lab/reports | **open — recorded, not fixed**; {status} |\n"
p.write_text(s, encoding="utf-8")

# --- QUESTIONS ---
p = LAB / "QUESTIONS.md"
s = p.read_text(encoding="utf-8")
qn = max([int(x) for x in re.findall(r"^\| Q-(\d+) \|", s, re.M)] + [3]) + 1
questions = [
 ("Разрешить реализацию S1 envelope+grep, затем S2 apply+verify в scratch?","owner-gated: новые инструменты/запись в scratch меняют поверхность; T-301 — только аудит/спека; write/shell/network остаются off"),
 ("Разрешить host egress broker / self-hosted SearXNG (S4)?","сетевой выход, ключи/характер хоста, GDPR/секреты; S13/owner-gated; без отдельного решения нельзя"),
 ("Какую taint-политику/declassification принять для net:*?","K9 сейчас только secret:*/network; нужна явная модель и контроли, не автоматическое доверие"),
 ("Разрешить отдельную disposable browser cell / доступ к Chrome profile cookies?","browser_search копирует Cookies/Login Data + CDP; сейчас host-only privileged; нельзя без owner решения"),
 ("Отдельный prereg на OS enforcement (setrlimit/rlimits) и исправление матрицы?","E-0095: setrlimit отсутствует, wall/cpu/memory/max_open_fds declarative; нельзя молча добавлять/заявлять enforcement"),
 ("Нужен ли независимый ревьюер/A-B бюджет для CELL-TOOLS-R1?","single-reviewer caveat; Q requires success/time/cost/memory/reliability/evidence; no optimum claim before measurement"),
]
for i,(qq,why) in enumerate(questions):
    if f"| Q-{qn+i} |" not in s:
        s = s.rstrip() + f"\n| Q-{qn+i} | {stamp} | {qq} | {why} | — |\n"
p.write_text(s, encoding="utf-8")

# --- AUDIT-LOG ---
p = LAB / "AUDIT-LOG.md"
s = p.read_text(encoding="utf-8")
if "PLAN-AUDIT-20261217-T301.md" not in s:
    s = s.rstrip() + f"\n| {stamp} | PLAN-AUDIT A–H + independent code/security audit | D-103/D-104/D-105/D-106, CELL-TOOLS-R1 proposal + 2 addenda, webfetch/browser_search/tools/policy/registry/cell_forge/cell_sandbox/loopmod, E-013, K-03, E-0175, cards, enforcement matrix, HSJ3, K9, /v1/net | **PASS (audit/spec only):** D-103/D-104/D-105/D-106 traced; F-036/E-051 + queue task-98…104 added; old plan retained; findings T301-F1…F9 recorded (webfetch SSRF, K-03 open, browser cookies/CDP, D-id collision, HSJ3 pre/post absent, matrix head/list only, cell_forge wording, net special path); no implementation/no write/shell/network/no new agents/cells/no active changes; spec `CELL-TOOLS-R1-RESEARCH-SPEC.md`; owner decisions S1→S2, network later | `PLAN-AUDIT-20261217-T301.md`; `STATE.md`/`STATUS.md`; T-301 evidence |\n"
p.write_text(s, encoding="utf-8")

# record hashes
hashes={}
for fn in ("GOAL.md","ROADMAP.md","STATE.md","STATUS.md","queue.json","feature-map.json","FEATURES.md","PROBLEMS.md","QUESTIONS.md","AUDIT-LOG.md"):
    hashes[fn]=(LAB/fn).stat().st_size
(EV/"plan-docs-sync.json").write_text(json.dumps({"schema":"herness.t301.plan-docs-sync.v1","when":stamp,"files":hashes,"hp_start":n,"q_start":qn},ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
print("updated lab docs;", hashes, "HP start", n, "Q start", qn)
