"""
Idempotent Neo4j schema setup — run once before ingestion.
Creates node constraints and indexes required by Agent4Target.
"""
from __future__ import annotations

from neo4j import Driver


CONSTRAINTS = [
    "CREATE CONSTRAINT gene_ensembl IF NOT EXISTS FOR (g:Gene) REQUIRE g.ensembl_id IS UNIQUE",
    "CREATE CONSTRAINT drug_chembl   IF NOT EXISTS FOR (d:Drug) REQUIRE d.chembl_id IS UNIQUE",
    "CREATE CONSTRAINT disease_efo   IF NOT EXISTS FOR (dis:Disease) REQUIRE dis.efo_id IS UNIQUE",
    "CREATE CONSTRAINT pathway_id    IF NOT EXISTS FOR (p:Pathway) REQUIRE p.pathway_id IS UNIQUE",
    "CREATE CONSTRAINT cellline_id   IF NOT EXISTS FOR (c:CellLine) REQUIRE c.depmap_id IS UNIQUE",
]

INDEXES = [
    "CREATE INDEX gene_symbol  IF NOT EXISTS FOR (g:Gene) ON (g.symbol)",
    "CREATE INDEX gene_tdl     IF NOT EXISTS FOR (g:Gene) ON (g.pharos_tdl)",
    "CREATE INDEX gene_uniprot IF NOT EXISTS FOR (g:Gene) ON (g.uniprot_id)",
    "CREATE INDEX drug_name    IF NOT EXISTS FOR (d:Drug) ON (d.name)",
    "CREATE INDEX disease_name IF NOT EXISTS FOR (dis:Disease) ON (dis.name)",
]


def apply_schema(driver: Driver, database: str = "neo4j") -> None:
    with driver.session(database=database) as session:
        for stmt in CONSTRAINTS + INDEXES:
            session.run(stmt).consume()
    print(f"[kg/schema] Applied {len(CONSTRAINTS)} constraints + {len(INDEXES)} indexes.")
