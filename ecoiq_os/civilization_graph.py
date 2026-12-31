"""Read-only research relationship graph; edges never imply religious/causal proof."""
from hashlib import sha256
import json


def _digest(value):
    return sha256(json.dumps(value, sort_keys=True, ensure_ascii=True,
                             separators=(",", ":"), allow_nan=False).encode()).hexdigest()


def build_graph(report, sources=None):
    """Project a trusted report and bounded source lookup metadata into a graph.

    Source metadata comes only from a permission-checked repository adapter.
    This function does not approve sources, validate interpretations, call AI,
    infer relationships or accept user-supplied graph edits.
    """
    sources = sources or {}
    nodes, edges = {}, {}

    def node(key, kind, label, **data):
        item = {"id": key, "kind": kind, "label": label, "data": data}
        if key in nodes and nodes[key] != item:
            raise ValueError("Conflicting graph node.")
        nodes[key] = item
        return key

    def edge(source, target, relation):
        key = (source, target, relation)
        edges[key] = {"id": _digest(key), "source": source, "target": target,
                      "relation": relation, "approval": False}

    case = node("case:" + report["case_id"], "research_case", report["question"],
                dataset_kind=report["dataset"]["kind"], run_sha256=report["run_sha256"])
    for question in report["ethics"]:
        qid = node("question:" + question["id"], "ethical_question", question["concept"],
                   question=question["question"], review_status="PENDING",
                   blocked_by=question["blocked_by"])
        edge(case, qid, "investigates_draft_question")
        locators = [("quran", value) for value in question["quran_locators"]]
        if question["hadith_review_locator"]:
            locators.append(("hadith", question["hadith_review_locator"]))
        for kind, locator in locators:
            lookup = sources.get((kind, locator), {})
            records = lookup.get("records", [])
            lid = node("locator:" + kind + ":" + locator, "source_locator", locator,
                       source_kind=kind, source_status="EDITORIALLY_REVIEWED_RECORDS" if records
                       else "NO_REVIEWED_RECORD_AVAILABLE", truncated=lookup.get("truncated", False),
                       interpretation_approved=False)
            edge(qid, lid, "cites_locator_for_review")
            for record in records:
                pid = node("passage:" + str(record["id"]), "editorially_reviewed_record",
                           record["work"], **record)
                edge(lid, pid, "has_matching_editorial_record")

    formula = node("formula:selected", "candidate_formula", report["formula"]["expression"],
                   evidence_status=report["formula"]["evidence_status"], requires_review=True)
    edge(case, formula, "tests_candidate_on_synthetic_data")
    for scenario in report["scenarios"]:
        sid = node("scenario:" + scenario["id"], "synthetic_scenario", scenario["title"],
                   year=scenario["year"], delivery=scenario["delivery"], unit=scenario["unit"],
                   implementation_allowed=False)
        edge(formula, sid, "used_in_illustrative_scenario")
    for role in report["proposed_roles"]:
        rid = node("role:" + _digest(role["title"]), "proposed_profession", role["title"],
                   research_gap=role["research_gap"], demand_verified=False)
        edge(case, rid, "suggests_research_role")
        for skill in role["competencies"]:
            cid = node("skill:" + _digest(skill), "competency", skill)
            edge(rid, cid, "proposes_competency")
    for frame in report["storyboard"]:
        fid = node("frame:" + frame["id"], "storyboard_frame", frame["caption"],
                   frame_kind=frame["kind"], year=frame["year"], video_generated=False)
        edge("scenario:" + frame["scenario_id"] if frame["scenario_id"] else case,
             fid, "illustrated_by_storyboard")

    if any(e["source"] not in nodes or e["target"] not in nodes for e in edges.values()):
        raise ValueError("Dangling graph edge.")
    result = {"schema_version": 1, "case_id": report["case_id"], "run_sha256": report["run_sha256"],
              "nodes": sorted(nodes.values(), key=lambda row: row["id"]),
              "edges": sorted(edges.values(), key=lambda row: row["id"]),
              "publication_allowed": False, "implementation_allowed": False,
              "interpretation_approved": False, "ai_executed": False,
              "notice": "Research relationships only. Editorial review is not religious or scientific approval."}
    result["graph_sha256"] = _digest(result)
    return result
