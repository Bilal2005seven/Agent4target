"""
Node 4 — Explainer Agent
Grounded LLM explanation of scores — cites only what is in the EvidenceBundle.
Output is Pydantic-validated JSON (StructuredExplanation).
"""
from __future__ import annotations

import json

from .state import AgentState
from schema.evidence import EvidenceBundle
from schema.report import GraphPath, StructuredExplanation, TargetReport
from config.settings import settings

SYSTEM_PROMPT = """You are a drug discovery scientist generating a structured explanation of a drug target assessment.

RULES (strictly enforced):
1. Describe ONLY what is in the evidence bundle. Do not infer or speculate beyond the provided data.
2. Every bullet point in top_evidence MUST cite a specific data source (STRING, Open Targets, DGIdb, PHAROS, DepMap).
3. If data is missing for a field, add a warning instead of inventing data.
4. Respond with ONLY a JSON object matching the schema below — no extra text.

Schema:
{
  "summary": "One sentence summarizing druggability",
  "top_evidence": ["bullet 1 with citation", "bullet 2 with citation"],
  "warnings": ["warning if any"]
}"""


def _build_evidence_prompt(bundle: EvidenceBundle, scores: dict) -> str:
    lines = [
        f"Gene: {bundle.gene_symbol} ({bundle.ensembl_id})",
        f"PHAROS TDL: {bundle.pharos_tdl}",
        f"Scores: overall={scores.get('overall', 0):.3f}, "
        f"small_molecule={scores.get('small_molecule', 0):.3f}, "
        f"antibody={scores.get('antibody', 0):.3f}, "
        f"protac={scores.get('protac', 0):.3f}, "
        f"pagerank={scores.get('pagerank', 0):.3f}",
        "",
        "== PPI Neighbors (top 10) ==",
    ]

    top_ppi = bundle.ppi_neighbors[:10]
    for n in top_ppi:
        tclin_flag = " [Tclin]" if n.is_known_drug_target else ""
        lines.append(f"  - {n.gene_symbol}{tclin_flag}: confidence={n.confidence:.3f} (STRING)")

    lines += ["", "== Disease Associations (top 5) =="]
    for da in bundle.disease_associations[:5]:
        types = ", ".join(da.evidence_types[:3]) if da.evidence_types else "unspecified"
        lines.append(f"  - {da.disease_name} (score={da.score:.3f}, evidence: {types}) [Open Targets]")

    lines += ["", "== Drug Interactions =="]
    for di in bundle.drug_interactions[:10]:
        approved_tag = " [APPROVED]" if di.approved else ""
        lines.append(f"  - {di.drug_name}{approved_tag}: {di.interaction_type} [{di.source}]")

    if bundle.depmap:
        lines += ["", "== DepMap Essentiality =="]
        lines.append(
            f"  gene_effect_mean={bundle.depmap.gene_effect_mean:.3f}, "
            f"n_dependent_lines={bundle.depmap.n_dependent_lines}/{bundle.depmap.total_lines}, "
            f"selective={bundle.depmap.is_selective}"
        )

    lines += [
        "",
        f"Membrane protein: {bundle.is_membrane}",
        f"Secreted protein: {bundle.is_secreted}",
    ]

    return "\n".join(lines)


def _fallback_explanation(bundle: EvidenceBundle, scores: dict) -> StructuredExplanation:
    """Generate a rule-based explanation when LLM is unavailable."""
    top_evidence = []
    warnings = []

    if bundle.ppi_neighbors:
        tclin_n = sum(1 for n in bundle.ppi_neighbors if n.is_known_drug_target)
        top_evidence.append(
            f"{bundle.gene_symbol} has {len(bundle.ppi_neighbors)} PPI neighbors, "
            f"{tclin_n} of which are known drug targets [STRING]."
        )

    if bundle.disease_associations:
        top_da = bundle.disease_associations[0]
        top_evidence.append(
            f"Strongest disease association: {top_da.disease_name} "
            f"(score={top_da.score:.2f}) [Open Targets]."
        )

    if bundle.has_approved_drug:
        approved = [d.drug_name for d in bundle.drug_interactions if d.approved][:3]
        top_evidence.append(f"Approved drugs targeting this gene: {', '.join(approved)} [DGIdb/Open Targets].")

    if bundle.depmap:
        top_evidence.append(
            f"DepMap gene effect mean={bundle.depmap.gene_effect_mean:.3f}, "
            f"selective={bundle.depmap.is_selective} [DepMap]."
        )
    else:
        warnings.append("No DepMap essentiality data available for this gene.")

    if not bundle.disease_associations:
        warnings.append("No disease associations found in Open Targets.")

    tdl = bundle.pharos_tdl
    summary = (
        f"{bundle.gene_symbol} ({tdl}) has an overall druggability score of "
        f"{scores.get('overall', 0):.2f}, "
        f"small_molecule={scores.get('small_molecule', 0):.2f}, "
        f"antibody={scores.get('antibody', 0):.2f}."
    )

    return StructuredExplanation(summary=summary, top_evidence=top_evidence, warnings=warnings)


def explain_agent(state: AgentState, config: dict | None = None) -> AgentState:
    """LangGraph node function: generates grounded explanation and assembles TargetReport."""
    bundle = state.get("evidence_bundle")
    scores = state.get("scores") or {}
    gene_ids = state.get("gene_ids") or {}
    errors = list(state.get("errors", []))

    if bundle is None:
        errors.append("explainer: no evidence_bundle")
        return {**state, "errors": errors}

    # Try LLM explanation
    explanation: StructuredExplanation | None = None
    if settings.llm_api_key:
        try:
            llm = settings.make_llm_client()
            user_content = _build_evidence_prompt(bundle, scores)
            from langchain_core.messages import SystemMessage, HumanMessage
            response = llm.invoke([
                SystemMessage(content=SYSTEM_PROMPT),
                HumanMessage(content=user_content),
            ])
            raw_json = response.content.strip()
            if raw_json.startswith("```"):
                raw_json = raw_json.split("```")[1].lstrip("json").strip()
            parsed = json.loads(raw_json)
            explanation = StructuredExplanation(**parsed)
        except Exception as exc:
            errors.append(f"explainer:llm: {exc} — using fallback")

    if explanation is None:
        explanation = _fallback_explanation(bundle, scores)

    # Build supporting paths from top PPI neighbors
    supporting_paths = [
        GraphPath(
            from_gene=bundle.gene_symbol,
            to_gene=n.gene_symbol,
            relationship="INTERACTS_WITH",
            confidence=n.confidence,
            source_db="string_db",
        )
        for n in bundle.ppi_neighbors[:5]
    ]

    report = TargetReport(
        gene_symbol=bundle.gene_symbol,
        ensembl_id=bundle.ensembl_id,
        overall_score=scores.get("overall", 0.0),
        small_molecule_score=scores.get("small_molecule", 0.0),
        antibody_score=scores.get("antibody", 0.0),
        protac_score=scores.get("protac", 0.0),
        pagerank_score=scores.get("pagerank", 0.0),
        pharos_tdl=bundle.pharos_tdl,
        evidence=bundle,
        explanation=explanation,
        supporting_paths=supporting_paths,
    )

    return {**state, "report": report, "errors": errors}
