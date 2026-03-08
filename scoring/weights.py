"""
Evidence weights derived from DrugnomeAI Boruta feature importance ranking.
PPI network connectivity is the strongest single predictor (#1 in DrugnomeAI).
"""
from __future__ import annotations

# Base weights sum to 1.0
BASE_WEIGHTS: dict[str, float] = {
    "ppi_known_target_neighbor": 0.40,   # #1 predictor: proximity to Tclin targets in PPI
    "disease_genetic_association": 0.25,  # genetic evidence from GWAS/ExWAS
    "approved_drug_interaction":   0.20,  # existing approved drug → proven tractability
    "depmap_essentiality":         0.10,  # selective essentiality → cancer-relevant
    "literature_mentions":         0.05,  # bonus signal (not yet implemented; placeholder)
}

# Modality-specific profiles
# Small molecule: use base weights (intracellular targets accessible)
SMALL_MOLECULE_WEIGHTS: dict[str, float] = {**BASE_WEIGHTS}

# Monoclonal antibody: upweight surface/secreted proteins; penalize intracellular
ANTIBODY_WEIGHTS: dict[str, float] = {
    "ppi_known_target_neighbor": 0.35,
    "disease_genetic_association": 0.20,
    "approved_drug_interaction":   0.15,
    "depmap_essentiality":         0.08,
    "literature_mentions":         0.02,
    "surface_protein_bonus":       0.20,  # applied if is_membrane or is_secreted
}

# PROTAC: upweight ubiquitin pathway connectivity; first ML model for PROTACs (DrugnomeAI innovation)
PROTAC_WEIGHTS: dict[str, float] = {
    "ppi_known_target_neighbor": 0.35,
    "disease_genetic_association": 0.22,
    "approved_drug_interaction":   0.18,
    "depmap_essentiality":         0.10,
    "literature_mentions":         0.05,
    "ubiquitin_pathway_bonus":     0.10,  # applied if gene is MEMBER_OF ubiquitin pathway
}

MODALITY_PROFILES: dict[str, dict[str, float]] = {
    "small_molecule": SMALL_MOLECULE_WEIGHTS,
    "monoclonal_antibody": ANTIBODY_WEIGHTS,
    "protac": PROTAC_WEIGHTS,
}

VALID_MODALITIES = list(MODALITY_PROFILES.keys())
