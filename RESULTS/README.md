# Research Paper Results & Quantitative Analysis (`RESULTS/`)

This directory contains **14 distinct, single-topic 300 DPI figures** ([FIGURES_GUIDE.md](FIGURES_GUIDE.md)), clean CSV tables, formatted Markdown tables ([PAPER_TABLES.md](PAPER_TABLES.md)), LaTeX `booktabs` tables ([paper_tables.tex](paper_tables.tex)), and machine-readable metrics ([paper_metrics.json](paper_metrics.json)) computed directly from the integrated Bollywood Geospatial Knowledge Graph (`Dataset/integrated/`) and human review logs (`Dataset/song_review/decisions.csv`).

To regenerate all outputs from scratch after any dataset update:

```sh
python Queries/build_integrated_graph.py
python Queries/generate_paper_results.py
```

---

## Directory Index

- **Figure Guide & Captions**: [FIGURES_GUIDE.md](FIGURES_GUIDE.md) — Complete documentation, captions, and takeaways for all 14 figures in `figures/` (`fig01_*.png` through `fig14_*.png`).
- **Formatted Markdown Tables**: [PAPER_TABLES.md](PAPER_TABLES.md) — Five ready-to-copy tables with ontology mappings (`gwm:`), counts ($n$), and 2-decimal percentages (%).
- **LaTeX Tables**: [paper_tables.tex](paper_tables.tex) — Ready-to-paste `\begin{table}` blocks using `booktabs`.
- **Machine-Readable Metrics**: [paper_metrics.json](paper_metrics.json) — Complete JSON summary of all computed metrics.
- **Backing CSVs (`tables/`)**:
  - [entity_edge_summary.csv](tables/entity_edge_summary.csv)
  - [graph_topology_summary.csv](tables/graph_topology_summary.csv)
  - [geospatial_precision_summary.csv](tables/geospatial_precision_summary.csv)
  - [multihop_top_people.csv](tables/multihop_top_people.csv)
  - [top_filming_vs_narrative_places.csv](tables/top_filming_vs_narrative_places.csv)
  - [heritage_proximity_stats.csv](tables/heritage_proximity_stats.csv)
  - [real_vs_fake_breakdown.csv](tables/real_vs_fake_breakdown.csv)
  - [decade_internationalization.csv](tables/decade_internationalization.csv)

---

## Headline Numbers at a Glance

| Dimension | Key Result |
|---|---|
| **Knowledge Graph Scale** | **125,223** catalogued entities (**9,510** films, **20,069** songs, **42,606** people, **44,416** characters, **8,603** places, **19** genres) and **244,989** sourced claims |
| **Graph Topology** | **117,128** active connected nodes ($\deg \ge 1$), **233,248** unique undirected edges, **95.51%** in Largest Connected Component, $\gamma \approx 1.76$ |
| **Geospatial Completeness** | **85.89%** of places geocoded (**7,389 / 8,603**); **81.39%** of filming claims and **95.10%** of narrative claims geocoded |
| **Heritage Multi-Hop** | **50** linked UNESCO heritage sites $\rightarrow$ **74** films $\rightarrow$ **284** songs & **689** cast/crew $\rightarrow$ **340** co-filmed places |
| **Song-Inheritance Guardrail** | Only **49 / 6,350 (0.77%)** songs in filming-linked films have explicit `gwm:songFilmedAt` evidence |
| **Scraper Audit (437 rows)** | **52 (11.90%)** verified source-supported vs. **366 (83.75%)** rejected as generic/false positives or duplicates |
| **Real vs. Fictional Country** | Across **1,042** dual-labeled films: **554 (53.17%)** exact match, **398 (38.20%)** partial overlap, **90 (8.64%)** complete divergence |
| **Internationalization Peak** | **39.58%** international filming claims in the 2000s (up from **12.91%** in the 1990s) |
