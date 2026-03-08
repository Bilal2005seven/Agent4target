# Agent4Target — Technical Architecture

## Overview

Agent4Target is a **modular, agent-based drug target identification system** that fuses:

1. A **Neo4j knowledge graph** (structural graph of biological relationships)
2. **Five external evidence sources** (Open Targets, STRING, DGIdb, PHAROS, DepMap)
3. **Personalized PageRank** (graph algorithm as the core scoring engine)
4. A **LangGraph 4-node pipeline** (collect → normalize → score → explain)
5. **Pydantic v2 schemas** for fully validated data contracts throughout

The system is **reproducible** (same inputs → same scores), **interpretable** (every
score point is traceable to a specific database record), and **modality-aware** (separate
scores for small molecules, monoclonal antibodies, and PROTACs).

---

## System Architecture Diagram

```
┌────────────────────────────────────────────────────────────────────┐
│                    EXTERNAL DATA SOURCES                           │
│                                                                    │
│  Open Targets      STRING DB       DGIdb         PHAROS   DepMap  │
│  (GraphQL API)  (REST API)    (dgipy lib)  (GraphQL API)  (CSV)   │
└────────┬──────────────┬──────────────┬──────────────┬────────┬───┘
         │              │              │              │        │
         └──────────────┴──────────────┴──────────────┴────────┘
                                       │
                            ┌──────────▼──────────┐
                            │   KG Builder        │
                            │   (kg/builder.py)   │
                            │   ThreadPoolExecutor│
                            │   5 sources parallel│
                            └──────────┬──────────┘
                                       │
                            ┌──────────▼──────────┐
                            │   KG Loader         │◄── Redis Cache
                            │   (kg/loader.py)    │    (pipeline/cache.py)
                            │   APOC MERGE batch  │
                            └──────────┬──────────┘
                                       │
         ┌─────────────────────────────▼─────────────────────────────┐
         │                   NEO4J 5.x                               │
         │          (APOC + Graph Data Science plugins)              │
         │                                                            │
         │  Nodes: Gene, Drug, Disease, Pathway, CellLine            │
         │  Edges: INTERACTS_WITH, TARGETS, ASSOCIATED_WITH,         │
         │         MEMBER_OF, ESSENTIAL_IN, APPROVED_FOR             │
         │                                                            │
         │  ~20K gene nodes | ~1M PPI edges                          │
         └─────────────────────────────┬─────────────────────────────┘
                                       │ GDS.pageRank.stream()
                                       │ (scoring/pagerank.py)
         ┌─────────────────────────────▼─────────────────────────────┐
         │                  LANGGRAPH PIPELINE                       │
         │              (pipeline/graph.py)                          │
         │                                                            │
         │  ┌──────────┐  ┌───────────┐  ┌────────┐  ┌──────────┐  │
         │  │ COLLECT  │→ │ NORMALIZE │→ │ SCORE  │→ │ EXPLAIN  │  │
         │  │  Node 1  │  │  Node 2   │  │ Node 3 │  │  Node 4  │  │
         │  └──────────┘  └───────────┘  └────────┘  └──────────┘  │
         │       │               │             │            │        │
         │   evidence_raw    bundle         scores       report      │
         └─────────────────────────────┬─────────────────────────────┘
                                       │
                            ┌──────────▼──────────┐
                            │   TargetReport      │
                            │   (Pydantic JSON)   │
                            │   overall_score     │
                            │   modality_scores   │
                            │   explanation       │
                            └─────────────────────┘
```

---

## Data Model

### Node Types in Neo4j

| Label | Primary Key | Key Properties |
|---|---|---|
| `Gene` | `ensembl_id` | symbol, uniprot_id, pharos_tdl, is_membrane, is_secreted |
| `Drug` | `chembl_id` | name, approved |
| `Disease` | `efo_id` | name |
| `Pathway` | `pathway_id` | name |
| `CellLine` | `depmap_id` | name |

### Relationship Types

| Relationship | From → To | Key Properties |
|---|---|---|
| `INTERACTS_WITH` | Gene ↔ Gene | confidence (0–1, STRING score) |
| `TARGETS` | Drug → Gene | interaction_type, approved |
| `ASSOCIATED_WITH` | Disease → Gene | score (0–1, OT score), evidence_types |
| `MEMBER_OF` | Gene → Pathway | (none) |
| `ESSENTIAL_IN` | Gene → CellLine | gene_effect (Chronos) |

### Pydantic Schema Hierarchy

```
TargetReport
├── gene_symbol, ensembl_id
├── overall_score, small_molecule_score, antibody_score, protac_score, pagerank_score
├── pharos_tdl
├── EvidenceBundle
│   ├── gene_symbol, ensembl_id, uniprot_id, entrez_id
│   ├── pharos_tdl, is_membrane, is_secreted
│   ├── list[PPINeighbor]          ← from STRING
│   ├── list[DiseaseAssociation]   ← from Open Targets
│   ├── list[DrugInteraction]      ← from Open Targets + DGIdb
│   ├── DepMapEssentiality | None  ← from DepMap
│   └── sources_queried
├── StructuredExplanation
│   ├── summary
│   ├── list[str] top_evidence
│   └── list[str] warnings
└── list[GraphPath]                ← top PPI edges as supporting paths
```

