"""T-576 synthetic episode token economics; measured text tokenizer if provided, otherwise explicit UNKNOWN.

Input is an explicit list of per-decision records in JSON (path to array or {"steps": [...]}).
Each record is {step:int, bytes:int, tokens_tiktoken:int|null (optional), vision_tokens_estimate:int|null (optional)}.
Text byte/count values are measurements of a supplied record (not a provider bill or a count by this module).
No network/model/tool invocation. Vision tokens are always a caller-parametrized ESTIMATE, never tokenizer counts.
"""
from __future__ import annotations

import argparse
import json
import sys
from dataclasses import dataclass
from typing import Iterable


def validate_steps(steps: Iterable[dict]) -> list[dict]:
    out = []
    seen = set()
    for rec in steps:
        if not isinstance(rec, dict):
            raise ValueError("step record must be an object")
        step = rec.get("step")
        if type(step) is not int or step < 0 or step in seen:
            raise ValueError("step must be unique non-negative integer")
        seen.add(step)
        if type(rec.get("bytes")) is not int or rec["bytes"] < 0:
            raise ValueError("bytes must be non-negative integer")
        for fld in ("tokens_tiktoken", "vision_tokens_estimate"):
            value = rec.get(fld)
            if value is not None and (type(value) is not int or value < 0):
                raise ValueError(f"{fld} must be null or non-negative integer")
        out.append(dict(rec))
    return sorted(out, key=lambda r: r["step"])


@dataclass(frozen=True)
class Episode:
    """Support accounting applies per provider/model call, not across heterogeneous local tokenizers."""
    n: int
    first: int
    each: int
    overhead: int = 0
    tool_calls: int = 0
    decisions: int | None = None
    retries: int = 0
    resync_count: int = 0
    resync_each: int | None = None

    def verify(self) -> None:
        if type(self.n) is not int or self.n < 1:
            raise ValueError("N must be positive integer")
        for k in ("first", "each", "overhead", "retries", "resync_count"):
            if type(getattr(self, k)) is not int or getattr(self, k) < 0:
                raise ValueError(f"{k} must be non-negative integer")
        for k in ("tool_calls", "resync_each"):
            v = getattr(self, k)
            if v is not None and (type(v) is not int or v < 0):
                raise ValueError(f"{k} must be non-negative integer")
        if self.decisions is not None and (type(self.decisions) is not int or self.decisions < 1):
            raise ValueError("decisions must be positive integer or null")

    @property
    def decision_count(self) -> int:
        self.verify()
        return self.n if self.decisions is None else self.decisions

    @property
    def view_tokens(self) -> int:
        self.verify()
        if self.resync_count and self.resync_each is None:
            raise ValueError("resync happened, but its token cost is UNKNOWN; supply resync_each")
        return self.first + max(self.n - 1, 0) * self.each + self.overhead + self.tool_calls + self.retries + self.resync_count * (self.resync_each or 0)

    def tpd(self) -> float:
        return self.view_tokens / self.decision_count

    def explicit_body_tpd(self) -> float | None:
        """Bound the gross bytes contribution divided by decisions; NOT a token count."""
        # first is required even when N=1. Input records alone cannot split initial/full vs repeated frame.
        return None


