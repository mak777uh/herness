"""T-467 BROWSER-OWNER-SESSION-R0: delegated browser adapter skeleton (NOT wired to real browser)."""
from .adapter import (BrowserOwnerAdapter, FakeBrowserTransport, Capability, PolicyDecision, AdapterRefusal, classify_content, OPERATION_CAPABILITY, make_lease, Profile)
