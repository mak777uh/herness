"""E-0101 REGISTRY-CARD-LIST-R1: карта list привязана к производному реестру.

Проверки (зеркало дерева в temp, реальное дерево не портится):
- card-событие в append-only цепочке даёт tools.list.card + card_sha256;
- card-событие quarantined понижает list до quarantined; active = read/search (D-42);
- неверный card_sha256, чужой инструмент, нет файла, чужой id — RegistryError;
- tamper файла карты красит check_files (расхождение реестр<->карта);
- head-карта из candidate-события не ломается; authorize(list) — S13 (quarantined);
- живое дерево: registry_state --check rc=0 с привязанной картой.

    python tests/test_registry_card_list.py
"""

from __future__ import annotations

import copy
import hashlib
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from bin import registry_state as rs  # noqa: E402

RESULTS: list[tuple[bool, str]] = []


def check(flag: bool, message: str) -> None:
    RESULTS.append((bool(flag), message))


def card_event(prev_line: bytes, seq: int) -> tuple[bytes, dict]:
    event = {
        "at": "2026-12-04T00:00:11Z",
        "body": {
            "card": "lab/tools/cards/list.json",
            "card_sha256": "sha256:" + hashlib.sha256(
                (ROOT / "lab" / "tools" / "cards" / "list.json").read_bytes()
            ).hexdigest(),
            "reason": "synthetic card attach control",
        },
        "prev": "sha256:" + hashlib.sha256(prev_line).hexdigest(),
        "schema": rs.EVENT_SCHEMA,
        "seq": seq,
        "tool_id": "list",
        "type": "quarantined",
    }
    line = rs.canonical(event)
    return line, event


def make_mirror() -> Path:
    tmp = Path(tempfile.mkdtemp(prefix="e0101-mirror-"))
    (tmp / "lab" / "tools").mkdir(parents=True)
    (tmp / "lab" / "tools" / "cards").mkdir()
    (tmp / "core-rs" / "src").mkdir(parents=True)
    for name in ("registry.jsonl", "registry.events.jsonl", "registry.state.json",
                 "policy.json", "tool-card-v1.schema.json"):
        shutil.copy(ROOT / "lab" / "tools" / name, tmp / "lab" / "tools" / name)
    for card_file in (ROOT / "lab" / "tools" / "cards").glob("*.json"):
        shutil.copy(card_file, tmp / "lab" / "tools" / "cards" / card_file.name)
    shutil.copy(ROOT / "core-rs" / "src" / "loopmod.rs", tmp / "core-rs" / "src" / "loopmod.rs")
    return tmp


def patched(mirror: Path, extra_event: tuple[bytes, dict] | None = None):
    """Модуль registry_state, направленный на зеркало."""
    class _Patch:
        def __enter__(self):
            self.saved = (rs.ROOT, rs.SNAPSHOT, rs.EVENTS, rs.STATE, rs.POLICY)
            rs.ROOT = mirror
            rs.SNAPSHOT = mirror / "lab" / "tools" / "registry.jsonl"
            rs.EVENTS = mirror / "lab" / "tools" / "registry.events.jsonl"
            rs.STATE = mirror / "lab" / "tools" / "registry.state.json"
            rs.POLICY = mirror / "lab" / "tools" / "policy.json"
            return rs
        def __exit__(self, *exc):
            rs.ROOT, rs.SNAPSHOT, rs.EVENTS, rs.STATE, rs.POLICY = self.saved
            return False
    return _Patch()


def mirror_events(extra: tuple[bytes, dict] | None = None) -> list[tuple[bytes, dict]]:
    events = rs.read_events()
    if extra is not None:
        events = events + [extra]
    return events


