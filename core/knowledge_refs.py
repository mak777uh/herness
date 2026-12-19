"""T-360 / D-143: task/goal ↔ knowledge references (smallest boundary slice).

T-356 owns the knowledge base (notes tree/graph).  This module defines and
tests the *reference side* only: read a minimal note catalog, append many-to-
many links, compute deterministic topic/tag/alias matches, and return backlinks.
No LLM, no invented links, no graph UI.

Catalog boundary (knowledge.json; T-356 may extend, unknown note fields are
tolerated on read): notes[] with id/title/summary + optional tags[], aliases[],
topic_tags[], link, task_refs[], goal_refs[].  Links can be added from either
side: central append-only links in knowledgerefs.json, or note.task_refs/
note.goal_refs in the catalog; both are explicit with source/reason.
"""
from __future__ import annotations

import json
import os
import re
import tempfile
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path

REFS_SCHEMA = "herness.knowledgerefs.r1"
LINK_OBJECT_TYPES = ("task", "goal")
AUTHORS = ("owner", "agent", "worker", "lead")
_AT_RE = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$")
_WORD_RE = re.compile(r"[a-z0-9а-я]+", re.IGNORECASE)


class KnowledgeRefsError(ValueError):
    pass


def utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _nonempty(value, where):
    if not isinstance(value, str) or not value.strip():
        raise KnowledgeRefsError(f"{where}: требуется непустая строка")
    return value


def _at(value, where):
    _nonempty(value, where)
    if not _AT_RE.match(value):
        raise KnowledgeRefsError(f"{where}: ожидалось UTC YYYY-MM-DDTHH:MM:SSZ")
    return value


def normalize_term(text: str) -> str:
    text = (text or "").lower().replace("ё", "е")
    return " ".join(text.split())


def _norm_words(text: str) -> list[str]:
    return _WORD_RE.findall(normalize_term(text))


def _str_list(value, where) -> list[str]:
    if value is None:
        return []
    if not isinstance(value, list):
        raise KnowledgeRefsError(f"{where}: ожидался список строк")
    out = []
    for item in value:
        out.append(_nonempty(item, where))
    return out


@dataclass
class KnowledgeNote:
    id: str
    title: str
    summary: str = ""
    tags: list[str] = field(default_factory=list)
    aliases: list[str] = field(default_factory=list)
    topic_tags: list[str] = field(default_factory=list)
    link: str = ""
    task_refs: list[str] = field(default_factory=list)
    goal_refs: list[str] = field(default_factory=list)

    def validate(self, where="note"):
        _nonempty(self.id, f"{where}.id")
        _nonempty(self.title, f"{where}.title")
        if not isinstance(self.summary, str):
            raise KnowledgeRefsError(f"{where}.summary: строка")
        for value in self.tags + self.aliases + self.topic_tags + self.task_refs + self.goal_refs:
            _nonempty(value, where)
        if not isinstance(self.link, str):
            raise KnowledgeRefsError(f"{where}.link: строка")

    def as_dict(self) -> dict:
        return {"id": self.id, "title": self.title, "summary": self.summary,
                "tags": self.tags, "aliases": self.aliases, "topic_tags": self.topic_tags,
                "link": self.link, "task_refs": self.task_refs, "goal_refs": self.goal_refs}

    @classmethod
    def from_dict(cls, data, where="note") -> "KnowledgeNote":
        if not isinstance(data, dict):
            raise KnowledgeRefsError(f"{where}: объект")
        note = cls(
            id=str(data.get("id", "")), title=str(data.get("title", "")),
            summary=str(data.get("summary", "") or ""),
            tags=_str_list(data.get("tags"), f"{where}.tags"),
            aliases=_str_list(data.get("aliases"), f"{where}.aliases"),
            topic_tags=_str_list(data.get("topic_tags"), f"{where}.topic_tags"),
            link=str(data.get("link", "") or ""),
            task_refs=_str_list(data.get("task_refs"), f"{where}.task_refs"),
            goal_refs=_str_list(data.get("goal_refs"), f"{where}.goal_refs"),
        )
        note.validate(where)
        return note


