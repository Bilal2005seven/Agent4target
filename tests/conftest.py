"""Shared fixtures for Agent4Target tests."""
from __future__ import annotations

import pytest
from unittest.mock import MagicMock

from schema.evidence import (
    EvidenceBundle,
    PPINeighbor,
    DiseaseAssociation,
    DrugInteraction,
    DepMapEssentiality,
)


@pytest.fixture
def egfr_bundle() -> EvidenceBundle:
    """Realistic EvidenceBundle for EGFR (positive control — known Tclin target)."""
    return EvidenceBundle(
        gene_symbol="EGFR",
        ensembl_id="ENSG00000146648",
        uniprot_id="P00533",
        entrez_id="1956",
        pharos_tdl="Tclin",
        ppi_neighbors=[
            PPINeighbor(gene_symbol="ERBB2", ensembl_id="ENSG00000141736", confidence=0.999, is_known_drug_target=True),
            PPINeighbor(gene_symbol="ERBB3", ensembl_id="ENSG00000065361", confidence=0.988, is_known_drug_target=True),
            PPINeighbor(gene_symbol="ERBB4", ensembl_id="ENSG00000178568", confidence=0.975, is_known_drug_target=False),
            PPINeighbor(gene_symbol="SRC",   ensembl_id="ENSG00000197122", confidence=0.950, is_known_drug_target=True),
            PPINeighbor(gene_symbol="GRB2",  ensembl_id="ENSG00000177885", confidence=0.920, is_known_drug_target=False),
        ],
        disease_associations=[
            DiseaseAssociation(disease_id="EFO_0001071", disease_name="lung adenocarcinoma", score=0.95, evidence_types=["genetic_association", "somatic_mutation", "known_drug"]),
            DiseaseAssociation(disease_id="EFO_0000305", disease_name="breast carcinoma", score=0.85, evidence_types=["somatic_mutation", "known_drug"]),
        ],
        drug_interactions=[
            DrugInteraction(drug_name="erlotinib", drug_chembl_id="CHEMBL553", interaction_type="inhibitor", approved=True, source="open_targets"),
            DrugInteraction(drug_name="gefitinib", drug_chembl_id="CHEMBL939", interaction_type="inhibitor", approved=True, source="open_targets"),
            DrugInteraction(drug_name="osimertinib", drug_chembl_id="CHEMBL3353410", interaction_type="inhibitor", approved=True, source="dgidb"),
        ],
        depmap=DepMapEssentiality(
            gene_effect_mean=-0.45,
            gene_effect_std=0.30,
            n_dependent_lines=85,
            total_lines=1095,
            is_selective=True,
        ),
        is_membrane=True,
        is_secreted=False,
        sources_queried=["open_targets", "string_db", "dgidb", "pharos", "depmap"],
    )


@pytest.fixture
def tdark_bundle() -> EvidenceBundle:
    """EvidenceBundle for a hypothetical Tdark gene (negative control)."""
    return EvidenceBundle(
        gene_symbol="C1orf999",
        ensembl_id="ENSG00000FAKE001",
        uniprot_id=None,
        pharos_tdl="Tdark",
        ppi_neighbors=[],
        disease_associations=[],
        drug_interactions=[],
        depmap=None,
        is_membrane=False,
        is_secreted=False,
        sources_queried=["open_targets", "string_db", "pharos"],
    )


@pytest.fixture
def mock_neo4j_driver():
    driver = MagicMock()
    session = MagicMock()
    driver.session.return_value.__enter__ = MagicMock(return_value=session)
    driver.session.return_value.__exit__ = MagicMock(return_value=False)
    # Default: gene found but no PPR score
    session.run.return_value.single.return_value = None
    return driver, session
