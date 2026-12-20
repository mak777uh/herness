"""T-590 AV-CODEBOOK — effect-contract ledger (R2 design, pure stdlib, synthetic only).

Records observed transitions of a UI verb on a role/pre_sig and produces Beta(alpha, beta)
posteriors for the predicted postcondition.  Statuses are strictly ``predicted`` (frequent
delta, little evidence), ``supported`` (posterior mean >= threshold), ``disputed`` (an
observation contradicted the predicted delta) or ``observed`` (ONLY after an explicitly
confirmed transition, ``confirmed=True``; never auto-promoted from predictions or ghosts).

Model
-----
* A "contract" for (role, verb) predicts a post-delta: the most frequent delta among the
  recorded transitions (verified or ghost; ties broken by signature).  This is what the
  ledger has seen most often, not a claimed success rate.
* Outcome evidence is per (role, verb, predicted delta): every ``observed=True`` transition
  compares the current prediction with the observed delta.  ``predicted_delta=...`` may
  override the expectation (used by the demo to score one fixed learned contract on every
  transition).  ``alpha = 1 + hits``, ``beta = 1 + misses``.
* Counters: ``(role, verb)`` totals (successes = hits vs the running prediction, failures =
  contradictions, total = all records incl. ghosts).  On a contradiction the ledger backs off
  to the ``(automation_id, verb)`` counter, which is also what ``predict(..., automation_id=...)``
  and ``posterior(..., automation_id=...)`` use to refine the role-level estimate.
* A contradiction opens one dispute record per (role, verb, predicted delta) and increments its
  count; disputes are never resolved automatically (``resolve_dispute`` is an audit note only).
* ECE (expected calibration error) on synthetic ghost transitions with 2-3 bins.

No runtime wiring, no file/network I/O.  Synthetic only: H-AV5 (real calibration) NOT claimed.
"""
from __future__ import annotations

import hashlib
import json
import math
from dataclasses import dataclass, asdict
from typing import Any, Iterable

LEDGER_SCHEMA = "agentview.effect-ledger.v1"
STATUS_PREDICTED = "predicted"
STATUS_SUPPORTED = "supported"
STATUS_OBSERVED = "observed"
STATUS_DISPUTED = "disputed"
STATUSES = (STATUS_PREDICTED, STATUS_SUPPORTED, STATUS_OBSERVED, STATUS_DISPUTED)
DEFAULT_SUPPORT_THRESHOLD = 0.75


def _canon(obj: Any) -> str:
    return json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False)


def delta_signature(delta: Any) -> str | None:
    """Canonical signature of a post-delta: dict | str | None.  None means 'unknown'."""
    if delta is None:
        return None
    if isinstance(delta, str):
        return delta.strip().lower()
    if isinstance(delta, dict):
        return ";".join(f"{k}={delta[k]!r}".lower() for k in sorted(delta))
    return str(delta).strip().lower()


def _role(pre_sig: Any) -> str:
    if isinstance(pre_sig, dict):
        return str(pre_sig.get("role") or pre_sig.get("kind") or pre_sig.get("control_type") or "unknown").lower()
    if isinstance(pre_sig, str):
        return pre_sig.split(":", 1)[0].strip().lower()
    return "unknown"


def _automation_id(pre_sig: Any) -> str | None:
    if isinstance(pre_sig, dict):
        for k in ("automation_id", "aid"):
            v = pre_sig.get(k)
            if isinstance(v, str) and v.strip():
                return v.strip()
    return None


@dataclass
class BetaPosterior:
    alpha: float
    beta: float

    @property
    def mean(self) -> float:
        return self.alpha / (self.alpha + self.beta)

    @property
    def samples(self) -> int:
        return max(0, int(round(self.alpha + self.beta - 2)))

    def interval95(self) -> tuple[float, float]:
        m = self.mean
        var = self.alpha * self.beta / ((self.alpha + self.beta) ** 2 * (self.alpha + self.beta + 1))
        sd = math.sqrt(var)
        return max(0.0, m - 1.96 * sd), min(1.0, m + 1.96 * sd)

    def to_dict(self) -> dict[str, Any]:
        return {"alpha": self.alpha, "beta": self.beta, "mean": round(self.mean, 6), "samples": self.samples}


