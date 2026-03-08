"""
Agent4Target — Streamlit GUI
Run with: streamlit run gui/app.py
"""
from __future__ import annotations

import sys
from pathlib import Path

# Make sure the project root is importable regardless of cwd
sys.path.insert(0, str(Path(__file__).parent.parent))

import streamlit as st

st.set_page_config(
    page_title="Agent4Target",
    page_icon="🎯",
    layout="wide",
    initial_sidebar_state="expanded",
)


# ---------------------------------------------------------------------------
# Orchestrator — cached so it is created only once per Streamlit session
# ---------------------------------------------------------------------------

@st.cache_resource
def get_orchestrator():
    """Return a live Orchestrator, or None if services are unavailable."""
    try:
        from pipeline.orchestrator import Orchestrator  # noqa: PLC0415
        return Orchestrator()
    except Exception:
        return None


# ---------------------------------------------------------------------------
# Shared helpers
# ---------------------------------------------------------------------------

_TDL_COLORS: dict[str, str] = {
    "Tclin": "#28a745",
    "Tchem": "#007bff",
    "Tbio": "#fd7e14",
    "Tdark": "#6c757d",
}

_SCORE_COLOR_RANGES = [
    (0.8, "#28a745"),   # green
    (0.6, "#8bc34a"),   # light-green
    (0.4, "#ffc107"),   # yellow
    (0.0, "#dc3545"),   # red
]


def _score_color(score: float) -> str:
    for threshold, color in _SCORE_COLOR_RANGES:
        if score >= threshold:
            return color
    return "#dc3545"


def _tdl_badge(tdl: str) -> None:
    """Render a coloured TDL badge using st.markdown."""
    color = _TDL_COLORS.get(tdl, "#6c757d")
    st.markdown(
        f'<span style="background-color:{color};color:white;padding:4px 12px;'
        f'border-radius:12px;font-weight:bold;font-size:0.9em;">{tdl}</span>',
        unsafe_allow_html=True,
    )


def _make_gauge(score: float, title: str):
    """Return a Plotly gauge figure."""
    import plotly.graph_objects as go  # noqa: PLC0415

    color = _score_color(score)
    fig = go.Figure(
        go.Indicator(
            mode="gauge+number+delta",
            value=round(score, 4),
            number={"valueformat": ".4f", "font": {"size": 40}},
            title={"text": title, "font": {"size": 16}},
            gauge={
                "axis": {"range": [0, 1], "tickwidth": 1, "tickcolor": "darkgray"},
                "bar": {"color": color},
                "bgcolor": "white",
                "borderwidth": 2,
                "bordercolor": "gray",
                "steps": [
                    {"range": [0.0, 0.4], "color": "#fde8e8"},
                    {"range": [0.4, 0.7], "color": "#fff8e1"},
                    {"range": [0.7, 1.0], "color": "#e8f5e9"},
                ],
                "threshold": {
                    "line": {"color": "#333333", "width": 4},
                    "thickness": 0.8,
                    "value": score,
                },
            },
        )
    )
    fig.update_layout(
        height=320,
        margin={"l": 20, "r": 20, "t": 60, "b": 20},
        paper_bgcolor="rgba(0,0,0,0)",
    )
    return fig


def _make_radar(report) -> object:
    """Return a Plotly radar/spider chart for the five score dimensions."""
    import plotly.graph_objects as go  # noqa: PLC0415

    categories = ["Overall", "Small Mol", "Antibody", "PROTAC", "PageRank"]
    values = [
        report.overall_score,
        report.small_molecule_score,
        report.antibody_score,
        report.protac_score,
        report.pagerank_score,
    ]
    # Close the polygon
    categories_closed = categories + [categories[0]]
    values_closed = values + [values[0]]

    fig = go.Figure(
        go.Scatterpolar(
            r=values_closed,
            theta=categories_closed,
            fill="toself",
            fillcolor="rgba(0, 119, 182, 0.25)",
            line={"color": "#0077b6", "width": 2},
            name=report.gene_symbol,
        )
    )
    fig.update_layout(
        polar={
            "radialaxis": {
                "visible": True,
                "range": [0, 1],
                "tickformat": ".2f",
                "gridcolor": "#e0e0e0",
            },
            "angularaxis": {"gridcolor": "#e0e0e0"},
        },
        showlegend=False,
        height=320,
        margin={"l": 60, "r": 60, "t": 40, "b": 40},
        paper_bgcolor="rgba(0,0,0,0)",
    )
    return fig


