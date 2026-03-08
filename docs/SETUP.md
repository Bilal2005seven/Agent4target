# Agent4Target — Setup & Quick Start Guide

## Prerequisites

| Tool | Minimum Version | How to Check | Download |
|---|---|---|---|
| Python | 3.11 | `python --version` | python.org |
| Docker Desktop | Latest | `docker --version` | docker.com |
| 8 GB RAM | — | System settings | — |
| 10 GB disk | — | For DepMap CSV + Neo4j data | — |

---

## Installation

### 1. Create and activate a virtual environment

```bash
cd Agent4target

# Create
python -m venv .venv

# Activate — Windows
.venv\Scripts\activate

# Activate — Mac/Linux
source .venv/bin/activate
```

You should see `(.venv)` in your terminal prompt after activation.

### 2. Install Python dependencies

```bash
pip install -r requirements.txt
```

This installs ~30 packages including LangGraph, Neo4j driver, Pydantic, Click, etc.
Takes 2–5 minutes.

### 3. Configure environment

```bash
cp .env.example .env
```

Open `.env` in a text editor. The minimum required change:

```bash
# Only required if you want LLM-generated explanations:
LLM_API_KEY=sk-your-openai-api-key-here

# Everything else has working defaults for local development
```

All available settings with explanations:

```bash
# ── Neo4j ──────────────────────────────────────────────────────────
NEO4J_URI=bolt://localhost:7687    # address of the Neo4j database
NEO4J_USER=neo4j                   # default admin username
NEO4J_PASSWORD=agent4target        # must match docker-compose.yml

# ── Redis ──────────────────────────────────────────────────────────
REDIS_URL=redis://localhost:6379   # address of the Redis cache

# ── LLM ────────────────────────────────────────────────────────────
LLM_PROVIDER=openai                # "openai" or "azure"
LLM_API_KEY=sk-...                 # OpenAI API key
LLM_MODEL=gpt-4o-mini              # cheapest model; explanation is low-risk

# If using Azure OpenAI instead:
# LLM_PROVIDER=azure
# AZURE_OPENAI_ENDPOINT=https://your-resource.openai.azure.com/
# AZURE_OPENAI_API_VERSION=2024-02-01
# AZURE_OPENAI_DEPLOYMENT=gpt-4o-mini

# ── Scoring ────────────────────────────────────────────────────────
PAGERANK_ALPHA=0.85                # damping factor (do not change unless you know why)
PAGERANK_ITERATIONS=20             # more iterations = more accurate but slower
PAGERANK_SEED_TDL=Tclin            # which PHAROS TDL to use as PPR seeds

# ── DepMap ─────────────────────────────────────────────────────────
DEPMAP_DATA_DIR=./data/depmap      # local cache directory for DepMap CSV
```

---

## Starting the Databases

### 4. Start Neo4j and Redis with Docker

```bash
docker compose up -d
```

This starts two containers:
- `a4t_neo4j` — Neo4j 5.x with APOC + GDS plugins (ports 7474 and 7687)
- `a4t_redis` — Redis 7 (port 6379)

### 5. Verify they are running

```bash
# Check container status
docker compose ps

# Neo4j browser (open in your browser)
# URL: http://localhost:7474
# Username: neo4j
# Password: agent4target

# Redis ping test
docker exec a4t_redis redis-cli ping
# Expected output: PONG
```

Neo4j takes about 60–90 seconds to fully start. The browser will show a login page when ready.

### Troubleshooting: Neo4j won't start

If Neo4j fails to start, check logs:
```bash
docker logs a4t_neo4j
```

Common issues:
- **Port 7474 already in use:** Another process is using Neo4j's port. Stop it or change
  the port in `docker-compose.yml`.
- **Not enough memory:** Neo4j needs ~2 GB RAM. Edit `docker-compose.yml` to reduce
  `NEO4J_server_memory_heap_max__size` and `NEO4J_server_memory_pagecache__size`.

---

## Building the Knowledge Graph (One-Time Setup)

### 6. Build the KG

