"""
Deterministic score aggregator.
Fuses Personalized PageRank score + evidence weights → final druggability score.

PPR contributes 50%, evidence weights contribute 50%.
No LLM calls — fully deterministic, same input → same output.
"""
from __future__ import annotations

from schema.evidence import EvidenceBundle
from .weights import MODALITY_PROFILES


def _depmap_score(bundle: EvidenceBundle) -> float:
    if bundle.depmap is None:
        return 0.0
    # More negative mean = more essential; normalize to [0, 1]
    # -1.0 → score 1.0; 0.0 → score 0.0; scale: [-1, 0] → [1, 0]
    raw = -bundle.depmap.gene_effect_mean
    raw = max(0.0, min(raw, 1.0))
    # Selective bonus: essential in <20% lines is actually better for targeted therapy
    if bundle.depmap.is_selective:
        raw = min(raw * 1.2, 1.0)
    return raw


def aggregate(
    ppr_score: float,
    bundle: EvidenceBundle,
    modality: str = "small_molecule",
    is_in_ubiquitin_pathway: bool = False,
) -> float:
    """
    Fuse PPR + evidence weights into a single druggability score in [0, 1].

    Args:
        ppr_score: Normalized PPR score from scoring/pagerank.py
        bundle: Evidence bundle with PPI, disease, drug, DepMap data
        modality: 'small_molecule' | 'monoclonal_antibody' | 'protac'
        is_in_ubiquitin_pathway: For PROTAC profile

    Returns:
        float in [0, 1]
    """
    weights = MODALITY_PROFILES.get(modality, MODALITY_PROFILES["small_molecule"])

    # --- Evidence components ---
    ppi_score = bundle.tclin_neighbor_fraction  # fraction of PPI neighbors that are Tclin

    disease_score = bundle.top_disease_score  # best Open Targets association score

    drug_score = 1.0 if bundle.has_approved_drug else 0.0

    depmap = _depmap_score(bundle)

    lit_score = 0.0  # placeholder for future literature signal

    # Base evidence score
    evidence_score = (
        weights["ppi_known_target_neighbor"] * ppi_score
        + weights["disease_genetic_association"] * disease_score
        + weights["approved_drug_interaction"] * drug_score
        + weights["depmap_essentiality"] * depmap
        + weights["literature_mentions"] * lit_score
    )

    # Modality-specific bonuses/penalties (applied to evidence component)
    if modality == "monoclonal_antibody":
        surface_bonus = weights.get("surface_protein_bonus", 0.0)
        if bundle.is_membrane or bundle.is_secreted:
            evidence_score = min(evidence_score + surface_bonus * 0.5, 1.0)
        else:
            evidence_score = max(evidence_score - surface_bonus * 0.3, 0.0)

    elif modality == "protac":
        ub_bonus = weights.get("ubiquitin_pathway_bonus", 0.0)
        if is_in_ubiquitin_pathway:
            evidence_score = min(evidence_score + ub_bonus, 1.0)

    # Clamp evidence to [0, 1]
    evidence_score = max(0.0, min(evidence_score, 1.0))

    # PPR 50%, evidence 50%
    final_score = 0.5 * ppr_score + 0.5 * evidence_score
    return round(max(0.0, min(final_score, 1.0)), 4)


def compute_all_modality_scores(
    ppr_score: float,
    bundle: EvidenceBundle,
    is_in_ubiquitin_pathway: bool = False,
) -> dict[str, float]:
    """Compute scores for all 3 modalities + overall."""
    sm = aggregate(ppr_score, bundle, "small_molecule", is_in_ubiquitin_pathway)
    ab = aggregate(ppr_score, bundle, "monoclonal_antibody", is_in_ubiquitin_pathway)
    pt = aggregate(ppr_score, bundle, "protac", is_in_ubiquitin_pathway)
    overall = (sm + ab + pt) / 3.0
    return {
        "overall": round(overall, 4),
        "small_molecule": sm,
        "antibody": ab,
        "protac": pt,
        "pagerank": round(ppr_score, 4),
    }