def _color_score_df(val: float) -> str:
    """Pandas Styler function — colours a score cell."""
    color = _score_color(val)
    return f"background-color:{color}22;color:{color};font-weight:bold"


# ---------------------------------------------------------------------------
# Page renderers
# ---------------------------------------------------------------------------

def page_score_gene(orch) -> None:
    st.title("🎯 Score a Drug Target")

    if orch is None:
        st.error(
            "Cannot connect to Neo4j or Redis. "
            "Run `docker compose up -d` then `python main.py health`."
        )
        return

    col1, col2 = st.columns([3, 1])
    with col1:
        gene_input = st.text_input(
            "Gene symbol or Ensembl ID",
            placeholder="e.g. EGFR, BRAF, TP53",
            key="sg_gene_input",
        )
    with col2:
        modality = st.selectbox(
            "Drug modality",
            ["small_molecule", "monoclonal_antibody", "protac"],
            key="sg_modality",
        )

    show_explain = st.checkbox(
        "Include AI explanation (requires LLM_API_KEY)",
        key="sg_show_explain",
    )

    run_clicked = st.button("Score Gene", type="primary", key="sg_run")

    # Retrieve cached report if available
    report = st.session_state.get("last_report")

    if run_clicked and gene_input.strip():
        gene = gene_input.strip()
        with st.spinner(f"Scoring {gene}…"):
            try:
                report = orch.run(gene)
                st.session_state["last_report"] = report
            except Exception as exc:
                st.error(str(exc))
                return
    elif run_clicked and not gene_input.strip():
        st.warning("Please enter a gene symbol or Ensembl ID.")
        return

    if report is None:
        st.info("Enter a gene symbol above and click **Score Gene** to begin.")
        return

    st.markdown("---")

    # ---- Charts --------------------------------------------------------
    modality_score_map = {
        "small_molecule": report.small_molecule_score,
        "monoclonal_antibody": report.antibody_score,
        "protac": report.protac_score,
    }
    modality_label_map = {
        "small_molecule": "Small Molecule",
        "monoclonal_antibody": "Monoclonal Antibody",
        "protac": "PROTAC",
    }
    selected_score = modality_score_map.get(modality, report.small_molecule_score)
    selected_label = modality_label_map.get(modality, modality)

    chart_left, chart_right = st.columns([2, 3])
    with chart_left:
        gauge_title = f"{report.gene_symbol} — {selected_label} Score"
        st.plotly_chart(_make_gauge(selected_score, gauge_title), use_container_width=True)
    with chart_right:
        st.plotly_chart(_make_radar(report), use_container_width=True)

    # ---- Score metrics -------------------------------------------------
    m1, m2, m3, m4, m5 = st.columns(5)
    m1.metric("Overall Score", f"{report.overall_score:.4f}")
    m2.metric("PageRank Score", f"{report.pagerank_score:.4f}")
    m3.metric("Small Molecule", f"{report.small_molecule_score:.4f}")
    m4.metric("Antibody", f"{report.antibody_score:.4f}")
    m5.metric("PROTAC", f"{report.protac_score:.4f}")

    st.markdown("**PHAROS TDL:**")
    _tdl_badge(report.pharos_tdl)
    st.markdown("")  # spacer

    # ---- Evidence tabs -------------------------------------------------
    ev = report.evidence
    tab_ppi, tab_dis, tab_drug, tab_dep, tab_paths = st.tabs(
        ["PPI Network", "Disease Associations", "Drug Interactions", "DepMap", "Supporting Paths"]
    )

    with tab_ppi:
        import pandas as pd  # noqa: PLC0415

        c1, c2 = st.columns(2)
        c1.metric("Total Neighbors", len(ev.ppi_neighbors))
        c2.metric(
            "Tclin Fraction",
            f"{ev.tclin_neighbor_fraction * 100:.1f}%",
        )
        if ev.ppi_neighbors:
            ppi_rows = [
                {
                    "gene_symbol": n.gene_symbol,
                    "confidence": n.confidence,
                    "is_known_drug_target": n.is_known_drug_target,
                }
                for n in sorted(ev.ppi_neighbors, key=lambda x: x.confidence, reverse=True)
            ]
            ppi_df = pd.DataFrame(ppi_rows)

            def _color_drug_target(val: bool) -> str:
                return "background-color:#c3e6cb;color:#155724;font-weight:bold" if val else ""

            styled = ppi_df.style.applymap(_color_drug_target, subset=["is_known_drug_target"])
            st.dataframe(styled, use_container_width=True, hide_index=True)
        else:
            st.info("No PPI neighbors found.")

    with tab_dis:
        import pandas as pd  # noqa: PLC0415
        import plotly.express as px  # noqa: PLC0415

        if ev.disease_associations:
            dis_rows = [
                {
                    "disease_name": d.disease_name,
                    "score": d.score,
                    "evidence_types": ", ".join(d.evidence_types),
                }
                for d in sorted(ev.disease_associations, key=lambda x: x.score, reverse=True)
            ]
            dis_df = pd.DataFrame(dis_rows)
            st.dataframe(dis_df, use_container_width=True, hide_index=True)

            top10 = dis_df.head(10)
            fig_bar = px.bar(
                top10,
                x="score",
                y="disease_name",
                orientation="h",
                color="score",
                color_continuous_scale="RdYlGn",
                range_color=[0, 1],
                title="Top 10 Disease Associations",
                labels={"score": "Association Score", "disease_name": "Disease"},
            )
            fig_bar.update_layout(
                yaxis={"categoryorder": "total ascending"},
                coloraxis_showscale=False,
                height=350,
                margin={"l": 20, "r": 20, "t": 50, "b": 20},
                paper_bgcolor="rgba(0,0,0,0)",
            )
            st.plotly_chart(fig_bar, use_container_width=True)
        else:
            st.info("No disease associations found.")

    with tab_drug:
        import pandas as pd  # noqa: PLC0415

        total_drugs = len(ev.drug_interactions)
        approved_drugs = sum(1 for d in ev.drug_interactions if d.approved)
        c1, c2 = st.columns(2)
        c1.metric("Total Drugs", total_drugs)
        c2.metric("Approved Drugs", approved_drugs)

        if ev.drug_interactions:
            drug_rows = [
                {
                    "drug_name": d.drug_name,
                    "drug_chembl_id": d.drug_chembl_id,
                    "interaction_type": d.interaction_type,
                    "approved": d.approved,
                }
                for d in ev.drug_interactions
            ]
            drug_df = pd.DataFrame(drug_rows)

            def _color_approved(val: bool) -> str:
                return "background-color:#c3e6cb;color:#155724;font-weight:bold" if val else ""

            styled_drug = drug_df.style.applymap(_color_approved, subset=["approved"])
            st.dataframe(styled_drug, use_container_width=True, hide_index=True)
        else:
            st.info("No drug interactions found.")

    with tab_dep:
        if ev.depmap is not None:
            dm = ev.depmap
            c1, c2, c3 = st.columns(3)
            c1.metric("Gene Effect Mean", f"{dm.gene_effect_mean:.4f}")
            c2.metric("Dependent Lines", dm.n_dependent_lines)
            c3.metric("Selective", "Yes" if dm.is_selective else "No")
        else:
            st.info("No DepMap data available for this gene.")

    with tab_paths:
        import pandas as pd  # noqa: PLC0415

        if report.supporting_paths:
            path_rows = [
                {
                    "from_gene": p.from_gene,
                    "to_gene": p.to_gene,
                    "relationship": p.relationship,
                    "confidence": p.confidence,
                    "source_db": p.source_db,
                }
                for p in report.supporting_paths
            ]
            st.dataframe(pd.DataFrame(path_rows), use_container_width=True, hide_index=True)
        else:
            st.info("No supporting paths.")

    # ---- AI Explanation ------------------------------------------------
    if show_explain and report.explanation:
        exp = report.explanation
        if exp.summary:
            st.subheader("AI Explanation")
            st.info(exp.summary)
            for bullet in exp.top_evidence:
                st.write(f"• {bullet}")
            for warning in exp.warnings:
                st.warning(warning)

    # ---- Download button -----------------------------------------------
    st.markdown("---")
    st.download_button(
        label="Download JSON",
        data=report.to_json(),
        file_name=f"{report.gene_symbol}_report.json",
        mime="application/json",
    )


