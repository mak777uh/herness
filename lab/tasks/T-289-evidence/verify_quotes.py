"""T-289 independent source/line/quote verification for U01/U05 against frozen T-288 snapshot (hashes match current files)."""
import json
from pathlib import Path

ROOT = Path(r"C:\111\herness")
EV = Path(__file__).resolve().parent
EV.mkdir(parents=True, exist_ok=True)


def lines(path):
    return (ROOT / path).read_text(encoding="utf-8").splitlines()


checks = []


def check(label, path, lineno, quote):
    arr = lines(path)
    line = arr[lineno - 1] if 0 < lineno <= len(arr) else ""
    parts = [x.strip() for x in quote.split("…") if x.strip()]
    ok = bool(parts) and all(p in line for p in parts)
    checks.append({"id": label, "ok": ok, "line": lineno, "source_line": line[:220], "quote_parts": parts})
    print(label, ok, "line", lineno, "parts", len(parts), "source", line[:120])


for n, q in [
    (125, "Сообщение уходит агенту; простое сообщение получает обычный текстовый ответ"),
    (126, "Агент читает, перечисляет и ищет файлы в комнате"),
    (127, "Блокировка или сбой показываются понятным текстом"),
    (128, "Комната и ядро поднимаются заранее"),
    (129, "Одна колонка чата, роли «Вы» и «herness»"),
    (162, "Базовый вертикальный срез работает: тёплый чат, чтение и поиск файлов, настольный клиент и релизы."),
    (162, "Открыты полный прогон стабильности и оптимальности"),
]:
    check("U01 README:" + str(n), "README.md", n, q)

for n, q in [
    (136, "rescue-agent запущен с очищенным env (без HERNESS_*/провайдерских ключей): rc=0, `model_used=false`, `network_used=false`"),
    (138, "break-glass CLI без UI/комнаты/модели/сети: status, wrong auth rc=2, safe-mode-on, disable-all, restore-image, safe-mode-off"),
    (170, "добавлен host-level launcher foundation core/recovery_launcher.py + bin/recovery_launcher.py"),
    (172, "tests/t286_recovery_launcher_cases.py 18/18"),
]:
    check("U05 RECOVERY:" + str(n), "docs/RECOVERY.md", n, q)

arr = lines("docs/RECOVERY.md")
flat = " ".join(arr[144:146])
part = "Реальный launcher/safe-mode/UI-старт (L1/L2, автоматический выбор профиля, watchdog как Windows Task Scheduler/service) — не реализовано/не деплоилось в этом срезе"
norm = lambda s: " ".join(s.replace("**", "").split())
ok = norm(part) in norm(flat)
checks.append({"id": "U05 RECOVERY:145-146", "ok": ok, "line": 145, "source_line": flat[:220], "quote_parts": [part]})
print("U05 RECOVERY:145-146", ok)

line174 = arr[173]
parts174 = ["Остаётся (не закрыто):", "signed staged update/multi-version LKG", "immutable protected audit/trust boundary", "live QEMU/room fault injections", "active/G1/owner acceptance"]
ok174 = all(p in line174 for p in parts174)
checks.append({"id": "U05 RECOVERY:174", "ok": ok174, "line": 174, "source_line": line174[:220], "quote_parts": parts174})
print("U05 RECOVERY:174", ok174)
(EV / "quote-check.json").write_text(json.dumps(checks, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print("all", all(x["ok"] for x in checks))
