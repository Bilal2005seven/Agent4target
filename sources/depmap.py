"""DepMap essentiality collector.

Downloads Chronos gene effect CSV from DepMap portal and caches locally.
URL: https://depmap.org/portal/api/download/file?file_name=CRISPRGeneEffect.csv
"""
from __future__ import annotations

import os
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from .base import BaseCollector
from schema.evidence import DepMapEssentiality
from config.settings import settings

DEPMAP_URL = "https://depmap.org/portal/api/download/file?file_name=CRISPRGeneEffect.csv"
ESSENTIALITY_THRESHOLD = -0.5   # Chronos gene effect cutoff


class DepMapCollector(BaseCollector):
    SOURCE_NAME = "depmap"

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self._df: pd.DataFrame | None = None

    def _load_data(self) -> pd.DataFrame:
        if self._df is not None:
            return self._df

        cache_path = settings.depmap_data_dir / "CRISPRGeneEffect.csv"
        settings.depmap_data_dir.mkdir(parents=True, exist_ok=True)

        if not cache_path.exists():
            print(f"[depmap] Downloading DepMap CRISPR gene effect data → {cache_path}")
            resp = self._get(DEPMAP_URL)
            cache_path.write_bytes(resp.content)

        print(f"[depmap] Loading {cache_path} ...")
        df = pd.read_csv(cache_path, index_col=0)
        # Columns are "SYMBOL (ENTREZ)" — extract just the symbol
        df.columns = [col.split(" (")[0].strip() for col in df.columns]
        self._df = df
        return self._df

    def collect(self, ensembl_id: str, gene_symbol: str) -> dict[str, Any]:
        try:
            df = self._load_data()
        except Exception as exc:
            return {"error": str(exc), "depmap": None, "source": self.SOURCE_NAME}

        if gene_symbol not in df.columns:
            return {"depmap": None, "source": self.SOURCE_NAME, "not_found": True}

        values = df[gene_symbol].dropna().values
        if len(values) == 0:
            return {"depmap": None, "source": self.SOURCE_NAME}

        gene_effect_mean = float(np.mean(values))
        gene_effect_std = float(np.std(values))
        n_dependent = int(np.sum(values < ESSENTIALITY_THRESHOLD))
        total = len(values)
        is_selective = (n_dependent / total) < 0.20 if total > 0 else False

        essentiality = DepMapEssentiality(
            gene_effect_mean=gene_effect_mean,
            gene_effect_std=gene_effect_std,
            n_dependent_lines=n_dependent,
            total_lines=total,
            is_selective=is_selective,
        )

        return {"depmap": essentiality, "source": self.SOURCE_NAME}