def page_batch_score(orch) -> None:
    st.title("📋 Batch Gene Scoring")

    if orch is None:
        st.error(
            "Cannot connect to Neo4j or Redis. "
            "Run `docker compose up -d` then `python main.py health`."
        )
        return

    input_method = st.radio(
        "Input method",
        ["Paste gene list", "Upload file"],
        horizontal=True,
        key="bs_input_method",
    )

    genes_raw: str = ""
    if input_method == "Paste gene list":
        genes_raw = st.text_area(
            "Genes (one per line)",
            height=200,
            placeholder="EGFR\nBRAF\nTP53\n...",
            key="bs_text_area",
        )
    else:
        uploaded = st.file_uploader(
            "Gene list (.txt, one per line)",
            type=["txt"],
            key="bs_uploader",
        )
        if uploaded is not None:
            genes_raw = uploaded.read().decode("utf-8", errors="replace")

    col_mod, col_workers = st.columns([2, 1])
    with col_mod:
        modality = st.selectbox(
            "Drug modality (for ranking)",
            ["small_molecule", "monoclonal_antibody", "protac"],
            key="bs_modality",
        )
    with col_workers:
        workers = st.slider("Parallel workers", min_value=1, max_value=8, value=4, key="bs_workers")

    run_clicked = st.button("Run Batch Scoring", type="primary", key="bs_run")

    if not run_clicked:
        return

    # Parse gene list
    gene_list = [g.strip() for g in genes_raw.splitlines() if g.strip()]
    if not gene_list:
        st.warning("No genes provided. Please paste or upload a gene list.")
        return

    if len(gene_list) > 50:
        st.warning(f"You have {len(gene_list)} genes — this may take several minutes.")

    # Run batch
    progress_bar = st.progress(0)
    status_text = st.empty()

    with st.spinner(f"Scoring {len(gene_list)} genes with {workers} workers…"):
        try:
            reports = orch.run_batch(gene_list, max_workers=workers)
        except Exception as exc:
            st.error(str(exc))
            return

    progress_bar.progress(1.0)
    status_text.text(f"Completed {len(reports)} / {len(gene_list)} genes.")

    if not reports:
        st.error("No genes were scored successfully.")
        return

    import pandas as pd  # noqa: PLC0415
    import plotly.express as px  # noqa: PLC0415

    st.success(f"Scored {len(reports)} genes successfully.")

    # Summary metrics
    import numpy as np  # noqa: PLC0415

    scores = [r.overall_score for r in reports]
    approved_count = sum(1 for r in reports if r.evidence.has_approved_drug)
    high_score_count = sum(1 for s in scores if s >= 0.8)

    sm1, sm2, sm3, sm4 = st.columns(4)
    sm1.metric("Total Genes", len(reports))
    sm2.metric("Mean Score", f"{float(np.mean(scores)):.4f}")
    sm3.metric("Genes ≥ 0.8", high_score_count)
    sm4.metric("With Approved Drug", approved_count)

    # Build display DataFrame
    modality_col_map = {
        "small_molecule": "small_molecule_score",
        "monoclonal_antibody": "antibody_score",
        "protac": "protac_score",
    }
    mod_col = modality_col_map.get(modality, "small_molecule_score")

    rows = []
    for rank, r in enumerate(reports, start=1):
        rows.append(
            {
                "rank": rank,
                "gene_symbol": r.gene_symbol,
                "pharos_tdl": r.pharos_tdl,
                "overall_score": round(r.overall_score, 4),
                "pagerank_score": round(r.pagerank_score, 4),
                "small_molecule_score": round(r.small_molecule_score, 4),
                "has_approved_drug": r.evidence.has_approved_drug,
            }
        )
    batch_df = pd.DataFrame(rows)

    styled_batch = batch_df.style.applymap(
        _color_score_df, subset=["overall_score"]
    )
    st.dataframe(styled_batch, use_container_width=True, hide_index=True)

    # Histogram
    fig_hist = px.histogram(
        batch_df,
        x="overall_score",
        nbins=20,
        title="Distribution of Overall Scores",
        labels={"overall_score": "Overall Score", "count": "Genes"},
        color_discrete_sequence=["#0077b6"],
    )
    fig_hist.update_layout(
        height=300,
        margin={"l": 20, "r": 20, "t": 50, "b": 20},
        paper_bgcolor="rgba(0,0,0,0)",
    )
    st.plotly_chart(fig_hist, use_container_width=True)

    # Download buttons
    import json  # noqa: PLC0415

    dl_col1, dl_col2 = st.columns(2)
    with dl_col1:
        st.download_button(
            label="Download CSV",
            data=batch_df.to_csv(index=False),
            file_name="batch_results.csv",
            mime="text/csv",
        )
    with dl_col2:
        json_data = json.dumps(
            [r.model_dump(mode="json") for r in reports], indent=2
        )
        st.download_button(
            label="Download JSON",
            data=json_data,
            file_name="batch_results.json",
            mime="application/json",
        )