@dataclass
class KnowledgeCatalog:
    notes: list[KnowledgeNote] = field(default_factory=list)
    schema: str = ""
    source: str = ""

    @classmethod
    def load(cls, path: str | Path, *, missing_ok: bool = True) -> "KnowledgeCatalog":
        target = Path(path)
        if not target.exists():
            if missing_ok:
                return cls()
            raise KnowledgeRefsError(f"{target}: каталог заметок не найден")
        try:
            data = json.loads(target.read_text(encoding="utf-8"))
        except (OSError, UnicodeError, json.JSONDecodeError) as error:
            raise KnowledgeRefsError(f"{target}: некорректный JSON ({error})") from error
        if not isinstance(data, dict) or not isinstance(data.get("notes"), list):
            raise KnowledgeRefsError(f"{target}: ожидался объект с notes[]")
        notes = []
        seen = set()
        for i, raw in enumerate(data["notes"]):
            note = KnowledgeNote.from_dict(raw, f"notes[{i}]")
            if note.id in seen:
                raise KnowledgeRefsError(f"notes[{i}]: дублируется id {note.id}")
            seen.add(note.id)
            notes.append(note)
        return cls(notes=notes, schema=str(data.get("schema", "")), source=str(target))

    def by_id(self, note_id: str) -> KnowledgeNote | None:
        return next((n for n in self.notes if n.id == note_id), None)


@dataclass
class KnowledgeLink:
    id: str
    note_id: str
    object_id: str
    object_type: str
    author: str
    at: str
    reason: str = ""

    def validate(self, where="link"):
        _nonempty(self.id, f"{where}.id")
        _nonempty(self.note_id, f"{where}.note_id")
        _nonempty(self.object_id, f"{where}.object_id")
        if self.object_type not in LINK_OBJECT_TYPES:
            raise KnowledgeRefsError(f"{where}.object_type: task|goal")
        if self.author not in AUTHORS:
            raise KnowledgeRefsError(f"{where}.author: {AUTHORS}")
        _at(self.at, f"{where}.at")
        if not isinstance(self.reason, str):
            raise KnowledgeRefsError(f"{where}.reason: строка")

    def as_dict(self):
        return {"id": self.id, "note_id": self.note_id, "object_id": self.object_id,
                "object_type": self.object_type, "author": self.author, "at": self.at,
                "reason": self.reason}

    @classmethod
    def from_dict(cls, data, where="link") -> "KnowledgeLink":
        if not isinstance(data, dict):
            raise KnowledgeRefsError(f"{where}: объект")
        unknown = set(data) - {"id", "note_id", "object_id", "object_type", "author", "at", "reason"}
        if unknown:
            raise KnowledgeRefsError(f"{where}: неизвестные поля {sorted(unknown)}")
        link = cls(id=str(data.get("id", "")), note_id=str(data.get("note_id", "")),
                   object_id=str(data.get("object_id", "")), object_type=str(data.get("object_type", "")),
                   author=str(data.get("author", "")), at=str(data.get("at", "")),
                   reason=str(data.get("reason", "") or ""))
        link.validate(where)
        return link


@dataclass
class SuggestionState:
    id: str
    note_id: str
    object_id: str
    object_type: str
    state: str  # suggested | confirmed | rejected
    author: str
    at: str
    reason: str = ""

    def validate(self, where="suggestion_state"):
        _nonempty(self.id, f"{where}.id"); _nonempty(self.note_id, f"{where}.note_id")
        _nonempty(self.object_id, f"{where}.object_id")
        if self.object_type not in LINK_OBJECT_TYPES:
            raise KnowledgeRefsError(f"{where}.object_type: task|goal")
        if self.state not in ("suggested", "confirmed", "rejected"):
            raise KnowledgeRefsError(f"{where}.state: suggested|confirmed|rejected")
        if self.author not in AUTHORS:
            raise KnowledgeRefsError(f"{where}.author: {AUTHORS}")
        _at(self.at, f"{where}.at")
        if not isinstance(self.reason, str):
            raise KnowledgeRefsError(f"{where}.reason: строка")

    def as_dict(self):
        return {"id": self.id, "note_id": self.note_id, "object_id": self.object_id,
                "object_type": self.object_type, "state": self.state, "author": self.author,
                "at": self.at, "reason": self.reason}

    @classmethod
    def from_dict(cls, data, where="suggestion_state") -> "SuggestionState":
        if not isinstance(data, dict):
            raise KnowledgeRefsError(f"{where}: объект")
        required = {"id", "note_id", "object_id", "object_type", "state", "author", "at"}
        unknown = set(data) - (required | {"reason"})
        if unknown or required - set(data):
            raise KnowledgeRefsError(f"{where}: неизвестные/отсутствующие поля")
        row = cls(id=str(data["id"]), note_id=str(data["note_id"]), object_id=str(data["object_id"]),
                  object_type=str(data["object_type"]), state=str(data["state"]),
                  author=str(data["author"]), at=str(data["at"]), reason=str(data.get("reason", "") or ""))
        row.validate(where)
        return row


