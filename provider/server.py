"""HTTP-сайдкар herness.provider.v1 v0 (read-only, localhost).

Только чтение store/cells/stacks и pinned parts; никаких записей, shell, self-mod,
`/auth`, `/deed`-proof, `/run`. Аутентификация — owner-signed Ed25519 capability
(заголовок X-Herness-Capability для GET, поле capability для POST), не bearer и
не открытый `/auth`. Все ответы fail-closed; тела запросов не логируются.
"""
from __future__ import annotations

import base64
import json
import sys
import threading
import time
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import unquote, urlsplit

from . import __version__
from .crypto import (
    canonical_bytes, load_private_key, load_public_key, public_key_text, sign_object,
    verify_capability, key_to_hex,
)
from .errors import LawError, ProviderError
from .law import PROVIDER_NOT_CLAIMED, LawEvaluator

MAX_BODY = 65536
CELL_KINDS = ("citizen",)  # v0: одна ячейка-гражданин; союзы — будущее T-146.
CAPABILITY_HEADER = "X-Herness-Capability"


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _b64encode(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).decode("ascii").rstrip("=")


def _b64decode(text: str) -> bytes:
    if not isinstance(text, str) or len(text) > MAX_BODY:
        raise ProviderError("capability header слишком большой/не строка", "CAPABILITY_INVALID", 403)
    padded = text + "=" * ((4 - len(text) % 4) % 4)
    try:
        return base64.urlsafe_b64decode(padded.encode("ascii"))
    except Exception as error:
        raise ProviderError("capability header не base64url", "CAPABILITY_INVALID", 403) from error


