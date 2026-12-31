# Civilization Studio — graph navigator

The staff-only /civilization-studio/ now includes Knowledge Graph, using the same current graph projection as /api/v2/civilization/graph/. The graph is embedded at render time, not fetched from a network by the browser. The CSP and staff boundary are unchanged. The page remains a private, synthetic teaching case.

- Search labels and stable node identifiers; filter by node type or unresolved source locator.
- Focus any matching node and inspect its actual incoming/outgoing descriptive links and metadata. Selecting a connected node resets list filters to let the investigator follow it.
- Counts and digest derive from the embedded graph; offline CLI rendering clearly states that no editorial lookup occurred.
- Source URL and metadata are text only. No source is represented as religious or scientific approval, and no formula is executed by the visualization.
- The server accepts only a graph bound to the same case and run digest.

The existing committed historical HTML snapshot is left intact; generate a current offline example with `python -m ecoiq_os.civilization_demo --format html > report.html`. The live Studio builds from current source records. This is the dependency-free, accessible relationship navigator; a full React/3D migration is separate.

Testing:
```sh
python -m unittest ecoiq_os.test_civilization_graph_report
python manage.py test core.tests_civilization_studio api.tests_v2_civilization_graph
```
