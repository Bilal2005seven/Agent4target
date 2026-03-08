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
