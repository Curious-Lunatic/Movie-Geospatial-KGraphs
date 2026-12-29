# Publication Figures Guide (`RESULTS/FIGURES_GUIDE.md`)

All **14 figures** in `RESULTS/figures/` are **300 DPI**, **single-topic** standalone charts designed for direct inclusion in academic manuscripts (IEEE, ACM, Springer, or Elsevier). Every number is computed directly from `Dataset/integrated/` and `Dataset/song_review/decisions.csv`.

Regenerate all figures anytime from the repository root:

```sh
python Queries/generate_paper_results.py
```

---

## 1. Corpus & Knowledge Graph Scale

### Figure 1 — Knowledge Graph Entity & Relationship Inventory
- **File**: [fig01_entity_relation_scale.png](figures/fig01_entity_relation_scale.png)
- **Topic**: Entity and typed-edge distribution across the 1970–2025 cinema knowledge graph.
- **Suggested Paper Caption**: *Entity and relationship inventory of the Good Will Mapping Bollywood Geospatial Knowledge Graph (1970–2025), showing 125,223 catalogued entities and 244,989 sourced claims across `gwm:` ontology classes and properties (log10 scale).*
- **Key Takeaway**: Characters (`44,416`) and People (`42,606`) form the largest entity classes, while `gwm:filmedAt` (`8,137`), `gwm:setIn` (`7,269`), and `gwm:songFilmedAt` (`54`) provide strictly separated geospatial edges.
- **Backing Table**: [tables/entity_edge_summary.csv](tables/entity_edge_summary.csv)

### Figure 2 — Temporal Film Coverage & Geospatial Linking
- **File**: [fig02_temporal_film_coverage.png](figures/fig02_temporal_film_coverage.png)
- **Topic**: Release-year distribution of catalogued films (1970–2025) vs. filming and narrative location coverage.
- **Suggested Paper Caption**: *Annual distribution of catalogued Hindi films from 1970 to 2025 (peaking at 418 films in 2023), overlaid with films linked to verified filming locations (`gwm:filmedAt`, 18.09%) and narrative settings (`gwm:setIn`, 16.92%).*
- **Key Takeaway**: Geospatial coverage grows sharply after 1995, tracking modern digital metadata availability.

---

## 2. Graph Topology & Structure

### Figure 3 — Knowledge Graph Degree Distribution
- **File**: [fig03_degree_distribution.png](figures/fig03_degree_distribution.png)
- **Topic**: Structural degree distribution ($P(k)$ vs. $k$) of the collapsed undirected knowledge graph.
- **Suggested Paper Caption**: *Log-log degree distribution of the active knowledge graph (117,128 connected nodes, 233,248 unique undirected edges), exhibiting a heavy-tailed, hub-dominated topology ($\gamma \approx 1.76$, mean degree 3.98, median 2.0, max 3,805).*
- **Key Takeaway**: 95.51% of all active nodes belong to a single Largest Connected Component (`111,873` nodes), while `8,095` catalogued entities (primarily unlinked UNESCO heritage components) remain isolated.
- **Backing Table**: [tables/graph_topology_summary.csv](tables/graph_topology_summary.csv)

### Figure 4 — Multi-Relational Ego Subgraph (*Fanaa*, 2006)
- **File**: [fig04_fanaa_ego_subgraph.png](figures/fig04_fanaa_ego_subgraph.png)
- **Topic**: Qualitative visualization of how a single film node connects heterogeneous entity types.
- **Suggested Paper Caption**: *Sampled multi-relational ego subgraph centered on Fanaa (2006 film), illustrating typed links across `Film`, `Place`, `Song`, `Person`, and `Genre` nodes.*
- **Key Takeaway**: Demonstrates multi-hop paths between films, cast/directors, soundtrack songs, and filming/narrative places without conflating edge types.

---

## 3. Multi-Hop Reasoning

### Figure 5 — 2-Hop Artist Filming Footprint (`Person → Film → Place`)
- **File**: [fig05_multihop_person_footprint.png](figures/fig05_multihop_person_footprint.png)
- **Topic**: 2-hop graph traversal ranking cast and directors by distinct filming locations.
- **Suggested Paper Caption**: *Top 12 cast and director entities ranked by distinct filming locations reached via 2-hop traversal (`Person → Film → Place`), with film counts shown in parentheses.*
- **Key Takeaway**: Top-ranked actors (e.g., Shah Rukh Khan: 305 distinct places across 61 films) bridge dozens of regional and international filming hubs.
- **Backing Table**: [tables/multihop_top_people.csv](tables/multihop_top_people.csv)

### Figure 6 — Multi-Hop Expansion from UNESCO Heritage Sites
- **File**: [fig06_multihop_heritage_expansion.png](figures/fig06_multihop_heritage_expansion.png)
- **Topic**: 0-hop to 3-hop entity reachability starting from linked UNESCO World Heritage sites.
- **Suggested Paper Caption**: *Multi-hop knowledge expansion starting from 50 linked UNESCO World Heritage sites (0-hop), reaching 74 films (1-hop), 284 songs and 689 cast/directors (2-hop), and 340 co-filmed places (3-hop).*
- **Key Takeaway**: Heritage sites act as high-value semantic anchors linking cinema, music, and geography.

---

## 4. Geospatial Distribution & Heritage Proximity

### Figure 7 — Global Geospatial Footprint of Hindi Cinema
- **File**: [fig07_global_spatial_footprint.png](figures/fig07_global_spatial_footprint.png)
- **Topic**: Worldwide spatial distribution of 7,389 geocoded places colored by graph role.
- **Suggested Paper Caption**: *Global WGS 84 distribution of geocoded places (n = 7,389) partitioned by role: Narrative Only, Filming Only, Both Filming & Narrative, and Linked Heritage Sites.*
- **Key Takeaway**: While concentrated in South Asia, Hindi cinema filming and narrative references span Europe, North America, the Middle East, and Oceania.

