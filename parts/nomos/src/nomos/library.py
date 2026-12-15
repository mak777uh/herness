"""Source library: status separate from presence, claim separate from title.

Borrowed from `herness`, whose rule is that a source has not been read because
the file exists, but because a reading was recorded. Here:

* every source is one JSON object in an append-only ``sources.jsonl``;
* ``status`` is ``read`` / ``partial`` / ``unread`` / ``rejected`` — a ``read``
  entry must carry a ``read_note`` saying what was read and when;
* every entry states a **claim** (what the source would change in Nomos) and,
  where something was adopted, the repository paths that carry the adoption;
* ``REGISTRY.md`` and ``queue.json`` are **generated**, never edited by hand;
* the queue is ordered: core before useful, partial before unread, by id.

A rejected source keeps its reason. Deleting it would make the same bad
candidate reappear in the next literature sweep.
"""

from __future__ import annotations

import json
from pathlib import Path

from . import refusals
from .canonical import digest as _digest

ROOT = Path(__file__).resolve().parents[2]
LIBRARY = ROOT / "library"
SOURCES = LIBRARY / "sources.jsonl"
REGISTRY = LIBRARY / "REGISTRY.md"
QUEUE = LIBRARY / "queue.json"

STATUSES = ("read", "partial", "unread", "rejected")
DECISIONS = ("pending", "implemented", "planned", "noted", "declined")

# a decision is not a category: "noted" means framing, not progress
CATEGORIES = {"implemented": "adopted", "planned": "planned", "noted": "framing",
              "declined": "declined", "pending": "pending"}
QUEUE_CAP = 5
RELEVANCE = ("core", "useful", "peripheral", "rejected")
REQUIRED = ("id", "title", "url", "type", "status", "relevance", "claim")
METHOD = "nomos.library/1"

_RELEVANCE_RANK = {"core": 0, "useful": 1, "peripheral": 2, "rejected": 3}
_STATUS_RANK = {"partial": 0, "unread": 1, "read": 2, "rejected": 3}


def load_sources(path: Path | None = None) -> list[dict]:
    path = SOURCES if path is None else path
    entries: list[dict] = []
    if not path.exists():
        return entries
    for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
        line = line.strip()
        if not line:
            continue
        try:
            entry = json.loads(line)
        except json.JSONDecodeError as exc:
            raise ValueError(f"sources.jsonl line {number}: {exc}") from exc
        entries.append(entry)
    return entries


def validate(sources: list[dict]) -> list[dict]:
    findings: list[dict] = []
    seen: dict[str, int] = {}
    for entry in sources:
        sid = str(entry.get("id", ""))
        if not sid:
            findings.append(refusals.finding("L2_MISSING_FIELD", "?", "id", "missing"))
            continue
        seen[sid] = seen.get(sid, 0) + 1
        for field in REQUIRED:
            if not entry.get(field):
                findings.append(refusals.finding("L2_MISSING_FIELD", sid, field, "missing"))
        if entry.get("status") not in STATUSES:
            findings.append(refusals.finding("L3_BAD_STATUS", sid, str(STATUSES), str(entry.get("status"))))
        if entry.get("relevance") not in RELEVANCE:
            findings.append(refusals.finding("L3_BAD_STATUS", sid, str(RELEVANCE), str(entry.get("relevance"))))
        if entry.get("status") == "read" and not entry.get("read_note"):
            findings.append(refusals.finding("L4_READ_WITHOUT_NOTE", sid, "a read_note", "none"))
        if entry.get("status") == "rejected" and not entry.get("note"):
            findings.append(refusals.finding("L7_REJECTED_WITHOUT_REASON", sid, "a reason", "none"))
        for path in entry.get("adopted_in", []) or []:
            if not (ROOT / path).exists():
                findings.append(refusals.finding("L6_UNKNOWN_PATH", sid, "an existing repository path", path))
        if entry.get("adopt") and not entry.get("adopted_in"):
            findings.append(refusals.finding("L5_ADOPT_WITHOUT_PATH", sid, "adopted_in", "empty"))
    for sid, count in seen.items():
        if count > 1:
            findings.append(refusals.finding("L1_DUPLICATE_ID", sid, "one entry", str(count)))
    return findings


def queue(sources: list[dict]) -> dict:
    items = [
        {
            "id": entry["id"],
            "relevance": entry["relevance"],
            "status": entry["status"],
            "claim": entry["claim"],
            "next_action": "read the full text and record a read_note" if entry["status"] == "unread" else "finish reading and decide adopt / not adopt",
        }
        for entry in sources
        if entry.get("status") in ("unread", "partial")
        and entry.get("relevance") != "rejected"
        and entry.get("decision", "pending") == "pending"
    ]
    items.sort(key=lambda item: (_RELEVANCE_RANK[item["relevance"]], _STATUS_RANK[item["status"]], item["id"]))
    payload = {
        "schema": "nomos.library.queue/1",
        "method": METHOD,
        "source": "library/sources.jsonl",
        "counts": {
            "unread": sum(1 for s in sources if s.get("status") == "unread"),
            "partial": sum(1 for s in sources if s.get("status") == "partial"),
            "read": sum(1 for s in sources if s.get("status") == "read"),
            "rejected": sum(1 for s in sources if s.get("status") == "rejected"),
        },
        "items": items,
        "cap": QUEUE_CAP,
        "over_cap": len(items) > QUEUE_CAP,
        "digest": _digest(items),
    }
    return payload


