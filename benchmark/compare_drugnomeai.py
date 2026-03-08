"""
Compare Agent4Target scores to DrugnomeAI published scores.
Computes Pearson/Spearman correlation and Venn diagram of top-500 genes.
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import pearsonr, spearmanr
from rich.console import Console

console = Console()

# DrugnomeAI supplementary data should be downloaded from:
# https://www.nature.com/articles/s42003-022-04245-4 (Supplementary Table S1)
DRUGNOMEAI_SCORES_PATH = Path("data/drugnomeai_scores.csv")


def compare(
    a4t_results_path: str = "results.json",
    drugnomeai_path: str | None = None,
) -> dict:
    """
    Compare Agent4Target scores to DrugnomeAI.

    DrugnomeAI CSV expected columns: gene_symbol, drugnomeai_score
    """
    dna_path = Path(drugnomeai_path or DRUGNOMEAI_SCORES_PATH)

    if not dna_path.exists():
        console.print(f"[yellow]DrugnomeAI scores file not found: {dna_path}[/yellow]")
        console.print("Download from the paper's supplementary data and save as data/drugnomeai_scores.csv")
        return {}

    a4t_path = Path(a4t_results_path)
    if not a4t_path.exists():
        console.print(f"[red]Results file not found: {a4t_path}[/red]")
        return {}

    # Load data
    with open(a4t_path) as f:
        a4t_data = json.load(f)
    dna_df = pd.read_csv(dna_path)

    a4t_df = pd.DataFrame([
        {"gene_symbol": r["gene_symbol"], "a4t_score": r["overall_score"]}
        for r in a4t_data
    ])

    # Merge on gene_symbol
    merged = pd.merge(a4t_df, dna_df[["gene_symbol", "drugnomeai_score"]], on="gene_symbol")

    if len(merged) < 20:
        console.print(f"[yellow]Only {len(merged)} genes overlap. Results may not be reliable.[/yellow]")
        if len(merged) == 0:
            return {}

    a4t_scores = merged["a4t_score"].values
    dna_scores = merged["drugnomeai_score"].values

    pearson_r, pearson_p = pearsonr(a4t_scores, dna_scores)
    spearman_r, spearman_p = spearmanr(a4t_scores, dna_scores)

    # Top-500 Venn overlap
    top500_a4t = set(
        merged.nlargest(500, "a4t_score")["gene_symbol"].values
    )
    top500_dna = set(
        merged.nlargest(500, "drugnomeai_score")["gene_symbol"].values
    )
    overlap = top500_a4t & top500_dna
    jaccard = len(overlap) / len(top500_a4t | top500_dna) if (top500_a4t | top500_dna) else 0

    results = {
        "n_genes_compared": len(merged),
        "pearson_r": float(pearson_r),
        "pearson_p": float(pearson_p),
        "spearman_r": float(spearman_r),
        "spearman_p": float(spearman_p),
        "top500_overlap": len(overlap),
        "top500_jaccard": float(jaccard),
    }

    console.print("\n[bold]Agent4Target vs DrugnomeAI Comparison[/bold]")
    console.print(f"  Genes compared: {len(merged)}")
    console.print(f"  Pearson r={pearson_r:.4f} (p={pearson_p:.2e})")
    console.print(f"  Spearman r={spearman_r:.4f} (p={spearman_p:.2e})")
    console.print(f"  Top-500 overlap: {len(overlap)} / 500 (Jaccard={jaccard:.3f})")

    return results


if __name__ == "__main__":
    compare()
