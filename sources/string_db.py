"""STRING-DB REST collector for PPI edges."""
from __future__ import annotations

from typing import Any

from .base import BaseCollector
from schema.evidence import PPINeighbor
from config.settings import settings

STRING_API = "https://string-db.org/api/json/interaction_partners"
STRING_IDS_API = "https://string-db.org/api/json/get_string_ids"


class StringDBCollector(BaseCollector):
    SOURCE_NAME = "string_db"

    TCLIN_SYMBOLS: set[str] = set()  # populated externally by KGBuilder

    def collect(self, ensembl_id: str, gene_symbol: str) -> dict[str, Any]:
        try:
            neighbors = self._fetch_partners(gene_symbol)
        except Exception as exc:
            return {"error": str(exc), "source": self.SOURCE_NAME, "ppi_neighbors": []}

        return {"ppi_neighbors": neighbors, "source": self.SOURCE_NAME}

    def _fetch_partners(
        self,
        gene_symbol: str,
        limit: int | None = None,
        min_score: int | None = None,
    ) -> list[PPINeighbor]:
        if limit is None:
            limit = settings.string_limit
        if min_score is None:
            min_score = settings.string_min_score
        params = {
            "identifiers": gene_symbol,
            "species": 9606,
            "limit": limit,
            "min_score": min_score,
            "caller_identity": "agent4target",
        }
        resp = self._get(STRING_API, params=params)
        rows = resp.json()

        results = []
        for row in rows:
            partner_symbol = row.get("preferredName_B") or row.get("stringId_B", "")
            combined_score = float(row.get("score", 0))
            confidence = combined_score / 1000.0  # STRING scores are 0-1000

            # Attempt to get Ensembl ID from STRING ID (ENSP → ENSG not directly available)
            # We store the STRING protein ID and normalize later
            ensembl_like = row.get("stringId_B", "").split(".")[1] if "." in row.get("stringId_B", "") else ""

            results.append(
                PPINeighbor(
                    gene_symbol=partner_symbol,
                    ensembl_id=ensembl_like,  # will be filled by normalizer
                    confidence=confidence,
                    is_known_drug_target=partner_symbol in self.TCLIN_SYMBOLS,
                )
            )

        return results
