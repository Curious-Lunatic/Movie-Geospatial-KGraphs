# Pipeline & Scripts Reference

All executable scripts live under `Queries/` and resolve paths relative to the repository root. Run commands from the repository root directory.

## 1. Core Build & Serving Pipeline

| Script | Purpose |
|---|---|
| `Queries/build_integrated_graph.py` | Integrates source CSVs, curations, and enrichments into `Dataset/integrated/` (`films.csv`, `songs.csv`, `people.csv`, `places.csv`, `claims.csv`, `places.geojson`, `graph.ttl`, `summary.json`, `issues.csv`). |
| `Queries/build_graph_explorer.py` | Builds the interactive offline explorer (`Dataset/integrated/graph_explorer.html`) with graph visualization, spatial tools, and chat UI. |
| `Queries/build_atlas_product.py` | Builds the lightweight **Places & Stories** atlas (`atlas.html`, `review.html`), SQLite catalog, compressed search shards, and review summaries. |
| `Queries/serve_demo.py` | Local HTTP server for `Dataset/integrated/` (`--port 8767` default), serving `/atlas.html`, `/graph_explorer.html`, `/api/places`, and `/api/chat`. |

## 2. Querying, Verification & Evaluation

| Script | Purpose |
|---|---|
| `Queries/query_integrated_graph.py` | CLI spherical distance query tool (e.g., `--heritage "Taj Mahal" --radius-km 5`). |
| `Queries/verify_cinema_graph.py` | Parses direct RDF triples + sampled provenance statements (`rdflib`) and reconciles counts against exported CSVs. |
| `Queries/validate_integrated_graph.py` | Full RDF/SPARQL and SHACL validation against `Queries/integration_shapes.ttl` (`rdflib` + `pyshacl`). |
| `Queries/validate_graph_queries.py` | Validates SPARQL queries in `Queries/knowledge_graph_queries/`. |
| `Queries/evaluate_atlas.py` | Runs Python and Node.js regression suites, checks for orphan edges, benchmarks search latency, and outputs `Dataset/integrated/evaluation.json`. |
| `Queries/atlas_catalog.py`, `Queries/atlas_questions.py`, `Queries/atlas_api.py`, `Queries/atlas_review.py` | Backend catalog indexing, deterministic question answering, local API handlers, and review desk export. |

## 3. Data Ingestion & Enrichment

| Script / Folder | Purpose |
|---|---|
| `Queries/pull_tmdb.py` | Fetches TMDB movie details. |
| `Queries/fetch_wikidata_bollywood.py`, `Queries/fetch_wikidata_films.py`, `Queries/run.py` | Fetches Bollywood film lists and P915/P840 filming/narrative locations from Wikidata SPARQL. |
| `Queries/enrich_locations.py`, `Queries/enrich_from_location_lists.py` | Enriches film locations from curated location lists (`Queries/location_lists/`). |
| `Queries/enrich_heritage_locations.py`, `Queries/fetch_heritage_sources.py`, `Queries/report_heritage_enrichment.py` | Enriches and reports heritage site connections (`Queries/heritage_enrichment/`, `Queries/heritage_expansion/`). |
| `Queries/enrich_movie_soundtracks.py`, `Queries/enrich_musicbrainz_soundtracks.py` | Soundtrack metadata enrichment. |
| `Queries/scrape_song_locations*.py`, `Queries/discovery_queue.py` | Song filming location discovery and candidate extraction (`Queries/song_locations/`). |
| `Queries/curation/` | Curated override rules (`rules.json`, `apply.py`). |
| `Queries/place_profiles/`, `Queries/place_tools/`, `Queries/local_place_details.py` | Place metadata enrichment and local place lookup. |

## 4. Spatial Boundaries, QGIS & Packaging

| Script / Folder | Purpose |
|---|---|
| `Queries/prepare_spatial_boundaries.py` | Prepares simplified India state/district GeoJSON boundaries and place-to-region membership using `shapely` (`Queries/webmap/data/`). |
| `Queries/build_qgis_project.py`, `Queries/build_regional_analysis.py`, `Queries/qgis_gui_steps.py` | Builds portable QGIS project layers and regional analysis outputs. |
| `Queries/prepare_vercel_site.py` | Packages `Dataset/integrated/` into `outputs/vercel-site/` with gzipped assets for static deployment. |
| `Queries/package_graph_delivery.py`, `Queries/package_atlas_delivery.py`, `Queries/build_release.py` | Creates release archives and manifests in `Dataset/knowledge_graph/` and `outputs/`. |

## 5. SPARQL Queries & Ontology

- `Queries/cinema_ontology.ttl` — RDF/RDFS/GeoSPARQL ontology (`gwm:`).
- `Queries/integration_shapes.ttl` — SHACL shapes for graph validation.
- `Queries/knowledge_graph_queries/*.sparql` — Domain SPARQL queries (`characters.sparql`, `heritage.sparql`, `romance.sparql`, `song_locations.sparql`).
- `Queries/integration_examples.sparql`, `Queries/integration_nearby_geosparql.sparql`, `Queries/taj_mahal_filming_cast.sparql` — Example and GeoSPARQL proximity queries.
