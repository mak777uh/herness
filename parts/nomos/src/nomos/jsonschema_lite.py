"""A small, dependency-free JSON Schema validator.

Nomos ships JSON Schema files as the *specification* of its artifacts and this
module as the *executable* reading of them. Only the subset used by the shipped
schemas is implemented; anything outside the subset is rejected loudly instead
of being silently ignored (the LexSpec audit found exactly this drift: a schema
that documented more than the checker enforced).

Supported keywords: type, properties, required, additionalProperties, items,
minItems, uniqueItems, enum, const, pattern, minLength, maxLength, minimum,
maximum, multipleOf, oneOf, anyOf, allOf, not, $ref (local ``#/$defs/...``),
format (annotation only), title/description (annotation only).

Unsupported keywords raise :class:`SchemaError` at validation time so a schema
cannot quietly grow semantics the code does not implement.
"""

from __future__ import annotations

import re
from typing import Any

_KNOWN = {
    "$schema", "$id", "$defs", "$ref", "title", "description", "default",
    "examples", "type", "properties", "required", "additionalProperties",
    "items", "minItems", "maxItems", "uniqueItems", "enum", "const",
    "pattern", "minLength", "maxLength", "minimum", "maximum", "exclusiveMinimum",
    "exclusiveMaximum", "multipleOf", "oneOf", "anyOf", "allOf", "not", "format",
    "deprecated",
}

_TYPES = {
    "object": dict,
    "array": list,
    "string": str,
    "integer": int,
    "number": (int, float),
    "boolean": bool,
    "null": type(None),
}


class SchemaError(RuntimeError):
    """The schema itself uses a keyword this validator does not implement."""


def _type_ok(value: Any, name: str) -> bool:
    py = _TYPES.get(name)
    if py is None:
        raise SchemaError(f"unknown type {name!r}")
    if name == "integer":
        return isinstance(value, int) and not isinstance(value, bool)
    if name == "number":
        return isinstance(value, (int, float)) and not isinstance(value, bool)
    if name == "boolean":
        return isinstance(value, bool)
    return isinstance(value, py)


def _resolve(root: dict, ref: str) -> Any:
    if not ref.startswith("#/"):
        raise SchemaError(f"only local $ref is supported, got {ref!r}")
    node: Any = root
    for part in ref[2:].split("/"):
        part = part.replace("~1", "/").replace("~0", "~")
        if not isinstance(node, dict) or part not in node:
            raise SchemaError(f"unresolvable $ref {ref!r}")
        node = node[part]
    return node


def validate(instance: Any, schema: dict, root: dict | None = None, path: str = "$") -> list[dict]:
    """Validate ``instance`` and return a list of ``{path, keyword, message}``."""
    root = schema if root is None else root
    unknown = set(schema) - _KNOWN
    if unknown:
        raise SchemaError(f"unsupported schema keywords at {path}: {sorted(unknown)}")

    errors: list[dict] = []

    def err(keyword: str, message: str, at: str = path) -> None:
        errors.append({"path": at, "keyword": keyword, "message": message})

    if "$ref" in schema:
        target = _resolve(root, schema["$ref"])
        errors.extend(validate(instance, target, root, path))
        # A $ref may be combined with siblings in JSON Schema 2020-12.
        rest = {k: v for k, v in schema.items() if k not in {"$ref", "title", "description", "$comment"}}
        if rest:
            errors.extend(validate(instance, rest, root, path))
        return errors

    if "type" in schema:
        types = schema["type"] if isinstance(schema["type"], list) else [schema["type"]]
        if not any(_type_ok(instance, t) for t in types):
            err("type", f"expected {' or '.join(types)}, got {type(instance).__name__}")
            return errors

    if "const" in schema and instance != schema["const"]:
        err("const", f"expected const {schema['const']!r}, got {instance!r}")

    if "enum" in schema and instance not in schema["enum"]:
        err("enum", f"expected one of {schema['enum']!r}, got {instance!r}")

    if isinstance(instance, str):
        if "minLength" in schema and len(instance) < schema["minLength"]:
            err("minLength", f"shorter than {schema['minLength']}")
        if "maxLength" in schema and len(instance) > schema["maxLength"]:
            err("maxLength", f"longer than {schema['maxLength']}")
        if "pattern" in schema and re.search(schema["pattern"], instance) is None:
            err("pattern", f"does not match {schema['pattern']!r}")

    if isinstance(instance, (int, float)) and not isinstance(instance, bool):
        if "minimum" in schema and instance < schema["minimum"]:
            err("minimum", f"below {schema['minimum']}")
        if "maximum" in schema and instance > schema["maximum"]:
            err("maximum", f"above {schema['maximum']}")
        if "exclusiveMinimum" in schema and instance <= schema["exclusiveMinimum"]:
            err("exclusiveMinimum", f"not above {schema['exclusiveMinimum']}")
        if "exclusiveMaximum" in schema and instance >= schema["exclusiveMaximum"]:
            err("exclusiveMaximum", f"not below {schema['exclusiveMaximum']}")
        if "multipleOf" in schema and float(instance) % float(schema["multipleOf"]) != 0:
            err("multipleOf", f"not a multiple of {schema['multipleOf']}")

    if isinstance(instance, list):
        if "minItems" in schema and len(instance) < schema["minItems"]:
            err("minItems", f"fewer than {schema['minItems']} items")
        if "maxItems" in schema and len(instance) > schema["maxItems"]:
            err("maxItems", f"more than {schema['maxItems']} items")
        if schema.get("uniqueItems"):
            seen = []
            for item in instance:
                if item in seen:
                    err("uniqueItems", f"duplicate item {item!r}")
                    break
                seen.append(item)
        if "items" in schema:
            for i, item in enumerate(instance):
                errors.extend(validate(item, schema["items"], root, f"{path}[{i}]"))

    if isinstance(instance, dict):
        props = schema.get("properties", {})
        for name in schema.get("required", []):
            if name not in instance:
                err("required", f"missing required property {name!r}")
        additional = schema.get("additionalProperties", True)
        for key, value in instance.items():
            if key in props:
                errors.extend(validate(value, props[key], root, f"{path}.{key}"))
            elif additional is False:
                err("additionalProperties", f"unexpected property {key!r}", f"{path}.{key}")
            elif isinstance(additional, dict):
                errors.extend(validate(value, additional, root, f"{path}.{key}"))

    for keyword in ("oneOf", "anyOf"):
        if keyword in schema:
            branches = schema[keyword]
            results = [validate(instance, b, root, path) for b in branches]
            passed = [i for i, r in enumerate(results) if not r]
            if keyword == "oneOf" and len(passed) != 1:
                err("oneOf", f"matched {len(passed)} of {len(branches)} alternatives")
            if keyword == "anyOf" and not passed:
                err("anyOf", f"matched none of {len(branches)} alternatives")

    if "allOf" in schema:
        for branch in schema["allOf"]:
            errors.extend(validate(instance, branch, root, path))

    if "not" in schema and not validate(instance, schema["not"], root, path):
        err("not", "matched a schema it must not match")

    return errors
