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

## Running the Web GUI

Agent4Target includes a browser-based graphical interface built with Streamlit. The GUI
provides the same scoring and knowledge graph functionality as the CLI, but in an
interactive, point-and-click format — no terminal commands required after launch.

### Prerequisites for the GUI

The same infrastructure requirements apply as for the CLI:
- Docker Desktop running
- `docker compose up -d` executed (Neo4j + Redis containers running)
- KG built: `python main.py build-kg --sources string,pharos,dgidb`

### Install GUI dependencies (one-time)

```bash
pip install streamlit plotly
```

These are not included in the base `requirements.txt` to keep the core system lightweight.
You only need to install them if you intend to use the GUI.

### Launch the GUI

```bash
streamlit run gui/app.py
```

Streamlit will print a local URL. Open it in your browser:

```
  You can now view your Streamlit app in your browser.

  Local URL: http://localhost:8501
  Network URL: http://192.168.x.x:8501
```

The GUI will remain running until you press `Ctrl+C` in the terminal. The Neo4j and Redis
containers must stay running in the background while the GUI is in use.

### The Five Pages

The GUI is organized into five pages, selectable from the left sidebar.

#### Page 1: Score Gene

The main interactive page for scoring a single gene.

- **Gene input field:** Type any human gene symbol (e.g., `EGFR`, `BRAF`, `TP53`) or
  Ensembl ID (e.g., `ENSG00000146648`).
- **Drug modality dropdown:** Select `small_molecule`, `monoclonal_antibody`, or `protac`
  to display the modality-specific score on the gauge chart.
- **AI explanation checkbox:** When checked, the LLM-generated explanation is shown below
  the charts. Requires `LLM_API_KEY` to be set in `.env`; otherwise, the rule-based
  fallback explanation is shown.
- **Score Gene button:** Runs the full 4-node LangGraph pipeline and displays results.

**What you see after scoring:**
- A **gauge chart** showing the selected modality score from 0 to 1 (green = high, red = low)
- A **radar/spider chart** showing all five score dimensions simultaneously (Overall, Small
  Molecule, Antibody, PROTAC, PageRank)
- Five **metric tiles** showing numerical values for all scores
- A coloured **PHAROS TDL badge** (green = Tclin, blue = Tchem, orange = Tbio, grey = Tdark)
- **Evidence tabs** containing detailed data from each source (see below)
- A **Download JSON** button to save the full `TargetReport` as a JSON file

**Evidence tabs in detail:**
- `PPI Network` — table of all PPI neighbors sorted by confidence; Tclin neighbors are
  highlighted in green; shows total neighbor count and Tclin fraction
- `Disease Associations` — table of Open Targets disease associations with a horizontal bar
  chart for the top 10 diseases
- `Drug Interactions` — table of all drug interactions; approved drugs highlighted green;
  shows total and approved counts
- `DepMap` — gene effect mean, number of dependent cell lines, and selectivity flag
- `Supporting Paths` — the top PPI edges that most support the score (from `supporting_paths`
  in the `TargetReport`)

#### Page 2: Batch Score

For scoring a list of genes simultaneously.

- **Input method radio:** Choose between pasting a gene list directly into a text area or
  uploading a `.txt` file (one gene per line).
- **Gene list text area / file uploader:** Enter or upload the list. Genes can be symbols
  or Ensembl IDs. One gene per line.
- **Drug modality dropdown:** Controls which modality score is used for the colored column
  in the results table.
- **Parallel workers slider:** Controls how many genes are scored simultaneously (1–8).
  More workers = faster batch, but higher memory and CPU usage. Default is 4.
- **Run Batch Scoring button:** Starts the batch. A spinner shows while running.

**Results display:**
- Summary metrics: total genes, mean score, genes with score ≥ 0.8, genes with approved drugs
- A **color-coded table** of all results ranked by overall score
- A **histogram** of the overall score distribution
- Two download buttons: **Download CSV** for spreadsheet use, **Download JSON** for full
  `TargetReport` data

