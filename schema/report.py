from __future__ import annotations

from datetime import datetime, timezone
from pydantic import BaseModel, Field, field_validator

from .evidence import EvidenceBundle


class GraphPath(BaseModel):
    from_gene: str
    to_gene: str
    relationship: str
    confidence: float = Field(ge=0.0, le=1.0)
    source_db: str


class StructuredExplanation(BaseModel):
    summary: str = Field(description="One-sentence summary of why this gene is/isn't a target")
    top_evidence: list[str] = Field(
        default_factory=list,
        description="Bullet points, each citing a specific graph edge or data point",
    )
    warnings: list[str] = Field(
        default_factory=list,
        description="Caveats, e.g. 'Limited DepMap data', 'No approved drugs'",
    )


class TargetReport(BaseModel):
    gene_symbol: str
    ensembl_id: str

    # Scores (all 0-1)
    overall_score: float = Field(ge=0.0, le=1.0)
    small_molecule_score: float = Field(ge=0.0, le=1.0)
    antibody_score: float = Field(ge=0.0, le=1.0)
    protac_score: float = Field(ge=0.0, le=1.0)
    pagerank_score: float = Field(ge=0.0, le=1.0, description="Raw normalized PPR score")

    pharos_tdl: str
    evidence: EvidenceBundle
    explanation: StructuredExplanation
    supporting_paths: list[GraphPath] = Field(default_factory=list)
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

    def to_json(self, indent: int = 2) -> str:
        return self.model_dump_json(indent=indent)
