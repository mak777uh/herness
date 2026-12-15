"""registry_state — состояние инструментов, выведенное из append-only событий.

Почему так: `registry.jsonl` — замороженный genesis-снимок контрактов, а не таблица
полномочий. Полномочие (`active`) нельзя хранить рядом с описанием: иначе JSON-правка
«status: active» становится допуском. Допуск — это событие в цепочке, и он же вычисляется
заново при каждом чтении.

    python bin/registry_state.py --check      # цепочка, снимок и state.json согласованы
    python bin/registry_state.py --write      # пересобрать производный state.json
    python bin/registry_state.py --show       # состояние
    python bin/registry_state.py --authorize search   # S13_TOOL_INACTIVE, если не active

Границы v0:
- `active` требует события `admitted` с owner-подписью, admission- и evidence-digest
  и **явным** `test_only:false`; test-only событие, отсутствие поля или не-bool значение
  дают только `admitted_inactive`;
- поля проверяются, но сама подпись здесь не верифицируется — это делает promoter;
- настоящий owner-ключ не создаётся, ни один legacy-инструмент не делается active;
- `net` — отдельный bridge path вне реестра: у него своя политика, не событие реестра.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
SNAPSHOT = ROOT / "lab" / "tools" / "registry.jsonl"
EVENTS = ROOT / "lab" / "tools" / "registry.events.jsonl"
STATE = ROOT / "lab" / "tools" / "registry.state.json"
POLICY = ROOT / "lab" / "tools" / "policy.json"

STATE_SCHEMA = "herness-registry-state-v1"
EVENT_SCHEMA = "herness-registry-event-v1"
EVENT_TYPES = (
    "genesis",
    "quarantined",
    "rejected",
    "candidate",
    "admitted",
    "revoked",
    "expired",
)
LEGACY = ("search", "list", "read", "write", "seal", "netprobe")
# D-42 (15.12.2026): owner-admitted read-only legacy допускаются до active;
# write/seal/netprobe и shell остаются вне v0 (D-27) и карантинятся.
READ_ONLY_LEGACY = ("read", "list", "search")
SAFE_INT = 2**53 - 1
DIGEST_RE = __import__("re").compile(r"^sha256:[0-9a-f]{64}$")


class RegistryError(Exception):
    pass


def refuse(reason: str) -> RegistryError:
    return RegistryError(f"S13_TOOL_INACTIVE: {reason}")


def _reject_float(_text: str) -> Any:
    raise RegistryError("float в каноническом JSON запрещён")


def _pairs_without_duplicates(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise RegistryError(f"повтор ключа {key!r} в JSON запрещён")
        result[key] = value
    return result


def _check_subset(value: Any) -> None:
    if isinstance(value, float):
        raise RegistryError("float в каноническом JSON запрещён")
    if value is None or isinstance(value, (bool, str)):
        return
    if isinstance(value, int):
        if abs(value) > SAFE_INT:
            raise RegistryError(
                f"целое {value} вне безопасного диапазона JCS (±{SAFE_INT})"
            )
        return
    if isinstance(value, list):
        for item in value:
            _check_subset(item)
        return
    if isinstance(value, dict):
        for key, item in value.items():
            if not isinstance(key, str) or not key.isascii():
                raise RegistryError("ключ канонического JSON должен быть ASCII-строкой")
            _check_subset(item)
        return
    raise RegistryError(f"тип {type(value).__name__} не входит в JCS-подмножество")


def canonical(value: Any) -> bytes:
    """JCS-подмножество v0: без float, ключи отсортированы, UTF-8."""
    _check_subset(value)
    return json.dumps(
        value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False
    ).encode("utf-8")


def digest_bytes(data: bytes) -> str:
    return "sha256:" + hashlib.sha256(data).hexdigest()


def digest_file(path: Path) -> str:
    try:
        return digest_bytes(path.read_bytes())
    except OSError as exc:
        raise RegistryError(f"нет файла {path}: {exc}") from exc


def genesis_prev() -> str:
    return digest_bytes(b"herness-registry-genesis-v1")


def line_hash(line: bytes) -> str:
    return digest_bytes(line)


def read_lines(path: Path) -> list[bytes]:
    try:
        raw = path.read_bytes()
    except OSError as exc:
        raise RegistryError(f"нет файла {path}: {exc}") from exc
    return [line for line in raw.splitlines() if line.strip()]


def read_snapshot(path: Path = SNAPSHOT) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for index, line in enumerate(read_lines(path), 1):
        try:
            row = json.loads(
                line.decode("utf-8"),
                parse_float=_reject_float,
                parse_constant=_reject_float,
                object_pairs_hook=_pairs_without_duplicates,
            )
        except RegistryError as exc:
            raise RegistryError(f"registry.jsonl:{index}: {exc}") from exc
        except Exception as exc:  # noqa: BLE001
            raise RegistryError(f"registry.jsonl:{index}: не JSON: {exc}") from exc
        if not isinstance(row, dict) or not isinstance(row.get("id"), str):
            raise RegistryError(f"registry.jsonl:{index}: нет строкового id")
        row["_line"] = index
        rows.append(row)
    return rows


def read_events(path: Path = EVENTS) -> list[tuple[bytes, dict[str, Any]]]:
    events: list[tuple[bytes, dict[str, Any]]] = []
    for index, line in enumerate(read_lines(path), 1):
        try:
            event = json.loads(
                line.decode("utf-8"),
                parse_float=_reject_float,
                parse_constant=_reject_float,
                object_pairs_hook=_pairs_without_duplicates,
            )
        except RegistryError as exc:
            raise RegistryError(f"registry.events.jsonl:{index}: {exc}") from exc
        except Exception as exc:  # noqa: BLE001
            raise RegistryError(f"registry.events.jsonl:{index}: не JSON: {exc}") from exc
        if not isinstance(event, dict):
            raise RegistryError(f"registry.events.jsonl:{index}: событие не объект")
        if line != canonical(event):
            raise RegistryError(f"registry.events.jsonl:{index}: строка не JCS")
        if event.get("schema") != EVENT_SCHEMA:
            raise RegistryError(f"registry.events.jsonl:{index}: чужая схема")
        events.append((line, event))
    return events


def validate_events(
    events: list[tuple[bytes, dict[str, Any]]],
    snapshot_digest: str,
    policy_digest: str,
) -> list[str]:
    problems: list[str] = []
    if not events:
        return ["нет событий: пустой реестр не даёт полномочий"]
    previous = genesis_prev()
    for index, (line, event) in enumerate(events):
        seq = event.get("seq")
        if isinstance(seq, bool) or not isinstance(seq, int) or seq != index:
            problems.append(f"событие {index}: seq {seq!r}, ждали {index}")
        if event.get("prev") != previous:
            problems.append(f"событие {index}: prev не совпадает с хешем предыдущей строки")
        if event.get("type") not in EVENT_TYPES:
            problems.append(f"событие {index}: неизвестный тип {event.get('type')!r}")
        at = event.get("at")
        if not isinstance(at, str) or not at.endswith("Z"):
            problems.append(f"событие {index}: at не UTC")
        body = event.get("body")
        if not isinstance(body, dict):
            problems.append(f"событие {index}: body не объект")
        if index == 0:
            if event.get("type") != "genesis":
                problems.append("первое событие не genesis")
            if event.get("prev") != genesis_prev():
                problems.append("genesis: неверный prev")
            if event.get("tool_id") is not None:
                problems.append("genesis: tool_id должен быть null")
            if isinstance(body, dict):
                if body.get("snapshot_digest") != snapshot_digest:
                    problems.append("genesis: snapshot_digest не совпадает с registry.jsonl")
                if body.get("policy_digest") != policy_digest:
                    problems.append("genesis: policy_digest не совпадает с policy.json")
        else:
            if event.get("type") == "genesis":
                problems.append(f"событие {index}: genesis не может быть не первым")
            tool_id = event.get("tool_id")
            if not isinstance(tool_id, str) or not tool_id:
                problems.append(f"событие {index}: нет tool_id")
        previous = line_hash(line)
    return problems


def _activation_problem(event: dict[str, Any]) -> str | None:
    """Допуск без доказательств — только `admitted_inactive`, не `active`.

    `test_only` обязан быть явным `false`: молчание не означает owner-подпись,
    а тестовое событие не должно становиться допуском даже с `owner_signed:true`.
    """
    body = event.get("body") or {}
    if body.get("test_only") is not False:
        return "admitted без явного test_only=false"
    if body.get("owner_signed") is not True:
        return "admitted без owner-подписи"
    for field in ("admission_digest", "evidence_digest"):
        value = body.get(field)
        if not isinstance(value, str) or not DIGEST_RE.match(value):
            return f"admitted без корректного {field}"
    return None


DESCRIPTION_REQUIRED = (
    "id", "version", "contract", "input", "returns", "output", "semantics",
    "closure", "examples", "environment", "provenance", "previous", "at",
)
DESCRIPTION_KEYS = frozenset(DESCRIPTION_REQUIRED)
DESCRIPTION_AUTHORITY_FIELDS = frozenset({
    "status", "state", "active", "history", "seq", "card", "admission",
    "admission_digest", "evidence_digest", "owner_signed", "test_only",
})
CLOSURE_KEYS = ("fs", "net", "time_ms", "memory_mb", "output_bytes")


def _positive_int(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool) and value > 0


def _description_problem(event: dict[str, Any], current_version: Any) -> str | None:
    """Проверить description-only revision, не смешивая контракт и полномочия."""
    description = event.get("body", {}).get("description")
    if not isinstance(description, dict):
        return "description: не объект"
    if "status" in description:
        return "description: authority-поле status запрещено"
    authority = sorted(set(description) & DESCRIPTION_AUTHORITY_FIELDS - {"status"})
    if authority:
        return f"description: authority-поля запрещены: {', '.join(authority)}"
    missing = [field for field in DESCRIPTION_REQUIRED if field not in description]
    if missing:
        return f"description: нет полей: {', '.join(missing)}"
    extra = sorted(set(description) - DESCRIPTION_KEYS)
    if extra:
        return f"description: неизвестные поля: {', '.join(extra)}"
    if description["id"] != event.get("tool_id"):
        return "description: id не совпадает с tool_id события"
    if not _positive_int(description["version"]) or not _positive_int(description["previous"]):
        return "description: version/previous должны быть положительными целыми"
    for field in ("contract", "returns", "semantics", "environment", "provenance"):
        if not isinstance(description[field], str) or not description[field].strip():
            return f"description: {field} должен быть непустой строкой"
    for field in ("input", "output", "closure"):
        if not isinstance(description[field], dict) or not description[field]:
            return f"description: {field} должен быть непустым объектом"
    closure = description["closure"]
    if set(closure) != set(CLOSURE_KEYS):
        return "description: closure имеет неизвестный или отсутствующий ключ"
    fs = closure.get("fs")
    if not isinstance(fs, dict) or set(fs) != {"read", "write"}:
        return "description: closure.fs должен содержать только read/write"
    for field in ("read", "write"):
        value = fs.get(field)
        if not isinstance(value, list) or any(
            not isinstance(item, str) or not item for item in value
        ):
            return f"description: closure.fs.{field} должен быть списком путей"
    net = closure.get("net")
    if not isinstance(net, list) or any(not isinstance(item, str) or not item for item in net):
        return "description: closure.net должен быть списком адресов"
    for field in ("time_ms", "memory_mb", "output_bytes"):
        if not _positive_int(closure.get(field)):
            return f"description: closure.{field} должен быть положительным целым"
    examples = description.get("examples")
    if not isinstance(examples, list) or not 1 <= len(examples) <= 5 or any(
        not isinstance(item, str) or not item.strip() for item in examples
    ):
        return "description: examples должен содержать 1–5 непустых строк"
    at = description.get("at")
    if not isinstance(at, str) or not at.endswith("Z") or at != event.get("at"):
        return "description: at должен совпадать с UTC-временем события"
    if not _positive_int(current_version):
        return "description: текущая version снимка не положительное целое"
    if description["previous"] != current_version or description["version"] != current_version + 1:
        return (
            "description: version должна возрастать ровно на один: "
            f"current={current_version}, previous={description['previous']}, "
            f"version={description['version']}"
        )
    return None


def _validate_card_pointer(tool_id: Any, card_path: str, card_sha: Any) -> None:
    """Карта привязана к реестру: путь/файл/валидность/владелец/дайджест сходятся.

    Расхождение реестр<->карта ловится здесь при каждом чтении состояния, а не
    при ад-хок осмотре: тампер карточки красит derive, --check и всё поверх него.
    """
    try:
        from bin import tool_card  # type: ignore
    except ImportError:  # прямой запуск bin/registry_state.py
        import tool_card  # type: ignore
    if (
        not isinstance(card_path, str)
        or not card_path
        or card_path.startswith("/")
        or "\\" in card_path
    ):
        raise RegistryError(f"card: путь {card_path!r} должен быть относительным без обратных косых")
    if not card_path.startswith("lab/tools/cards/"):
        raise RegistryError(f"card: путь {card_path!r} вне lab/tools/cards/")
    path = ROOT / card_path
    if not path.is_file():
        raise RegistryError(f"card: нет файла {card_path}")
    try:
        card = json.loads(path.read_text(encoding="utf-8"))
    except Exception as exc:  # noqa: BLE001
        raise RegistryError(f"card: {card_path} не читается: {exc}") from exc
    if not isinstance(card, dict):
        raise RegistryError(f"card: {card_path} не объект")
    if card.get("id") != tool_id:
        raise RegistryError(f"card: id {card.get('id')!r} не совпадает с tool_id {tool_id!r}")
    if card.get("schema_version") != "tool-card-v1":
        raise RegistryError(f"card: schema_version {card.get('schema_version')!r} не tool-card-v1")
    issues = tool_card.validate(card)
    if issues:
        raise RegistryError(f"card: {card_path} не валидна: {issues[:3]}")
    if not isinstance(card_sha, str) or not DIGEST_RE.match(card_sha):
        raise RegistryError("card_sha256: нет корректного sha256-дайджеста")
    actual = digest_file(path)
    if card_sha != actual:
        raise RegistryError(
            f"card: реестр и карта расходятся: событие {card_sha}, файл {actual}"
        )


def derive(
    snapshot_rows: list[dict[str, Any]],
    events: list[tuple[bytes, dict[str, Any]]],
    snapshot_digest: str,
    policy_digest: str,
) -> dict[str, Any]:
    problems = validate_events(events, snapshot_digest, policy_digest)
    if problems:
        raise RegistryError("; ".join(problems))

    tools: dict[str, dict[str, Any]] = {}
    versions: dict[str, Any] = {}
    for row in snapshot_rows:
        tools[row["id"]] = {
            "state": "unreviewed",
            "seq": 0,
            "reason": "нет события после genesis",
            "history": ["unreviewed"],
        }
        versions[row["id"]] = row.get("version")

    for index, (_, event) in enumerate(events):
        if index == 0:
            continue
        tool_id = event["tool_id"]
        kind = event["type"]
        if kind == "quarantined":
            state = "quarantined"
        elif kind == "rejected":
            state = "rejected"
        elif kind == "candidate":
            state = "candidate"
        elif kind == "admitted":
            readable = tool_id not in LEGACY or tool_id in READ_ONLY_LEGACY
            state = "active" if (readable and _activation_problem(event) is None) else "admitted_inactive"
        elif kind == "revoked":
            state = "revoked"
        elif kind == "expired":
            state = "expired"
        else:  # validate_events уже отверг неизвестный тип
            state = "unreviewed"
        record = tools.setdefault(
            tool_id,
            {"state": "unreviewed", "seq": 0, "reason": "нет события после genesis", "history": ["unreviewed"]},
        )
        body = event.get("body") or {}
        record["state"] = state
        record["seq"] = index
        record["reason"] = str(body.get("reason") or "")
        record["history"] = list(record.get("history") or []) + [state]
        if "description" in body:
            if tool_id not in versions:
                raise RegistryError(f"событие {index}: description для инструмента вне снимка")
            if set(body) - {"reason", "description"}:
                raise RegistryError(f"событие {index}: description event содержит посторонние поля")
            problem = _description_problem(event, versions[tool_id])
            if problem:
                raise RegistryError(f"событие {index}: {problem}")
            description_bytes = canonical(body["description"])
            description = json.loads(description_bytes.decode("utf-8"))
            record["description"] = description
            record["description_digest"] = digest_bytes(description_bytes)
            record["description_seq"] = index
            versions[tool_id] = description["version"]
        if kind == "candidate":
            record["card"] = (event.get("body") or {}).get("card")
        body_card = body.get("card")
        if body_card is not None and kind != "candidate":
            _validate_card_pointer(event["tool_id"], body_card, body.get("card_sha256"))
            record["card"] = body_card
            if body.get("card_sha256") is not None:
                record["card_sha256"] = body["card_sha256"]
        if kind == "admitted":
            record["admission_digest"] = (event.get("body") or {}).get("admission_digest")
            record["evidence_digest"] = (event.get("body") or {}).get("evidence_digest")

    active = sorted(tool_id for tool_id, record in tools.items() if record["state"] == "active")
    return {
        "schema": STATE_SCHEMA,
        "snapshot_digest": snapshot_digest,
        "events_digest": line_hash(events[-1][0]) if events else digest_bytes(b""),
        "head_seq": len(events) - 1,
        "epoch": int(((events[0][1].get("body") or {}) if events else {}).get("epoch", 0)),
        "tools": {key: tools[key] for key in sorted(tools)},
        "active": active,
    }


def computed_state(
    snapshot: Path = SNAPSHOT, events: Path = EVENTS, policy: Path = POLICY
) -> dict[str, Any]:
    rows = read_snapshot(snapshot)
    parsed = read_events(events)
    return derive(rows, parsed, digest_file(snapshot), digest_file(policy))


def state_bytes(state: dict[str, Any]) -> bytes:
    # state.json — производный артефакт; он не является входом полномочия.
    return (json.dumps(state, ensure_ascii=False, indent=1, sort_keys=True) + "\n").encode("utf-8")


def write_state(path: Path = STATE) -> int:
    data = state_bytes(computed_state())
    path.write_bytes(data)
    print(f"записано: {path.relative_to(ROOT)}; active: {computed_state()['active'] or 'нет'}")
    return 0


def check_files() -> list[str]:
    problems: list[str] = []
    try:
        rows = read_snapshot()
        events = read_events()
        snapshot_digest = digest_file(SNAPSHOT)
        policy_digest = digest_file(POLICY)
        state = derive(rows, events, snapshot_digest, policy_digest)
    except RegistryError as exc:
        return [str(exc)]
    for row in rows:
        if "status" in row:
            problems.append(
                f"registry.jsonl: у {row.get('id')} хранится status={row.get('status')!r}: "
                "полномочие должно быть производным"
            )
    for tool in LEGACY:
        record = state["tools"].get(tool)
        if record is None:
            problems.append(f"{tool}: нет состояния в производном реестре")
        elif tool in READ_ONLY_LEGACY:
            if record["state"] not in ("quarantined", "rejected", "active"):
                problems.append(
                    f"{tool}: {record['state']}, ждали quarantined/rejected/active"
                )
        elif record["state"] not in ("quarantined", "rejected"):
            problems.append(
                f"{tool}: {record['state']}, ждали quarantined/rejected (D-27: только read-only legacy)"
            )
    head = state["tools"].get("head")
    if head is not None and head["state"] == "active":
        problems.append("head: active без owner-подписи")
    unexpected_active = [tool for tool in state["active"] if tool not in READ_ONLY_LEGACY]
    if unexpected_active:
        problems.append(
            f"active содержит недопустимые вне v0 (owner-gated, только read-only legacy): {unexpected_active}"
        )
    try:
        actual = STATE.read_bytes()
    except OSError:
        problems.append("нет registry.state.json: запустить --write")
    else:
        if actual != state_bytes(state):
            problems.append("registry.state.json устарел: запустить --write")
    try:
        from bin import tool_card  # type: ignore
    except ImportError:  # прямой запуск bin/registry_state.py
        import tool_card  # type: ignore
    for tool_id in sorted(state["tools"]):
        record = state["tools"][tool_id]
        card_path = record.get("card")
        if not isinstance(card_path, str) or not card_path:
            continue
        card_file = ROOT / card_path
        if not card_file.is_file():
            problems.append(f"{tool_id}: карта {card_path} отсутствует")
            continue
        if record.get("card_sha256"):
            actual = digest_file(card_file)
            if actual != record["card_sha256"]:
                problems.append(
                    f"{tool_id}: реестр и карта расходятся: событие {record['card_sha256']}, файл {actual}"
                )
        else:
            # карта без запечатанного дайджеста (head): проверяем форму и владельца
            try:
                card = json.loads(card_file.read_text(encoding="utf-8"))
                issues = tool_card.validate(card)
            except Exception as exc:  # noqa: BLE001
                problems.append(f"{tool_id}: карта {card_path} не читается: {exc}")
            else:
                if card.get("id") != tool_id or issues:
                    problems.append(
                        f"{tool_id}: карта {card_path} не валидна: id={card.get('id')!r}, {issues[:3]}"
                    )
    source = (ROOT / "core-rs" / "src" / "loopmod.rs").read_text(encoding="utf-8")
    if 'include_str!("../../lab/tools/registry.state.json")' not in source:
        problems.append("loopmod.rs не встраивает registry.state.json")
    if "S13_TOOL_INACTIVE" not in source:
        problems.append("в loopmod.rs нет отказа S13_TOOL_INACTIVE")
    return problems


def authorize_state(state: dict[str, Any], tool: str) -> tuple[bool, str]:
    """Проверить допуск по уже выведенному состоянию (в т.ч. песочному)."""
    if tool == "net":
        return True, "net: отдельный bridge path вне реестра"
    record = (state.get("tools") or {}).get(tool)
    if record is None:
        return False, (f"S13_TOOL_INACTIVE: {tool} отсутствует в реестре; "
                       "причина: нет состояния инструмента; нужен owner-подписанный "
                       "admitted (test_only=false), включается владельцем")
    # D-42: read-only legacy (read/list/search) допускаются только при
    # owner-admitted active; write/seal/netprobe и остальные LEGACY — вне v0.
    if tool in LEGACY and tool not in READ_ONLY_LEGACY:
        return False, (f"S13_TOOL_INACTIVE: {tool} — legacy вне v0 (состояние {record['state']}); "
                       "причина: D-27/D-42 активируются только owner-admitted read-only legacy "
                       "(read/list/search); включить может владелец owner-подписанным admitted "
                       "(test_only=false); альтернативы: read/list/search")
    if record["state"] != "active":
        return False, (f"S13_TOOL_INACTIVE: {tool} в состоянии {record['state']}; "
                       "причина: нет действующего owner-подписанного admitted (test_only=false); "
                       "включить может владелец owner-церемонией; альтернативы: read/list/search")
    return True, tool


def authorize(tool: str) -> tuple[bool, str]:
    return authorize_state(computed_state(), tool)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="производное состояние реестра инструментов")
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--write", action="store_true")
    parser.add_argument("--show", action="store_true")
    parser.add_argument("--authorize", metavar="TOOL")
    args = parser.parse_args(argv if argv is not None else sys.argv[1:])
    if args.write:
        return write_state()
    if args.authorize:
        ok, message = authorize(args.authorize)
        print(message)
        return 0 if ok else 1
    if args.show:
        print(state_bytes(computed_state()).decode("utf-8"), end="")
        return 0
    if args.check:
        problems = check_files()
        for problem in problems:
            print(f"[FAIL] {problem}")
        if problems:
            return 1
        state = computed_state()
        active = state.get("active") if isinstance(state, dict) else []
        shown = ", ".join(active) if active else "пуст"
        print(f"[ok] реестр: снимок заморожен, цепочка событий цела, active производный: {shown}")
        return 0
    parser.print_help()
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
