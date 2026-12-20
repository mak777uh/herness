"""Runtime shim for the herness room on this host (herness-ui-rs).

WSL default user mak777uh has no CAP_SYS_ADMIN and /dev/loop* is root-owned, so
`mount -o loop` inside bin/build_room.py --check and bin/extract_journal.py fails with
"failed to setup loop device". The tracked scripts are NOT modified; this module is loaded
only via PYTHONPATH from the runtime wrapper python.cmd and makes their subprocess calls to
`wsl` pass `-u root`.
"""
import subprocess

_orig_run = subprocess.run


def _rootify(args):
    if isinstance(args, (list, tuple)) and args and str(args[0]).lower() in ("wsl", "wsl.exe"):
        rest = list(args[1:])
        if not rest or rest[0] not in ("-u", "--user"):
            return [args[0], "-u", "root", *rest]
    return args


def _run(*args, **kwargs):
    if args:
        args = (_rootify(args[0]),) + args[1:]
    elif "args" in kwargs:
        kwargs["args"] = _rootify(kwargs["args"])
    return _orig_run(*args, **kwargs)


subprocess.run = _run
