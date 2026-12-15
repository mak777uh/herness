"""Производный `active`: события, а не JSON-поле, дают допуск.

Проверки (D-42):
- текущая цепочка: read/list/search active (owner-admitted read-only), write/seal/netprobe
  quarantined, head candidate;
- удаление quarantine-события меняет состояние (событие — источник, а не комментарий);
- подложенный `"status": "active"` в registry.jsonl не делает инструмент активным;
- событие admitted без owner-подписи/evidence даёт admitted_inactive, а не active;
- разрыв prev/seq ломается;
- preflight не находит search по умолчанию и не запускает его;
- registry.state.json свежий относительно событий.

    python tests/test_registry_state.py
"""

from __future__ import annotations

import copy
import hashlib
import json
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from bin import build_registry, preflight, registry_state as rs  # noqa: E402
from bin import repo_digest  # noqa: E402

RESULTS: list[tuple[bool, str]] = []


def check(flag: bool, message: str) -> None:
    RESULTS.append((flag, message))


def current() -> tuple[list[dict], list[tuple[bytes, dict]], str, str, dict]:
    rows = rs.read_snapshot()
    events = rs.read_events()
    snapshot_digest = rs.digest_file(rs.SNAPSHOT)
    policy_digest = rs.digest_file(rs.POLICY)
    state = rs.derive(rows, events, snapshot_digest, policy_digest)
    return rows, events, snapshot_digest, policy_digest, state


def rechain(events: list[tuple[bytes, dict]]) -> list[tuple[bytes, dict]]:
    """Собрать валидную цепочку из выбранных событий: seq и prev пересчитаны."""
    out: list[tuple[bytes, dict]] = []
    prev = rs.genesis_prev()
    for index, (_, event) in enumerate(events):
        event = copy.deepcopy(event)
        event["seq"] = index
        event["prev"] = prev
        line = rs.canonical(event)
        out.append((line, event))
        prev = rs.line_hash(line)
    return out


def appended(events: list[tuple[bytes, dict]], tool: str, body: dict) -> list[tuple[bytes, dict]]:
    last_line = events[-1][0]
    event = {
        "schema": rs.EVENT_SCHEMA,
        "seq": len(events),
        "prev": rs.line_hash(last_line),
        "type": "admitted",
        "tool_id": tool,
        "at": "2026-11-17T00:00:09Z",
        "body": body,
    }
    line = rs.canonical(event)
    return events + [(line, json.loads(line.decode("utf-8")))]


def described(events: list[tuple[bytes, dict]], description: dict) -> list[tuple[bytes, dict]]:
    last_line = events[-1][0]
    event = {
        "schema": rs.EVENT_SCHEMA,
        "seq": len(events),
        "prev": rs.line_hash(last_line),
        "type": "quarantined",
        "tool_id": "list",
        "at": description["at"],
        "body": {"reason": "synthetic description control", "description": description},
    }
    line = rs.canonical(event)
    return events + [(line, json.loads(line.decode("utf-8")))]


