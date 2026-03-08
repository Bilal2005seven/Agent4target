"""DGIdb collector using the dgipy library (v0.1+)."""
from __future__ import annotations

from typing import Any

from .base import BaseCollector
from schema.evidence import DrugInteraction


class DGIdbCollector(BaseCollector):
    SOURCE_NAME = "dgidb"

    def collect(self, ensembl_id: str, gene_symbol: str) -> dict[str, Any]:
        try:
            from dgipy import get_drug_gene_interactions  # type: ignore
            df = get_drug_gene_interactions(genes=[gene_symbol])
        except ImportError:
            return {
                "error": "dgipy not installed; run: pip install dgipy",
                "drug_interactions": [],
                "source": self.SOURCE_NAME,
            }
        except Exception as exc:
            return {"error": str(exc), "drug_interactions": [], "source": self.SOURCE_NAME}

        interactions = self._parse(df, gene_symbol)
        return {"drug_interactions": interactions, "source": self.SOURCE_NAME}

    def _parse(self, df: Any, gene_symbol: str) -> list[DrugInteraction]:
        results = []
        if df is None or (hasattr(df, "empty") and df.empty):
            return results

        seen = set()
        for _, row in df.iterrows():
            drug_name = str(row.get("drug_name", row.get("drug", ""))).strip()
            chembl_id = str(row.get("drug_concept_id", row.get("chembl_id", ""))).strip()
            interaction_type = str(row.get("interaction_types", row.get("interaction_type", "unknown"))).strip()
            approved = bool(row.get("drug_approved", row.get("approved", False)))

            key = (drug_name.lower(), gene_symbol.lower())
            if key in seen:
                continue
            seen.add(key)

            results.append(
                DrugInteraction(
                    drug_name=drug_name,
                    drug_chembl_id=chembl_id,
                    interaction_type=interaction_type,
                    approved=approved,
                    source=self.SOURCE_NAME,
                )
            )
        return results