class Provider:
    def __init__(self, cells_path: str | Path, stacks_path: str | Path,
                 owner_pub_path: str | Path, provider_key_path: str | Path,
                 parts_root: str | Path | None = None,
                 lexspec_root: str | Path | None = None):
        self.parts_root = Path(parts_root) if parts_root else Path(__file__).resolve().parents[1] / "parts"
        try:
            self.owner_public_key = load_public_key(Path(owner_pub_path).read_text(encoding="utf-8"))
            self.provider_private_key = load_private_key(Path(provider_key_path).read_text(encoding="utf-8"))
        except OSError as error:
            raise ProviderError(f"ключи провайдера/владельца не читаются: {type(error).__name__}", "BAD_KEY", 500) from error
        self.owner_pub_hex = key_to_hex(self.owner_public_key)
        self.provider_public_key = self.provider_private_key.public_key()
        self.node_id = public_key_text(self.provider_public_key)
        self.evaluator = LawEvaluator(self.parts_root, stacks_path, lexspec_root=lexspec_root)
        self.cells = self._load_cells(cells_path)
        self._manifest = sign_object(self._manifest_claims(), self.provider_private_key)
        self._cell_kind = "citizen"

    def _load_cells(self, cells_path: str | Path) -> dict[str, dict]:
        try:
            raw = json.loads(Path(cells_path).read_text(encoding="utf-8"))
        except (OSError, ValueError) as error:
            raise LawError(f"cells.json не читается: {type(error).__name__}") from error
        if not isinstance(raw, dict) or raw.get("schema") != "herness.cells.v1":
            raise LawError("cells.json: неверная схема")
        items = raw.get("cells")
        if not isinstance(items, list) or not items:
            raise LawError("cells.json: нет cells")
        cells: dict[str, dict] = {}
        for item in items:
            if not isinstance(item, dict):
                raise LawError("cells.json: элемент не объект")
            cid = item.get("id")
            if not isinstance(cid, str) or not cid or cid in cells:
                raise LawError("cells.json: id отсутствует/дублируется")
            if item.get("kind") not in CELL_KINDS:
                raise LawError(f"cells.json: {cid}: v0 поддерживает только kind=citizen; союзы — T-146")
            stack_id = item.get("law_stack_id")
            if not isinstance(stack_id, str) or stack_id not in self.evaluator.stacks:
                raise LawError(f"cells.json: {cid}: law_stack_id не найден")
            stack = self.evaluator.stacks[stack_id]
            if stack["cell_id"] != cid:
                raise LawError(f"cells.json: {cid}: law stack cell_id не совпадает")
            cells[cid] = {
                "id": cid, "kind": "citizen", "parent": None,
                "law_stack_id": stack_id,
                "law_stack_digest": stack["digest"],
                # owner_pub в паспорте — публичный; ключи не секретны.
                "owner_pub": "ed25519:" + self.owner_pub_hex,
                "capabilities": {"read": True, "write": False, "shell": False,
                                 "outbound_network": False, "self_mod": False},
                "union_layer": "future T-146; not implemented in v0",
                "not_claimed": list(PROVIDER_NOT_CLAIMED),
            }
        return cells

    def _manifest_claims(self) -> dict:
        self_pins = self.evaluator.pins
        return {
            "schema": "herness.provider.v1",
            "node_id": self.node_id,
            "owner_pub": "ed25519:" + self.owner_pub_hex,
            "provider_kind": "cell-law-provider",
            "version": __version__,
            "protocols": ["herness.provider.v1"],
            "capabilities": {
                "cells": list(CELL_KINDS),
                "actions": ["herness.cell.read", "herness.law.read",
                            "herness.policy.evaluate", "herness.bridge.check"],
                "writes": False, "shell": False, "outbound_network": False,
                "local_http": True, "self_mod": False,
                "union_types": False,
            },
            "law_profile": {
                "engine": "nomos+lexspec (pinned parts)",
                "readiness": "R1/R2; no R3-R5",
                "pinned": {name: info.get("commit") for name, info in self_pins.items()},
                "statement_root": ("custom-pilot" if self.evaluator._lexspec_root_override is not None
                                   else "pinned parts/lexspec"),
                "claims": ["anchored_atoms", "chain_compat", "fail_closed"],
                "not_claimed": list(PROVIDER_NOT_CLAIMED),
            },
            "endpoints": {
                "manifest": "/.well-known/herness-provider",
                "health": "/v1/health",
                "cells": "/v1/cells/{cell}",
                "law": "/v1/cells/{cell}/law",
                "policy": "/v1/policy/evaluate",
                "bridges": "/v1/bridges/check",
            },
            "auth": {
                "scheme": "herness.capability.v1",
                "owner_signature": "ed25519 (verified against owner_pub)",
                "trust": "owner-signed capability; no /auth, no bearer, no /deed proof, no /run",
                "capability_header": CAPABILITY_HEADER,
                "capability_in_body_for_post": True,
            },
            "limits": {"max_body_bytes": MAX_BODY, "localhost_only": True, "read_only": True},
            "not_supported": ["/auth", "/deed", "/run", "/v1/bridges/open",
                              "write", "shell", "network-outbound", "self-mod",
                              "law.adopt", "union layer (future T-146)"],
            "not_claimed": list(PROVIDER_NOT_CLAIMED),
            "trust": "self-asserted provider manifest signed by provider key; owner-signed capabilities required for protected reads",
        }

    def manifest(self) -> dict:
        return self._manifest

    def health(self) -> dict:
        claims = {
            "schema": "herness.health.v1",
            "status": "ok",
            "provider": "herness.provider.v1",
            "version": __version__,
            "node_id": self.node_id,
            "generated_at": _now_iso(),
            "cells": len(self.cells),
            "law_stacks": len(self.evaluator.stacks),
            "law_runtimes": {
                "nomos": self.evaluator.nomos_version,
                "lexspec": self.evaluator.lexspec_version,
                "pins": self.evaluator.pins,
            },
            "writes": False, "shell": False, "outbound_network": False,
            "self_mod": False, "read_only": True, "local_http": True,
            "not_claimed": list(PROVIDER_NOT_CLAIMED),
        }
        return sign_object(claims, self.provider_private_key)

    def _cell(self, cell_id: str) -> dict:
        cell = self.cells.get(cell_id)
        if not cell:
            raise ProviderError(f"cell не найден: {cell_id}", "UNKNOWN_CELL", 404)
        return cell

    def _decoded_header_capability(self, header: str | None) -> Any:
        if not header:
            raise ProviderError("нужен owner-signed capability", "CAPABILITY_REQUIRED", 403)
        try:
            return json.loads(_b64decode(header).decode("utf-8"))
        except ProviderError:
            raise
        except Exception as error:
            raise ProviderError("capability не JSON", "CAPABILITY_INVALID", 403) from error

    def _verify_cap(self, capability: Any, *, action: str, cell_id: str,
                    resource: str, law_stack_digest: str) -> dict:
        return verify_capability(
            capability, self.owner_public_key, owner_pub_hex=self.owner_pub_hex,
            node_id=self.node_id, action=action, cell_id=cell_id,
            resource=resource, law_stack_digest=law_stack_digest)

    def read_cell(self, cell_id: str, capability: Any) -> dict:
        cell = self._cell(cell_id)
        self._verify_cap(capability, action="herness.cell.read", cell_id=cell_id,
                         resource=f"cell:{cell_id}", law_stack_digest=cell["law_stack_digest"])
        return {
            "schema": "herness.cell.v1",
            "cell": cell,
            "read_only": True,
            "not_claimed": list(PROVIDER_NOT_CLAIMED),
        }

    def read_law(self, cell_id: str, capability: Any) -> dict:
        cell = self._cell(cell_id)
        self._verify_cap(capability, action="herness.law.read", cell_id=cell_id,
                         resource=f"law:{cell_id}", law_stack_digest=cell["law_stack_digest"])
        law = self.evaluator.evaluate(cell["law_stack_id"])
        return {
            "schema": "herness.law.v1",
            "cell_id": cell_id,
            "law": law,
            "read_only": True,
            "not_claimed": law["not_claimed"],
        }

    def _validate_body(self, body: Any, allowed: tuple[str, ...], required: tuple[str, ...]) -> None:
        if not isinstance(body, dict):
            raise ProviderError("тело запроса должно быть JSON-объектом", "BAD_REQUEST", 400)
        unknown = sorted(set(body) - set(allowed))
        if unknown:
            raise ProviderError("неизвестные поля запроса: " + ", ".join(unknown), "UNKNOWN_FIELD", 400)
        missing = [key for key in required if key not in body]
        if missing:
            raise ProviderError("недостающие поля: " + ", ".join(missing), "BAD_REQUEST", 400)

    def policy_evaluate(self, body: Any) -> dict:
        allowed = ("cell", "subject", "action", "resource", "law_stack_digest",
                   "capability", "dry_run")
        required = ("cell", "subject", "action", "resource", "law_stack_digest",
                    "capability", "dry_run")
        self._validate_body(body, allowed, required)
        if body.get("dry_run") is not True:
            raise ProviderError("policy.evaluate — только dry_run:true; write-исполнение не поддерживается",
                                "DRY_RUN_REQUIRED", 400)
        cell_id = body["cell"]
        cell = self._cell(cell_id)
        if body["law_stack_digest"] != cell["law_stack_digest"]:
            raise ProviderError("law_stack_digest не совпадает с текущим law stack",
                                "LAW_DIGEST_MISMATCH", 403)
        cap = body["capability"]
        self._verify_cap(cap, action="herness.policy.evaluate", cell_id=cell_id,
                         resource=body["resource"], law_stack_digest=cell["law_stack_digest"])
        if not isinstance(body["subject"], str) or not body["subject"] or cap.get("subject") != body["subject"]:
            raise ProviderError("subject не совпадает с capability.subject", "CAPABILITY_SCOPE", 403)
        if not isinstance(body["action"], str) or not body["action"]:
            raise ProviderError("action обязателен", "BAD_REQUEST", 400)
        if not isinstance(body["resource"], str) or not body["resource"]:
            raise ProviderError("resource обязателен", "BAD_REQUEST", 400)
        result = self.evaluator.policy(cell["law_stack_id"], body["subject"],
                                       body["action"], body["resource"])
        result["capability_verified"] = True
        return result

    def bridges_check(self, body: Any) -> tuple[dict, int]:
        allowed = ("cell", "peer", "actions", "resources", "law_stack_digest",
                   "peer_law_stack_digest", "capability", "dry_run")
        required = ("cell", "peer", "actions", "resources", "law_stack_digest", "capability")
        self._validate_body(body, allowed, required)
        if body.get("dry_run", True) is not True:
            raise ProviderError("bridges.check — dry-run; открытие моста не поддерживается",
                                "BRIDGE_OPEN_NOT_SUPPORTED", 400)
        self_id, peer_id = body["cell"], body["peer"]
        self_cell = self._cell(self_id)
        peer_cell = self._cell(peer_id)
        if body["law_stack_digest"] != self_cell["law_stack_digest"]:
            raise ProviderError("law_stack_digest не совпадает с law stack self",
                                "LAW_DIGEST_MISMATCH", 403)
        if body.get("peer_law_stack_digest") is not None and body["peer_law_stack_digest"] != peer_cell["law_stack_digest"]:
            raise ProviderError("peer_law_stack_digest не совпадает", "LAW_DIGEST_MISMATCH", 403)
        actions, resources = body["actions"], body["resources"]
        for name, value in (("actions", actions), ("resources", resources)):
            if not isinstance(value, list) or not value or not all(isinstance(x, str) and x for x in value):
                raise ProviderError(f"{name}: непустой список строк", "BAD_REQUEST", 400)
        self._verify_cap(body["capability"], action="herness.bridge.check", cell_id=self_id,
                         resource=f"bridge:{self_id}->{peer_id}",
                         law_stack_digest=self_cell["law_stack_digest"])
        result = self.evaluator.bridge(self_cell["law_stack_id"], peer_cell["law_stack_id"],
                                       actions, resources)
        result["self_cell"] = self_id
        result["peer"] = peer_id
        result["capability_verified"] = True
        return result, (200 if result["decision"] == "allow" else 403)


