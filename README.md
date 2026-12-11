# Good Will Mapping — Movie Geospatial Knowledge Graph

**Good Will Mapping** is a provenance-backed geospatial knowledge graph and interactive web atlas for **Bollywood / Hindi cinema (1970–2025)**. It integrates film metadata, cast and crew credits, soundtracks and song-level filming locations, narrative settings, and UNESCO World Heritage Sites into a unified RDF/GeoSPARQL graph, tabular exports, and an interactive spatial explorer.

## What This Project Does

- **Entity & Identity Resolution**: Combines TMDB, Wikidata, Filmapia, Bollywood film/song corpora, and UNESCO World Heritage datasets into canonical films, songs, people, characters, genres, and places (`Queries/build_integrated_graph.py`).
- **Typed Geospatial Relations**: Strictly separates **filming locations** (`gwm:filmedAt`), **narrative/story settings** (`gwm:setIn`), and **explicit song filming locations** (`gwm:songFilmedAt`), while preserving full source provenance and isolating unverified candidates in review queues.
- **Interactive Web Atlas & Conversational Explorer**:
  - **Places & Stories Atlas** (`atlas.html`): SQLite-indexed search, map clustering, multi-stop journeys, release-year views, and a local review desk (`review.html`).
  - **Spatial & Conversational Tools** (`graph_explorer.html#chat`): Spherical radius search (`0.1–2,000 km`), heritage proximity, India state/district overlays (36 states/UTs, 735 districts), custom polygon drawing, road-route corridors & travel-time isochrones (via FOSSGIS Valhalla), and a deterministic natural-language chat interface with no LLM API key required.
- **RDF / GeoSPARQL / SHACL & QGIS Export**: Exports `graph.ttl` (OWL/RDFS + GeoSPARQL WKT), `places.geojson` for QGIS, and validates graph integrity against `Queries/integration_shapes.ttl`.

## Current Graph Scale (1970–2025 Build)

Running `python Queries/build_integrated_graph.py` produces `Dataset/integrated/` (git-ignored, regenerated locally) with:

| Entity / Metric | Count |
|---|---:|
| Resolved films | 9,510 |
| Film-linked songs | 20,069 |
| Songs with filming-location evidence | 49 (54 claims) |
| People / credit entities | 42,606 |
| Film-specific characters | 44,416 |
| Genres | 19 |
| Places (geocoded) | 8,603 (7,389 geocoded) |
| Heritage properties / components | 1,248 / 5,645 |
| Sourced assertions (`claims.csv`) | 244,989 |

## Repository Structure

```text
Movie-Geospatial-KGraphs/
├── .github/workflows/          # CI workflow (atlas-quality.yml)
├── Dataset/                    # Source datasets, snapshots, and generated outputs
│   ├── *.csv, *.json           # Raw TMDB, Bollywood, Filmapia, Wikidata, UNESCO WHC inputs
│   ├── whc001.zip              # UNESCO World Heritage source archive
│   ├── enriched/               # Enriched film & location assertion tables
│   ├── chat_demo/              # Reproducible conversational demo snapshots
│   ├── discovery_snapshot/     # Song-location discovery progress & review snapshots
│   ├── integration_demo/       # Committed integration result & SPARQL snapshots
│   ├── knowledge_graph/        # Packaged release archives & SHA-256 manifests
│   ├── song_demo/, song_review/# Song-location demo outputs & 437-row review decisions
│   └── integrated/             # [Generated] Full graph CSVs, graph.ttl, GeoJSON, web UI
├── Queries/                    # Pipeline scripts, web UI, ontology, SPARQL & tests
│   ├── build_integrated_graph.py
│   ├── build_graph_explorer.py
│   ├── build_atlas_product.py
│   ├── serve_demo.py
│   ├── query_integrated_graph.py
│   ├── verify_cinema_graph.py
│   ├── validate_integrated_graph.py
│   ├── evaluate_atlas.py
│   ├── cinema_ontology.ttl     # gwm: RDF/GeoSPARQL ontology
│   ├── integration_shapes.ttl  # SHACL validation shapes
│   ├── knowledge_graph_queries/# Domain SPARQL queries
│   ├── curation/               # Manual override rules & apply scripts
│   ├── heritage_enrichment/    # Heritage site evidence & alias mappings
│   ├── heritage_expansion/     # Expanded heritage site sources & claims
│   ├── location_lists/         # Scraped & curated film location lists
│   ├── place_profiles/         # Place metadata enrichment
│   ├── place_tools/            # City/place lookup helpers & JS tests
│   ├── portal/                 # Lightweight Places & Stories atlas UI (atlas.html, review.html)
│   ├── song_locations/         # Reviewed song filming-location evidence
│   └── webmap/                 # Leaflet/Turf spatial engine, chat engine, India boundaries & tests
├── docs/                       # Architecture, script reference, and deployment guides
│   ├── ARCHITECTURE.md
│   ├── PIPELINE_AND_SCRIPTS.md
│   └── DEPLOYMENT.md
├── RESULTS/                    # Publication-ready figures, CSV tables & paper metrics
│   ├── figures/                # 300 DPI plots (overview, topology, multi-hop, geo, provenance)
│   ├── tables/                 # Structured CSV tables backing each analysis
│   ├── paper_metrics.json      # Machine-readable summary metrics
│   └── README.md               # Quantitative findings & figure guide
├── requirements.txt            # Combined optional Python dependencies
└── .gitignore
```

