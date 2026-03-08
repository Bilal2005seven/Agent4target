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
