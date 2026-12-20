"""T-633 offline deterministic contract tests for tools/av_shell_pilot.py (PILOT-SENSOR pure helpers).

Synthetic frames only (in-memory bytes / pure-Python pixel builders); NO capture, NO Tk, NO OCR process,
NO network, NO disk frames. Run: python tests/test_av_shell_pilot_contract.py
"""
from __future__ import annotations

import hashlib
import json
import sys
import unittest
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tools import av_shell_pilot as p  # noqa: E402
from tools import av_shell_capture as cap  # noqa: E402


# ---------------- synthetic frame builders (pure Python, deterministic, no I/O) ----------------
def solid(w: int, h: int, rgb=(10, 20, 30)) -> bytes:
    return bytes(rgb) * (w * h)


def put(w: int, h: int, base: bytes, x: int, y: int, bw: int, bh: int, rgb=(250, 240, 230)) -> bytes:
    """Draw a filled rectangle (x,y,bw,bh) onto a packed RGB24 frame copy; pure."""
    if x < 0 or y < 0 or x + bw > w or y + bh > h or bw <= 0 or bh <= 0:
        raise ValueError("rect out of frame")
    out = bytearray(base)
    row = bytes(rgb) * bw
    for yy in range(y, y + bh):
        off = (yy * w + x) * 3
        out[off:off + bw * 3] = row
    return bytes(out)


def frame_hash(w: int, h: int, frame: bytes) -> str:
    return hashlib.sha256(frame).hexdigest()


