"""Read-only правовой адаптер herness.provider.v1.

Переиспользует пинованные части `parts/nomos` (Registry.load, compat.check_modules)
и `parts/lexspec` (lexcheck.analyze_file) без копирования их кода. Ничего не пишет,
не запускает shell/сеть, не вызывает LLM. Все отказы — fail-closed; `not_claimed`
обязателен в каждом ответе. Это структурная проверка объявленных атомов, не
юридическая сила и не полнота корпуса.
"""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path
from typing import Any

from .errors import LawError, ProviderError

PROVIDER_NOT_CLAIMED = [
    "legal validity, correctness or fitness for any jurisdiction",
    "completeness of any law corpus (absence of a finding is not absence of a conflict)",
    "cross-jurisdiction equivalence",
    "authority/adoption (who may enact or change law; nomos NC-13)",
    "transitivity beyond adjacent nomos layers (NC-14)",
    "semantic obligations, sanctions, courts, politics, due process",
    "production readiness, G1/owner acceptance, GAS/GOS compatibility certification",
]
STACKS_SCHEMA = "herness.law-stacks.v1"
DIGEST_SCHEMA = "herness.law-stack.v1"


def _canonical(value: Any) -> bytes:
    return json.dumps(value, ensure_ascii=False, sort_keys=True,
                      separators=(",", ":")).encode("utf-8")


def _sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