def questions(sources: list[dict]) -> dict:
    """Group the library by the research question it answers, if tagged."""
    grouped: dict[str, dict] = {}
    for entry in sources:
        question = entry.get("question")
        if not question:
            continue
        bucket = grouped.setdefault(question, {"sources": 0, "by_decision": {}, "by_kind": {}, "ids": []})
        bucket["sources"] += 1
        bucket["ids"].append(entry["id"])
        decision = entry.get("decision", "pending")
        bucket["by_decision"][decision] = bucket["by_decision"].get(decision, 0) + 1
        kind = entry.get("kind", "unknown")
        bucket["by_kind"][kind] = bucket["by_kind"].get(kind, 0) + 1
    for bucket in grouped.values():
        bucket["ids"].sort()
        bucket["by_decision"] = dict(sorted(bucket["by_decision"].items()))
        bucket["by_kind"] = dict(sorted(bucket["by_kind"].items()))
    return dict(sorted(grouped.items()))


def categories(sources: list[dict]) -> dict:
    counts = {name: 0 for name in ("adopted", "planned", "framing", "declined", "pending")}
    for entry in sources:
        decision = entry.get("decision", "pending")
        counts[CATEGORIES.get(decision, "pending")] += 1
    return counts


def stale(sources: list[dict]) -> list[dict]:
    """Claimed but not read: partial/unread, still pending or planned, no read note."""
    out = []
    for entry in sources:
        if entry.get("status") not in ("partial", "unread"):
            continue
        if entry.get("decision", "pending") not in ("pending", "planned"):
            continue
        if entry.get("read_note"):
            continue
        out.append({
            "id": entry["id"],
            "relevance": entry["relevance"],
            "status": entry["status"],
            "decision": entry.get("decision", "pending"),
            "claim": entry["claim"],
        })
    out.sort(key=lambda item: (_RELEVANCE_RANK[item["relevance"]], _STATUS_RANK[item["status"]], item["id"]))
    return out


def registry(sources: list[dict]) -> str:
    counts = {status: sum(1 for s in sources if s.get("status") == status) for status in STATUSES}
    adopted = [s for s in sources if s.get("adopt")]
    lines = [
        "# Library",
        "",
        "Generated from [`sources.jsonl`](sources.jsonl) by `nomos library build`. Do not edit by hand.",
        "",
        f"Sources: {len(sources)} — read {counts['read']}, partial {counts['partial']}, unread {counts['unread']}, rejected {counts['rejected']}.",
        "",
        "| category | sources |",
        "|---|---|",
    ]
    lines += [f"| {name} | {value} |" for name, value in categories(sources).items()]
    lines += [
        "",
        f"Queue: {len(queue(sources)['items'])} pending (cap {QUEUE_CAP}"
        + (", **over cap**" if queue(sources)["over_cap"] else "") + ").",
        "",
        "## Adopted",
        "",
        "| source | mechanism | where |",
        "|---|---|---|",
    ]
    for entry in sorted(adopted, key=lambda e: e["id"]):
        lines.append(f"| [{entry['id']}]({entry['url']}) | {', '.join(entry['adopt'])} | {', '.join(entry.get('adopted_in', []))} |")
    if not adopted:
        lines.append("| — | — | — |")

    lines += ["", "## Queue", ""]
    items = queue(sources)["items"]
    if items:
        lines.append("| # | source | relevance | status | next action |")
        lines.append("|---|---|---|---|---|")
        for index, item in enumerate(items, start=1):
            lines.append(f"| {index} | {item['id']} | {item['relevance']} | {item['status']} | {item['next_action']} |")
    else:
        lines.append("Empty.")

    tagged = questions(sources)
    if tagged:
        lines += ["", "## Questions", ""]
        lines.append("| question | sources | by decision | by kind |")
        lines.append("|---|---|---|---|")
        for question, bucket in tagged.items():
            decisions = ", ".join(f"{k} {v}" for k, v in bucket["by_decision"].items())
            kinds = ", ".join(f"{k} {v}" for k, v in bucket["by_kind"].items())
            lines.append(f"| {question} | {bucket['sources']} | {decisions} | {kinds} |")

    for relevance in ("core", "useful", "peripheral", "rejected"):
        group = [s for s in sources if s.get("relevance") == relevance]
        if not group:
            continue
        lines += ["", f"## {relevance.capitalize()}", ""]
        lines.append("| source | year | status | claim |")
        lines.append("|---|---|---|---|")
        for entry in sorted(group, key=lambda e: e["id"]):
            lines.append(f"| [{entry['id']}]({entry['url']}) | {entry.get('year', '')} | {entry['status']} | {entry['claim']} |")
    lines.append("")
    return "\n".join(lines)


def build(sources: list[dict], write: bool = True) -> dict:
    registry_text = registry(sources)
    queue_payload = queue(sources)
    if write:
        REGISTRY.write_text(registry_text, encoding="utf-8")
        QUEUE.write_text(json.dumps(queue_payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return {"registry": registry_text, "queue": queue_payload}


def check() -> list[dict]:
    sources = load_sources()
    findings = validate(sources)
    built = build(sources, write=False)
    if REGISTRY.exists() and REGISTRY.read_text(encoding="utf-8") != built["registry"]:
        findings.append(refusals.finding("L8_REGISTRY_STALE", "library/REGISTRY.md", "a fresh build", "stale"))
    if QUEUE.exists():
        current = json.loads(QUEUE.read_text(encoding="utf-8"))
        if current != built["queue"]:
            findings.append(refusals.finding("L8_REGISTRY_STALE", "library/queue.json", "a fresh build", "stale"))
    return findings