---

## Scoring Architecture

### Personalized PageRank (PPR)

PPR is the mathematical core of the scoring engine. It answers:
*"If you start a random walk from the known drug targets, how often do you visit each gene?"*

**Formal definition:**

```
PPR(v | S) = α × 1/|S| × Σ_{s∈S} e_s + (1-α) × Σ_{u∈N(v)} PPR(u|S) / deg(u)
```

Where:
- `v` = the target gene we are scoring
- `S` = set of seed nodes (Tclin genes, ~610 nodes)
- `α` = damping factor (0.85 in our config — probability of "teleporting" back to seed)
- `N(v)` = neighbors of v in the PPI graph
- Edge weights = STRING confidence scores

**Implementation:** Neo4j GDS `gds.pageRank.stream` with `sourceNodes` parameter.
We project the PPI subgraph into GDS memory once (`gds.graph.project`) then stream
scores for all nodes in one pass.

**Normalization:** Raw PPR scores are divided by the maximum score in the entire network
to produce values in [0, 1].

### Evidence Weight Aggregation

```python
evidence_score = Σ weight_i × feature_i

# where features are:
feature["ppi_known_target_neighbor"] = bundle.tclin_neighbor_fraction
feature["disease_genetic_association"] = bundle.top_disease_score
feature["approved_drug_interaction"]   = 1.0 if bundle.has_approved_drug else 0.0
feature["depmap_essentiality"]         = normalize_depmap(bundle.depmap)
```

Weight derivation: Based on DrugnomeAI Boruta feature importance. PPI connectivity
was ranked #1 (hence 40% weight). Literature signal is placeholder at 5%.

### Score Fusion

```
final_score = 0.5 × ppr_score + 0.5 × evidence_score
```

The 50/50 split was chosen because:
- PPR captures **global network position** (structural/relational signal)
- Evidence score captures **direct experimental measurements** (gene-specific signal)

### Modality Profiles

Three profiles defined in `scoring/weights.py`:

```
small_molecule:      BASE_WEIGHTS (no adjustment)
monoclonal_antibody: BASE_WEIGHTS + surface_protein_bonus (+0.20 if membrane/secreted)
                                  + intracellular_penalty (-0.20 if not)
protac:              BASE_WEIGHTS + ubiquitin_pathway_bonus (+0.25 if UPS pathway member)
```

---

## Pipeline Design — LangGraph

### Why LangGraph?

1. **State isolation:** Each node receives the full state and returns only its additions.
   No side effects.
2. **Conditional routing:** Future extensions can add conditional edges (e.g., skip
   explainer if score < 0.1).
3. **Streaming:** LangGraph supports streaming intermediate results to the CLI.
4. **Checkpointing:** Future extension — can checkpoint state to Redis and resume
   interrupted runs.

### State Flow

```python
# Initial state
{"gene_input": "EGFR", "errors": []}

# After collect_agent
+ "evidence_raw": {"open_targets": {...}, "string_db": {...}, "pharos": {...}, ...}

# After normalize_agent
+ "gene_ids": {"symbol": "EGFR", "ensembl_id": "ENSG00000146648", ...}
+ "evidence_bundle": EvidenceBundle(...)

# After score_agent
+ "scores": {"overall": 0.92, "small_molecule": 0.95, ...}
+ "is_in_ubiquitin_pathway": False

# After explain_agent
+ "report": TargetReport(...)
```

### Config Injection

The LangGraph `config["configurable"]` dict carries runtime dependencies into nodes:
```python
config = {
    "configurable": {
        "neo4j_driver": driver,      # injected by Orchestrator
        "seed_node_ids": [...],       # Tclin node IDs, pre-fetched
    }
}
```

This pattern avoids global state and makes nodes unit-testable (pass `None` for driver
in tests → PPR returns 0.0 gracefully).

---

## Caching Architecture

### Redis Cache (pipeline/cache.py)

Cache key format: `a4t:evidence:{ensembl_id}:{source}:{YYYY-MM-DD}`

TTL strategy:
- API responses (Open Targets, STRING, DGIdb, PHAROS): **24 hours**
- DepMap CSV data: **7 days** (data releases are infrequent)

The cache is transparent — the collector checks Redis before hitting external APIs.
If Redis is down, the system continues without cache (no crash, just slower).

### Local File Cache (DepMap)

The DepMap CSV (~1 GB) is downloaded once to `data/depmap/CRISPRGeneEffect.csv`.
Subsequent runs load from disk in seconds. The `DepMapCollector` checks if the file
exists before downloading.

---

## Concurrency Model

### KG Build (kg/builder.py)
- `ThreadPoolExecutor(max_workers=8)` — 8 genes processed in parallel
- Each gene fires its own collectors (5 API calls per gene)
- Total concurrent API calls: up to 40 at once
- Rate limits: built into `settings.string_rate_limit` and `settings.opentargets_rate_limit`