@dataclass
class KnowledgeRefsStore:
    schema: str = REFS_SCHEMA
    revision: int = 0
    updated_at: str = ""
    updated_by: str = "owner"
    links: list[KnowledgeLink] = field(default_factory=list)
    suggestion_states: list[SuggestionState] = field(default_factory=list)

    def validate(self):
        if self.schema != REFS_SCHEMA:
            raise KnowledgeRefsError(f"schema: ожидалось {REFS_SCHEMA}")
        if not isinstance(self.revision, int) or isinstance(self.revision, bool) or self.revision < 0:
            raise KnowledgeRefsError("revision: целое >= 0")
        if self.updated_at:
            _at(self.updated_at, "updated_at")
        _nonempty(self.updated_by, "updated_by")
        ids = set()
        seen = set()
        for i, link in enumerate(self.links):
            link.validate(f"links[{i}]")
            if link.id in ids:
                raise KnowledgeRefsError(f"links[{i}]: дублируется id")
            ids.add(link.id)
            key = (link.note_id, link.object_id)
            if key in seen:
                raise KnowledgeRefsError(f"links[{i}]: повторная связь note↔object")
            seen.add(key)
        state_ids = set()
        for i, state in enumerate(self.suggestion_states):
            state.validate(f"suggestion_states[{i}]")
            if state.id in state_ids:
                raise KnowledgeRefsError(f"suggestion_states[{i}]: дублируется id")
            state_ids.add(state.id)

    def as_dict(self):
        return {"schema": self.schema, "revision": self.revision, "updated_at": self.updated_at,
                "updated_by": self.updated_by, "links": [l.as_dict() for l in self.links],
                "suggestion_states": [s.as_dict() for s in self.suggestion_states]}

    @classmethod
    def from_dict(cls, data) -> "KnowledgeRefsStore":
        if not isinstance(data, dict):
            raise KnowledgeRefsError("root: объект")
        required = {"schema", "revision", "updated_at", "updated_by", "links"}
        unknown = set(data) - (required | {"suggestion_states"})
        missing = required - set(data)
        if unknown or missing:
            raise KnowledgeRefsError(f"root: неизвестные {sorted(unknown)}, отсутствуют {sorted(missing)}")
        if not isinstance(data["links"], list):
            raise KnowledgeRefsError("links: список")
        store = cls(schema=str(data["schema"]), revision=data["revision"],
                    updated_at=str(data["updated_at"]), updated_by=str(data["updated_by"]),
                    links=[KnowledgeLink.from_dict(l, f"links[{i}]") for i, l in enumerate(data["links"])],
                    suggestion_states=[SuggestionState.from_dict(s, f"suggestion_states[{i}]")
                                       for i, s in enumerate(data.get("suggestion_states", []))])
        store.validate()
        return store

    @classmethod
    def load(cls, path: str | Path, *, missing_ok: bool = True) -> "KnowledgeRefsStore":
        target = Path(path)
        if not target.exists():
            if missing_ok:
                return cls()
            raise KnowledgeRefsError(f"{target}: файл ссылок не найден")
        try:
            data = json.loads(target.read_text(encoding="utf-8"))
        except (OSError, UnicodeError, json.JSONDecodeError) as error:
            raise KnowledgeRefsError(f"{target}: некорректный JSON ({error})") from error
        return cls.from_dict(data)

    def _assert_append_only(self, target: Path):
        if not target.exists():
            return
        old = self.load(target)
        if [l.as_dict() for l in self.links[:len(old.links)]] != [l.as_dict() for l in old.links]:
            raise KnowledgeRefsError("append-only: существующие ссылки нельзя менять/удалять")
        if ([s.as_dict() for s in self.suggestion_states[:len(old.suggestion_states)]]
                != [s.as_dict() for s in old.suggestion_states]):
            raise KnowledgeRefsError("append-only: существующие suggestion_states нельзя менять/удалять")
        if self.revision < old.revision:
            raise KnowledgeRefsError("revision: нельзя уменьшать")

    def save(self, path: str | Path):
        self.validate()
        target = Path(path)
        target.parent.mkdir(parents=True, exist_ok=True)
        self._assert_append_only(target)
        payload = (json.dumps(self.as_dict(), ensure_ascii=False, indent=2) + "\n").encode("utf-8")
        fd, tmp = tempfile.mkstemp(prefix=target.name + ".", suffix=".tmp", dir=str(target.parent))
        try:
            with os.fdopen(fd, "wb") as handle:
                handle.write(payload); handle.flush(); os.fsync(handle.fileno())
            os.replace(tmp, target)
        except BaseException:
            try: os.unlink(tmp)
            except OSError: pass
            raise

    def append_link(self, note_id: str, object_id: str, object_type: str, *, author: str,
                    reason: str = "", at: str | None = None, entry_id: str | None = None,
                    catalog: KnowledgeCatalog | None = None,
                    known_object_ids: set[str] | None = None) -> KnowledgeLink:
        self.validate()
        _nonempty(note_id, "note_id"); _nonempty(object_id, "object_id")
        if object_type not in LINK_OBJECT_TYPES:
            raise KnowledgeRefsError("object_type: task|goal")
        if catalog is not None and catalog.by_id(note_id) is None:
            raise KnowledgeRefsError(f"{note_id}: заметка не найдена в каталоге")
        if known_object_ids is not None and object_id not in known_object_ids:
            raise KnowledgeRefsError(f"{object_id}: неизвестный объект")
        if any(l.note_id == note_id and l.object_id == object_id for l in self.links):
            raise KnowledgeRefsError(f"{note_id}↔{object_id}: связь уже существует")
        if author not in AUTHORS:
            raise KnowledgeRefsError(f"author: {AUTHORS}")
        timestamp = _at(at, "at") if at is not None else utc_now()
        ids = {l.id for l in self.links}
        lid = entry_id or ("kr-" + uuid.uuid4().hex[:12])
        if not isinstance(lid, str) or not lid.strip() or lid in ids:
            raise KnowledgeRefsError(f"id: пустой или уже существует {lid!r}")
        link = KnowledgeLink(id=lid, note_id=note_id, object_id=object_id, object_type=object_type,
                             author=author, at=timestamp, reason=(reason or "").strip())
        link.validate("link")
        self.links.append(link); self.revision += 1
        self.updated_at = timestamp; self.updated_by = author
        self.validate()
        return link

    def links_for_object(self, object_id: str) -> list[KnowledgeLink]:
        return [l for l in self.links if l.object_id == object_id]

    def links_for_note(self, note_id: str) -> list[KnowledgeLink]:
        return [l for l in self.links if l.note_id == note_id]

    def suggestion_state(self, note_id: str, object_id: str) -> str:
        latest = None
        for row in self.suggestion_states:
            if row.note_id == note_id and row.object_id == object_id:
                latest = row.state
        return latest or "suggested"

    def record_suggestion_state(self, note_id: str, object_id: str, object_type: str, state: str,
                                *, author: str, reason: str = "", at: str | None = None,
                                catalog: KnowledgeCatalog | None = None) -> SuggestionState:
        self.validate()
        if object_type not in LINK_OBJECT_TYPES:
            raise KnowledgeRefsError("object_type: task|goal")
        if state not in ("suggested", "confirmed", "rejected"):
            raise KnowledgeRefsError("state: suggested|confirmed|rejected")
        if author not in AUTHORS:
            raise KnowledgeRefsError(f"author: {AUTHORS}")
        if catalog is not None and catalog.by_id(note_id) is None:
            raise KnowledgeRefsError(f"{note_id}: заметка не найдена")
        timestamp = _at(at, "at") if at is not None else utc_now()
        ids = {s.id for s in self.suggestion_states}
        sid = "ks-" + uuid.uuid4().hex[:12]
        while sid in ids: sid = "ks-" + uuid.uuid4().hex[:12]
        row = SuggestionState(id=sid, note_id=note_id, object_id=object_id, object_type=object_type,
                              state=state, author=author, at=timestamp, reason=(reason or "").strip())
        row.validate("suggestion_state")
        self.suggestion_states.append(row); self.revision += 1
        self.updated_at = timestamp; self.updated_by = author
        return row

    def confirm_suggestion(self, note_id: str, object_id: str, object_type: str, *, author: str,
                           reason: str = "", at: str | None = None, catalog: KnowledgeCatalog | None = None):
        if catalog is not None and catalog.by_id(note_id) is None:
            raise KnowledgeRefsError(f"{note_id}: заметка не найдена")
        existing = next((l for l in self.links if l.note_id == note_id and l.object_id == object_id), None)
        if existing is None:
            existing = self.append_link(note_id, object_id, object_type, author=author,
                                        reason=reason or "подтверждено владельцем", at=at, catalog=catalog)
        self.record_suggestion_state(note_id, object_id, object_type, "confirmed", author=author,
                                     reason=reason or "подтверждено владельцем", at=at, catalog=catalog)
        return existing

    def reject_suggestion(self, note_id: str, object_id: str, object_type: str, *, author: str,
                          reason: str = "", at: str | None = None, catalog: KnowledgeCatalog | None = None):
        return self.record_suggestion_state(note_id, object_id, object_type, "rejected", author=author,
                                            reason=reason or "отклонено владельцем", at=at, catalog=catalog)


