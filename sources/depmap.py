"""DepMap essentiality collector.

The DepMap portal no longer provides a direct download URL.
You must manually download CRISPRGeneEffect.csv and place it at:
    data/depmap/CRISPRGeneEffect.csv

Download from:
    https://depmap.org/portal/download/all/
    → Search for "CRISPRGeneEffect" → download the latest release CSV
"""
from __future__ import annotations

import threading
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from .base import BaseCollector
from schema.evidence import DepMapEssentiality
from config.settings import settings

ESSENTIALITY_THRESHOLD = -0.5   # Chronos gene effect cutoff

_MANUAL_DOWNLOAD_MSG = """
[depmap] ERROR: CRISPRGeneEffect.csv not found at {path}

  The DepMap portal no longer supports direct API downloads.
  Please download it manually:

  1. Go to: https://depmap.org/portal/download/all/
  2. Search for "CRISPRGeneEffect"
  3. Download the latest release CSV (~1 GB)
  4. Save it to: {path}

  Then re-run: python main.py build-kg --sources depmap

  To skip DepMap and build the rest of the KG now:
    python main.py build-kg --gene-file data/genes.csv --sources string,pharos,opentargets,dgidb
"""


class DepMapCollector(BaseCollector):
    SOURCE_NAME = "depmap"

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self._df: pd.DataFrame | None = None
        self._lock = threading.Lock()
        self._missing_logged = False

    def _load_data(self) -> pd.DataFrame:
        with self._lock:
            if self._df is not None:
                return self._df

            cache_path = settings.depmap_data_dir / "CRISPRGeneEffect.csv"
            settings.depmap_data_dir.mkdir(parents=True, exist_ok=True)

            if not cache_path.exists():
                if not self._missing_logged:
                    print(_MANUAL_DOWNLOAD_MSG.format(path=cache_path))
                    self._missing_logged = True
                raise FileNotFoundError(f"DepMap file not found: {cache_path}")

            print(f"[depmap] Loading {cache_path} ...")
            df = pd.read_csv(cache_path, index_col=0)
            # Columns are "SYMBOL (ENTREZ)" — extract just the symbol
            df.columns = [col.split(" (")[0].strip() for col in df.columns]
            self._df = df
            return self._df

    def collect(self, ensembl_id: str, gene_symbol: str) -> dict[str, Any]:
        try:
            df = self._load_data()
        except FileNotFoundError:
            return {"depmap": None, "source": self.SOURCE_NAME, "not_found": True}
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