def main() -> int:
    mirror = make_mirror()
    events = rs.read_events()
    last = events[-1][0]
    seq = events[-1][1]["seq"] + 1
    extra = card_event(last, seq)
    snapshot_digest = rs.digest_file(rs.SNAPSHOT)
    policy_digest = rs.digest_file(rs.POLICY)

    card_path = ROOT / "lab" / "tools" / "cards" / "list.json"
    card_digest = "sha256:" + hashlib.sha256(card_path.read_bytes()).hexdigest()

    rows = rs.read_snapshot()
    with patched(mirror):
        events_m = mirror_events(extra)
        state = rs.derive(rows, events_m, snapshot_digest, policy_digest)

        # 1. card-событие даёт привязку: путь + дайджест.
        record = state["tools"]["list"]
        check(record.get("card") == "lab/tools/cards/list.json"
              and record.get("card_sha256") == card_digest,
              f"card привязана: card={record.get('card')!r}, sha={str(record.get('card_sha256'))[:16]}…")

        # 2. Card-событие quarantined понижает list: active = owner-admitted read-only минус list.
        check(record["state"] == "quarantined" and state["active"] == ["read", "search"]
              and "candidate" not in record["history"],
              f"list после card-события: state={record['state']}, active={state['active']}, "
              f"history={record['history']}")

        # 3. Неверный card_sha256 — RegistryError.
        bad_event = copy.deepcopy(extra[1])
        bad_event["body"]["card_sha256"] = "sha256:" + "0" * 64
        bad_event["seq"] = seq
        bad_event["prev"] = "sha256:" + hashlib.sha256(last).hexdigest()
        bad_line = rs.canonical(bad_event)
        try:
            rs.derive(rows, mirror_events((bad_line, bad_event)), snapshot_digest, policy_digest)
        except rs.RegistryError as exc:
            check("расходятся" in str(exc), f"неверный дайджест отвергнут: {str(exc)[:80]}")
        else:
            check(False, "неверный card_sha256 принят derive")

        # 4. card для инструмента вне снимка — RegistryError.
        ghost = copy.deepcopy(extra[1])
        ghost["tool_id"] = "nonexistent-tool"
        ghost["seq"] = seq
        ghost["prev"] = "sha256:" + hashlib.sha256(last).hexdigest()
        ghost_line = rs.canonical(ghost)
        try:
            rs.derive(rows, mirror_events((ghost_line, ghost)), snapshot_digest, policy_digest)
        except rs.RegistryError as exc:
            check("вне cards" in str(exc) or "id" in str(exc) or "card" in str(exc),
                  f"card вне снимка отвергнут: {str(exc)[:80]}")
        else:
            check(False, "card для инструмента вне снимка принят")

        # 5. card без файла — RegistryError.
        missing = copy.deepcopy(extra[1])
        missing["body"]["card"] = "lab/tools/cards/missing.json"
        missing["body"]["card_sha256"] = card_digest
        missing["seq"] = seq
        missing["prev"] = "sha256:" + hashlib.sha256(last).hexdigest()
        missing_line = rs.canonical(missing)
        try:
            rs.derive(rows, mirror_events((missing_line, missing)), snapshot_digest, policy_digest)
        except rs.RegistryError as exc:
            check("нет файла" in str(exc), f"card без файла отвергнута: {str(exc)[:80]}")
        else:
            check(False, "card без файла принята")

        # 6. Чужой id в карте — RegistryError (карта head.json для list).
        foreign = copy.deepcopy(extra[1])
        foreign["body"]["card"] = "lab/tools/cards/head.json"
        foreign["body"]["card_sha256"] = "sha256:" + hashlib.sha256(
            (ROOT / "lab" / "tools" / "cards" / "head.json").read_bytes()
        ).hexdigest()
        foreign["seq"] = seq
        foreign["prev"] = "sha256:" + hashlib.sha256(last).hexdigest()
        foreign_line = rs.canonical(foreign)
        try:
            rs.derive(rows, mirror_events((foreign_line, foreign)), snapshot_digest, policy_digest)
        except rs.RegistryError as exc:
            check("id" in str(exc), f"чужая карта отвергнута: {str(exc)[:80]}")
        else:
            check(False, "карта с чужим id принята")

        # 7. Tamper файла карты красит check_files (расхождение реестр<->карта).
        card_mirror = mirror / "lab" / "tools" / "cards" / "list.json"
        data = card_mirror.read_bytes()
        card_mirror.write_bytes(data.replace(b"directory_read", b"directory_reaX", 1))
        problems = rs.check_files()
        check(any("card" in problem for problem in problems),
              f"tamper карты красит check_files: {problems[:1]}")
        card_mirror.write_bytes(data)

        # 8. head-карта из candidate-события не ломается; на зеркале --check чист
        #    (list имеет валидную карту с дайджестом).
        problems = rs.check_files()
        check(problems == [], f"зеркало согласовано после отката tamper: {problems[:2]}")

        # 9. authorize(list) — S13_TOOL_INACTIVE (quarantined), даже с привязанной картой.
        ok, message = rs.authorize_state(state, "list")
        check(not ok and "S13_TOOL_INACTIVE" in message,
              f"authorize(list) остаётся S13: {message}")

    # 10. Живое дерево: --check rc=0 с привязанной картой.
    done = subprocess.run([sys.executable, str(ROOT / "bin" / "registry_state.py"), "--check"],
                          capture_output=True, text=True, encoding="utf-8", timeout=120)
    check(done.returncode == 0 and "[ok]" in done.stdout,
          f"живое дерево --check rc={done.returncode}: {done.stdout.strip()[:80] or done.stderr[:80]}")

    for flag, message in RESULTS:
        print(f"[{'ok' if flag else 'FAIL'}] {message}")
    failed = sum(1 for flag, _ in RESULTS if not flag)
    print(f"проверок: {len(RESULTS)}; провалов: {failed}")
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