def page_kg_statistics() -> None:
    st.title("🗄️ Knowledge Graph Statistics")

    refresh = st.button("Refresh Statistics", key="kg_refresh")

    @st.cache_data(ttl=300, show_spinner=False)
    def _fetch_stats() -> dict[str, int] | None:
        """Query Neo4j for KG statistics. Returns None on error."""
        try:
            from neo4j import GraphDatabase  # noqa: PLC0415
            from config.settings import settings  # noqa: PLC0415

            queries: dict[str, str] = {
                "Gene nodes": "MATCH (g:Gene) RETURN count(g) AS n",
                "Drug nodes": "MATCH (d:Drug) RETURN count(d) AS n",
                "Disease nodes": "MATCH (d:Disease) RETURN count(d) AS n",
                "PPI edges": "MATCH ()-[r:INTERACTS_WITH]-() RETURN count(r)/2 AS n",
                "Drug-Gene edges": "MATCH ()-[r:TARGETS]->() RETURN count(r) AS n",
                "Disease-Gene edges": "MATCH ()-[r:ASSOCIATED_WITH]->() RETURN count(r) AS n",
                "Tclin genes": "MATCH (g:Gene {pharos_tdl: 'Tclin'}) RETURN count(g) AS n",
                "Tchem genes": "MATCH (g:Gene {pharos_tdl: 'Tchem'}) RETURN count(g) AS n",
                "Tbio genes": "MATCH (g:Gene {pharos_tdl: 'Tbio'}) RETURN count(g) AS n",
                "Tdark genes": "MATCH (g:Gene {pharos_tdl: 'Tdark'}) RETURN count(g) AS n",
            }

            driver = GraphDatabase.driver(
                settings.neo4j_uri,
                auth=(settings.neo4j_user, settings.neo4j_password),
            )
            results: dict[str, int] = {}
            with driver.session() as session:
                for label, cypher in queries.items():
                    record = session.run(cypher).single()
                    results[label] = int(record["n"]) if record else 0
            driver.close()
            return results
        except Exception as exc:
            return {"_error": str(exc)}  # type: ignore[dict-item]

    if refresh:
        _fetch_stats.clear()

    stats = _fetch_stats()

    if stats is None:
        st.error("Could not retrieve statistics. Ensure Neo4j is running.")
        return

    if "_error" in stats:
        st.error(f"Neo4j error: {stats['_error']}")
        return

    # Top-level metrics
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Gene Nodes", f"{stats.get('Gene nodes', 0):,}")
    c2.metric("Drug Nodes", f"{stats.get('Drug nodes', 0):,}")
    c3.metric("Disease Nodes", f"{stats.get('Disease nodes', 0):,}")
    c4.metric("PPI Edges", f"{stats.get('PPI edges', 0):,}")

    # TDL bar chart
    import pandas as pd  # noqa: PLC0415
    import plotly.express as px  # noqa: PLC0415

    tdl_labels = ["Tclin", "Tchem", "Tbio", "Tdark"]
    tdl_values = [
        stats.get("Tclin genes", 0),
        stats.get("Tchem genes", 0),
        stats.get("Tbio genes", 0),
        stats.get("Tdark genes", 0),
    ]
    tdl_colors = [_TDL_COLORS[t] for t in tdl_labels]

    fig_tdl = px.bar(
        x=tdl_labels,
        y=tdl_values,
        color=tdl_labels,
        color_discrete_map=_TDL_COLORS,
        title="Gene Count by PHAROS TDL",
        labels={"x": "TDL", "y": "Gene Count"},
    )
    fig_tdl.update_layout(
        showlegend=False,
        height=350,
        margin={"l": 20, "r": 20, "t": 50, "b": 20},
        paper_bgcolor="rgba(0,0,0,0)",
    )
    st.plotly_chart(fig_tdl, use_container_width=True)

    # Full stats table
    st.subheader("Full Statistics")
    stats_rows = [{"Metric": k, "Count": f"{v:,}"} for k, v in stats.items()]
    st.dataframe(pd.DataFrame(stats_rows), use_container_width=True, hide_index=True)


