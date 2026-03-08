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
