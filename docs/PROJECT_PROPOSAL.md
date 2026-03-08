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
