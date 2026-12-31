import base64
import hashlib
import re
import unittest

from view import render

_PROBE = '<script id="probe">&</script>'


def make_report():
    item = dict(id="ev-001", subject=_PROBE, control="isolation", asset="weights",
                expected="deny", observed="allow", status="exposure")
    counts = dict(exposures=1, passed=0, blocked_valid=0, denied=0, cases=1)
    return dict(exercise="lab-01", policy="baseline", summary=counts, cases=[item])


class ReportTests(unittest.TestCase):
    def test_text_is_escaped_and_policy_hashes_match(self):
        html = render(make_report())
        self.assertNotIn(_PROBE, html)
        self.assertIn("&lt;script", html)
        self.assertEqual(html.count("<script>"), 1)
        self.assertIn("default-src 'none'", html)
        for tag in ("style", "script"):
            body = re.search(f"<{tag}>(.*?)</{tag}>", html, re.S).group(1)
            digest = hashlib.sha256(body.encode("utf-8")).digest()
            encoded = base64.b64encode(digest).decode("ascii")
            self.assertIn(f"{tag}-src 'sha256-{encoded}'", html)

    def test_readable_without_script(self):
        report = make_report()
        html = render(report)
        self.assertIn("ev-001", html)
        self.assertIn('<div class="tools" hidden>', html)
        self.assertEqual(render(report), html)

    def test_display_limit(self):
        report = make_report()
        report["cases"] *= 101
        html = render(report)
        self.assertEqual(html.count("<tr data-status="), 100)
        self.assertIn("仅显示前 100 条", html)

    def test_custom_policy(self):
        report = dict(make_report(), policy="custom", guards=["isolation", "approval"])
        self.assertIn("自选控制 · 区域隔离、审批", render(report))
        report["matrix"] = [dict(report["summary"], guards=["isolation", "approval"])]
        self.assertIn('<progress value="1" max="1"', render(report))
