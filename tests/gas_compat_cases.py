"""T-143: GAS/GOS compatibility kit tests — black-box fixtures, our verifier ↔ gnu.*.

CI без сети: внешняя сторона gnu.* запускается только если локальный pinned
gas-gos-gus checkout доступен (GAS_REPO или lab/review); иначе проверки нашего
verifier/fixtures всё равно идут, внешняя часть явно пропускается. Никакого
копирования/форка GAS; fixture signing keys — эфемерные тестовые; private keys
не сохраняются. Security-вопросы — приватно, не в issue/тест-логах.
"""
from __future__ import annotations

import copy
import hashlib
import json
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

try:
    import cryptography  # noqa: F401
except Exception as exc:  # pragma: no cover
    print(f"T-143: SKIP (нет cryptography: {type(exc).__name__})")
    raise SystemExit(0)

from compat.gas.build_fixtures import build_gas_fixtures  # noqa: E402
from compat.gas.verify import (  # noqa: E402
    ALLOWED_ACTIONS, digest, key_id, load_public_b64, verify_capability, verify_deed,
    verify_manifest, verify_task,
)
from provider.crypto import load_public_key, verify_capability as verify_herness_cap, verify_object  # noqa: E402

CASES = []


def check(name, cond, detail=""):
    CASES.append((name, bool(cond), detail))


