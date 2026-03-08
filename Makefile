.PHONY: up down health build-kg score test benchmark clean

# ── Docker ──────────────────────────────────────────────────────────────────
up:
	docker compose up -d

down:
	docker compose down

# ── Health ──────────────────────────────────────────────────────────────────
health:
	python main.py health

# ── Knowledge Graph ─────────────────────────────────────────────────────────
build-kg:
	python main.py build-kg --sources string,pharos,dgidb

build-kg-all:
	python main.py build-kg --sources all

kg-stats:
	python main.py kg-stats

# Fetch full ~20K human gene list and save to data/genes.csv
gene-list:
	python -m utils.gene_list

# ── Scoring ─────────────────────────────────────────────────────────────────
# Usage: make score GENE=EGFR
score:
	python main.py score $(GENE) --explain

# ── Tests ───────────────────────────────────────────────────────────────────
test:
	pytest tests/ -v --tb=short

test-fast:
	pytest tests/ -v --tb=short -x

# ── Benchmark ───────────────────────────────────────────────────────────────
benchmark:
	python main.py benchmark

# ── Setup ───────────────────────────────────────────────────────────────────
install:
	pip install -r requirements.txt

setup: install up
	@echo "Waiting for Neo4j to start..."
	sleep 15
	$(MAKE) health

# ── Clean ───────────────────────────────────────────────────────────────────
clean:
	find . -type d -name __pycache__ -exec rm -rf {} + 2>/dev/null || true
	find . -name "*.pyc" -delete 2>/dev/null || true
	rm -f results*.json
