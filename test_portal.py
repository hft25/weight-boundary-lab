import unittest

import build_site


class PortalTests(unittest.TestCase):
    def test_published_data_is_current(self):
        docs = build_site.ROOT / "docs"
        self.assertEqual((docs / "data.js").read_text(encoding="utf-8"), build_site.build())
        for name in ("app.css", "app.js", "index.html"):
            self.assertTrue((docs / name).is_file())

    def test_all_browser_exports_match_unlabeled_episodes(self):
        import lab
        data = build_site.scenarios()
        self.assertEqual(len(data["profiles"]), 8)
        for number, profile in data["profiles"].items():
            controls = frozenset(k for bit, k in zip([4, 2, 1], lab.CONTROLS) if int(number) & bit)
            _, bundle = lab.evaluate(controls)
            events = [dict({k: v for k, v in case.items() if k not in {"control", "expected"}},
                           observed=outcome)
                      for case, outcome in zip(data["cases"], profile["observed"], strict=True)]
            self.assertEqual(events, bundle["events"])

    def test_html_includes_selected_coverage(self):
        from lab import evaluate
        from view import render
        report, _ = evaluate(frozenset())
        report["coverage"] = build_site.inspect_grid(frozenset())
        self.assertIn("通过 88 / 108", render(report))