class LawEvaluator:
    def __init__(self, parts_root: str | Path, stacks_path: str | Path,
                 lexspec_root: str | Path | None = None):
        self.parts_root = Path(parts_root).resolve()
        self.stacks_path = Path(stacks_path).resolve()
        self._lexspec_root_override = Path(lexspec_root).resolve() if lexspec_root else None
        self._nomos = None
        self._lexcheck = None
        self._cache: dict[str, dict] = {}
        self._registry = None
        self._load_parts()
        self._load_stacks()

    def _load_parts(self) -> None:
        manifest_path = self.parts_root / "MANIFEST.json"
        try:
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        except (OSError, ValueError) as error:
            raise LawError(f"parts/MANIFEST.json не читается: {type(error).__name__}") from error
        parts = {item.get("name"): item for item in manifest.get("parts", [])
                 if isinstance(item, dict)}
        self.pins = {}
        for name in ("nomos", "lexspec"):
            item = parts.get(name) or {}
            self.pins[name] = {"commit": item.get("commit"), "readiness": item.get("readiness", [])}
            if not self.pins[name]["commit"]:
                raise LawError(f"parts/MANIFEST.json: нет pinned commit для {name}")
        # Импорт pinned parts без записи .pyc в репозиторий.
        sys.dont_write_bytecode = True
        nomos_src = self.parts_root / "nomos" / "src"
        lex_tools = self.parts_root / "lexspec" / "tools"
        if not (nomos_src / "nomos" / "__init__.py").is_file():
            raise LawError("parts/nomos не найден или не распакован")
        if not (lex_tools / "lexcheck.py").is_file():
            raise LawError("parts/lexspec/tools/lexcheck.py не найден")
        for path in (str(nomos_src), str(lex_tools)):
            if path not in sys.path:
                sys.path.insert(0, path)
        try:
            import nomos  # type: ignore
            from nomos import compat  # type: ignore
            from nomos import stack as stack_mod  # type: ignore
            from nomos.store import Registry  # type: ignore
            import lexcheck  # type: ignore
        except Exception as error:
            raise LawError(f"pinned parts import failed: {type(error).__name__}: {error}") from error
        self._nomos = nomos
        self._compat = compat
        self._stack = stack_mod
        self._Registry = Registry
        self._lexcheck = lexcheck
        self._lexspec_root = self._lexspec_root_override or (self.parts_root / "lexspec")
        self.nomos_version = getattr(nomos, "__version__", "unknown")
        self.lexspec_version = getattr(lexcheck, "SCHEMA_VERSION", "unknown")

    def _load_stacks(self) -> None:
        try:
            raw = json.loads(self.stacks_path.read_text(encoding="utf-8"))
        except (OSError, ValueError) as error:
            raise LawError(f"stacks.json не читается: {type(error).__name__}") from error
        if not isinstance(raw, dict) or raw.get("schema") != STACKS_SCHEMA:
            raise LawError("stacks.json: неверная схема")
        stacks = raw.get("stacks")
        if not isinstance(stacks, list) or not stacks:
            raise LawError("stacks.json: нет stacks")
        self.stacks: dict[str, dict] = {}
        for item in stacks:
            if not isinstance(item, dict):
                raise LawError("stacks.json: элемент не объект")
            sid = item.get("id")
            if not isinstance(sid, str) or not sid or sid in self.stacks:
                raise LawError("stacks.json: id отсутствует/дублируется")
            cell_id = item.get("cell_id")
            if not isinstance(cell_id, str) or not cell_id:
                raise LawError(f"{sid}: нет cell_id")
            nomos = item.get("nomos")
            lexspec = item.get("lexspec")
            if not isinstance(nomos, dict) or not isinstance(lexspec, dict):
                raise LawError(f"{sid}: нужны nomos и lexspec")
            modules = nomos.get("modules")
            if not isinstance(modules, list) or not modules or not all(isinstance(m, str) for m in modules):
                raise LawError(f"{sid}: nomos.modules должен быть непустым списком строк")
            statement = lexspec.get("statement")
            if not isinstance(statement, str) or not statement:
                raise LawError(f"{sid}: lexspec.statement обязателен")
            actions = item.get("allowed_actions")
            resources = item.get("resources")
            liveness = item.get("liveness", [])
            for name, value in (("allowed_actions", actions), ("resources", resources), ("liveness", liveness)):
                if not isinstance(value, list) or not all(isinstance(x, str) for x in value):
                    raise LawError(f"{sid}: {name} должен быть списком строк")
            # Путь к lexspec-стейтменту: только внутри pinned parts/lexspec.
            statement_path = (self._lexspec_root / statement).resolve()
            try:
                statement_path.relative_to(self._lexspec_root.resolve())
            except ValueError as error:
                raise LawError(f"{sid}: lexspec.statement вне parts/lexspec") from error
            if not statement_path.is_file():
                raise LawError(f"{sid}: lexspec.statement не найден: {statement}")
            self.stacks[sid] = {
                "id": sid, "cell_id": cell_id,
                "nomos": {"modules": list(modules), "origin": nomos.get("origin")},
                "lexspec": {"statement": statement, "statement_sha256": _sha256_bytes(statement_path.read_bytes())},
                "allowed_actions": list(actions), "resources": list(resources),
                "liveness": list(liveness),
            }
        for sid, stack in self.stacks.items():
            stack["digest"] = self._digest(stack)

    def _digest(self, stack: dict) -> str:
        payload = {
            "schema": DIGEST_SCHEMA,
            "cell_id": stack["cell_id"],
            "nomos": {
                "modules": sorted(stack["nomos"]["modules"]),
                "origin": stack["nomos"]["origin"],
                "commit": self.pins["nomos"]["commit"],
            },
            "lexspec": {
                "statement": stack["lexspec"]["statement"],
                "statement_sha256": stack["lexspec"]["statement_sha256"],
                "commit": self.pins["lexspec"]["commit"],
            },
            "allowed_actions": sorted(stack["allowed_actions"]),
            "resources": sorted(stack["resources"]),
            "liveness": sorted(stack["liveness"]),
        }
        return "sha256:" + _sha256_bytes(_canonical(payload))

    def stack_digest(self, stack_id: str) -> str:
        stack = self.stacks.get(stack_id)
        if not stack:
            raise ProviderError(f"law stack не найден: {stack_id}", "UNKNOWN_LAW_STACK", 404)
        return stack["digest"]

    def _registry_load(self):
        if self._registry is None:
            self._registry = self._Registry.load(validate=False)
        return self._registry

    def _merge_not_claimed(self, nomos_nc: Any, lex_nc: Any) -> list[Any]:
        out = list(PROVIDER_NOT_CLAIMED)
        for extra in (nomos_nc, lex_nc):
            if isinstance(extra, list):
                for item in extra:
                    if item not in out:
                        out.append(item)
        return out

    def evaluate(self, stack_id: str) -> dict:
        if stack_id in self._cache:
            return self._cache[stack_id]
        stack = self.stacks.get(stack_id)
        if not stack:
            raise ProviderError(f"law stack не найден: {stack_id}", "UNKNOWN_LAW_STACK", 404)
        codes: list[str] = []
        reasons: list[str] = []

        def refuse(code: str, reason: str) -> None:
            if code not in codes:
                codes.append(code)
            reasons.append(reason)

        # --- nomos: pinned chain/compat (только объявленные модули) ---
        registry = self._registry_load()
        missing = [mid for mid in stack["nomos"]["modules"] if registry.get(mid) is None]
        nomos_summary: dict[str, Any] = {
            "engine": "nomos", "version": self.nomos_version,
            "commit": self.pins["nomos"]["commit"],
            "modules": stack["nomos"]["modules"], "origin": stack["nomos"]["origin"],
            "verdict": "CONFLICT" if missing else "COMPATIBLE",
            "counts": {}, "gaps": [], "findings": [],
        }
        if missing:
            nomos_summary["missing_modules"] = missing
            refuse("UNKNOWN_MODULE", f"nomos: модули не найдены: {', '.join(missing)}")
            nomos_nc = []
        else:
            try:
                stack_raw = {
                    "id": stack_id,
                    "modules": stack["nomos"]["modules"],
                    "origin": stack["nomos"]["origin"] or {"policy": "single_order"},
                }
                report, lock = self._stack.check_stack(stack_raw, registry)
            except Exception as error:
                raise LawError(f"nomos check failed: {type(error).__name__}") from error
            verdict = report.get("verdict", "UNDETERMINED")
            gaps = report.get("gaps", [])
            nomos_summary.update({
                "verdict": verdict, "counts": report.get("counts", {}),
                "gaps": gaps, "findings": report.get("findings", []),
                "assembly": report.get("assembly"),
                "stack": report.get("stack"),
                "registry_digest": report.get("registry_digest"),
                "lock_report_sha256": lock.get("report_sha256"),
            })
            nomos_nc = report.get("not_claimed", [])
            if verdict == "CONFLICT":
                refuse("LAW_CONFLICT", "nomos: CONFLICT — неприменимое противоречие; fail-closed")
            elif verdict == "UNDETERMINED":
                refuse("LAW_UNDETERMINED", "nomos: UNDETERMINED — недостаточно оснований; fail-closed")
            elif verdict not in ("COMPATIBLE", "RESOLVED"):
                refuse("LAW_UNDETERMINED", f"nomos: неизвестный вердикт {verdict}; fail-closed")
            if gaps:
                refuse("UNCOVERED-ATOM", f"nomos: {len(gaps)} gap(s) (непокрытые/процедурные пробелы); fail-closed")

        # --- lexspec: pinned anchor/refusal checker ---
        lexspec_summary: dict[str, Any] = {
            "engine": "lexspec", "version": self.lexspec_version,
            "commit": self.pins["lexspec"]["commit"],
            "statement": stack["lexspec"]["statement"],
            "statement_sha256": stack["lexspec"]["statement_sha256"],
            "verdict": "UNDETERMINED", "coverage": 0.0, "atoms": {},
            "findings": [],
        }
        lex_nc = []
        try:
            statement_path = self._lexspec_root / stack["lexspec"]["statement"]
            report = self._lexcheck.analyze_file(statement_path, root=self._lexspec_root)
        except Exception as error:
            refuse("LEXSPEC_UNAVAILABLE", f"lexspec: проверка не выполнена: {type(error).__name__}")
        else:
            verdict = report.get("verdict", "UNDETERMINED")
            findings = report.get("findings", [])
            lexspec_summary.update({
                "verdict": verdict, "coverage": report.get("coverage"),
                "atoms": report.get("atoms", {}), "findings": findings,
                "checks": report.get("checks", {}),
            })
            lex_nc = report.get("not_claimed", [])
            if verdict == "REFUSED":
                codes_inline = [f.get("code") for f in findings if isinstance(f, dict) and f.get("code")]
                lexspec_summary["refusal_codes"] = codes_inline[:20]
                refuse("LEXSPEC_REFUSED", "lexspec: REFUSED (" + ", ".join(codes_inline[:5]) + "); fail-closed")
            elif verdict == "CHECKED":
                refuse("UNCOVERED-ATOM", "lexspec: CHECKED — есть открытый атом/escape, не полностью анкерован; fail-closed")
            elif verdict != "CHECKED_ANCHORED":
                refuse("LEXSPEC_UNDETERMINED", f"lexspec: неизвестный вердикт {verdict}; fail-closed")
        if stack["liveness"]:
            # Наличие liveness-атомов не allow/deny; конкретное действие отказывается ниже.
            lexspec_summary["liveness"] = stack["liveness"]

        result = {
            "stack_id": stack_id,
            "cell_id": stack["cell_id"],
            "law_stack_digest": stack["digest"],
            "allowed_actions": stack["allowed_actions"],
            "resources": stack["resources"],
            "liveness": stack["liveness"],
            "nomos": nomos_summary,
            "lexspec": lexspec_summary,
            "refusal_codes": codes,
            "reasons": reasons,
            "allow": not codes,
            "not_claimed": self._merge_not_claimed(nomos_nc, lex_nc),
            "pinned_parts": self.pins,
            "read_only": True,
        }
        self._cache[stack_id] = result
        return result

    def policy(self, stack_id: str, subject: str, action: str, resource: str) -> dict:
        base = self.evaluate(stack_id)
        codes = list(base["refusal_codes"])
        reasons = list(base["reasons"])
        if action in base["liveness"]:
            if "NOT-TRANSLATABLE-LIVENESS" not in codes:
                codes.append("NOT-TRANSLATABLE-LIVENESS")
            reasons.append("положительная обязанность/liveness не переводится в allow/deny; отказ")
        if action not in base["allowed_actions"]:
            if "ACTION_NOT_ALLOWED" not in codes:
                codes.append("ACTION_NOT_ALLOWED")
            reasons.append(f"action {action!r} не объявлен в law stack")
        if resource not in base["resources"]:
            if "RESOURCE_NOT_ALLOWED" not in codes:
                codes.append("RESOURCE_NOT_ALLOWED")
            reasons.append(f"resource {resource!r} не объявлен в law stack")
        decision = "allow" if not codes else "deny"
        if not codes:
            reasons.append("nomos и lexspec прошли; action/resource объявлены; dry-run, read-only")
        payload = {
            "schema": "herness.policy-result.v1",
            "cell_id": base["cell_id"], "subject": subject, "action": action,
            "resource": resource, "law_stack_digest": base["law_stack_digest"],
            "decision": decision, "refusal_codes": codes,
            "law_verdict": base["nomos"]["verdict"],
            "lexspec_verdict": base["lexspec"]["verdict"],
        }
        policy_digest = "sha256:" + _sha256_bytes(_canonical(payload))
        return {
            "schema": "herness.policy-result.v1",
            "decision": decision,
            "reasons": reasons,
            "refusal_codes": codes,
            "law_stack_digest": base["law_stack_digest"],
            "policy_digest": policy_digest,
            "law_verdict": base["nomos"]["verdict"],
            "lexspec_verdict": base["lexspec"]["verdict"],
            "nomos": {"verdict": base["nomos"]["verdict"], "counts": base["nomos"]["counts"]},
            "lexspec": {"verdict": base["lexspec"]["verdict"], "coverage": base["lexspec"]["coverage"]},
            "not_claimed": base["not_claimed"],
            "pinned_parts": base["pinned_parts"],
            "dry_run": True,
            "read_only": True,
        }

    def bridge(self, self_stack_id: str, peer_stack_id: str, actions: list[str],
               resources: list[str]) -> dict:
        self_base = self.evaluate(self_stack_id)
        peer_base = self.evaluate(peer_stack_id)
        codes: list[str] = []
        reasons: list[str] = []

        def add(code: str, reason: str) -> None:
            if code not in codes:
                codes.append(code)
            reasons.append(reason)

        for base in (self_base, peer_base):
            for code in base["refusal_codes"]:
                add(code, f"{base['stack_id']}: {code}")
            for reason in base["reasons"]:
                reasons.append(f"{base['stack_id']}: {reason}")
        for action in actions:
            if action in self_base["liveness"] or action in peer_base["liveness"]:
                add("NOT-TRANSLATABLE-LIVENESS", f"liveness action {action!r} не переводится в мост")
            if action not in self_base["allowed_actions"] or action not in peer_base["allowed_actions"]:
                add("BRIDGE_NOT_COMPATIBLE", f"action {action!r} не разрешён обеими сторонами")
        for resource in resources:
            if resource not in self_base["resources"] or resource not in peer_base["resources"]:
                add("BRIDGE_NOT_COMPATIBLE", f"resource {resource!r} не разрешён обеими сторонами")
        decision = "allow" if not codes else "deny"
        if not codes:
            reasons.append("оба law stack прошли; A_peer ⊆ G_self по объявленным action/resource; мост НЕ открыт (dry-run)")
        payload = {
            "schema": "herness.bridge-result.v1",
            "self_cell": self_base["cell_id"], "peer_cell": peer_base["cell_id"],
            "actions": sorted(actions), "resources": sorted(resources),
            "law_stack_digest": self_base["law_stack_digest"],
            "peer_law_stack_digest": peer_base["law_stack_digest"],
            "decision": decision, "refusal_codes": codes,
        }
        policy_digest = "sha256:" + _sha256_bytes(_canonical(payload))
        return {
            "schema": "herness.bridge-check.v1",
            "decision": decision,
            "reasons": reasons,
            "refusal_codes": codes,
            "bridge_id": "pending",
            "created": False,
            "opened": False,
            "law_stack_digest": self_base["law_stack_digest"],
            "peer_law_stack_digest": peer_base["law_stack_digest"],
            "policy_digest": policy_digest,
            "not_claimed": self._merge_not_claimed(
                self_base["not_claimed"], peer_base["not_claimed"]),
            "pinned_parts": self_base["pinned_parts"],
            "dry_run": True,
            "read_only": True,
        }
