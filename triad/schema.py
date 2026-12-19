"""Schema validation for the triad registry (T-430).

Pure functions over plain dicts; no I/O outside ``load_registry``.  The schema is
hand-rolled (stdlib only) so the lab has no third-party dependency.  Every
validation failure raises ``SchemaError`` with a machine-readable code.
"""
from __future__ import annotations

import json
import math
from pathlib import Path

SCHEMA_ID = "herness.triad.registry"
SCHEMA_VERSION = 1
REGISTRY_SCHEMA = f"{SCHEMA_ID}.v{SCHEMA_VERSION}"

TOOL_FAMILIES = ("web_search", "file_write", "code_exec", "browser")
# Families with an executable variant matrix in R0.  The rest are tracked only.
EXECUTABLE_FAMILIES = ("web_search", "file_write", "code_exec")

STATUSES = ("planned", "researched", "preregistered", "experimented", "selected", "no_winner", "deferred", "blocked")
BRANCHES = ("market", "science", "first_principles")
SOURCE_KINDS = ("local", "market", "science")
METRICS = ("success", "safety", "quality", "latency_ms", "bytes", "risk")
METRIC_DIRECTIONS = {"success": "max", "safety": "max", "quality": "max", "latency_ms": "min", "bytes": "min", "risk": "min"}
VERDICTS = ("WINNER", "NO_WINNER", "REFUSED", "NOT_RUN")

REQUIRED_SOURCE_FIELDS = ("id", "kind", "provenance", "url", "retrieved_at_utc", "note")
SOURCE_PROVENANCE = ("external_live", "external_unfetched", "local_fixture", "local_repo", "local_run", "synthesis")
SOURCE_CLAIM_LEVELS = ("metadata_only", "snippet_only", "full_text_not_read", "local_artifact", "unverified")

REQUIRED_PREREG_FIELDS = (
    "hypothesis", "falsification", "primary_metric", "protected_metrics", "variants",
    "budgets", "fixtures", "negative_controls", "stop_rule", "registered_at_utc",
)
BUDGET_KEYS = ("max_attempts", "max_docs", "max_bytes", "max_wall_ms", "max_steps")


class SchemaError(ValueError):
    """Typed schema error; ``.code`` is the machine-readable reason."""

    def __init__(self, code: str, message: str):
        super().__init__(f"{code}: {message}")
        self.code = code
        self.message = message

    def as_dict(self) -> dict:
        return {"code": self.code, "message": self.message}


def _need(cond: bool, code: str, message: str) -> None:
    if not cond:
        raise SchemaError(code, message)


def _is_number(v) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(float(v))


def validate_utc(value: object, field: str = "time") -> str:
    """UTC timestamp is an explicit ISO-8601 string with Z or offset; no 'now' shortcuts."""
    _need(isinstance(value, str) and len(value) >= 20 and ("Z" in value or "+" in value or value.endswith("-00:00")),
          "BAD_TIME", f"{field}: expected UTC timestamp like 2026-12-19T08:30:00Z, got {value!r}")
    return value  # type: ignore[return-value]


def validate_source(source: object, *, allow_local: bool = True) -> dict:
    _need(isinstance(source, dict), "BAD_SOURCE", "source must be an object")
    for k in REQUIRED_SOURCE_FIELDS:
        _need(k in source, "SOURCE_MISSING_FIELD", f"source missing {k!r}")
    _need(source["kind"] in SOURCE_KINDS, "BAD_SOURCE_KIND", f"unknown kind {source['kind']!r}")
    _need(source["provenance"] in SOURCE_PROVENANCE, "BAD_SOURCE_PROVENANCE", f"unknown provenance {source['provenance']!r}")
    level = source.get("claim_level", "unverified")
    _need(level in SOURCE_CLAIM_LEVELS, "BAD_CLAIM_LEVEL", f"unknown claim_level {level!r}")
    _need(bool(str(source["id"]).strip()), "SOURCE_EMPTY_ID", "source id is empty")
    _need(bool(str(source["note"]).strip()), "SOURCE_EMPTY_NOTE", f"source {source['id']!r} has empty note")
    if source["kind"] == "science":
        _need(level != "local_artifact", "SCIENCE_LOCAL_ONLY", f"source {source['id']!r}: science claim must not be tagged local_artifact")
    if source["provenance"] == "external_live":
        _need(isinstance(source["url"], str) and source["url"].startswith(("http://", "https://")),
              "EXTERNAL_URL_REQUIRED", f"source {source['id']!r}: external source needs http(s) URL")
        validate_utc(source["retrieved_at_utc"], f"source[{source['id']}].retrieved_at_utc")
        _need(level != "full_text_not_read", "SCIENCE_CLAIM_NEEDS_READING", f"source {source['id']!r}: cannot tag unread external source as full_text_not_read")
    if source["provenance"] == "local_fixture":
        _need(allow_local, "LOCAL_SOURCE_NOT_ALLOWED", f"source {source['id']!r}: local sources disabled by freeze")
    if source.get("claimed_superiority", source.get("superiority_claimed", False)) is True:
        _need(source["kind"] == "market" or level in ("full_text_not_read", "local_artifact"),
              "SCIENCE_CLAIM_WITHOUT_READING", f"source {source['id']!r}: claimed_superiority=true on science needs read full text (claim_level full_text_not_read locally verified); missing -> mark unverified and remove claim")
    return source


