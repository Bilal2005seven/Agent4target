"""
KG Builder: orchestrates all 5 source ingestions in parallel,
then persists to Neo4j via KGLoader.
"""
from __future__ import annotations

import concurrent.futures
from typing import Any

from neo4j import Driver

from .loader import KGLoader
from .schema import apply_schema
from sources import (
    OpenTargetsCollector,
    StringDBCollector,
    DGIdbCollector,
    PharosCollector,
    DepMapCollector,
    HarmonizomeCollector,
)


# Minimal seed gene list for bootstrapping — full list loaded from Neo4j Tclin nodes after first run
SEED_TCLIN_SYMBOLS = {
    "EGFR", "BRAF", "ALK", "MET", "KRAS", "PIK3CA", "AKT1",
    "ERBB2", "RET", "FGFR1", "FGFR2", "FGFR3", "CDK4", "CDK6",
    "BCR", "ABL1", "KIT", "PDGFRA", "FLT3", "IDH1", "IDH2",
}


class KGBuilder:
    def __init__(self, driver: Driver, sources: list[str] | None = None):
        self.driver = driver
        self.loader = KGLoader(driver)
        self.sources = set(sources or ["string", "pharos", "opentargets", "dgidb", "depmap"])

        # Inject known Tclin symbols into STRING collector
        StringDBCollector.TCLIN_SYMBOLS = SEED_TCLIN_SYMBOLS

        self.collectors = {}
        if "opentargets" in self.sources:
            self.collectors["opentargets"] = OpenTargetsCollector()
        if "string" in self.sources:
            self.collectors["string"] = StringDBCollector()
        if "dgidb" in self.sources:
            self.collectors["dgidb"] = DGIdbCollector()
        if "pharos" in self.sources:
            self.collectors["pharos"] = PharosCollector()
        if "depmap" in self.sources:
            self.collectors["depmap"] = DepMapCollector()
        if "harmonizome" in self.sources:
            self.collectors["harmonizome"] = HarmonizomeCollector()

    def build(self, gene_list: list[dict]) -> None:
        """
        gene_list: list of {ensembl_id, symbol} dicts
        Runs all collectors in parallel per gene, then merges into Neo4j.
        """
        apply_schema(self.driver)

        gene_nodes = []
        ppi_edges_all: list[dict] = []
        disease_assocs_all: list[dict] = []
        drug_ints_all: list[dict] = []
        pathway_memberships_all: list[dict] = []

        print(f"[builder] Processing {len(gene_list)} genes across {list(self.collectors.keys())} sources...")

        with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:
            futures = {
                pool.submit(self._collect_gene, g): g
                for g in gene_list
            }
            for future in concurrent.futures.as_completed(futures):
                gene = futures[future]
                try:
                    result = future.result()
                    gene_nodes.append(result["gene_node"])
                    ppi_edges_all.extend(result.get("ppi_edges", []))
                    disease_assocs_all.extend(result.get("disease_assocs", []))
                    drug_ints_all.extend(result.get("drug_ints", []))
                    pathway_memberships_all.extend(result.get("pathway_memberships", []))
                except Exception as exc:
                    print(f"[builder] ERROR for {gene['symbol']}: {exc}")

        print(f"[builder] Collected totals — genes:{len(gene_nodes)}, PPI edges:{len(ppi_edges_all)}, disease assocs:{len(disease_assocs_all)}, drug ints:{len(drug_ints_all)}")

        # Bulk merge
        if gene_nodes:
            self.loader.merge_genes(gene_nodes)
        if ppi_edges_all:
            self.loader.merge_ppi_edges(ppi_edges_all)

        # Merge disease + drug nodes before edges
        diseases = {d["efo_id"]: d for d in disease_assocs_all if d.get("efo_id")}
        drugs = {d["chembl_id"]: d for d in drug_ints_all if d.get("chembl_id")}
        if diseases:
            self.loader.merge_diseases(list(diseases.values()))
        if drugs:
            self.loader.merge_drugs(list(drugs.values()))
        if disease_assocs_all:
            self.loader.merge_disease_gene_edges(disease_assocs_all)
        if drug_ints_all:
            self.loader.merge_drug_gene_edges(drug_ints_all)
        if pathway_memberships_all:
            self.loader.merge_pathway_edges(pathway_memberships_all)

        print(f"[builder] KG build complete. {len(gene_nodes)} genes loaded.")

    def _collect_gene(self, gene: dict) -> dict[str, Any]:
        ensembl_id = gene["ensembl_id"]
        symbol = gene["symbol"]

        results: dict[str, Any] = {
            "gene_node": {
                "ensembl_id": ensembl_id,
                "symbol": symbol,
                "uniprot_id": "",
                "pharos_tdl": "Tdark",
                "is_membrane": False,
                "is_secreted": False,
                "gene_family": "",
            },
            "ppi_edges": [],
            "disease_assocs": [],
            "drug_ints": [],
            "pathway_memberships": [],
        }

        # Run all collectors
        for name, collector in self.collectors.items():
            try:
                data = collector.collect(ensembl_id, symbol)
            except Exception as exc:
                print(f"[builder] {name} failed for {symbol}: {exc}")
                continue

            if name == "pharos":
                results["gene_node"]["pharos_tdl"] = data.get("pharos_tdl", "Tdark")
                results["gene_node"]["is_membrane"] = data.get("is_membrane", False)
                results["gene_node"]["is_secreted"] = data.get("is_secreted", False)

            elif name == "string":
                for neighbor in data.get("ppi_neighbors", []):
                    if neighbor.gene_symbol:
                        results["ppi_edges"].append({
                            "gene_a": ensembl_id,
                            "gene_b_symbol": neighbor.gene_symbol,
                            "confidence": neighbor.confidence,
                            "source": "string_db",
                        })

            elif name == "opentargets":
                disease_list = data.get("disease_associations", [])
                drug_list = data.get("drug_interactions", [])
                if not disease_list and not drug_list and "error" not in data:
                    print(f"[builder] opentargets: no disease/drug data for {symbol}")
                for da in disease_list:
                    results["disease_assocs"].append({
                        "efo_id": da.disease_id,
                        "name": da.disease_name,
                        "ensembl_id": ensembl_id,
                        "score": da.score,
                        "evidence_types": da.evidence_types,
                    })
                for di in drug_list:
                    # Use ChEMBL ID if present, otherwise fall back to a synthetic key
                    chembl_id = di.drug_chembl_id or f"ot:{di.drug_name.lower().replace(' ', '_')}"
                    if di.drug_name:
                        results["drug_ints"].append({
                            "chembl_id": chembl_id,
                            "name": di.drug_name,
                            "ensembl_id": ensembl_id,
                            "interaction_type": di.interaction_type,
                            "approved": di.approved,
                        })

            elif name == "dgidb":
                for di in data.get("drug_interactions", []):
                    # Use ChEMBL ID if present, otherwise fall back to a synthetic key
                    chembl_id = di.drug_chembl_id or f"dgidb:{di.drug_name.lower().replace(' ', '_')}"
                    if di.drug_name:
                        results["drug_ints"].append({
                            "chembl_id": chembl_id,
                            "name": di.drug_name,
                            "ensembl_id": ensembl_id,
                            "interaction_type": di.interaction_type,
                            "approved": di.approved,
                        })

            elif name == "harmonizome":
                # Gene family → stored on Gene node
                if data.get("gene_family"):
                    results["gene_node"]["gene_family"] = data["gene_family"]
                # Pathways → MEMBER_OF edges
                for pw in data.get("pathways", []):
                    results["pathway_memberships"].append({
                        "ensembl_id": ensembl_id,
                        "pathway_id": pw["pathway_id"],
                        "pathway_name": pw["pathway_name"],
                    })
                # DrugBank drugs — no ChEMBL ID so go into drug_ints
                # only if drug_name is non-empty (Harmonizome has no IDs to dedup on)
                for di in data.get("drug_interactions", []):
                    results["drug_ints"].append({
                        "chembl_id": f"hzm:{di.drug_name.lower().replace(' ', '_')}",
                        "name": di.drug_name,
                        "ensembl_id": ensembl_id,
                        "interaction_type": di.interaction_type,
                        "approved": di.approved,
                    })

        return results
