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
