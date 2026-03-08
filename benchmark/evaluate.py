"""
Benchmarking: AUC-ROC, Precision@K vs DrugnomeAI Tclin labels.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Sequence

import numpy as np
from sklearn.metrics import roc_auc_score, average_precision_score

from rich.console import Console
from rich.table import Table

console = Console()


def precision_at_k(y_true: np.ndarray, scores: np.ndarray, k: int) -> float:
    """Precision among top-K ranked predictions."""
    top_k_idx = np.argsort(scores)[::-1][:k]
    return float(np.mean(y_true[top_k_idx]))


def recall_at_k(y_true: np.ndarray, scores: np.ndarray, k: int) -> float:
    """Recall among top-K ranked predictions."""
    top_k_idx = np.argsort(scores)[::-1][:k]
    total_positives = np.sum(y_true)
    if total_positives == 0:
        return 0.0
    return float(np.sum(y_true[top_k_idx]) / total_positives)


def evaluate_predictions(
    gene_symbols: Sequence[str],
    scores: Sequence[float],
    tclin_set: set[str],
) -> dict:
    """Compute full evaluation metrics against Tclin ground truth."""
    y_true = np.array([1 if g in tclin_set else 0 for g in gene_symbols])
    y_scores = np.array(scores)

    if y_true.sum() == 0:
        raise ValueError("No positive labels (Tclin genes) found in the evaluation set.")

    metrics = {
        "auc_roc": float(roc_auc_score(y_true, y_scores)),
        "avg_precision": float(average_precision_score(y_true, y_scores)),
        "precision_at_100": precision_at_k(y_true, y_scores, 100),
        "precision_at_500": precision_at_k(y_true, y_scores, 500),
        "recall_at_100": recall_at_k(y_true, y_scores, 100),
        "recall_at_500": recall_at_k(y_true, y_scores, 500),
        "n_genes": len(gene_symbols),
        "n_tclin": int(y_true.sum()),
    }
    return metrics


def run_benchmark(results_file: str | None = None) -> dict:
    """
    Load scored results and evaluate against PHAROS Tclin labels.

    Args:
        results_file: Path to JSON results file from `python main.py score --batch`.
                      If None, uses ./results.json
    """
    results_path = Path(results_file or "results.json")

    if not results_path.exists():
        console.print(f"[red]Results file not found: {results_path}[/red]")
        console.print("Run: python main.py score --batch genes.txt --output results.json")
        return {}

    with open(results_path) as f:
        data = json.load(f)

    if not data:
        console.print("[yellow]Results file is empty.[/yellow]")
        return {}

    gene_symbols = [r["gene_symbol"] for r in data]
    overall_scores = [r["overall_score"] for r in data]
    sm_scores = [r["small_molecule_score"] for r in data]
    ab_scores = [r["antibody_score"] for r in data]
    pt_scores = [r["protac_score"] for r in data]
    ppr_scores = [r["pagerank_score"] for r in data]

    # Ground truth: Tclin genes from PHAROS TDL in results
    tclin_set = {r["gene_symbol"] for r in data if r.get("pharos_tdl") == "Tclin"}

    if len(tclin_set) < 10:
        console.print(f"[yellow]Warning: only {len(tclin_set)} Tclin genes in results. "
                      "Consider running a larger gene set for reliable AUC.[/yellow]")

    table = Table(title="Agent4Target Benchmark vs PHAROS Tclin Labels")
    table.add_column("Score Type", style="cyan")
    table.add_column("AUC-ROC", justify="right")
    table.add_column("AvgPrec", justify="right")
    table.add_column("P@100", justify="right")
    table.add_column("P@500", justify="right")

    all_metrics = {}
    for label, scores in [
        ("Overall", overall_scores),
        ("Small Molecule", sm_scores),
        ("Antibody (mAb)", ab_scores),
        ("PROTAC", pt_scores),
        ("PageRank (PPR)", ppr_scores),
    ]:
        try:
            m = evaluate_predictions(gene_symbols, scores, tclin_set)
            all_metrics[label] = m
            table.add_row(
                label,
                f"{m['auc_roc']:.4f}",
                f"{m['avg_precision']:.4f}",
                f"{m['precision_at_100']:.4f}",
                f"{m['precision_at_500']:.4f}",
            )
        except Exception as exc:
            table.add_row(label, "ERR", "ERR", "ERR", str(exc))

    console.print(table)
    console.print(f"\nGenes evaluated: {len(gene_symbols)}, Tclin positives: {len(tclin_set)}")

    return all_metrics
