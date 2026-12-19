import unittest
from core.web_policy_matrix import ProviderProfile, ProviderRegistry, default_registry, CAPABILITIES
class T(unittest.TestCase):
    def test_unknown_capability_rejected(self):
        with self.assertRaises(ValueError): ProviderProfile("x", frozenset({"telepathy"}))
        with self.assertRaises(ValueError): default_registry().select({"nope"})
    def test_duplicate_provider_rejected(self):
        r=default_registry()
        with self.assertRaises(ValueError): r.add(ProviderProfile("bing_rss", frozenset({"search"})))
    def test_default_disabled_and_owner_profile_gated(self):
        r=default_registry(); self.assertEqual(r.select({"search"}), [])
        self.assertEqual(r.select({"search"}, enabled={"bing_rss"}), ["bing_rss"])
        self.assertEqual(r.select({"browser_js"}, enabled={"owner_browse"}), [])
        self.assertEqual(r.select({"browser_js"}, enabled={"owner_browse"}, allow_owner_profile=True), ["owner_browse"])
    def test_required_all_capabilities(self):
        r=default_registry(); self.assertEqual(r.select({"search","fetch"}, enabled={"bing_rss","ddg_html","licensed_api"}), ["bing_rss","ddg_html"])
    def test_explain_shape(self):
        e=default_registry().explain(); self.assertEqual(e["owner_browse"]["trust"],"owner_profile"); self.assertIn("capabilities", e["bing_rss"])
if __name__=="__main__": unittest.main()