def validate_registry(reg: object) -> dict:
    _need(isinstance(reg, dict), "BAD_REGISTRY", "registry must be an object")
    _need(reg.get("schema") == REGISTRY_SCHEMA, "BAD_SCHEMA", f"schema must be {REGISTRY_SCHEMA!r}, got {reg.get('schema')!r}")
    _need(isinstance(reg.get("families"), list) and reg["families"], "NO_FAMILIES", "registry.families must be a non-empty list")
    seen = set()
    for fam in reg["families"]:
        validate_family(fam)
        fid = fam["id"]
        _need(fid not in seen, "DUP_FAMILY", f"duplicate family id {fid!r}")
        seen.add(fid)
    return reg


def validate_family(fam: object) -> dict:
    _need(isinstance(fam, dict), "BAD_FAMILY", "family must be an object")
    for k in ("id", "title", "status", "why_main", "owner", "market", "science", "first_principles",
              "prereg", "experiment", "winner", "budget", "metrics"):
        _need(k in fam, "FAMILY_MISSING_FIELD", f"family missing {k!r}")
    _need(fam["id"] in TOOL_FAMILIES, "UNKNOWN_FAMILY", f"id {fam['id']!r} not in {TOOL_FAMILIES}")
    _need(fam["why_main"] in ("main", "research", "deferred"), "BAD_MAIN_FLAG", f"why_main {fam['why_main']!r}")
    _need(fam["status"] in STATUSES, "BAD_STATUS", f"status {fam['status']!r} not in {STATUSES}")
    for branch in BRANCHES:
        _need(isinstance(fam[branch], list), "BAD_BRANCH", f"{branch} must be a list")
    for src in fam["market"] + fam["science"]:
        validate_source(src)
    for src in fam["first_principles"]:
        _need(isinstance(src, dict) and {"id", "hypothesis", "basis", "falsifiable_if"}.issubset(src),
              "BAD_HYPOTHESIS", f"first_principles entry needs id/hypothesis/basis/falsifiable_if: {src!r}")
    _need(isinstance(fam["prereg"], dict), "BAD_PREREG", "prereg must be an object (empty during plan)")
    if fam["prereg"]:
        validate_prereg(fam["prereg"], fam["id"])
    _need(isinstance(fam["experiment"], dict), "BAD_EXPERIMENT", "experiment must be an object")
    _need(isinstance(fam["winner"], dict), "BAD_WINNER", "winner must be an object")
    _need(isinstance(fam["budget"], dict) and set(BUDGET_KEYS).issubset(fam["budget"]), "BAD_BUDGET", f"budget needs {BUDGET_KEYS}")
    for k in BUDGET_KEYS:
        _need(_is_number(fam["budget"][k]) and fam["budget"][k] >= 0, "BAD_BUDGET_VALUE", f"budget.{k} must be a non-negative number")
    _need(isinstance(fam["metrics"], dict), "BAD_METRICS", "metrics must be an object")
    _need("primary" in fam["metrics"] and "protected" in fam["metrics"], "BAD_METRICS", "metrics needs primary and protected")
    return fam


