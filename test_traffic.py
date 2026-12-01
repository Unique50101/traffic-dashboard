from datetime import date
from io import BytesIO
import json
import unittest
from unittest.mock import patch
from xml.etree import ElementTree

from traffic import chart, collect, sample


class TrafficTest(unittest.TestCase):
    def test_refresh_replaces_current_counts_and_keeps_older_history(self):
        today = date(2026, 11, 30)
        archive = {"views": {"2026-10-01": {"count": 100, "uniques": 22},
                             "2026-11-30": {"count": 1, "uniques": 1}}}
        totals = {"count": 7, "uniques": 4}
        responses = [{**totals, endpoint: [{"timestamp": "2026-11-30T00:00:00Z", **totals}]}
                     for endpoint in ("views", "clones")] + [[], []]
        with patch("traffic.urlopen", side_effect=[BytesIO(json.dumps(r).encode()) for r in responses]) as api:
            result = collect("example/tool", "dummy", archive, today)
        self.assertEqual(api.call_count, 4)
        self.assertEqual(result["views"]["2026-10-01"]["count"], 100)
        self.assertEqual(result["views"]["2026-11-30"], totals)
        self.assertEqual(result["clones"]["2026-11-29"]["count"], 0)
        self.assertEqual(result["totals"]["views"]["uniques"], 4)

    def test_chart_escapes_source_labels_and_marks_sample_data(self):
        today = date(2026, 11, 30)
        archive = sample(today)
        archive["referrers"] = [{"referrer": "<example>&", "count": 5}]
        svg = chart("example/tool", archive, today, True)
        graphic = ElementTree.fromstring(svg)
        self.assertEqual(len(graphic.findall(".//{*}polyline")), 4)
        self.assertIn("SAMPLE DATA", svg)
        self.assertIn("&lt;example&gt;&amp;", svg)
        self.assertIn("Unique cloners", svg)
