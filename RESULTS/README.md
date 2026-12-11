# Research Paper Results & Quantitative Analysis (`RESULTS/`)

This directory contains publication-ready figures, structured CSV tables, and exact machine-readable metrics generated directly from the integrated Bollywood Geospatial Knowledge Graph (`Dataset/integrated/`) and human review logs (`Dataset/song_review/`).

To regenerate all figures and tables from scratch after any dataset update:

```sh
python Queries/build_integrated_graph.py
python Queries/generate_paper_results.py
```

---

## Summary of Key Findings

### 1. Dataset & Knowledge Graph Scale
- **Figure**: [01_dataset_and_kg_overview.png](figures/01_dataset_and_kg_overview.png) | **Table**: [entity_edge_summary.csv](tables/entity_edge_summary.csv)
- The 1970–2025 integrated graph contains **9,510 canonical films**, **20,069 songs**, **42,606 people**, **44,416 film-scoped characters**, **8,603 places** (7,389 geocoded), **19 genres**, and **244,989 sourced claims** (236,672 distinct relationships).
- Film coverage peaks in **2023** (418 films), with **1,720 films** having verified filming locations (`gwm:filmedAt`) and **1,609 films** having narrative settings (`gwm:setIn`).

### 2. Knowledge Graph Topology & Multi-Relational Structure
- **Figure**: [02_graph_topology_and_visualization.png](figures/02_graph_topology_and_visualization.png)
- Collapsing multi-edges into an undirected structural graph yields **117,128 nodes** and **233,248 unique edges**, with a **mean degree of 3.983**, **median degree of 2.0**, and **max degree of 3,805** (a heavy-tailed, hub-dominated degree distribution).
- Panel B visualizes the multi-relational ego subgraph of *Fanaa (2006)*, illustrating how `Film`, `Place`, `HeritageSite`, `Song`, `Person`, and `Genre` nodes connect through typed relations (`filmedAt`, `setIn`, `songFilmedAt`, `inFilm`, `castMember`, `hasGenre`).

### 3. Multi-Hop Reasoning & Song-Inheritance Guardrail
- **Figure**: [03_multihop_analysis.png](figures/03_multihop_analysis.png) | **Table**: [multihop_top_people.csv](tables/multihop_top_people.csv)
- **2-Hop (`Person -> Film -> Place`)**: Traversing cast/director credits to filming locations quantifies each artist's geographic footprint across films and countries.
- **Multi-Hop Expansion from UNESCO Heritage Sites**: Starting from **50 linked heritage sites**, 1-hop traversal reaches **74 films**, 2-hop traversal reaches **284 film-linked songs** and **689 cast/directors**, and 3-hop traversal reaches **340 co-filmed places**.
- **Preventing False Song-Location Inheritance**: While **6,350 songs** belong to films that have filming-location records, only **49 songs** (54 claims) have explicit, source-supported `song_filming` evidence—demonstrating why naively inheriting `Film -> Place` edges onto songs would introduce thousands of unverified claims.

### 4. Global Geospatial Distribution & Heritage Proximity
- **Figure**: [04_geospatial_distribution.png](figures/04_geospatial_distribution.png) | **Tables**: [top_filming_vs_narrative_places.csv](tables/top_filming_vs_narrative_places.csv), [heritage_proximity_stats.csv](tables/heritage_proximity_stats.csv)
- **7,389 geocoded places** span India and international filming hubs (UK, USA, UAE, Switzerland, Thailand, South Africa, etc.).
- **Heritage Proximity**: Among geocoded filming locations, **70 places lie within 5 km** and **125 places lie within 25 km** of a UNESCO World Heritage property (median distance **69.43 km**).

### 5. Real vs. Fake / Verified vs. Unverified Provenance Analysis
- **Figure**: [05_real_vs_fake_provenance.png](figures/05_real_vs_fake_provenance.png) | **Table**: [real_vs_fake_breakdown.csv](tables/real_vs_fake_breakdown.csv)
- **Quarantine of Ambiguous Data**: Alongside **15,460 accepted location claims**, the pipeline quarantines **5,365 review-only location claims** (`location_review.csv`) and flags **2,659 song rows needing review**, **424 release-year disagreements**, and **335 unresolved song-film links** (`issues.csv`).
- **Automated Scraper Precision (437-Row Audit)**: Human verification of 437 scraped song-location candidates (`Dataset/song_review/decisions.csv`) rejected **294** generic/false-positive candidates, **72** duplicates/unrelated tokens, and held **19** for review—accepting **52** (`11.9%` precision), underscoring the necessity of provenance gating.
- **Real Filming vs. Fictional Setting Divergence**: Across **1,042 films** that have country metadata for both `filming` and `narrative` locations, **554 (53.2%)** match countries exactly, **398 (38.2%)** partially overlap, and **90 (8.6%)** exhibit complete country divergence (e.g., stories set in one country but shot in another).

### 6. Temporal Internationalization & Source Provenance
- **Figure**: [06_heritage_and_temporal_geography.png](figures/06_heritage_and_temporal_geography.png) | **Table**: [decade_internationalization.csv](tables/decade_internationalization.csv)
- Among filming claims with resolved country metadata, international filming surged from **12.9%** in the 1990s to **39.6%** in the 2000s and **34.5%** in the 2010s, before moderating to **23.1%** in the 2020s.
- Source provenance breakdown shows the complementary contributions of `wikidata_existing_snapshot`, `wikipedia_location_category`, `filmapia_existing_snapshot`, `wikidata_geographic_query`, `wikipedia_location_list`, `reviewed_song_location`, and `curated_crew_interview`.

---

## Directory Contents

- `figures/` — 6 high-resolution (300 DPI) PNG figures (`01_*.png` through `06_*.png`).
- `tables/` — 6 CSV tables backing the figures and paper tables.
- `paper_metrics.json` — Complete JSON summary of all computed metrics.