## Quickstart

### Prerequisites

- **Python 3.9+** (standard library is sufficient for building the integrated graph, spatial CLI queries, and running the local server).
- **Optional Python packages** (for RDF/SPARQL/SHACL validation, HTML scraping, and regenerating boundary GeoJSONs):
  ```sh
  pip install -r requirements.txt
  ```
- **Node.js 20+** (optional, for running the JavaScript spatial and chat engine tests).

### Build & Run Locally

Run all commands from the repository root:

```sh
# 1. Build the integrated knowledge graph (writes Dataset/integrated/)
python Queries/build_integrated_graph.py

# 2. Build the interactive Graph Explorer & Conversational UI
python Queries/build_graph_explorer.py

# 3. Build the lightweight Places & Stories Atlas & SQLite catalog
python Queries/build_atlas_product.py

# 4. Start the local demo server
python Queries/serve_demo.py --port 8767
```

Then open in your browser:
- **Places & Stories Atlas**: `http://127.0.0.1:8767/atlas.html`
- **Graph Explorer & Chat**: `http://127.0.0.1:8767/graph_explorer.html#chat`
- **Review Desk**: `http://127.0.0.1:8767/review.html`

### CLI Spatial Query Example

```sh
python Queries/query_integrated_graph.py --heritage "Taj Mahal" --radius-km 5
```

### Example Conversational Queries

In the `#chat` interface (`graph_explorer.html#chat`), you can ask:
- `Movies within 5 km of Taj Mahal`
- `Only heritage` / `within 10 km` / `after 2010` (contextual refinements)
- `Romance movies in Rajasthan`
- `Movies in Agra district`
- `Tell me about Fanaa 2006`
- `Where was the song Bismil filmed?`

## Testing & Verification

```sh
# Python unit tests (core stdlib tests; rdflib/bs4 tests require optional deps)
python -m unittest discover -s Queries -p "test_*.py"

# JavaScript spatial, chat, place, and portal model tests (requires Node.js)
node --test Queries/portal/model.test.cjs
node --test Queries/webmap/*.test.cjs
node --test Queries/place_tools/places.test.cjs

# Optional RDF & SHACL verification (requires rdflib & pyshacl)
python Queries/verify_cinema_graph.py
python Queries/validate_integrated_graph.py --report Dataset/integrated/validation.json

# Full evaluation & benchmark report
python Queries/evaluate_atlas.py
```

CI runs automatically on push and pull requests via [`.github/workflows/atlas-quality.yml`](.github/workflows/atlas-quality.yml).

## Documentation

- [Architecture & Ontology Design](docs/ARCHITECTURE.md) — Data flow, `gwm:` RDF/GeoSPARQL model, spatial engine, and geographic limitations.
- [Pipeline & Scripts Reference](docs/PIPELINE_AND_SCRIPTS.md) — Guide to every script and subpackage in `Queries/`.
- [Local Serving & Deployment](docs/DEPLOYMENT.md) — Running locally and deploying static builds to Vercel.

## Data Limitations & Attribution

- Coordinates are **representative points** (cities, regions, or heritage sites), not exact camera positions.
- Source-supported assertions reflect evidence from the named input datasets, not independently verified shooting permits.
- Map tiles are loaded on demand from OpenStreetMap; road routing and isochrones use the public FOSSGIS Valhalla service. India state/district boundaries in `Queries/webmap/data/` are derived from geoBoundaries (CC BY 2.5 IN for states; ODbL 1.0 for districts). Leaflet and Turf.js licenses are preserved in `Queries/webmap/vendor/`.
