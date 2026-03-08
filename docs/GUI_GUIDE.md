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
