"""T-143: CLI нашего независимого verifier GAS-совместимых fixtures.

    python bin/gas_compat_verify.py --fixtures compat/gas/fixtures

Проверяет GAS manifest/capability/task/deed и herness provider fixtures.
Не импортирует/не копирует gnu.*; внешняя двусторонняя проверка — в
tests/gas_compat_cases.py при локальном pinned checkout. Не сертификация.
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
sys.dont_write_bytecode = True

from compat.gas.verify import (  # noqa: E402
    load_public_b64, verify_capability, verify_deed, verify_manifest, verify_task,
)
from provider.crypto import (  # noqa: E402
    load_public_key, verify_capability as verify_herness_cap, verify_object,
)


def verify(fixtures: Path) -> dict:
    gas = fixtures / "gas"
    keys = fixtures / "keys"
    manifest = json.loads((gas / "manifest.json").read_text(encoding="utf-8"))
    capability = json.loads((gas / "capability.json").read_text(encoding="utf-8"))
    task = json.loads((gas / "task.json").read_text(encoding="utf-8"))
    deed = json.loads((gas / "deed.json").read_text(encoding="utf-8"))
    node = load_public_b64((keys / "node.pub").read_text())
    owner = load_public_b64((keys / "owner.pub").read_text())
    executor = load_public_b64((keys / "executor.pub").read_text())
    result = {
        "manifest": verify_manifest(manifest, node),
        "capability": verify_capability(capability, owner),
        "deed": verify_deed(deed, executor, capability=capability,
                            input_text=(gas / "deed-input.txt").read_text(encoding="utf-8"),
                            output_text=(gas / "deed-output.txt").read_text(encoding="utf-8")),
        "task": verify_task(task, capability=capability),
    }
    herness_ok = None
    if (fixtures / "herness" / "provider-manifest.json").is_file():
        pman = json.loads((fixtures / "herness" / "provider-manifest.json").read_text(encoding="utf-8"))
        pcap = json.loads((fixtures / "herness" / "provider-capability.json").read_text(encoding="utf-8"))
        provider_pub = load_public_key(pman["node_id"])
        owner_pub = load_public_key(pman["owner_pub"])
        manifest_ok = verify_object(pman, provider_pub)
        try:
            verify_herness_cap(
                pcap, owner_pub, owner_pub_hex=pman["owner_pub"].split(":", 1)[1],
                node_id=pman["node_id"], action=pcap["action"], cell_id=pcap["cell_id"],
                resource=pcap["resource"], law_stack_digest=pcap["law_stack_digest"],
                now=time.time())
            cap_ok = True
        except Exception:
            cap_ok = False
        herness_ok = bool(manifest_ok and cap_ok)
        result["herness_provider"] = {"manifest": bool(manifest_ok), "capability": cap_ok}
    result["ok"] = all(result[k].get("ok") for k in ("manifest", "capability", "deed", "task"))
    if herness_ok is not None:
        result["ok"] = result["ok"] and herness_ok
    result["boundary"] = "black-box verifier; not GAS certification; task is unsigned in pinned GAS"
    return result


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="T-143 GAS compatibility fixtures verifier")
    parser.add_argument("--fixtures", default=str(ROOT / "compat" / "gas" / "fixtures"))
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    result = verify(Path(args.fixtures).resolve())
    print(json.dumps(result, ensure_ascii=False, indent=2) if args.json else
          f"T-143 verifier: ok={result['ok']} manifest={result['manifest'].get('ok')} "
          f"capability={result['capability'].get('ok')} deed={result['deed'].get('ok')} "
          f"task={result['task'].get('ok')} herness={result.get('herness_provider')}")
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