def page_health_check() -> None:
    st.title("❤️ Service Health")

    run_check = st.button("Check Health", type="primary", key="hc_run")

    if not run_check:
        st.info("Click **Check Health** to test connectivity to all services.")
        return

    with st.spinner("Running health checks…"):
        try:
            from pipeline.health import check_all  # noqa: PLC0415

            results = check_all(raise_on_failure=False)
        except Exception as exc:
            st.error(f"Health check module error: {exc}")
            return

    any_failed = False
    for ok, msg in results:
        if ok:
            st.success(f"✓ {msg}")
        else:
            st.error(f"✗ {msg}")
            any_failed = True

    if any_failed:
        st.markdown("---")
        st.subheader("How to fix")
        with st.expander("Neo4j is down"):
            st.code("docker compose up -d", language="bash")
            st.write(
                "This will start Neo4j (and Redis) as Docker containers. "
                "Wait ~30 seconds for Neo4j to initialise, then re-run the health check."
            )
        with st.expander("Redis is down"):
            st.code("docker compose up -d", language="bash")
            st.write(
                "Redis is started by the same Docker Compose stack. "
                "After starting, re-run the health check."
            )
        with st.expander("Still failing?"):
            st.write(
                "Check that Docker Desktop is running. "
                "Then inspect logs with:"
            )
            st.code("docker compose logs neo4j\ndocker compose logs redis", language="bash")
    else:
        st.success("All services are healthy.")


