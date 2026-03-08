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