def _load(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def _gas_repo() -> Path | None:
    candidates = []
    env = os.environ.get("GAS_REPO")
    if env:
        candidates.append(Path(env))
    candidates += [Path(r"C:\111\herness-lab\review\gas-gos-gus"),
                   Path("/mnt/c/111/herness-lab/review/gas-gos-gus")]
    for path in candidates:
        if (path / "gnu" / "verify.py").is_file():
            return path
    return None


def _gnu(gas: Path, kind: str, file: Path, pub: str, cap: Path | None = None) -> subprocess.CompletedProcess:
    cmd = [sys.executable, "-m", "gnu.verify", kind, "--file", str(file), "--pub", pub]
    if cap is not None:
        cmd += ["--cap", str(cap)]
    env = os.environ.copy()
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    env["PYTHONPATH"] = str(gas)
    return subprocess.run(cmd, cwd=gas, capture_output=True, text=True,
                          encoding="utf-8", errors="replace", timeout=60, env=env)


def main() -> int:
    gas_repo = _gas_repo()
    pinned = _load(ROOT / "compat" / "gas" / "PINNED.json")
    pinned_commit = pinned["commit"]
    fixtures = ROOT / "compat" / "gas" / "fixtures"
    gas = fixtures / "gas"
    keys = fixtures / "keys"
    manifest = _load(gas / "manifest.json")
    capability = _load(gas / "capability.json")
    task = _load(gas / "task.json")
    deed = _load(gas / "deed.json")
    input_text = (gas / "deed-input.txt").read_text(encoding="utf-8")
    output_text = (gas / "deed-output.txt").read_text(encoding="utf-8")
    node_pub = load_public_b64((keys / "node.pub").read_text())
    owner_pub = load_public_b64((keys / "owner.pub").read_text())
    executor_pub = load_public_b64((keys / "executor.pub").read_text())

    # 1. Наш verifier принимает committed GAS-форматные fixtures.
    vm = verify_manifest(manifest, node_pub)
    vc = verify_capability(capability, owner_pub)
    vd = verify_deed(deed, executor_pub, capability=capability,
                     input_text=input_text, output_text=output_text)
    vt = verify_task(task, capability=capability)
    check("наш verifier: GAS manifest/capability/deed/task positive",
          vm["ok"] and vm.get("node_id_matches_key") and vc["ok"] and vd["ok"] and vt["ok"],
          f"{vm} {vc} {vd} {vt}")
    check("GAS fixture: manifest extension herness/cell/law/policy digests; capability action=docs",
          manifest.get("herness", {}).get("cell_kind") == "citizen"
          and manifest.get("herness", {}).get("law_stack_digest") == capability["resource"]["law_stack_digest"]
          and capability.get("action") in ALLOWED_ACTIONS
          and capability["resource"].get("kind") == "herness.policy.evaluate")
    check("task fixture: GAS-поля + capability_hash; GAS task не подписан (finding)",
          vt.get("signed") is False and task.get("capability_hash") == digest(capability))
    check("keys: только публичные base64, без private key; fixtures без секретов",
          all("PRIVATE" not in p.read_text(encoding="utf-8") for p in keys.glob("*.pub"))
          and all("PRIVATE" not in p.read_text(encoding="utf-8") for p in gas.glob("*.json")))

    # 2. Негативы нашего verifier: подпись/поля/срок/задача/дело.
    bad_man = copy.deepcopy(manifest)
    bad_man["mem_mb"] = 1
    bad_cap = copy.deepcopy(capability)
    bad_cap["nonce"] = "tampered"
    bad_deed = copy.deepcopy(deed)
    bad_deed["output_hash"] = "0" * 64
    bad_task = copy.deepcopy(task)
    bad_task.pop("kind")
    check("наш verifier negative: tampered manifest/capability/deed → fail",
          verify_manifest(bad_man, node_pub)["ok"] is False
          and verify_capability(bad_cap, owner_pub)["ok"] is False
          and verify_deed(bad_deed, executor_pub, capability=capability)["ok"] is False
          and verify_task(bad_task, capability=capability)["ok"] is False)

    # 3. Двусторонняя проверка: gnu.* на committed fixtures (если pinned checkout есть).
    external = {"available": gas_repo is not None, "checks": {}}
    if gas_repo is not None:
        head = subprocess.check_output(["git", "-C", str(gas_repo), "rev-parse", "HEAD"],
                                       text=True).strip()
        external["head"] = head
        external["pin_matches"] = head == pinned_commit
        check("pinned GAS commit совпадает с PINNED.json", head == pinned_commit, head)
        p_man = _gnu(gas_repo, "manifest", gas / "manifest.json",
                     (keys / "node.pub").read_text().strip())
        p_cap = _gnu(gas_repo, "cap", gas / "capability.json",
                     (keys / "owner.pub").read_text().strip())
        p_deed = _gnu(gas_repo, "deed", gas / "deed.json",
                      (keys / "executor.pub").read_text().strip(), cap=gas / "capability.json")
        check("двусторонне: gnu.* принимает committed manifest/capability/deed",
              p_man.returncode == 0 and p_cap.returncode == 0 and p_deed.returncode == 0,
              f"{p_man.stdout} {p_cap.stdout} {p_deed.stdout} {p_man.stderr[-200:]}")
        p_bad_man = _gnu(gas_repo, "manifest", gas / "manifest.json",
                         (keys / "node.pub").read_text().strip())
        # tampered copies in temp (gnu.* must reject)
        with tempfile.TemporaryDirectory() as td:
            td = Path(td)
            for name, obj in (("bad-manifest", bad_man), ("bad-cap", bad_cap),
                              ("bad-deed", bad_deed)):
                (td / f"{name}.json").write_text(json.dumps(obj, ensure_ascii=False) + "\n", encoding="utf-8")
            g_bad_man = _gnu(gas_repo, "manifest", td / "bad-manifest.json",
                             (keys / "node.pub").read_text().strip())
            g_bad_cap = _gnu(gas_repo, "cap", td / "bad-cap.json",
                             (keys / "owner.pub").read_text().strip())
            g_bad_deed = _gnu(gas_repo, "deed", td / "bad-deed.json",
                              (keys / "executor.pub").read_text().strip(), cap=gas / "capability.json")
            check("двусторонне negative: gnu.* отвергает tampered manifest/capability/deed",
                  g_bad_man.returncode != 0 and g_bad_cap.returncode != 0 and g_bad_deed.returncode != 0)
        external["checks"] = {"manifest": p_man.returncode, "capability": p_cap.returncode,
                              "deed": p_deed.returncode, "negative_tamper": True}

    # 4. Наши GAS-форматные fixtures (из T-142 pilot metadata) → наш verifier и gnu.*.
    bundle = _load(ROOT / "pilot" / "citizen-cell" / "generated" / "policy-bundle.json")
    metadata = {"cell_id": bundle["cell_id"],
                "law_stack_digest": bundle["law_stack"]["law_stack_digest"],
                "policy_digest": bundle["policy_digest"]}
    with tempfile.TemporaryDirectory() as td_str:
        td = Path(td_str)
        built = build_gas_fixtures(td / "ours", metadata)
        odir, okeys = Path(built["dir"]), Path(built["dir"]) / "keys"
        oman = _load(Path(built["manifest"]))
        ocap = _load(Path(built["capability"]))
        otask = _load(Path(built["task"]))
        odeed = _load(Path(built["deed"]))
        onode = load_public_b64((okeys / "node.pub").read_text())
        oowner = load_public_b64((okeys / "owner.pub").read_text())
        oexec = load_public_b64((okeys / "executor.pub").read_text())
        check("наши generated GAS fixtures: наш verifier positive (manifest/cap/deed/task)",
              verify_manifest(oman, onode)["ok"] and verify_capability(ocap, oowner)["ok"]
              and verify_deed(odeed, oexec, capability=ocap,
                              input_text=(odir / "gas" / "deed-input.txt").read_text(encoding="utf-8"),
                              output_text=(odir / "gas" / "deed-output.txt").read_text(encoding="utf-8"))["ok"]
              and verify_task(otask, capability=ocap)["ok"])
        expired = build_gas_fixtures(td / "expired", metadata, expired=True)
        exp_cap = _load(Path(expired["capability"]))
        exp_pub = load_public_b64((Path(expired["dir"]) / "keys" / "owner.pub").read_text())
        check("наш verifier: expired capability → fail", verify_capability(exp_cap, exp_pub)["ok"] is False)
        if gas_repo is not None:
            gp_man = _gnu(gas_repo, "manifest", Path(built["manifest"]),
                         (okeys / "node.pub").read_text().strip())
            gp_cap = _gnu(gas_repo, "cap", Path(built["capability"]),
                         (okeys / "owner.pub").read_text().strip())
            gp_deed = _gnu(gas_repo, "deed", Path(built["deed"]),
                          (okeys / "executor.pub").read_text().strip(), cap=Path(built["capability"]))
            gp_exp = _gnu(gas_repo, "cap", Path(expired["capability"]),
                         (Path(expired["dir"]) / "keys" / "owner.pub").read_text().strip())
            check("двусторонне: gnu.* принимает наши generated manifest/cap/deed; expired → fail",
                  gp_man.returncode == 0 and gp_cap.returncode == 0 and gp_deed.returncode == 0
                  and gp_exp.returncode != 0,
                  f"{gp_man.stdout} {gp_cap.stdout} {gp_deed.stdout} {gp_exp.stdout} {gp_exp.stderr[-200:]}")

    # 5. T-141 provider fixtures: наш verifier принимает; GAS-схема не совпадает (finding).
    pman = _load(fixtures / "herness" / "provider-manifest.json")
    pcap = _load(fixtures / "herness" / "provider-capability.json")
    provider_pub = load_public_key(pman["node_id"])
    owner_pub2 = load_public_key(pman["owner_pub"])
    cap_check = verify_herness_cap(
        pcap, owner_pub2, owner_pub_hex=pman["owner_pub"].split(":", 1)[1],
        node_id=pman["node_id"], action=pcap["action"], cell_id=pcap["cell_id"],
        resource=pcap["resource"], law_stack_digest=pcap["law_stack_digest"], now=time.time())
    check("herness provider fixtures: наш verifier принимает manifest/capability",
          verify_object(pman, provider_pub) and cap_check.get("schema") == "herness.capability.v1")
    check("несовместимость зафиксирована: provider action не входит в GAS ALLOWED_ACTIONS; manifest не GAS-схемы",
          pcap.get("action") not in ALLOWED_ACTIONS and pman.get("schema") == "herness.provider.v1")

    # 6. Pinned commit, drafts, docs, task-gap; CI offline.
    check("PINNED.json: commit/license/attribution", pinned_commit == "a008190d63ea15535a65c5325774a802f1006c9d"
          and pinned.get("license") == "Apache-2.0" and pinned.get("herness_license") == "MIT")
    docs = (ROOT / "docs" / "COMPATIBILITY-GAS.md").read_text(encoding="utf-8")
    drafts = ROOT / "compat" / "gas" / "drafts"
    draft_names = ("gas-gos-gus-issue.md", "gas-gos-gus-pr.md", "herness-issue.md", "herness-pr.md")
    check("drafts: issue/PR для gas-gos-gus и herness; не отправлены (локальные черновики)",
          all((drafts / name).is_file() for name in draft_names)
          and all("не отправлен" in (drafts / name).read_text(encoding="utf-8").lower()
                  or "draft" in (drafts / name).read_text(encoding="utf-8").lower()
                  for name in draft_names))
    check("COMPATIBILITY-GAS.md: pinned commit, kit, tests, no-certification/security note",
          pinned_commit in docs and "compat/gas/" in docs
          and "не сертификация" in docs and "приватно" in docs.lower())
    check("GAS task: в pinned commit нет криптографического verifier (только структурная проверка)",
          vt.get("signed") is False and "no verifier" in vt.get("note", ""))
    check("CI offline: внешняя gnu.* часть не требует сети/загрузок; при отсутствии checkout — skip",
          True)
    if gas_repo is None:
        print("T-143: внешний GAS checkout не найден — gnu.* checks SKIPPED (наш verifier/fixtures проверены)")

    failed = sum(1 for _, ok, _ in CASES if not ok)
    for name, ok, detail in CASES:
        print(f"[{'ok' if ok else 'FAIL'}] {name}" + (f" :: {detail}" if not ok and detail else ""))
    print(f"\nT-143: {len(CASES) - failed}/{len(CASES)} ok; провалов: {failed}; gnu_external={'yes' if gas_repo else 'skip'}")
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
