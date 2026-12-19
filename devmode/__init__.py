"""T-252 dev-mode R0: capability-gated dev tools on top of the existing ToolRouter.

Additive package.  When the capability is OFF (the default) ``dispatch_dev``
returns a typed ``DEV_MODE_OFF`` refusal for every dev tool and the existing
ToolRouter/LiveProvider keep their read/list/search/shell surface unchanged.

When ON (explicit owner opt-in: env ``HERNESS_DEV_MODE=1`` or ``dev_mode=True``)
three tools are available:

  * ``workspace_write`` — T-428 core/workspace_write.py (create/write/patch with
    anchored sha256 ``base_hash``; snapshot/rollback) inside a private dev workspace;
  * ``code_workbench``  — T-427 core/workbench.py (snapshot, dry_run, apply_patch,
    rollback, run_tests, verify) in a private temp workspace; allowlisted
    ``python <rel_test.py>`` argv only — no arbitrary host shell;
  * ``web_search``      — T-429 herness_search/wsr0.py Broker (search/open_url),
    PARTIAL: public non-secret search only; every answer carries the PARTIAL
    marker or a typed refusal; at most one query per call; no challenge bypass.

The host passes ``root`` explicitly; an agent-supplied path never becomes the
workspace root of ``workspace_write`` or ``code_workbench``.
"""
from __future__ import annotations

from .registry import (  # noqa: F401
    DEV_MODE_ENV,
    DEV_MODES_ON,
    DevModeTools,
    MODE_ABSENT,
    dev_mode_from_env,
    dev_tool_names,
    dispatch_dev,
    dev_specs,
)

__all__ = [
    "DEV_MODE_ENV",
    "DEV_MODES_ON",
    "DevModeTools",
    "MODE_ABSENT",
    "dev_mode_from_env",
    "dev_tool_names",
    "dispatch_dev",
    "dev_specs",
]