### Figure 8 — Top 12 Places: Filming vs. Story Setting
- **File**: [fig08_top_filming_vs_narrative_places.png](figures/fig08_top_filming_vs_narrative_places.png)
- **Topic**: Direct comparison of `gwm:filmedAt` vs. `gwm:setIn` claim counts for the 12 most-referenced places.
- **Suggested Paper Caption**: *Comparison of real filming claims (`gwm:filmedAt`) and story-setting claims (`gwm:setIn`) across the top 12 referenced places.*
- **Key Takeaway**: Places like Ooty appear almost exclusively as filming locations, whereas broad references like "India" or "Uttar Pradesh" appear predominantly as narrative settings.
- **Backing Table**: [tables/top_filming_vs_narrative_places.csv](tables/top_filming_vs_narrative_places.csv)

### Figure 9 — Proximity of Filming Locations to UNESCO Heritage Sites
- **File**: [fig09_heritage_proximity_distribution.png](figures/fig09_heritage_proximity_distribution.png)
- **Topic**: Haversine distance distribution from geocoded filming places to the nearest UNESCO World Heritage property.
- **Suggested Paper Caption**: *Distribution of minimum Haversine distances from geocoded filming places (n = 412) to the nearest UNESCO World Heritage property. 70 places (16.99%) lie within 5 km and 125 (30.34%) within 25 km (median 69.43 km).*
- **Key Takeaway**: Quantifies the spatial overlap between popular filming hubs and protected heritage zones (e.g., Agra Fort / Taj Mahal, Jaipur, Delhi).
- **Backing Table**: [tables/heritage_proximity_stats.csv](tables/heritage_proximity_stats.csv)

---

## 5. Provenance Gating & Real vs. Fictional Analysis

### Figure 10 — Provenance Quality Gate
- **File**: [fig10_provenance_quality_gate.png](figures/fig10_provenance_quality_gate.png)
- **Topic**: Volume of accepted geospatial claims vs. quarantined review-only records and flagged data-quality issues.
- **Suggested Paper Caption**: *Provenance quality gate separating 15,460 accepted geospatial claims from 5,365 quarantined review-only location claims (`location_review.csv`) and flagged issues (`issues.csv`).*
- **Key Takeaway**: Prevents unverified or ambiguous location strings from polluting the production RDF knowledge graph.
- **Backing Table**: [tables/real_vs_fake_breakdown.csv](tables/real_vs_fake_breakdown.csv)

### Figure 11 — Real vs. False-Positive Song-Location Audit
- **File**: [fig11_song_candidate_audit.png](figures/fig11_song_candidate_audit.png)
- **Topic**: Human verification outcomes across 437 automated song-location candidates.
- **Suggested Paper Caption**: *Human audit of 437 scraped song-location candidates (`Dataset/song_review/decisions.csv`): 294 (67.3%) rejected as generic/false positives, 72 (16.5%) duplicates/unrelated, 19 (4.3%) held for review, and 52 (11.9%) verified as source-supported.*
- **Key Takeaway**: Automated text extraction of song locations has only 11.9% precision without human verification, justifying strict provenance gating.
- **Backing Table**: [tables/real_vs_fake_breakdown.csv](tables/real_vs_fake_breakdown.csv)

### Figure 12 — Real Filming vs. Fictional Narrative Country Divergence
- **File**: [fig12_filming_vs_narrative_divergence.png](figures/fig12_filming_vs_narrative_divergence.png)
- **Topic**: Country-level agreement vs. divergence between where a film was shot and where its story is set.
- **Suggested Paper Caption**: *Country-level comparison across 1,042 films carrying both filming and narrative country labels: 554 (53.2%) match exactly, 398 (38.2%) partially overlap, and 90 (8.6%) diverge completely.*
- **Key Takeaway**: Nearly half (46.8%) of dual-labeled films exhibit partial or complete geographic substitution between real shooting locations and fictional settings.
- **Backing Table**: [tables/real_vs_fake_breakdown.csv](tables/real_vs_fake_breakdown.csv)

---

## 6. Temporal Trends & Source Provenance

### Figure 13 — Decade-by-Decade Internationalization
- **File**: [fig13_decade_internationalization.png](figures/fig13_decade_internationalization.png)
- **Topic**: Domestic (India) vs. international filming claims across decades (1970s–2020s).
- **Suggested Paper Caption**: *Decade-by-decade breakdown of country-resolved filming claims (1970s–2020s), showing international filming rising from 12.9% in the 1990s to 39.6% in the 2000s and 34.5% in the 2010s, before moderating to 23.1% in the 2020s.*
- **Key Takeaway**: Captures the post-liberalization global expansion of Bollywood location shooting.
- **Backing Table**: [tables/decade_internationalization.csv](tables/decade_internationalization.csv)

### Figure 14 — Source & Extraction Method Provenance
- **File**: [fig14_location_provenance_methods.png](figures/fig14_location_provenance_methods.png)
- **Topic**: Contribution of each data source and extraction method to accepted location claims.
- **Suggested Paper Caption**: *Breakdown of accepted geospatial claims (`filming`, `narrative`, `song_filming`) by provenance method.*
- **Key Takeaway**: Demonstrates multi-source complementarity across Wikidata snapshots, Wikipedia location categories/lists, Filmapia, and human-reviewed song/crew sources.