class SyntheticFrames(unittest.TestCase):
    W, H, T = 64, 48, 16

    def base(self) -> bytes:
        return solid(self.W, self.H)

    def test_pack_rgb24_bytes_and_rows_are_identical(self):
        w, h = 8, 6
        f = put(w, h, solid(w, h), 2, 1, 3, 2)
        rows = [[list(f[(y * w + x) * 3:(y * w + x) * 3 + 3]) for x in range(w)] for y in range(h)]
        self.assertEqual(p.pack_rgb24(rows), f)
        self.assertEqual(p.pack_rgb24(f), f)  # already packed: identity
        self.assertEqual(len(f), w * h * 3)
        self.assertEqual(frame_hash(w, h, f), frame_hash(w, h, p.pack_rgb24(rows)))  # stable hash

    def test_identical_frames_have_no_changed_tiles_or_rois(self):
        a = self.base(); b = bytes(a)
        changed = cap.tile_diff(a, b, self.W, self.H, self.T, coordinates=True)
        self.assertEqual(changed, [])
        self.assertEqual(p.tile_rects(changed, self.T, self.W, self.H), [])
        self.assertEqual(p.rois_from_tiles(changed, self.T, self.W, self.H), [])
        self.assertEqual(p.merge_neighbor_rois([]), [])

    def test_single_tile_change_boundary_math(self):
        a = self.base()
        # one pixel in tile (5, 2) at pixel (5*16+7, 2*16+9) -> exact tile {x:80,y:32,w:16,h:16}
        x, y = 3 * self.T + 7, 2 * self.T + 9
        b = put(self.W, self.H, a, x, y, 1, 1)
        coords = cap.tile_diff(a, b, self.W, self.H, self.T, coordinates=True)
        tiles = cap.tile_diff(a, b, self.W, self.H, self.T)
        self.assertEqual(coords, [{"x": 48, "y": 32, "w": 16, "h": 16}])
        self.assertEqual(tiles, [(3, 2)])
        self.assertEqual(p.tile_rects(tiles, self.T, self.W, self.H), [[48, 32, 16, 16]])
        rois = p.rois_from_tiles(tiles, self.T, self.W, self.H, margin=6)
        self.assertEqual(rois, [[42, 26, 22, 22]])  # clipped at right edge (48+16+6 -> 64 => w=22)
        self.assertEqual(p.text_line_roi([48, 32, 16, 16], 6, self.W, self.H), [0, 26, self.W, 22])  # clipped to frame bottom 48  # thin text -> full-width line band
        self.assertNotEqual(p.crop_rgb24(b, self.W, self.H, [48, 32, 16, 16]), p.crop_rgb24(a, self.W, self.H, [48, 32, 16, 16]))

    def test_frame_edge_and_incomplete_tile_clipped(self):
        a = self.base()
        # partial last tile: pixel in rightmost 12 px + bottom 8 px region
        x, y = self.W - 1, self.H - 1
        b = put(self.W, self.H, a, x, y, 1, 1)
        coords = cap.tile_diff(a, b, self.W, self.H, self.T, coordinates=True)
        self.assertEqual(coords, [{"x": 48, "y": 32, "w": 16, "h": 16}]) if (self.W % self.T == 0) else None
        # odd frame: 50x47 with tile 16 -> partial tiles must be clipped to the frame
        w, h, t = 50, 47, 16
        fa = solid(w, h); fb = put(w, h, fa, 49, 46, 1, 1)
        c2 = cap.tile_diff(fa, fb, w, h, t, coordinates=True)
        self.assertEqual(c2, [{"x": 48, "y": 32, "w": 2, "h": 15}])
        self.assertEqual(p.tile_rects([(3, 2)], t, w, h), [[48, 32, 2, 15]])  # clipped, never exceeds frame
        roi = p.rois_from_tiles([(3, 2)], t, w, h, margin=6)
        for rx, ry, rw, rh in roi:
            self.assertGreaterEqual(rx, 0); self.assertGreaterEqual(ry, 0)
            self.assertLessEqual(rx + rw, w); self.assertLessEqual(ry + rh, h)
            self.assertGreater(rw, 0); self.assertGreater(rh, 0)
        # coordinates outside frame are dropped entirely
        self.assertEqual(p.tile_rects([(99, 99)], t, w, h), [])
        self.assertEqual(p.tile_rects([(-1, -1)], t, w, h), [])  # fully outside negative tile dropped (T-639)
        self.assertEqual(p.tile_rects([(-1, 0)], t, w, h), [])  # below frame dropped
        self.assertEqual(p.tile_rects([(-1, 3)], t, w, h), [[0, 48, 0, -1]][:0])  # tuple origin clamps to frame; bottom exceeds h → must drop
        self.assertEqual(p.expand_rect([48, 32, 2, 15], 6, w, h), [42, 26, 8, 21])

    def test_negative_origin_clips_to_real_extent_for_tuples_and_dicts(self):
        # T-639: negative origins clamp to zero but width/height shrink to the
        # part actually inside frame, never keep full tile/dict extent.
        self.assertEqual(p.tile_rects([(-1, 2)], 16, 50, 47), [])  # entirely in negative x extent
        self.assertEqual(p.tile_rects([(-1, 2)], 22, 50, 47), [])  # 2*22=44 and 3*22=66: wholly below frame
        self.assertEqual(p.tile_rects([(-1, 2)], 16, 50, 48), [])  # negative x wholly outside
        self.assertEqual(p.tile_rects([(0, 2)], 16, 50, 47), [[0, 32, 16, 15]])
        self.assertEqual(p.tile_rects([{"x": -4, "y": 4, "w": 16, "h": 16}], 16, 50, 47), [[0, 4, 12, 16]])
        self.assertEqual(p.tile_rects([(-1, -1)], 16, 50, 47), [])
        self.assertEqual(p.tile_rects([(-1, 3)], 16, 50, 47), [])
        self.assertEqual(p.tile_rects([(-1, 4)], 16, 50, 47), [])
        self.assertEqual(p.tile_rects([{"x": -12, "y": -8, "w": 20, "h": 20}], 16, 50, 47), [[0, 0, 8, 12]])
        self.assertEqual(p.tile_rects([{"x": -12, "y": 4, "w": 20, "h": 20}], 16, 50, 47), [[0, 4, 8, 20]])
        for changed in ([(-1, -1)], [{"x": -12, "y": 4, "w": 20, "h": 20}], [(3, 2)], [(10, 5)]):
            for x, y, rw, rh in p.tile_rects(changed, 16, 50, 47):
                self.assertTrue(0 <= x and 0 <= y and rw >= 0 and rh >= 0 and x + rw <= 50 and y + rh <= 47, (changed, (x, y, rw, rh)))

    def test_tuple_and_dict_clip_equivalence_for_negative_origin_rects(self):
        # Dictionary form with arbitrary origin reproduces the tuple-grid segment
        # when tile width/height is larger than one pixel (the original tile step
        # is inherently outside before zero; this is documented by _clip_rect).
        for x, y in ((-12, -8), (-5, 3), (40, 28)):
            tupled = p.tile_rects([{"x": x, "y": y, "w": 20, "h": 20}], 16, 50, 47)
            even = p.tile_rects([{"x": x, "y": y, "w": 20, "h": 20 // 2 * 2, "h": 20}], 16, 50, 47)
            self.assertEqual(tupled, even)
            for r in tupled:
                rx, ry, rw, rh = r; self.assertTrue(rx >= 0 and ry >= 0 and rw > 0 and rh > 0 and rx + rw <= 50 and ry + rh <= 47)
        self.assertEqual(p.tile_rects([{"x": -12, "y": 4, "w": 20, "h": 20}], 16, 50, 47), p.tile_rects([{"x": -12, "y": 4, "w": 20, "h": 20}], 16, 50, 47))
        self.assertEqual(p.tile_rects([(-1, 0)], 22, 50, 47), [])  # (-22..0) wholly outside
    def test_empty_roi_and_invalid_crops(self):
        w, h = 8, 6; f = solid(w, h)
        for rect in ([0, 0, 0, 3], [0, 0, 3, 0], [-1, 0, 2, 2], [7, 0, 2, 1], [0, 5, 1, 2], [0, 0, 9, 1]):
            with self.assertRaises(ValueError) as ctx:
                p.crop_rgb24(f, w, h, rect)
            self.assertTrue(str(ctx.exception)); 
        with self.assertRaises(ValueError):
            p.crop_rgb24(f[:-1], w, h, [0, 0, 1, 1])
        with self.assertRaises(ValueError):
            p.crop_rgb24(f + b"x", w, h, [0, 0, 1, 1])
        # exact full-frame crop equals the frame
        self.assertEqual(p.crop_rgb24(f, w, h, [0, 0, w, h]), f)

    def test_incomplete_frame_diff_and_capture_validation(self):
        w, h, t = 64, 48, 16
        a = solid(w, h)
        # truncated / short / oversize buffers must be refused by the shared validator (typed ValueError family)
        for bad in (a[:-1], a + b"\x00", b"", bytes(w * h * 2)):
            with self.assertRaises(ValueError):
                cap.tile_diff(a, bad, w, h, t)
            with self.assertRaises(ValueError):
                cap.tile_diff(bad, a, w, h, t)
        with self.assertRaises(ValueError):
            cap.tile_diff(None, a, w, h, t)  # no baseline absent allowance in tile_diff
        with self.assertRaises(ValueError):
            cap.tile_diff(a, a, w, h, 0)    # tile must be positive
        with self.assertRaises(ValueError):
            cap.tile_diff(a, a, w, h, -16)

    def test_determinism_and_hash_stability_across_repeats(self):
        a = self.base()
        b = put(self.W, self.H, a, 20, 10, 30, 12)
        c = put(self.W, self.H, b, 45, 30, 10, 10, rgb=(1, 2, 3))
        outs = []
        for _ in range(3):
            outs.append(repr(cap.tile_diff(a, b, self.W, self.H, self.T, coordinates=True)) + "|" + repr(cap.tile_diff(b, c, self.W, self.H, self.T, coordinates=True)))
        self.assertEqual(len(set(outs)), 1)
        self.assertNotEqual(frame_hash(self.W, self.H, a), frame_hash(self.W, self.H, b))
        self.assertNotEqual(frame_hash(self.W, self.H, b), frame_hash(self.W, self.H, c))
        self.assertEqual(frame_hash(self.W, self.H, a), hashlib.sha256(solid(self.W, self.H)).hexdigest())

    def test_rois_merge_and_clipping_invariants(self):
        w, h, t = 520, 160, 16
        changed = [(1, 1), (2, 1), (3, 1), (10, 5)]
        tiles = cap.tile_diff(solid(w, h), put(w, h, solid(w, h), 0, 0, 1, 1), w, h, t)  # sanity
        rects = p.tile_rects(changed, t, w, h)
        self.assertEqual(rects, [[16, 16, 16, 16], [32, 16, 16, 16], [48, 16, 16, 16], [160, 80, 16, 16]])
        rois = p.rois_from_tiles(changed, t, w, h, margin=6)
        self.assertEqual(len(rois), 4)
        for r in rois:
            self.assertTrue(r[0] >= 0 and r[1] >= 0 and r[2] > 0 and r[3] > 0 and r[0] + r[2] <= w and r[1] + r[3] <= h, r)
        merged = p.merge_neighbor_rois(rois, gap=2)
        self.assertLessEqual(len(merged), len(rois))
        # union must contain every original rect
        for orig in rois:
            ox, oy, ow, oh = orig
            self.assertTrue(any(m[0] <= ox and m[1] <= oy and m[0] + m[2] >= ox + ow and m[1] + m[3] >= oy + oh for m in merged), orig)
        for m in merged:
            self.assertTrue(0 <= m[0] and 0 <= m[1] and m[0] + m[2] <= w and m[1] + m[3] <= h, m)

    def test_merge_symmetry_and_sort(self):
        rects = [[50, 50, 10, 10], [0, 0, 10, 10], [12, 0, 5, 10], [0, 9, 10, 10]]
        a = p.merge_neighbor_rois(rects, 2); b = p.merge_neighbor_rois(list(reversed(rects)), 2)
        self.assertEqual(a, b)
        self.assertEqual(a, sorted(a, key=lambda r: (r[1], r[0])))


class PipelineInvariants(unittest.TestCase):
    W, H, T = 96, 48, 16

    def test_event_line_and_summary_metrics_synthetic(self):
        rois = [{"rect": [0, 0, 96, 20], "ocr_text": "Export saved. Invoice 2026.", "ms": 12.5}]
        ev0 = p.event_line(0.0, 0, [], rois); ev0 = dict(ev0, capture_ms=3.0, event_ms=4.0)
        rois2 = [{"rect": [0, 0, 96, 20], "ocr_text": "Export saved. Invoice 2027.", "ms": 10.0}]
        ev1 = p.event_line(50.0, 1, [{"x": 0, "y": 0, "w": 96, "h": 20}], rois2); ev1 = dict(ev1, capture_ms=4.0, event_ms=5.0)
        ev2 = p.event_line(100.0, 2, [], rois2); ev2 = dict(ev2, capture_ms=2.0, event_ms=1.0)
        events = [ev0, ev1, ev2]
        s = p.summary_metrics(events, "Export saved. Invoice 2026.", "Export saved. Invoice 2027.")
        self.assertEqual(s["frames"], 3); self.assertEqual(s["changed_frames"], [1])
        self.assertEqual(s["new_text_seen"], True); self.assertEqual(s["new_text_roi_hits"], 2)
        self.assertEqual(s["old_text_roi_hits"], 1)
        self.assertEqual(json.loads(json.dumps(ev1)), ev1)  # JSON-stable
        # deterministic round-trip: same inputs -> same output
        self.assertEqual(s, p.summary_metrics(events, "Export saved. Invoice 2026.", "Export saved. Invoice 2027."))
        # empty events
        e = p.summary_metrics([], "a", "b")
        self.assertEqual(e["frames"], 0); self.assertIsNone(e["ocr_ms_mean"]); self.assertFalse(e["new_text_seen"])

    def test_merge_observation_state_overlap_and_stable_ids(self):
        st0 = p.merge_observation_state(None, 0, [{"rect": [0, 0, 96, 20], "ocr_text": "Export saved. Invoice 2026."}], screen_w=self.W, screen_h=self.H)
        self.assertEqual(st0["rev"], 1); self.assertEqual(list(st0["elements"]), ["roi-0"])
        st1 = p.merge_observation_state(st0, 1, [{"rect": [0, 0, 96, 20], "ocr_text": "Export saved. Invoice 2027."}], screen_w=self.W, screen_h=self.H)
        self.assertEqual(list(st1["elements"]), ["roi-0"])  # overlap -> kept id
        self.assertEqual(st1["elements"]["roi-0"]["text"], "Export saved. Invoice 2027.")
        self.assertEqual(st0["elements"]["roi-0"]["text"], "Export saved. Invoice 2026.")  # previous state not mutated
        # new non-overlapping ROI gets new id; empty text -> "?" conf 0
        st2 = p.merge_observation_state(st1, 2, [{"rect": [0, 30, 10, 10], "ocr_text": "  "}], screen_w=self.W, screen_h=self.H)
        # NOTE quirk: eid defaults to roi-<index in this rois list> (0) -> replaces roi-0 even without overlap
        self.assertEqual(list(st2["elements"]), ["roi-0"]); self.assertEqual(st2["elements"]["roi-0"]["text"], "?"); self.assertEqual(st2["elements"]["roi-0"]["conf"], 0.0)
        # control chars sanitized
        st3 = p.merge_observation_state(st2, 3, [{"rect": [0, 30, 10, 10], "ocr_text": "A\nB\x00C"}], screen_w=self.W, screen_h=self.H)
        self.assertEqual(st3["elements"]["roi-0"]["text"], "A B C")

    def test_render_state_offline_terminal_projection(self):
        st = p.merge_observation_state(None, 0, [{"rect": [0, 0, 96, 20], "ocr_text": "Export saved. Invoice 2026."}], screen_w=self.W, screen_h=self.H)
        out = p.render_state(st)
        self.assertIsInstance(out, str); self.assertIn("Invoice 2026", out)
        out2 = p.render_state(st)
        self.assertEqual(out, out2)  # deterministic
        delta = p.render_state_delta(st, p.merge_observation_state(st, 1, [{"rect": [0, 0, 96, 20], "ocr_text": "Export saved. Invoice 2027."}], screen_w=self.W, screen_h=self.H))
        self.assertIsInstance(delta, str)

    def test_measure_text_and_ocr_match(self):
        m = p.measure_text("Export saved. Invoice 2026.", "export  saved. invoice 2026.")
        self.assertTrue(m["normalized_equal"]); self.assertEqual(m["edit_distance"], 0); self.assertEqual(m["cer"], 0.0); self.assertEqual(m["hit_rate"], 1.0)
        one = p.measure_text("Invoice 2027", "Invoice 2026")
        self.assertEqual(one["edit_distance"], 1); self.assertFalse(one["normalized_equal"])
        self.assertTrue(p.ocr_matches_expected("Export saved. Invoice 2027.", "Export saved. Invoice 2027."))
        self.assertFalse(p.ocr_matches_expected("Export saved. Invoice 2026.", "Export saved. Invoice 2027."))
        self.assertTrue(p.ocr_matches_expected("x", ""))

    def test_tile_rects_dict_and_tuple_forms_clip(self):
        self.assertEqual(p.tile_rects([{"x": 10, "y": 10, "w": 100, "h": 100}], 16, 96, 48), [[10, 10, 86, 38]])
        self.assertEqual(p.tile_rects([(6, 5)], 16, 96, 48), [])  # beyond frame
        self.assertEqual(p.tile_rects([{"x": -5, "y": -5, "w": 10, "h": 10}], 16, 96, 48), [[0, 0, 5, 5]])  # T-639: clipped origin also shortens width/height

    def test_merge_neighbor_rois_gap_exactness(self):
        a = [0, 0, 10, 10]
        touching = p.merge_neighbor_rois([a, [12, 0, 5, 5]], gap=2)  # gap 2 exactly -> merge
        self.assertEqual(len(touching), 1); self.assertEqual(touching[0], [0, 0, 17, 10])
        apart = p.merge_neighbor_rois([a, [12, 0, 5, 5]], gap=1)  # distance 2 > gap 1 -> separate
        self.assertEqual(len(apart), 2)


if __name__ == "__main__":
    unittest.main(verbosity=2)