@dataclass
class Counter:
    role: str
    verb: str
    successes: int = 0   # hits vs the running prediction
    failures: int = 0    # contradictions
    automation_id: str | None = None
    total: int = 0       # all recorded transitions (incl. ghosts)

    @property
    def key(self) -> str:
        return f"{self.role}|{self.verb}"

    def to_dict(self) -> dict[str, Any]:
        return {"role": self.role, "verb": self.verb, "successes": self.successes, "failures": self.failures,
                "automation_id": self.automation_id, "total": self.total}


@dataclass
class Dispute:
    role: str
    verb: str
    predicted: str
    observed: str
    pre_sig: str
    counter_key: str
    automation_id: str | None = None
    count: int = 1

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


class EffectLedger:
    """In-memory effect-contract ledger.  Deterministic: same calls -> same state and predictions."""

    def __init__(self, *, support_threshold: float = DEFAULT_SUPPORT_THRESHOLD):
        if not (0.0 < support_threshold <= 1.0):
            raise ValueError("support_threshold must be in (0, 1]")
        self.support_threshold = support_threshold
        self.counters: dict[tuple[str, str], Counter] = {}
        self.auto_counters: dict[tuple[str, str], Counter] = {}
        self.disputes: list[Dispute] = []
        self._outcomes: dict[tuple[str, str, str], list[int]] = {}       # (role, verb, delta) -> [hits, misses]
        self._auto_outcomes: dict[tuple[str, str, str], list[int]] = {}  # (automation_id, verb, delta) -> [hits, misses]
        self._observed: set[tuple[str, str, str]] = set()                # (role|verb:delta, verb, delta) confirmed
        self._transitions: list[dict[str, Any]] = []

    # ------------------------------------------------------------------ observation
    def _top_delta(self, role: str, verb: str) -> str | None:
        deltas = [t["post_delta"] for t in self._transitions if t["role"] == role and t["verb"] == verb and t.get("post_delta") is not None]
        if not deltas:
            return None
        counts: dict[str, int] = {}
        for d in deltas:
            counts[d] = counts.get(d, 0) + 1
        return sorted(counts.items(), key=lambda kv: (-kv[1], kv[0]))[0][0]

    def record_transition(self, pre_sig: Any, verb: str, post_delta: Any, observed: bool = True, *,
                          confirmed: bool = False, automation_id: str | None = None,
                          predicted_delta: Any | None = None) -> dict[str, Any]:
        """Record one transition.

        The expectation is ``predicted_delta`` if given (a caller-held contract), otherwise the
        running top delta of (role, verb) BEFORE this observation.  A verified observation
        (``observed=True``) that differs from the expectation is a contradiction → dispute; the
        same delta is a hit.  With no expectation yet there is nothing to contradict.
        ``observed=False`` (ghost) stores the delta as prediction evidence only (no outcome, no
        confirmed status).  ``confirmed=True`` only with ``observed=True`` and no contradiction
        makes the observed delta ``observed``.
        """
        role = _role(pre_sig)
        aid = automation_id or _automation_id(pre_sig)
        v = str(verb)
        obs_sig = delta_signature(post_delta)
        prediction_before = self.predict(pre_sig, v, automation_id=aid)
        expected_sig = delta_signature(predicted_delta) if predicted_delta is not None else prediction_before.get("predicted_delta")
        contradiction = expected_sig is not None and obs_sig is not None and expected_sig != obs_sig
        c = self.counters.setdefault((role, v), Counter(role=role, verb=v, automation_id=aid))
        if aid and c.automation_id is None:
            c.automation_id = aid
        ac = self.auto_counters.setdefault((aid, v), Counter(role=role, verb=v, automation_id=aid)) if aid else None
        if observed:
            c.total += 1
            if ac is not None:
                ac.total += 1
            if expected_sig is not None and obs_sig is not None:
                hit = not contradiction
                for table, key in ((self._outcomes, (role, v, expected_sig)), (self._auto_outcomes, (aid, v, expected_sig)) if aid else (None, None)):
                    if table is None:
                        continue
                    table.setdefault(key, [0, 0])[0 if hit else 1] += 1
                hit = not contradiction
                if hit:
                    c.successes += 1
                    if ac is not None:
                        ac.successes += 1
                else:
                    c.failures += 1
                    if ac is not None:
                        ac.failures += 1
            if confirmed and obs_sig is not None and not contradiction and not (predicted_delta is not None and expected_sig != prediction_before.get("predicted_delta")):
                # explicit confirmation counts only for the observed delta of the running prediction
                # (the first observation of a delta establishes the prediction; an overriding
                # predicted_delta cannot confirm a delta the ledger did not predict)
                self._observed.add((f"{role}|{v}:{obs_sig}", v, obs_sig))
            if contradiction:
                d = self._find_dispute(role, v, expected_sig)
                if d is not None:
                    d.count += 1
                else:
                    self.disputes.append(Dispute(role=role, verb=v, predicted=expected_sig, observed=obs_sig,
                                                 pre_sig=_canon(pre_sig) if isinstance(pre_sig, (dict, list)) else str(pre_sig),
                                                 counter_key=c.key, automation_id=aid))
        else:
            c.total += 1  # ghost: prediction evidence only
        self._transitions.append({"role": role, "verb": v, "pre_sig": _canon(pre_sig) if isinstance(pre_sig, (dict, list)) else str(pre_sig),
                                  "post_delta": obs_sig, "observed": bool(observed), "confirmed": bool(confirmed),
                                  "contradiction": contradiction, "automation_id": aid})
        after = self.predict(pre_sig, v, automation_id=aid)
        return {"key": c.key, "contradiction": contradiction, "prediction_before": prediction_before,
                "status": after["status"], "posterior": after["posterior"], "automation_id": aid,
                "expected_delta": expected_sig, "observed_delta": obs_sig}

    def _find_dispute(self, role: str, verb: str, predicted_sig: str | None) -> Dispute | None:
        for d in self.disputes:
            if d.role == role and d.verb == verb and d.predicted == predicted_sig:
                return d
        return None

    # ------------------------------------------------------------------ posterior / prediction
    def posterior(self, role: str, verb: str, automation_id: str | None = None, delta: Any | None = None) -> BetaPosterior:
        """Beta(1+hits, 1+misses) for the predicted delta of (role, verb): the delta argument or the
        most frequent recorded delta.  When ``automation_id`` is given, the posterior is computed from
        the outcome evidence recorded with that automation id (automation_id, verb, delta) — the
        backoff counter — instead of the pooled role-level one."""
        role = str(role).lower()
        v = str(verb)
        sig = delta_signature(delta) if delta is not None else self._top_delta(role, v)
        if sig is None:
            return BetaPosterior(1.0, 1.0)
        if automation_id:
            ao = self._auto_outcomes.get((automation_id, v, sig))
            s, f = (ao if ao is not None else (0, 0))
            return BetaPosterior(1.0 + s, 1.0 + f)
        s, f = self._outcomes.get((role, v, sig), [0, 0])
        return BetaPosterior(1.0 + s, 1.0 + f)

    def predict(self, pre_sig: Any, verb: str, *, automation_id: str | None = None, delta: Any | None = None) -> dict[str, Any]:
        role = _role(pre_sig)
        aid = automation_id or _automation_id(pre_sig)
        v = str(verb)
        predicted_delta = delta_signature(delta) if delta is not None else self._top_delta(role, v)
        post = self.posterior(role, v, automation_id=aid, delta=predicted_delta)
        c = self.counters.get((role, v))
        outs = self._outcomes.get((role, v, predicted_delta), [0, 0]) if predicted_delta is not None else [0, 0]
        dispute_here = any(d.role == role and d.verb == v and d.predicted == predicted_delta for d in self.disputes) and outs[1] > 0
        confirmed = predicted_delta is not None and (f"{role}|{v}:{predicted_delta}", v, predicted_delta) in self._observed
        if confirmed:
            status = STATUS_OBSERVED
        elif dispute_here:
            status = STATUS_DISPUTED
        elif post.samples > 0 and post.mean >= self.support_threshold:
            status = STATUS_SUPPORTED
        else:
            status = STATUS_PREDICTED
        return {"role": role, "verb": v, "automation_id": aid, "posterior": post.to_dict(),
                "predicted_delta": predicted_delta, "status": status, "counter": c.to_dict() if c else None}

    def status_of(self, pre_sig: Any, verb: str, *, automation_id: str | None = None) -> str:
        return self.predict(pre_sig, verb, automation_id=automation_id)["status"]

    def resolve_dispute(self, index: int, *, by: str) -> dict[str, Any]:
        """Manual, explicit resolution by a human/caller (recorded as an audit note; status is not changed)."""
        d = self.disputes[index]
        d_dict = d.to_dict()
        d_dict["resolved_by"] = str(by)
        self._transitions.append({"resolution": d_dict})
        return d_dict

    def disputes_for(self, role: str, verb: str) -> list[Dispute]:
        return [d for d in self.disputes if d.role == str(role).lower() and d.verb == str(verb)]

    def serialise(self) -> str:
        return _canon({"schema": LEDGER_SCHEMA, "support_threshold": self.support_threshold,
                       "counters": [c.to_dict() for c in sorted(self.counters.values(), key=lambda x: (x.role, x.verb))],
                       "auto_counters": [c.to_dict() for c in sorted(self.auto_counters.values(), key=lambda x: (x.automation_id or "", x.verb))],
                       "disputes": [d.to_dict() for d in self.disputes],
                       "observed": sorted(";".join(x) for x in self._observed)})

    def sha256(self) -> str:
        return hashlib.sha256(self.serialise().encode("utf-8")).hexdigest()


