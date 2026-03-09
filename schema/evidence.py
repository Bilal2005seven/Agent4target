from __future__ import annotations

from pydantic import BaseModel, Field, field_validator


class PPINeighbor(BaseModel):
    gene_symbol: str
    ensembl_id: str
    confidence: float = Field(ge=0.0, le=1.0, description="STRING combined score / 1000")
    is_known_drug_target: bool = Field(
        default=False, description="True if PHAROS TDL is Tclin or Tchem"
    )


class DiseaseAssociation(BaseModel):
    disease_id: str = Field(description="EFO ID, e.g. EFO_0000384")
    disease_name: str
    score: float = Field(ge=0.0, le=1.0, description="Open Targets overall association score")
    evidence_types: list[str] = Field(
        default_factory=list,
        description="e.g. genetic_association, somatic_mutation, known_drug",
    )


class DrugInteraction(BaseModel):
    drug_name: str
    drug_chembl_id: str = ""
    interaction_type: str = Field(description="inhibitor, activator, binder, etc.")
    approved: bool = False
    source: str = ""


class DepMapEssentiality(BaseModel):
    gene_effect_mean: float = Field(
        description="Mean Chronos gene effect; more negative = more essential"
    )
    gene_effect_std: float = 0.0
    n_dependent_lines: int = Field(description="Cell lines with gene effect < -0.5")
    total_lines: int = 0
    is_selective: bool = Field(
        description="Essential in <20% of cell lines (selective target, not pan-essential)"
    )

    @field_validator("is_selective", mode="before")
    @classmethod
    def compute_selective(cls, v, info):
        # Allow explicit override; otherwise computed by caller
        return v


class EvidenceBundle(BaseModel):
    gene_symbol: str
    ensembl_id: str
    uniprot_id: str | None = None
    entrez_id: str | None = None
    pharos_tdl: str = Field(
        default="Tdark",
        description="PHAROS Target Development Level: Tclin/Tchem/Tbio/Tdark",
    )
    ppi_neighbors: list[PPINeighbor] = Field(default_factory=list)
    disease_associations: list[DiseaseAssociation] = Field(default_factory=list)
    drug_interactions: list[DrugInteraction] = Field(default_factory=list)
    depmap: DepMapEssentiality | None = None
    is_secreted: bool = False
    is_membrane: bool = False
    pathways: list[str] = Field(
        default_factory=list,
        description="Pathway names from KEGG/BioCarta via Harmonizome",
    )
    gene_family: str = Field(
        default="",
        description="HGNC root gene family (e.g. 'Receptor kinases')",
    )
    sources_queried: list[str] = Field(default_factory=list)

    @property
    def tclin_neighbor_fraction(self) -> float:
        if not self.ppi_neighbors:
            return 0.0
        tclin = sum(1 for n in self.ppi_neighbors if n.is_known_drug_target)
        return tclin / len(self.ppi_neighbors)

    @property
    def top_disease_score(self) -> float:
        if not self.disease_associations:
            return 0.0
        return max(a.score for a in self.disease_associations)

    @property
    def has_approved_drug(self) -> bool:
        return any(d.approved for d in self.drug_interactions)
