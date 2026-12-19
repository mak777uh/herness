"""Triple-contour research package (T-430).

A stand-alone laboratory package; it does NOT modify or import ``core`` at runtime.
It turns a tool family (web_search, file_write, code_exec) into an executable
research ledger: market scan (A), science scan (B), first-principles hypotheses (C),
prereg, experiments on identical fixtures/budgets, negative controls, scorecard,
winner selection (or explicit NO_WINNER) and evidence.

Public API::

    from triad import load_registry, scorecard, select_winner, run_family
    from triad.run_experiment import main
"""

from .schema import (
    SCHEMA_ID, SCHEMA_VERSION, REGISTRY_SCHEMA, load_registry, validate_family,
    validate_registry, validate_source, validate_prereg,
)
from .experiment import scorecard, select_winner, run_family, run_all
from .variants import VARIANT_IMPLS

__all__ = [
    "SCHEMA_ID", "SCHEMA_VERSION", "REGISTRY_SCHEMA",
    "load_registry", "validate_family", "validate_registry", "validate_source", "validate_prereg",
    "scorecard", "select_winner", "run_family", "run_all", "VARIANT_IMPLS",
]