# ---------------------------------------------------------------------------
# ECE on transitions (synthetic ghost transitions)
# ---------------------------------------------------------------------------
def ece(confidences: Iterable[float], correct: Iterable[bool], bins: int = 3) -> dict[str, Any]:
    """Expected calibration error with ``bins`` equal-width bins ([lo, hi) except the last closed at 1).
    Returns {ece, n, bins, reliability[{bin, lo, hi, n, confidence, accuracy}]}.  Empty input -> ece None."""
    conf = [min(1.0, max(0.0, float(c))) for c in confidences]
    corr = [bool(x) for x in correct]
    if len(conf) != len(corr):
        raise ValueError("confidences and correct must have the same length")
    if bins < 1:
        raise ValueError("bins must be >= 1")
    n = len(conf)
    if n == 0:
        return {"ece": None, "n": 0, "bins": bins, "reliability": []}
    edges = [i / bins for i in range(bins + 1)]
    rel = []
    total = 0.0
    for b in range(bins):
        lo, hi = edges[b], edges[b + 1]
        idx = [i for i, c in enumerate(conf) if (lo <= c < hi) or (b == bins - 1 and c == hi)]
        if not idx:
            rel.append({"bin": b, "lo": round(lo, 6), "hi": round(hi, 6), "n": 0, "confidence": None, "accuracy": None})
            continue
        pc = sum(conf[i] for i in idx) / len(idx)
        pa = sum(1 for i in idx if corr[i]) / len(idx)
        total += (len(idx) / n) * abs(pc - pa)
        rel.append({"bin": b, "lo": round(lo, 6), "hi": round(hi, 6), "n": len(idx), "confidence": round(pc, 6), "accuracy": round(pa, 6)})
    return {"ece": round(total, 6), "n": n, "bins": bins, "reliability": rel}


def success_label(target: dict[str, Any], observed_post: dict[str, Any]) -> bool:
    """Whether the observed post state satisfies the target postcondition dict (subset match)."""
    return all(observed_post.get(k) == v for k, v in target.items())
