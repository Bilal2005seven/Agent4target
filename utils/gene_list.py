"""
Fetch the full list of human protein-coding genes from MyGene.info.

Usage:
    from utils.gene_list import fetch_human_genes, save_gene_list
    genes = fetch_human_genes()          # ~20 K genes
    save_gene_list(genes, "genes.csv")
"""
from __future__ import annotations

import csv
import time
from pathlib import Path

import requests

MYGENE_QUERY_URL = "https://mygene.info/v3/query"
BATCH_SIZE = 1000


def fetch_human_genes(
    gene_type: str = "protein_coding",
    batch_size: int = BATCH_SIZE,
) -> list[dict]:
    """
    Return list of {symbol, ensembl_id} dicts for all human protein-coding genes.

    Uses MyGene.info scroll API (from/size pagination) to retrieve all ~20 K genes
    in batches without hitting rate limits.
    """
    genes: list[dict] = []
    offset = 0

    print(f"[gene_list] Fetching human {gene_type} genes from MyGene.info …")

    while True:
        params = {
            "q": f"type_of_gene:{gene_type}",
            "species": "human",
            "fields": "symbol,ensembl.gene",
            "size": batch_size,
            "from": offset,
        }
        try:
            resp = requests.get(MYGENE_QUERY_URL, params=params, timeout=30)
            resp.raise_for_status()
            data = resp.json()
        except Exception as exc:
            print(f"[gene_list] WARNING: request failed at offset {offset}: {exc}")
            break

        hits = data.get("hits", [])
        if not hits:
            break

        for hit in hits:
            symbol = hit.get("symbol")
            ensembl = hit.get("ensembl", {})
            if isinstance(ensembl, list):
                ensembl = ensembl[0]
            ensembl_id = ensembl.get("gene") if isinstance(ensembl, dict) else None
            if symbol and ensembl_id:
                genes.append({"symbol": symbol, "ensembl_id": ensembl_id})

        offset += len(hits)
        total = data.get("total", 0)
        print(f"[gene_list]   {offset}/{total} fetched …", end="\r")

        if offset >= total or len(hits) < batch_size:
            break

        time.sleep(0.3)  # be polite to the API

    print(f"\n[gene_list] Done — {len(genes)} genes retrieved.")
    return genes


def save_gene_list(genes: list[dict], path: str | Path = "genes.csv") -> Path:
    """Write gene list to a CSV file with columns: ensembl_id,symbol."""
    out = Path(path)
    out.parent.mkdir(parents=True, exist_ok=True)
    with open(out, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=["ensembl_id", "symbol"])
        writer.writeheader()
        writer.writerows(genes)
    print(f"[gene_list] Saved {len(genes)} genes → {out}")
    return out


if __name__ == "__main__":
    genes = fetch_human_genes()
    save_gene_list(genes, "data/genes.csv")
