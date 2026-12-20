"""T-576 arithmetic on caller-supplied synthetic token costs; not provider/model/benchmark measurement."""
import json
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import av_token_cost as tc


class EpisodeArithmetic(unittest.TestCase):
    def test_a0_full_repeated_each_decision(self):
        a0 = tc.scenarios(20, vision=1000)
        self.assertEqual(a0["A0_total_estimate"], 20000)
        self.assertEqual(a0["A0_average_per_decision_estimate"], 1000)

    def test_n_first_each(self):
        e = tc.Episode(n=20, first=650, each=50)
        self.assertEqual(e.view_tokens, 1600)
        self.assertEqual(e.tpd(), 80)

    def test_n_1_does_not_repeat_initial_view(self):
        self.assertEqual(tc.Episode(n=1, first=100, each=999).view_tokens, 100)

    def test_deltas_count_n_minus_one(self):
        d = tc.scenarios(20, t_full=1000, t_view=32, t_delta=24)
        # 20 first views plus 19 subsequent deltas includes the first stage cost, not latest-only.
        self.assertEqual(d["A1_L1_plus_delta_no_frame_raw_total"], 20 * 32 + 19 * 24)
        self.assertEqual(d["A1_full_a0_text_only_total"], 20 * 1000 + 20 * 32 + 20 * 24)
        self.assertEqual(d["A1_L1_plus_delta_no_frame_raw_total"], 1096)
        # Deliberately NOT treated as a measured/tokenized AgentView delta stream.

    def test_overhead_once_tool_and_retry_all_included(self):
        e = tc.Episode(n=20, first=100, each=15, overhead=250, tool_calls=32, retries=11)
        self.assertEqual(e.view_tokens, 100 + 19 * 15 + 250 + 32 + 11)
        self.assertEqual(e.tpd(), e.view_tokens / 20)

    def test_resync_counts_full_view_not_only_delta(self):
        e = tc.Episode(n=20, first=100, each=15, resync_count=3, resync_each=100)
        self.assertEqual(e.view_tokens, 100 + 19 * 15 + 3 * 100)

    def test_missing_resync_cost_is_unknown_not_zero(self):
        with self.assertRaisesRegex(ValueError, "UNKNOWN"):
            tc.Episode(n=20, first=100, each=15, resync_count=1).tpd()

    def test_decisions_denominator_never_hidden(self):
        e = tc.Episode(n=20, first=100, each=10, decisions=5)
        self.assertEqual(e.tpd(), e.view_tokens / 5)
        self.assertEqual(e.decision_count, 5)
        for bad in (0, -1, True, 1.0):
            with self.assertRaises(ValueError): tc.Episode(n=1, first=10, each=0, decisions=bad).tpd()

    def test_missing_tokens_not_bytes_substitution(self):
        with self.assertRaisesRegex(ValueError, "UNKNOWN"):
            tc.observed_episode([{"step": 1, "bytes": 12276, "tokens_tiktoken": None}])

    def test_real_counter_numbers_only_from_input(self):
        ep = tc.observed_episode([{"step": 1, "bytes": 10, "tokens_tiktoken": 7}, {"step": 2, "bytes": 4, "tokens_tiktoken": 2}])
        self.assertEqual((ep.view_tokens, ep.tpd()), (9, 4.5))
        self.assertNotEqual(ep.view_tokens, 10)

    def test_nonuniform_requires_explicit_model(self):
        ep = tc.observed_episode([{"step": 1, "bytes": 1, "tokens_tiktoken": 2}, {"step": 2, "bytes": 1, "tokens_tiktoken": 3}, {"step": 3, "bytes": 1, "tokens_tiktoken": 3}])
        self.assertEqual(ep.view_tokens, 8)  # no averaging; takes first and observed recurrent values
        with self.assertRaises(ValueError):
            tc.observed_episode([{"step": 1, "bytes": 1, "tokens_tiktoken": 2}, {"step": 2, "bytes": 1, "tokens_tiktoken": 3}, {"step": 3, "bytes": 1, "tokens_tiktoken": 4}])

    def test_duplicate_input_step_not_silent(self):
        with self.assertRaises(ValueError):
            tc.validate_steps([{"step": 3, "bytes": 1}, {"step": 3, "bytes": 2}])

    def test_unknown_vision_tokens_remains_unknown(self):
        s = tc.scenarios(20, t_full=1024, t_view=32, t_delta=24, vision=None)
        self.assertIsNone(s["A0_total_estimate"])
        self.assertIsNone(s["A0_average_per_decision_estimate"])
        self.assertNotEqual(s["A1_full_a0_text_only_tpd"], s["A1_L1_plus_delta_no_frame_tpd"])

    def test_tiling_model_is_assumption_not_provider_count(self):
        self.assertEqual(tc.vision_cost(1, 0, None, width=56, height=56, tile=28, per_image=2), 6)
        self.assertEqual(tc.vision_cost(20, 0, 1000, width=56, height=56), 20000)
        with self.assertRaises(ValueError):
            tc.vision_cost(20, 0, tile=0)

    def test_cost_ranges_scenarios_diverge(self):
        s1, s2 = tc.scenarios(20, t_full=1024, vision=100), tc.scenarios(20, t_full=4096, vision=100)
        self.assertLess(s1["A1_full_a0_text_only_tpd"], s2["A1_full_a0_text_only_tpd"])

    def test_negative_bytes_and_booleans_invalid(self):
        for rec in ({"step": 1, "bytes": -1}, {"step": True, "bytes": 1}, {"step": 1, "bytes": True}, {"step": 1, "bytes": 1, "vision_tokens_estimate": -1}):
            with self.assertRaises(ValueError): tc.validate_steps([rec])

    def test_mock_example_marks_missing_tiktoken_unknown(self):
        data=json.loads((ROOT/'lab/tasks/T-576-evidence/example-episodes.json').read_text(encoding='utf-8'))
        with self.assertRaisesRegex(ValueError,'UNKNOWN'): tc.observed_episode(data['steps'])
        self.assertEqual(data['steps'][0]['bytes'],12276)


if __name__ == "__main__":
    unittest.main()