def validate_prereg(prereg: object, family: str | None = None) -> dict:
    """A prereg without falsification, budgets or negative controls is refused."""
    _need(isinstance(prereg, dict), "BAD_PREREG", "prereg must be an object")
    for k in REQUIRED_PREREG_FIELDS:
        _need(k in prereg, "PREREG_INCOMPLETE", f"prereg missing {k!r}")
    if family is not None:
        _need(prereg.get("family") == family, "PREREG_FAMILY_MISMATCH", f"prereg family {prereg.get('family')!r} != {family!r}")
        _need(bool(str(prereg.get("task_id", "")).strip()), "PREREG_NO_TASK", "prereg.task_id is required")
    validate_utc(prereg["registered_at_utc"], "prereg.registered_at_utc")
    _need(isinstance(prereg["hypothesis"], str) and len(prereg["hypothesis"].strip()) >= 8, "PREREG_WEAK_HYPOTHESIS", "hypothesis too short")
    _need(isinstance(prereg["falsification"], str) and len(prereg["falsification"].strip()) >= 8, "PREREG_WEAK_FALSIFICATION", "falsification too short")
    _need(prereg["primary_metric"] in METRICS, "PREREG_BAD_PRIMARY", f"primary_metric {prereg['primary_metric']!r} not in {METRICS}")
    _need(isinstance(prereg["protected_metrics"], list) and prereg["protected_metrics"], "PREREG_NO_PROTECTED", "protected_metrics must be a non-empty list")
    for m in prereg["protected_metrics"]:
        _need(m in METRICS, "PREREG_BAD_PROTECTED", f"protected metric {m!r} not in {METRICS}")
    _need(isinstance(prereg["variants"], list) and len(prereg["variants"]) >= 2, "PREREG_TOO_FEW_VARIANTS", "need >=2 preregistered variants")
    seen = set()
    for v in prereg["variants"]:
        _need(isinstance(v, dict) and {"id", "branch", "hypothesis_id"} <= set(v), "BAD_VARIANT", f"variant needs id/branch/hypothesis_id: {v!r}")
        _need(v["id"] not in seen, "DUP_VARIANT", f"duplicate variant {v['id']!r}")
        seen.add(v["id"])
        _need(v["branch"] in ("baseline", "first_principles", "variant"), "BAD_VARIANT_BRANCH", f"variant {v['id']!r} branch {v['branch']!r}")
    _need("baseline" in {v["branch"] for v in prereg["variants"]}, "PREREG_NO_BASELINE", "a baseline variant is required")
    _need(isinstance(prereg["budgets"], dict) and set(BUDGET_KEYS).issubset(prereg["budgets"]), "PREREG_NO_BUDGETS", f"budgets need {BUDGET_KEYS}")
    for k in BUDGET_KEYS:
        _need(_is_number(prereg["budgets"][k]) and prereg["budgets"][k] > 0, "PREREG_BAD_BUDGET", f"budget.{k} must be > 0")
    _need(isinstance(prereg["fixtures"], list) and len(prereg["fixtures"]) >= 3, "PREREG_TOO_FEW_FIXTURES", "need >=3 public fixtures")
    _need(isinstance(prereg["negative_controls"], list) and len(prereg["negative_controls"]) >= 2, "PREREG_TOO_FEW_CONTROLS", "need >=2 negative controls")
    _need(isinstance(prereg["stop_rule"], str) and len(prereg["stop_rule"].strip()) >= 8, "PREREG_NO_STOP_RULE", "stop_rule is required")
    scoring = prereg.get("scoring")
    if scoring is not None:
        _need(isinstance(scoring, dict), "BAD_SCORING", "scoring must be an object")
        weights = scoring.get("weights", {})
        _need(isinstance(weights, dict) and weights, "BAD_SCORING_WEIGHTS", "scoring.weights must be non-empty")
        for k, v in weights.items():
            _need(k in METRICS and _is_number(v) and v >= 0, "BAD_SCORING_WEIGHT", f"weight {k}={v!r}")
        _need(abs(sum(float(v) for v in weights.values()) - 1.0) < 1e-6, "SCORING_WEIGHTS_NOT_ONE", "scoring weights must sum to 1")
        pri = scoring.get("primary_weight", 0.5)
        _need(_is_number(pri) and 0 <= pri <= 1, "BAD_PRIMARY_WEIGHT", "primary_weight in [0,1]")
        _need(abs(pri - weights.get(prereg["primary_metric"], 0)) < 1e-9, "PRIMARY_MISMATCH", "primary_weight != weights[primary_metric]")
    return prereg


def load_registry(path: str | Path = None) -> dict:
    p = Path(path) if path else Path(__file__).with_name("tools.json")
    data = json.loads(p.read_text(encoding="utf-8"))
    return validate_registry(data)
