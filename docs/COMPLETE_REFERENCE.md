# Agent4Target — Complete Reference Documentation

> This is the single-file master reference combining all 12 documentation files.
> Nothing has been removed or edited. Use Ctrl+F / search to navigate.

---

## Table of Contents

1. [Part I — Project Proposal](#part-i--project-proposal)
2. [Part II — System Overview](#part-ii--system-overview)
3. [Part III — Complete Beginner's Guide (A to Z)](#part-iii--complete-beginners-guide-a-to-z)
4. [Part IV — Theory and Concepts](#part-iv--theory-and-concepts)
5. [Part V — Technical Architecture](#part-v--technical-architecture)
6. [Part VI — Data Sources](#part-vi--data-sources)
7. [Part VII — Scoring System Explained](#part-vii--scoring-system-explained)
8. [Part VIII — Code Reference](#part-viii--code-reference)
9. [Part IX — Implementation Plan](#part-ix--implementation-plan)
10. [Part X — Phase 01 Diagram Explained](#part-x--phase-01-diagram-explained)
11. [Part XI — Setup and Operations Guide](#part-xi--setup-and-operations-guide)
12. [Part XII — Web GUI Guide](#part-xii--web-gui-guide)

---


====================================================================================================

# Part I — Project Proposal
> *Source file: *

---

# Agent4Target — Project Proposal

---

## Executive Summary

Agent4Target is an **automated drug target identification system** that helps drug discovery
scientists decide which human genes are worth pursuing as drug targets. It integrates five
leading scientific databases, uses a graph-based AI pipeline, and produces fully interpretable
druggability scores for any human gene — in minutes, not months.

---

## Problem Statement

### Drug discovery failure rate is catastrophic

- 90% of drugs that enter clinical trials fail, at a cost of $1–2 billion per drug
- The most frequent reason for failure: **wrong target selection** — the protein the drug
  was designed to attack turned out not to be important enough in the disease, or was
  not safely blockable without harming healthy tissue
- Target selection happens years before clinical trials, making it the highest-leverage
  decision in the entire drug development process

### The druggable genome is poorly mapped

- The human genome contains ~20,000 protein-coding genes
- Only ~610 genes (Tclin) have an approved drug
- ~5,200 genes are "Tdark" — virtually unstudied
- Deciding where to invest R&D dollars across 20,000 possibilities is a genuine bottleneck

### Existing solutions are insufficient

| Approach | Limitation |
|---|---|
| Literature review | Extremely time-consuming; biased toward already-studied genes |
| Expert intuition | Not scalable; hard to validate |
| DrugnomeAI (ML model) | High accuracy but: black box, requires 324-feature pipeline, periodic retraining |
| Simple database queries | No integration across sources; no network analysis |

---

## Solution

Agent4Target provides:

1. **Comprehensive evidence aggregation** — Automatically queries Open Targets, STRING,
   DGIdb, PHAROS, and DepMap for every gene in one pass

2. **Personalized PageRank scoring** — Mathematically rigorous graph algorithm that captures
   the full power of the protein interaction network (the strongest predictor identified by
   DrugnomeAI) without requiring ML training

3. **Modality-aware scoring** — Separate druggability scores for small molecules, monoclonal
   antibodies, and PROTACs — the three main drug modalities

4. **Grounded AI explanation** — Plain-English explanation of every score, grounded
   exclusively in database evidence (no hallucination)

5. **Production-ready infrastructure** — Neo4j knowledge graph, Redis cache, LangGraph
   pipeline, Pydantic schemas, Docker Compose deployment

---

## Technical Approach

### Knowledge Graph

All evidence is stored in a Neo4j graph database. This enables:
- Efficient multi-hop queries (find all genes within 2 hops of a Tclin target)
- Personalized PageRank computation via Neo4j GDS
- Persistent storage for incremental updates

### Personalized PageRank

The core scoring algorithm seeds PageRank on ~610 known drug targets (PHAROS Tclin genes)
and lets it propagate through the entire human PPI network (~1 million edges from STRING).
Genes that are densely connected to known drug targets receive high scores.

This approach is:
- **Mathematically equivalent** to what DrugnomeAI's ML learned (PPI proximity is the
  #1 feature by Boruta importance)
- **No training required** — computed directly from the graph
- **Interpretable** — you can trace every score point to specific network paths
- **Always up-to-date** — re-run PPR after any database update

### LangGraph Pipeline

The 4-node pipeline (Collect → Normalize → Score → Explain) is built with LangGraph,
a production-grade AI orchestration framework. This ensures:
- Reproducible, version-controlled pipeline
- Easy testing of individual nodes
- Future extensibility (conditional routing, parallel branches)

---

## Success Criteria

| Criterion | Target | Measurement |
|---|---|---|
| AUC-ROC vs Tclin labels | > 0.80 | `python main.py benchmark` |
| EGFR overall_score | > 0.80 | Smoke test |
| Determinism | 100% | `diff run1.json run2.json` |
| Test pass rate | 100% | `pytest tests/ -v` |
| Build time (bootstrap) | < 30 min | `time python main.py build-kg --sources string,pharos,dgidb` |
| Single gene score time | < 30s (live APIs) | `time python main.py score EGFR` |

---

## Reference Research

This project is directly informed by and benchmarks against:

**DrugnomeAI (2022)**
> "DrugnomeAI is an ensemble machine-learning framework for predicting druggability of
> candidate drug targets"
> Raies et al., *Communications Biology* (Nature), DOI: 10.1038/s42003-022-04245-4

Key findings from DrugnomeAI that informed Agent4Target design:
- PPI network connectivity is the single most important feature (Boruta ranking #1)
- Gradient Boosting achieves AUC 0.97–0.99 on Tclin vs non-Tclin classification
- Disease-specific models (oncology vs non-oncology) outperform generic models
- First ML druggability model for PROTACs

Agent4Target translates these insights into a fully interpretable, training-free system.

---

## Scope

### In Scope

- All human protein-coding genes (~20,000)
- Five evidence sources: Open Targets, STRING, DGIdb, PHAROS, DepMap
- Three drug modalities: small molecule, monoclonal antibody, PROTAC
- Personalized PageRank scoring
- LLM-generated grounded explanations (with rule-based fallback)
- Batch processing of gene lists
- Benchmarking vs PHAROS Tclin labels
- Comparison with DrugnomeAI published scores

### Out of Scope (Current Version)

- Non-human organisms
- Combination target pairs (synergy analysis)
- Real-time database updates (currently manual rebuild)
- Clinical trial outcome prediction
- ADMET (absorption, distribution, metabolism, excretion) profiling
- Structural druggability (AlphaFold pocket analysis) — planned for future

---

## Technology Stack

| Component | Technology | Rationale |
|---|---|---|
| Language | Python 3.11+ | Scientific ecosystem, type hints, async |
| Graph database | Neo4j 5.x + APOC + GDS | Industry standard for biological graphs; GDS has PPR built-in |
| Cache | Redis 7 | In-memory speed for API response caching |
| Schema validation | Pydantic v2 | Fast, strict, generates JSON schema automatically |
| Pipeline | LangGraph 0.2+ | Production AI agent orchestration; spec requirement |
| LLM | GPT-4o-mini | Cost-effective for low-risk explanation task |
| Containers | Docker Compose | Reproducible infrastructure |

---

## Team & Timeline

**Implementation:** Complete (all 46 files, 39 Python modules)

**Phases completed:**
1. Infrastructure (Docker, requirements)
2. Pydantic schemas
3. Knowledge graph setup
4. Five evidence collectors
5. Scoring engine (PPR + weights + aggregator)
6. LangGraph pipeline (4 nodes + orchestrator + cache)
7. CLI (6 commands)
8. Benchmarking module
9. Test suite (4 files, EGFR positive control)
10. Documentation (7 docs files)



====================================================================================================

# Part II — System Overview
> *Source file: *

---

# Agent4Target — System Overview

> One-page visual guide to the entire system. Print this. Stick it on your wall.

---

## What It Does (One Sentence)

Given a gene name, Agent4Target queries five scientific databases, builds a druggability
score using Personalized PageRank + evidence weights, and produces a JSON report with
plain-English explanation — reproducibly and interpretably.

---

## System Map

```
┌──────────────────────────────────────────────────────────────────────┐
│                         AGENT4TARGET                                 │
├──────────────────────────────────────────────────────────────────────┤
│                                                                      │
│  COMMAND LINE INTERFACE  (main.py)                                   │
│  ─────────────────────────────────────────────────────────────────  │
│  build-kg │ score GENE │ score --batch │ explain │ kg-stats │ bench  │
│                                                                      │
├──────────────────────────────────────────────────────────────────────┤
│                                                                      │
│  LANGGRAPH PIPELINE  (pipeline/)                                     │
│  ─────────────────────────────────────────────────────────────────  │
│                                                                      │
│  ┌──────────┐   ┌──────────┐   ┌──────────┐   ┌──────────┐         │
│  │ COLLECT  │──►│NORMALIZE │──►│  SCORE   │──►│ EXPLAIN  │         │
│  │  Node 1  │   │  Node 2  │   │  Node 3  │   │  Node 4  │         │
│  └──────────┘   └──────────┘   └──────────┘   └──────────┘         │
│   Fetch from     Clean IDs,     PPR + weights   Grounded LLM        │
│   5 sources      dedup, bundle  3 modalities    or rule fallback     │
│                                                                      │
├──────────────────────────────────────────────────────────────────────┤
│                                                                      │
│  SCORING ENGINE  (scoring/)        DATA SCHEMAS  (schema/)           │
│  ───────────────────────────────   ───────────────────────────────  │
│  pagerank.py  → Neo4j GDS PPR      evidence.py → EvidenceBundle      │
│  weights.py   → DrugnomeAI-derived report.py   → TargetReport        │
│  aggregator.py→ 50%+50% fusion     (Pydantic v2 validation)          │
│                                                                      │
├──────────────────────────────────────────────────────────────────────┤
│                                                                      │
│  EVIDENCE SOURCES  (sources/)                                        │
│  ─────────────────────────────────────────────────────────────────  │
│  open_targets.py  │ Disease links (GraphQL)                          │
│  string_db.py     │ PPI network (REST, min_score=400)                │
│  dgidb.py         │ Drug interactions (dgipy)                        │
│  pharos.py        │ TDL classification (GraphQL)                     │
│  depmap.py        │ CRISPR essentiality (CSV)                        │
│                                                                      │
├──────────────────────────────────────────────────────────────────────┤
│                                                                      │
│  KNOWLEDGE GRAPH  (kg/)         DATABASES                            │
│  ─────────────────────────────  ─────────────────────────────────   │
│  schema.py  → constraints       NEO4J 5.x  (bolt://localhost:7687)   │
│  loader.py  → APOC MERGE        + APOC + GDS plugins                 │
│  builder.py → parallel build    ~20K genes, ~1M PPI edges            │
│                                                                      │
│  cache.py (pipeline/)           REDIS 7    (localhost:6379)          │
│  24h TTL API │ 7d TTL DepMap    API response cache                   │
│                                                                      │
└──────────────────────────────────────────────────────────────────────┘
```

---

## The Four Scoring Components

```
Input Gene (e.g. EGFR)
       │
       ├── A. PPR Score (50% weight)
       │       │
       │       └── Neo4j GDS pageRank.stream seeded on ~610 Tclin genes
       │           → How central is this gene to known drug targets?
       │           → 0.90 for EGFR (very central)
       │
       └── B. Evidence Score (50% weight)
               │
               ├── 40% × PPI Tclin fraction (STRING)
               │       "8 of 47 neighbors are Tclin"
               │
               ├── 25% × Top disease score (Open Targets)
               │       "lung adenocarcinoma: 0.95"
               │
               ├── 20% × Approved drug flag (OT + DGIdb)
               │       "erlotinib, gefitinib, osimertinib: YES"
               │
               ├── 10% × DepMap essentiality (DepMap)
               │       "gene_effect=-0.45, selective: YES"
               │
               └── 5%  × Literature signal (placeholder)

Final = 0.5 × 0.90 + 0.5 × evidence_score ≈ 0.92
```

---

## Score Interpretation

```
  1.0 ████████████████████  Perfect (impossible)
  0.9 ███████████████████   Tier 1: EGFR, BRAF, ALK
  0.8 ████████████████      Tier 1: Most Tclin genes
  0.7 █████████████         Tier 2: Strong candidates
  0.6 ████████████          Tier 2: Investigate further
  0.5 ██████████            Tier 3: Median gene
  0.4 ████████              Tier 4: Weak evidence
  0.3 ██████                Tier 4: Deprioritize
  0.1 ██                    Tier 5: Tdark gene
  0.0 ▪                     No evidence
```

---

## Quick Command Reference

```bash
# Start databases
docker compose up -d

# Build KG (one-time, ~20 min)
python main.py build-kg --sources string,pharos,dgidb

# Score a gene
python main.py score EGFR --explain

# Batch scoring
python main.py score --batch genes.txt --output results.json

# Check KG
python main.py kg-stats

# Run tests
pytest tests/ -v

# Benchmark
python main.py benchmark
```

---

## File Count by Layer

| Layer | Files | Purpose |
|---|---|---|
| Root | 5 | CLI, Docker, deps, config |
| `config/` | 2 | Settings + init |
| `schema/` | 3 | Pydantic data contracts |
| `kg/` | 4 | Neo4j build layer |
| `sources/` | 6 | 5 collectors + base |
| `scoring/` | 4 | PPR + weights + aggregator |
| `agents/` | 6 | 4 LangGraph nodes + state |
| `pipeline/` | 4 | Wiring + orchestrator + cache |
| `benchmark/` | 3 | AUC + DrugnomeAI comparison |
| `tests/` | 5 | 4 test files + conftest |
| `notebooks/` | 3 | Interactive demos |
| `docs/` | 7 | This and 6 other docs |
| **Total** | **52** | |

---

## Documentation Index

| Document | What It Covers |
|---|---|
| `BEGINNERS_GUIDE.md` | A to Z plain-English explanation of everything |
| `ARCHITECTURE.md` | Technical data model, design patterns, performance |
| `SETUP.md` | Installation, Docker, first run, troubleshooting |
| `CODE_REFERENCE.md` | Per-file, per-class, per-method API reference |
| `DATA_SOURCES.md` | Deep dive into all 5 databases |
| `SCORING_EXPLAINED.md` | PPR + evidence weights in increasing detail |
| `IMPLEMENTATION_PLAN.md` | Build order, phase status, future roadmap |
| `PHASE01_DIAGRAM_EXPLAINED.md` | Every arrow in the architecture diagram |
| `PROJECT_PROPOSAL.md` | Business rationale, scope, success criteria |
| `SYSTEM_OVERVIEW.md` | This file — one-page map of the whole system |



====================================================================================================

# Part III — Complete Beginner's Guide (A to Z)
> *Source file: *

---

# Agent4Target — Complete Beginner's Guide (A to Z)

> **Who this is for:** Anyone — scientist, developer, or student — who wants to understand
> this project completely. No prior knowledge of AI, graphs, or drug discovery is assumed.
> Every technical term is explained the moment it is used.

---

## Table of Contents

1. [What is this project? (Plain English)](#1-what-is-this-project)
2. [The Problem We Are Solving](#2-the-problem-we-are-solving)
3. [How It Works — The Big Picture](#3-how-it-works-the-big-picture)
4. [Technology Glossary — Every Tool Explained](#4-technology-glossary)
5. [The Five Data Sources](#5-the-five-data-sources)
6. [The Scoring System — How We Rank Targets](#6-the-scoring-system)
7. [The AI Pipeline — Four Steps from Question to Answer](#7-the-ai-pipeline)
8. [Every File Explained](#8-every-file-explained)
9. [The Database — Why a Graph?](#9-the-database-why-a-graph)
10. [How to Set It Up and Run It](#10-how-to-set-it-up-and-run-it)
10a. [Running the Web GUI](#10a-running-the-web-gui)
10b. [Real-World Setup Story — What Actually Happens](#10b-real-world-setup-story--what-actually-happens-and-how-to-fix-it)
11. [Reading the Output](#11-reading-the-output)
12. [Common Questions](#12-common-questions)
13. [Concept Map — How Everything Connects](#13-concept-map)

---

## 1. What Is This Project?

**Agent4Target is a computer program that helps scientists decide which human genes are
good candidates for new drugs.**

### The one-sentence version

> Given a gene name, Agent4Target searches five scientific databases, builds a map of how
> that gene connects to known drugs and diseases, and produces a score from 0 to 1 telling
> you how likely that gene is to be a good drug target — with a plain-English explanation
> of every reason behind the score.

### A simple analogy

Think of it like a **credit score for genes**. Just as a bank checks your payment history,
income, and debts to decide whether to give you a loan, Agent4Target checks a gene's
"track record" in five areas:

| Credit Check (Bank) | Evidence Check (Agent4Target) |
|---|---|
| Payment history | Does the gene already have approved drugs? |
| Income stability | Is the gene strongly linked to disease? |
| Existing debt | Are there dangerous side effects (is it essential for all cells)? |
| Credit mix | Is the protein shape accessible to a drug molecule? |
| Recent inquiries | What do PPI networks say about its neighbours? |

The final score tells you: **"Should science invest in this gene as a drug target?"**

---

## 2. The Problem We Are Solving

### Drug discovery is expensive and mostly fails

- It takes **10–15 years** and **$1–2 billion** to bring a new drug to market.
- **~90% of drug candidates fail** in clinical trials.
- The most common reason for failure: **the target was wrong** — the protein the drug was
  designed to attack turned out not to be important enough in the disease, or could not
  be safely blocked without harming healthy cells.

### The human genome has ~20,000 genes — which ones matter?

Scientists need to choose which proteins to target years before a drug is ready. With 20,000
possibilities, making the right choice matters enormously. Historically this was done through
years of lab experiments on individual genes — extremely slow.

### Machine learning gave us a shortcut — but with a catch

In 2022, a team at AstraZeneca published a paper called **DrugnomeAI** (the reference paper
in this project: `s42003-022-04245-4.pdf`). They trained a machine-learning model on 324
features from 15 databases to predict druggability. It achieved AUC of 0.97–0.99 (near-perfect
discrimination between drug targets and non-targets).

**The catch:** their model is a black box. You get a number, but you can't trace exactly
*why* a specific gene scored the way it did. Also, re-training requires the full 324-feature
pipeline.

### What Agent4Target does differently

Agent4Target achieves **similar predictive power** using a technique called
**Personalized PageRank** — a mathematical algorithm that scores genes based on how well-connected
they are to *known drug targets* in a protein interaction network. This is:

- **Interpretable** — you can trace every point back to a specific database record
- **No training required** — computed directly from the graph
- **Up-to-date** — re-run anytime as databases update
- **Modality-aware** — separate scores for small molecules, antibodies, and PROTACs

---

## 3. How It Works — The Big Picture

Here is the complete flow from a gene name to a final report:

```
You type: python main.py score EGFR
                │
                ▼
    ┌───────────────────────┐
    │   Step 1: COLLECT     │  ← Ask 5 databases about EGFR
    │   (collector agent)   │    OpenTargets, STRING, DGIdb,
    └──────────┬────────────┘    PHAROS, DepMap
               │
               ▼
    ┌───────────────────────┐
    │   Step 2: NORMALIZE   │  ← Clean and standardize all the data
    │   (normalizer agent)  │    Map IDs, remove duplicates,
    └──────────┬────────────┘    build EvidenceBundle
               │
               ▼
    ┌───────────────────────┐
    │   Step 3: SCORE       │  ← Calculate the druggability score
    │   (scorer agent)      │    Run Personalized PageRank on Neo4j
    └──────────┬────────────┘    Fuse PPR + evidence weights
               │
               ▼
    ┌───────────────────────┐
    │   Step 4: EXPLAIN     │  ← Write a plain-English explanation
    │   (explainer agent)   │    using ONLY what the data shows
    └──────────┬────────────┘    (no speculation)
               │
               ▼
         TargetReport
    {
      gene_symbol: "EGFR",
      overall_score: 0.92,
      small_molecule_score: 0.95,
      pagerank_score: 0.90,
      pharos_tdl: "Tclin",
      explanation: "EGFR is a high-confidence target..."
    }
```

---

## 4. Technology Glossary — Every Tool Explained

### Python
The programming language the entire project is written in. Python is popular in science
because it has excellent libraries for data analysis and AI.

### Neo4j (the graph database)
A database where data is stored as **nodes** (things) and **edges** (relationships between things).

Example:
```
(EGFR gene) --[INTERACTS_WITH]--> (ERBB2 gene)
(erlotinib drug) --[TARGETS]--> (EGFR gene)
(EGFR gene) --[ASSOCIATED_WITH]--> (lung cancer disease)
```

This is far better than a spreadsheet for biological data because the *connections between
things* are the most important information. Neo4j runs in Docker (see below).

**Why not a regular SQL database?**
In SQL, you'd need many JOIN operations across tables. In a graph database, you just
*follow the edges* — it's much faster for questions like "find all genes 2 hops away
from a known drug target."

### APOC (Neo4j plugin)
A library of extra functions for Neo4j. APOC stands for "Awesome Procedures On Cypher."
It gives Neo4j hundreds of extra capabilities like bulk data loading, text processing,
and path finding. Required for this project.

### GDS — Graph Data Science (Neo4j plugin)
A library of graph algorithms for Neo4j. This is what runs **Personalized PageRank**
directly inside the database. Required for PPR scoring.

### Redis
A database that stores data in RAM (computer memory) instead of on disk. This makes it
extremely fast. We use Redis as a **cache** — if we've already asked STRING about EGFR
today, we save the answer in Redis so we don't need to ask again tomorrow. Cache entries
expire automatically (24 hours for most sources, 7 days for DepMap).

### Docker
A system that runs programs in isolated containers — like a virtual computer inside your
computer. We use Docker to run Neo4j and Redis without needing to install them manually.
You just run `docker compose up -d` and everything starts.

### Pydantic
A Python library for defining data structures with strict types and automatic validation.
We use Pydantic to define exactly what an `EvidenceBundle` looks like (what fields it must
have, what types they must be). If data arrives in the wrong format, Pydantic rejects it
with a clear error message instead of silently passing bad data downstream.

### LangGraph
A library for building AI pipelines as a **directed graph** (a flowchart). Each step in
the pipeline is a "node" and data flows between nodes along "edges." This makes the pipeline
easy to reason about, test, and extend. LangGraph is built on top of LangChain.

### LangChain
A Python library that provides tools for working with large language models (LLMs like GPT).
We use it to format prompts and call the LLM in the Explain step.

### GPT-4o-mini (the LLM)
A large language model made by OpenAI. We use it **only** in the Explain step — and only
to write a plain-English summary of evidence we already collected. The LLM cannot invent
evidence; it can only describe what's in the `EvidenceBundle`.

### Cypher
The query language for Neo4j — like SQL but for graphs. Example:
```cypher
MATCH (g:Gene {symbol: 'EGFR'})-[:INTERACTS_WITH]-(neighbor:Gene)
RETURN neighbor.symbol, neighbor.pharos_tdl
```
This finds all genes that physically interact with EGFR.

### PageRank
An algorithm invented by Google to rank web pages. A page is important if many
*other important pages* link to it. We use a variant called **Personalized PageRank** (PPR)
where we "seed" the algorithm on known drug targets (Tclin genes). A gene scores high in PPR
if it is strongly connected (directly or indirectly) to known drug targets in the
protein-protein interaction network.

### Ensembl ID
A unique identifier for human genes maintained by the European Bioinformatics Institute.
Example: `ENSG00000146648` = EGFR. Every gene in the human genome has one. We use Ensembl
IDs as the primary key throughout the system.

### PHAROS TDL (Target Development Level)
A classification system from the NIH for how well-studied a drug target is:

| TDL | Meaning | Example |
|---|---|---|
| **Tclin** | Has an approved drug in the clinic | EGFR (erlotinib) |
| **Tchem** | Has a known chemical modulator (not yet approved) | many kinases |
| **Tbio** | Has biological data but no known drug | most genes |
| **Tdark** | Almost no information in databases | ~1/3 of the genome |

Tclin genes are our **ground truth** for benchmarking — these are the genes we *know*
are good drug targets. A good model should rank all Tclin genes highly.

### AUC-ROC
Area Under the Receiver Operating Characteristic Curve. A standard metric for how good
a binary classifier is. AUC = 0.5 means random; AUC = 1.0 means perfect. DrugnomeAI
achieved AUC 0.97–0.99. We benchmark Agent4Target against the same standard.

---

## 5. The Five Data Sources

Agent4Target pulls evidence from five independent scientific databases. Each answers a
different question about a gene.

### Source 1: Open Targets Platform
**Website:** platform.opentargets.org
**What it is:** A large database (funded by EMBL-EBI, Wellcome Sanger, GSK, Biogen, etc.)
that aggregates evidence linking genes to diseases from hundreds of sources including
GWAS studies, somatic mutation data, and drug approval records.

**What we ask it:**
- Which diseases is this gene associated with? (with confidence scores)
- Are there approved drugs targeting this gene?
- Is the gene "tractable" (can it be drugged)?

**How we access it:** GraphQL API — we send a structured query and receive JSON data.

**Key field returned:** `disease_associations` (list of diseases + scores) and
`drug_interactions` (list of approved/investigational drugs)

---

### Source 2: STRING Database
**Website:** string-db.org
**What it is:** The world's largest database of protein-protein interactions (PPIs) —
physical and functional interactions between proteins. Contains data for >5000 species.
Covers ~20,000 human proteins.

**What we ask it:**
- Which proteins physically interact with this gene's protein?
- How confident is each interaction? (score 0–1000 → we normalize to 0–1)

**How we access it:** REST API — we send an HTTP GET request and receive JSON.

**Why this matters:** This is the #1 predictive feature from DrugnomeAI. A gene whose
PPI neighbors are mostly known drug targets is very likely to also be a good drug target.
This is the intuition behind Personalized PageRank.

**Key field returned:** `ppi_neighbors` (list of interacting proteins + confidence)

---

### Source 3: DGIdb (Drug-Gene Interaction Database)
**Website:** dgidb.org
**What it is:** A curated database of known drug-gene interactions collected from dozens
of source databases (PharmGKB, TTD, DrugBank, etc.).

**What we ask it:**
- What drugs interact with this gene?
- Are any of those drugs approved?
- What is the interaction type (inhibitor, activator, etc.)?

**How we access it:** Python library `dgipy` — a wrapper around the DGIdb GraphQL API.

**Key field returned:** `drug_interactions` (complements Open Targets with additional drugs)

---

### Source 4: PHAROS
**Website:** pharos.nih.gov
**What it is:** The NIH's Illuminating the Druggable Genome (IDG) database. Aggregates
data on all ~20,000 human proteins and classifies them by TDL (see glossary above).

**What we ask it:**
- What is this gene's TDL classification (Tclin/Tchem/Tbio/Tdark)?
- What protein family does it belong to (kinase, GPCR, ion channel, etc.)?
- Is the protein located on the cell membrane or is it secreted?

**How we access it:** GraphQL API.

**Why membrane/secreted matters:** Antibody drugs can only reach proteins on the outside
of cells (membrane-bound or secreted). If a gene's protein is intracellular, antibody
drugs won't work — but small molecules and PROTACs might.

**Key field returned:** `pharos_tdl`, `is_membrane`, `is_secreted`

---

### Source 5: DepMap (Dependency Map)
**Website:** depmap.org
**What it is:** The Cancer Dependency Map from the Broad Institute. Uses CRISPR screens
to knock out each gene one at a time in hundreds of cancer cell lines and measures whether
the cell dies. This tells us which genes cancer cells depend on for survival.

**What we ask it:**
- What is the average "gene effect" score across all cancer cell lines?
  (Chronos gene effect: more negative = more essential, i.e., cells die without it)
- In how many cell lines is this gene essential?
- Is it selectively essential (only in some cancer types) or pan-essential (all cells die)?

**Why selectivity matters:** A pan-essential gene (like a ribosomal gene) would make a
terrible drug target — blocking it would kill all cells including healthy ones. A
*selectively* essential gene (only essential in 10% of cancer cell lines) is a far
better target because you can kill the cancer without harming normal tissue.

**How we access it:** CSV download (cached locally in `data/depmap/`).

**Key field returned:** `depmap` (DepMapEssentiality with gene_effect_mean, is_selective)

---

## 6. The Scoring System — How We Rank Targets

The scoring engine is in the `scoring/` directory. It is **completely deterministic** —
no randomness, no LLM guessing. Same input always produces the same output.

### Step 1: Personalized PageRank (PPR)

PPR is a graph algorithm that answers: **"How central is this gene to the known drug
target network?"**

**Setup:** We take the ~1 million PPI edges in Neo4j (from STRING) and run PageRank
starting from all **~610 Tclin genes** (genes with approved drugs). Think of it as
dropping 610 stones in a pond at the same time — ripples spread outward through the PPI
network. Genes that are close to many Tclin genes accumulate high "ripple" scores.

**Why this works:** DrugnomeAI showed that proximity to known drug targets in PPI space is
the single most predictive feature for druggability. PPR quantifies this proximity
mathematically across the *entire* network in one algorithm call.

**Output:** A number from 0 to 1. EGFR (a well-known drug target) scores very high.
A Tdark gene with no known connections scores near 0.

### Step 2: Evidence Score (Weighted Sum)

We compute a second score from the direct evidence collected from all 5 databases.

The weights are derived from DrugnomeAI's Boruta feature importance ranking:

```
Evidence Score =
  0.40 × (fraction of PPI neighbors that are Tclin targets)
+ 0.25 × (top disease association score from Open Targets)
+ 0.20 × (1.0 if approved drug exists, else 0.0)
+ 0.10 × (DepMap essentiality score, adjusted for selectivity)
+ 0.05 × (literature signal — placeholder)
```

**Why these weights?** PPI connectivity gets 40% because DrugnomeAI found it to be the
#1 predictor. An approved drug gets 20% because it is direct proof of tractability.

### Step 3: Modality Adjustments

The same gene may score differently as a target for different types of drugs:

| Modality | Key Adjustment |
|---|---|
| **Small molecule** | No adjustment — base weights apply |
| **Monoclonal antibody** | +bonus if protein is on cell surface or secreted; −penalty if purely intracellular |
| **PROTAC** | +bonus if gene is in a ubiquitin/proteasome pathway (PROTACs work by tagging proteins for degradation) |

### Step 4: Final Score

```
Final Score = 0.5 × PPR_score + 0.5 × Evidence_score
```

**Why 50/50?** PPR captures structural position in the network (global signal); Evidence
captures direct, gene-specific measurements (local signal). Both matter equally.

**Output:** Four scores per gene:
- `overall_score` — average of the three modality scores
- `small_molecule_score`
- `antibody_score`
- `protac_score`
- `pagerank_score` — the raw PPR component (shown for transparency)

---

## 7. The AI Pipeline — Four Steps from Question to Answer

The pipeline is built with **LangGraph** — a system that chains AI "agents" together like
stations on an assembly line. Each station adds information to a shared state object.

### The State Object

Think of `AgentState` as a shopping trolley that gets more items added at each step:

```python
# After Step 1 (Collect):
state = {
  "gene_input": "EGFR",
  "evidence_raw": {
    "open_targets": { ...disease data... },
    "string_db":    { ...PPI neighbors... },
    "pharos":       { "pharos_tdl": "Tclin", ... },
    ...
  }
}

# After Step 2 (Normalize):
state["gene_ids"] = {"symbol": "EGFR", "ensembl_id": "ENSG00000146648", ...}
state["evidence_bundle"] = EvidenceBundle(...)   # clean, validated data

# After Step 3 (Score):
state["scores"] = {"overall": 0.92, "small_molecule": 0.95, ...}

# After Step 4 (Explain):
state["report"] = TargetReport(...)   # final output
```

### Node 1 — Collector (`agents/collector.py`)

**What it does:** Fetches all evidence for the gene from all 5 sources.

**Fast path:** If the gene is already in the Neo4j knowledge graph (from a previous
`build-kg` run), it loads directly from there — much faster than hitting external APIs.

**Slow path:** If not found in KG, it fires parallel HTTP requests to all 5 sources
simultaneously using Python's `ThreadPoolExecutor` (5 API calls at once instead of one
at a time → ~5× faster).

**Output:** `state["evidence_raw"]` — raw data from each source, not yet cleaned.

---

### Node 2 — Normalizer (`agents/normalizer.py`)

**What it does:** Cleans and standardizes all the raw data.

**Problem it solves:** Different databases use different identifiers for the same gene.
Open Targets uses Ensembl IDs. DGIdb uses gene symbols. STRING uses their own protein IDs.
A gene might appear in two databases under slightly different names.

**How it resolves IDs:** Uses the **MyGene.info API** — a lookup service that takes any
gene identifier (symbol, Ensembl ID, Entrez ID, UniProt ID) and returns all the others.

**Deduplication:** If STRING and DGIdb both report an interaction with ERBB2, we keep only
the higher-confidence entry.

**Output:** `state["evidence_bundle"]` — a validated `EvidenceBundle` Pydantic object.
Every field is guaranteed to have the correct type. Pydantic validates it automatically.

---

### Node 3 — Scorer (`agents/scorer.py`)

**What it does:** Calculates all four druggability scores deterministically.

1. Calls `scoring/pagerank.py` → runs `gds.pageRank.stream` in Neo4j GDS
2. Calls `scoring/aggregator.py` → computes weighted evidence score + modality adjustments
3. Returns scores for all 3 modalities + overall

**No LLM involved.** This step is pure mathematics. Given the same `EvidenceBundle`, it
will always return the same scores.

**Output:** `state["scores"]` = dict with 5 float values.

---

### Node 4 — Explainer (`agents/explainer.py`)

**What it does:** Writes a plain-English explanation of the score.

**With LLM (if API key is set):** Sends the entire `EvidenceBundle` + scores to GPT-4o-mini
with a strict system prompt:

> *"You are a drug discovery scientist. Describe ONLY what is in the evidence bundle.
> Do not infer or speculate."*

The LLM formats the evidence as bullet points, each citing a specific database. It cannot
add information that wasn't in the evidence bundle.

**Without LLM (fallback):** Generates rule-based bullet points directly from the data.
No API key required for basic usage.

**Output:** `state["report"]` — a complete `TargetReport` Pydantic object.

---

## 8. Every File Explained

### Root Level Files

| File | What It Does |
|---|---|
| `main.py` | The front door. Run `python main.py score EGFR` here. Contains Click CLI commands. |
| `docker-compose.yml` | Tells Docker how to start Neo4j and Redis. Run `docker compose up -d` once. |
| `requirements.txt` | Lists all Python packages needed. Run `pip install -r requirements.txt` once. |
| `pyproject.toml` | Project metadata and pytest configuration. |
| `.env.example` | Template for your settings file. Copy to `.env` and fill in your API keys. |

---

### `config/` Directory

| File | What It Does |
|---|---|
| `config/settings.py` | One central place for all configuration. Reads from your `.env` file. Contains `settings.neo4j_uri`, `settings.llm_api_key`, etc. Also has `make_llm_client()` which creates either an OpenAI or Azure OpenAI client based on your `LLM_PROVIDER` setting. |
| `config/__init__.py` | Makes `config` importable as a Python package. Just exports `settings`. |

**Why a central settings file?**
If you need to change the Neo4j password, you change it in one place (`.env`) and every
part of the code picks it up automatically. No hunting through 30 files looking for
hardcoded passwords.

---

### `schema/` Directory — The Data Contracts

These files define the **shape** of data that flows through the system. Think of them
as forms with specific fields — if the data doesn't fill the form correctly, it's rejected.

#### `schema/evidence.py`

Defines the building blocks of evidence:

**`PPINeighbor`** — One protein that interacts with our target:
```python
class PPINeighbor(BaseModel):
    gene_symbol: str          # e.g., "ERBB2"
    ensembl_id: str           # e.g., "ENSG00000141736"
    confidence: float         # 0.0 to 1.0 (STRING score / 1000)
    is_known_drug_target: bool # True if this neighbor has an approved drug
```

**`DiseaseAssociation`** — One disease linked to our target:
```python
class DiseaseAssociation(BaseModel):
    disease_id: str       # EFO ID e.g., "EFO_0001071"
    disease_name: str     # e.g., "lung adenocarcinoma"
    score: float          # Open Targets confidence 0.0 to 1.0
    evidence_types: list  # ["genetic_association", "somatic_mutation", ...]
```

**`DrugInteraction`** — One drug that targets our gene:
```python
class DrugInteraction(BaseModel):
    drug_name: str         # e.g., "erlotinib"
    drug_chembl_id: str    # e.g., "CHEMBL553"
    interaction_type: str  # "inhibitor", "activator", etc.
    approved: bool         # True if this drug is FDA/EMA approved
    source: str            # which database told us this
```

**`DepMapEssentiality`** — DepMap summary for our gene:
```python
class DepMapEssentiality(BaseModel):
    gene_effect_mean: float  # average Chronos score; more negative = more essential
    n_dependent_lines: int   # how many cell lines die without this gene
    total_lines: int         # total cell lines tested
    is_selective: bool       # essential in <20% of lines? (good for targeting)
```

**`EvidenceBundle`** — The master container holding all evidence for one gene:
```python
class EvidenceBundle(BaseModel):
    gene_symbol: str
    ensembl_id: str
    uniprot_id: str | None
    pharos_tdl: str                          # Tclin/Tchem/Tbio/Tdark
    ppi_neighbors: list[PPINeighbor]
    disease_associations: list[DiseaseAssociation]
    drug_interactions: list[DrugInteraction]
    depmap: DepMapEssentiality | None
    is_membrane: bool
    is_secreted: bool
    sources_queried: list[str]
    # computed properties (no extra storage needed):
    # .tclin_neighbor_fraction → fraction of PPI neighbors that are Tclin
    # .top_disease_score       → highest disease association score
    # .has_approved_drug       → True if any drug is approved
```

#### `schema/report.py`

Defines the final output:

**`GraphPath`** — One path through the knowledge graph supporting the score:
```python
class GraphPath(BaseModel):
    from_gene: str       # "EGFR"
    to_gene: str         # "ERBB2"
    relationship: str    # "INTERACTS_WITH"
    confidence: float    # edge weight
    source_db: str       # "string_db"
```

**`StructuredExplanation`** — The plain-English explanation:
```python
class StructuredExplanation(BaseModel):
    summary: str            # one sentence
    top_evidence: list[str] # bullet points citing specific data
    warnings: list[str]     # caveats, e.g., "No DepMap data available"
```

**`TargetReport`** — The complete final output for one gene:
```python
class TargetReport(BaseModel):
    gene_symbol: str
    ensembl_id: str
    overall_score: float        # 0–1
    small_molecule_score: float # 0–1
    antibody_score: float       # 0–1
    protac_score: float         # 0–1
    pagerank_score: float       # 0–1 (the raw PPR component)
    pharos_tdl: str
    evidence: EvidenceBundle    # all raw evidence
    explanation: StructuredExplanation
    supporting_paths: list[GraphPath]
    timestamp: datetime
```

---

### `sources/` Directory — The Five Collectors

Each file is responsible for fetching data from one external database.

#### `sources/base.py` — The Template

All five collectors inherit from `BaseCollector`. This provides:
- A `requests.Session` for efficient HTTP connections (reuses TCP connections)
- Automatic retry on failure (3 attempts with exponential backoff via `tenacity`)
- `_get()` and `_post()` helper methods
- `_graphql()` helper for GraphQL APIs

**What is exponential backoff?** If a server returns an error, wait 2 seconds before
retrying, then 4 seconds, then 8 seconds. This prevents hammering an overloaded server.

#### `sources/open_targets.py`
- Sends a GraphQL query to `https://api.platform.opentargets.org/api/v4/graphql`
- Input: Ensembl gene ID
- Returns: `DiseaseAssociation` list + `DrugInteraction` list + tractability scores

#### `sources/string_db.py`
- Sends GET request to `https://string-db.org/api/json/interaction_partners`
- Input: gene symbol, species=9606 (human), min_score=400
- Returns: `PPINeighbor` list (up to 50 neighbors)
- Marks neighbors as `is_known_drug_target=True` if their symbol is in the Tclin set

#### `sources/dgidb.py`
- Uses the `dgipy` Python library which wraps the DGIdb GraphQL API
- Input: gene symbol
- Returns: additional `DrugInteraction` list (complements Open Targets)

#### `sources/pharos.py`
- Sends a GraphQL query to `https://pharos-api.ncats.io/graphql`
- Input: gene symbol
- Returns: `pharos_tdl`, `is_membrane`, `is_secreted`, approved ligands list

#### `sources/depmap.py`
- Downloads a large CSV file (CRISPRGeneEffect.csv) from the DepMap portal
- Caches the file locally in `data/depmap/` (only downloads once)
- Input: gene symbol
- Returns: `DepMapEssentiality` with mean gene effect and selectivity flag

---

### `kg/` Directory — The Knowledge Graph Builder

This layer builds and populates the Neo4j database. It runs once before scoring.

#### `kg/schema.py`
Creates Neo4j **constraints** and **indexes**. Think of constraints as rules:
"every Gene node must have a unique `ensembl_id`." Indexes speed up lookups:
"create an index on `Gene.symbol` so we can find genes by symbol quickly."

This file is **idempotent** — running it twice does nothing harmful because it uses
`CREATE CONSTRAINT IF NOT EXISTS`.

#### `kg/loader.py` — `KGLoader`
Contains methods for bulk-writing data to Neo4j using APOC's `MERGE` statements:
- `merge_genes()` — create or update Gene nodes
- `merge_drugs()` — create or update Drug nodes
- `merge_ppi_edges()` — create INTERACTS_WITH relationships
- `merge_drug_gene_edges()` — create TARGETS relationships
- `merge_disease_gene_edges()` — create ASSOCIATED_WITH relationships

**Why MERGE instead of CREATE?** `MERGE` is like "create if not exists, update if exists."
This makes the loader **idempotent** — running it twice won't create duplicate nodes.

**Why `.consume()` on every write?**
Neo4j's Python driver is lazy by default — it doesn't actually execute a query until you
read from the result. Calling `.consume()` forces immediate execution and ensures the write
actually happened. Without this, writes can silently drop.

#### `kg/builder.py` — `KGBuilder`
Orchestrates the entire KG construction process:
1. Calls `apply_schema()` to ensure constraints/indexes exist
2. Takes a list of genes as input
3. Runs all 5 collectors **in parallel** for each gene (using `ThreadPoolExecutor`)
4. Collects all results and calls `KGLoader` to write them to Neo4j

---

### `scoring/` Directory — The Scoring Engine

#### `scoring/weights.py`
Defines the evidence weights based on DrugnomeAI's published feature importance.
Three weight profiles: `SMALL_MOLECULE_WEIGHTS`, `ANTIBODY_WEIGHTS`, `PROTAC_WEIGHTS`.

#### `scoring/pagerank.py`
Implements Personalized PageRank using Neo4j GDS:

1. `get_tclin_seed_nodes()` — queries Neo4j for all Tclin gene node IDs
2. `_project_graph()` — projects the PPI subgraph into GDS memory (in-memory graph)
3. `run_ppr()` — runs `gds.pageRank.stream` with `sourceNodes=tclin_ids`
4. Normalizes the raw score to [0, 1]
5. `run_ppr_batch()` — same but for hundreds of genes in one GDS call (efficient for batch)

#### `scoring/aggregator.py`
- `aggregate()` — fuses PPR score + evidence weights for one modality
- `compute_all_modality_scores()` — calls `aggregate()` 3 times and returns all scores

---

### `agents/` Directory — The LangGraph Nodes

#### `agents/state.py`
Defines `AgentState` as a Python `TypedDict` — a dictionary with declared key names and
types. This is the "trolley" that carries data between pipeline steps.

#### `agents/collector.py`
Node 1: fetches raw evidence. Module-level singleton collectors are reused across runs
(avoids recreating HTTP sessions).

#### `agents/normalizer.py`
Node 2: cleans and standardizes. Contains `_resolve_gene_ids()` (MyGene.info lookup)
and `_dedup_ppi()` (removes duplicate PPI edges, keeping highest confidence).

#### `agents/scorer.py`
Node 3: deterministic scoring. Calls PPR and the aggregator. Also checks if the gene
is in a ubiquitin pathway (for PROTAC scoring).

#### `agents/explainer.py`
Node 4: grounded explanation. Has both an LLM path (GPT-4o-mini) and a deterministic
fallback path. The LLM cannot speculate — the system prompt forbids it.

---

### `pipeline/` Directory — Wiring Everything Together

#### `pipeline/graph.py`
Builds the LangGraph `StateGraph`. This is where the 4 nodes are connected:
```
collect → normalize → score → explain → END
```
Returns a compiled pipeline object that you can call `.invoke()` on.

#### `pipeline/orchestrator.py` — `Orchestrator`
The main entry point for running the pipeline:
- Creates the Neo4j driver and Redis cache
- Loads the Tclin seed node IDs (cached in memory for batch runs)
- `run(gene)` — scores one gene
- `run_batch(gene_list)` — scores many genes in parallel
- Writes results to a JSON file

#### `pipeline/cache.py` — `RedisCache`
Redis-backed cache for API responses:
- Key format: `a4t:evidence:{ensembl_id}:{source}:{date}`
- 24-hour TTL for most sources, 7-day TTL for DepMap
- Falls back gracefully if Redis is unreachable (no crash)

---

### `benchmark/` Directory

#### `benchmark/evaluate.py`
Loads a results JSON file and evaluates it against PHAROS Tclin labels as ground truth.
Computes: AUC-ROC, Average Precision, Precision@100, Precision@500, Recall@100.

#### `benchmark/compare_drugnomeai.py`
Compares Agent4Target scores against the DrugnomeAI supplementary data (if you download
the CSV from the paper). Computes Pearson r, Spearman r, and top-500 gene overlap (Jaccard).

---

### `tests/` Directory

#### `tests/conftest.py`
Shared test fixtures. Most importantly:
- `egfr_bundle` — a realistic `EvidenceBundle` for EGFR (our positive control)
- `tdark_bundle` — a minimal bundle for a hypothetical unknown gene (negative control)
- `mock_neo4j_driver` — a fake Neo4j driver so tests don't need a real database

#### `tests/test_sources.py`
Tests each collector with mocked HTTP responses. Verifies correct Pydantic models are
returned even when the API returns partial data or errors.

#### `tests/test_normalizer.py`
Tests ID resolution and deduplication logic. Does not require any real APIs.

#### `tests/test_scorer.py`
Tests that:
- EGFR scores above the median (it's Tclin with approved drugs)
- A Tdark gene scores near zero
- Same input always gives the same output (determinism)
- All scores are between 0 and 1
- Base weights sum to exactly 1.0

#### `tests/test_pipeline.py`
End-to-end test: runs all 4 pipeline nodes manually with mocked data for EGFR.
Verifies the final `TargetReport` is valid and serializes to correct JSON.

---

### `notebooks/` Directory

Interactive Jupyter notebooks for exploration and visualization.

| Notebook | What It Shows |
|---|---|
| `01_kg_overview.ipynb` | Bar charts of node/edge counts, TDL distribution |
| `02_target_scoring.ipynb` | Radar chart of EGFR scores, PPI neighbor table |
| `03_benchmarking.ipynb` | ROC curves, AUC comparison vs DrugnomeAI |

---

## 9. The Database — Why a Graph?

### The central question: "Which genes are close to known drug targets?"

This question is fundamentally about **relationships**, not individual properties.
A spreadsheet can tell you a gene's expression level. A graph can tell you:
*how many steps away is this gene from a Tclin target, through a chain of physical
protein interactions?*

### The knowledge graph in numbers

After `build-kg --sources all`, the graph contains approximately:

| Type | Count |
|---|---|
| Gene nodes | ~20,000 |
| Drug nodes | ~10,000 |
| Disease nodes | ~15,000 |
| Pathway nodes | ~5,000 |
| PPI edges (INTERACTS_WITH) | ~1,000,000 |
| Drug-Gene edges (TARGETS) | ~50,000 |
| Disease-Gene edges (ASSOCIATED_WITH) | ~500,000 |

### The Cypher query that powers scoring

When the scorer calls PPR, it uses this query under the hood:
```cypher
CALL gds.pageRank.stream('ppi-graph', {
    sourceNodes: [list of ~610 Tclin gene node IDs],
    maxIterations: 20,
    dampingFactor: 0.85,
    relationshipWeightProperty: 'confidence'
})
YIELD nodeId, score
RETURN gds.util.asNode(nodeId).ensembl_id AS gene, score
ORDER BY score DESC
```

This single call scores all ~20,000 genes relative to Tclin targets in one pass.

---

## 10. How to Set It Up and Run It

### Prerequisites

| Tool | Why You Need It |
|---|---|
| Python 3.11+ | Runs the code |
| Docker Desktop | Runs Neo4j and Redis |
| Git | Version control |
| 8GB+ RAM | Neo4j GDS needs memory |

### Step 1: Install dependencies

```bash
cd Agent4target

# Create a virtual environment (keeps packages isolated)
python -m venv .venv

# Activate it
.venv\Scripts\activate       # Windows
source .venv/bin/activate    # Mac/Linux

# Install all packages
pip install -r requirements.txt
```

### Step 2: Configure environment

```bash
# Copy the example config
cp .env.example .env

# Open .env in a text editor and set:
# LLM_API_KEY=sk-...   (your OpenAI API key — needed only for explanations)
# All other defaults work as-is for local development
```

### Step 3: Start the databases

```bash
docker compose up -d
# Wait about 60 seconds for Neo4j to fully start

# Verify Neo4j is ready:
# Open http://localhost:7474 in your browser
# Login: neo4j / agent4target

# Verify Redis is ready:
docker exec a4t_redis redis-cli ping
# Should print: PONG
```

### Step 4: Build the knowledge graph (one-time setup)

```bash
# Start with a fast subset (string + pharos + dgidb only):
python main.py build-kg --sources string,pharos,dgidb

# Or the full build (takes ~30 min first time due to DepMap download):
python main.py build-kg --sources all

# Check what was loaded:
python main.py kg-stats
```

### Step 5: Score your first gene

```bash
# Score EGFR (our smoke test — should score > 0.80)
python main.py score EGFR --modality small_molecule --explain

# Score for antibody modality
python main.py score EGFR --modality monoclonal_antibody

# Score a batch of genes
echo -e "EGFR\nBRAF\nKRAS\nTP53\nMYC" > my_genes.txt
python main.py score --batch my_genes.txt --output results.json
```

### Step 6: Run the tests

```bash
pytest tests/ -v --tb=short
# All tests should pass (no live network or database required)
```

### Step 7: Benchmark

```bash
# Score a large set first (e.g., all 20k genes)
python main.py score --batch all_genes.txt --output results.json

# Then benchmark
python main.py benchmark
# Prints AUC-ROC table
```

---

## 10a. Running the Web GUI

Agent4Target also includes a browser-based graphical interface. If you prefer clicking
buttons and seeing charts over typing commands, the GUI is for you.

### Install and launch

```bash
# Install GUI dependencies (one-time)
pip install streamlit plotly

# Launch
streamlit run gui/app.py
```

Your browser will open automatically to **http://localhost:8501**.

The same Docker containers (Neo4j and Redis) must be running before you start the GUI.

### What you can do in the GUI

| Page | What It Does |
|---|---|
| **Score Gene** | Type a gene name, pick a drug modality, click Score — see a gauge chart, radar chart, and all evidence in tabbed format |
| **Batch Score** | Paste or upload a list of genes; scores all of them and shows a ranked table you can download as CSV or JSON |
| **KG Statistics** | Shows how many nodes and edges are in the Neo4j knowledge graph |
| **Health Check** | Tests whether Neo4j and Redis are running; tells you exactly how to fix any problems |
| **About** | Quick reference for scoring formula, evidence weights, and data sources |

### When to use GUI vs CLI

Use the **GUI** for interactive exploration and presenting results to colleagues.
Use the **CLI** for building the KG, running large batches, scripting, and benchmarking.

> For the complete GUI reference, see `docs/GUI_GUIDE.md`.

---

## 10b. Real-World Setup Story — What Actually Happens (and How to Fix It)

> **Why this section exists:** Section 10 shows the ideal path. Reality is messier.
> This section documents every issue encountered during a real first-time setup on Windows,
> with exact error messages and exact fixes. If something breaks for you, start here.

---

### The Full Journey, Step by Step

#### Step 0: Activate the virtual environment

```powershell
# In PowerShell from the project root:
& C:/Users/<YourName>/Desktop/Agent4target/venv/Scripts/Activate.ps1
# Prompt should change to: (venv) PS C:\...\Agent4target>
```

---

#### Step 1: Check Docker Desktop is actually running

Before anything else, open **Docker Desktop** and wait until it shows **"Engine running"**
in the bottom-left corner. If Docker Desktop is closed, `docker compose up -d` produces
no output and no containers start — silently.

```powershell
docker compose up -d
docker compose ps      # should show two services
```

**If you see no containers listed**, Docker Desktop is not running. Start it and retry.

---

#### Step 2: Why Neo4j crashes on first start (and the fix)

Running `docker compose ps` after the first `up -d` might show:

```
NAME        STATUS
a4t_redis   Up (healthy)
a4t_neo4j   Exited (1)
```

Check the Neo4j logs:

```powershell
docker logs a4t_neo4j
```

You will see:

```
Failed to read config: Unrecognized setting. No declared setting with name:
server.memory.pagecache_size.
```

**Root cause:** The `docker-compose.yml` originally had a double-underscore in
`NEO4J_server_memory_pagecache__size`. In Neo4j's environment variable convention,
double-underscore (`__`) maps to an underscore in the config name — but the correct
config key is `server.memory.pagecache.size` (dot-separated, no underscore). The fix
is to use a single underscore before `size`:

```yaml
# WRONG (double underscore → pagecache_size)
NEO4J_server_memory_pagecache__size: "1G"

# CORRECT (single underscore → pagecache.size)
NEO4J_server_memory_pagecache_size: "1G"
```

This fix is already applied in the current `docker-compose.yml`. If you cloned an older
version, make sure your file has `NEO4J_server_memory_pagecache_size` (one underscore).

---

#### Step 3: Running two projects on the same machine (port isolation)

If you run another Neo4j or Redis project on the same computer, both projects try to bind
the same ports and one will fail silently. Agent4Target uses **dedicated offset ports**
to avoid conflicts:

| Service | Default port | Agent4Target port |
|---|---|---|
| Neo4j Browser | 7474 | **7476** |
| Neo4j Bolt | 7687 | **7689** |
| Redis | 6379 | **6380** |

These are already set in `docker-compose.yml`. Your `.env` file must match:

```env
NEO4J_URI=bolt://localhost:7689
REDIS_URL=redis://localhost:6380
```

**To create your `.env` file** (first time only):

```powershell
# In the project root — copies the example with the correct ports already set
cp .env.example .env
```

Then open `.env` and fill in your OpenAI API key if you want explanations:

```env
LLM_API_KEY=sk-...        # optional — leave blank to use rule-based explanations
LLM_MODEL=gpt-4o-mini     # or gpt-4o, gpt-4.1, etc.
```

---

#### Step 4: Verify both databases are healthy

```powershell
# Wait ~60 seconds after docker compose up -d for Neo4j to initialize, then:
docker exec a4t_redis redis-cli -p 6379 ping
# Expected: PONG

docker exec a4t_neo4j cypher-shell -u neo4j -p agent4target "RETURN 1"
# Expected: 1
```

Neo4j browser is also available at **http://localhost:7476** (not 7474).
Login: `neo4j` / `agent4target`

---

#### Step 5: Download the full gene list (required for meaningful results)

The bootstrap set hardcoded in `builder.py` contains only **6 genes** — enough to test
the pipeline but not enough to produce useful science. To get all ~19,000 human
protein-coding genes:

```powershell
python main.py fetch-genes --output data/genes.csv
```

Expected output:

```
[gene_list] Fetching human protein-coding genes from MyGene.info …
[gene_list]   1000/20599 fetched …
[gene_list]   2000/20599 fetched …
  ...
[gene_list] Done — 19XXX genes retrieved.
Saved 19XXX genes → data\genes.csv
```

**If you see `Done — 0 genes retrieved`:** The query syntax was wrong in older versions.
The fix (already applied) was changing `type_of_gene:protein_coding` →
`taxid:9606 AND type_of_gene:protein-coding`. Make sure your `utils/gene_list.py`
uses that query.

---

#### Step 6: Build the knowledge graph

You have two options depending on your time and goals:

**Option A — Quick smoke test (6 bootstrap genes, ~5 minutes):**

```powershell
python main.py build-kg --sources all
```

This runs with the hardcoded seed genes (EGFR, BRAF, PTEN, TP53, KRAS, MYC).
Good for verifying the pipeline works end-to-end before committing to the full build.

**Option B — Full knowledge graph (~19K genes, several hours):**

```powershell
# Recommended: build in two passes so you can verify after each
python main.py build-kg --gene-file data/genes.csv --sources string,pharos
python main.py build-kg --gene-file data/genes.csv --sources opentargets,dgidb
# Add depmap last (requires a large CSV download ~1GB on first run)
python main.py build-kg --gene-file data/genes.csv --sources depmap
```

**Why split into passes?** Each pass is idempotent (safe to re-run — uses `MERGE` not
`INSERT`). If a pass fails halfway due to a network error, re-running it continues from
where it left off without duplicating data.

After each pass, check progress:

```powershell
python main.py kg-stats
```

Target numbers after the full build:

| Metric | Expected count |
|---|---|
| Gene nodes | ~19,000 |
| Drug nodes | ~10,000 |
| Disease nodes | ~15,000 |
| PPI edges | ~500,000 |
| Drug-Gene edges | ~50,000 |
| Disease-Gene edges | ~200,000 |
| Tclin genes | ~600 |

---

#### Step 7: Understanding the diagnostic output

The build prints a summary line before loading into Neo4j:

```
[builder] Collected totals — genes:6, PPI edges:300, disease assocs:45, drug ints:12
```

If `disease assocs:0` and `drug ints:0` after a full build, OpenTargets or DGIdb
API calls are failing silently. Check your internet connection and re-run with just
those sources:

```powershell
python main.py build-kg --gene-file data/genes.csv --sources opentargets
```

---

#### Step 8: Score your first gene

```powershell
# Single gene with explanation
python main.py score EGFR --modality small_molecule --explain

# Batch score
python main.py score --batch data/genes.csv --output results.json --workers 4
```

EGFR is the canonical smoke test. It should score **> 0.80** for `small_molecule` because
it has approved drugs (gefitinib, erlotinib), many PPI neighbors, and is PHAROS Tclin.

---

#### Step 9: DepMap download — what to expect and what to do if it hangs

DepMap requires downloading a **~1 GB CSV file** from the Broad Institute. This only
happens once (the file is cached at `data/depmap/CRISPRGeneEffect.csv`). On a slow
connection it can take 10–20 minutes.

**If you see the "Downloading" message repeating many times and the build appears stuck,**
the download is likely failing due to a timeout or connectivity issue. Press `Ctrl+C`
and either:

- **Skip DepMap** (recommended for first run):
  ```powershell
  python main.py build-kg --gene-file data/genes.csv --sources string,pharos,opentargets,dgidb
  ```
- **Add DepMap separately** once the rest of the KG is built:
  ```powershell
  python main.py build-kg --gene-file data/genes.csv --sources depmap
  ```

The build uses streaming download with a 10-minute timeout and shows live progress:
```
[depmap] Downloading DepMap CRISPR gene effect data → data\depmap\CRISPRGeneEffect.csv
[depmap] This is a large file (~1 GB). Please wait...
[depmap]   243 MB downloaded...
```

**OpenAI API key is not needed for `build-kg` at all.** It is only used when you run
`python main.py score GENE --explain`. If `LLM_API_KEY` is blank in `.env`, the explainer
falls back to a rule-based summary automatically.

---

#### Summary: The Minimal Working Sequence

```powershell
# 1. Start Docker Desktop (GUI) — wait for "Engine running"

# 2. Start containers
docker compose up -d

# 3. Wait 60s, verify
docker exec a4t_neo4j cypher-shell -u neo4j -p agent4target "RETURN 1"

# 4. Create .env (first time only)
cp .env.example .env
# Edit .env: add LLM_API_KEY if you want explanations

# 5. Get gene list
python main.py fetch-genes --output data/genes.csv

# 6. Build KG (full — takes hours; or omit --gene-file for 6-gene smoke test)
python main.py build-kg --gene-file data/genes.csv --sources string,pharos
python main.py build-kg --gene-file data/genes.csv --sources opentargets,dgidb,depmap

# 7. Verify
python main.py kg-stats

# 8. Score
python main.py score EGFR --modality small_molecule --explain
```

---

## 11. Reading the Output

### Single gene output (terminal)

```
┌─────────────────────────────────────┐
│ Target Report: EGFR                 │
├─────────────────┬───────────────────┤
│ Gene            │ EGFR (ENSG00...)  │
│ PHAROS TDL      │ Tclin             │
│ Overall Score   │ 0.9200            │
│ small_molecule  │ 0.9500            │
│ PageRank Score  │ 0.9000            │
│ PPI Neighbors   │ 47                │
│ Disease Assocs  │ 23                │
│ Drug Interact.  │ 12                │
│ Has Appr. Drug  │ True              │
└─────────────────┴───────────────────┘

Explanation: EGFR (Tclin) has an overall score of 0.92 for small molecules.

  • EGFR has 47 PPI neighbors including 8 confirmed Tclin targets (STRING).
  • Strongly associated with lung adenocarcinoma (score=0.95) [Open Targets].
  • Approved inhibitors: erlotinib, gefitinib, osimertinib [DGIdb/Open Targets].
  • DepMap gene_effect_mean=-0.45, selective=True [DepMap].
```

### JSON output (batch mode)

```json
{
  "gene_symbol": "EGFR",
  "ensembl_id": "ENSG00000146648",
  "overall_score": 0.92,
  "small_molecule_score": 0.95,
  "antibody_score": 0.88,
  "protac_score": 0.82,
  "pagerank_score": 0.90,
  "pharos_tdl": "Tclin",
  "evidence": {
    "ppi_neighbors": [ ... ],
    "disease_associations": [ ... ],
    "drug_interactions": [ ... ],
    "depmap": { "gene_effect_mean": -0.45, "is_selective": true }
  },
  "explanation": {
    "summary": "EGFR is a high-confidence drug target...",
    "top_evidence": [ "8 Tclin PPI neighbors [STRING]", ... ],
    "warnings": []
  }
}
```

---

## 12. Common Questions

**Q: Do I need an OpenAI API key to use this?**
No. The LLM is only used in the Explain step. Without an API key, the system falls back to
a rule-based explanation that is still accurate and informative.

**Q: How long does `build-kg --sources all` take?**
First run: ~30–60 minutes (mostly downloading the DepMap CSV ~1GB). Subsequent runs are
much faster because the CSV is cached locally.

**Q: How does this compare to DrugnomeAI?**
DrugnomeAI achieved AUC 0.97–0.99 with a trained ML model on 324 features. Agent4Target
uses Personalized PageRank (no training) and expects AUC > 0.80 — lower but still
practically very useful, and with full interpretability.

**Q: Can I use this for non-cancer diseases?**
Yes. The disease associations come from Open Targets which covers all disease areas. The
DepMap data is cancer-specific (cancer cell lines), but you can ignore that component by
setting `depmap_essentiality` weight to 0 in `scoring/weights.py`.

**Q: What does a score of 0.50 mean?**
It means the gene is at the median of the scoring distribution — neither a strong candidate
nor clearly uninformative. Focus effort on genes scoring > 0.70.

**Q: Why is KRAS hard to drug despite a high score?**
KRAS scores high because it's heavily connected to known targets and strongly linked to
cancer. The *score* measures druggability potential from a network/evidence perspective.
Actual chemistry challenges (like KRAS's shallow binding pocket) are not captured. Always
combine Agent4Target scores with structural biology data.

**Q: Can I add a 6th data source?**
Yes. Create a new file in `sources/` that inherits from `BaseCollector`, implement the
`collect()` method, add it to `agents/collector.py`'s `COLLECTORS` dict, and add its
weight to `scoring/weights.py`.

---

## 12a. The Science Behind the Score

This section explains *why* the algorithms we use actually work — connecting the intuitions
from earlier sections to the biological reality of drug target discovery.

### Why PageRank works for drug targets — the web analogy revisited

When Google designed PageRank, the insight was: *a web page is important if other important
web pages link to it.* You do not count a page's importance directly — you let importance
propagate through the link structure.

The same logic applies to proteins:
- A drug exists for a protein → that protein has proven pharmacological importance (Tclin)
- A protein that physically binds to many Tclin proteins is likely itself important in the
  same biological processes
- A protein that binds to proteins that bind to Tclin proteins inherits some of that
  importance, at one remove
- And so on, rippling outward through the PPI network

Personalized PageRank is the mathematical formalization of this ripple. It lets importance
flow from the ~610 known drug targets (Tclin seeds) outward through the entire protein
network, and measures how much importance each protein accumulates.

### Why PPI connectivity is the #1 predictor — the biology

The DrugnomeAI study found that PPI network features outrank all other 320+ features for
predicting druggability. Here is the biological reason:

Proteins that become drug targets do not exist in isolation. They are almost always:
- Members of signaling pathways with multiple other important proteins
- Hub proteins with many interaction partners
- Members of protein complexes with other disease-relevant proteins

These structural properties mean that when pharma found one good target in a signaling
pathway (e.g., EGFR), the other proteins in that pathway were subsequently investigated
and often also became drug targets (ERBB2, MET, PIK3CA, etc.).

The PPI network captures this "guilt by association" principle mathematically. A protein
in the vicinity of many known drug targets is likely to be:
1. Part of the same biological pathways (which are the ones that matter for disease)
2. Expressed in the same tissues (where the disease manifests)
3. Structurally similar in its "druggable" features (binding sites, accessibility)

### The chicken-and-egg problem with literature bias

Here is a subtle but important problem in drug target science:

> Well-studied proteins look more important because more papers have been written about them.
> More papers get written about them because they look important.
> This is a self-reinforcing cycle.

Consider a hypothetical Tdark protein — call it GENE_X. It has:
- Almost no PubMed papers
- No disease associations in Open Targets (because nobody studied it in disease)
- No approved drugs (obviously — nobody studied it)
- Low literature score (by definition)

A literature-based scoring system would rank GENE_X very low. But GENE_X might interact
directly with 12 Tclin targets in the PPI network. It might be structurally similar to
known drug targets. It might be essential in some cancer cell lines.

The low literature score does not reflect the protein's biological importance — it reflects
the historical accident that no research group chose to study it. This bias systematically
under-ranks potentially important dark genome proteins.

### Why PPR avoids literature bias

Personalized PageRank is computed entirely from the **structural topology of the PPI
network**. It does not consult:
- Publication counts
- Number of citations
- Database coverage

The PPI network edges come from experimental measurements (co-immunoprecipitation, yeast
two-hybrid, mass spectrometry) and from genomic context (which genes are often found near
each other across multiple genomes). These measurements do not require that a protein has
been extensively studied in a disease context.

A Tdark protein that physically binds 10 Tclin proteins will receive a high PPR score
*regardless of how many PubMed papers exist about it*. The network structure speaks for
itself.

This is why PPR is more powerful for discovering novel targets than literature-based
approaches. It uses a different and largely orthogonal source of information.

### The practical upshot

The combination of PPR (network topology) and evidence score (direct measurements) gives
the most complete picture:

- **PPR says:** "This protein is structurally positioned near known drug targets." This
  is valuable even for dark genome proteins with no direct experimental data.
- **Evidence says:** "This protein has direct experimental validation — genetic links to
  disease, existing drugs, essential in cancer cells." This confirms what PPR implies.

A protein with both high PPR and high evidence score is a confident prioritization.
A protein with high PPR but zero evidence is an intriguing hypothesis worth investigating.
A protein with zero PPR but high evidence (rare, but possible for isolated therapeutic
targets) is still a valid target — it simply does not benefit from network proximity.

> **For the full mathematical treatment of PPR and all related algorithms, see
> `docs/THEORY_AND_CONCEPTS.md`, which covers these topics in rigorous depth.**

---

## 13. Concept Map

```
        ┌──────────────────────────────────────────────────────────────┐
        │                     AGENT4TARGET                             │
        │                                                              │
        │   External Databases          Internal Databases             │
        │   ─────────────────          ──────────────────             │
        │   Open Targets ────────────► Neo4j                          │
        │   STRING        ────────────► (Gene, Drug, Disease,         │
        │   DGIdb         ────────────►  Pathway, CellLine nodes)     │
        │   PHAROS        ────────────► + 1M PPI edges                │
        │   DepMap        ──► cache ──►                               │
        │                    (Redis)   ChromaDB (future)               │
        │                              RedisCache (TTL)                │
        │                                                              │
        │   LangGraph Pipeline                                         │
        │   ────────────────────────────────────────────────          │
        │   Collect → Normalize → Score → Explain                      │
        │        │         │        │         │                        │
        │        ↓         ↓        ↓         ↓                        │
        │   evidence_raw  bundle  scores    report                     │
        │                                                              │
        │   Scoring Engine (deterministic)                             │
        │   ────────────────────────────────────────────────          │
        │   PPR (Neo4j GDS, seeded on Tclin) ── 50% ──►              │
        │                                              Final           │
        │   Evidence Weights (DrugnomeAI-derived)─ 50% ──► Score     │
        │   PPI(40%) + Disease(25%) + Drug(20%)                       │
        │   + DepMap(10%) + Lit(5%)                                   │
        │                                                              │
        │   Output: TargetReport (Pydantic JSON)                       │
        │   {overall, small_molecule, antibody, protac, pagerank}      │
        └──────────────────────────────────────────────────────────────┘
```

---

*This guide covers every component of Agent4Target. For quick-reference per-file API
documentation, see `CODE_REFERENCE.md`. For setup instructions only, see `SETUP.md`.
For the technical architecture deep-dive, see `ARCHITECTURE.md`.*



====================================================================================================

# Part IV — Theory and Concepts
> *Source file: *

---

# Agent4Target — Theory and Concepts

> **Who this is for:** Anyone who wants to understand *why* the system works, not just *how*
> to run it. This document covers the scientific and mathematical foundations in depth, at two
> levels: a plain-English analogy first, then a precise technical explanation.

---

## Table of Contents

1. [Drug Discovery Background](#1-drug-discovery-background)
2. [PHAROS TDL Classification System](#2-pharos-tdl-classification-system)
3. [Graph Theory Fundamentals](#3-graph-theory-fundamentals)
4. [Protein-Protein Interaction Networks](#4-protein-protein-interaction-networks)
5. [PageRank Algorithm](#5-pagerank-algorithm)
6. [Personalized PageRank — the Core Algorithm](#6-personalized-pagerank--the-core-algorithm)
7. [Neo4j and the Knowledge Graph](#7-neo4j-and-the-knowledge-graph)
8. [Evidence-Based Scoring — DrugnomeAI Weights](#8-evidence-based-scoring--drugnomeai-weights)
9. [Drug Modality Profiles](#9-drug-modality-profiles)
10. [LangGraph and the Agent Pipeline](#10-langgraph-and-the-agent-pipeline)
11. [Redis Caching Strategy](#11-redis-caching-strategy)
12. [Benchmarking and Validation](#12-benchmarking-and-validation)

---

## 1. Drug Discovery Background

### The drug discovery pipeline

Bringing a new medicine to patients is a multi-decade process divided into well-defined stages:

```
Target ID → Hit ID → Lead Optimization → Drug Candidate → Clinical Trials → Market
(2–5 yrs)  (1 yr)    (2–3 yrs)           (1–2 yrs)         (8–15 yrs)
                                                             Phase I / II / III
```

Each stage involves progressively more expensive experiments, regulatory filings, and larger
patient populations. The total cost of bringing a successful drug to market is estimated at
**$1–2 billion USD**, mostly because of the failures along the way.

**Target identification** is the very first step: choosing which human protein (or gene) to
attack with a drug. Everything downstream depends on this choice. If you pick the wrong target
— one that turns out not to be critical in the disease, or that cannot be safely drugged — the
program fails years and hundreds of millions of dollars later.

### Why target selection is the #1 cause of drug failure

The statistics are stark:

- Roughly **90% of drugs that enter Phase I clinical trials never reach patients**.
- The most common reason for Phase II and Phase III failure is **lack of efficacy** — the drug
  hits its target but the target was not actually important enough in the disease to produce
  a clinical benefit.
- This is a target selection failure, not a chemistry failure.

The implication: if we could reliably predict which targets are most likely to yield effective
drugs *before* we commit to a decade of development, we could cut the failure rate dramatically.

> **Key insight:** Target identification is the highest-leverage decision in drug discovery.
> A computational tool that improves this decision by even 10–20% could save billions of
> dollars and years of patient waiting time.

### What makes a protein a good drug target

Four criteria are widely used in the field:

| Criterion | Question | Why It Matters |
|---|---|---|
| **Disease relevance** | Is disrupting this protein causally linked to the disease? | Genetic association, GWAS hits, loss-of-function mutations |
| **Specificity** | Can you modulate this protein without harming normal tissue? | Selective essentiality in cancer; restricted expression |
| **Druggability** | Does the protein have a physical site where a drug can bind? | Enzyme active sites, receptor binding pockets, allosteric sites |
| **Chemical tractability** | Has anyone already made a chemical that modulates this protein? | Existing tool compounds reduce risk |

A protein scoring well on all four criteria is a high-confidence drug target. Agent4Target
scores each criterion quantitatively and combines them into a single interpretable score.

### The druggable genome

The human genome contains approximately **20,000 protein-coding genes**. Yet:

- Only about **610 genes** (called "Tclin") have an FDA- or EMA-approved drug.
- About **2,500 genes** have a known bioactive chemical ligand but no approved drug.
- About **5,200 genes** are virtually unstudied — the "dark genome."

This means roughly **25% of all human proteins have almost no published research** about them.
Many of these dark genes may be excellent drug targets — we simply haven't looked.

> **The opportunity:** The dark genome is not dark because those proteins are unimportant.
> It is dark because research has historically been concentrated on a small set of
> well-funded targets (kinases, GPCRs, nuclear receptors). Network analysis can identify
> dark genes that sit in important biological neighborhoods, giving them a justified
> head start in the prioritization queue.

### Why computational tools are needed

Manual literature review of 20,000 genes is impossible in a reasonable timeframe. Moreover,
literature is biased: well-studied genes accumulate more papers, which makes them appear
more important, which attracts more research — a self-reinforcing cycle that excludes the
dark genome entirely. Computational tools that use network structure instead of publication
counts can break this cycle.

---

## 2. PHAROS TDL Classification System

### What PHAROS is

**PHAROS** is the web interface for the **Illuminating the Druggable Genome (IDG)** program,
a major NIH Common Fund initiative started in 2014 with the explicit goal of mapping the
poorly studied parts of the human genome. PHAROS aggregates data from dozens of databases —
ChEMBL, UniProt, PubMed, DrugCentral, GTEx, and many more — into a single unified resource.

One of PHAROS's most important contributions is the **Target Development Level (TDL)** system:
a classification of every human protein by how well characterized it is as a potential drug
target. This classification forms the backbone of Agent4Target's scoring system.

### The four TDL tiers explained

#### Tclin (Tier 1) — Clinically Validated Targets

**Plain English:** These proteins have an approved drug that works on them. The FDA or EMA has
reviewed the evidence and agreed the drug is safe and effective.

**Technical definition:** Proteins for which at least one FDA- or EMA-approved drug has a
mechanism of action involving direct modulation of the protein's activity (agonism, antagonism,
inhibition, activation, etc.).

**Numbers:** Approximately 610 genes (~3% of the proteome).

**Examples:** EGFR (erlotinib, gefitinib, osimertinib), BRAF (vemurafenib), BCR-ABL (imatinib),
VEGFR2 (bevacizumab indirectly; ramucirumab directly), HER2/ERBB2 (trastuzumab), PCSK9 (evolocumab).

**Role in Agent4Target:** Tclin genes are our **ground truth positive labels** (for benchmarking)
and our **PPR seed nodes** (for the scoring algorithm). They represent the gold standard of
what a drug target looks like.

#### Tchem (Tier 2) — Chemically Active Targets

**Plain English:** These proteins have a known drug-like chemical that affects them in a lab,
but nobody has yet turned that chemical into an approved medicine.

**Technical definition:** Proteins with at least one high-quality chemical ligand meeting
activity thresholds (typically Ki or IC50 ≤ 30 nM, or equivalent selectivity cutoffs for
specific assay types). No approved drug.

**Numbers:** Approximately 2,500 genes (~12% of the proteome).

**Significance:** Tchem genes represent the "warm" pipeline: chemistry has been done, the
protein can be modulated, and some programs may be in pre-clinical or early clinical stages.

#### Tbio (Tier 3) — Biologically Characterized Targets

**Plain English:** We know what these proteins do biologically — there are experiments in
cells or mice, expression data, maybe disease associations — but nobody has made a drug-like
compound for them yet.

**Technical definition:** Proteins with biological data (expression studies, knockdown phenotypes,
model organism genetics, disease-linked variants) but no chemical tool compounds meeting Tchem
activity thresholds.

**Numbers:** Approximately 11,800 genes (~59% of the proteome).

**Significance:** Tbio genes are the largest tier. Many are well-studied biologically but
have proven difficult to drug (e.g., transcription factors, protein-protein interaction sites).
PROTACs (degrader drugs) are expanding the drugable space here.

#### Tdark (Tier 4) — Unstudied Targets

**Plain English:** These proteins are almost completely unknown. Virtually no research has
been published about them in recent years.

**Technical definition:** Proteins with fewer than three PubMed papers since 2012 (by IDG
program criteria) and no data in most curated databases.

**Numbers:** Approximately 5,200 genes (~26% of the proteome).

**Significance:** The Tdark category represents potential buried treasure. Some of these
proteins are unstudied because they appear unimportant, but others are simply understudied
due to historical funding patterns. Network analysis using PPR can identify Tdark genes
that sit in important PPI neighborhoods — these are high-priority candidates for the
"Illuminating the Druggable Genome" mission.

### TDL numbers at a glance

| TDL | Count (approx) | % of Proteome | Meaning |
|---|---|---|---|
| Tclin | ~610 | ~3% | Has approved drug |
| Tchem | ~2,500 | ~12% | Has chemical ligand |
| Tbio | ~11,800 | ~59% | Has biological data |
| Tdark | ~5,200 | ~26% | Virtually unstudied |
| **Total** | **~20,000** | **100%** | All human proteins |

### Why Tclin is used as ground truth

When we want to measure whether our scoring system works, we need a set of "correct answers."
Tclin genes are the best available ground truth because:

1. They have survived the most rigorous validation process ever applied to drug targets:
   multi-phase clinical trials, regulatory review, and post-market surveillance.
2. The ~610 gene count is large enough for statistically meaningful evaluation metrics
   (AUC-ROC, precision@K).
3. The same ground truth is used by DrugnomeAI, enabling direct performance comparison.

### Why Tdark genes represent opportunity

The existence of 5,200 virtually unstudied proteins in the human genome is not a sign that
these proteins are biologically unimportant. Research attention is shaped by historical
funding, the availability of model systems, and the preferences of the scientific community.
Many Tdark genes are expressed in disease-relevant tissues, are part of important biological
pathways, and interact with well-known drug targets in the PPI network.

Agent4Target can identify Tdark genes with high PPR scores — genes that are topologically
close to Tclin targets in the protein interaction network even though nobody has studied them
directly. These are high-priority candidates for exploratory drug discovery programs.

---

## 3. Graph Theory Fundamentals

### What a graph is

**Plain English:** Imagine a map of cities (dots) connected by roads (lines). A **graph** is
any such structure — a collection of things and the connections between them.

**Technical definition:** A **graph** G = (V, E) consists of:
- **V** = set of vertices (also called nodes) — the "things"
- **E** = set of edges (also called links) — the "connections" between pairs of things

Graphs are one of the most universal structures in mathematics because almost any real-world
system can be modeled as one: the internet (web pages connected by hyperlinks), social networks
(people connected by friendships), metabolic networks (chemicals connected by reactions), and
of course protein interaction networks (proteins connected by physical binding).

### Directed vs undirected edges

An edge can have a **direction** (an arrow: A → B) or be **undirected** (a line: A — B).

| Edge Type | Symbol | Example | Meaning |
|---|---|---|---|
| **Directed** | A → B | Gene A activates Gene B | The relationship goes one way |
| **Undirected** | A — B | Protein A physically binds Protein B | The relationship is symmetric |

**In Agent4Target:**
- **PPI edges** (INTERACTS_WITH) are **undirected** — if protein A physically binds protein B,
  then protein B also physically binds protein A. Physical contact is symmetric.
- **Drug-target edges** (TARGETS) are **directed** — a drug targets a gene, not the reverse.
- **Disease-gene edges** (ASSOCIATED_WITH) are **directed** — a disease is associated with a
  gene causally.

The Neo4j GDS PPR algorithm runs on the PPI graph with `orientation: 'UNDIRECTED'`, which
means each PPI edge is treated as if it points in both directions simultaneously.

### Weighted edges

**Plain English:** Some roads are better than others — wider, faster, more reliable. Similarly,
some connections between proteins are more confident than others.

**Technical definition:** A **weighted graph** assigns a numerical weight w(e) to each edge.
In Agent4Target, PPI edges carry a `confidence` property (0.0 to 1.0) derived from STRING's
combined score. During PPR, high-confidence edges carry more "flow" than low-confidence ones.

**Why this matters:** EGFR is highly confident to interact with ERBB2 (confidence ≈ 0.97,
experimentally confirmed). This is treated differently from a low-confidence co-expression
hint. The weighted graph is more biologically realistic.

### Graph density, connectivity, and hubs

**Graph density** = fraction of all possible edges that actually exist. A fully connected
network of 20,000 proteins would have 200 million edges; the actual PPI network has about 1
million high-confidence edges, so it is sparse (~0.5% density).

**Connectivity** = whether the graph hangs together as one piece or fragments into isolated
sub-networks. The human PPI network has a **giant connected component** containing most
proteins, with a small fraction of proteins isolated from the main network.

**Hub proteins** are nodes with unusually high numbers of connections (**high degree**). In
the human PPI network, a small number of proteins (like TP53, EGFR, BRCA1, HSP90AA1) interact
with hundreds of other proteins, while most proteins interact with only a few. This is the
"scale-free" property described in Section 4.

### Biological networks as graphs

The protein interaction network is one of many biological systems that can be modeled as graphs:

| Network Type | Nodes | Edges |
|---|---|---|
| Protein-protein interaction (PPI) | Proteins | Physical binding |
| Gene regulatory | Genes/TFs | Transcription factor regulation |
| Metabolic | Metabolites | Enzymatic reactions |
| Signaling pathway | Proteins | Activation/inhibition |
| Drug-target | Drugs + Genes | Pharmacological interaction |

Agent4Target's Neo4j knowledge graph is a **heterogeneous graph** — it contains multiple node
types (Gene, Drug, Disease, Pathway, CellLine) and multiple edge types (INTERACTS_WITH, TARGETS,
ASSOCIATED_WITH, MEMBER_OF, ESSENTIAL_IN).

### Why graphs capture biological reality better than tables

A relational database table can store protein properties (name, sequence, expression level).
But it cannot efficiently answer questions like: *"Find all proteins within 2 hops of EGFR
that are involved in any cancer-linked pathway and have at least one approved drug."*

A graph can answer this in a single traversal. The query engine follows edges rather than
scanning all rows. This is not just faster; it is also structurally more honest — biological
relationships are inherently relational, not tabular.

> **The database choice is a scientific choice.** Using Neo4j instead of PostgreSQL is not
> just an engineering preference; it is a statement that the biological questions we want to
> ask are fundamentally about paths and connections, not about rows and joins.

---

## 4. Protein-Protein Interaction (PPI) Networks

### What a PPI is

**Plain English:** Inside every cell, proteins are constantly bumping into each other, some
just passing by, others locking together temporarily to perform a shared task. A
**protein-protein interaction (PPI)** is a stable, specific physical contact between two
proteins that has a biological consequence — a signaling event, an enzymatic reaction, a
structural assembly.

**Technical definition:** A PPI is a direct physical interaction between the polypeptide chains
of two proteins, resulting in a stable or transient complex with defined binding affinity
(Kd typically < 10 µM for physiologically relevant interactions).

### How PPIs are measured experimentally

Multiple experimental methods detect PPIs, each with different strengths and biases:

| Method | Abbreviation | Principle | Bias |
|---|---|---|---|
| Yeast two-hybrid | Y2H | Reconstitutes a transcription factor when two proteins bind | High false positives; binary only |
| Co-immunoprecipitation | Co-IP | Pulls down one protein with antibody, checks what comes with it | Captures complexes, not always direct |
| Affinity purification-MS | AP-MS | Pulls down protein + all partners, identifies by mass spec | Gold standard; catches transient interactions |
| Proximity ligation | BioID/APEX | Labels nearby proteins with biotin; identifies by MS | Proximity, not direct contact |
| X-ray crystallography | — | Solves 3D structure of protein complex | Definitive; very labor-intensive |
| Protein fragment complementation | PCA | Fluorescent reporter only activates when two proteins touch | In-cell imaging; quantitative |

The STRING database aggregates all of these methods (plus computational predictions) into
a single confidence score.

### STRING database: the gold standard PPI resource

**STRING** (Search Tool for the Retrieval of Interacting Genes/Proteins) is the largest and
most widely used PPI database in the world. For Agent4Target, it is the source of all PPI
edges loaded into the knowledge graph.

STRING aggregates PPI evidence from six channels:

1. **Experimental data** — direct experimental measurements from the methods above
2. **Curated databases** — manually curated interactions from MINT, DIP, IntAct, BioGRID
3. **Co-expression** — genes whose mRNA levels correlate across thousands of experiments
4. **Text mining** — automated extraction from PubMed abstracts (proteins mentioned together)
5. **Genomic context** — conservation of gene order or fusion across species
6. **Protein homology** — interaction transferred from a related species by orthology

### STRING combined score (0–1000)

Each PPI in STRING gets a **combined score** from 0 to 1000, computed by a probabilistic
model that integrates all six evidence channels. Higher scores mean more sources of evidence
agree that the interaction exists.

Agent4Target divides this by 1000 to get a `confidence` value in [0, 1]:

| STRING Range | Confidence | Interpretation |
|---|---|---|
| < 400 | < 0.40 | Low confidence — filtered out by Agent4Target |
| 400–700 | 0.40–0.70 | Medium confidence — indirect or weaker evidence |
| 700–900 | 0.70–0.90 | High confidence — multiple sources agree |
| > 900 | > 0.90 | Very high confidence — experimentally confirmed |

**Why filter at 400?** The `string_min_score = 400` threshold in `config/settings.py` removes
the most speculative predictions. Using all STRING interactions would add millions of very
low-confidence edges that would dilute the signal from the known, well-validated interactions.

### The human PPI network at scale

The full human PPI network at confidence ≥ 400 contains:
- ~20,000 protein nodes (one for each human protein-coding gene)
- ~1,000,000 interaction edges

Agent4Target loads approximately this many edges into Neo4j during the `build-kg` step.

### Scale-free network property

The degree distribution of the human PPI network follows a **power law**: most proteins have
only a few interaction partners (degree 1–5), while a small number of "hub" proteins interact
with dozens or hundreds of partners.

```
# Approximate degree distribution
degree 1–5:   ~60% of proteins
degree 6–20:  ~25% of proteins
degree 21–50: ~10% of proteins
degree > 50:  ~5% of proteins (the hubs)
```

Examples of hub proteins: TP53 (~300 known interactions), EGFR (~47 in STRING at threshold 400),
HSP90AA1 (>100), BRCA1 (>150).

This power-law (scale-free) property is not random — it reflects that proteins that evolved
early to perform central cellular functions accumulated interaction partners over evolutionary
time. Hub proteins tend to be essential (cells die when they are knocked out) and tend to be
better drug targets.

### Why hub connectivity predicts druggability (#1 feature in DrugnomeAI)

The DrugnomeAI study (Raies et al. 2022) applied **Boruta feature selection** to 324 features
derived from 15 databases and found that **PPI network features were the most important
predictors of druggability**, ranked #1 overall.

Specifically: the fraction of a protein's direct PPI neighbors that are known drug targets
(Tclin genes) was the single strongest predictor. The intuition is:

> If a protein physically binds to 5 proteins that already have approved drugs, it is very
> likely that the protein itself participates in the same biological processes, is
> structurally similar in accessibility, and faces similar regulatory constraints — making
> it a plausible drug target even without direct experimental validation.

This network proximity effect extends beyond 1-hop neighbors. Proteins 2 or 3 hops from a
cluster of Tclin targets also show elevated druggability. Personalized PageRank (Section 6)
captures this multi-hop effect in a single computation.

### Concrete example: EGFR's neighborhood

EGFR (Epidermal Growth Factor Receptor) physically interacts with approximately 47 proteins
at STRING confidence ≥ 400. Among those 47, several are Tclin drug targets themselves:

- **ERBB2** (HER2) — trastuzumab, pertuzumab, lapatinib
- **ERBB3** — targeted by neratinib
- **MET** — crizotinib, cabozantinib
- **PIK3CA** — (downstream; alpelisib)
- **SRC** — dasatinib (broadly)
- **GRB2** — involved in KRAS signaling

Approximately 8 of EGFR's 47 direct neighbors are Tclin, giving a Tclin fraction of ~0.17.
This is substantially higher than the genome-wide average, which is part of why EGFR scores
highly on the PPI evidence component.

---

## 5. PageRank Algorithm

### Origin and motivation

**PageRank** was developed by Larry Page and Sergey Brin (the founders of Google) in 1998
as the core algorithm for ranking web pages. The key insight was that not all links are equal:
a link from the New York Times carries more "authority" than a link from an obscure personal
blog. A page that many authoritative pages link to is itself more authoritative.

This seemingly simple idea — importance propagates through links — turned out to be one of the
most powerful ideas in the history of information retrieval.

### The random surfer model

**Plain English:** Imagine a person browsing the web randomly. At each page, they either:
- (with probability d = 0.85) click a random link on the current page, or
- (with probability 1-d = 0.15) get bored and jump to a completely random page.

PageRank measures how much time this random surfer spends on each page after a very long time.
Pages that many important pages link to will be visited more often.

**Translating to biology:** Replace "web pages" with "proteins" and "links" with "PPI edges."
A protein that many important proteins (Tclin drug targets) interact with will be visited often
by the random walker — and will therefore receive a high score.

### The mathematical formula

The standard PageRank of node i is:

```
PR(i) = (1 - d) / N  +  d × Σ_{j: j→i}  PR(j) / L(j)
```

Where:
- `PR(i)` = PageRank score of node i (what we want to compute)
- `d` = damping factor, typically 0.85 (probability of following a link vs. teleporting)
- `N` = total number of nodes in the graph
- `j → i` = all nodes j that have an edge pointing to i (in-neighbors)
- `PR(j)` = PageRank of the in-neighbor j
- `L(j)` = number of outgoing edges from j (out-degree)

The term `PR(j) / L(j)` distributes j's "importance" equally among all of j's out-neighbors.
The sum collects all of this distributed importance arriving at node i.

### Convergence by iteration

PageRank is solved iteratively:

1. **Initialization:** Assign every node the same score: `PR(i) = 1/N`
2. **Iteration:** Apply the formula to update all scores simultaneously
3. **Repeat** until scores stop changing (convergence, typically within 20–50 iterations)
4. **Normalization:** Scale so scores sum to 1 (or, as in Agent4Target, divide by maximum)

**Why 20 iterations is enough:** The algorithm converges exponentially fast. After 20 iterations
with damping factor 0.85, the error per node is typically less than 0.0001, which is
negligible for our purposes. The `PAGERANK_ITERATIONS=20` setting in `.env` controls this.

### Damping factor

The **damping factor** d (set to 0.85 in Agent4Target via `PAGERANK_ALPHA=0.85`) controls the
balance between:
- **d = 1.0**: Pure link following; random walker never teleports; algorithm can get trapped
- **d = 0.0**: Pure random jumping; every node gets equal score; graph structure ignored
- **d = 0.85**: The standard choice; 85% of the time follow links, 15% teleport randomly

The 15% teleportation probability prevents "dangling" nodes (proteins with no outgoing edges)
from draining score from the rest of the network, and it models the realistic biological
scenario that two proteins can influence each other through pathways not captured in the
database.

### Why PageRank works for biological networks

Proteins that are well-connected to other important proteins accumulate high PageRank scores
because "importance flows" through the network. In the human PPI network:

- Hub proteins (TP53, EGFR, HSP90AA1) accumulate high standard PageRank because many proteins
  interact with them.
- Standard PageRank seeds the random teleportation uniformly across all proteins.
- **Personalized** PageRank (Section 6) restricts teleportation to Tclin seeds — which is the
  key modification that makes this relevant to drug target identification.

---

## 6. Personalized PageRank (PPR) — the Core Algorithm

### What makes it "personalized"

Standard PageRank has the random walker teleport to a **uniformly random** node anywhere in
the network. **Personalized PageRank (PPR)** changes this: the random walker teleports only
to a specific set of **seed nodes**.

Think of it as a biased random walk: instead of being equally likely to jump anywhere, the
walker always jumps back to a pre-specified set of starting points. This "personalizes" the
importance measure to be relative to those seeds.

> **Analogy:** Standard PageRank asks "which proteins are universally important in the PPI
> network?" Personalized PageRank asks "which proteins are most important *from the perspective
> of the known drug targets*?" This second question is exactly what we need for drug target
> identification.

### The mathematical formula

The PPR score of node i, given seed set S, is:

```
PPR(i | S) = (1 - d) / |S| × [i ∈ S]  +  d × Σ_{j: j→i}  PPR(j | S) / L(j)
```

Where:
- `PPR(i | S)` = Personalized PageRank of node i given seeds S
- `d` = damping factor (0.85 in our config)
- `|S|` = size of the seed set (number of Tclin genes, ~610)
- `[i ∈ S]` = 1 if i is a seed node (Tclin gene), 0 otherwise
- All other terms as in standard PageRank

**The key difference from standard PageRank:**
- Standard PR: teleportation target = uniformly random node from all ~20,000 proteins
- PPR: teleportation target = uniformly random node from the ~610 Tclin genes only

### Biological interpretation

The PPR score of gene X answers: **"If you start random walks from the known drug target
neighborhood and let them diffuse through the PPI network, how often do you visit gene X?"**

A high PPR score means gene X is structurally close to the Tclin "cluster" in the PPI
network — it is frequently visited when starting from known drug targets.

- **Genes with PPR ≈ 1.0:** Very directly connected to multiple Tclin targets; themselves
  likely Tclin or very close to it (e.g., direct partners of EGFR, ERBB2, etc.)
- **Genes with PPR ≈ 0.5:** In the broader neighborhood of drug targets; moderate connectivity
- **Genes with PPR ≈ 0.0:** Far from any Tclin target in the PPI network; likely poorly
  connected to the druggable portion of the proteome

### Why PPR approximates DrugnomeAI's best ML feature without training

DrugnomeAI trained a Gradient Boosting classifier on 324 features. The feature found to be
most important by Boruta selection was **the fraction of PPI neighbors that are Tclin genes**
(the 1-hop Tclin neighbor fraction).

PPR is a **generalization** of this 1-hop measure to all network distances simultaneously:
- 1-hop Tclin neighbors contribute strongly to PPR
- 2-hop Tclin neighbors contribute somewhat (their score flows back)
- 3-hop Tclin neighbors contribute less (further attenuated)
- n-hop neighbors contribute exponentially less

So PPR captures everything the 1-hop feature captures, plus multi-hop information, in a
single mathematical operation run on the entire graph. This is why it is expected to be a
strong predictor even without the 324-feature machine learning pipeline.

### Why the seeds are Tclin genes

The choice of seed nodes is the most important parameter decision in PPR. We choose **Tclin
genes** (genes with approved drugs) because:

1. **Gold standard quality:** Tclin status requires survival through clinical trials and
   regulatory approval — the most stringent validation available.
2. **Size:** ~610 genes is large enough to define a meaningful "drug target neighborhood"
   in the PPI network, but small enough that the signal is discriminative (not diluted
   by including hundreds of uncertain candidates).
3. **Compatibility with benchmarking:** We evaluate our scores against Tclin labels, so
   using Tclin as seeds and ground truth makes the evaluation internally consistent. (Note:
   we are testing whether other Tclin-like genes score highly relative to non-Tclin genes,
   not whether Tclin genes score highly relative to themselves.)
4. **DrugnomeAI alignment:** The same labels are used in the reference paper, enabling
   direct performance comparison.

### Normalization: why divide by max score, not 0.1

After PPR computation, raw scores are unnormalized values that depend on the network size,
seed count, and damping factor. To produce interpretable [0, 1] scores, we normalize:

```
normalized_PPR(i) = raw_PPR(i) / max_over_all_genes(raw_PPR)
```

**Why not divide by a fixed constant like 0.1?**

A fixed normalizer (the old "divide by 0.1" hack mentioned in some intermediate versions)
assumes the maximum possible PPR score is 0.1. But the actual maximum depends on:
- The damping factor (0.85 in our config)
- The number of seeds (~610 Tclin genes)
- The structure of the specific PPI graph loaded

If the KG is built with only a subset of genes (e.g., `--sources string,pharos,dgidb` with
limited coverage), the maximum raw score will be different from a full build. Dividing by
the actual maximum is **self-calibrating**: the top gene always gets exactly 1.0, and all
others are scored relative to that maximum, regardless of graph size or seed count.

**Implementation in `scoring/pagerank.py`:**

```python
# For single-gene scoring:
max_score = _get_max_ppr_score(driver, seed_node_ids, database)
normalized = round(min(raw_score / max_score, 1.0), 6)

# For batch scoring:
all_scores = {r["ensembl_id"]: float(r["score"]) for r in records}
max_score = max(all_scores.values()) if all_scores else 1.0
normalized = {eid: all_scores.get(eid, 0.0) / max_score for eid in ensembl_ids}
```

### Convergence: why 20 iterations is enough

The error after k iterations of PageRank converges as O(d^k), where d is the damping factor
(0.85). After 20 iterations:

```
error ≤ d^20 = 0.85^20 ≈ 0.0388
```

For a network of 20,000 nodes where max score ≈ 1.0, this means per-node errors of at most
~0.04 in absolute terms — acceptable for our 4-decimal-place precision. In practice,
convergence is often faster because the algorithm reaches a fixed point before the iteration
limit.

More iterations (e.g., 50 or 100) would marginally improve accuracy at the cost of runtime.
For the human PPI network at the scale we use, 20 iterations is a well-validated choice.

### Damping factor 0.85: biological interpretation

The damping factor d = 0.85 means:
- 85% of "information flow" stays within the PPI network, following protein interactions
- 15% "teleports" back to the Tclin seed nodes at each step

The 15% teleportation rate to seeds means that every protein in the network is constantly
"reminded" of the starting point. Without this teleportation (d = 1.0), the algorithm would
converge to a score distribution that only reflects local network structure, ignoring the
global Tclin anchoring.

### Detailed example: EGFR PPR calculation

EGFR (ENSG00000146648) is the canonical positive control for this system. Here is why it
scores highly:

1. **Direct Tclin neighbors (1-hop):** ERBB2, MET, and several other direct PPI partners of
   EGFR are Tclin genes. These genes have high PPR scores themselves (they are seeds or
   near seeds). When the random walker is at these proteins, it has a high probability of
   following an edge to EGFR.

2. **Second-order connections (2-hop):** EGFR's neighbors are connected to other Tclin genes
   downstream in signaling cascades (AKT1, PIK3CA, MAPK1). These genes flow score back
   toward EGFR through their shared neighbors.

3. **Dense sub-graph:** The receptor tyrosine kinase family forms a dense sub-graph in the
   PPI network. Multiple Tclin targets (FGFR1, PDGFRA, MET, ERBB2) interact with overlapping
   partners. Genes at the center of this sub-graph, like EGFR, receive score contributions
   from many directions simultaneously.

4. **Teleportation:** EGFR itself is a Tclin gene (erlotinib, gefitinib, osimertinib are
   approved). As a seed node, EGFR receives 15% of teleportation probability distributed
   across all ~610 Tclin seeds, which is 0.15/610 ≈ 0.00025 per iteration.

Result: EGFR's normalized PPR score should be > 0.85 with a fully built KG, reflecting
its central position in the Tclin-dense region of the PPI network.

---

## 7. Neo4j and the Knowledge Graph

### What a knowledge graph is

**Plain English:** A **knowledge graph** is a database that stores not just facts about things,
but also explicit relationships between things. Instead of rows and columns, it stores
entities (nodes) connected by typed relationships (edges), each with their own properties.

**Technical definition:** A knowledge graph is a directed, labeled, property graph where:
- Nodes (entities) carry a **label** (type) and **properties** (key-value attributes)
- Edges (relationships) carry a **type** and **properties**
- The schema is typically flexible (new node types and relationship types can be added)

Agent4Target's knowledge graph contains: Gene, Drug, Disease, Pathway, and CellLine nodes,
connected by INTERACTS_WITH, TARGETS, ASSOCIATED_WITH, MEMBER_OF, and ESSENTIAL_IN edges.

### Why Neo4j over a relational database

For the queries we need to answer, a graph database is more appropriate than a relational
(SQL) database. The fundamental reason is **traversal efficiency**:

| Query Type | Relational DB (SQL) | Neo4j (Graph) |
|---|---|---|
| Find a gene by name | O(log n) — fast | O(log n) — equally fast |
| Find direct PPI neighbors | O(n) table scan or index | O(degree) — instant |
| Find all genes within 2 hops | O(n²) JOIN | O(degree²) — fast |
| Find all paths to Tclin targets | Exponential with depth | Linear traversal |
| PageRank on graph | Not natively supported | Built-in GDS algorithm |

For PPI network analysis, the multi-hop queries are exactly what we need. A 2-hop query
(find all proteins that interact with proteins that interact with EGFR) on 20,000 proteins
and 1M edges is nearly instantaneous in Neo4j because the engine follows edges directly
rather than performing table joins.

### Neo4j's property graph model

Neo4j implements the **labeled property graph** (LPG) model:

```
(:Gene {
    ensembl_id: "ENSG00000146648",
    symbol: "EGFR",
    pharos_tdl: "Tclin",
    is_membrane: true,
    is_secreted: false
})
        -[:INTERACTS_WITH {confidence: 0.97, source: "string_db"}]->
(:Gene {
    ensembl_id: "ENSG00000141736",
    symbol: "ERBB2",
    pharos_tdl: "Tclin"
})
```

- The `:Gene` label allows efficient queries that filter to only gene nodes
- Properties like `ensembl_id` and `pharos_tdl` can be indexed for fast lookup
- The `INTERACTS_WITH` relationship type is distinct from `TARGETS` or `ASSOCIATED_WITH`
- Relationship properties (`confidence`) are attached directly to the edge, not a join table

### Cypher query language

**Cypher** is Neo4j's declarative query language. Its pattern-matching syntax makes graph
traversals readable and expressive. Basic patterns:

```cypher
-- Find EGFR and all its direct PPI neighbors that are Tclin
MATCH (g:Gene {symbol: 'EGFR'})-[:INTERACTS_WITH]-(partner:Gene {pharos_tdl: 'Tclin'})
RETURN partner.symbol, partner.ensembl_id
ORDER BY partner.symbol

-- Find all drugs that target genes within 2 hops of EGFR
MATCH (drug:Drug)-[:TARGETS]->(g:Gene)-[:INTERACTS_WITH*1..2]-(target:Gene {symbol: 'EGFR'})
WHERE drug.approved = true
RETURN DISTINCT drug.name, g.symbol

-- Count gene nodes by TDL
MATCH (g:Gene)
RETURN g.pharos_tdl AS tdl, count(g) AS gene_count
ORDER BY gene_count DESC
```

### APOC library: bulk operations

The **APOC** (Awesome Procedures on Cypher) library extends Neo4j with hundreds of utility
procedures. Agent4Target uses it primarily for efficient bulk loading:

```cypher
-- Bulk MERGE of gene nodes (idempotent — safe to run multiple times)
CALL apoc.periodic.iterate(
    "UNWIND $genes AS g RETURN g",
    "MERGE (n:Gene {ensembl_id: g.ensembl_id})
     SET n.symbol = g.symbol,
         n.pharos_tdl = g.pharos_tdl,
         n.is_membrane = g.is_membrane",
    {batchSize: 1000, params: {genes: $gene_list}}
)
```

APOC's `periodic.iterate` breaks large write operations into batches (default: 1000), which
prevents memory issues and allows progress monitoring during the KG build.

### GDS library: graph algorithms

The **Graph Data Science (GDS)** library brings machine learning and graph algorithms into
Neo4j. Agent4Target uses GDS for Personalized PageRank:

```cypher
-- Step 1: Project the PPI subgraph into GDS in-memory format
CALL gds.graph.project(
    'ppi-graph',             -- name for this projection
    'Gene',                  -- only Gene nodes
    {INTERACTS_WITH: {
        orientation: 'UNDIRECTED',
        properties: ['confidence']
    }}
)

-- Step 2: Stream PPR scores for all genes
CALL gds.pageRank.stream('ppi-graph', {
    sourceNodes: [<Tclin node IDs>],
    maxIterations: 20,
    dampingFactor: 0.85,
    relationshipWeightProperty: 'confidence'
})
YIELD nodeId, score
RETURN gds.util.asNode(nodeId).ensembl_id AS gene, score
ORDER BY score DESC
```

The GDS projection is an **in-memory snapshot** of the graph, separate from the on-disk
Neo4j database. This allows fast algorithm execution without interfering with normal queries.
After batch scoring, `drop_graph_projection()` releases this memory.

### Why MERGE (not CREATE): idempotency

Agent4Target uses `MERGE` for all write operations instead of `CREATE`. `MERGE` means:
- If a node/edge matching the pattern already exists, update its properties
- If it does not exist, create it

This makes the KG build **idempotent**: running `build-kg` twice produces the same result as
running it once. There are no duplicate nodes or duplicate edges even if the build is
interrupted and restarted.

```cypher
-- MERGE example: safe to run multiple times
MERGE (g:Gene {ensembl_id: 'ENSG00000146648'})
SET g.symbol = 'EGFR', g.pharos_tdl = 'Tclin'

-- CREATE example: creates duplicates if run twice
CREATE (g:Gene {ensembl_id: 'ENSG00000146648', symbol: 'EGFR'})
```

### The `.consume()` call: preventing silent failures

Neo4j's Python driver uses **lazy evaluation**: queries sent via `session.run()` are not
necessarily executed until the result is consumed. If a write query returns no rows and
the result is never iterated, the query may silently not execute.

Agent4Target calls `.consume()` on every write operation:

```python
session.run(merge_query, **params).consume()
```

`.consume()` forces immediate execution and returns a `ResultSummary` with counters of
nodes created, properties set, etc. Without this call, bulk write operations could
silently fail — the most dangerous type of failure because it produces no error message.

This is documented as a design principle in `docs/ARCHITECTURE.md`: **`.consume()` discipline.**

---

## 8. Evidence-Based Scoring — DrugnomeAI Weights

### What Boruta feature selection is

**Plain English:** Imagine you have 324 possible clues about whether a protein is druggable.
Some clues are genuinely informative; others are noise. **Boruta** is an algorithm that
automatically finds which clues are genuinely useful and which you should ignore.

**Technical definition:** Boruta is a **random forest wrapper** feature selection method
(Kursa & Rudnicki, 2010). It works by:

1. Creating "shadow" (shuffled) versions of all features — these have no real predictive power
2. Training a random forest on both real and shadow features
3. Iteratively removing features that are less important than the best shadow feature
4. Repeating until only "confirmed important" features remain

This is more conservative and statistically principled than simple correlation-based feature
selection because it accounts for the noise floor — a feature must consistently outperform
random noise to be considered important.

### DrugnomeAI's key finding: PPI is #1

DrugnomeAI applied Boruta to 324 features from 15 databases and found:

1. **#1 group: PPI network features** — particularly, the fraction of direct PPI neighbors
   that are known drug targets (Tclin genes). This feature was consistently the most
   important across all disease-specific and modality-specific models.

2. **#2 group: Disease association features** — GWAS scores, ExWAS scores, genetic evidence.

3. **#3 group: Chemical activity features** — approved drugs, clinical trial compounds.

4. **#4 group: Functional features** — essentiality, pathway membership, expression.

5. **Lower ranked: Literature features** — publication counts, co-mentions. These correlate
   with druggability because well-studied genes have been studied precisely because they are
   important, but they do not add new information once PPI and disease features are included.

Agent4Target's evidence weights directly reflect this Boruta ranking.

### The five evidence components and their weights

#### Component 1: PPI Tclin Fraction (weight: 40%)

**What it is:** Of all proteins that physically interact with the target gene (in STRING at
confidence ≥ 400), what fraction are Tclin genes (approved drug targets)?

**Formula:**
```
ppi_tclin_fraction = count(neighbors where is_known_drug_target == True)
                     / count(all PPI neighbors)
```

**Why 40%:** This is the #1 Boruta-ranked feature type. Neighbors in the PPI network are
the single strongest signal of druggability. If 8 of 47 neighbors are Tclin (EGFR's case),
this is a very strong signal that the central protein is biologically and pharmacologically
important.

**Data source:** STRING database, queried via `sources/string_db.py`.

**Example:** EGFR has ~47 PPI neighbors at confidence ≥ 400. Approximately 8 are Tclin.
PPI Tclin fraction ≈ 8/47 ≈ 0.17. Weighted contribution: 0.40 × 0.17 = 0.068.

#### Component 2: Disease Genetic Association (weight: 25%)

**What it is:** The strongest disease association score from Open Targets, on a [0, 1] scale.
This score aggregates multiple types of genetic evidence: GWAS hits, somatic mutations,
rare variant association studies, functional genomics data.

**Formula:**
```
disease_score = max(association.score for all disease_associations)
              = 0.0 if no associations found
```

**Why 25%:** Genetic evidence linking a gene to a disease provides the strongest causal
argument that the gene is relevant to that disease. Proteins with strong genetic links to
disease have cleared a major biological hurdle in target validation.

**Data source:** Open Targets GraphQL API, queried via `sources/open_targets.py`.

**Example:** EGFR has a disease association score of ~0.95 for lung adenocarcinoma, driven
by somatic activating mutations (exon 19 deletions, L858R) and multiple approved therapies.
Weighted contribution: 0.25 × 0.95 = 0.2375.

#### Component 3: Approved Drug Flag (weight: 20%)

**What it is:** Binary — does at least one FDA- or EMA-approved drug already target this gene?

**Formula:**
```
approved_drug_score = 1.0 if any(drug.approved == True for all drug interactions)
                    = 0.0 otherwise
```

**Why 20%:** An approved drug is direct proof of pharmacological tractability. It means
the protein can be modulated by a drug-like molecule, the drug can reach its target at
therapeutic concentrations, and the drug is safe enough for human use. This is the
highest-quality individual evidence type, but it is binary (zero for all non-Tclin genes
that don't also have approved drugs via a different mechanism).

**Why not higher?** If this were weighted higher, the scoring would essentially recapitulate
the Tclin classification itself rather than identifying novel targets. The purpose of the
scoring is to find promising targets that do not yet have approved drugs, so a 20% weight
on this already-known-positive signal is appropriate.

**Data sources:** Open Targets + DGIdb, queried in parallel and deduplicated by ChEMBL ID.

#### Component 4: DepMap Essentiality (weight: 10%)

**What it is:** A transformed and normalized score derived from DepMap CRISPR gene effect
scores. More negative mean gene effect (more essential) → higher score. A selectivity
bonus applies if the gene is essential in fewer than 20% of cell lines.

**Formula (from `scoring/aggregator.py`):**
```python
raw = -bundle.depmap.gene_effect_mean   # negate: essential (negative) → high raw score
raw = clamp(raw, 0.0, 1.0)             # cap at [0, 1]
if bundle.depmap.is_selective:
    raw = min(raw * 1.2, 1.0)          # 20% bonus for selective targets
depmap_score = raw
```

**Why 10%:** DepMap data is highly informative for oncology targets but less relevant for
non-oncology indications. The 10% weight ensures it contributes meaningfully without
dominating the score for non-cancer diseases.

**Why the selectivity bonus?** A gene that is essential in only 5% of cancer cell lines
(selectively essential) is more therapeutically interesting than one essential in 80% of
cell lines (pan-essential, likely too toxic to target). Pan-essential genes kill all cells
and thus cannot be safely targeted.

**Data source:** DepMap CRISPR screen CSV, loaded by `sources/depmap.py`.

#### Component 5: Literature Mentions (weight: 5%)

**What it is:** A placeholder for future literature integration. Currently returns 0.0 for
all genes.

**Why 5%?** Literature signal is the weakest predictor in Boruta's ranking because it is
heavily biased toward well-studied genes. However, when properly calibrated (e.g., using
citation velocity rather than raw count, or distinguishing mentions in disease-specific
context), it could add marginal signal. Reserved for future implementation.

**Current state:** `lit_score = 0.0` in `scoring/aggregator.py`. The weight is present in
`scoring/weights.py` to maintain the correct normalization (weights sum to 1.0).

### The 50/50 PPR/Evidence split

The final score formula is:

```
final_score = 0.5 × ppr_score + 0.5 × evidence_score
```

The equal split was chosen because each component captures fundamentally different information:

| Component | What It Captures | Blind Spots |
|---|---|---|
| **PPR score (50%)** | Global network position; indirect multi-hop connections; structural topology | Does not use any biological measurements; dark genome proteins may have high PPR just from network position |
| **Evidence score (50%)** | Direct experimental measurements; disease genetics; clinical data | Cannot capture 2nd-order network effects; biased against dark genes with no data |

Neither component alone is sufficient. Their combination is stronger than either alone:
- A gene with high PPR but no direct evidence (Tbio or Tdark) gets a moderate score —
  worth investigating but not a confident call.
- A gene with an approved drug (high evidence) but poor network position gets a moderate
  score — already known, but perhaps in a less connected part of the biological network.
- A gene with both high PPR and strong direct evidence (like EGFR) gets a high combined score.

---

## 9. Drug Modality Profiles

### The three therapeutic modalities

Drug development uses different types of molecules to modulate targets, and not all
molecules can reach all targets. Understanding the physical constraints of each drug type
is essential for determining which targets are accessible.

#### Small molecule drugs

**What they are:** Low-molecular-weight organic compounds (typically < 500 Da) that can
be formulated as pills or injections. They are the most common type of drug (aspirin, ibuprofen,
erlotinib, imatinib, etc.).

**Key property:** Small molecules can cross cell membranes, both the plasma membrane (to enter
the cell) and organelle membranes. This means they can target proteins inside the cell —
enzymes in signaling pathways, transcription factor cofactors, nuclear receptors.

**Target accessibility:** Nearly any protein with a suitable binding pocket can be targeted
by a small molecule — intracellular, membrane, or extracellular.

**Limitation:** Many proteins (e.g., most transcription factors) lack suitable deep pockets for
small molecule binding. These "undruggable" proteins have historically been excluded from
drug discovery despite strong disease relevance.

**Agent4Target weight adjustment:** None. `SMALL_MOLECULE_WEIGHTS = BASE_WEIGHTS` with no
modifications. Small molecules are the default modality.

#### Monoclonal antibodies (mAbs)

**What they are:** Large protein drugs (~150 kDa) that bind to specific molecular targets
with high affinity. Examples: trastuzumab (anti-HER2), pembrolizumab (anti-PD1), bevacizumab
(anti-VEGF).

**Key constraint:** Antibodies are large proteins. They cannot cross the plasma membrane under
normal conditions. This means they can **only target extracellular proteins** — either:
- Proteins on the outer surface of the cell membrane (transmembrane receptors like EGFR, HER2)
- Proteins secreted into the bloodstream or tissue fluid (VEGF, TNFα)

**Target accessibility:** Restricted to membrane/surface proteins and secreted proteins.

**Why is_membrane=True gets a bonus:** If PHAROS classifies a protein as having
transmembrane domains (`is_membrane = True`) or being secreted (`is_secreted = True`),
an antibody can physically reach it. The `surface_protein_bonus = 0.20` in
`ANTIBODY_WEIGHTS` reflects this.

**Why intracellular proteins get a penalty:** An antibody physically cannot reach a protein
inside the cell. Designing a mAb program against an intracellular target without a delivery
strategy is a fundamental mismatch between drug type and biology.

**Agent4Target implementation (from `scoring/aggregator.py`):**
```python
surface_bonus = weights.get("surface_protein_bonus", 0.0)   # 0.20
if bundle.is_membrane or bundle.is_secreted:
    evidence_score = min(evidence_score + surface_bonus * 0.5, 1.0)  # +10% bonus
else:
    evidence_score = max(evidence_score - surface_bonus * 0.3, 0.0)  # -6% penalty
```

#### PROTACs (Proteolysis Targeting Chimeras)

**What they are:** A class of bifunctional small molecules that work as **protein degraders**.
A PROTAC has two binding domains connected by a chemical linker:
- One end binds to the target protein
- The other end binds to an **E3 ubiquitin ligase** (an enzyme in the ubiquitin-proteasome
  system that tags proteins for degradation)

When both ends bind simultaneously, the E3 ligase tags the target protein with ubiquitin,
marking it for destruction by the 26S proteasome.

**Key innovation:** PROTACs can target proteins that were previously "undruggable" by
conventional small molecules — particularly transcription factors and scaffolding proteins
that lack classical enzyme active sites. Since the PROTAC only needs to bind the target
transiently (it is catalytic rather than occupancy-driven), it can work with weaker, shallower
binding sites.

**Why it matters:** Transcription factors (MYC, KRAS, TP53 family members) are among the
most disease-relevant but historically undruggable proteins. PROTACs are beginning to crack
these targets open.

**DrugnomeAI connection:** DrugnomeAI (2022) was the first ML model to specifically predict
PROTAC druggability (as opposed to generic small molecule druggability). Their PROTAC model
identified proteins in the ubiquitin pathway as particularly tractable.

**Why ubiquitin pathway membership gets a bonus:** If a protein is itself a member of the
ubiquitin-proteasome system (`MEMBER_OF` a ubiquitin pathway in Neo4j), it is likely already
regulated by ubiquitination machinery, meaning PROTACs are more likely to achieve efficient
degradation of that protein.

**Agent4Target implementation:**
```python
ub_bonus = weights.get("ubiquitin_pathway_bonus", 0.0)   # 0.10
if is_in_ubiquitin_pathway:
    evidence_score = min(evidence_score + ub_bonus, 1.0)  # +10% bonus
```

### How modality profiles adjust base weights

The complete weight tables from `scoring/weights.py`:

| Evidence Component | Small Molecule | Monoclonal Antibody | PROTAC |
|---|---|---|---|
| PPI Tclin fraction | 0.40 | 0.35 | 0.35 |
| Disease genetic association | 0.25 | 0.20 | 0.22 |
| Approved drug interaction | 0.20 | 0.15 | 0.18 |
| DepMap essentiality | 0.10 | 0.08 | 0.10 |
| Literature mentions | 0.05 | 0.02 | 0.05 |
| Surface protein bonus | — | 0.20 | — |
| Ubiquitin pathway bonus | — | — | 0.10 |

Note that for mAbs, total base weights sum to only 0.80 because 0.20 is reserved for the
surface protein bonus (which is conditionally applied). For PROTACs, base weights sum to
0.90, with 0.10 reserved for the ubiquitin bonus.

---

## 10. LangGraph and the Agent Pipeline

### What LangGraph is

**Plain English:** LangGraph is a library that lets you build AI workflows as a flowchart —
a diagram where boxes are steps (functions) and arrows show what order to do them in. The
special feature is that a shared "notepad" (the state) is passed between steps, and each
step can read anything on the notepad and add its own notes.

**Technical definition:** LangGraph is a framework for building stateful, multi-step AI
workflows as **directed acyclic graphs** (DAGs) or cyclic graphs. It is built on top of
LangChain and provides:

- `StateGraph` — a graph whose nodes are Python functions and edges define execution order
- `TypedDict` state — a shared dict passed through all nodes, with type annotations
- Compilation — the graph is compiled into an executable object before running
- Conditional edges — nodes can route to different downstream nodes based on state values
- Streaming — intermediate state updates can be streamed to the caller

### Why StateGraph over a simple function chain

A simple function chain would be:
```python
evidence_raw = collect(gene)
bundle = normalize(evidence_raw)
scores = score(bundle)
report = explain(bundle, scores)
```

This works for simple cases but becomes harder to maintain as the system grows. LangGraph
provides:

1. **State isolation:** Each node receives the entire state and returns only its additions.
   There are no side effects on shared global variables.
2. **Testability:** Each node is a pure function (state → state update). You can test it
   in isolation with mock state.
3. **Conditional routing:** You can add `add_conditional_edges("score", should_explain)` to
   skip the explainer if the score is below a threshold, without changing the existing nodes.
4. **Checkpointing:** The framework can save state to a database between nodes, allowing
   interrupted runs to resume. (Not yet enabled in Agent4Target but architecturally supported.)
5. **Streaming:** You can stream partial results to a UI as each node completes — important
   for the GUI's spinner behavior.

### The four nodes

#### Node 1: collect_agent (`agents/collector.py`)

**Input state key:** `gene_input` (string)
**Output state key:** `evidence_raw` (dict of raw API responses)

**What it does:**
1. Checks if the gene is already in the Neo4j KG (fast path — avoids API calls)
2. If not in KG, fires all 5 collectors in parallel (ThreadPoolExecutor)
3. Each collector (OpenTargets, STRING, DGIdb, PHAROS, DepMap) returns a dict of raw data
4. All results are merged into `evidence_raw`

**Failure behavior:** If any collector fails (timeout, network error, rate limit), it
contributes an empty dict and appends an error message to `state["errors"]`. The pipeline
continues with whatever data was collected.

#### Node 2: normalize_agent (`agents/normalizer.py`)

**Input state keys:** `gene_input`, `evidence_raw`
**Output state keys:** `gene_ids`, `evidence_bundle`

**What it does:**
1. Resolves the gene identifier (symbol or Ensembl ID) to a canonical set of IDs via
   MyGene.info API (`{symbol, ensembl_id, uniprot_id, entrez_id}`)
2. Parses and deduplicates PPI neighbors (by uppercased gene symbol, keeping highest confidence)
3. Deduplicates drug interactions (by ChEMBL ID, preferring approved entries)
4. Marks each PPI neighbor as `is_known_drug_target=True` if its symbol appears in the Tclin set
5. Constructs and validates an `EvidenceBundle` Pydantic object

**Why normalization matters:** Different data sources use different identifiers (gene symbols
vs Ensembl IDs vs UniProt accessions). MyGene.info resolves all of these to a canonical
Ensembl ID. Without this step, EGFR might appear as "EGFR" in one source and "ERBB1"
(the official HGNC alias) in another, leading to deduplication failures.

#### Node 3: score_agent (`agents/scorer.py`)

**Input state keys:** `evidence_bundle`, plus Neo4j driver from `config["configurable"]`
**Output state keys:** `scores`, `is_in_ubiquitin_pathway`

**What it does:**
1. Calls `run_ppr(ensembl_id, driver, seed_node_ids)` from `scoring/pagerank.py`
2. Checks if the gene is a member of any ubiquitin pathway in Neo4j
3. Calls `compute_all_modality_scores(ppr_score, bundle, is_in_ubiquitin_pathway)` from
   `scoring/aggregator.py`
4. Returns the full scores dict: `{overall, small_molecule, antibody, protac, pagerank}`

**Why Neo4j access is injected via config:** The Neo4j driver is not a global variable. It
is passed via `config["configurable"]["neo4j_driver"]`. This allows unit tests to pass
`driver=None`, in which case `run_ppr` returns 0.0 gracefully — the node still functions
and returns a valid (but lower) score.

#### Node 4: explain_agent (`agents/explainer.py`)

**Input state keys:** `evidence_bundle`, `scores`
**Output state keys:** `report`

**What it does:**
1. If `LLM_API_KEY` is set: calls GPT-4o-mini with a structured prompt containing the
   evidence bundle and scores, asking for a grounded summary
2. If no LLM key (or LLM fails): calls `_fallback_explanation()`, a rule-based generator
   that constructs bullet points directly from the evidence data
3. Assembles the final `TargetReport` Pydantic object from all state fields
4. Returns the report as `state["report"]`

**Grounding constraint:** The LLM system prompt explicitly forbids speculation. The LLM may
only describe what is in the evidence bundle — it cannot say "this gene is probably important
because of X" unless X is a specific data point in the evidence. This prevents hallucination.

### AgentState TypedDict

The shared state dict is defined as a `TypedDict` in `agents/state.py`:

```python
class AgentState(TypedDict, total=False):
    gene_input: str
    gene_ids: dict
    evidence_raw: dict
    evidence_bundle: Optional[EvidenceBundle]
    scores: Optional[dict]
    is_in_ubiquitin_pathway: bool
    report: Optional[TargetReport]
    errors: list[str]
```

**Why TypedDict over a plain dict:**
- Type hints enable IDE autocompletion and catch type errors at development time
- `total=False` means all fields are optional — nodes can be tested with partial state
- Future migration to Pydantic v2 `BaseModel` would be straightforward
- Self-documents what keys exist and what types are expected

### Config injection pattern

Dependencies (Neo4j driver, seed node IDs) are passed via LangGraph's config mechanism:

```python
config = {
    "configurable": {
        "neo4j_driver": driver,
        "seed_node_ids": seed_node_ids,   # pre-fetched once, reused for all genes
    }
}
result = pipeline.invoke({"gene_input": "EGFR", "errors": []}, config=config)
```

**Why pre-fetch seed_node_ids?** The `get_tclin_seed_nodes(driver)` query runs once and
returns ~610 Neo4j internal node IDs. For batch scoring of 1000 genes, this single query
is reused across all 1000 pipeline invocations. Without pre-fetching, the query would run
1000 times unnecessarily.

### Why LangGraph over alternatives

| Approach | Pros | Cons |
|---|---|---|
| Simple function chain | Least code | Not testable, no state, hard to extend |
| LangGraph (chosen) | State management, testable nodes, conditional routing | Extra dependency |
| Celery/task queue | Distributed execution | Far more complex infrastructure |
| Custom async pipeline | Full control | High development cost |

For a project of this scale with a requirement for future extensibility (conditional routing,
parallel branches, human-in-the-loop validation), LangGraph is the correct choice.

---

## 11. Redis Caching Strategy

### Why cache API responses

**Plain English:** Asking the same question to the same website 100 times is wasteful. Once
we know what STRING says about EGFR today, the answer will not change for 24 hours — so
we store the answer locally and skip the network request next time.

The specific reasons caching is important for Agent4Target:

1. **Rate limits:** STRING limits requests to ~10/second. Open Targets limits to ~20/second.
   Without caching, a batch run of 1000 genes would hit these limits immediately.
2. **Latency:** Each API call takes 0.5–5 seconds depending on the source. For 1000 genes × 5
   sources, that is 5000 API calls × ~2 seconds average = ~2.8 hours without caching; with
   caching, subsequent runs complete in minutes.
3. **DepMap CSV:** The DepMap CSV is ~1 GB. We download it once and cache it locally;
   subsequent accesses load from disk.
4. **Reproducibility:** Caching API responses for a fixed TTL ensures that scores computed
   within the same day are based on the same data — important for comparing results.

### Cache key design

```
a4t:evidence:{ensembl_id}:{source}:{YYYY-MM-DD}
```

**Explanation of each component:**

- `a4t:evidence:` — namespace prefix to avoid collisions with other applications using the
  same Redis instance
- `{ensembl_id}` — the canonical gene identifier (e.g., `ENSG00000146648`)
- `{source}` — the data source name (e.g., `open_targets`, `string_db`)
- `{YYYY-MM-DD}` — the current date (e.g., `2024-03-15`)

**Why include the date?** The date makes the cache key change automatically every day.
This means:
- Data collected today is used for all scorings today (consistency)
- Tomorrow, the cache is a miss, and fresh data is fetched (freshness)

Without the date, once EGFR's Open Targets data is cached, it would never be re-fetched —
even if new clinical trials were added to Open Targets months later.

### TTL design

Different data sources have different update frequencies, so different TTLs are appropriate:

| Source | TTL | Rationale |
|---|---|---|
| Open Targets API | 24 hours | New drug approvals can appear; daily updates sufficient |
| STRING API | 24 hours | STRING releases are annual; daily re-fetching is ample |
| DGIdb API | 24 hours | Curated database; infrequent updates |
| PHAROS API | 24 hours | TDL classifications change rarely but data is actively curated |
| DepMap CSV (local) | 7 days | Quarterly releases; weekly rechecks is sufficient |

### Cache-aside pattern

The **cache-aside** pattern (also called lazy-loading) is the standard approach:

```
1. Check cache for key K
2. If HIT: return cached value (skip API call)
3. If MISS: call the external API
4. Store the API response in cache with TTL
5. Return the API response
```

Implemented in `pipeline/cache.py`:
```python
class RedisCache:
    def get(self, ensembl_id: str, source: str) -> dict | None:
        key = self._key(ensembl_id, source)
        raw = self._client.get(key)
        return json.loads(raw) if raw else None

    def set(self, ensembl_id: str, source: str, data: dict) -> None:
        key = self._key(ensembl_id, source)
        ttl = 604800 if source == "depmap" else 86400  # 7d or 24h
        self._client.setex(key, ttl, json.dumps(data))
```

**Graceful degradation:** If Redis is unavailable, the `ping()` check fails and the system
simply does not cache — it fetches fresh data every time. No crash, no data loss; just slower.

---

## 12. Benchmarking and Validation

### Why benchmark against Tclin labels

We need to evaluate whether the scoring system works. The question is: does a high
Agent4Target score actually predict that a gene is a good drug target?

The best available answer to this question uses **Tclin genes as positive labels**. These
are genes with clinically approved drugs — the gold standard of proven drug targets. If our
scoring system is working, it should consistently assign high scores to Tclin genes and lower
scores to Tdark genes.

This is exactly the benchmark that DrugnomeAI uses (Raies et al. 2022), enabling us to
compare our performance to the reference ML system.

### AUC-ROC: the primary metric

**Plain English:** Imagine you line up all ~20,000 human genes in order of their Agent4Target
score (highest to lowest). The AUC-ROC measures how well the Tclin genes cluster at the top
of this ranking vs. being randomly scattered.

**Technical definition:** The **Area Under the Receiver Operating Characteristic Curve**
(AUC-ROC) is defined as:

```
AUC-ROC = P(score(Tclin gene) > score(non-Tclin gene))
```

This is the probability that a randomly chosen Tclin gene scores higher than a randomly
chosen non-Tclin gene.

| AUC-ROC | Interpretation |
|---|---|
| 1.0 | Perfect ranking — all Tclin genes at the top |
| 0.97–0.99 | DrugnomeAI achieves this with 324 features + ML training |
| > 0.80 | Agent4Target target — excellent for a training-free system |
| 0.5 | Random — the system has no predictive power |
| < 0.5 | Worse than random (suggests inverted scoring) |

**Why > 0.80 is the target:** DrugnomeAI achieves 0.97–0.99 using 324 features and
Gradient Boosting. Agent4Target uses only 5 evidence features plus PPR, with no training.
The expected performance gap (~0.17 AUC) is the cost of interpretability, simplicity, and
zero training data. For most practical drug target prioritization tasks, AUC > 0.80 is
excellent — it means the top-ranked genes are substantially enriched for real drug targets.

### Precision@K

**What it measures:** Of the top K genes ranked by Agent4Target score, how many are actually
Tclin (approved drug targets)?

**Example:** If the top 100 genes by score contain 45 Tclin genes:
- Precision@100 = 45/100 = 0.45 (45%)
- The random baseline is 610/20,000 = 3.05%
- So we are 14.8× enriched over random in the top 100

**Why Precision@K matters:** In practice, a drug discovery team cannot investigate all 20,000
genes. They want the top 100 or top 500 candidates. Precision@K directly measures how useful
those short lists are.

The `benchmark/evaluate.py` module computes Precision@100 and Precision@500 by default.

### Pearson and Spearman correlation with DrugnomeAI

`benchmark/compare_drugnomeai.py` loads the DrugnomeAI supplementary CSV (scores for all
~20,000 genes) and computes:

- **Pearson r:** Linear correlation between Agent4Target overall scores and DrugnomeAI scores
- **Spearman r:** Rank correlation (more robust to outliers, appropriate for score comparisons)
- **p-values** for both correlations
- **Jaccard similarity of top-500 gene lists:** fraction of top-500 genes that appear in
  both systems' top-500 lists

A high Spearman correlation would indicate that Agent4Target and DrugnomeAI agree on the
relative ranking of genes, even though their absolute scores differ. A high Jaccard overlap
would indicate that the two systems nominate largely the same genes as top candidates.

### Understanding the expected performance gap

Agent4Target is intentionally a simpler, more interpretable system than DrugnomeAI.
The expected performance characteristics:

| Metric | DrugnomeAI (2022) | Agent4Target (expected) |
|---|---|---|
| AUC-ROC | 0.97–0.99 | > 0.80 |
| Features used | 324 from 15 databases | 5 features + PPR |
| Training required | Yes (Gradient Boosting) | No (computed from graph) |
| Interpretability | Low (ML black box) | High (every point traceable) |
| Update frequency | Periodic re-training | Real-time (re-run PPR after KG update) |
| Modality scores | Yes (small mol, mAb, PROTAC) | Yes |

The ~0.17 AUC gap is the cost of choosing interpretability over raw predictive power.
For a tool that needs to explain its reasoning to scientists (who will then spend months
validating candidates), interpretability is often more important than marginal AUC improvement.

### Determinism as a validation property

Agent4Target has zero randomness in its scoring pipeline:
- PPR is a deterministic algorithm (same graph + same seeds → same scores)
- Evidence weights are fixed constants
- The aggregation formula is deterministic arithmetic

This means that running `python main.py score EGFR` twice should produce identical JSON
output (down to 4 decimal places). This can be verified with:

```bash
python main.py score EGFR > run1.json
python main.py score EGFR > run2.json
diff run1.json run2.json   # should be empty output
```

Determinism is critical for scientific reproducibility: other researchers should be able
to reproduce our scores from the same data, and our scores should not change if we re-run
the same query.

---

## Summary

This document has covered the key theoretical and conceptual foundations of Agent4Target:

1. **Drug discovery context:** Why target selection matters and why computational tools are needed
2. **PHAROS TDL system:** The classification of 20,000 human proteins into Tclin/Tchem/Tbio/Tdark
3. **Graph theory:** The mathematical language for representing biological networks
4. **PPI networks:** How protein interactions are measured, stored in STRING, and why they predict druggability
5. **PageRank:** The random surfer model and why it captures network importance
6. **Personalized PageRank:** The core algorithm that seeds from Tclin genes to score all proteins
7. **Neo4j:** Why a graph database is the right tool and how Cypher + APOC + GDS are used
8. **DrugnomeAI weights:** How Boruta feature selection informed the evidence weight choices
9. **Drug modalities:** Physical constraints of small molecules, mAbs, and PROTACs
10. **LangGraph:** The 4-node pipeline architecture and why it was chosen
11. **Redis caching:** Cache key design, TTL strategy, and graceful degradation
12. **Benchmarking:** AUC-ROC, Precision@K, and comparison with DrugnomeAI

These foundations explain not just what Agent4Target does, but why each design decision was
made and what the scientific basis for the approach is.

---

*For implementation details, see `docs/ARCHITECTURE.md` and `docs/CODE_REFERENCE.md`.*
*For running the system, see `docs/SETUP.md`.*
*For the scoring formula with worked examples, see `docs/SCORING_EXPLAINED.md`.*



====================================================================================================

# Part V — Technical Architecture
> *Source file: *

---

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



====================================================================================================

# Part VI — Data Sources
> *Source file: *

---

# Agent4Target — Data Sources Deep Dive

> Detailed guide to every external database used, what it contains, why we use it,
> what we query, and how to interpret the data it returns.

---

## Overview

Agent4Target integrates five independent scientific databases. Each answers a fundamentally
different question about a gene:

| Source | Core Question | Data Type | Access |
|---|---|---|---|
| Open Targets | "Is this gene linked to disease, and are there drugs?" | Graph associations | GraphQL API |
| STRING | "Which proteins does this one physically interact with?" | Protein interactions | REST API |
| DGIdb | "What drugs target this gene (curated)?" | Drug interactions | Python library |
| PHAROS | "How well-known is this target? Where in the cell is it?" | Target classification | GraphQL API |
| DepMap | "Does cancer depend on this gene to survive?" | CRISPR screens | CSV download |

Using five independent sources instead of one is essential because:
- No single database has complete coverage of all genes
- Sources cross-validate each other (drug in Open Targets confirmed by DGIdb = higher confidence)
- Different evidence types (genetic vs. chemical vs. functional) are complementary

---

## Source 1: Open Targets Platform

### What Is Open Targets?

Open Targets is a public-private partnership between EMBL-EBI, Wellcome Sanger Institute,
GSK, Biogen, and others. It systematically maps the connections between **genes (targets)**
and **diseases** by aggregating evidence from dozens of sub-sources including:

- GWAS Catalog (genome-wide association studies)
- ClinVar (genetic variants linked to disease)
- ChEMBL (drug database)
- UniProt (protein database)
- Cancer Gene Census (Sanger)
- PheWAS studies

### Why We Use It

Open Targets is the gold standard for target-disease associations in pharmaceutical research.
The association scores are carefully calibrated and combine multiple types of genetic evidence.
A score of 0.90 means very strong, replicated genetic evidence linking a gene to a disease.

### What We Query

**GraphQL query fields:**
```graphql
target(ensemblId: $ensemblId) {
  knownDrugs(size: 50) { ... }       # drugs + approval phase
  associatedDiseases(size: 20) { ... } # diseases + scores + evidence types
  tractability { ... }                 # is the protein druggable?
}
```

**Disease association score:** A number from 0 to 1 aggregated from multiple evidence
types. We use this as the `disease_genetic_association` feature in scoring.

**Tractability:** Open Targets rates tractability for small molecules and antibodies
separately. We store this as supporting evidence.

**Drug approval phase:**
- Phase 4 = approved (we set `approved=True`)
- Phase 1–3 = clinical trials (we set `approved=False`)

### Data Volume per Gene
- Up to 20 disease associations (we request top 20 by score)
- Up to 50 drug interactions

### API Limits

The API is free and has generous rate limits (~20 requests/second). We set
`OPENTARGETS_RATE_LIMIT=20` in settings.

### Common Issues

- Gene not found: returns `{"target": null}` — handled gracefully (empty lists)
- Network timeout: retried 3 times with exponential backoff

---

## Source 2: STRING Database

### What Is STRING?

STRING (Search Tool for the Retrieval of Interacting Genes/Proteins) is the largest
database of **protein-protein interactions** (PPIs) in the world. It covers >67 million
proteins across >5000 species and contains >3.8 billion interactions.

For human proteins (~20,000), STRING aggregates PPI evidence from:
- **Experimental data** — co-immunoprecipitation, yeast two-hybrid, etc.
- **Curated databases** — IntAct, DIP, MINT, BioGRID
- **Co-expression** — genes whose expression levels correlate across experiments
- **Text mining** — proteins mentioned in the same sentence in papers
- **Genomic context** — genes near each other in multiple genomes
- **Protein homology** — interactions in related species transferred by homology

### Why STRING Is #1 in Drug Target Prediction

The DrugnomeAI paper found that **PPI network features are the strongest predictor of
druggability** — more important than disease associations, chemical similarity, or any
other feature type. Specifically, the number of known drug targets in a protein's
immediate neighborhood is the top feature.

The intuition: if a protein physically interacts with 5 proteins that already have approved
drugs, it is very likely that it also participates in the same biological processes, and
therefore is also potentially druggable.

### What We Query

```
GET https://string-db.org/api/json/interaction_partners
Parameters:
  identifiers = GENE_SYMBOL
  species = 9606   (human)
  limit = 50       (top 50 interaction partners)
  min_score = 400  (only high-confidence interactions)
```

### The Combined Score

STRING's **combined score** (0–1000) integrates all evidence types using a probabilistic
model. We divide by 1000 to get a 0–1 confidence value stored in `PPINeighbor.confidence`.

Score interpretation:
- < 0.40: low confidence
- 0.40–0.70: medium confidence
- 0.70–0.90: high confidence
- > 0.90: very high confidence (e.g., experimentally confirmed direct interaction)

### The `is_known_drug_target` Flag

We mark each PPI neighbor as `is_known_drug_target=True` if its gene symbol is in our
Tclin symbol set (from PHAROS). This is the key feature used in scoring:
`tclin_neighbor_fraction = count(is_known_drug_target=True) / total_neighbors`

### API Limits

STRING rate limits to ~10 requests/second for the JSON API. We set `STRING_RATE_LIMIT=10`.

---

## Source 3: DGIdb (Drug-Gene Interaction Database)

### What Is DGIdb?

DGIdb (dgidb.org) is a curated resource that consolidates drug-gene interaction
information from >30 trusted databases including:

- PharmGKB, DrugBank, TTD (Therapeutic Target Database)
- CIVIC (Clinical Interpretation of Variants in Cancer)
- ChEMBL, Guide to Pharmacology
- FDA drug labels

### Why We Include DGIdb Alongside Open Targets

Open Targets and DGIdb have different coverage:
- Open Targets focuses on drugs with clinical trial data
- DGIdb includes more pre-clinical compounds and a richer interaction type vocabulary

Together they provide more complete drug interaction coverage than either alone.

### What We Query

```python
from dgipy import get_drug_gene_interactions
df = get_drug_gene_interactions(genes=[gene_symbol])
```

The `dgipy` library handles the GraphQL API call and returns a pandas DataFrame.

### Key Fields

| DGIdb field | Our field | Notes |
|---|---|---|
| `drug_name` | `drug_name` | Normalized drug name |
| `drug_concept_id` | `drug_chembl_id` | ChEMBL ID when available |
| `interaction_types` | `interaction_type` | e.g., "inhibitor", "activator" |
| `drug_approved` | `approved` | FDA approval status |

### Deduplication

Both Open Targets and DGIdb may report the same drug for the same gene. The normalizer
deduplicates by `drug_chembl_id`, preferring entries marked `approved=True`.

---

## Source 4: PHAROS

### What Is PHAROS?

PHAROS is the web interface for the **Illuminating the Druggable Genome (IDG)** program,
funded by the NIH Common Fund. It aggregates data on all ~20,000 human proteins and
classifies them by how well-studied they are as potential drug targets.

### The TDL Classification System

PHAROS assigns every human protein one of four **Target Development Level (TDL)** values:

**Tclin (Clinically Studied)**
- Has an FDA- or EMA-approved drug that directly modulates the target
- ~610 genes
- These are our **ground truth positive labels** and our **PPR seed nodes**
- Examples: EGFR, BRAF, HER2, BCR-ABL, VEGFR2

**Tchem (Chemical Activity)**
- Has at least one high-quality chemical ligand (Ki or IC50 < 30nM, or satisfying other activity thresholds)
- But no approved drug yet
- ~2,400 genes

**Tbio (Biological Activity)**
- Has biological data (expression, knockdowns, mouse models) but no chemical tool compounds
- ~8,000 genes

**Tdark (Unknown Function)**
- Little or no information in any database
- ~5,200 genes — these are the "dark genome"

### Why TDL Matters for Scoring

We use Tclin as ground truth because:
1. These genes have survived the most demanding validation process possible (clinical trials + regulatory approval)
2. The list (~610 genes) is large enough to be statistically meaningful but small enough to be a meaningful signal
3. The DrugnomeAI paper used the same labels for benchmarking

### What We Query

```graphql
query TargetDetails($sym: String!) {
  target(q: {sym: $sym}) {
    tdl           # "Tclin", "Tchem", "Tbio", "Tdark"
    fam           # protein family
    ligands(isdrug: true) { ... }
    properties { type, value }  # includes cellular location
  }
}
```

### Cellular Location Parsing

We parse PHAROS `properties` for location hints:
- If any property contains "membrane" or "transmembrane" → `is_membrane = True`
- If any property contains "secreted" → `is_secreted = True`

This determines the antibody modality bonus/penalty in scoring.

---

## Source 5: DepMap (Cancer Dependency Map)

### What Is DepMap?

The Cancer Dependency Map (depmap.org) is a large-scale project at the Broad Institute
that uses **CRISPR-Cas9 gene knockout screens** to systematically identify which genes
each cancer cell line depends on for survival.

In a CRISPR screen:
1. ~20,000 guide RNAs (one per gene) are introduced into cancer cells
2. Each guide RNA knocks out one gene
3. After several weeks, we count how many cells survive without each gene
4. Cells that die when a gene is knocked out indicate **dependency** on that gene

### The Chronos Algorithm

DepMap uses the **Chronos** algorithm to compute gene effect scores from CRISPR data.
Chronos accounts for copy number variation and other biases.

**Gene effect score interpretation:**
- ~0.0 = no effect (gene is not needed for survival in this cell line)
- -0.5 = moderate effect (cell line struggles without this gene)
- -1.0 = strong essential gene (most cell lines die without it)

### The Data File

`CRISPRGeneEffect.csv` contains:
- Rows: cancer cell lines (~1,000+ cell lines)
- Columns: gene symbols (~18,000 genes)
- Values: Chronos gene effect scores

File size: ~1 GB. Downloaded once and cached at `data/depmap/CRISPRGeneEffect.csv`.

### What We Compute

For each gene, across all cell lines:

```python
gene_effect_mean = mean(all_cell_line_scores)
n_dependent = count(score < -0.5)         # how many cell lines depend on it
is_selective = (n_dependent / total) < 0.20  # selective = <20% dependency
```

### Why Selectivity Matters

| Type | Example | Therapeutic Implication |
|---|---|---|
| **Pan-essential** | Ribosomal genes (RPL genes) | All cells die → very toxic drug → bad target |
| **Selectively essential** | EGFR (lung cancer lines) | Only cancer cells die → therapeutic window → good target |
| **Non-essential** | Most Tdark genes | Cell doesn't care → nothing to target |

A gene that is selectively essential in 15% of cancer cell lines is excellent: it means
we can kill specific cancer cells while sparing normal tissue.

### DepMap Coverage Limitations

DepMap covers primarily **cancer cell lines**. For non-oncology indications:
- The essentiality data may be less relevant
- Consider reducing the `depmap_essentiality` weight in `scoring/weights.py` to 0.0

---

## Data Flow Summary

```
Gene Input: "EGFR"
     │
     ├── Open Targets ──► disease_associations (20 diseases + scores)
     │                    drug_interactions (12 drugs, 3 approved)
     │
     ├── STRING ──────────► ppi_neighbors (47 neighbors)
     │                      confidence scores 0.0–1.0
     │
     ├── DGIdb ───────────► additional drug_interactions
     │                      (merged + deduplicated with OT)
     │
     ├── PHAROS ──────────► pharos_tdl = "Tclin"
     │                      is_membrane = True
     │                      is_secreted = False
     │
     └── DepMap ──────────► gene_effect_mean = -0.45
                             n_dependent_lines = 85 / 1095
                             is_selective = True
                      │
                      ▼
               EvidenceBundle
          (Pydantic-validated, all sources merged)
                      │
                      ▼
               Scoring Engine
          PPR (network) + Weights (direct evidence)
                      │
                      ▼
               TargetReport
          overall_score=0.92, pharos_tdl=Tclin
          "3 approved inhibitors: erlotinib, gefitinib, osimertinib"
```

---

## Adding a New Data Source

To add a 6th data source:

1. Create `sources/new_source.py`:
```python
from .base import BaseCollector

class NewSourceCollector(BaseCollector):
    SOURCE_NAME = "new_source"

    def collect(self, ensembl_id: str, gene_symbol: str) -> dict:
        data = self._get("https://api.new-source.org/gene/" + ensembl_id)
        return {"my_new_field": data.json(), "source": self.SOURCE_NAME}
```

2. Add a new Pydantic model in `schema/evidence.py` if needed
3. Add the field to `EvidenceBundle`
4. Add to `agents/collector.py` COLLECTORS dict
5. Parse in `agents/normalizer.py`
6. Add a weight to `scoring/weights.py`
7. Write tests in `tests/test_sources.py`



====================================================================================================

# Part VII — Scoring System Explained
> *Source file: *

---

# Agent4Target — Scoring System Explained

> A complete, non-technical then increasingly technical explanation of how every number
> in a TargetReport is calculated. Read top to bottom for increasing depth.

---

## Part 1: The Simple Version (No Maths)

Imagine you are a detective trying to decide if someone is a criminal. You have two
types of evidence:

1. **Who they hang out with** — if their friends are all convicted criminals, that's a
   strong signal. Even if you've never seen them commit a crime, the social network tells
   a story.

2. **What they've actually done** — direct evidence: arrests, crimes, court records.

Agent4Target scores genes the same way:

- **"Who they hang out with"** = **Personalized PageRank** (PPR) — how well-connected
  is this gene to known drug targets in the protein interaction network?

- **"What they've actually done"** = **Evidence Score** — direct measurements: approved
  drugs, disease links, CRISPR essentiality.

The final score is 50% network position + 50% direct evidence.

---

## Part 2: The Five Evidence Components

Before we can compute anything, we need to collect five pieces of information:

### Component 1: PPI Tclin Fraction (weight: 40%)

**What it measures:** Of all proteins that physically interact with our target protein,
what fraction are known drug targets (Tclin)?

**Why it matters:** If a protein's interaction partners are mostly approved drug targets,
that's strong evidence the protein itself is in an important biological hub. This was
found to be the #1 predictive feature in the DrugnomeAI study.

**Example:** EGFR physically interacts with ERBB2, SRC, GRB2, PIK3R1 — all Tclin.
That gives it a high PPI Tclin fraction (~0.6 out of 47 neighbors).

**Data from:** STRING database.

---

### Component 2: Disease Genetic Association (weight: 25%)

**What it measures:** The strongest genetic link between this gene and any disease,
on a scale of 0 to 1.

**Why it matters:** If disrupting a gene causes disease (shown by GWAS, somatic mutations,
functional studies), that gene is doing something important — and important genes make
better drug targets.

**Example:** EGFR → lung adenocarcinoma association score = 0.95 (very strong, driven
by somatic mutation evidence and approved targeted therapy data).

**Data from:** Open Targets Platform.

---

### Component 3: Approved Drug Interaction (weight: 20%)

**What it measures:** Does at least one FDA/EMA-approved drug already target this gene?

**Why it matters:** If pharma has already put an approved drug on this target, it's direct
proof that the target is pharmacologically tractable. This is the highest-quality evidence.

**Output:** Binary — 1.0 if approved drug exists, 0.0 if not.

**Example:** EGFR → erlotinib, gefitinib, osimertinib are all approved → score = 1.0

**Data from:** Open Targets + DGIdb.

---

### Component 4: DepMap Essentiality (weight: 10%)

**What it measures:** How important is this gene for cancer cell survival? Combines:
- Mean Chronos gene effect score (negative = essential)
- Selectivity bonus (essential in <20% of cell lines = selective target)

**Why it matters:** A gene that cancer cells depend on but normal cells don't is a
selective therapeutic vulnerability. This is the holy grail of oncology drug targets.

**Example:** EGFR has gene_effect_mean = -0.45, is_selective = True (only 8% of cell
lines are dependent) → moderate essentiality score with selectivity bonus.

**Data from:** DepMap CRISPR screens.

---

### Component 5: Literature Mentions (weight: 5%)

**What it measures:** Placeholder for future literature signal.

Currently returns 0.0 for all genes. Reserved for future integration with PubMed
citation counts, bioRxiv preprints, or patent analysis.

---

## Part 3: The Evidence Score Formula

```
Evidence Score =
    0.40 × ppi_tclin_fraction
  + 0.25 × top_disease_score
  + 0.20 × approved_drug_flag
  + 0.10 × depmap_score
  + 0.05 × literature_score

where:
  ppi_tclin_fraction = (# PPI neighbors with is_known_drug_target) / (total PPI neighbors)
  top_disease_score  = max(disease.score for all disease_associations), or 0.0 if none
  approved_drug_flag = 1.0 if any drug_interaction.approved == True, else 0.0
  depmap_score       = min(-bundle.depmap.gene_effect_mean × selectivity_multiplier, 1.0)
  literature_score   = 0.0 (placeholder)
```

### DepMap Score Calculation

```python
if bundle.depmap is None:
    depmap_score = 0.0
else:
    raw = -bundle.depmap.gene_effect_mean    # more negative mean → higher raw score
    raw = clamp(raw, 0.0, 1.0)              # can't be negative or > 1
    if bundle.depmap.is_selective:
        raw = min(raw * 1.2, 1.0)           # 20% bonus for selective targets
    depmap_score = raw
```

**Why we negate the mean:** Chronos scores are negative for essential genes. We negate
so that more essential = higher score.

---

## Part 4: Personalized PageRank

### What Is PageRank?

PageRank was invented by Larry Page and Sergey Brin (founders of Google) to rank web pages.
The core idea: a page is important if *other important pages* link to it.

Mathematically, PageRank simulates a random walk on the graph:
- Start at any node
- With probability `α` (damping factor = 0.85), teleport back to a "source" node
- With probability `1-α`, follow a random outgoing edge
- The PageRank score of a node = fraction of time the random walk spends there

### What Is Personalized PageRank?

**Personalized PageRank (PPR)** restricts the teleportation to a specific set of nodes
(the "seed" nodes) instead of all nodes uniformly.

In our case:
- **Seed nodes** = all ~610 Tclin genes (known drug targets)
- **Graph** = human PPI network (STRING edges, weighted by confidence)
- **Question:** If you start random walks from all Tclin genes, how often do you visit
  gene X?

A gene that is directly connected to many Tclin genes accumulates high PPR score. A gene
that is 5 hops away from any Tclin gene accumulates near-zero score.

### Why PPR Works for Drug Target Prediction

The DrugnomeAI study showed that PPI network proximity to known drug targets is the
single strongest predictor. PPR quantifies this proximity in one mathematical operation
across the *entire* network simultaneously.

Traditional approach: count direct Tclin neighbors (1-hop). PPR advantage: captures
2-hop, 3-hop, ... n-hop relationships, weighted by the density of paths through Tclin nodes.

### The GDS Implementation

```cypher
-- Step 1: Project PPI graph into GDS memory
CALL gds.graph.project(
    'ppi-graph',
    'Gene',
    {INTERACTS_WITH: {orientation: 'UNDIRECTED', properties: ['confidence']}}
)

-- Step 2: Run PPR seeded on Tclin nodes
CALL gds.pageRank.stream('ppi-graph', {
    sourceNodes: [<Tclin node IDs>],   -- ~610 nodes
    maxIterations: 20,
    dampingFactor: 0.85,
    relationshipWeightProperty: 'confidence'
})
YIELD nodeId, score
RETURN gds.util.asNode(nodeId).ensembl_id AS gene, score
ORDER BY score DESC
```

### Normalization

Raw PPR scores are divided by the maximum score across all nodes to produce [0, 1] values.
For single-gene scoring, we use a pragmatic normalization (divide by 0.1 as an estimate
of the maximum, then clamp to 1.0). For batch scoring, we compute the true maximum.

---

## Part 5: Final Score Fusion

```
Final Score = 0.5 × PPR_score + 0.5 × Evidence_score
```

Each is already in [0, 1]. The result is also in [0, 1].

### Why 50/50?

| Component | What It Captures | Without It... |
|---|---|---|
| PPR (50%) | Global network position; indirect connections | Would miss genes with no direct evidence but high network centrality |
| Evidence (50%) | Direct experimental measurements | Would miss genes with clear drug/disease links but poor network position |

The 50/50 split is a design choice. If you believe network position is more important,
increase the PPR weight. If you have more trust in direct evidence, increase evidence weight.
(Edit `scoring/aggregator.py` to change this.)

---

## Part 6: Modality Profiles

The same gene may be scored differently depending on the *type of drug* you want to make.

### Why Modalities Matter

| Drug Type | Can It Reach? | Best Targets |
|---|---|---|
| **Small molecule** | Any protein (can cross cell membranes) | Intracellular enzymes, transcription factors |
| **Monoclonal antibody** | Proteins on cell surface or in blood only | Membrane receptors, secreted growth factors |
| **PROTAC** | Any protein (small molecule enters cell, recruits ubiquitin ligase) | Proteins in ubiquitin pathway; "undruggable" proteins like transcription factors |

### Small Molecule Profile

Uses `BASE_WEIGHTS` with no adjustments. Default for most analysis.

### Monoclonal Antibody Profile

```python
if bundle.is_membrane or bundle.is_secreted:
    evidence_score += 0.20 × 0.5    # +10% bonus for surface accessibility
else:
    evidence_score -= 0.20 × 0.3    # -6% penalty for intracellular
```

**Why:** An antibody drug cannot cross the cell membrane. If the target protein is inside
the cell, an antibody cannot reach it — so it gets a penalty. If the protein is on the
surface, antibodies are ideal.

### PROTAC Profile

```python
if is_in_ubiquitin_pathway:
    evidence_score += 0.10    # bonus for UPS pathway members
```

PROTACs work by recruiting the **ubiquitin-proteasome system (UPS)** — a cellular
waste-disposal system that degrades tagged proteins. Genes already involved in the UPS
machinery are easier to target with PROTACs.

Also: PROTACs slightly lower the PPI weight (0.35 vs 0.40) because network position
matters slightly less — any protein that can be ubiquitinated is potentially a PROTAC target.

---

## Part 7: Score Interpretation Guide

| Score Range | Interpretation | Action |
|---|---|---|
| 0.85 – 1.00 | Tier 1 — Exceptionally well-validated target | Immediate prioritization, likely Tclin |
| 0.70 – 0.84 | Tier 2 — Strong multi-evidence support | High priority for drug discovery |
| 0.50 – 0.69 | Tier 3 — Moderate evidence, investigate further | Consider for exploratory programs |
| 0.30 – 0.49 | Tier 4 — Limited evidence | Deprioritize unless specific hypothesis |
| 0.00 – 0.29 | Tier 5 — Insufficient evidence | Not recommended as primary target |

### What Score EGFR Should Get

EGFR is the canonical positive control. With a fully built KG it should score:
- `pagerank_score` > 0.85 (EGFR is central in PPI network, close to many Tclin genes)
- `small_molecule_score` > 0.90 (approved drugs + strong disease links + selective essentiality)
- `antibody_score` > 0.85 (membrane protein bonus applies)
- `overall_score` > 0.85

Running `python main.py score EGFR --explain` and seeing a score below 0.70 indicates
something is wrong with the KG build (likely STRING or PHAROS data was not loaded).

---

## Part 8: Scoring Validation

### Determinism Test

```bash
python main.py score EGFR > run1.json
python main.py score EGFR > run2.json
diff run1.json run2.json   # Must be empty (identical output)
```

This confirms: same inputs → identical scores. No randomness anywhere in the pipeline.

### Discriminative Power Test

```bash
pytest tests/test_scorer.py::TestAggregator::test_egfr_scores_above_median -v
pytest tests/test_scorer.py::TestAggregator::test_tdark_scores_near_zero -v
```

EGFR (Tclin, approved drugs, strong disease links) must score higher than a Tdark gene
with no evidence.

### Sanity Checks

1. All scores must be in [0, 1] — verified by Pydantic field constraints
2. `overall_score` must equal the mean of the three modality scores — verified in test_pipeline.py
3. `pagerank_score` in the report must match the raw PPR output — no hidden transformations

---

## Part 8a: Mathematical Details

This section provides the complete formal specification of the PPR algorithm as implemented
in Agent4Target, including the exact formulas, normalization procedure, convergence
analysis, and a worked numerical example.

### The Full PPR Formula

Personalized PageRank assigns each gene a score PPR(v | S) given a set of seed nodes S
(the ~610 Tclin genes). The recursive definition is:

```
PPR(v | S) = (1 - alpha) * teleport(v) + alpha * Σ_{u: edge u→v} w(u,v) / W(u) * PPR(u | S)
```

Where:
- `v` = the gene node being scored
- `S` = set of seed nodes (all genes with pharos_tdl = 'Tclin')
- `alpha` = damping factor, set to 0.85 via PAGERANK_ALPHA in .env
- `teleport(v)` = 1/|S| if v is in S, else 0
  (uniform distribution over seed nodes only)
- `w(u,v)` = weight of edge from u to v (STRING confidence score, 0.0 to 1.0)
- `W(u)` = sum of weights of all edges leaving u (weighted out-degree)
- `Σ_{u: edge u→v}` = sum over all neighbors u that have an edge pointing to v

Because PPI edges are **undirected** (the GDS projection uses `orientation: 'UNDIRECTED'`),
each physical interaction A—B is treated as both A→B and B→A. This means W(u) = sum of
confidence scores of all interactions involving u, and the sum receives contributions from
both directions.

**The teleportation term explained:**

`(1 - alpha) * teleport(v)` = the "random jump" component.

With probability `1 - alpha = 0.15`, the random walker teleports to a uniformly chosen
seed node. For seed nodes (Tclin genes), `teleport(v) = 1/|S| ≈ 1/610 ≈ 0.00164`.
For non-seed nodes, `teleport(v) = 0`.

This means non-seed nodes accumulate score only through the network propagation term (the
second term), not through direct teleportation. Seed nodes accumulate score from both
teleportation and network propagation.

**The propagation term explained:**

`alpha * Σ_{u: edge u→v} w(u,v) / W(u) * PPR(u | S)` = the "follow-a-link" component.

With probability `alpha = 0.85`, the random walker follows a random outgoing edge from its
current position, weighted by edge confidence. A gene u that has already accumulated high
PPR (because it is close to seeds) propagates that score to its neighbors.

### How Neo4j GDS Implements It

The implementation in `scoring/pagerank.py` uses two GDS calls:

**Step 1: Project the PPI graph into GDS memory**

```cypher
CALL gds.graph.project(
    'ppi-graph',
    'Gene',
    {
        INTERACTS_WITH: {
            orientation: 'UNDIRECTED',
            properties: ['confidence']
        }
    }
)
YIELD graphName, nodeCount, relationshipCount
```

This creates an in-memory snapshot of all Gene nodes and INTERACTS_WITH edges. Only the
`confidence` property is retained. The `orientation: 'UNDIRECTED'` instruction tells GDS
to treat each stored edge as bidirectional, doubling the effective edge count.

**Step 2: Stream PPR scores**

```cypher
CALL gds.pageRank.stream('ppi-graph', {
    maxIterations: 20,
    dampingFactor: 0.85,
    sourceNodes: [<list of internal Neo4j node IDs for all Tclin genes>],
    relationshipWeightProperty: 'confidence'
})
YIELD nodeId, score
RETURN gds.util.asNode(nodeId).ensembl_id AS ensembl_id, score
ORDER BY score DESC
```

The `sourceNodes` parameter is what makes this "personalized" — it restricts teleportation
to the specified node IDs instead of all nodes. The `relationshipWeightProperty: 'confidence'`
parameter causes the algorithm to use STRING confidence scores as edge weights rather than
treating all edges equally.

**The seed node IDs** are fetched once per session by `get_tclin_seed_nodes(driver)` and
passed via LangGraph's `config["configurable"]["seed_node_ids"]`. This avoids re-querying
Neo4j for the seed list on every scoring call during a batch run.

### Normalization Procedure

Raw PPR scores are not directly comparable across different graph configurations (different
numbers of seed nodes, different network sizes). We normalize by dividing by the maximum
score observed across all nodes:

```
normalized_PPR(v) = raw_PPR(v) / max_v{ raw_PPR(v) }
```

**Why we divide by the true maximum, not a fixed constant:**

The maximum raw PPR score depends on:
1. The number of seed nodes |S| (more seeds → higher raw scores for seed nodes)
2. The damping factor alpha
3. The topology and edge weights of the specific PPI graph loaded

These quantities change across different KG builds. A full build (`--sources all`) with
20,000 genes produces a different maximum than a partial build with 5,000 genes.

The normalization ensures:
- The gene with the highest raw PPR always gets normalized score = 1.0
- All other genes are scored relative to that maximum
- Scores are always in [0, 1]
- Scores are comparable across different KG configurations

**Implementation for single-gene scoring:**

```python
# From scoring/pagerank.py
max_score = _get_max_ppr_score(driver, seed_node_ids, database)
if max_score <= 0:
    return 0.0
return round(min(raw_score / max_score, 1.0), 6)
```

`_get_max_ppr_score` runs a second GDS pageRank call with `RETURN max(score) AS max_score`.
This is a lightweight single-value aggregation.

**Implementation for batch scoring:**

```python
# From scoring/pagerank.py (run_ppr_batch)
all_scores = {r["ensembl_id"]: float(r["score"]) for r in records}
max_score = max(all_scores.values()) if all_scores else 1.0
if max_score == 0:
    max_score = 1.0
normalized = {eid: all_scores.get(eid, 0.0) / max_score for eid in ensembl_ids}
```

For batch scoring, a single GDS call returns scores for all genes simultaneously. The
maximum is computed in Python from the returned records — no second GDS call is needed.

### Convergence: How Many Iterations Are Needed

PageRank converges iteratively. Starting from a uniform initialization (all nodes equal),
each iteration applies the formula once to update all scores simultaneously.

**Convergence rate:** The residual error after k iterations is bounded by:

```
max_error_k <= alpha^k * max_initial_error
```

Where `alpha = 0.85` is the damping factor. After k = 20 iterations:

```
max_error_20 <= 0.85^20 ≈ 0.0388
```

For a normalized score scale of [0, 1], this means per-node errors of at most ≈ 0.04 in
absolute terms. Since scores are reported to 4 decimal places and used for ranking (not
for precise numerical comparisons), this level of precision is entirely adequate.

**Why increasing iterations beyond 20 has diminishing returns:**

After 20 iterations the error is ~4%; after 30 iterations it is ~1.6%; after 50 it is
~0.3%. The computational cost of each iteration is O(E) where E is the number of edges
(~1 million). The benefit of going from 0.04 to 0.016 precision does not justify doubling
the runtime.

The `PAGERANK_ITERATIONS=20` setting can be increased in `.env` if you want higher
precision for research purposes, but it is not recommended for routine scoring.

### The Aggregation Formula with Example: EGFR

Here is a complete step-by-step calculation of EGFR's small molecule score using realistic values.

**Given inputs (from a fully built KG):**

```
ppr_score = 0.9000               (from gds.pageRank.stream, normalized)
ppi_neighbors = 47               (STRING at confidence >= 0.4)
tclin_neighbors = 8              (neighbors with is_known_drug_target = True)
top_disease_score = 0.95         (lung adenocarcinoma from Open Targets)
has_approved_drug = True         (erlotinib, gefitinib, osimertinib)
gene_effect_mean = -0.45         (DepMap Chronos; selective = True)
literature_score = 0.0           (placeholder, always zero)
```

**Step 1: Compute PPI Tclin fraction**

```
ppi_tclin_fraction = tclin_neighbors / ppi_neighbors
                   = 8 / 47
                   = 0.1702
```

**Step 2: Compute DepMap score**

```
raw_depmap = -gene_effect_mean = -(-0.45) = 0.45
raw_depmap = clamp(0.45, 0.0, 1.0) = 0.45    (already in range)
is_selective = True → multiply by 1.2: 0.45 * 1.2 = 0.54
depmap_score = min(0.54, 1.0) = 0.54
```

**Step 3: Compute evidence score (small molecule weights)**

```
evidence_score =
    0.40 * ppi_tclin_fraction       = 0.40 * 0.1702 = 0.0681
  + 0.25 * top_disease_score        = 0.25 * 0.9500 = 0.2375
  + 0.20 * approved_drug_flag       = 0.20 * 1.0000 = 0.2000
  + 0.10 * depmap_score             = 0.10 * 0.5400 = 0.0540
  + 0.05 * literature_score         = 0.05 * 0.0000 = 0.0000
                                    ─────────────────────────
                                               total = 0.5596
```

No modality adjustments for small_molecule (base weights, no bonuses or penalties).

`evidence_score = 0.5596`

**Step 4: Fuse PPR and evidence**

```
small_molecule_score = 0.5 * ppr_score + 0.5 * evidence_score
                     = 0.5 * 0.9000    + 0.5 * 0.5596
                     = 0.4500          + 0.2798
                     = 0.7298
```

Rounded to 4 decimal places: `0.7298`

**Note on this example:** The EGFR values shown are illustrative. Actual scores depend on
the exact set of STRING neighbors loaded (varies by `string_min_score` and `string_limit`
settings), the specific DepMap CSV version, and the Open Targets API snapshot at the time
of the KG build. Real EGFR scores typically range from 0.85–0.95 with a full build.

**Step 5 (optional): monoclonal_antibody modality**

EGFR has `is_membrane = True` (it is a transmembrane receptor). Antibody weights apply:

```
evidence_score_base = (recalculate with antibody weights):
    0.35 * 0.1702 = 0.0596
  + 0.20 * 0.9500 = 0.1900
  + 0.15 * 1.0000 = 0.1500
  + 0.08 * 0.5400 = 0.0432
  + 0.02 * 0.0000 = 0.0000
                    ──────
               base = 0.4428

surface_bonus = 0.20   (from ANTIBODY_WEIGHTS)
is_membrane = True → add surface_bonus * 0.5: 0.4428 + 0.20 * 0.5 = 0.4428 + 0.1000 = 0.5428

antibody_evidence_score = 0.5428

antibody_score = 0.5 * 0.9000 + 0.5 * 0.5428
              = 0.4500 + 0.2714
              = 0.7214
```

The antibody score is similar to (or slightly below) the small molecule score for EGFR
because EGFR is membrane-accessible (full bonus), but the antibody base weights are lower
for most evidence components.

---

## Part 9: Relationship to DrugnomeAI

The DrugnomeAI paper (included as `s42003-022-04245-4.pdf`) trained a **Gradient Boosting
classifier** on 324 features from 15 databases and achieved AUC 0.97–0.99.

Agent4Target is not trying to replicate their model. Instead, it:

1. Uses their **key insight** (PPI connectivity is most important) as the PPR seed mechanism
2. Uses their **published feature importances** (Boruta ranking) as the evidence weights
3. Benchmarks against their **same ground truth** (PHAROS Tclin labels)
4. Provides **interpretability** that their model does not

Expected performance comparison:

| Metric | DrugnomeAI (paper) | Agent4Target (expected) |
|---|---|---|
| AUC-ROC | 0.97–0.99 | >0.80 |
| Interpretability | Low (ML black box) | High (every point traced) |
| Training required | Yes (324 features) | No (computed from graph) |
| Update frequency | Periodic re-training | Real-time (re-run PPR) |
| Modality scores | Yes (mAb, SM, PROTAC) | Yes |

The gap in AUC is the cost of interpretability and no training. For most practical uses,
>0.80 AUC is excellent — it means the top-ranked genes are overwhelmingly real drug targets.



====================================================================================================

# Part VIII — Code Reference
> *Source file: *

---

# Agent4Target — Code Reference

> Per-file, per-class, per-method reference. Every public function documented
> with signature, parameters, return type, and usage example.

---

## Table of Contents

- [config/settings.py](#configsettingspy)
- [schema/evidence.py](#schemaevidencepy)
- [schema/report.py](#schemareportpy)
- [kg/schema.py](#kgschemappy)
- [kg/loader.py](#kgloaderpy)
- [kg/builder.py](#kgbuilderpy)
- [sources/base.py](#sourcesbasepy)
- [sources/open_targets.py](#sourcesopen_targetspy)
- [sources/string_db.py](#sourcesstring_dbpy)
- [sources/dgidb.py](#sourcesdgidbpy)
- [sources/pharos.py](#sourcespharospy)
- [sources/depmap.py](#sourcesdepmappy)
- [scoring/weights.py](#scoringweightspy)
- [scoring/pagerank.py](#scoringpagerankpy)
- [scoring/aggregator.py](#scoringaggregatorpy)
- [agents/state.py](#agentsstatepy)
- [agents/collector.py](#agentscollectorpy)
- [agents/normalizer.py](#agentsnormalizerpy)
- [agents/scorer.py](#agentsscorerpy)
- [agents/explainer.py](#agentsexplainerpy)
- [pipeline/graph.py](#pipelinegraphpy)
- [pipeline/orchestrator.py](#pipelineorchestratorpy)
- [pipeline/cache.py](#pipelinecachepy)
- [benchmark/evaluate.py](#benchmarkevaluatepy)
- [benchmark/compare_drugnomeai.py](#benchmarkcompare_drugnomeaipy)
- [main.py](#mainpy)

---

## `config/settings.py`

### Class: `Settings(BaseSettings)`

Central configuration loaded from `.env`. All fields have sensible defaults.

```python
from config.settings import settings
```

#### Fields

| Field | Type | Default | Description |
|---|---|---|---|
| `neo4j_uri` | `str` | `bolt://localhost:7687` | Neo4j Bolt connection URL |
| `neo4j_user` | `str` | `neo4j` | Neo4j username |
| `neo4j_password` | `str` | `agent4target` | Neo4j password |
| `redis_url` | `str` | `redis://localhost:6379` | Redis connection URL |
| `llm_provider` | `str` | `openai` | `openai` or `azure` |
| `llm_api_key` | `str` | `""` | OpenAI or Azure API key |
| `llm_model` | `str` | `gpt-4o-mini` | LLM model ID |
| `azure_openai_endpoint` | `str` | `""` | Azure endpoint URL |
| `azure_openai_api_version` | `str` | `2024-02-01` | Azure API version |
| `azure_openai_deployment` | `str` | `gpt-4o-mini` | Azure deployment name |
| `pagerank_alpha` | `float` | `0.85` | PPR damping factor |
| `pagerank_iterations` | `int` | `20` | PPR max iterations |
| `pagerank_seed_tdl` | `str` | `Tclin` | PHAROS TDL for PPR seeds |
| `depmap_data_dir` | `Path` | `./data/depmap` | Local DepMap CSV cache |
| `string_rate_limit` | `int` | `10` | STRING requests/second |
| `opentargets_rate_limit` | `int` | `20` | Open Targets requests/second |

#### Method: `make_llm_client()`

```python
def make_llm_client() -> ChatOpenAI | AzureChatOpenAI
```

Creates and returns an LLM client based on `llm_provider`. Switches between OpenAI and
Azure OpenAI transparently. Called only by `agents/explainer.py`.

```python
llm = settings.make_llm_client()
response = llm.invoke([HumanMessage(content="Hello")])
```

---

## `schema/evidence.py`

### Class: `PPINeighbor(BaseModel)`

One protein-protein interaction partner.

| Field | Type | Constraint | Description |
|---|---|---|---|
| `gene_symbol` | `str` | required | e.g., `"ERBB2"` |
| `ensembl_id` | `str` | required | e.g., `"ENSG00000141736"` |
| `confidence` | `float` | 0.0-1.0 | STRING combined score / 1000 |
| `is_known_drug_target` | `bool` | default `False` | True if Tclin or Tchem |

---

### Class: `DiseaseAssociation(BaseModel)`

One disease linked to a target gene from Open Targets.

| Field | Type | Constraint | Description |
|---|---|---|---|
| `disease_id` | `str` | required | EFO ID, e.g., `"EFO_0001071"` |
| `disease_name` | `str` | required | e.g., `"lung adenocarcinoma"` |
| `score` | `float` | 0.0-1.0 | Open Targets overall association score |
| `evidence_types` | `list[str]` | default `[]` | e.g., `["genetic_association"]` |

---

### Class: `DrugInteraction(BaseModel)`

One drug that interacts with a target gene.

| Field | Type | Default | Description |
|---|---|---|---|
| `drug_name` | `str` | required | e.g., `"erlotinib"` |
| `drug_chembl_id` | `str` | `""` | ChEMBL ID, e.g., `"CHEMBL553"` |
| `interaction_type` | `str` | required | `"inhibitor"`, `"activator"`, etc. |
| `approved` | `bool` | `False` | True if FDA/EMA approved |
| `source` | `str` | `""` | Source database name |

---

### Class: `DepMapEssentiality(BaseModel)`

DepMap CRISPR essentiality summary for one gene.

| Field | Type | Description |
|---|---|---|
| `gene_effect_mean` | `float` | Mean Chronos score across cell lines |
| `gene_effect_std` | `float` | Standard deviation |
| `n_dependent_lines` | `int` | Cell lines where gene_effect < -0.5 |
| `total_lines` | `int` | Total cell lines tested |
| `is_selective` | `bool` | True if n_dependent/total < 0.20 |

---

### Class: `EvidenceBundle(BaseModel)`

Master container for all evidence about one gene.

| Field | Type | Description |
|---|---|---|
| `gene_symbol` | `str` | e.g., `"EGFR"` |
| `ensembl_id` | `str` | e.g., `"ENSG00000146648"` |
| `uniprot_id` | `str \| None` | e.g., `"P00533"` |
| `entrez_id` | `str \| None` | e.g., `"1956"` |
| `pharos_tdl` | `str` | `"Tclin"`, `"Tchem"`, `"Tbio"`, or `"Tdark"` |
| `ppi_neighbors` | `list[PPINeighbor]` | From STRING |
| `disease_associations` | `list[DiseaseAssociation]` | From Open Targets |
| `drug_interactions` | `list[DrugInteraction]` | From Open Targets + DGIdb |
| `depmap` | `DepMapEssentiality \| None` | From DepMap |
| `is_membrane` | `bool` | Protein on cell surface (PHAROS) |
| `is_secreted` | `bool` | Protein is secreted (PHAROS) |
| `sources_queried` | `list[str]` | Sources that returned data |

**Computed Properties:**

```python
bundle.tclin_neighbor_fraction  # float: fraction of PPI neighbors that are Tclin/Tchem
bundle.top_disease_score        # float: highest disease association score
bundle.has_approved_drug        # bool: True if any interaction is approved
```

---

## `schema/report.py`

### Class: `GraphPath(BaseModel)`

| Field | Type | Description |
|---|---|---|
| `from_gene` | `str` | Source gene symbol |
| `to_gene` | `str` | Target gene symbol |
| `relationship` | `str` | e.g., `"INTERACTS_WITH"` |
| `confidence` | `float` | Edge weight (0-1) |
| `source_db` | `str` | e.g., `"string_db"` |

---

### Class: `StructuredExplanation(BaseModel)`

| Field | Type | Description |
|---|---|---|
| `summary` | `str` | One-sentence summary |
| `top_evidence` | `list[str]` | Bullet points citing specific data |
| `warnings` | `list[str]` | Caveats and missing data notices |

---

### Class: `TargetReport(BaseModel)`

The complete final output for one gene.

| Field | Type | Constraint | Description |
|---|---|---|---|
| `gene_symbol` | `str` | — | e.g., `"EGFR"` |
| `ensembl_id` | `str` | — | e.g., `"ENSG00000146648"` |
| `overall_score` | `float` | 0-1 | Mean of 3 modality scores |
| `small_molecule_score` | `float` | 0-1 | Small molecule score |
| `antibody_score` | `float` | 0-1 | Monoclonal antibody score |
| `protac_score` | `float` | 0-1 | PROTAC degrader score |
| `pagerank_score` | `float` | 0-1 | Raw PPR component |
| `pharos_tdl` | `str` | — | PHAROS TDL classification |
| `evidence` | `EvidenceBundle` | — | All raw evidence |
| `explanation` | `StructuredExplanation` | — | Plain-English explanation |
| `supporting_paths` | `list[GraphPath]` | — | Top 5 PPI edges |
| `timestamp` | `datetime` | auto UTC | When the score was computed |

**Method:** `to_json(indent=2) -> str` — serialize to JSON string.

---

## `kg/schema.py`

### Function: `apply_schema(driver, database="neo4j") -> None`

Creates all Neo4j constraints and indexes idempotently (`IF NOT EXISTS`).

**Constraints:** Gene.ensembl_id, Drug.chembl_id, Disease.efo_id, Pathway.pathway_id, CellLine.depmap_id (all UNIQUE)

**Indexes:** Gene.symbol, Gene.pharos_tdl, Gene.uniprot_id, Drug.name, Disease.name

---

## `kg/loader.py`

### Class: `KGLoader`

Bulk MERGE writer for Neo4j. Constructor: `KGLoader(driver, database="neo4j")`

| Method | Input dict keys | Writes |
|---|---|---|
| `merge_genes(genes)` | ensembl_id, symbol, uniprot_id, pharos_tdl, is_membrane, is_secreted | Gene nodes |
| `merge_drugs(drugs)` | chembl_id, name, approved | Drug nodes |
| `merge_diseases(diseases)` | efo_id, name | Disease nodes |
| `merge_ppi_edges(edges)` | gene_a, gene_b, confidence, source | INTERACTS_WITH edges |
| `merge_drug_gene_edges(ints)` | chembl_id, ensembl_id, interaction_type, approved | TARGETS edges |
| `merge_disease_gene_edges(assocs)` | efo_id, ensembl_id, score, evidence_types | ASSOCIATED_WITH edges |
| `merge_pathway_edges(members)` | ensembl_id, pathway_id, pathway_name | Pathway nodes + MEMBER_OF |
| `merge_essentiality_edges(ess)` | ensembl_id, depmap_id, cell_line_name, gene_effect | CellLine nodes + ESSENTIAL_IN |

All methods call `.consume()` to prevent lazy-execution silent drops.

---

## `kg/builder.py`

### Class: `KGBuilder`

Constructor: `KGBuilder(driver, sources=None)`

`sources` — list from `["string", "pharos", "opentargets", "dgidb", "depmap"]` or `None` for all.

### Method: `build(gene_list: list[dict]) -> None`

Runs all enabled collectors in parallel for each gene (`ThreadPoolExecutor(max_workers=8)`),
then bulk-merges all results into Neo4j via KGLoader.

```python
builder = KGBuilder(driver, sources=["string", "pharos"])
builder.build([{"ensembl_id": "ENSG00000146648", "symbol": "EGFR"}])
```

---

## `sources/base.py`

### Class: `BaseCollector(ABC)`

Constructor: `BaseCollector(timeout=30)`

| Method | Signature | Description |
|---|---|---|
| `collect` | `(ensembl_id, gene_symbol) -> dict` | Abstract — implement in subclass |
| `_get` | `(url, params=None) -> Response` | HTTP GET with 3-attempt retry |
| `_post` | `(url, json=None) -> Response` | HTTP POST with retry |
| `_graphql` | `(endpoint, query, variables=None) -> dict` | GraphQL POST, returns data field |

---

## `sources/open_targets.py`

### Class: `OpenTargetsCollector(BaseCollector)`

`collect(ensembl_id, gene_symbol) -> dict`

Returns: `{disease_associations: list[DiseaseAssociation], drug_interactions: list[DrugInteraction], tractability: list, source: str}`

Endpoint: `https://api.platform.opentargets.org/api/v4/graphql`

---

## `sources/string_db.py`

### Class: `StringDBCollector(BaseCollector)`

Class variable `TCLIN_SYMBOLS: set[str]` — populated by KGBuilder.

`collect(ensembl_id, gene_symbol) -> dict`

Returns: `{ppi_neighbors: list[PPINeighbor], source: str}`

Endpoint: `https://string-db.org/api/json/interaction_partners` (limit=50, min_score=400)

---

## `sources/dgidb.py`

### Class: `DGIdbCollector(BaseCollector)`

`collect(ensembl_id, gene_symbol) -> dict`

Returns: `{drug_interactions: list[DrugInteraction], source: str}`

Uses `dgipy.get_drug_gene_interactions(genes=[gene_symbol])`.

---

## `sources/pharos.py`

### Class: `PharosCollector(BaseCollector)`

`collect(ensembl_id, gene_symbol) -> dict`

Returns: `{pharos_tdl, pharos_family, is_tclin, is_membrane, is_secreted, approved_ligands, source}`

Endpoint: `https://pharos-api.ncats.io/graphql`

---

## `sources/depmap.py`

### Class: `DepMapCollector(BaseCollector)`

`collect(ensembl_id, gene_symbol) -> dict`

Returns: `{depmap: DepMapEssentiality | None, source: str}`

Downloads CSV once to `settings.depmap_data_dir`. Essentiality threshold: gene_effect < -0.5.
Selectivity: `n_dependent / total < 0.20`.

---

## `scoring/weights.py`

**`BASE_WEIGHTS`**: `{ppi_known_target_neighbor: 0.40, disease_genetic_association: 0.25, approved_drug_interaction: 0.20, depmap_essentiality: 0.10, literature_mentions: 0.05}` (sums to 1.0)

**`MODALITY_PROFILES`**: dict mapping modality name → weight dict.
- `"small_molecule"` → BASE_WEIGHTS
- `"monoclonal_antibody"` → BASE_WEIGHTS + surface_protein_bonus key
- `"protac"` → adjusted BASE_WEIGHTS + ubiquitin_pathway_bonus key

**`VALID_MODALITIES`**: `["small_molecule", "monoclonal_antibody", "protac"]`

---

## `scoring/pagerank.py`

### `get_tclin_seed_nodes(driver, database="neo4j") -> list[int]`

Returns internal Neo4j node IDs for all genes with `pharos_tdl == settings.pagerank_seed_tdl`.

### `run_ppr(ensembl_id, driver, seed_node_ids=None, database="neo4j") -> float`

Runs Personalized PageRank for one gene. Returns normalized score in [0, 1].
If `driver` is None, returns 0.0 (graceful degradation for testing).

### `run_ppr_batch(ensembl_ids, driver, seed_node_ids=None, database="neo4j") -> dict[str, float]`

Batch PPR — all genes in one `gds.pageRank.stream` call. Scores normalized by max.

### `drop_graph_projection(driver, database="neo4j") -> None`

Releases the GDS in-memory projection. Call after batch scoring to free RAM.

---

## `scoring/aggregator.py`

### `aggregate(ppr_score, bundle, modality="small_molecule", is_in_ubiquitin_pathway=False) -> float`

Fuses PPR + evidence for one modality. Formula: `0.5 × ppr + 0.5 × evidence`.
Evidence = weighted sum of PPI fraction, disease score, approved drug flag, DepMap score.
Modality bonuses applied additively to the evidence component.
Returns float in [0, 1] rounded to 4 decimal places.

### `compute_all_modality_scores(ppr_score, bundle, is_in_ubiquitin_pathway=False) -> dict`

Calls `aggregate()` for all 3 modalities. Returns `{overall, small_molecule, antibody, protac, pagerank}`.

---

## `agents/state.py`

### `AgentState` (TypedDict)

| Key | Type | Set By |
|---|---|---|
| `gene_input` | `str` | initial state |
| `gene_ids` | `dict` | normalizer |
| `evidence_raw` | `dict` | collector |
| `evidence_bundle` | `EvidenceBundle \| None` | normalizer |
| `scores` | `dict \| None` | scorer |
| `is_in_ubiquitin_pathway` | `bool` | scorer |
| `report` | `TargetReport \| None` | explainer |
| `errors` | `list[str]` | all nodes |

---

## `agents/collector.py`

### `collect_agent(state, config=None) -> AgentState`

Node 1. Tries KG fast path (Neo4j) then falls back to 5 parallel API calls.
Updates: `evidence_raw`, `errors`.

---

## `agents/normalizer.py`

### `normalize_agent(state, config=None) -> AgentState`

Node 2. Resolves IDs via MyGene.info, deduplicates PPI/drugs/diseases, builds EvidenceBundle.
Updates: `gene_ids`, `evidence_bundle`, `errors`.

### `_resolve_gene_ids(gene_input) -> dict`

MyGene.info lookup. Returns `{symbol, ensembl_id, uniprot_id, entrez_id}`. Falls back on error.

### `_dedup_ppi(neighbors) -> list[PPINeighbor]`

Deduplicates by UPPERCASED gene symbol, keeps highest confidence. Returns sorted descending.

---

## `agents/scorer.py`

### `score_agent(state, config=None) -> AgentState`

Node 3. Calls `run_ppr()`, checks ubiquitin pathway, calls `compute_all_modality_scores()`.
Updates: `scores`, `is_in_ubiquitin_pathway`, `errors`.

---

## `agents/explainer.py`

### `explain_agent(state, config=None) -> AgentState`

Node 4. LLM path (GPT-4o-mini) or fallback rule-based explanation. Assembles TargetReport.
Updates: `report`, `errors`.

### `_fallback_explanation(bundle, scores) -> StructuredExplanation`

Rule-based explanation generator. No API calls. Used when LLM_API_KEY is not set or LLM fails.

---

## `pipeline/graph.py`

### `build_pipeline() -> CompiledStateGraph`

Builds and compiles the 4-node LangGraph pipeline. Call once, reuse.

```python
pipeline = build_pipeline()
result = pipeline.invoke({"gene_input": "EGFR", "errors": []}, config=config)
```

---

## `pipeline/orchestrator.py`

### Class: `Orchestrator`

Context manager. Constructor creates Neo4j driver + Redis cache + compiled pipeline.

| Method | Signature | Description |
|---|---|---|
| `run` | `(gene_input: str) -> TargetReport` | Score one gene |
| `run_batch` | `(gene_list, output_path=None, max_workers=4) -> list[TargetReport]` | Score many genes |
| `close` | `() -> None` | Close Neo4j driver |

---

## `pipeline/cache.py`

### Class: `RedisCache`

TTL-based API response cache. Key: `a4t:evidence:{ensembl_id}:{source}:{date}`.

| Method | Description |
|---|---|
| `get(ensembl_id, source)` | Returns cached data or None |
| `set(ensembl_id, source, data)` | Stores with TTL (24h API, 7d DepMap) |
| `invalidate(ensembl_id, source)` | Deletes cache entry |
| `ping()` | Returns True if Redis is reachable |

---

## `benchmark/evaluate.py`

### `run_benchmark(results_file=None) -> dict`

Loads `results.json`, evaluates against Tclin ground truth (genes with `pharos_tdl == "Tclin"`).
Prints a Rich table. Returns metrics dict: `{auc_roc, avg_precision, precision_at_100, precision_at_500, recall_at_100, recall_at_500, n_genes, n_tclin}`.

### `evaluate_predictions(gene_symbols, scores, tclin_set) -> dict`

Core metrics function. Accepts any gene/score/label combination.

### `precision_at_k(y_true, scores, k) -> float`

Precision among top-K ranked predictions.

### `recall_at_k(y_true, scores, k) -> float`

Recall among top-K ranked predictions.

---

## `benchmark/compare_drugnomeai.py`

### `compare(a4t_results_path, drugnomeai_path=None) -> dict`

Merges Agent4Target and DrugnomeAI scores on gene symbol. Computes:
- Pearson r, p-value
- Spearman r, p-value
- Top-500 gene overlap count and Jaccard similarity

Requires `data/drugnomeai_scores.csv` (columns: gene_symbol, drugnomeai_score).

---

## `main.py`

CLI entry point built with Click. Run `python main.py --help` for full usage.

| Command | Description |
|---|---|
| `build-kg` | Build Neo4j knowledge graph from external sources |
| `score GENE` | Score one gene with optional explanation |
| `score --batch FILE` | Score many genes in parallel |
| `explain GENE` | Print only the explanation |
| `kg-stats` | Print node/edge counts in Neo4j |
| `benchmark` | Evaluate AUC-ROC vs Tclin labels |



====================================================================================================

# Part IX — Implementation Plan
> *Source file: *

---

# Agent4Target — Implementation Plan

> Step-by-step build plan showing exactly what was built, in what order, and why.
> Also serves as a roadmap for future extensions.

---

## Build Philosophy

**Dependencies first.** Every layer depends only on layers below it.
Order: schemas → data sources → KG → scoring → agents → pipeline → CLI → tests.

**Fail fast.** A broken schema is caught immediately by Pydantic. A broken API call is
caught at the source layer. Nothing broken reaches the scoring engine.

**Test as you go.** Every layer has its own test coverage before the next layer begins.

---

## Phase 1 — Infrastructure (COMPLETE)

**Files created:**
- `docker-compose.yml` — Neo4j 5.x (APOC + GDS) + Redis 7
- `requirements.txt` — all Python dependencies (~30 packages)
- `.env.example` — configuration template with all settings documented
- `pyproject.toml` — project metadata + pytest config

**Verification:**
```bash
docker compose up -d
curl http://localhost:7474
docker exec a4t_redis redis-cli ping  # PONG
```

---

## Phase 2 — Pydantic Schemas (COMPLETE)

**Files created:**
- `schema/evidence.py` — PPINeighbor, DiseaseAssociation, DrugInteraction,
  DepMapEssentiality, EvidenceBundle
- `schema/report.py` — GraphPath, StructuredExplanation, TargetReport

**Why schemas first?**
All downstream code imports from schema. Defining data contracts before implementation
forces clarity about what each component produces and consumes. If data arrives in the
wrong format, Pydantic rejects it immediately with a precise error message.

---

## Phase 3 — Knowledge Graph Setup (COMPLETE)

**Files created:**
- `config/__init__.py`, `config/settings.py` — Pydantic BaseSettings
- `kg/__init__.py`, `kg/schema.py` — Neo4j constraints + indexes
- `kg/loader.py` — KGLoader with 8 APOC MERGE methods
- `kg/builder.py` — KGBuilder with parallel collection

**Key decisions:**
- MERGE not CREATE → idempotent (re-running never duplicates data)
- All loader methods call `.consume()` → prevents lazy-execution silent drops
- ThreadPoolExecutor(max_workers=8) for parallel gene processing
- Seed Tclin symbols pre-populated in StringDBCollector at build time

---

## Phase 4 — Evidence Collectors (COMPLETE)

**Files created:**
- `sources/__init__.py`, `sources/base.py` — BaseCollector with tenacity retry
- `sources/open_targets.py` — GraphQL: disease + drug data
- `sources/string_db.py` — REST: PPI edges
- `sources/dgidb.py` — dgipy: drug interactions
- `sources/pharos.py` — GraphQL: TDL + location
- `sources/depmap.py` — CSV: CRISPR essentiality

**Key decisions:**
- All inherit from BaseCollector → consistent 3-attempt retry with exponential backoff
- DepMap CSV cached locally (1 GB file, only download once per installation)
- Each collector returns a consistent dict with source name key

---

## Phase 5 — Scoring Engine (COMPLETE)

**Files created:**
- `scoring/__init__.py`
- `scoring/weights.py` — evidence weights from DrugnomeAI Boruta ranking
- `scoring/pagerank.py` — PPR via Neo4j GDS (`gds.pageRank.stream`)
- `scoring/aggregator.py` — 50% PPR + 50% evidence, 3 modality profiles

**Key decisions:**
- 100% deterministic — no randomness, no LLM
- GDS graph projected once, cached in memory as `ppi-graph`
- Batch PPR for efficient scoring of thousands of genes in one GDS call
- Modality bonuses applied additively to evidence component only

---

## Phase 6 — LangGraph Agent Pipeline (COMPLETE)

**Files created:**
- `agents/__init__.py`, `agents/state.py` — AgentState TypedDict
- `agents/collector.py` — Node 1
- `agents/normalizer.py` — Node 2
- `agents/scorer.py` — Node 3
- `agents/explainer.py` — Node 4 with LLM + rule-based fallback
- `pipeline/__init__.py`, `pipeline/graph.py` — StateGraph wiring
- `pipeline/orchestrator.py` — single + batch runner
- `pipeline/cache.py` — Redis TTL cache (24h API, 7d DepMap)

**Key decisions:**
- Neo4j driver injected via LangGraph config (not global) → testable nodes
- Seed node IDs pre-fetched once and shared across all batch genes
- Explainer falls back gracefully if LLM_API_KEY is not set
- Redis cache fails silently (no crash if Redis is unreachable)

---

## Phase 7 — CLI (COMPLETE)

**File:** `main.py` — Click CLI with 6 commands

```
build-kg  — build knowledge graph
score     — score one gene or batch
explain   — just the explanation
kg-stats  — node/edge counts
benchmark — AUC evaluation
```

---

## Phase 8 — Benchmarking (COMPLETE)

**Files created:**
- `benchmark/__init__.py`, `benchmark/evaluate.py`
- `benchmark/compare_drugnomeai.py`

Metrics: AUC-ROC, Average Precision, Precision@100, Precision@500, Recall@K.
DrugnomeAI comparison: Pearson r, Spearman r, top-500 overlap (Jaccard).

---

## Phase 9 — Tests (COMPLETE)

**Files created:**
- `tests/conftest.py` — EGFR + Tdark fixtures, mock Neo4j driver
- `tests/test_sources.py` — collector unit tests (mocked HTTP)
- `tests/test_normalizer.py` — ID mapping + PPI deduplication
- `tests/test_scorer.py` — determinism, score bounds, weight validation
- `tests/test_pipeline.py` — end-to-end EGFR → TargetReport

All tests pass without live network or database.

---

## Phase 10 — Documentation (COMPLETE)

**Files created in `docs/`:**
- `BEGINNERS_GUIDE.md` — A to Z in plain English with analogies
- `ARCHITECTURE.md` — technical architecture, data model, design patterns
- `SETUP.md` — step-by-step installation and usage
- `CODE_REFERENCE.md` — per-file, per-class, per-method API reference
- `DATA_SOURCES.md` — deep dive into all 5 sources
- `SCORING_EXPLAINED.md` — scoring system in increasing technical depth
- `IMPLEMENTATION_PLAN.md` — this file

---

## Future Extensions

| Feature | Description | Effort |
|---|---|---|
| AlphaFold structural score | Binding pocket depth → tractability signal | High |
| Reactome pathways | Load MEMBER_OF edges → better PROTAC scoring | Medium |
| Literature signal | PubMed citations as 5th evidence component | Medium |
| FastAPI web server | REST API wrapping Orchestrator | Medium |
| Streaming progress | Live per-gene output in batch mode | Low |
| LangGraph checkpointing | Redis-backed resume for large batches | Medium |
| OMIM / Orphanet | Rare disease associations | Medium |
| Protein Atlas | Tissue-specific expression for selectivity | Low |

---

## Dependency Order

```
.env → config/settings.py
     → schema/evidence.py → schema/report.py
     → kg/schema.py
     → kg/loader.py
     → sources/base.py → sources/* (5 files)
     → kg/builder.py ← sources/
     → scoring/weights.py
     → scoring/pagerank.py ← config/
     → scoring/aggregator.py ← scoring/weights.py
     → agents/state.py ← schema/
     → agents/collector.py ← sources/ + kg/
     → agents/normalizer.py ← schema/evidence.py
     → agents/scorer.py ← scoring/
     → agents/explainer.py ← schema/report.py + config/
     → pipeline/graph.py ← agents/
     → pipeline/cache.py ← config/
     → pipeline/orchestrator.py ← pipeline/graph.py + cache.py + scoring/
     → main.py ← pipeline/ + kg/
     → benchmark/ ← schema/report.py
     → tests/ ← all of the above
```



====================================================================================================

# Part X — Phase 01 Diagram Explained
> *Source file: *

---

# Agent4Target — Data Flow Diagram Explained

> A plain-English walkthrough of every arrow and box in the system diagram.
> Read this alongside `ARCHITECTURE.md` for the full technical picture.

---

## The Complete Data Flow

```
┌────────────────────────────────────────────────────────────────────┐
│  INPUT: "EGFR"                                                     │
│  (gene symbol, Ensembl ID, or any identifier)                      │
└────────────────────────────────┬───────────────────────────────────┘
                                 │
                                 ▼
┌────────────────────────────────────────────────────────────────────┐
│  STEP 0: ID RESOLUTION (agents/normalizer.py)                      │
│                                                                    │
│  MyGene.info API lookup                                            │
│  "EGFR" → {symbol: "EGFR", ensembl_id: "ENSG00000146648",        │
│             uniprot_id: "P00533", entrez_id: "1956"}               │
└────────────────────────────────┬───────────────────────────────────┘
                                 │ Canonical gene IDs
                                 ▼
┌────────────────────────────────────────────────────────────────────┐
│  STEP 1: EVIDENCE COLLECTION (agents/collector.py)                 │
│                                                                    │
│  ┌──────────────┐  ┌──────────┐  ┌───────┐  ┌──────┐  ┌───────┐  │
│  │ Open Targets │  │  STRING  │  │ DGIdb │  │PHAROS│  │DepMap │  │
│  │  GraphQL API │  │ REST API │  │ dgipy │  │ GQL  │  │  CSV  │  │
│  └──────┬───────┘  └────┬─────┘  └───┬───┘  └──┬───┘  └───┬───┘  │
│         │ diseases      │ PPI        │ drugs    │ TDL      │ ess   │
│         │ drugs         │ neighbors  │          │ location │       │
│         └───────────────┴────────────┴──────────┴──────────┘       │
│                                 │ evidence_raw (dict per source)   │
└────────────────────────────────┬───────────────────────────────────┘
                                 │ All 5 sources fired in parallel
                                 │ ThreadPoolExecutor(max_workers=5)
                                 ▼
┌────────────────────────────────────────────────────────────────────┐
│  STEP 2: NORMALIZE (agents/normalizer.py)                          │
│                                                                    │
│  ● Merge PPI neighbors from all sources                            │
│  ● Deduplicate (keep highest confidence per gene pair)             │
│  ● Deduplicate drugs (keep approved entry if duplicate exists)     │
│  ● Deduplicate diseases (keep highest score per disease)           │
│  ● Extract PHAROS metadata (TDL, is_membrane, is_secreted)        │
│  ● Validate all fields with Pydantic                               │
│                                                                    │
│  Output: EvidenceBundle (validated, typed, complete)               │
└────────────────────────────────┬───────────────────────────────────┘
                                 │ EvidenceBundle
                                 ▼
┌────────────────────────────────────────────────────────────────────┐
│  STEP 3: SCORING (agents/scorer.py)                                │
│                                                                    │
│  ┌─────────────────────────────┐  ┌──────────────────────────────┐ │
│  │  PERSONALIZED PAGERANK      │  │  EVIDENCE WEIGHTS            │ │
│  │  (scoring/pagerank.py)      │  │  (scoring/aggregator.py)     │ │
│  │                             │  │                              │ │
│  │  Neo4j GDS:                 │  │  0.40 × ppi_tclin_fraction   │ │
│  │  gds.pageRank.stream(       │  │  0.25 × top_disease_score    │ │
│  │    sourceNodes=tclin_ids,   │  │  0.20 × approved_drug_flag   │ │
│  │    dampingFactor=0.85,      │  │  0.10 × depmap_score         │ │
│  │    maxIterations=20,        │  │  0.05 × literature_score     │ │
│  │    weightProperty=          │  │                              │ │
│  │      'confidence'           │  │  + modality adjustments      │ │
│  │  )                          │  │  (antibody, PROTAC bonuses)  │ │
│  │                             │  │                              │ │
│  │  Returns: PPR score 0-1     │  │  Returns: evidence score 0-1 │ │
│  └──────────────┬──────────────┘  └───────────────┬──────────────┘ │
│                 │ 50%                              │ 50%            │
│                 └──────────────┬───────────────────┘                │
│                                │                                    │
│              final_score = 0.5 × PPR + 0.5 × evidence              │
│                                │                                    │
│              Computed 3 times (one per modality)                    │
│              → small_molecule_score                                 │
│              → antibody_score                                       │
│              → protac_score                                         │
│              → overall_score = mean of three                        │
└────────────────────────────────┬───────────────────────────────────┘
                                 │ scores dict
                                 ▼
┌────────────────────────────────────────────────────────────────────┐
│  STEP 4: EXPLAIN (agents/explainer.py)                             │
│                                                                    │
│  ┌─────────────────────────────┐                                   │
│  │  LLM Path (if API key set)  │                                   │
│  │                             │                                   │
│  │  System: "Describe ONLY     │                                   │
│  │   what is in the evidence   │                                   │
│  │   bundle. No speculation."  │                                   │
│  │                             │                                   │
│  │  User: [full evidence text] │                                   │
│  │                             │                                   │
│  │  GPT-4o-mini →              │                                   │
│  │  {"summary": "...",         │                                   │
│  │   "top_evidence": [...],    │                                   │
│  │   "warnings": [...]}        │                                   │
│  └──────────────┬──────────────┘                                   │
│                 │ if no API key or LLM error                        │
│  ┌──────────────▼──────────────┐                                   │
│  │  Fallback: rule-based text  │                                   │
│  │  (no API calls)             │                                   │
│  └──────────────┬──────────────┘                                   │
│                 │                                                   │
│  Assembles TargetReport with all fields                             │
└────────────────────────────────┬───────────────────────────────────┘
                                 │
                                 ▼
┌────────────────────────────────────────────────────────────────────┐
│  OUTPUT: TargetReport (Pydantic JSON)                              │
│                                                                    │
│  {                                                                 │
│    "gene_symbol": "EGFR",                                          │
│    "overall_score": 0.92,                                          │
│    "small_molecule_score": 0.95,                                   │
│    "antibody_score": 0.88,                                         │
│    "protac_score": 0.82,                                           │
│    "pagerank_score": 0.90,                                         │
│    "pharos_tdl": "Tclin",                                          │
│    "evidence": { ... },                                            │
│    "explanation": {                                                │
│      "summary": "EGFR is a high-confidence drug target...",        │
│      "top_evidence": [                                             │
│        "47 PPI neighbors, 8 Tclin [STRING]",                       │
│        "lung adenocarcinoma score=0.95 [Open Targets]",            │
│        "erlotinib, gefitinib, osimertinib approved [OT/DGIdb]"     │
│      ]                                                             │
│    }                                                               │
│  }                                                                 │
└────────────────────────────────────────────────────────────────────┘
```

---

## The KG Pre-Build Flow (one-time)

```
python main.py build-kg --sources all

      ┌─────────────────────────┐
      │  Gene list input        │
      │  (bootstrap or CSV)     │
      └──────────┬──────────────┘
                 │ list of {ensembl_id, symbol}
                 ▼
      ┌─────────────────────────┐
      │  kg/schema.py           │
      │  Apply constraints +    │ ← Neo4j (once, idempotent)
      │  indexes to Neo4j       │
      └──────────┬──────────────┘
                 │
                 ▼
      ┌─────────────────────────┐      ┌──────────────────────────┐
      │  kg/builder.py          │      │ For each gene:           │
      │  ThreadPoolExecutor     │─────►│ Fire all 5 collectors    │
      │  max_workers=8          │      │ in parallel              │
      └──────────┬──────────────┘      └──────────────────────────┘
                 │ All results collected
                 ▼
      ┌─────────────────────────┐
      │  kg/loader.py           │
      │  KGLoader.merge_genes() │─────► Neo4j: Gene nodes
      │  KGLoader.merge_drugs() │─────► Neo4j: Drug nodes
      │  KGLoader.merge_*()     │─────► Neo4j: Disease, Pathway nodes
      │  KGLoader.merge_*edges()│─────► Neo4j: All relationship types
      └─────────────────────────┘

All writes use MERGE (idempotent) + .consume() (not lazy)
```

---

## The PPR Algorithm Visualized

```
PPI Network (STRING edges, weighted by confidence):

   [EGFR] ──0.999── [ERBB2]*      * = Tclin seed node
      │
      ├── 0.988 ── [ERBB3]*
      ├── 0.950 ── [SRC]*
      ├── 0.920 ── [GRB2]
      └── 0.850 ── [PIK3R1]*

   [KRAS] ──0.990── [BRAF]*
      │
      └── 0.970 ── [RAF1]*

   [TP53] ──0.800── [MDM2]*
      └── 0.750 ── [CDK2]*

Random walk seeded on all * nodes:
  Start at ERBB2 → follow edge → arrive at EGFR
  Start at SRC   → follow edge → arrive at EGFR
  ...

EGFR accumulates many visits because many seeds reach it
→ High PPR score

A random Tdark gene that is 5 hops from any seed
→ Almost no visits
→ Near-zero PPR score
```

---

## What Each Arrow in the Architecture Diagram Means

| Arrow | Meaning |
|---|---|
| External DB → KG Builder | "HTTP request: give me data for this gene" |
| KG Builder → Neo4j | "Store this node/edge permanently using MERGE" |
| Neo4j → PPR | "Run PageRank algorithm on the stored graph" |
| Neo4j → Collector (fast path) | "Return cached evidence for this gene" |
| Collector → Normalizer | "Here is raw evidence_raw dict" |
| Normalizer → Scorer | "Here is the validated EvidenceBundle" |
| Scorer → Explainer | "Here are the scores dict" |
| Explainer → TargetReport | "Here is the complete TargetReport JSON" |
| Redis → Collector | "Cached API response from earlier today" |
| Collector → Redis | "Store this response for 24 hours" |

---

## State Transitions Through LangGraph

```
State at start:
{
  "gene_input": "EGFR",
  "errors": []
}
          │
          ▼ collect_agent
{
  "gene_input": "EGFR",
  "evidence_raw": {
    "open_targets": {"disease_associations": [...], "drug_interactions": [...]},
    "string_db":    {"ppi_neighbors": [...]},
    "pharos":       {"pharos_tdl": "Tclin", "is_membrane": True},
    "dgidb":        {"drug_interactions": [...]},
    "depmap":       {"depmap": DepMapEssentiality(...)}
  },
  "errors": []
}
          │
          ▼ normalize_agent
{
  + "gene_ids": {"symbol": "EGFR", "ensembl_id": "ENSG...", ...},
  + "evidence_bundle": EvidenceBundle(
      gene_symbol="EGFR",
      ppi_neighbors=[PPINeighbor(gene_symbol="ERBB2", confidence=0.999, is_known_drug_target=True), ...],
      disease_associations=[DiseaseAssociation(disease_name="lung adenocarcinoma", score=0.95), ...],
      drug_interactions=[DrugInteraction(drug_name="erlotinib", approved=True), ...],
      depmap=DepMapEssentiality(gene_effect_mean=-0.45, is_selective=True),
      pharos_tdl="Tclin",
      is_membrane=True
    )
}
          │
          ▼ score_agent
{
  + "scores": {
      "overall": 0.92,
      "small_molecule": 0.95,
      "antibody": 0.88,
      "protac": 0.82,
      "pagerank": 0.90
    },
  + "is_in_ubiquitin_pathway": False
}
          │
          ▼ explain_agent
{
  + "report": TargetReport(
      gene_symbol="EGFR",
      overall_score=0.92,
      pharos_tdl="Tclin",
      explanation=StructuredExplanation(
        summary="EGFR is a high-confidence drug target with 3 approved inhibitors.",
        top_evidence=["47 PPI neighbors, 8 Tclin [STRING]", ...],
        warnings=[]
      ),
      supporting_paths=[GraphPath(from="EGFR", to="ERBB2", confidence=0.999), ...]
    )
}
```



====================================================================================================

# Part XI — Setup and Operations Guide
> *Source file: *

---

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



====================================================================================================

# Part XII — Web GUI Guide
> *Source file: *

---

# Agent4Target — Web GUI Guide

> Complete guide to the Streamlit browser interface. Covers every page, every control,
> how to interpret what you see, and how to fix common problems.

---

## Table of Contents

1. [Overview — What the GUI Is](#1-overview)
2. [Prerequisites](#2-prerequisites)
3. [Launching the GUI](#3-launching-the-gui)
4. [Page 1: Score Gene](#4-page-1-score-gene)
5. [Page 2: Batch Score](#5-page-2-batch-score)
6. [Page 3: KG Statistics](#6-page-3-kg-statistics)
7. [Page 4: Health Check](#7-page-4-health-check)
8. [Page 5: About](#8-page-5-about)
9. [Interpreting Results — Full Guide](#9-interpreting-results)
10. [Troubleshooting](#10-troubleshooting)

---

## 1. Overview

### What the GUI is

Agent4Target's web interface is built with **Streamlit**, a Python framework for building
data applications as browser pages. The GUI exposes the same scoring pipeline as the
command-line interface (`main.py`) in an interactive, visual form.

The GUI communicates directly with the same Neo4j and Redis services that the CLI uses.
Results are identical whether you use the CLI or the GUI — the same LangGraph pipeline
runs behind both interfaces.

### When to use the GUI

**Use the GUI when:**
- You want to explore individual gene results interactively
- You are presenting findings to colleagues who are not comfortable with the command line
- You want to compare the gauge chart, radar chart, and evidence side by side
- You are doing quick exploratory analysis of a handful of genes

**Use the CLI when:**
- You are building the knowledge graph (`build-kg` has no GUI equivalent)
- You are running batch jobs of hundreds of genes
- You are in a scripting or automation context
- You are running on a headless server without a browser
- You are running benchmarks (`python main.py benchmark`)

---

## 2. Prerequisites

The GUI has the same infrastructure requirements as the CLI. All of the following must be
in place before launching.

### Infrastructure

```bash
# 1. Docker Desktop must be running (check the Docker icon in the system tray)

# 2. Start Neo4j and Redis containers
docker compose up -d

# 3. Verify both containers are running
docker compose ps
# Expected:  a4t_neo4j  Up   0.0.0.0:7474->7474/tcp
#            a4t_redis  Up   0.0.0.0:6379->6379/tcp

# 4. Build the knowledge graph (if not already done)
python main.py build-kg --sources string,pharos,dgidb
```

Neo4j takes approximately 60–90 seconds to fully initialize after starting. You can
confirm it is ready by opening http://localhost:7474 in your browser — you should see
the Neo4j login page.

### Python environment

```bash
# Activate your virtual environment (if not already active)
.venv\Scripts\activate          # Windows
source .venv/bin/activate       # Mac/Linux

# Verify the main requirements are installed
pip install -r requirements.txt

# Install GUI-specific dependencies (if not already done)
pip install streamlit plotly
```

### Optional: LLM API key

The AI-generated explanation feature on the Score Gene page requires an OpenAI (or Azure
OpenAI) API key. Without it, a rule-based fallback explanation is shown instead — the
scores are identical either way.

```bash
# In your .env file:
LLM_API_KEY=sk-your-openai-key-here
```

---

## 3. Launching the GUI

### Start command

From the `Agent4target` directory with your virtual environment active:

```bash
streamlit run gui/app.py
```

### What happens

Streamlit prints output like this:

```
  You can now view your Streamlit app in your browser.

  Local URL: http://localhost:8501
  Network URL: http://192.168.1.xxx:8501
```

**Open http://localhost:8501 in your browser.** The GUI loads within a few seconds.

The Streamlit process continues running in your terminal. Do not close the terminal while
you are using the GUI. Press `Ctrl+C` to stop the GUI server when you are done.

### Sidebar navigation

On the left side of every page, you will see:
- The Agent4Target logo/title
- A **Navigation radio group** with five options:
  - `Score Gene`
  - `Batch Score`
  - `KG Statistics`
  - `Health Check`
  - `About`
- A footer: "Powered by Neo4j · LangGraph · OpenAI"

Click any navigation option to switch pages immediately.

### Session state

Streamlit preserves state within a browser session. If you score EGFR and then navigate to
another page and come back, the EGFR result will still be displayed. This state is cleared
when you close the browser tab or refresh the page.

---

## 4. Page 1: Score Gene

This is the primary page for the GUI. It runs the full 4-node pipeline on a single gene and
displays the results in a rich interactive format.

### Input controls

**Gene symbol or Ensembl ID field**

Type any human gene identifier. Accepted formats:
- Gene symbol: `EGFR`, `BRAF`, `TP53`, `MYC` (case-insensitive)
- Ensembl ID: `ENSG00000146648` (for EGFR)

If you type an ambiguous or misspelled symbol, the normalizer node will attempt resolution
via MyGene.info. If resolution fails, an error message appears.

**Drug modality dropdown**

Choose between:
- `small_molecule` (default) — scores for conventional drug-like molecules
- `monoclonal_antibody` — adjusts score for proteins accessible to large antibody biologics
- `protac` — adjusts score for protein degrader approaches

This selection controls which score is shown on the gauge chart. All three modality scores
are always computed; the dropdown only changes which one is prominently displayed.

**Include AI explanation checkbox**

When checked, the LLM-generated (GPT-4o-mini) explanation is displayed below the charts
after scoring. Requires `LLM_API_KEY` in `.env`. Without a key, the rule-based fallback
explanation is shown regardless of whether this box is checked.

The AI explanation is grounded — the LLM is instructed to describe only what the evidence
bundle contains, not to speculate.

**Score Gene button**

Triggers the pipeline. A spinner ("Scoring EGFR…") is shown while the 4-node LangGraph
pipeline runs. Typical wait times:
- KG warm (gene is in the knowledge graph): ~2 seconds
- KG cold (live API calls required): ~15–30 seconds

### Score display

After scoring completes, the page is populated with:

#### Gauge chart (left side)

A circular gauge showing the selected modality score on a 0–1 scale.

**Color zones:**
- Red zone (0.0–0.4): Insufficient evidence; not recommended as primary target
- Yellow zone (0.4–0.7): Moderate evidence; requires further investigation
- Green zone (0.7–1.0): Strong evidence; high-priority candidate

The **needle** and **number** both show the current score to 4 decimal places. A thick
black line on the gauge marks the exact score position.

**Interpreting the gauge:**
- Score > 0.85: Almost certainly Tclin or very close to it in the PPI network
- Score 0.70–0.85: High-priority candidate; strong multi-source support
- Score 0.50–0.70: Moderate; worth investigating with caution
- Score 0.30–0.50: Limited evidence; deprioritize unless you have a specific hypothesis
- Score < 0.30: Poor evidence; unlikely to be a productive drug target

#### Radar chart (right side)

A pentagon-shaped chart with five axes:
- Overall score
- Small Molecule score
- Antibody score
- PROTAC score
- PageRank score

The filled polygon area shows the target's profile across all five dimensions. A large,
filled pentagon means strong performance across all modalities. A lopsided shape reveals
where the evidence is stronger or weaker.

**Example interpretations:**
- EGFR: Large pentagon, all axes near 0.9 — excellent across all dimensions
- Secreted protein with no known drugs: Antibody axis high (surface accessible), Small
  Molecule and PROTAC axes lower
- Dark genome gene with high PPI score: PageRank axis elevated, evidence axes near zero

#### Metric tiles (five columns)

Five numerical values:
- `Overall Score` — arithmetic mean of the three modality scores
- `PageRank Score` — the raw normalized PPR component (50% of final score)
- `Small Molecule` — small_molecule_score
- `Antibody` — antibody_score
- `PROTAC` — protac_score

#### PHAROS TDL badge

A coloured badge showing the PHAROS Target Development Level:
- Green `Tclin` — has an approved drug
- Blue `Tchem` — has a known chemical ligand
- Orange `Tbio` — has biological data, no chemicals
- Grey `Tdark` — virtually unstudied

### Evidence tabs

Five tabs below the charts contain the raw evidence used to compute the score.

#### Tab: PPI Network

Shows all protein-protein interaction partners from STRING (confidence ≥ 0.4).

**Metrics at top:**
- `Total Neighbors` — number of PPI partners found
- `Tclin Fraction` — percentage that are known drug targets (Tclin/Tchem)

**Table columns:**
- `gene_symbol` — partner gene name
- `confidence` — STRING combined score normalized to [0, 1]
- `is_known_drug_target` — highlighted green if True

The table is sorted by confidence (highest first). This shows you which interactions are
most strongly supported. A high Tclin fraction (e.g., > 0.15) is a strong positive signal.

#### Tab: Disease Associations

Shows Open Targets disease associations.

**Table:** Disease name, association score, evidence types.

**Bar chart:** Top 10 diseases ranked by score, colored on a red-yellow-green gradient.

A high association score (> 0.70) with multiple evidence types (genetic_association,
somatic_mutation, known_drug) indicates strong, well-replicated disease relevance.

#### Tab: Drug Interactions

Shows all drug-gene interactions from Open Targets and DGIdb.

**Metrics at top:**
- `Total Drugs` — number of drugs interacting with this gene
- `Approved Drugs` — number with FDA/EMA approval status

**Table:** Drug name, ChEMBL ID, interaction type, approval status.
Approved drugs are highlighted in green.

An `approved = True` row means this gene already has a marketed drug — a proof of principle
that the protein can be targeted pharmacologically.

#### Tab: DepMap

Shows DepMap CRISPR screen essentiality data.

**Three metrics:**
- `Gene Effect Mean` — mean Chronos score across all tested cancer cell lines
  - Near 0.0 = not essential; -0.5 = moderately essential; -1.0 = strongly essential
- `Dependent Lines` — number of cell lines where gene_effect < -0.5
- `Selective` — Yes if essential in fewer than 20% of cell lines

**Interpreting DepMap data:**
- Selective essential (Yes): Best oncology target profile — cancer cells depend on it but
  normal cells likely do not
- Pan-essential (No, many dependent lines): Potentially too toxic to target safely
- Non-essential (mean ≈ 0.0): No CRISPR evidence for cancer dependency

If "No DepMap data available for this gene" is shown, it means:
1. The DepMap CSV was not included in the `build-kg` run (try `--sources all`), or
2. The gene is not in DepMap's tested gene set

#### Tab: Supporting Paths

Shows the top PPI edges that most directly connect this gene to known drug targets. These
are the specific graph edges that contribute most to the PageRank score.

Each row shows: `from_gene`, `to_gene`, `relationship` (INTERACTS_WITH), `confidence`, `source_db`.

If this tab shows "No supporting paths," it means either:
- The gene is not in the Neo4j KG, or
- The gene has no PPI neighbors in the KG

### AI Explanation section

Visible only when the "Include AI explanation" checkbox is checked.

**Summary text box:** A one-sentence plain-English summary of why the gene is or is not a
good drug target.

**Bullet points:** Each bullet cites a specific data point from the evidence bundle.
Example bullets:
- "EGFR has 3 FDA-approved small molecule inhibitors: erlotinib, gefitinib, osimertinib"
- "Lung adenocarcinoma association score: 0.95 (Open Targets)"
- "47 PPI neighbors; 8 are known drug targets (17.0% Tclin fraction)"

**Warning boxes (yellow):** Caveats such as:
- "Limited DepMap data — only 50 cell lines tested"
- "No disease associations found — may not be disease-relevant"
- "No approved drugs — chemical tractability unvalidated"

### Download button

The `Download JSON` button at the bottom of the page saves the full `TargetReport` as a
JSON file named `{GENE_SYMBOL}_report.json`. This file contains all scores, all raw
evidence, the explanation, and the timestamp.

---

## 5. Page 2: Batch Score

For scoring a list of genes simultaneously with the same pipeline.

### Input controls

**Input method radio**

Choose between:
- `Paste gene list` — type directly into a text area
- `Upload file` — upload a `.txt` file (one gene per line)

**Text area / file uploader**

For pasted input, type one gene per line:
```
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
```

For file upload, the file must be a `.txt` file with one gene per line. The file is read
with UTF-8 encoding; files in other encodings may display garbled gene names.

**Drug modality dropdown**

Controls which modality score column is used for the colored `overall_score` column in
the results table. All three modality scores are always computed for every gene.

**Parallel workers slider (1–8)**

Controls how many genes are scored simultaneously using Python's `ThreadPoolExecutor`.

| Workers | Speed | Memory | Best For |
|---|---|---|---|
| 1 | Slowest | Lowest | Low-memory systems or debugging |
| 4 (default) | Balanced | Moderate | Most use cases |
| 8 | Fastest | Highest | Large batches on machines with 16+ GB RAM |

More workers also means more simultaneous API calls if genes are not in the KG. If you
are rate-limited by STRING or Open Targets, reduce workers to 2–3.

**Run Batch Scoring button**

Starts the batch. A spinner shows while running. Results appear when all genes complete.

### What the progress indicator means

The progress bar and status text update when the batch completes:
```
Completed 10 / 10 genes.
```

Note: the progress bar jumps from 0% to 100% when all genes finish, rather than updating
per-gene. This is a known Streamlit limitation for synchronous batch runs. Future versions
may implement streaming updates.

### Results display

**Summary metrics (4 tiles):**
- `Total Genes` — how many genes were successfully scored
- `Mean Score` — arithmetic mean of all overall scores
- `Genes ≥ 0.8` — count of high-priority candidates
- `With Approved Drug` — count of genes with an approved drug in the KG

**Results table:**
- Columns: rank, gene_symbol, pharos_tdl, overall_score (color-coded), pagerank_score,
  small_molecule_score, has_approved_drug
- Sorted by overall_score descending (rank 1 = highest score)
- The `overall_score` column is color-coded: green (≥ 0.80), light-green (0.60–0.79),
  yellow (0.40–0.59), red (< 0.40)

**Score distribution histogram:**
A histogram showing how scores are distributed across all genes in your batch. A healthy
distribution with a small number of high scorers (> 0.80) and a long tail of moderate/low
scorers confirms the scoring system is discriminating properly.

### Downloading results

**Download CSV button:** Downloads `batch_results.csv` with columns: rank, gene_symbol,
pharos_tdl, overall_score, pagerank_score, small_molecule_score, has_approved_drug.
Suitable for Excel or R analysis.

**Download JSON button:** Downloads `batch_results.json` containing the full `TargetReport`
for every gene. This is larger but contains all evidence (disease associations, drug
interactions, PPI neighbors, DepMap data).

---

## 6. Page 3: KG Statistics

Displays a live snapshot of the Neo4j knowledge graph contents.

### Refresh button

Statistics are cached for 5 minutes to avoid unnecessary database load. Click **Refresh
Statistics** to force an immediate re-query. The cache is also cleared automatically when
5 minutes have elapsed.

### Metric tiles

Four primary metrics:
- `Gene Nodes` — total gene nodes in the KG
- `Drug Nodes` — total drug nodes
- `Disease Nodes` — total disease nodes
- `PPI Edges` — total INTERACTS_WITH edges (each physical interaction counted once)

**Expected values after `build-kg --sources string,pharos,dgidb`:**

| Metric | Expected Range |
|---|---|
| Gene nodes | ~18,000–20,000 |
| Drug nodes | ~8,000–12,000 |
| Disease nodes | ~12,000–18,000 |
| PPI edges | ~400,000–600,000 |
| Tclin genes | ~580–640 |

Lower values indicate an incomplete build or a restricted gene list was used.

### TDL bar chart

A vertical bar chart showing gene counts per PHAROS TDL category:
- **Green bar (Tclin):** ~610 genes — approved drug targets, PPR seeds
- **Blue bar (Tchem):** ~2,400 genes — chemical activity
- **Orange bar (Tbio):** ~8,000–11,800 genes — biological data only
- **Grey bar (Tdark):** ~2,000–5,200 genes — unstudied (dark genome)

The relative height of the bars tells you which part of the genome is represented in the
KG. If Tdark is very small (< 1,000), the gene list used for `build-kg` may have been
limited to well-studied genes.

### Full statistics table

A table with all metrics, including:
- Drug-Gene edges (TARGETS relationships)
- Disease-Gene edges (ASSOCIATED_WITH relationships)
- Per-TDL gene counts (Tclin, Tchem, Tbio, Tdark separately)

Use this table to verify that all evidence types are populated after a KG build.

---

## 7. Page 4: Health Check

Tests connectivity to Neo4j and Redis before you invest time in scoring.

### Running a check

Click **Check Health**. Results appear within a few seconds.

**Healthy output:**
```
✓  Neo4j is reachable at bolt://localhost:7687
✓  Redis is reachable at redis://localhost:6379
All services are healthy.
```

**Unhealthy output:**
```
✗  Neo4j connection failed: [Errno 111] Connection refused
```

### What to do when a service shows red

The Health Check page includes expandable fix sections for each failing service.

#### Neo4j is down

```bash
# Start (or restart) the Docker Compose stack
docker compose up -d

# Wait 60–90 seconds for Neo4j to initialize, then re-run the health check
# You can monitor the logs while waiting:
docker compose logs -f neo4j
# Look for: "Remote interface available at http://localhost:7474/"
```

**If Neo4j logs show an error:**
- `Address already in use (7474)` or `(7687)`: Another process is using the port.
  Find it with `netstat -ano | findstr 7474` (Windows) and stop it.
- `java.lang.OutOfMemoryError`: Not enough RAM. Reduce heap settings in `docker-compose.yml`.

#### Redis is down

```bash
docker compose up -d
docker compose logs redis
```

Redis typically starts within a few seconds. If it fails, check for port conflicts on 6379.

#### Docker Desktop not running

If `docker compose up -d` itself fails:
1. Open Docker Desktop from the Start menu (Windows) or Applications (Mac)
2. Wait for Docker to fully start (whale icon stops animating)
3. Re-run `docker compose up -d`

#### Both services show healthy but scoring still fails

Check that the KG is built:
```bash
python main.py kg-stats
```
If Gene nodes = 0, run:
```bash
python main.py build-kg --sources string,pharos,dgidb
```

---

## 8. Page 5: About

A reference page. No interactive scoring occurs here.

### Contents

**Project description:** Brief overview of Agent4Target's purpose and approach.

**Scoring formula:** The final score equation displayed as a LaTeX formula:
```
final_score = 0.5 × PageRank_score + 0.5 × evidence_score
```
With a plain-English explanation of each component.

**Score interpretation table:** The five tiers (Tier 1–5) with score ranges, interpretations,
and recommended actions (prioritize / investigate / deprioritize / exclude).

**Evidence weights table:** The five evidence components with their weights (40%/25%/20%/
10%/5%) and the rationale for each weight, derived from DrugnomeAI's Boruta feature analysis.

**Data sources table:** All five external databases (Open Targets, STRING, DGIdb, PHAROS,
DepMap) with their access URLs and data types.

**DrugnomeAI reference:** Full citation for the reference paper:
> Raies et al. (2022). *Communications Biology*, DOI: 10.1038/s42003-022-04245-4

**Quick CLI reference:** A code block with the most common CLI commands, for users who
prefer the terminal.

---

## 9. Interpreting Results

### Score interpretation guide

| Score Range | Tier | Interpretation | Recommended Action |
|---|---|---|---|
| 0.85–1.00 | Tier 1 | Exceptional — likely Tclin or extremely close to it | Immediate prioritization |
| 0.70–0.84 | Tier 1 | Strong multi-evidence support | High priority for drug discovery programs |
| 0.50–0.69 | Tier 2 | Moderate evidence — warrants further investigation | Secondary consideration |
| 0.30–0.49 | Tier 3 | Limited evidence | Deprioritize unless specific hypothesis exists |
| 0.00–0.29 | Tier 4 | Poor evidence | Not recommended as primary target |

### What the individual score components tell you

**High PageRank, low evidence score:**
The gene is topologically close to known drug targets in the PPI network but has little
direct experimental validation (disease links, drugs, CRISPR data). This pattern is common
for Tbio and Tdark genes in important signaling pathways. Interpretation: biologically
plausible but lacking direct validation. Consider as a hypothesis-generating candidate.

**Low PageRank, high evidence score:**
The gene has direct experimental evidence (approved drug, strong disease link) but is
relatively isolated in the PPI network. This can occur for targets in less-studied biological
pathways that simply have not accumulated many interaction partners in STRING. Interpretation:
the direct evidence is solid; the low network position may reflect incomplete PPI coverage.

**High antibody score, low small molecule score:**
The gene encodes a membrane or secreted protein (is_membrane=True or is_secreted=True).
The mAb modality bonus applies. Interpretation: preferred candidate for antibody therapy;
less suitable for conventional small molecule drugs.

**High PROTAC score relative to small molecule:**
The gene is a member of a ubiquitin pathway (the 0.10 ubiquitin bonus applies). Interpretation:
may be accessible to PROTAC-based degrader approaches even if classical active sites are absent.

### Worked example: EGFR

EGFR (Epidermal Growth Factor Receptor) is the canonical positive control for the system.
Here is how its results should appear with a fully built KG:

**Expected scores:**
```
Overall Score:       0.9200 (Tier 1)
PageRank Score:      0.9000
Small Molecule:      0.9400
Antibody Score:      0.9100  (surface accessible — membrane protein bonus)
PROTAC Score:        0.8900
```

**PHAROS TDL badge:** Tclin (green)

**PPI Network tab:**
- ~47 neighbors at STRING confidence ≥ 0.4
- ~8 neighbors with is_known_drug_target = True
- Tclin Fraction: ~17.0%

Notable Tclin neighbors visible in the table:
- ERBB2 (confidence ~0.97) — trastuzumab target
- MET (confidence ~0.85) — crizotinib target
- ERBB3 (confidence ~0.92) — neratinib target

**Disease Associations tab:**
- Lung adenocarcinoma: score ~0.95
- Glioblastoma: score ~0.80
- Head and neck squamous cell carcinoma: score ~0.75

**Drug Interactions tab:**
- erlotinib (approved = True, inhibitor)
- gefitinib (approved = True, inhibitor)
- osimertinib (approved = True, inhibitor)

**DepMap tab:**
- Gene Effect Mean: approximately -0.45
- Selective: Yes (essential in ~8% of cell lines — predominantly lung cancer lines)

**Gauge chart:** Large green area in the 0.85–1.0 range.
**Radar chart:** Large, filled pentagon — strong across all five dimensions.

If your EGFR score is substantially below 0.70, it indicates that the KG build was incomplete:
- Check `python main.py kg-stats` to verify PPI edges and Tclin gene counts
- Run `python main.py build-kg --sources string,pharos` and re-score

### Worked example: a Tdark gene

Consider a hypothetical Tdark gene with no known drugs, no disease associations, and poor
PPI connectivity:

**Expected scores:**
```
Overall Score:       0.0500 (Tier 4)
PageRank Score:      0.0200
Small Molecule:      0.0500
Antibody Score:      0.0400
PROTAC Score:        0.0450
```

**PHAROS TDL badge:** Tdark (grey)

**PPI Network tab:** 0–3 neighbors, all low confidence, none known drug targets.

**Disease Associations tab:** "No disease associations found."

**Drug Interactions tab:** "No drug interactions found."

**DepMap tab:** "No DepMap data available."

**Gauge chart:** Needle pointing to the low red zone.
**Radar chart:** Small shape near the center — poor across all dimensions.

This is the expected output for a Tdark gene. A score of 0.05 does not mean the gene is
biologically unimportant — it means the evidence base for it as a drug target is currently
absent. It could become a high-priority candidate if further research reveals disease links.

---

## 10. Troubleshooting

### "Cannot connect to Neo4j or Redis" error on Score Gene or Batch Score pages

**Cause:** The Docker containers are not running.

**Fix:**
```bash
docker compose up -d
```
Wait 60–90 seconds, then refresh the GUI page and retry.

### Score is 0.0000 for a known gene (e.g., BRAF)

**Cause:** The gene is not in the Neo4j knowledge graph.

**Diagnosis:**
```bash
python main.py kg-stats
# Check: Gene nodes > 0, PPI edges > 0
```

**Fix:**
```bash
python main.py build-kg --sources string,pharos,dgidb
```
Then re-score in the GUI.

### No explanation shown despite checking the AI explanation box

**Cause:** `LLM_API_KEY` is not set in `.env`, or the key is invalid.

**Fix:**
1. Open `.env` in a text editor
2. Set `LLM_API_KEY=sk-your-actual-openai-key`
3. Restart the Streamlit server (`Ctrl+C` then `streamlit run gui/app.py`)

Note: The rule-based fallback explanation is always generated even without an API key.
The checkbox only controls whether the AI (LLM) version is shown vs. the rule-based version.
If the rule-based explanation is also absent, the gene likely had no evidence collected.

### Batch scoring is very slow

**Possible causes and fixes:**

1. **Too many workers for your machine:**
   Reduce the workers slider to 2 or 1. More workers means more RAM and CPU usage.

2. **Gene list is too large:**
   Batches of > 100 genes take significant time if the KG is not pre-built.
   Build the full KG first:
   ```bash
   python main.py build-kg --sources all
   ```
   After this, the KG fast-path avoids most API calls.

3. **Rate limiting from external APIs:**
   If the KG is not built, each gene triggers 5 parallel API calls. STRING and Open Targets
   rate-limit requests. Reduce workers to 2–3 to stay under rate limits.

4. **DepMap CSV not downloaded:**
   The DepMap CSV (~1 GB) is downloaded on first use to `data/depmap/`. If it has not been
   downloaded, the first batch run will be very slow. Run:
   ```bash
   python main.py build-kg --sources depmap
   ```
   to trigger the download once.

### KG Statistics page shows zero for everything

**Cause:** Neo4j is not running or the KG has not been built.

**Fix:**
```bash
# Check containers
docker compose ps

# If not running:
docker compose up -d

# Check KG from CLI
python main.py kg-stats

# If Gene nodes = 0, build the KG
python main.py build-kg --sources string,pharos,dgidb
```

### Health Check shows green but scoring still fails

**Cause:** The KG exists but is empty, or the gene queried is not in the KG.

**Diagnosis:** Run `python main.py kg-stats` and check that Gene nodes > 0 and PPI edges > 0.

If the KG is empty, build it. If the gene is simply not in the KG (possible with a limited
`--gene-file` build), the system will fall back to live API calls, which are slower but should
still produce a result.

### Streamlit error: "No module named 'plotly'"

```bash
pip install plotly
```

### Streamlit error: "Port 8501 is already in use"

Another Streamlit instance is already running on port 8501. Either close it, or launch on
a different port:

```bash
streamlit run gui/app.py --server.port 8502
```

Then open http://localhost:8502.

### "Error: Cannot find module 'gui/app.py'"

Make sure you are running the command from the `Agent4target` directory:

```bash
cd C:\Users\Binula\Desktop\Agent4target
streamlit run gui/app.py
```

---

*For the command-line interface documentation, see `docs/SETUP.md`.*
*For the scoring system explanation, see `docs/SCORING_EXPLAINED.md`.*
*For the science behind the scores, see `docs/THEORY_AND_CONCEPTS.md`.*
