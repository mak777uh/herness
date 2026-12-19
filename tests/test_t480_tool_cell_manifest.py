"""T-480 tests: tool-cell capability manifest v1 + execution profiles. Run: python tests/test_t480_tool_cell_manifest.py"""
from __future__ import annotations
import sys, unittest
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from core.tool_cell_manifest import (ALLOWED_TOP_KEYS, CAPABILITY_VOCAB, CapabilityManifest, Limits, MANIFEST_VERSION,
                                     ManifestError, ManifestProfile, PROFILES, SCHEMA, register_manifest, validate_manifest)


def raw(**kw):
    d = {"schema": SCHEMA, "manifest_version": 1, "cell_id": "web-fetch", "version": 1,
         "execution_profile": "trusted-worker", "capabilities": ["web.fetch", "web.search"],
         "limits": {"max_calls": 5, "max_bytes": 1024, "ttl_s": 60}, "trust": "agent_local",
         "description": "example", "secrets": True}
    d.update(kw); return d


class ManifestTests(unittest.TestCase):
    def test_profiles_enum(self):
        self.assertEqual(PROFILES, ("data", "declarative", "sandboxed-ui", "trusted-worker"))
        self.assertEqual(ManifestProfile("data").value, "data"); self.assertIsInstance(ManifestProfile.SANDBOXED_UI, ManifestProfile)

    def test_valid_all_profiles(self):
        cases = [("data", ["data.normalize", "data.metrics"], "untrusted_cell", False, "data-cell"),
                 ("declarative", ["query.plan", "query.evaluate"], "untrusted_cell", False, "query-planner"),
                 ("sandboxed-ui", ["ui.render", "ui.screenshot"], "untrusted_cell", False, "browser-panel"),
                 ("trusted-worker", ["web.fetch", "terminal.send", "file.write", "code.exec"], "agent_local", True, "web-fetch")]
        for prof, caps, trust, secrets, cid in cases:
            m = validate_manifest(raw(cell_id=cid, execution_profile=prof, capabilities=caps, trust=trust, secrets=secrets))
            self.assertEqual(m.execution_profile, prof); self.assertEqual(m.capabilities, tuple(caps))
            self.assertIsInstance(m.limits, Limits); self.assertEqual(m.manifest_version, MANIFEST_VERSION)
            self.assertEqual(m.schema, SCHEMA)
            d = m.as_dict(); self.assertEqual(d["limits"]["max_calls"], 5)

    def test_strict_unknown_keys(self):
        with self.assertRaises(ManifestError) as ctx: validate_manifest(raw(extra="x"))
        self.assertEqual(ctx.exception.code, "unknown-key")
        with self.assertRaises(ManifestError) as ctx2: validate_manifest(raw(limits={"max_calls": 1, "cpu": 2}))
        self.assertEqual(ctx2.exception.code, "unknown-key")
        # dataclass path also validated for fields
        m = CapabilityManifest(cell_id="data-x", execution_profile="data", capabilities=("data.read",))
        with self.assertRaises(ManifestError): validate_manifest(m.__class__(**{**m.__dict__, "manifest_version": 2}))
        with self.assertRaises(ManifestError): validate_manifest(m.__class__(**{**m.__dict__, "manifest_version": 2}))

    def test_bad_ids_versions_profiles(self):
        for bad in ("", "UPPER", "1abc", "a", "bad id", "x" * 80, "bad/slash", "-lead"):
            with self.assertRaises(ManifestError) as ctx: validate_manifest(raw(cell_id=bad))
            self.assertEqual(ctx.exception.code, "bad-cell-id", bad)
        for kw, code in (({"version": 0}, "bad-version"), ({"version": "x"}, "bad-field"), ({"manifest_version": 2}, "unsupported-manifest-version"), ({"schema": "other"}, "bad-schema"), ({"execution_profile": "root"}, "bad-profile"), ({"trust": "gold"}, "bad-trust"), ({"description": "x" * 501}, "bad-description")):
            with self.assertRaises(ManifestError) as ctx: validate_manifest(raw(**kw))
            self.assertEqual(ctx.exception.code, code, kw)
        with self.assertRaises(ManifestError) as ctx: validate_manifest("not a manifest")
        self.assertEqual(ctx.exception.code, "bad-input")

    def test_secrets_not_allowed_untrusted_profiles(self):
        for prof, caps in (("data", ["data.read"]), ("declarative", ["query.plan"]), ("sandboxed-ui", ["ui.render"])):
            with self.assertRaises(ManifestError) as ctx:
                validate_manifest(raw(execution_profile=prof, capabilities=caps, secrets=True, trust="untrusted_cell"))
            self.assertEqual(ctx.exception.code, "secrets-not-allowed", prof)
        # trusted-worker with secrets and agent_local ok
        validate_manifest(raw(execution_profile="trusted-worker", capabilities=["web.fetch"], secrets=True, trust="agent_local"))

    def test_capability_outside_profile(self):
        for prof, cap in (("data", "web.fetch"), ("declarative", "ui.render"), ("sandboxed-ui", "web.fetch"), ("sandboxed-ui", "file.write"), ("data", "query.plan"), ("declarative", "terminal.send"), ("sandboxed-ui", "terminal.send")):
            with self.assertRaises(ManifestError) as ctx:
                validate_manifest(raw(execution_profile=prof, capabilities=[cap], trust="untrusted_cell", secrets=False))
            self.assertIn(ctx.exception.code, ("capability-outside-profile", "terminal-requires-trusted-worker"), (prof, cap))
        # terminal.send in trusted-worker with agent_local is allowed (checked in test_terminal_only_trusted_worker)
        validate_manifest(raw(execution_profile="trusted-worker", capabilities=["terminal.send"], trust="agent_local", secrets=False))

    def test_terminal_only_trusted_worker(self):
        # baseline: terminal.send only allowed in trusted-worker
        m = validate_manifest(raw(execution_profile="trusted-worker", capabilities=["terminal.send"], trust="agent_local", secrets=False))
        self.assertIn("terminal.send", m.capabilities)
        for prof, caps in (("data", ["data.read", "terminal.send"]), ("declarative", ["query.plan", "terminal.send"]), ("sandboxed-ui", ["ui.render", "terminal.send"])):
            with self.assertRaises(ManifestError) as ctx:
                validate_manifest(raw(execution_profile=prof, capabilities=caps, trust="agent_local", secrets=False))
            self.assertIn(ctx.exception.code, ("capability-outside-profile", "terminal-requires-trusted-worker"))

    def test_trusted_worker_requires_agent_local(self):
        with self.assertRaises(ManifestError) as ctx:
            validate_manifest(raw(execution_profile="trusted-worker", trust="untrusted_cell"))
        self.assertEqual(ctx.exception.code, "profile-trust-mismatch")
        # untrusted profiles may be agent_local? (agent_local with data is allowed by our design; not a risk)
        validate_manifest(raw(execution_profile="data", capabilities=["data.metrics"], trust="agent_local", secrets=False))

    def test_capabilities_validation(self):
        for caps in ([], ["web.fetch", "web.fetch"], ["nope.cap"], ["web.fetch; rm"], ["WEB.FETCH"]):
            with self.assertRaises(ManifestError) as ctx:
                validate_manifest(raw(capabilities=caps))
            self.assertIn(ctx.exception.code, ("empty-capabilities", "duplicate-capability", "unknown-capability"), caps)
        with self.assertRaises(ManifestError) as ctx: validate_manifest(raw(capabilities="web.fetch"))
        self.assertEqual(ctx.exception.code, "bad-capabilities")
        self.assertTrue({"web.fetch", "terminal.send", "file.write", "query.plan", "ui.render"} <= CAPABILITY_VOCAB)
        self.assertIn("manifest_version", ALLOWED_TOP_KEYS)

    def test_limits_validation(self):
        for lim in ({"max_calls": 0}, {"max_calls": -1}, {"max_bytes": 0}, {"ttl_s": 0}, {"max_calls": 10_001}, {"max_bytes": 10_000_001}, {"ttl_s": 86_401}, {"max_calls": True}):
            with self.assertRaises(ManifestError) as ctx:
                validate_manifest(raw(limits=lim))
            self.assertIn(ctx.exception.code, ("bad-limits", "limits-too-large"), lim)
        with self.assertRaises(ManifestError) as ctx: validate_manifest(raw(limits="x"))
        self.assertEqual(ctx.exception.code, "bad-limits")
        with self.assertRaises(ManifestError) as ctx: validate_manifest(raw(limits={"max_calls": "x"}))
        self.assertEqual(ctx.exception.code, "bad-limits")

    def test_to_tool_cell_and_register(self):
        from dataclasses import replace
        from triad.tool_cells import ToolMap, default_tool_map
        m = validate_manifest(raw(cell_id="web-fetch", capabilities=["web.fetch", "web.search"], limits={"max_calls": 7, "max_bytes": 4096, "ttl_s": 30}))
        cell = m.to_tool_cell()
        self.assertEqual(cell.name, "web-fetch"); self.assertEqual(cell.kind, "web"); self.assertEqual(cell.trust, "agent_local")
        self.assertEqual(cell.capabilities, ("web.fetch", "web.search")); self.assertEqual(cell.max_result_bytes, 4096); self.assertEqual(cell.max_calls, 7); self.assertFalse(cell.shared)
        cell.validate()
        base = default_tool_map()
        new = register_manifest(base, m)
        self.assertNotEqual(id(base), id(new))
        self.assertIn("web-fetch", [c.name for c in new.cells])
        self.assertNotIn("web-fetch", [c.name for c in base.cells])
        # replacing existing name does not duplicate
        m2 = validate_manifest(raw(cell_id="web", capabilities=["web.fetch"], limits={"max_calls": 9, "max_bytes": 1024, "ttl_s": 60}))
        new2 = register_manifest(new, m2)
        self.assertEqual([c.name for c in new2.cells].count("web"), 1)
        self.assertEqual(new2.by_name("web").max_calls, 9)
        # invalid manifest not registered
        with self.assertRaises(ManifestError): register_manifest(base, raw(cell_id="bad id"))
        # dataclass manifest path
        dm = CapabilityManifest(cell_id="data-metrics", execution_profile="data", capabilities=("data.read", "data.metrics"), trust="untrusted_cell")
        validate_manifest(dm); self.assertIn("data-metrics", [c.name for c in register_manifest(base, dm).cells])


if __name__ == "__main__":
    unittest.main(verbosity=2)
