#!/usr/bin/env python3
"""
Agent4Target CLI
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import click
from rich.console import Console
from rich.table import Table

console = Console()


@click.group()
def cli():
    """Agent4Target — drug target identification with Personalized PageRank."""
    pass


# ── Build KG ──────────────────────────────────────────────────────────────────

@cli.command("build-kg")
@click.option("--sources", default="all", show_default=True,
              help="Comma-separated sources: string,pharos,opentargets,dgidb,depmap (or 'all')")
@click.option("--gene-file", type=click.Path(exists=True),
              help="Optional path to gene list CSV with columns ensembl_id,symbol")
def build_kg(sources: str, gene_file: str | None):
    """Build the knowledge graph from external databases (run once)."""
    from neo4j import GraphDatabase
    from config.settings import settings
    from kg.builder import KGBuilder

    source_list = None if sources == "all" else [s.strip() for s in sources.split(",")]

    driver = GraphDatabase.driver(
        settings.neo4j_uri, auth=(settings.neo4j_user, settings.neo4j_password)
    )

    gene_list = _load_gene_list(gene_file)
    if not gene_list:
        console.print("[yellow]No gene list provided. Loading a minimal bootstrap set.[/yellow]")
        gene_list = _bootstrap_gene_list()

    builder = KGBuilder(driver, sources=source_list)
    builder.build(gene_list)
    driver.close()
    console.print(f"[green]KG build complete. {len(gene_list)} genes processed.[/green]")


# ── Score ─────────────────────────────────────────────────────────────────────

@cli.command("score")
@click.argument("gene", required=False)
@click.option("--modality", default="small_molecule", show_default=True,
              type=click.Choice(["small_molecule", "monoclonal_antibody", "protac"]),
              help="Drug modality for scoring")
@click.option("--explain", is_flag=True, help="Include LLM explanation in output")
@click.option("--batch", type=click.Path(exists=True),
              help="Path to file with one gene per line (batch mode)")
@click.option("--output", type=click.Path(),
              help="Output JSON file (batch mode only)")
@click.option("--workers", default=4, show_default=True, help="Parallel workers for batch")
def score(gene: str | None, modality: str, explain: bool, batch: str | None, output: str | None, workers: int):
    """Score a gene or batch of genes for drug target potential."""
    from pipeline.orchestrator import Orchestrator

    with Orchestrator() as orch:
        if batch:
            genes = Path(batch).read_text().strip().splitlines()
            genes = [g.strip() for g in genes if g.strip()]
            out_path = Path(output) if output else Path("results.json")
            reports = orch.run_batch(genes, output_path=out_path, max_workers=workers)
            _print_batch_table(reports, modality)
        elif gene:
            try:
                report = orch.run(gene)
                _print_report(report, modality, show_explain=explain)
            except Exception as exc:
                console.print(f"[red]ERROR: {exc}[/red]")
                sys.exit(1)
        else:
            console.print("[red]Provide a GENE argument or --batch file.[/red]")
            sys.exit(1)


# ── Explain only ──────────────────────────────────────────────────────────────

@cli.command("explain")
@click.argument("gene")
def explain_cmd(gene: str):
    """Generate just the explanation for a gene (no score printout)."""
    from pipeline.orchestrator import Orchestrator

    with Orchestrator() as orch:
        report = orch.run(gene)
        console.print(f"\n[bold]{report.gene_symbol}[/bold] — {report.explanation.summary}\n")
        for bullet in report.explanation.top_evidence:
            console.print(f"  • {bullet}")
        if report.explanation.warnings:
            console.print("\n[yellow]Warnings:[/yellow]")
            for w in report.explanation.warnings:
                console.print(f"  ⚠ {w}")


# ── KG stats ──────────────────────────────────────────────────────────────────

@cli.command("kg-stats")
def kg_stats():
    """Print node and edge counts in the Neo4j knowledge graph."""
    from neo4j import GraphDatabase
    from config.settings import settings

    driver = GraphDatabase.driver(
        settings.neo4j_uri, auth=(settings.neo4j_user, settings.neo4j_password)
    )

    queries = {
        "Gene nodes": "MATCH (g:Gene) RETURN count(g) AS n",
        "Drug nodes": "MATCH (d:Drug) RETURN count(d) AS n",
        "Disease nodes": "MATCH (d:Disease) RETURN count(d) AS n",
        "PPI edges": "MATCH ()-[r:INTERACTS_WITH]-() RETURN count(r)/2 AS n",
        "Drug-Gene edges": "MATCH ()-[r:TARGETS]->() RETURN count(r) AS n",
        "Disease-Gene edges": "MATCH ()-[r:ASSOCIATED_WITH]->() RETURN count(r) AS n",
        "Tclin genes": "MATCH (g:Gene {pharos_tdl: 'Tclin'}) RETURN count(g) AS n",
    }

    table = Table(title="Knowledge Graph Statistics")
    table.add_column("Metric", style="cyan")
    table.add_column("Count", justify="right", style="green")

    with driver.session() as session:
        for label, q in queries.items():
            try:
                rec = session.run(q).single()
                count = rec["n"] if rec else 0
            except Exception as e:
                count = f"ERR: {e}"
            table.add_row(label, str(count))

    driver.close()
    console.print(table)


# ── Fetch gene list ───────────────────────────────────────────────────────────

@cli.command("fetch-genes")
@click.option("--output", default="data/genes.csv", show_default=True,
              help="Output CSV path (columns: ensembl_id, symbol)")
def fetch_genes(output: str):
    """Download the full human protein-coding gene list (~20K genes) from MyGene.info."""
    from utils.gene_list import fetch_human_genes, save_gene_list
    genes = fetch_human_genes()
    path = save_gene_list(genes, output)
    console.print(f"[green]Saved {len(genes)} genes → {path}[/green]")


# ── Health check ──────────────────────────────────────────────────────────────

@cli.command("health")
def health():
    """Check Neo4j and Redis connectivity."""
    from pipeline.health import check_all

    results = check_all(raise_on_failure=False)
    all_ok = True
    for ok, msg in results:
        style = "green" if ok else "red"
        icon = "✓" if ok else "✗"
        console.print(f"[{style}]{icon} {msg}[/{style}]")
        if not ok:
            all_ok = False
    if not all_ok:
        sys.exit(1)


# ── Benchmark ─────────────────────────────────────────────────────────────────

@cli.command("benchmark")
def benchmark():
    """Run benchmarking evaluation against DrugnomeAI Tclin labels."""
    from benchmark.evaluate import run_benchmark
    run_benchmark()


# ── Helpers ───────────────────────────────────────────────────────────────────

def _load_gene_list(gene_file: str | None) -> list[dict]:
    if not gene_file:
        return []
    import csv
    genes = []
    with open(gene_file, newline="") as f:
        reader = csv.DictReader(f)
        fieldnames = reader.fieldnames or []
        missing = [c for c in ("ensembl_id", "symbol") if c not in fieldnames]
        if missing:
            console.print(
                f"[red]ERROR: Gene file is missing required columns: {missing}[/red]\n"
                "  Expected CSV header: ensembl_id,symbol"
            )
            sys.exit(1)
        for row in reader:
            genes.append({"ensembl_id": row["ensembl_id"], "symbol": row["symbol"]})
    return genes


def _bootstrap_gene_list() -> list[dict]:
    """Minimal gene list for smoke-testing the pipeline."""
    return [
        {"ensembl_id": "ENSG00000146648", "symbol": "EGFR"},
        {"ensembl_id": "ENSG00000157764", "symbol": "BRAF"},
        {"ensembl_id": "ENSG00000171862", "symbol": "PTEN"},
        {"ensembl_id": "ENSG00000141510", "symbol": "TP53"},
        {"ensembl_id": "ENSG00000133703", "symbol": "KRAS"},
        {"ensembl_id": "ENSG00000136997", "symbol": "MYC"},
    ]


def _print_report(report, modality: str, show_explain: bool = False):
    score_map = {
        "small_molecule": report.small_molecule_score,
        "monoclonal_antibody": report.antibody_score,
        "protac": report.protac_score,
    }
    selected_score = score_map.get(modality, report.overall_score)

    table = Table(title=f"Target Report: {report.gene_symbol}")
    table.add_column("Field", style="cyan")
    table.add_column("Value", style="white")

    table.add_row("Gene", f"{report.gene_symbol} ({report.ensembl_id})")
    table.add_row("PHAROS TDL", report.pharos_tdl)
    table.add_row("Overall Score", f"{report.overall_score:.4f}")
    table.add_row(f"{modality} Score", f"{selected_score:.4f}")
    table.add_row("PageRank Score", f"{report.pagerank_score:.4f}")
    table.add_row("PPI Neighbors", str(len(report.evidence.ppi_neighbors)))
    table.add_row("Disease Associations", str(len(report.evidence.disease_associations)))
    table.add_row("Drug Interactions", str(len(report.evidence.drug_interactions)))
    table.add_row("Has Approved Drug", str(report.evidence.has_approved_drug))
    table.add_row("Timestamp", str(report.timestamp))

    console.print(table)

    if show_explain:
        console.print(f"\n[bold]Explanation:[/bold] {report.explanation.summary}")
        for bullet in report.explanation.top_evidence:
            console.print(f"  • {bullet}")
        if report.explanation.warnings:
            for w in report.explanation.warnings:
                console.print(f"  [yellow]⚠ {w}[/yellow]")


def _print_batch_table(reports, modality: str):
    table = Table(title=f"Batch Results ({modality})")
    table.add_column("Rank", style="dim")
    table.add_column("Gene", style="cyan")
    table.add_column("TDL", style="magenta")
    table.add_column("Overall", justify="right")
    table.add_column("PageRank", justify="right")
    table.add_column("Approved Drug")

    if len(reports) > 50:
        console.print(f"[yellow]Showing top 50 of {len(reports)} results. See output JSON for full list.[/yellow]")

    for i, r in enumerate(reports[:50], 1):
        score_val = {
            "small_molecule": r.small_molecule_score,
            "monoclonal_antibody": r.antibody_score,
            "protac": r.protac_score,
        }.get(modality, r.overall_score)
        table.add_row(
            str(i),
            r.gene_symbol,
            r.pharos_tdl,
            f"{r.overall_score:.3f}",
            f"{r.pagerank_score:.3f}",
            "Yes" if r.evidence.has_approved_drug else "No",
        )

    console.print(table)


if __name__ == "__main__":
    cli()
