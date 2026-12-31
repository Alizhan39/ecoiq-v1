"""Graph embedding stays bound to the report, with no executable input."""
from copy import deepcopy
from html.parser import HTMLParser
import json
from unittest import TestCase

from ecoiq_os.civilization_graph import build_graph
from ecoiq_os.civilization_report import render_html


class JsonScriptParser(HTMLParser):
    def __init__(self, target):
        super().__init__()
        self.target = target
        self.inside = False
        self.payload = []

    def handle_starttag(self, tag, attrs):
        if tag == "script" and dict(attrs).get("id") == self.target:
            self.inside = True

    def handle_endtag(self, tag):
        if tag == "script":
            self.inside = False

    def handle_data(self, data):
        if self.inside:
            self.payload.append(data)


def embedded(html, target):
    parser = JsonScriptParser(target)
    parser.feed(html)
    return json.loads("".join(parser.payload))


class GraphReportTests(TestCase):
    def setUp(self):
        self.report = {"case_id": "test", "run_sha256": "digest", "question": "Study water",
                       "dataset": {"kind": "synthetic"}, "ethics": [], "scenarios": [],
                       "formula": {"expression": "y=x", "evidence_status": "UNTESTED"},
                       "proposed_roles": [], "storyboard": []}

    def test_offline_graph_and_exact_report(self):
        html = render_html(self.report)
        self.assertEqual(embedded(html, "report-data"), self.report)
        self.assertEqual(embedded(html, "graph-data"), build_graph(self.report))
        self.assertIn("editorial records were not looked up", html)

    def test_live_graph_and_escaped_placeholders(self):
        self.report["question"] = "</script><script>alert(1)</script>__GRAPH_DATA__"
        graph = build_graph(self.report)
        html = render_html(self.report, graph)
        self.assertEqual(embedded(html, "graph-data"), graph)
        self.assertEqual(embedded(html, "report-data"), self.report)
        self.assertNotIn("<script>alert(1)</script>", html)
        self.assertIn("Current bounded editorial lookup", html)

    def test_mismatched_graph_rejected(self):
        graph = deepcopy(build_graph(self.report))
        graph["run_sha256"] = "different"
        with self.assertRaises(ValueError):
            render_html(self.report, graph)
