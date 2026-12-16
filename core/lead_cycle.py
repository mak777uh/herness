"""D-92/T-131: lead-cycle — общая проверка готовности в каждом цикле.

Только чтение/диагностика (deep-check может обновить readiness-штамп); отчёт
lab/ops/LEAD-CYCLE.md/.json. Никаких LLM, изменений root/UI/доски/агентов.
"""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class Check:
    id: str
    ok: bool
    severity: str = "fail"  # fail | warn | info
    detail: str = ""

    def as_dict(self) -> dict:
        return {"id": self.id, "ok": self.ok, "severity": self.severity, "detail": self.detail}


def summarize(checks: list[Check | dict]) -> dict:
    """Чистая сводка: fail-проверки делают цикл красным, warn — нет."""
    items = [c.as_dict() if isinstance(c, Check) else c for c in checks]
    failures = [c for c in items if c.get("severity") == "fail" and not c.get("ok")]
    warnings = [c for c in items if c.get("severity") == "warn" and not c.get("ok")]
    infos = [c for c in items if c.get("severity") == "info" and not c.get("ok")]
    return {
        "ok": not failures,
        "failures": failures,
        "warnings": warnings,
        "infos": infos,
        "total": len(items),
        "checks": items,
    }


def render_markdown(result: dict, generated_at: str, root: str, lab: str) -> str:
    status = "OK" if result["ok"] else "FAIL"
    lines = [
        "# LEAD-CYCLE — готовность herness",
        "",
        f"Сгенерировано: `{generated_at}` · root: `{root}` · lab: `{lab}`",
        "",
        f"**Итог: {status}** · проверок: {result['total']} · "
        f"fail: {len(result['failures'])} · warn: {len(result['warnings'])}",
        "",
        "## Проверки",
        "",
    ]
    for check in result["checks"]:
        mark = "ok" if check["ok"] else ("WARN" if check["severity"] == "warn" else "FAIL")
        detail = f" — {check['detail']}" if check["detail"] else ""
        lines.append(f"- [{mark}] `{check['id']}`{detail}")
    lines += [
        "",
        "## Что делать lead",
        "",
        "- Красный fail — разобрать, исправить/создать задачу; не выдавать готовность.",
        "- WARN — проверить в ближайшем цикле; UI без процесса/устаревший build — redeploy.",
        "- После изменений runtime — G1/G2/periodic; после UI — тесты и скриншот; после root/docs — rebuild.",
        "- Отчёт не заменяет CI/G1/G2/G3 и не является релизным гейтом.",
        "",
    ]
    return "\n".join(lines)