def page_about() -> None:
    st.title("ℹ️ About Agent4Target")

    st.markdown(
        """
**Agent4Target** is an AI-powered drug target identification system that integrates
protein-protein interaction networks, disease associations, drug interactions,
CRISPR essentiality data, and PHAROS annotations to rank candidate drug targets.

Built on a knowledge graph (Neo4j) with multi-source biological evidence, it
provides druggability scores across three therapeutic modalities:
**small molecules**, **monoclonal antibodies**, and **PROTACs**.
        """
    )

    st.markdown("---")
    st.subheader("Scoring Formula")
    st.latex(
        r"\text{final\_score} = 0.5 \times \text{PageRank\_score} + 0.5 \times \text{evidence\_score}"
    )
    st.write(
        "PageRank score measures network proximity to known drug targets (Tclin seeds). "
        "Evidence score is a weighted combination of biological evidence signals."
    )

    st.markdown("---")
    st.subheader("Score Interpretation")
    import pandas as pd  # noqa: PLC0415

    tier_df = pd.DataFrame(
        {
            "Tier": ["Tier 1", "Tier 2", "Tier 3", "Tier 4", "Tier 5"],
            "Score Range": ["≥ 0.80", "0.60 – 0.79", "0.40 – 0.59", "0.20 – 0.39", "< 0.20"],
            "Interpretation": [
                "Excellent — strong multi-source evidence, high confidence",
                "Good — solid evidence, warrants further investigation",
                "Moderate — some supporting evidence, use caution",
                "Weak — limited evidence, exploratory only",
                "Poor — insufficient evidence",
            ],
            "Action": [
                "Prioritise for validation",
                "Include in hit list",
                "Secondary consideration",
                "Deprioritise",
                "Exclude",
            ],
        }
    )
    st.dataframe(tier_df, use_container_width=True, hide_index=True)

    st.markdown("---")
    st.subheader("Evidence Weights")
    weights_df = pd.DataFrame(
        {
            "Evidence Source": [
                "PPI Network (STRING)",
                "Disease Associations (Open Targets)",
                "Drug Interactions (DGIdb / ChEMBL)",
                "CRISPR Essentiality (DepMap)",
                "Literature / Other",
            ],
            "Weight": ["40%", "25%", "20%", "10%", "5%"],
            "Rationale": [
                "Network centrality among known targets is the strongest druggability predictor",
                "Disease linkage indicates clinical relevance",
                "Prior drug activity validates chemical tractability",
                "Selective essentiality identifies cancer-specific vulnerabilities",
                "Supporting publications and co-mentions",
            ],
        }
    )
    st.dataframe(weights_df, use_container_width=True, hide_index=True)

    st.markdown("---")
    st.subheader("Data Sources")
    sources_df = pd.DataFrame(
        {
            "Database": ["Open Targets", "STRING", "DGIdb", "PHAROS", "DepMap"],
            "Version / URL": [
                "GraphQL API — platform.opentargets.org",
                "v12 REST API — string-db.org",
                "v5 GraphQL API — dgidb.org",
                "REST API — pharos.nih.gov",
                "CSV download — depmap.org",
            ],
            "Data Type": [
                "Disease-gene associations, evidence types",
                "Protein-protein interaction confidence scores",
                "Drug-gene interactions, approved status",
                "Target Development Level (TDL) classifications",
                "Genome-wide CRISPR gene effect scores",
            ],
        }
    )
    st.dataframe(sources_df, use_container_width=True, hide_index=True)

    st.markdown("---")
    st.subheader("Reference")
    st.markdown(
        """
**DrugnomeAI** — the methodological foundation for this system's druggability scoring approach:

> Raies, A., Tulodziecka, E., Stainer, J., Middleton, L., Dhindsa, R. S., Hill, S., Engkvist, O.,
> Harper, A. R., Petrovski, S., & Vitsios, D. (2022).
> *DrugnomeAI is an ensemble machine-learning framework for predicting druggability of candidate
> drug targets.* **Communications Biology**, 5(1), 1291.
> https://doi.org/10.1038/s42003-022-04245-4

Key findings: Gradient Boosting achieved AUC 0.97–0.99. Protein-protein interaction network
features were the strongest predictors of druggability. First ML model for PROTAC druggability.
        """
    )

    st.markdown("---")
    st.subheader("Quick Reference — CLI")
    st.code(
        """\
# Start services
docker compose up -d

# Check service health
python main.py health

# Score a single gene
python main.py query "EGFR"

# Run batch scoring
python main.py ingest

# Launch this GUI
streamlit run gui/app.py
""",
        language="bash",
    )


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main() -> None:
    # Sidebar
    with st.sidebar:
        st.markdown(
            """
            <div style="text-align:center;padding:1rem 0 0.5rem;">
                <span style="font-size:2.5rem;">🎯</span><br>
                <strong style="font-size:1.2rem;">Agent4Target</strong><br>
                <span style="color:#888;font-size:0.85rem;">Drug Target Identification</span>
            </div>
            """,
            unsafe_allow_html=True,
        )
        st.markdown("---")

        page = st.sidebar.radio(
            "Navigation",
            [
                "🎯 Score Gene",
                "📋 Batch Score",
                "🗄️ KG Statistics",
                "❤️ Health Check",
                "ℹ️ About",
            ],
            key="nav_page",
        )

        st.markdown("---")
        st.caption("Powered by Neo4j · LangGraph · OpenAI")

    orch = get_orchestrator()

    if page == "🎯 Score Gene":
        page_score_gene(orch)
    elif page == "📋 Batch Score":
        page_batch_score(orch)
    elif page == "🗄️ KG Statistics":
        page_kg_statistics()
    elif page == "❤️ Health Check":
        page_health_check()
    elif page == "ℹ️ About":
        page_about()


if __name__ == "__main__":
    main()
