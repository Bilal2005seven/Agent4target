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