### Batch Scoring (pipeline/orchestrator.py)
- `ThreadPoolExecutor(max_workers=4)` — 4 genes scored simultaneously
- Each gene runs the full 4-node pipeline independently
- The Tclin seed_node_ids list is pre-fetched once and shared across all threads

### API Retry (sources/base.py)
- `tenacity.retry` with `stop_after_attempt(3)` and `wait_exponential(min=2, max=10)`
- Exponential backoff: 2s → 4s → 8s before giving up
- Failed sources contribute empty evidence (not fatal)

---

## Design Principles

| Principle | Implementation |
|---|---|
| **Determinism** | Scoring engine has zero randomness; same input → identical output |
| **Idempotency** | `MERGE` in Neo4j; `CREATE IF NOT EXISTS` for schema; re-running build-kg never duplicates |
| **Grounded explanations** | Explainer system prompt forbids speculation; LLM can only describe evidence bundle |
| **Graceful degradation** | Missing DepMap data → score without it; no Neo4j → PPR = 0.0; no LLM → fallback text |
| **Single config source** | All constants from `config/settings.py` → `.env`; zero hardcoding |
| **Explicit data contracts** | Pydantic v2 validates every data boundary; no silent type coercions |
| **`.consume()` discipline** | Every Neo4j write calls `.consume()` to prevent lazy-execution silent drops |

---

## Extension Points

### Adding a 6th data source
1. Create `sources/new_source.py` inheriting from `BaseCollector`
2. Implement `collect(ensembl_id, gene_symbol) -> dict`
3. Add to `agents/collector.py` COLLECTORS dict
4. Add a weight key in `scoring/weights.py` BASE_WEIGHTS
5. Parse the new field in `agents/normalizer.py`

### Switching the LLM
Change `LLM_PROVIDER=azure` in `.env` and set `AZURE_OPENAI_ENDPOINT` + credentials.
The `settings.make_llm_client()` factory handles the switch transparently.

### Adding conditional routing in LangGraph
```python
def should_explain(state: AgentState) -> str:
    if state["scores"]["overall"] < 0.1:
        return "skip_explain"
    return "explain"

graph.add_conditional_edges("score", should_explain, {
    "explain": "explain",
    "skip_explain": END
})
```

---

## Performance Characteristics

| Operation | Typical Time |
|---|---|
| Single gene score (KG warm) | ~2s |
| Single gene score (live APIs) | ~15–30s |
| `build-kg --sources string,pharos,dgidb` (1000 genes) | ~20 min |
| PPR batch (20,000 genes, all at once) | ~60s |
| DepMap CSV download (first run) | ~10 min |

---

## File Map

```
Agent4target/
├── main.py                     CLI (Click)
├── docker-compose.yml          Neo4j 5.x + Redis 7
├── requirements.txt
├── pyproject.toml
├── .env.example
│
├── config/
│   └── settings.py             Pydantic BaseSettings
│
├── schema/                     Data contracts
│   ├── evidence.py             PPINeighbor, EvidenceBundle, ...
│   └── report.py               TargetReport, StructuredExplanation
│
├── kg/                         KG construction layer
│   ├── schema.py               Neo4j constraints + indexes
│   ├── builder.py              Parallel ingestion orchestrator
│   └── loader.py               APOC MERGE bulk writer
│
├── sources/                    Evidence collectors
│   ├── base.py                 Abstract BaseCollector
│   ├── open_targets.py         GraphQL: disease + drug data
│   ├── string_db.py            REST: PPI edges
│   ├── dgidb.py                dgipy: drug interactions
│   ├── pharos.py               GraphQL: TDL + location
│   └── depmap.py               CSV: CRISPR essentiality
│
├── scoring/                    Deterministic scoring engine
│   ├── pagerank.py             PPR via Neo4j GDS
│   ├── weights.py              Evidence weights + modality profiles
│   └── aggregator.py           PPR + evidence → final score
│
├── agents/                     LangGraph nodes
│   ├── state.py                AgentState TypedDict
│   ├── collector.py            Node 1: fetch evidence
│   ├── normalizer.py           Node 2: clean + ID-resolve
│   ├── scorer.py               Node 3: compute scores
│   └── explainer.py            Node 4: grounded explanation
│
├── pipeline/
│   ├── graph.py                LangGraph StateGraph wiring
│   ├── orchestrator.py         Single + batch runner
│   └── cache.py                Redis TTL cache
│
├── benchmark/
│   ├── evaluate.py             AUC-ROC, Precision@K
│   └── compare_drugnomeai.py   Correlation with DrugnomeAI
│
├── tests/
│   ├── conftest.py             EGFR fixture, mock Neo4j
│   ├── test_sources.py         Collector unit tests
│   ├── test_normalizer.py      ID mapping + dedup tests
│   ├── test_scorer.py          Scoring determinism tests
│   └── test_pipeline.py        End-to-end pipeline tests
│
└── notebooks/
    ├── 01_kg_overview.ipynb
    ├── 02_target_scoring.ipynb
    └── 03_benchmarking.ipynb
```