```bash
# Fast first build (recommended for testing — skips DepMap download)
python main.py build-kg --sources string,pharos,dgidb

# Full build including DepMap (~30 min first time due to ~1 GB CSV download)
python main.py build-kg --sources all

# Build from your own gene list (CSV with columns: ensembl_id,symbol)
python main.py build-kg --sources all --gene-file my_genes.csv
```

The build process:
1. Creates Neo4j constraints and indexes
2. For each gene in the list, fires all selected collectors in parallel
3. Bulk-merges all nodes and edges into Neo4j using APOC

### 7. Verify the KG was built

```bash
python main.py kg-stats
```

Expected output after `--sources string,pharos,dgidb`:
```
┌─────────────────────────────────────────┐
│     Knowledge Graph Statistics          │
├──────────────────────┬──────────────────┤
│ Gene nodes           │ ~20,000          │
│ Drug nodes           │ ~10,000          │
│ Disease nodes        │ ~15,000          │
│ PPI edges            │ ~500,000         │
│ Drug-Gene edges      │ ~50,000          │
│ Disease-Gene edges   │ ~200,000         │
│ Tclin genes          │ ~600             │
└──────────────────────┴──────────────────┘
```

---

## Scoring Genes

### Single gene

```bash
# Basic score
python main.py score EGFR

# With modality
python main.py score EGFR --modality monoclonal_antibody

# With explanation (requires LLM_API_KEY or uses fallback)
python main.py score EGFR --modality small_molecule --explain

# Using Ensembl ID instead of gene symbol
python main.py score ENSG00000146648 --explain
```

### Batch scoring

```bash
# Create a gene list file
cat > my_targets.txt << EOF
EGFR
BRAF
KRAS
TP53
MYC
PIK3CA
PTEN
ALK
RET
ERBB2
EOF

# Score all genes, save results
python main.py score --batch my_targets.txt --output results.json

# With modality and parallel workers
python main.py score --batch my_targets.txt --output results.json \
    --modality small_molecule --workers 8
```

### Just the explanation

```bash
python main.py explain EGFR
```

---

## Running Tests

```bash
# All tests (no live network or database needed)
pytest tests/ -v

# Specific test file
pytest tests/test_scorer.py -v

# With coverage report
pytest tests/ --cov=. --cov-report=term-missing
```

All tests use mocked data and should pass without Docker or API keys.

---

## Benchmarking

```bash
# 1. First score a large set of genes
python main.py score --batch all_human_genes.txt --output results.json

# 2. Run evaluation
python main.py benchmark

# 3. Compare to DrugnomeAI (requires downloading their supplementary CSV)
# Download from: https://www.nature.com/articles/s42003-022-04245-4
# Save as: data/drugnomeai_scores.csv
python -c "from benchmark.compare_drugnomeai import compare; compare()"
```

---

## Stopping and Restarting

```bash
# Stop containers (data is preserved in Docker volumes)
docker compose down

# Stop and DELETE all data (fresh start)
docker compose down -v

# Restart
docker compose up -d
```

---

## Upgrading the KG Data

Run `build-kg` again at any time to update the KG with fresh data from all sources.
The `MERGE` pattern means existing nodes are updated rather than duplicated.

```bash
# Refresh all sources
python main.py build-kg --sources all

# Refresh just STRING (if new protein interactions were published)
python main.py build-kg --sources string
```

---

## Directory Structure After Setup

```
Agent4target/
├── .env                      ← your config (gitignored)
├── data/
│   └── depmap/
│       └── CRISPRGeneEffect.csv  ← downloaded automatically
└── results.json              ← created by batch scoring
```

---

## Quick Reference Card

```bash
# Infrastructure
docker compose up -d           # start databases
docker compose down            # stop databases
python main.py kg-stats        # check KG contents

# Build KG
python main.py build-kg --sources string,pharos,dgidb

# Score
python main.py score EGFR --explain
python main.py score --batch genes.txt --output results.json

# Test
pytest tests/ -v

# Benchmark
python main.py benchmark
```