def main() -> int:
    rows, events, snapshot_digest, policy_digest, state = current()

    for tool in ("write", "seal", "netprobe"):
        actual = state["tools"].get(tool, {}).get("state")
        check(actual == "quarantined", f"{tool}: {actual}, ждали quarantined")
    for tool in ("read", "list", "search"):
        actual = state["tools"].get(tool, {}).get("state")
        check(actual == "active", f"{tool}: {actual}, ждали active (owner-admitted read-only)")
    check(state["tools"].get("head", {}).get("state") == "candidate",
          "head остаётся candidate, а не active")
    check(state["active"] == ["list", "read", "search"],
          f"active = owner-admitted read-only: {state['active']}")

    # Удаление quarantine-события меняет состояние: источник — событие, не снимок.
    without_write = rechain([item for item in events if not (
        item[1].get("tool_id") == "write" and item[1].get("type") == "quarantined")])
    changed = rs.derive(rows, without_write, snapshot_digest, policy_digest)
    check(changed["tools"]["write"]["state"] == "unreviewed",
          "без quarantine-события write снова unreviewed (state меняется)")

    # JSON-поле status не читается: подложенный active не даёт полномочия.
    injected_rows = copy.deepcopy(rows)
    for row in injected_rows:
        if row["id"] == "write":
            row["status"] = "active"
    injected = rs.derive(injected_rows, events, snapshot_digest, policy_digest)
    check(injected["tools"]["write"]["state"] == "quarantined",
          "подложенный status=active не делает write активным")
    check(injected["active"] == ["list", "read", "search"],
          "подложенный status=active не попадает в active")
    check(any("status" in item for item in build_registry.problems(injected_rows)),
          "build_registry отвергает хранение status в снимке")

    # admitted без owner-подписи/evidence — admitted_inactive, не active.
    unsigned = appended(events, "head", {"reason": "синтетическое событие без подписи"})
    unsigned_state = rs.derive(rows, unsigned, snapshot_digest, policy_digest)
    check(unsigned_state["tools"]["head"]["state"] == "admitted_inactive",
          "admitted без owner-подписи не становится active")
    check(unsigned_state["active"] == ["list", "read", "search"],
          "admitted без evidence не попадает в active (head)")

    # Полный синтетический admitted (in-memory) показывает, что active выводится.
    # `test_only:false` обязателен: молчание не считается owner-подписью.
    signed = appended(events, "head", {
        "reason": "selftest",
        "test_only": False,
        "owner_signed": True,
        "admission_digest": "sha256:" + "0" * 64,
        "evidence_digest": "sha256:" + "1" * 64,
    })
    signed_state = rs.derive(rows, signed, snapshot_digest, policy_digest)
    check(signed_state["tools"]["head"]["state"] == "active",
          "полное admitted-событие с test_only=false даёт active только через вывод")
    check(signed_state["active"] == ["head", "list", "read", "search"],
          "active: owner-admitted read-only + head только в синтетике")

    # test-only событие не активирует даже при owner_signed:true.
    test_only = appended(events, "head", {
        "reason": "test-only rehearsal",
        "test_only": True,
        "owner_signed": True,
        "admission_digest": "sha256:" + "2" * 64,
        "evidence_digest": "sha256:" + "3" * 64,
    })
    test_only_state = rs.derive(rows, test_only, snapshot_digest, policy_digest)
    check(test_only_state["tools"]["head"]["state"] == "admitted_inactive",
          "test-only admitted не становится active даже с owner_signed")
    check(test_only_state["active"] == ["list", "read", "search"],
          "test-only admitted не попадает в active")
    ok, message = rs.authorize_state(test_only_state, "head")
    check(not ok and "admitted_inactive" in message,
          "authorize_state(test-only head) — S13 admitted_inactive")

    # Отсутствие test_only — тоже не допуск: молчание не означает owner-подпись.
    omitted = appended(events, "head", {
        "reason": "no test_only",
        "owner_signed": True,
        "admission_digest": "sha256:" + "4" * 64,
        "evidence_digest": "sha256:" + "5" * 64,
    })
    omitted_state = rs.derive(rows, omitted, snapshot_digest, policy_digest)
    check(omitted_state["tools"]["head"]["state"] == "admitted_inactive",
          "admitted без test_only не становится active")
    check(omitted_state["active"] == ["list", "read", "search"],
          "admitted без test_only не попадает в active")

    # Цепочка: правка body с пересчётом JCS ломает prev следующего события.
    tampered = list(events)
    line, event = tampered[3]
    event = copy.deepcopy(event)
    event["body"]["reason"] = "подмена"
    tampered[3] = (rs.canonical(event), event)
    problems = rs.validate_events(tampered, snapshot_digest, policy_digest)
    check(any("prev" in problem for problem in problems),
          f"правка события ломает цепочку: {problems[:1]}")

    # preflight: active read-only находятся по умолчанию; quarantined — только диагностика.
    preflight_rows = preflight.load()
    check(any(item["id"] == "search" for item in preflight.find(
        "найти подстроку в файлах", preflight_rows)),
        "preflight по умолчанию находит search (owner-admitted active)")
    check(all(item["id"] != "search" for item in preflight.find(
        "найти подстроку в файлах", preflight_rows, ("quarantined",))),
        "search не находится в диагностике quarantined: он active")
    check(any(item["id"] == "seal" for item in preflight.find(
        "запечатать файл отпечатком", preflight_rows, ("quarantined",))),
        "quarantined seal виден только в диагностическом режиме")
    check(all(item["id"] != "list" for item in preflight.find(
        "перечислить содержимое каталога", preflight_rows, ("quarantined",))),
        "list активен (owner-admitted) и не показывается как quarantined")

    # CLI authority.
    for tool in ("read", "list", "search"):
        ok, message = rs.authorize(tool)
        check(ok, f"authorize({tool}) — owner-admitted active: {message}")
    for tool in ("write", "seal", "netprobe"):
        ok, message = rs.authorize(tool)
        check(not ok and "S13_TOOL_INACTIVE" in message, f"authorize({tool}) — S13")
    ok, message = rs.authorize("head")
    check(not ok and "candidate" in message, "authorize(head) — candidate")
    ok, _ = rs.authorize("net")
    check(ok, "net — отдельный bridge path, не блокируется реестром")

    # Legacy вне v0 (D-27): подложенный active write не даёт допуска.
    rogue = copy.deepcopy(signed_state)
    rogue["tools"]["write"]["state"] = "active"
    rogue["active"] = sorted(["head", "write"])
    ok, message = rs.authorize_state(rogue, "write")
    check(not ok and "legacy" in message, f"legacy write не допускается: {message}")
    ok, _ = rs.authorize_state(rogue, "head")
    check(ok, "head в том же состоянии остаётся допустимым")
    # D-42: owner-admitted read-only → active, но write/seal/netprobe — нет.
    full = {
        "reason": "owner admitted read-only",
        "test_only": False,
        "owner_signed": True,
        "admission_digest": "sha256:" + "6" * 64,
        "evidence_digest": "sha256:" + "7" * 64,
    }
    for tool in ("read", "search"):
        st = rs.derive(rows, appended(events, tool, dict(full)), snapshot_digest, policy_digest)
        check(st["tools"][tool]["state"] == "active" and tool in st["active"],
              f"owner-admitted read-only {tool} → active")
        ok, _ = rs.authorize_state(st, tool)
        check(ok, f"authorize_state({tool}) при owner-admitted — ok")
    for tool in ("write", "seal", "netprobe"):
        st = rs.derive(rows, appended(events, tool, dict(full)), snapshot_digest, policy_digest)
        check(st["tools"][tool]["state"] == "admitted_inactive" and tool not in st["active"],
              f"owner-admitted {tool} не active (D-27)")
        ok, message = rs.authorize_state(st, tool)
        check(not ok and "S13_TOOL_INACTIVE" in message, f"authorize_state({tool}) — S13")
    for field in ("admission_digest", "evidence_digest"):
        body = dict(full)
        del body[field]
        st = rs.derive(rows, appended(events, "read", body), snapshot_digest, policy_digest)
        check(st["tools"]["read"]["state"] == "admitted_inactive",
              f"admitted read-only без {field} не active")

    # JCS: big int и повтор ключа отвергаются до вывода состояния.
    try:
        rs.canonical({"seq": 2**53})
    except rs.RegistryError as exc:
        check("безопасного диапазона" in str(exc), f"big int отвергнут: {exc}")
    else:
        check(False, "big int в событии не отвергнут")
    with tempfile.TemporaryDirectory() as tmp:
        duplicate = Path(tmp) / "events.jsonl"
        duplicate.write_text(
            '{"schema":"herness-registry-event-v1","schema":"herness-registry-event-v1"}\n',
            encoding="utf-8",
        )
        try:
            rs.read_events(duplicate)
        except rs.RegistryError as exc:
            check("повтор ключа" in str(exc), f"повтор ключа отвергнут: {exc}")
        else:
            check(False, "повтор ключа в событии не отвергнут")

    # E-0090: описание версии живёт в append-only событии, а genesis snapshot остаётся
    # байт-в-байт. Восемь новых checks не ослабляют authority и отрицательные контроли.
    prereg = json.loads((ROOT / "lab" / "prereg" / "REGISTRY-DESCRIPTION-APPENDONLY-R1.json").read_text(encoding="utf-8"))
    description = prereg["candidate_description"]
    effective = state["tools"].get("list", {}).get("description")
    check(effective == description, "effective list description v4 совпадает с sealed prereg")

    expected_snapshot = "sha256:" + prereg["baseline_sha256"]["lab/tools/registry.jsonl"]
    check(
        snapshot_digest == expected_snapshot == events[0][1]["body"]["snapshot_digest"],
        "genesis snapshot byte-exact и совпадает с genesis digest",
    )
    check(
        state["tools"].get("list", {}).get("state") == "active"
        and state["active"] == ["list", "read", "search"]
        and state["tools"].get("head", {}).get("seq") == 9,
        "description не меняет authority: list active (owner-admitted), head seq=9",
    )
    prefix = b"".join(rs.EVENTS.read_bytes().splitlines(keepends=True)[:10])
    check(
        hashlib.sha256(repo_digest.canon(prefix, "lab/tools/registry.jsonl")).hexdigest() == prereg["baseline_registry_prefix_sha256"],
        "append-only prefix seq=0..9 byte-exact",
    )

    def description_rejected(mutator, expected: str) -> bool:
        bad = copy.deepcopy(description)
        mutator(bad)
        try:
            rs.derive(rows, described(events, bad), snapshot_digest, policy_digest)
        except rs.RegistryError as exc:
            return expected in str(exc)
        return False

    check(description_rejected(lambda item: item.update(id="read"), "id"),
          "description с чужим id отвергнут")
    check(description_rejected(lambda item: item.update(version=3), "version"),
          "description с невозрастающей version отвергнут")
    check(description_rejected(lambda item: item.update(status="active"), "status"),
          "description с authority-полем status отвергнут")

    preflight_rows = preflight.load()
    effective_row = next((row for row in preflight_rows if row.get("id") == "list"), {})
    check(
        effective_row.get("version") == 4
        and effective_row.get("state") == "active"
        and "точным остатком" in effective_row.get("returns", ""),
        "preflight использует effective description, не переписывая snapshot",
    )

    problems = rs.check_files()
    check(problems == [], f"registry.state.json и цепочка согласованы: {problems[:2]}")

    for flag, message in RESULTS:
        print(f"[{'ok' if flag else 'FAIL'}] {message}")
    failed = sum(1 for flag, _ in RESULTS if not flag)
    print(f"провалов: {failed}")
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
