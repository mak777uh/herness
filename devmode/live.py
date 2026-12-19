"""T-252 additive dev-mode glue for LiveProvider (no edits to core/live.py).

``dev_tool_specs()`` returns ``TOOL_SPEC + dev_specs()`` only when dev_mode is on;
otherwise the exact original ``TOOL_SPEC`` object is returned.  ``dev_system_prompt()``
appends the dev-tool paragraph to SYSTEM_TOOLS only when dev_mode is on.
"""
from __future__ import annotations

from core import live as _live

from .registry import DEV_MODE_ENV, dev_mode_from_env, dev_specs

_DEV_NOTE = (
    " DEV-MODE ON: дополнительно доступны workspace_write, code_workbench и web_search "
    "(PARTIAL T-429 R0: только публичный несекретный поиск; ответ содержит typed refusal при блоке). "
    "Произвольная оболочка через dev-tools запрещена; code_workbench принимает только allowlisted python argv. "
    "Без явного согласия владельца dev-инструменты недоступны."
)


def dev_tool_specs(dev_mode: bool = False):
    """Return the tools list for the provider. OFF -> the original TOOL_SPEC object."""
    if dev_mode is True:
        return list(_live.TOOL_SPEC) + dev_specs()
    return _live.TOOL_SPEC


def dev_system_prompt(dev_mode: bool = False) -> str:
    if dev_mode is True:
        return _live.SYSTEM_TOOLS + _DEV_NOTE
    return _live.SYSTEM_TOOLS


def make_provider(client, task: str, dev_mode: bool = False, **kwargs):
    """Optional helper: build LiveProvider with or without the dev capability."""
    return _live.LiveProvider(client, task, system=dev_system_prompt(dev_mode), **kwargs)
