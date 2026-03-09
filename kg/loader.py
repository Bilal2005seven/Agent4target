"""
APOC-based bulk MERGE loader for Neo4j.
All writes call .consume() to prevent lazy-execution silent drops.
"""
from __future__ import annotations

from typing import Any
from neo4j import Driver


class KGLoader:
    def __init__(self, driver: Driver, database: str = "neo4j"):
        self.driver = driver
        self.database = database

    def _run(self, cypher: str, params: dict[str, Any] | None = None) -> None:
        with self.driver.session(database=self.database) as session:
            session.run(cypher, params or {}).consume()

    # ── Gene nodes ────────────────────────────────────────────────────────────

    def merge_genes(self, genes: list[dict]) -> None:
        """
        genes: list of dicts with keys ensembl_id, symbol, uniprot_id,
               pharos_tdl, is_membrane, is_secreted
        """
        cypher = """
        UNWIND $rows AS row
        MERGE (g:Gene {ensembl_id: row.ensembl_id})
        SET g.symbol       = row.symbol,
            g.uniprot_id   = row.uniprot_id,
            g.pharos_tdl   = row.pharos_tdl,
            g.is_membrane  = row.is_membrane,
            g.is_secreted  = row.is_secreted,
            g.gene_family  = row.gene_family
        """
        self._run(cypher, {"rows": genes})
        print(f"[loader] Merged {len(genes)} Gene nodes.")

    # ── Drug nodes ────────────────────────────────────────────────────────────

    def merge_drugs(self, drugs: list[dict]) -> None:
        """
        drugs: list of dicts with keys chembl_id, name, approved
        """
        cypher = """
        UNWIND $rows AS row
        MERGE (d:Drug {chembl_id: row.chembl_id})
        SET d.name     = row.name,
            d.approved = row.approved
        """
        self._run(cypher, {"rows": drugs})
        print(f"[loader] Merged {len(drugs)} Drug nodes.")

    # ── Disease nodes ─────────────────────────────────────────────────────────

    def merge_diseases(self, diseases: list[dict]) -> None:
        """
        diseases: list of dicts with keys efo_id, name
        """
        cypher = """
        UNWIND $rows AS row
        MERGE (dis:Disease {efo_id: row.efo_id})
        SET dis.name = row.name
        """
        self._run(cypher, {"rows": diseases})
        print(f"[loader] Merged {len(diseases)} Disease nodes.")

    # ── PPI edges (INTERACTS_WITH) ────────────────────────────────────────────

    def merge_ppi_edges(self, edges: list[dict]) -> None:
        """
        edges: list of dicts with keys gene_a (ensembl_id), gene_b_symbol (symbol), confidence
        Neighbor genes are stub-merged by symbol so the relationship can always be created.
        """
        cypher = """
        UNWIND $rows AS row
        MATCH (a:Gene {ensembl_id: row.gene_a})
        MERGE (b:Gene {symbol: row.gene_b_symbol})
        MERGE (a)-[r:INTERACTS_WITH]-(b)
        SET r.confidence = row.confidence,
            r.source     = row.source
        """
        self._run(cypher, {"rows": edges})
        print(f"[loader] Merged {len(edges)} INTERACTS_WITH edges.")

    # ── Drug-Gene edges (TARGETS) ──────────────────────────────────────────────

    def merge_drug_gene_edges(self, interactions: list[dict]) -> None:
        """
        interactions: dicts with chembl_id, ensembl_id, interaction_type, approved
        """
        cypher = """
        UNWIND $rows AS row
        MATCH (d:Drug {chembl_id: row.chembl_id})
        MATCH (g:Gene {ensembl_id: row.ensembl_id})
        MERGE (d)-[r:TARGETS]->(g)
        SET r.interaction_type = row.interaction_type,
            r.approved         = row.approved
        """
        self._run(cypher, {"rows": interactions})
        print(f"[loader] Merged {len(interactions)} TARGETS edges.")

    # ── Disease-Gene edges (ASSOCIATED_WITH) ──────────────────────────────────

    def merge_disease_gene_edges(self, associations: list[dict]) -> None:
        """
        associations: dicts with efo_id, ensembl_id, score, evidence_types
        """
        cypher = """
        UNWIND $rows AS row
        MATCH (dis:Disease {efo_id: row.efo_id})
        MATCH (g:Gene {ensembl_id: row.ensembl_id})
        MERGE (dis)-[r:ASSOCIATED_WITH]->(g)
        SET r.score          = row.score,
            r.evidence_types = row.evidence_types
        """
        self._run(cypher, {"rows": associations})
        print(f"[loader] Merged {len(associations)} ASSOCIATED_WITH edges.")

    # ── Pathway membership (MEMBER_OF) ────────────────────────────────────────

    def merge_pathway_edges(self, memberships: list[dict]) -> None:
        """
        memberships: dicts with ensembl_id, pathway_id, pathway_name
        """
        cypher = """
        UNWIND $rows AS row
        MERGE (p:Pathway {pathway_id: row.pathway_id})
        SET p.name = row.pathway_name
        WITH p, row
        MATCH (g:Gene {ensembl_id: row.ensembl_id})
        MERGE (g)-[:MEMBER_OF]->(p)
        """
        self._run(cypher, {"rows": memberships})
        print(f"[loader] Merged {len(memberships)} MEMBER_OF edges.")

    # ── DepMap essentiality (ESSENTIAL_IN) ────────────────────────────────────

    def merge_essentiality_edges(self, essentiality: list[dict]) -> None:
        """
        essentiality: dicts with ensembl_id, depmap_id, cell_line_name, gene_effect
        """
        cypher = """
        UNWIND $rows AS row
        MERGE (c:CellLine {depmap_id: row.depmap_id})
        SET c.name = row.cell_line_name
        WITH c, row
        MATCH (g:Gene {ensembl_id: row.ensembl_id})
        MERGE (g)-[r:ESSENTIAL_IN]->(c)
        SET r.gene_effect = row.gene_effect
        """
        self._run(cypher, {"rows": essentiality})
        print(f"[loader] Merged {len(essentiality)} ESSENTIAL_IN edges.")