def vision_cost(decisions: int, full_frame: int, vision: int | None = None, *, width: int = 1280, height: int = 720, tile: int = 28, per_image: int = 2, frames_per_decision: int = 1) -> int | None:
    """Caller-configurable ceiling-style tiling ASSUMPTION, not any provider's current formula.

    full_frame are nonvision text bytes per full screenshot step; only vision is estimated vision tokens.
    vision if present is a caller/calibration estimate per frame and bypasses the tiling assumption.
    """
    if not all(type(v) is int and v > 0 for v in (decisions, width, height)) or type(full_frame) is not int or full_frame < 0:
        raise ValueError("invalid dimensions or decisions")
    if type(tile) is not int or tile <= 0 or type(per_image) is not int or per_image < 0 or type(frames_per_decision) is not int or frames_per_decision < 1:
        raise ValueError("invalid tiling parameters")
    if vision is not None:
        if type(vision) is not int or vision < 0:
            raise ValueError("vision estimate must be non-negative integer")
        return decisions * (vision * frames_per_decision) + decisions * full_frame
    return decisions * (((width + tile - 1) // tile) * ((height + tile - 1) // tile) + per_image) * frames_per_decision + decisions * full_frame


def observed_episode(steps: list[dict], *, field: str = "tokens_tiktoken", first_index: int = 0, decisions: int | None = None) -> Episode:
    """Read real counts only when all decisions have a supplied count; otherwise explicit unknown."""
    pars = validate_steps(steps)
    if decisions is None:
        decisions = len(pars)
    if not pars or type(first_index) is not int or not 0 <= first_index < len(pars):
        raise ValueError("first view must reference a valid record")
    if field not in {"tokens_tiktoken"}:
        raise ValueError("only measured textual counter field is supported; vision is never a measured-text count")
    vals = [r.get(field) for r in pars]
    if any(v is None for v in vals):
        raise ValueError("UNKNOWN: some required token counts are missing; do not substitute bytes for tokens")
    if len(pars) == 1:
        first, each = vals[0], 0
    else:
        if first_index != 0:
            raise ValueError("only first-frame is a measured first; a nonfirst-only window requires caller explicit accounting")
        first = vals[first_index]
        each = vals[1]
        if any(v != each for v in vals[1:]):
            raise ValueError("heterogeneous per-step counts require a concrete per-step model, not assumption")
    return Episode(n=len(pars), first=first, each=each, decisions=decisions)


def _fmt(n):
    return "UNKNOWN" if n is None else f"{n:.3f}" if isinstance(n, float) else str(n)


def scenarios(n: int, *, full_frame: int = 0, t_full: int = 0, t_delta: int = 8, t_view: int = 16, vision: int | None = None, overhead: int = 0, tool_calls: int = 0, retries: int = 0, resync_count: int = 0, resync_each: int | None = None) -> dict:
    if not type(n) is int or n < 1 or any(type(x) is not int or x < 0 for x in (full_frame, t_full, t_delta, t_view, overhead, tool_calls, retries, resync_count)):
        raise ValueError("scenario amounts should be non-negative integers, N positive")
    if not type(t_full) is int or t_full < 0 or not type(t_delta) is int or t_delta < 0 or not type(t_view) is int or t_view < 0:
        raise ValueError("text token inputs must be non-negative integer assumptions")
    assert type(full_frame) is int and full_frame >= 0
    assert type(t_full) is int and t_full >= 0
    if type(t_delta) is not int or t_delta < 0 or type(t_view) is not int or t_view < 0:
        raise ValueError("text token assumptions must be non-negative integers")
    a0t = a1t = a0_total = None
    r0 = r1 = "UNKNOWN"
    if vision is not None and not (resync_count and resync_each is None):
        # Whole-vision branch is a hypothetical frame+text workload, NOT a rendering model of our snapshot.
        per_frame = tc_vision = (vision if vision is not None and type(vision) is int and vision >= 0 else None)
        if vision is not None and (type(vision) is not int or vision < 0):
            raise ValueError("vision estimate must be non-negative integer")
        if vision is not None:
            visible = per_frame + full_frame
            a0_total = n * visible + overhead + tool_calls + retries + resync_count * n * per_frame
            a0t = a0_total / n
            r0 = "SYNTHETIC_VISION_ESTIMATE"
    if not (resync_count and resync_each is None):
        resync_cost = n * t_full if resync_count else 0
        a1t = t_full + t_delta + t_view + (overhead + tool_calls + retries + resync_cost) / n
        r1 = "ESTIMATE_FULL_FRAME_COST_INCLUDED"
    raw = n * t_view + max(n - 1, 0) * t_delta
    return {"N": n, "A0_vision_per_frame_estimate": vision, "A0_total_estimate": a0_total, "A0_average_per_decision_estimate": a0t, "A0_status": r0, "A1_full_a0_text_only_total": None if a1t is None else a1t * n, "A1_full_a0_text_only_tpd": a1t, "A1_text_status": r1, "A1_L1_plus_delta_no_frame_raw_total": raw, "A1_L1_plus_delta_no_frame_tpd": raw / n, "inputs_unmeasured": True}


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--json", type=argparse.FileType("r", encoding="utf-8"), help="per-step synthetic JSON record array; no file writes")
    p.add_argument("--N", nargs="+", type=int, default=[5, 20, 50])
    p.add_argument("--full-frame-bytes", type=int, default=0)
    p.add_argument("--vision-full-frame", type=int, default=0)
    p.add_argument("--t-full", nargs="+", type=int, default=[1024, 2048])
    p.add_argument("--t-delta", type=int, default=8)
    p.add_argument("--t-view", type=int, default=16)
    p.add_argument("--vision-tokens", type=int, default=100)
    p.add_argument("--overhead", type=int, default=0)
    p.add_argument("--tool-calls", type=int, default=0)
    p.add_argument("--retries", type=int, default=0)
    p.add_argument("--resync-count", type=int, default=0)
    p.add_argument("--resync-each", type=int, default=None)
    args = p.parse_args(argv)
    try:
        result = {"status": "SYNTHETIC_ESTIMATE_ONLY", "scenarios": []}
        if args.json is not None:
            inp = json.load(args.json)
            steps = validate_steps(inp["steps"] if isinstance(inp, dict) else inp)
            result["input_records"] = len(steps)
            try:
                ep = observed_episode(steps)
                result["observed_text_episode"] = {"tokens": ep.view_tokens, "decisions": ep.decision_count, "TPD": ep.tpd(), "field": "caller_tokens_tiktoken"}
            except ValueError as exc:
                result["observed_text_episode"] = {"status": "UNKNOWN", "reason": str(exc)}
        for n in args.N:
            if n < 1:
                raise ValueError("N must be positive")
            for tf in args.t_full:
                for vt in ([args.vision_tokens] if args.vision_tokens is not None else [None]):
                    result["scenarios"].append({"t_full_frame_BASE_estimate": tf, **scenarios(n, full_frame=args.full_frame_bytes, t_full=tf, t_delta=args.t_delta, t_view=args.t_view, vision=vt if args.vision_tokens and args.vision_tokens > 0 else None, overhead=args.overhead, tool_calls=args.tool_calls, retries=args.retries, resync_count=args.resync_count, resync_each=args.resync_each)})
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0
    except (ValueError, TypeError, json.JSONDecodeError) as exc:
        print(f"invalid input: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
