# Architecture & Knowledge Graph Design

**Good Will Mapping** integrates Hindi/Bollywood cinema metadata (1970–2025), soundtrack/song records, filming and narrative locations, and UNESCO World Heritage Sites into a provenance-backed geospatial knowledge graph and interactive web atlas.

## 1. End-to-End Data Flow

```
Raw & Enriched Sources (Dataset/)
  ├── TMDB movies, cast, directors (tmdb_movies.csv, tmdb_cast.csv, tmdb_directors.csv, Queries/tmdb_details.jsonl)
  ├── Bollywood film & song corpora (bollywood_films_1970_2000.csv, bf_2K-25.csv, bollywood_songs_*.csv)
  ├── Filmapia & Wikidata locations (filmapia_film_locations.csv, movies_with_locations.csv, wikidata_movies.csv)
  ├── UNESCO World Heritage Sites (whc001.csv)
  └── Curated enrichments & reviews (Dataset/enriched/, Queries/curation/, Queries/song_locations/, Queries/heritage_*/)
        │
        ▼
Graph Integration (`Queries/build_integrated_graph.py`)
  ├── Entity & identity resolution (films, people, songs, places, heritage sites)
  ├── Separate typed edges (filmedAt vs setIn vs songFilmedAt)
  ├── Provenance & review separation (claims.csv vs location_review.csv & issues.csv)
  └── Outputs -> Dataset/integrated/ (CSVs, places.geojson, graph.ttl, summary.json)
        │
        ├──► Graph Explorer (`Queries/build_graph_explorer.py`)
        │      └── Offline HTML viewer + spatial map + conversational interface (`graph_explorer.html`)
        │
        ├──► Lightweight Atlas (`Queries/build_atlas_product.py`)
        │      └── SQLite-indexed catalogue, compressed search shards, review desk (`atlas.html`, `review.html`)
        │
        └──► QGIS & Verification (`Queries/build_qgis_project.py`, `Queries/verify_cinema_graph.py`, `Queries/evaluate_atlas.py`)
```

## 2. Ontology & RDF Model (`Queries/cinema_ontology.ttl`)

The knowledge graph uses the `gwm:` namespace (`https://w3id.org/gwm/`) alongside GeoSPARQL (`geo:Feature`):

| Class | Description |
|---|---|
| `gwm:Film` | Canonical resolved movie entity (1970–2025 scope) |
| `gwm:Song` | Film-linked song entity |
| `gwm:Person` | Cast, directors, singers, composers, lyricists |
| `gwm:Character` | Film-specific credited role |
| `gwm:Genre` | Film genre |
| `gwm:Place` | Geographic place (`rdfs:subClassOf geo:Feature`) |
| `gwm:HeritageSite` / `gwm:HeritageLandmark` | World Heritage property / landmark (`rdfs:subClassOf gwm:Place`) |
| `gwm:HeritageComponent` | Component site linked via `gwm:partOfHeritage` |

Key properties keep filming, narrative setting, and song filming strictly separated:

- `gwm:filmedAt`: `Film -> Place` (filming location)
- `gwm:setIn`: `Film -> Place` (narrative / story setting)
- `gwm:inFilm`: `Song -> Film`
- `gwm:songFilmedAt`: `Song -> Place` (explicit song-level filming evidence; never inherited from the film)
- `gwm:castMember`, `gwm:directedBy`, `gwm:portrays`, `gwm:characterInFilm`, `gwm:hasGenre`
- `gwm:performedBy`, `gwm:composedBy`, `gwm:lyricsBy`

SHACL validation shapes are defined in `Queries/integration_shapes.ttl`.

## 3. Geospatial & Conversational Atlas (`Queries/webmap/` & `Queries/portal/`)

- **Spatial Engine (`spatial_engine.js`, `spatial_tools.js`)**: Supports spherical Haversine radius searches (`0.1–2,000 km`), heritage-centred queries, India state/district point-in-polygon overlays (36 states/UTs and 735 districts from geoBoundaries in `Queries/webmap/data/`), custom drawn polygons, road-route corridors (`0.1–250 km`), and travel-time isochrones (`5–120 min`) via the public FOSSGIS Valhalla service.
- **Conversational Interface (`chat_engine.js`, `chat_ui.js`, `Queries/atlas_questions.py`)**: Deterministic, evidence-backed natural-language parser supporting nearby queries, state/district filters, contextual refinements (`only heritage`, `after 2010`, `only Romance`), film detail lookups, and song-location queries without requiring an external LLM API key.
- **Broad-Reference & Precision Controls**: Country/state-level representative points are excluded from district rankings so broad references (e.g., `"Rajasthan"`) do not inflate a single district.

## 4. Data & Geographic Limitations

- Coordinates represent **representative points** (cities, regions, or heritage properties), not exact camera or shooting addresses.
- Proximity to a heritage site does not imply a `filmedAt` relationship with that site.
- Review candidates (`location_review.csv`, `issues.csv`, `Dataset/song_review/`) remain separate from accepted graph claims until manually verified.
