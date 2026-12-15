"""D-96/task-83: herness.event.v1 — схема/редакция, спул, SQLite FTS5, tail/search/stats/why_slow,
zstd-ротация/rebuild, канареечные секреты не должны попасть ни в один файл."""
import json
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from bin import herness_logs as logs  # noqa: E402

CASES = []
CANARY = "CANARY_SECRET_PROMPT_9c41f2"
TRACE = "4bf92f3577b34da6a3ce929d0e0e4736"
RUN = "T-20261215T220000-abc12345"


def check(name, cond, detail=""):
    CASES.append((name, bool(cond), detail))


def _all_text(root: Path) -> str:
    chunks = []
    for path in root.rglob("*"):
        if path.is_file():
            try:
                chunks.append(path.read_text(encoding="utf-8", errors="replace"))
            except OSError:
                pass
    return "\n".join(chunks)


def main() -> int:
    old_env = {k: os.environ.get(k) for k in ("HERNESS_LOG_DIR", "HERNESS_LOGS_NO_DAEMON",
                                              "HERNESS_TRACE_ID", "HERNESS_RUN_ID")}
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        os.environ["HERNESS_LOG_DIR"] = str(root)
        os.environ["HERNESS_LOGS_NO_DAEMON"] = "1"
        os.environ["HERNESS_TRACE_ID"] = TRACE
        os.environ["HERNESS_RUN_ID"] = RUN
        try:
            # 1. строгая схема: хорошее событие и отказ на плохом
            good = logs.emit(component="ui", kind="ui", event="ui.ask.queued", msg="ask queued",
                             boundary="ui->worker", duration_ms=0, trace_id=TRACE,
                             run_id=RUN, cell_id="main", task="adhoc")
            check("валидное событие записано", good is not None and good["schema"] == "herness.event.v1")
            bad_schema = dict(good or {})
            bad_schema["schema"] = "other"
            check("неверная schema отвергается", bool(logs.validate_event(bad_schema)))
            bad_forbidden = dict(good or {})
            bad_forbidden["attrs"] = {"prompt": CANARY}
            check("запрещённое поле в attrs отвергается", bool(logs.validate_event(bad_forbidden)))
            bad_msg = dict(good or {})
            bad_msg["msg"] = CANARY
            check("нестатический msg отвергается", bool(logs.validate_event(bad_msg)))

            # 2. canary-проба: секрет не попадает в спул/индекс/вывод, счётчик drop есть
            probe = logs.emit(component="ui", kind="ui", event="ui.ask.send_attempt",
                              msg="ui send attempt", boundary="ui->worker", trace_id=TRACE,
                              run_id=RUN, probe={"prompt": CANARY, "answer": CANARY})
            check("canary-событие отброшено", probe is None)
            check("canary отсутствует во всех файлах", CANARY not in _all_text(root))
            check("drop-счётчик записан", (root / "spool").rglob("_drops.jsonl") and
                  any((root / "spool").rglob("_drops.jsonl")))

            # 3. события стадий и поиск/хвост/агрегаты/why_slow
            logs.emit(component="worker", kind="worker", event="worker.job.start",
                      msg="worker started", boundary="worker->host", trace_id=TRACE,
                      run_id=RUN, task="adhoc", duration_ms=0)
            logs.emit(component="warm", kind="warm", event="warm.ensure", msg="warm ensure",
                      boundary="host->qemu", trace_id=TRACE, run_id=RUN, duration_ms=4100,
                      attrs={"boot_ms": 4100})
            logs.emit(component="host", kind="run", event="accept.preflight",
                      msg="preflight check", boundary="worker->host", trace_id=TRACE,
                      run_id=RUN, duration_ms=1500, outcome="ok")
            logs.emit(component="host", kind="run", event="accept.run.end",
                      msg="run finished", boundary="worker->host", trace_id=TRACE,
                      run_id=RUN, duration_ms=2500, outcome="ok", attrs={"provider_ms": 1350})
            logs.emit(component="bridge", kind="provider", event="bridge.http.end",
                      msg="bridge request finished", boundary="bridge->provider",
                      trace_id=TRACE, run_id=RUN, duration_ms=1350, outcome="timeout",
                      error_code="BRIDGE_HTTP_TIMEOUT",
                      attrs={"provider": "bailian", "model": "deepseek-v4.1-flash",
                             "http_status": 200, "usage": {"output_tokens": 38,
                                                           "reasoning_tokens": 28}})
            logs.emit(component="ui", kind="ui", event="ui.ask.finish", msg="ask finish",
                      boundary="ui->worker", trace_id=TRACE, run_id=RUN, duration_ms=20)
            idx = logs.index_pending(root)
            check("индекс строит события", idx["inserted"] >= 6, idx)
            tail = logs.tail(root, run_id=RUN, limit=10)
            check("tail отдаёт события по run", len(tail) >= 6 and all(e["run_id"] == RUN for e in tail))
            found = logs.search(root, q="timeout", run_id=RUN)
            check("FTS5 search находит timeout", found["count"] >= 1, found.get("count"))
            stats = logs.stats(root, group_by="component", metric="p95_ms")
            check("stats считает группы и помечает approx", bool(stats["groups"]) and stats["quantile_approx"] is True)
            slow = logs.why_slow(root, trace_id=TRACE)
            check("why_slow видит доминирующую стадию и missing", slow["dominant"] is not None
                  and slow["duration_sum_ms"] > 0 and "ui.ask.send_attempt" in slow["missing_stages"])
            check("why_slow не содержит canary", CANARY not in json.dumps(slow, ensure_ascii=False))

            # 4. zstd-ротация + rebuild (индекс — производная)
            rot = logs.rotate(root, max_bytes=1, max_age_sec=0)
            segs = [p for p in (root / "segments").rglob("*") if p.is_file() and p.name != "manifest.jsonl"]
            check("ротация создаёт сегмент(ы)", rot["segments"] >= 1 and bool(segs), rot)
            rebuilt = logs.rebuild(root)
            check("rebuild восстанавливает индекс из сегментов", rebuilt["inserted"] >= 6, rebuilt)
            found2 = logs.search(root, q="timeout", run_id=RUN)
            check("после rebuild поиск работает", found2["count"] >= 1)
            check("canary не появился после ротации/rebuild", CANARY not in _all_text(root))
            check("авто-индексатор отключается env", logs.ensure_indexer(root) is False)
        finally:
            for key, value in old_env.items():
                if value is None:
                    os.environ.pop(key, None)
                else:
                    os.environ[key] = value
    failed = sum(1 for _, ok, _ in CASES if not ok)
    for name, ok, detail in CASES:
        print(f"[{'ok' if ok else 'FAIL'}] {name}" + (f" :: {detail}" if not ok and detail else ""))
    print(f"\nлоги: {len(CASES) - failed}/{len(CASES)} ok; провалов: {failed}")
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