**Gene list format:**
```
EGFR
BRAF
KRAS
TP53
MYC
```
One gene per line. No header. Blank lines are ignored. Both gene symbols and Ensembl IDs
are accepted.

**Note on batch size:** Batches larger than 50 genes will trigger a warning because each
gene requires a PPR computation and potentially API calls. For large batches (hundreds of
genes), pre-building the KG (`build-kg --sources all`) dramatically speeds up scoring.

#### Page 3: KG Statistics

Displays the current state of the Neo4j knowledge graph.

- **Refresh Statistics button:** Forces a re-query of Neo4j. Statistics are cached for 5
  minutes to avoid unnecessary database load.

**What is shown:**
- Four metric tiles: Gene Nodes, Drug Nodes, Disease Nodes, PPI Edges
- A **TDL bar chart** showing the count of Tclin, Tchem, Tbio, and Tdark genes in the KG,
  with the same color coding as the TDL badges on the Score Gene page
- A **full statistics table** with all metrics including Drug-Gene edges, Disease-Gene edges,
  and per-TDL gene counts

**How to interpret:**
- If Gene Nodes is 0, the KG has not been built yet — run `python main.py build-kg`
- If Tclin genes is 0, PHAROS data was not loaded — run `build-kg --sources pharos,...`
- If PPI Edges is 0, STRING data was not loaded — run `build-kg --sources string,...`

#### Page 4: Health Check

Tests connectivity to all required services.

- **Check Health button:** Runs connectivity tests and displays a green checkmark or red X
  for each service.

**What is tested:**
- Neo4j connection (Bolt protocol on port 7687)
- Redis connection (port 6379)
- (Additional checks if added in `pipeline/health.py`)

**If a service shows red — fix commands:**

```bash
# Both Neo4j and Redis are started by Docker Compose
docker compose up -d

# Wait ~60 seconds for Neo4j to fully initialize, then check again

# If still failing, inspect logs
docker compose logs neo4j
docker compose logs redis

# If Docker containers are running but Neo4j isn't ready
# Check that the Neo4j browser shows a login page at:
# http://localhost:7474
```

**Common causes:**
- Docker Desktop is not running → start Docker Desktop first
- Port conflict → another process is using port 7474 or 7687 (check with `netstat -an`)
- Insufficient memory → Neo4j needs ~2 GB RAM; close other applications

#### Page 5: About

A reference page with no interactive elements. Contains:
- Project description
- Scoring formula display (LaTeX rendered by Streamlit)
- Score interpretation tier table
- Evidence weights table with rationale
- Data sources table (database names, URLs, data types)
- DrugnomeAI reference citation
- Quick CLI reference card

### CLI vs GUI Comparison

| Task | CLI Command | GUI Location |
|---|---|---|
| Score one gene | `python main.py score EGFR --explain` | Score Gene page |
| Score with specific modality | `python main.py score EGFR --modality monoclonal_antibody` | Score Gene page → modality dropdown |
| Batch score from file | `python main.py score --batch genes.txt --output results.json` | Batch Score page → upload file |
| View KG statistics | `python main.py kg-stats` | KG Statistics page |
| Check service health | `python main.py health` | Health Check page |
| Build the KG | `python main.py build-kg --sources all` | CLI only (no GUI equivalent) |
| Run benchmarks | `python main.py benchmark` | CLI only |
| Download full JSON report | Redirected to file via `--output` | Score Gene → Download JSON button |
| Download batch CSV | Redirected to file via `--output` | Batch Score → Download CSV button |

**When to use the GUI:**
- Exploring individual genes interactively
- Presenting results to colleagues without a technical background
- Visualizing PPI neighborhoods and disease associations
- Quick sanity checks while developing

**When to use the CLI:**
- Building the KG (required — no GUI option)
- Running large batch jobs (hundreds of genes)
- Automated pipelines and scripting
- Running benchmarks
- Environments without a browser (servers, Docker containers)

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

# GUI
pip install streamlit plotly
streamlit run gui/app.py        # opens http://localhost:8501

# Test
pytest tests/ -v

# Benchmark
python main.py benchmark
```
