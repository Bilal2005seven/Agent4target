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
