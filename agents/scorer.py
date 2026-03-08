"""
Node 3 — Scorer Agent
Fully deterministic. Calls PPR + aggregator; no LLM.
"""
from __future__ import annotations

from .state import AgentState
from scoring.pagerank import run_ppr
from scoring.aggregator import compute_all_modality_scores


def _check_ubiquitin_pathway(ensembl_id: str, driver) -> bool:
    """Check if gene is a member of any ubiquitin-related pathway in Neo4j."""
    if driver is None:
        return False
    query = """
    MATCH (g:Gene {ensembl_id: $eid})-[:MEMBER_OF]->(p:Pathway)
    WHERE toLower(p.name) CONTAINS 'ubiquitin'
       OR toLower(p.name) CONTAINS 'proteasome'
    RETURN count(p) > 0 AS result LIMIT 1
    """
    try:
        with driver.session() as session:
            rec = session.run(query, eid=ensembl_id).single()
        return bool(rec["result"]) if rec else False
    except Exception:
        return False


def score_agent(state: AgentState, config: dict | None = None) -> AgentState:
    """LangGraph node function: computes all scores deterministically."""
    bundle = state.get("evidence_bundle")
    errors = list(state.get("errors", []))

    if bundle is None:
        errors.append("scorer: no evidence_bundle; returning zero scores")
        return {**state, "scores": {"overall": 0.0, "small_molecule": 0.0, "antibody": 0.0, "protac": 0.0, "pagerank": 0.0}, "errors": errors}

    driver = (config or {}).get("configurable", {}).get("neo4j_driver")
    seed_node_ids = (config or {}).get("configurable", {}).get("seed_node_ids")

    # Personalized PageRank
    ppr_score = 0.0
    try:
        ppr_score = run_ppr(bundle.ensembl_id, driver, seed_node_ids)
    except Exception as exc:
        errors.append(f"scorer:ppr: {exc}")

    # Ubiquitin pathway (for PROTAC score)
    is_ubiquitin = _check_ubiquitin_pathway(bundle.ensembl_id, driver)

    scores = compute_all_modality_scores(ppr_score, bundle, is_in_ubiquitin_pathway=is_ubiquitin)

    return {**state, "scores": scores, "is_in_ubiquitin_pathway": is_ubiquitin, "errors": errors}
