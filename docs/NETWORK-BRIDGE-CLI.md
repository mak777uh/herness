# T-521: opt-in network bridge CLI

`bin/network_bridge_cli.py` is a thin explicit wrapper over `core/network_bridge.py`.
It is not imported or enabled by runtime tools. **Default is refusal**: without BOTH
`--allow-live` and environment variable `HERNESS_WEB_SMOKE=1`, the process returns
exit code `2` and a typed `{"ok":false,"error_kind":"live-disabled",...}` response
before constructing the network bridge.

```
python bin/network_bridge_cli.py --allow-host docs.example --url https://docs.example/page \
  --agent-id agent-1 --task-id T-1 --capability network.fetch --max-bytes 200000 --json
```

`--allow-host` may be repeated; matching in the bridge is exact (case-insensitive)
hostname, not suffix or wildcard. The `--capability` must be `network.fetch`; URL must
be http(s) without credentials per bridge policy. Exit `0` = bridge returned `ok:true`
(including an honestly truncated response with `truncated:true`); `1` = policy or
backend refusal/error; `2` = live disabled or invalid offline fixture. JSON mode emits
one machine-readable object on stdout.

For strictly offline deterministic tests, supply `--stub-json FILE`: JSONL rows each
with exact `url`, boolean `ok`, integer `status` and optional text/error/truncated.
The fixture adapter is explicit, never falls back to the HTTP fetcher, and fails closed
on bad/missing data. The fixture choice has priority over the live opt-in flags.

Scope/limits: this CLI does not implement a LeaseTable capability checker (empty
agent/task are not OS-authenticated identities); it delegates existing policy only,
does not log responses or authenticate them, and adds no new permission. `T-521`
tests patch the HTTP backend to assert no socket call; no live request was made. A
real live opt-in and any timeout/egress policy beyond the bridge still need explicit
coverage before production use.
