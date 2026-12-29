# Publication-Ready Tables (`RESULTS/PAPER_TABLES.md`)

All numbers below are computed directly from `Dataset/integrated/` and `Dataset/song_review/decisions.csv`.

## Table 1: Knowledge Graph Entity & Relationship Inventory (1970–2025)

| Category | Concept / Relation | Ontology Term | Count | Share within Category |
|---|---|---|---:|---:|
| Entity | Characters (Film-Scoped Roles) | `gwm:Character` | 44,416 | 35.47% |
| Entity | People (Cast, Directors, Music) | `gwm:Person` | 42,606 | 34.02% |
| Entity | Songs | `gwm:Song` | 20,069 | 16.03% |
| Entity | Films (1970–2025) | `gwm:Film` | 9,510 | 7.59% |
| Entity | Places & Heritage Sites | `gwm:Place` | 8,603 | 6.87% |
| Entity | Genres | `gwm:Genre` | 19 | 0.02% |
| Edge | Cast Membership | `gwm:castMember` | 57,969 | 23.66% |
| Edge | Character Portrayal | `gwm:portrays` | 44,416 | 18.13% |
| Edge | Character-in-Film | `gwm:characterInFilm` | 44,416 | 18.13% |
| Edge | Song Performer | `gwm:performedBy` | 31,556 | 12.88% |
| Edge | Song-in-Film | `gwm:inFilm` | 20,677 | 8.44% |
| Edge | Film Genre | `gwm:hasGenre` | 12,316 | 5.03% |
| Edge | Film Filming Location | `gwm:filmedAt` | 8,137 | 3.32% |
| Edge | Film Director | `gwm:directedBy` | 7,538 | 3.08% |
| Edge | Film Narrative Setting | `gwm:setIn` | 7,269 | 2.97% |
| Edge | Song Lyricist | `gwm:lyricsBy` | 6,336 | 2.59% |
| Edge | Song Composer | `gwm:composedBy` | 4,305 | 1.76% |
| Edge | Song Filming Location | `gwm:songFilmedAt` | 54 | 0.02% |

## Table 2: Structural Graph Topology & Connectivity

| Metric | Value | Notes |
|---|---:|---|
| Total Catalogued Entities | 125,223 | Sum of Films, Songs, People, Places, Characters, Genres |
| Active Connected Nodes | 117,128 | Nodes with degree $\ge 1$ in `claims.csv` |
| Isolated Entities | 8,095 | Primarily unlinked UNESCO heritage components |
| Unique Undirected Edges | 233,248 | Collapsed from 244,989 sourced claims |
| Graph Density | 0.0000340 | Sparse multi-relational network |
| Connected Components | 564 | Largest component covers 95.51% (111,873 nodes) |
| Degree (Mean $\pm$ SD) | 3.983 $\pm$ 17.398 | Heavy-tailed distribution ($\gamma \approx 1.76$) |
| Degree Quantiles (P25 / Median / P75 / P95 / Max) | 2 / 2 / 2 / 14 / 3,805 | Hub-dominated structure |

## Table 3: Geospatial Coverage & Coordinate Precision

| Precision Tier | Description | Places ($n$) | Share (%) |
|---|---|---:|---:|
| `site_reference` | Named Site / Landmark Reference | 6,941 | 80.68% |
| `unknown_reference` | Unresolved / Missing Granularity | 1,349 | 15.68% |
| `locality_reference` | City / Town / Locality Reference | 183 | 2.13% |
| `country_reference` | Country-Level Reference | 92 | 1.07% |
| `region_reference` | State / Province / Region Reference | 38 | 0.44% |
| **Geocoded Coverage** | **Places with valid WGS 84 coordinates** | **7,389 / 8,603** | **85.89%** |
| **Filming Claim Geocoding** | **Filming claims linked to geocoded places** | **8,137 claims** | **81.39%** |
| **Narrative Claim Geocoding** | **Narrative claims linked to geocoded places** | **7,269 claims** | **95.10%** |

## Table 4: Provenance Quality Control & Real vs. Fictional Divergence

| Evaluation Dimension | Outcome / Category | Count ($n$) | Share (%) |
|---|---|---:|---:|
| Geospatial Claims Gate | Accepted Location Claims | 15,460 | 74.24% |
| Geospatial Claims Gate | Quarantined Review-Only Claims | 5,365 | 25.76% |
| 437-Row Song Scraper Audit | Verified Source-Supported | 52 | 11.90% |
| 437-Row Song Scraper Audit | Rejected / Duplicate / Needs Review | 385 | 88.10% |
| Real Filming vs. Story Country ($n=1,042$) | Exact Country Match | 554 | 53.17% |
| Real Filming vs. Story Country ($n=1,042$) | Partial Country Overlap | 398 | 38.20% |
| Real Filming vs. Story Country ($n=1,042$) | Complete Country Divergence | 90 | 8.64% |

## Table 5: Decade-by-Decade Internationalization of Filming Locations

| Decade | Resolved Claims ($n$) | India ($n$) | India (%) | International ($n$) | International (%) |
|---|---:|---:|---:|---:|---:|
| 1970s | 160 | 118 | 73.75% | 42 | 26.25% |
| 1980s | 178 | 148 | 83.15% | 30 | 16.85% |
| 1990s | 914 | 796 | 87.09% | 118 | 12.91% |
| 2000s | 1,382 | 835 | 60.42% | 547 | 39.58% |
| 2010s | 2,453 | 1,606 | 65.47% | 847 | 34.53% |
| 2020s | 1,278 | 983 | 76.92% | 295 | 23.08% |
