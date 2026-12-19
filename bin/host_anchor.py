#!/usr/bin/env python3
"""host_anchor — T-402 minimal T-309 host-side checkpoint signer.

This is the host-side writer: it computes an owner-signed Merkle checkpoint over
the exact valid HSJ3 prefix and optional prereg digests, then appends the
checkpoint to the host anchor ledger (path outside the agent-writable root).
Verification lives in the standalone `bin/host_anchor_verify.py`; a host
installs/copies that file outside the agent-writable repository and runs the copy.

    python bin/host_anchor.py sign --journal J --ledger HOST/anchor.jsonl \
        --owner-seed HOST/owner.seed --prereg lab/prereg/X.json [--prereg ...]
    python bin/host_anchor.py install-verifier --host-dir HOST --agent-root .

The owner seed is a 32-byte hex Ed25519 seed, read from a file OUTSIDE the
agent-writable root. The real owner key/custody and D1–D8 remain owner decisions;
this slice uses temporary test keys only, no key is committed.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from bin import host_anchor_verify as hv  # noqa: E402


def utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _inside(path: Path, root: Path) -> bool:
    try:
        path.resolve().relative_to(root.resolve())
        return True
    except ValueError:
        return False


def load_owner_private(seed_path: str | Path, agent_root: str | Path | None = ROOT
                       ) -> tuple[object, bytes, str]:
    p = Path(seed_path)
    if agent_root is not None and _inside(p, Path(agent_root)):
        raise hv.refuse("TRUST_INSIDE_AGENT_WRITABLE", "owner seed внутри agent-writable root")
    try:
        text = p.read_text(encoding="ascii").strip()
        raw = bytes.fromhex(text)
    except (OSError, ValueError, UnicodeError) as exc:
        raise hv.refuse("OWNER_KEY_INVALID", f"owner seed не читается/не hex: {exc}") from exc
    try:
        key = hv.signing_key_from_seed(raw)
    except Exception as exc:  # noqa: BLE001
        raise hv.refuse("OWNER_KEY_INVALID", f"неверный Ed25519 seed: {exc}") from exc
    pub = key.public
    return key, pub, "owner-ed25519-v1:" + hashlib.sha256(pub).hexdigest()


def prereg_digests(paths: list[str | Path]) -> list[dict]:
    if not paths:
        raise hv.refuse("PREREG_MISSING", "нужен хотя бы один --prereg (дайджест prereg входит в подпись)")
    rows = []
    names: set[str] = set()
    for item in paths:
        p = Path(item)
        name = p.name
        if not name or name in names:
            raise hv.refuse("PREREG_INVALID", f"повтор/пустое имя prereg {name!r}")
        try:
            digest = hashlib.sha256(p.read_bytes()).hexdigest()
        except OSError as exc:
            raise hv.refuse("PREREG_MISSING", f"prereg {p} не читается: {exc}") from exc
        names.add(name)
        rows.append({"name": name, "sha256": digest})
    return sorted(rows, key=lambda r: r["name"])


def append_anchor(journal_path: str | Path, ledger_path: str | Path,
                  owner_seed: str | Path, preregs: list[str | Path], *,
                  verifier_path: str | Path | None = None,
                  agent_root: str | Path | None = ROOT,
                  run_id: str | None = None, anchor_epoch: int = 1,
                  at: str | None = None, reason: str = "host anchor checkpoint") -> dict:
    ledger_path = Path(ledger_path)
    if agent_root is not None and _inside(ledger_path, Path(agent_root)):
        raise hv.refuse("TRUST_INSIDE_AGENT_WRITABLE", "anchor ledger внутри agent-writable root")
    key, pub, signer_id = load_owner_private(owner_seed, agent_root)
    try:
        journal = hv.parse_hsj3(Path(journal_path).read_bytes())
    except OSError as exc:
        raise hv.refuse("JOURNAL_INVALID", f"journal не читается: {exc}") from exc
    if journal.tail:
        raise hv.refuse("JOURNAL_INCOMPLETE", "нельзя якореть журнал с оборванным/невалидным хвостом")
    metrics = hv.journal_metrics(journal)
    verifier = Path(verifier_path) if verifier_path is not None else ROOT / "bin" / "host_anchor_verify.py"
    try:
        verifier_sha = hashlib.sha256(verifier.read_bytes()).hexdigest()
    except OSError as exc:
        raise hv.refuse("VERIFIER_HASH_MISMATCH", f"verifier не читается: {exc}") from exc
    anchors: list[dict] = []
    if ledger_path.exists():
        owner_key = hv.public_key_from_bytes(pub)
        anchors = hv.load_anchor_ledger(ledger_path, owner_key, signer_id)
    anchor_seq = len(anchors) + 1
    prev = anchors[-1] if anchors else None
    if prev is not None:
        if anchor_epoch < prev["anchor_epoch"]:
            raise hv.refuse("ANCHOR_INVALID", "anchor_epoch не может уменьшаться")
    if int(anchor_epoch) < 1:
        raise hv.refuse("ANCHOR_INVALID", "anchor_epoch должен быть >= 1")
    if not isinstance(run_id, str) or not run_id.strip():
        run_id = Path(journal_path).stem
    created = at or utc_now()
    if not isinstance(created, str) or not hv.UTC_RE.fullmatch(created):
        raise hv.refuse("ANCHOR_INVALID", "at: ожидалось UTC YYYY-MM-DDTHH:MM:SSZ")
    unsigned = {
        "schema": hv.ANCHOR_SCHEMA,
        "anchor_seq": anchor_seq,
        "prev_anchor_digest": prev["anchor_id"] if prev else None,
        "run_id": run_id,
        "journal_seq": metrics["journal_seq"],
        "journal_byte_length": metrics["journal_byte_length"],
        "journal_header_sha256": metrics["journal_header_sha256"],
        "journal_chain_head_crc": metrics["journal_chain_head_crc"],
        "merkle_algorithm": metrics["merkle_algorithm"],
        "leaf_count": metrics["leaf_count"],
        "merkle_root": metrics["merkle_root"],
        "anchor_epoch": int(anchor_epoch),
        "created_at": created,
        "signer_key_id": signer_id,
        "status": "signed",
        "reason": reason,
        "prereg_digests": prereg_digests(preregs),
        "verifier_sha256": verifier_sha,
    }
    anchor_id = hv.checkpoint_id(unsigned)
    signature = key.sign(hv.signing_message(anchor_id))
    cp = dict(unsigned)
    cp["anchor_id"] = anchor_id
    cp["signature"] = "ed25519:" + signature.hex()
    hv.validate_checkpoint(cp, hv.public_key_from_bytes(pub), signer_id)
    ledger_path.parent.mkdir(parents=True, exist_ok=True)
    with ledger_path.open("ab") as fh:
        fh.write(hv.canonical(cp) + b"\n")
        fh.flush()
        os.fsync(fh.fileno())
    return cp


def cmd_sign(args: argparse.Namespace) -> int:
    try:
        cp = append_anchor(
            args.journal, args.ledger, args.owner_seed, args.prereg,
            verifier_path=args.verifier, agent_root=args.agent_root,
            run_id=args.run_id, anchor_epoch=args.anchor_epoch,
            at=args.at, reason=args.reason,
        )
    except hv.HostAnchorError as exc:
        print(f"FAIL {exc.code}: {exc.detail}", file=sys.stderr)
        return 1
    if args.json:
        print(json.dumps(cp, ensure_ascii=False))
    else:
        print(f"signed anchor_seq={cp['anchor_seq']} id={cp['anchor_id']} "
              f"root={cp['merkle_root']} journal_seq={cp['journal_seq']}")
    return 0


def cmd_install_verifier(args: argparse.Namespace) -> int:
    host = Path(args.host_dir)
    if _inside(host, Path(args.agent_root)):
        print("FAIL TRUST_INSIDE_AGENT_WRITABLE: host-dir внутри agent-writable root", file=sys.stderr)
        return 1
    source = Path(__file__).resolve().parent / "host_anchor_verify.py"
    host.mkdir(parents=True, exist_ok=True)
    target = host / "verify_host_anchor.py"
    data = source.read_bytes()
    target.write_bytes(data)
    try:
        os.chmod(target, 0o700)
    except OSError:
        pass
    digest = hashlib.sha256(data).hexdigest()
    if args.json:
        print(json.dumps({"host_dir": str(host), "verifier": str(target),
                          "sha256": digest}, ensure_ascii=False))
    else:
        print(f"installed verifier {target} sha256={digest}")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="T-402 host anchor signer")
    sub = parser.add_subparsers(dest="command", required=True)
    p = sub.add_parser("sign")
    p.add_argument("--journal", required=True)
    p.add_argument("--ledger", required=True)
    p.add_argument("--owner-seed", required=True)
    p.add_argument("--prereg", action="append", default=[])
    p.add_argument("--verifier", default=None)
    p.add_argument("--agent-root", default=str(ROOT))
    p.add_argument("--run-id", default=None)
    p.add_argument("--anchor-epoch", type=int, default=1)
    p.add_argument("--at", default=None)
    p.add_argument("--reason", default="host anchor checkpoint")
    p.add_argument("--json", action="store_true")
    p.set_defaults(fn=cmd_sign)
    p = sub.add_parser("install-verifier")
    p.add_argument("--host-dir", required=True)
    p.add_argument("--agent-root", default=str(ROOT))
    p.add_argument("--json", action="store_true")
    p.set_defaults(fn=cmd_install_verifier)
    args = parser.parse_args(argv if argv is not None else sys.argv[1:])
    return args.fn(args)


if __name__ == "__main__":
    raise SystemExit(main())
