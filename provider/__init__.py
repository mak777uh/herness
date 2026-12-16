"""T-141 / D-92: herness.provider.v1 v0 — read-only law-aware API sidecar.

Не UI и не ядро; отдельный пакет/сайдкар. Никаких записей, shell, self-mod,
`/auth`, `/deed` как proof, `/run`. Только чтение store и локальный HTTP для
manifest/health/cells/law/policy.evaluate/bridges.check.
"""

__version__ = "0.1.0"