def _note_terms(note: KnowledgeNote) -> list[str]:
    terms = []
    for raw in note.tags + note.topic_tags + note.aliases:
        term = normalize_term(raw)
        if term and term not in terms:
            terms.append(term)
    return sorted(terms)


def auto_matches(note: KnowledgeNote, object_text: str) -> list[str]:
    """Deterministic topic/tag/alias matches. Returns matched terms (sorted)."""
    norm = normalize_term(object_text)
    words = set(_norm_words(object_text))
    matched = []
    for term in _note_terms(note):
        words_of_term = _norm_words(term)
        if not words_of_term:
            continue
        if len(words_of_term) == 1:
            # word-boundary prefix match (handles Russian inflection), not arbitrary substring
            t = words_of_term[0]
            if not (t in words or any(w.startswith(t) or (len(t) >= 5 and len(w) >= 5 and t.startswith(w)) for w in words)):
                continue
        elif term not in norm:
            continue
        matched.append(term)
    return matched


@dataclass
class KnowledgeRef:
    note_id: str
    title: str
    summary: str
    link: str
    source: str  # explicit | auto | note_ref
    reason: str
    object_id: str = ""
    object_type: str = ""
    author: str = ""
    at: str = ""
    state: str = "confirmed"

    def as_dict(self):
        return {"note_id": self.note_id, "title": self.title, "summary": self.summary,
                "link": self.link, "source": self.source, "reason": self.reason,
                "object_id": self.object_id, "object_type": self.object_type,
                "author": self.author, "at": self.at, "state": self.state}


