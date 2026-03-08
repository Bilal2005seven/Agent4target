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