class ProviderHTTPServer(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = True

    def __init__(self, address, provider: Provider):
        self.provider = provider
        super().__init__(address, _make_handler(provider))


def _make_handler(provider: Provider):
    class Handler(BaseHTTPRequestHandler):
        server_version = "herness-provider"
        sys_version = ""

        def log_message(self, fmt, *args):  # noqa: A003 - no access logs/body/prompt/secrets
            return

        def _send(self, status: int, payload: dict) -> None:
            data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Cache-Control", "no-store")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def _error(self, error: ProviderError) -> None:
            self._send(error.status, {"error": error.code, "message": str(error),
                                      "read_only": True})

        def _cap_header(self) -> Any:
            return provider._decoded_header_capability(self.headers.get(CAPABILITY_HEADER))

        def _body(self) -> Any:
            try:
                length = int(self.headers.get("Content-Length", "0"))
            except ValueError as error:
                raise ProviderError("Content-Length не число", "BAD_REQUEST", 400) from error
            if length < 0:
                raise ProviderError("Content-Length отрицательный", "BAD_REQUEST", 400)
            if length > MAX_BODY:
                raise ProviderError("тело запроса слишком большое", "PAYLOAD_TOO_LARGE", 413)
            raw = self.rfile.read(length)
            if not raw:
                raise ProviderError("пустое тело запроса", "BAD_REQUEST", 400)
            try:
                return json.loads(raw.decode("utf-8"))
            except (ValueError, UnicodeDecodeError) as error:
                raise ProviderError("тело не JSON", "BAD_REQUEST", 400) from error

        def do_GET(self):  # noqa: N802
            path = unquote(urlsplit(self.path).path)
            try:
                if path == "/.well-known/herness-provider":
                    self._send(200, provider.manifest())
                    return
                if path == "/v1/health":
                    self._send(200, provider.health())
                    return
                if path.startswith("/v1/cells/"):
                    rest = path[len("/v1/cells/"):]
                    if rest.endswith("/law"):
                        cell_id = rest[:-4]
                        cap = self._cap_header()
                        self._send(200, provider.read_law(cell_id, cap))
                        return
                    if "/" not in rest and rest:
                        cap = self._cap_header()
                        self._send(200, provider.read_cell(rest, cap))
                        return
                if path in ("/v1/policy/evaluate", "/v1/bridges/check"):
                    raise ProviderError("метод GET не поддерживается; нужен POST", "METHOD_NOT_ALLOWED", 405)
                raise ProviderError("not found (v0: only manifest/health/cells/law/policy/bridges; no /auth,/deed,/run)",
                                    "NOT_FOUND", 404)
            except ProviderError as error:
                self._error(error)
            except Exception:  # noqa: BLE001 — без тел/секретов
                self._send(500, {"error": "INTERNAL", "read_only": True})

        def do_POST(self):  # noqa: N802
            path = unquote(urlsplit(self.path).path)
            try:
                if path == "/v1/policy/evaluate":
                    body = self._body()
                    self._send(200, provider.policy_evaluate(body))
                    return
                if path == "/v1/bridges/check":
                    body = self._body()
                    result, status = provider.bridges_check(body)
                    self._send(status, result)
                    return
                if path.startswith("/v1/cells/") or path in ("/v1/cells", "/auth", "/deed", "/run"):
                    raise ProviderError("v0 read-only: операции записи/исполнения/auth не поддерживаются",
                                        "NOT_SUPPORTED", 404)
                raise ProviderError("not found", "NOT_FOUND", 404)
            except ProviderError as error:
                self._error(error)
            except Exception:  # noqa: BLE001
                self._send(500, {"error": "INTERNAL", "read_only": True})

        def do_PUT(self):  # noqa: N802
            self._send(405, {"error": "METHOD_NOT_ALLOWED", "read_only": True})

        def do_DELETE(self):  # noqa: N802
            self._send(405, {"error": "METHOD_NOT_ALLOWED", "read_only": True})

    return Handler


def create_provider_server(cells_path: str | Path, stacks_path: str | Path,
                           owner_pub_path: str | Path, provider_key_path: str | Path,
                           *, parts_root: str | Path | None = None,
                           lexspec_root: str | Path | None = None,
                           host: str = "127.0.0.1", port: int = 0) -> ProviderHTTPServer:
    if host not in ("127.0.0.1", "localhost", "::1"):
        raise ProviderError("v0 слушает только loopback (без внешней сети)", "HOST_NOT_LOOPBACK", 400)
    provider = Provider(cells_path, stacks_path, owner_pub_path, provider_key_path,
                        parts_root=parts_root, lexspec_root=lexspec_root)
    return ProviderHTTPServer((host, int(port)), provider)