def explicit_refs(catalog: KnowledgeCatalog, store: KnowledgeRefsStore, object_id: str,
                  *, object_type: str = "task") -> list[KnowledgeRef]:
    """Confirmed links only: central explicit store + note.task_refs/goal_refs."""
    notes = {n.id: n for n in catalog.notes}
    rows: dict[str, KnowledgeRef] = {}
    for link in store.links_for_object(object_id):
        note = notes.get(link.note_id)
        if note is None:
            rows[link.note_id] = KnowledgeRef(link.note_id, "(заметка не найдена)", "", "", "explicit",
                                               link.reason or "явная связь; заметка отсутствует в каталоге",
                                               object_id, link.object_type, link.author, link.at)
        else:
            rows[note.id] = KnowledgeRef(note.id, note.title, note.summary, note.link, "explicit",
                                          link.reason or "явная связь", object_id, link.object_type,
                                          link.author, link.at)
    for note in catalog.notes:
        refs = note.task_refs if object_type == "task" else note.goal_refs
        if object_id in refs and note.id not in rows:
            rows[note.id] = KnowledgeRef(note.id, note.title, note.summary, note.link, "note_ref",
                                         f"явная обратная ссылка {object_type}.refs в заметке",
                                         object_id, object_type, "note", "")
    for st in store.suggestion_states:
        if st.object_id != object_id or st.object_type != object_type:
            continue
        if store.suggestion_state(st.note_id, object_id) != "confirmed" or st.note_id in rows:
            continue
        note = notes.get(st.note_id)
        if note is None:
            continue
        rows[note.id] = KnowledgeRef(note.id, note.title, note.summary, note.link, "confirmed",
                                     "авто-совпадение подтверждено владельцем" +
                                     ((": " + st.reason) if st.reason else ""),
                                     object_id, object_type, st.author, st.at)
    return sorted(rows.values(), key=lambda r: (normalize_term(r.title), r.note_id))


