# Agent4Target

> **Agent-based drug target identification using Personalized PageRank, a Neo4j knowledge graph, and a LangGraph 4-node pipeline.**

Given a human gene name or Ensembl ID, Agent4Target:
1. Queries five scientific databases in parallel
2. Builds a weighted protein–protein interaction knowledge graph in Neo4j
3. Runs Personalized PageRank seeded on known drug targets (Tclin genes)
4. Fuses network position with direct biological evidence into an interpretable druggability score
5. Generates a grounded plain-English explanation — optionally via GPT-4o-mini

---

## Table of Contents

- [Why Agent4Target](#why-agent4target)
- [Architecture](#architecture)
- [Data Sources](#data-sources)
- [Scoring System](#scoring-system)
- [Quick Start](#quick-start)
- [Building the Knowledge Graph](#building-the-knowledge-graph)
- [Scoring Genes](#scoring-genes)
- [Web GUI](#web-gui)
- [CLI Reference](#cli-reference)
- [Configuration](#configuration)
- [Performance](#performance)
- [Running Tests](#running-tests)
- [Benchmarking](#benchmarking)
- [Project Structure](#project-structure)
- [Documentation](#documentation)
- [Reference](#reference)

---

## Why Agent4Target

Traditional drug target prioritisation requires manually querying five or more databases,
reconciling inconsistent gene IDs, and applying subjective weights to heterogeneous evidence.
Agent4Target automates the entire pipeline and produces a reproducible, traceable score where
**every point is traceable back to a specific database record**.

| Feature | Agent4Target | ML black-box models |
|---|---|---|
| Interpretability | ✅ Every score point traced to source | ❌ Feature importance only |
| Requires training | ✅ No (graph algorithm) | ❌ Yes (labeled data required) |
| Real-time updates | ✅ Re-run PPR on new KG | ❌ Periodic re-training |
| Modality-aware scores | ✅ Small molecule / mAb / PROTAC | Varies |
| Expected AUC-ROC | > 0.80 | 0.97–0.99 (DrugnomeAI) |

---

## Architecture

```
┌──────────────────────────────────────────────────────────────────────┐
│                       EXTERNAL DATA SOURCES                          │
│  Open Targets    STRING DB      DGIdb        PHAROS       DepMap     │
│  (GraphQL API)  (REST API)  (dgipy lib)  (GraphQL API)   (CSV)      │
└────────┬────────────┬────────────┬────────────┬──────────┬───────────┘
         └────────────┴────────────┴────────────┴──────────┘
                                   │  parallel (ThreadPoolExecutor × 8)
                          ┌────────▼────────┐
                          │   KG Builder    │  kg/builder.py
                          └────────┬────────┘
                                   │  APOC MERGE batch writes
                          ┌────────▼────────┐
                          │   NEO4J 5.x     │  ~20K Gene nodes
                          │  APOC + GDS     │  ~500K PPI edges
                          └────────┬────────┘
                                   │  gds.pageRank.stream()
                    ┌──────────────▼──────────────────┐
                    │         LANGGRAPH PIPELINE       │
                    │  COLLECT → NORMALIZE → SCORE → EXPLAIN
                    └──────────────┬──────────────────┘
                                   │
                          ┌────────▼────────┐
                          │  TargetReport   │  Pydantic v2 JSON
                          │  overall_score  │
                          │  modality_scores│
                          │  explanation    │
                          └─────────────────┘
```

### LangGraph Pipeline Nodes

| Node | Input | Output |
|---|---|---|
| **Collect** | gene symbol / Ensembl ID | raw evidence from 5 sources |
| **Normalize** | raw evidence | validated `EvidenceBundle` + resolved IDs |
| **Score** | `EvidenceBundle` + PPR | `overall_score`, `small_molecule_score`, `antibody_score`, `protac_score` |
| **Explain** | scores + evidence | `StructuredExplanation` (grounded, no hallucination) |

---

## Data Sources

| Source | What it provides | Access method |
|---|---|---|
| **Open Targets** | Disease associations (scored 0–1), approved drugs, tractability | GraphQL API |
| **STRING** | Protein–protein interactions, confidence scores (0–1000) | REST API |
| **DGIdb** | Curated drug-gene interactions from 30+ sub-databases | `dgipy` Python library |
| **PHAROS** | TDL classification (Tclin/Tchem/Tbio/Tdark), cellular location | GraphQL API |
| **DepMap** | CRISPR Chronos gene-effect scores across 1,000+ cancer cell lines | CSV download (~1 GB) |

All sources are queried in parallel per gene. Failed sources degrade gracefully — they contribute empty evidence, not a crash.

---

## Scoring System

### Formula

```
final_score = 0.50 × pagerank_score + 0.50 × evidence_score

evidence_score =
    0.40 × ppi_tclin_fraction          (STRING: fraction of neighbors that are Tclin)
  + 0.25 × top_disease_score           (Open Targets: strongest disease association)
  + 0.20 × approved_drug_flag          (Open Targets + DGIdb: 1.0 if approved drug exists)
  + 0.10 × depmap_essentiality         (DepMap: selective CRISPR essentiality)
  + 0.05 × literature_score            (placeholder, always 0.0 — reserved for future use)
```

Weights derived from DrugnomeAI Boruta feature importance rankings (Raies et al., 2022).

### Personalized PageRank

PPR seeds random walks from all ~610 Tclin genes (known drug targets) through the STRING PPI network. A gene that is densely connected to known targets accumulates a high PPR score — capturing 2-hop, 3-hop, and longer-range network proximity simultaneously.

```
PPR(v | S) = (1 - α) × teleport(v) + α × Σ_{u→v} w(u,v)/W(u) × PPR(u | S)
```

- **Seed nodes S** = all PHAROS Tclin genes (~610)
- **α** = 0.85 (configurable via `PAGERANK_ALPHA` in `.env`)
- **Edge weights** = STRING confidence scores (0.0–1.0)
- **Implementation** = Neo4j GDS `gds.pageRank.stream` with `sourceNodes` and `relationshipWeightProperty`

### Modality Profiles

| Modality | Adjustment |
|---|---|
| **Small molecule** | Base weights (no adjustment) |
| **Monoclonal antibody** | +0.20 × 0.5 if membrane/secreted; −0.20 × 0.3 if intracellular |
| **PROTAC** | +0.10 if gene is in ubiquitin-proteasome pathway |

### Score Interpretation

| Range | Tier | Recommendation |
|---|---|---|
| 0.85–1.00 | Tier 1 | Immediate prioritisation — likely Tclin |
| 0.70–0.84 | Tier 2 | High priority for drug discovery |
| 0.50–0.69 | Tier 3 | Moderate evidence — investigate further |
| 0.30–0.49 | Tier 4 | Limited evidence — deprioritise |
| 0.00–0.29 | Tier 5 | Insufficient evidence |

**Calibration check:** `python main.py score EGFR --explain` should return `overall_score > 0.85` on a fully built KG.

---

## Quick Start

### Prerequisites

| Tool | Minimum Version | Purpose |
|---|---|---|
| Python | 3.11 | Runtime |
| Docker Desktop | Latest | Neo4j + Redis containers |
| RAM | 8 GB | Neo4j + DepMap CSV |
| Disk | 10 GB | DepMap CSV (~1 GB) + Neo4j data |

### Installation

```bash
# 1. Clone and set up virtual environment
git clone <repo-url> Agent4target
cd Agent4target

# Windows
python -m venv venv
venv\Scripts\activate

# Mac/Linux
python -m venv .venv
source .venv/bin/activate

# 2. Install dependencies
pip install -r requirements.txt

# 3. Configure (copy example, then edit LLM_API_KEY if you want AI explanations)
cp .env.example .env

# 4. Start databases
docker compose up -d

# 5. Verify connectivity
python main.py health
```

Neo4j takes 60–90 seconds to initialise. Browse to `http://localhost:7474` to confirm.

---

## Building the Knowledge Graph

The KG build is a **one-time setup** (then rerun whenever you want fresh data). Build time depends on the gene list size and API rate limits.

### Step 1 — Download the gene list

```bash
# Downloads ~10,000 human protein-coding genes from MyGene.info
python main.py fetch-genes --output data/genes.csv
```

> **Note:** The MyGene.info API caps results at 10,000 genes per fetch. This covers the
> majority of protein-coding genes. The full proteome (~20,000 genes) can be reached by
> fetching in two offset batches (planned for a future CLI flag).

### Step 2 — Build the KG

```bash
# Fast build — PPI + TDL + drug interactions only (~20 min for 10K genes)
python main.py build-kg --sources string,pharos,dgidb --gene-file data/genes.csv

# Full build — includes DepMap and Open Targets (~4–12 hours for 10K genes)
python main.py build-kg --sources all --gene-file data/genes.csv

# Bootstrap build — 6 genes only, for smoke-testing (no --gene-file needed)
python main.py build-kg --sources all
```

> **DepMap first run:** The `CRISPRGeneEffect.csv` (~1 GB) is downloaded automatically to
> `data/depmap/` on the first `build-kg` run that includes `depmap`. Subsequent runs use
> the cached file.

### Step 3 — Verify

```bash
python main.py kg-stats
```

Expected output after a full gene-list build:

```
┌───────────────────────┬──────────┐
│ Gene nodes            │ ~10,000  │
│ Drug nodes            │ ~5,000   │
│ Disease nodes         │ ~8,000   │
│ PPI edges             │ ~250,000 │
│ Drug-Gene edges       │ ~25,000  │
│ Disease-Gene edges    │ ~100,000 │
│ Tclin genes           │ ~600     │
└───────────────────────┴──────────┘
```

> The `~20,000 gene` figures in some documentation reflect a hypothetical full human
> proteome build. With the current 10,000-gene MyGene.info limit, expect roughly half
> those counts. All scoring and benchmarking functions work correctly at any scale.

---

## Scoring Genes

### Single gene

```bash
# Basic score
python main.py score EGFR

# With drug modality
python main.py score EGFR --modality monoclonal_antibody

# With AI explanation (requires LLM_API_KEY in .env)
python main.py score EGFR --modality small_molecule --explain

# Using Ensembl ID
python main.py score ENSG00000146648 --explain
```

### Batch scoring

```bash
# Create a gene list (one gene per line)
echo "EGFR
BRAF
KRAS
TP53
MYC
PIK3CA" > targets.txt

# Score all, save results
python main.py score --batch targets.txt --output results.json

# With modality and parallel workers
python main.py score --batch targets.txt --output results.json \
    --modality small_molecule --workers 8
```

### Explanation only

```bash
python main.py explain EGFR
```

---

## Web GUI

Agent4Target includes a Streamlit-based browser GUI.

```bash
# Install GUI dependencies (one-time)
pip install streamlit plotly

# Launch
streamlit run gui/app.py
# Opens http://localhost:8501
```

### GUI Pages

| Page | What it does |
|---|---|
| **Score Gene** | Interactive single-gene scoring with gauge chart, radar chart, and evidence tabs |
| **Batch Score** | Paste or upload a gene list; displays ranked table + score histogram + CSV download |
| **KG Statistics** | Live Neo4j node/edge counts and TDL distribution bar chart |
| **Health Check** | Neo4j and Redis connectivity status |
| **About** | Scoring formula, score tiers, evidence weights, data source table, CLI reference |

---

## CLI Reference

```bash
# Infrastructure
python main.py health                            # check Neo4j + Redis connectivity
python main.py kg-stats                          # node and edge counts in Neo4j

# Gene list
python main.py fetch-genes --output data/genes.csv

# Build KG
python main.py build-kg --sources all            # all sources, bootstrap 6-gene set
python main.py build-kg --sources all \
    --gene-file data/genes.csv                   # all sources, full gene list
python main.py build-kg \
    --sources string,pharos,dgidb \
    --gene-file data/genes.csv                   # fast build (no DepMap/OT)

# Score
python main.py score EGFR --explain
python main.py score EGFR --modality monoclonal_antibody
python main.py score --batch genes.txt --output results.json --workers 8

# Explain
python main.py explain BRAF

# Benchmark
python main.py benchmark
```

---

## Configuration

All settings are in `.env` (copy from `.env.example`):

```bash
# ── Neo4j ─────────────────────────────────────────────────────────
NEO4J_URI=bolt://localhost:7689        # must match docker-compose.yml
NEO4J_USER=neo4j
NEO4J_PASSWORD=agent4target

# ── Redis ─────────────────────────────────────────────────────────
REDIS_URL=redis://localhost:6380

# ── LLM (explanation agent — optional) ────────────────────────────
LLM_PROVIDER=openai                    # or: azure
LLM_API_KEY=sk-...                     # OpenAI API key
LLM_MODEL=gpt-4o-mini

# ── Azure OpenAI (only if LLM_PROVIDER=azure) ─────────────────────
AZURE_OPENAI_ENDPOINT=https://your-resource.openai.azure.com/
AZURE_OPENAI_API_VERSION=2024-02-01
AZURE_OPENAI_DEPLOYMENT=gpt-4o-mini

# ── Scoring ────────────────────────────────────────────────────────
PAGERANK_ALPHA=0.85                    # PPR damping factor
PAGERANK_ITERATIONS=20
PAGERANK_SEED_TDL=Tclin

# ── DepMap ─────────────────────────────────────────────────────────
DEPMAP_DATA_DIR=./data/depmap

# ── API rate limits ────────────────────────────────────────────────
STRING_MIN_SCORE=400                   # minimum STRING combined score (0–1000)
STRING_LIMIT=50                        # max PPI neighbors per gene
STRING_RATE_LIMIT=10                   # requests/second
OPENTARGETS_RATE_LIMIT=20
```

---

## Performance

| Operation | Typical Time |
|---|---|
| Single gene score (KG warm, Redis cached) | ~0.5s |
| Single gene score (fresh, no cache) | ~15–30s |
| `build-kg --sources string,pharos,dgidb` (1,000 genes) | ~20 min |
| `build-kg --sources all` (10,000 genes) | ~4–12 hours |
| DepMap CSV first download | ~10 min |
| PPR batch (10,000 genes at once) | ~30s |

### Caching

- **Redis** caches API responses per gene per source with a 24-hour TTL (7 days for DepMap).
  If Redis is down, the system continues without cache — slower but not broken.
- **DepMap CSV** is downloaded once to `data/depmap/CRISPRGeneEffect.csv` and reused on all subsequent builds.

---

## Running Tests

All tests use mocked data — no live database or API keys required.

```bash
# All tests
pytest tests/ -v

# Specific files
pytest tests/test_scorer.py -v
pytest tests/test_pipeline.py -v

# With coverage
pytest tests/ --cov=. --cov-report=term-missing
```

### Key test cases

| Test | What it validates |
|---|---|
| `test_egfr_scores_above_median` | EGFR (Tclin) outscores a Tdark gene |
| `test_tdark_scores_near_zero` | Unknown genes with no evidence score ≈ 0 |
| `test_scoring_determinism` | Identical inputs → identical scores (no randomness) |
| `test_pipeline_end_to_end` | Full 4-node pipeline with mocked Neo4j driver |

---

## Benchmarking

Agent4Target benchmarks against PHAROS Tclin labels (the same ground truth used by DrugnomeAI).

```bash
# 1. Score a large gene set
python main.py score --batch data/genes.csv --output results.json --workers 8

# 2. Run AUC-ROC + Precision@K evaluation
python main.py benchmark

# 3. Optional: compare correlation with DrugnomeAI scores
#    Download supplementary data from: https://doi.org/10.1038/s42003-022-04245-4
#    Save as: data/drugnomeai_scores.csv
python -c "from benchmark.compare_drugnomeai import compare; compare()"
```

Expected performance vs DrugnomeAI:

| Metric | DrugnomeAI | Agent4Target |
|---|---|---|
| AUC-ROC | 0.97–0.99 | > 0.80 |
| Interpretability | Low (ML) | High (every point traced) |
| Training required | Yes | No |

---

## Project Structure

```
Agent4target/
├── main.py                      CLI (Click)
├── docker-compose.yml           Neo4j 5.x + Redis 7
├── requirements.txt
├── .env.example
│
├── config/
│   └── settings.py              Pydantic BaseSettings (reads .env)
│
├── schema/                      Pydantic v2 data contracts
│   ├── evidence.py              PPINeighbor, EvidenceBundle, DiseaseAssociation, ...
│   └── report.py                TargetReport, StructuredExplanation
│
├── kg/                          Knowledge graph construction
│   ├── schema.py                Neo4j constraints + indexes
│   ├── builder.py               Parallel ingestion (ThreadPoolExecutor)
│   └── loader.py                APOC MERGE bulk writer
│
├── sources/                     Evidence collectors
│   ├── base.py                  Abstract BaseCollector (retry, session)
│   ├── open_targets.py          GraphQL: disease associations + known drugs
│   ├── string_db.py             REST: PPI edges + confidence scores
│   ├── dgidb.py                 dgipy: curated drug-gene interactions
│   ├── pharos.py                GraphQL: TDL + cellular location
│   └── depmap.py                CSV: CRISPR Chronos essentiality
│
├── scoring/                     Deterministic scoring engine
│   ├── pagerank.py              PPR via Neo4j GDS
│   ├── weights.py               Evidence weights + modality profiles
│   └── aggregator.py            PPR × 0.5 + evidence × 0.5
│
├── agents/                      LangGraph nodes
│   ├── state.py                 AgentState TypedDict
│   ├── collector.py             Node 1: fetch evidence from 5 sources
│   ├── normalizer.py            Node 2: ID resolution + Pydantic validation
│   ├── scorer.py                Node 3: PPR + evidence → scores
│   └── explainer.py             Node 4: grounded explanation (LLM or rule-based)
│
├── pipeline/
│   ├── graph.py                 LangGraph StateGraph wiring
│   ├── orchestrator.py          Single + batch runner
│   ├── cache.py                 Redis TTL cache
│   └── health.py                Neo4j + Redis connectivity checks
│
├── gui/
│   └── app.py                   Streamlit web interface (5 pages)
│
├── benchmark/
│   ├── evaluate.py              AUC-ROC, Precision@K vs Tclin labels
│   └── compare_drugnomeai.py    Spearman correlation with DrugnomeAI scores
│
├── tests/
│   ├── conftest.py              EGFR fixture, mock Neo4j driver
│   ├── test_sources.py          Collector unit tests
│   ├── test_normalizer.py       ID mapping + deduplication tests
│   ├── test_scorer.py           Scoring determinism + boundary tests
│   └── test_pipeline.py         End-to-end pipeline integration tests
│
├── data/
│   └── depmap/
│       └── CRISPRGeneEffect.csv ← downloaded automatically on first build
│
├── docs/
│   ├── SETUP.md                 Full installation guide
│   ├── ARCHITECTURE.md          Technical architecture deep-dive
│   ├── SCORING_EXPLAINED.md     Scoring system, maths, worked example
│   ├── DATA_SOURCES.md          Each database explained in detail
│   ├── CODE_REFERENCE.md        Module and class API reference
│   ├── GUI_GUIDE.md             Web GUI user guide
│   └── BEGINNERS_GUIDE.md       Plain-English A-to-Z explanation
│
└── notebooks/
    ├── 01_kg_overview.ipynb
    ├── 02_target_scoring.ipynb
    └── 03_benchmarking.ipynb
```

---

## Documentation

| Document | Contents |
|---|---|
| [`docs/SETUP.md`](docs/SETUP.md) | Step-by-step installation, Docker setup, troubleshooting |
| [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md) | System design, data model, concurrency, extension points |
| [`docs/SCORING_EXPLAINED.md`](docs/SCORING_EXPLAINED.md) | Scoring formula, PPR maths, modality profiles, worked EGFR example |
| [`docs/DATA_SOURCES.md`](docs/DATA_SOURCES.md) | Each database: what it is, why we use it, what we query |
| [`docs/GUI_GUIDE.md`](docs/GUI_GUIDE.md) | Streamlit web interface user guide |
| [`docs/CODE_REFERENCE.md`](docs/CODE_REFERENCE.md) | Module-level API documentation |
| [`docs/BEGINNERS_GUIDE.md`](docs/BEGINNERS_GUIDE.md) | Plain-English guide for non-technical users |

---

## Design Principles

| Principle | Implementation |
|---|---|
| **Determinism** | No randomness — same inputs → identical scores every time |
| **Idempotency** | `MERGE` in Neo4j — re-running `build-kg` never duplicates nodes |
| **Graceful degradation** | Missing source → empty evidence, not a crash |
| **Grounded explanations** | LLM system prompt forbids speculation; can only describe the evidence bundle |
| **Single config source** | All constants from `config/settings.py` → `.env`; zero hardcoding |
| **Explicit contracts** | Pydantic v2 validates every data boundary; no silent type coercions |

---

## Reference

**DrugnomeAI:** Raies, A. et al. (2022). *Prioritization of potential drug targets through
network-based analysis of the human druggable genome.* Communications Biology, 5, 1356.
DOI: [10.1038/s42003-022-04245-4](https://doi.org/10.1038/s42003-022-04245-4)

The original paper and supplementary data are included as `s42003-022-04245-4.pdf` for reference.

---

## Stack

| Component | Technology |
|---|---|
| Language | Python 3.11 |
| Graph database | Neo4j 5.x + APOC + Graph Data Science |
| Cache | Redis 7 |
| Pipeline orchestration | LangGraph |
| Data validation | Pydantic v2 |
| CLI | Click |
| Web GUI | Streamlit + Plotly |
| Containers | Docker Compose |
| Testing | pytest |
