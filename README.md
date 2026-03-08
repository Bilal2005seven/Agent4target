# Agent4Target

**Agent-based drug target identification using Personalized PageRank + LangGraph**

Given a human gene name, Agent4Target queries five scientific databases, builds a knowledge
graph, runs Personalized PageRank seeded on known drug targets, and produces an interpretable
druggability score — with a grounded plain-English explanation.

---

## Quick Start

```bash
# 1. Install
python -m venv .venv && .venv\Scripts\activate   # Windows
pip install -r requirements.txt
cp .env.example .env                              # add your OpenAI key (optional)

# 2. Start databases
docker compose up -d

# 3. Build the knowledge graph (one-time, ~20 min)
python main.py build-kg --sources string,pharos,dgidb

# 4. Score a gene
python main.py score EGFR --explain

# 5. Run tests
pytest tests/ -v
```

---

## Architecture

```
5 Data Sources → Neo4j KG → LangGraph Pipeline (4 nodes) → TargetReport JSON
                              Collect → Normalize → Score → Explain
                                                   ↑
                                          Personalized PageRank
                                          (seeded on Tclin targets)
```

## Data Sources

| Source | Data |
|---|---|
| Open Targets | Disease associations, approved drugs |
| STRING | Protein-protein interactions |
| DGIdb | Drug-gene interactions |
| PHAROS | TDL classification (Tclin/Tchem/Tbio/Tdark) |
| DepMap | CRISPR cancer essentiality |

## Scoring

`final_score = 0.5 × PageRank_score + 0.5 × evidence_score`

Evidence weights derived from DrugnomeAI (Raies et al., *Comm. Biology* 2022):
PPI(40%) + Disease(25%) + Approved drug(20%) + DepMap(10%) + Literature(5%)

## CLI Commands

```bash
python main.py build-kg --sources all
python main.py score EGFR --modality small_molecule --explain
python main.py score --batch genes.txt --output results.json
python main.py kg-stats
python main.py benchmark
```

## Documentation

See `docs/` for full documentation:
- `BEGINNERS_GUIDE.md` — A to Z plain-English explanation
- `ARCHITECTURE.md` — technical architecture
- `SETUP.md` — installation guide
- `CODE_REFERENCE.md` — API reference
- `DATA_SOURCES.md` — database deep-dive
- `SCORING_EXPLAINED.md` — scoring system explained

## Stack

Python 3.11 · Neo4j 5.x + APOC + GDS · Redis 7 · LangGraph · Pydantic v2 · Docker Compose

## Reference

DrugnomeAI: Raies et al. (2022), *Communications Biology*, DOI: 10.1038/s42003-022-04245-4