def suggestions(catalog: KnowledgeCatalog, store: KnowledgeRefsStore, object_id: str,
                object_text: str = "", *, object_type: str = "task") -> list[KnowledgeRef]:
    """Deterministic auto matches that are NOT already confirmed explicit refs.
    These are visible hints only, never persisted as links and never called refs."""
    confirmed = {r.note_id for r in explicit_refs(catalog, store, object_id, object_type=object_type)}
    rows: list[KnowledgeRef] = []
    for note in catalog.notes:
        if note.id in confirmed:
            continue
        matched = auto_matches(note, object_text)
        if matched:
            state = store.suggestion_state(note.id, object_id)
            if state in ("rejected", "confirmed"):
                continue
            rows.append(KnowledgeRef(note.id, note.title, note.summary, note.link, "suggestion",
                                     "совпадение по теме/тегам/алиасам: " + ", ".join(matched),
                                     object_id, object_type, "deterministic", "", state="suggested"))
    return sorted(rows, key=lambda r: (normalize_term(r.title), r.note_id))


def relevant_refs(catalog: KnowledgeCatalog, store: KnowledgeRefsStore, object_id: str,
                  object_text: str = "", *, object_type: str = "task") -> list[KnowledgeRef]:
    """Display view: confirmed explicit refs first, then deterministic suggestions (hints)."""
    return explicit_refs(catalog, store, object_id, object_type=object_type) + suggestions(
        catalog, store, object_id, object_text, object_type=object_type)


def backlinks(catalog: KnowledgeCatalog, store: KnowledgeRefsStore, note_id: str,
              object_texts: dict[str, str] | None = None) -> list[dict]:
    """All links visible from a note: explicit central + note refs + (optional) auto matches."""
    note = catalog.by_id(note_id)
    if note is None:
        raise KnowledgeRefsError(f"{note_id}: заметка не найдена")
    out = []
    for link in store.links_for_note(note_id):
        out.append({"object_id": link.object_id, "object_type": link.object_type,
                    "source": "explicit", "reason": link.reason or "явная связь",
                    "author": link.author, "at": link.at})
    if note.task_refs and not any(x["object_id"] == i and x["object_type"] == "task" for x in out for i in note.task_refs):
        for obj in note.task_refs:
            out.append({"object_id": obj, "object_type": "task", "source": "note_ref",
                        "reason": "task_refs в заметке", "author": "note", "at": ""})
    if note.goal_refs:
        for obj in note.goal_refs:
            if not any(x["object_id"] == obj and x["object_type"] == "goal" for x in out):
                out.append({"object_id": obj, "object_type": "goal", "source": "note_ref",
                            "reason": "goal_refs в заметке", "author": "note", "at": ""})
    for obj_id, text in sorted((object_texts or {}).items()):
        if any(x["object_id"] == obj_id for x in out):
            continue
        matched = auto_matches(note, text)
        if matched:
            out.append({"object_id": obj_id, "object_type": "auto",
                        "source": "auto", "reason": "совпадение по теме/тегам/алиасам: " + ", ".join(matched),
                        "author": "deterministic", "at": ""})
    def key(x):
        return (0 if x["source"] != "auto" else 1, x["object_id"])
    return sorted(out, key=key)
