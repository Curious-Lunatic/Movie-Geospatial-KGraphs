#!/usr/bin/env python3
"""Reproduce European filming statistics for comparison with Kozina et al. (2024).

Reads Dataset/integrated/{claims,places,films}.csv and writes:
  - RESULTS/european_filming_metrics.json
  - RESULTS/tables/european_filming_regions.csv
  - RESULTS/tables/european_filming_countries.csv
  - RESULTS/tables/european_filming_places.csv
"""
import json
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "Dataset" / "integrated"
RESULTS = ROOT / "RESULTS"
TABLES = RESULTS / "tables"

REGIONS = {
    "British Isles": {
        "United Kingdom",
        "United Kingdom of Great Britain and Northern Ireland",
        "England",
        "Scotland",
        "Wales",
        "Northern Ireland",
        "Ireland",
    },
    "Western Europe": {
        "Switzerland",
        "France",
        "Germany",
        "Austria",
        "Netherlands",
        "Kingdom of the Netherlands",
        "Belgium",
        "Luxembourg",
        "Monaco",
        "Liechtenstein",
    },
    "Southern Europe": {
        "Italy",
        "Spain",
        "Portugal",
        "Greece",
        "Croatia",
        "Slovenia",
        "Malta",
        "Cyprus",
        "Serbia",
        "Bosnia and Herzegovina",
        "Montenegro",
        "Albania",
    },
    "Eastern Europe": {
        "Czech Republic",
        "Czechia",
        "Russia",
        "Russian Federation",
        "Poland",
        "Hungary",
        "Romania",
        "Bulgaria",
        "Ukraine",
        "Slovakia",
        "Belarus",
        "Moldova",
    },
    "Northern Europe": {
        "Sweden",
        "Finland",
        "Norway",
        "Denmark",
        "Iceland",
        "Estonia",
        "Latvia",
        "Lithuania",
    },
}

COUNTRY_MAP = [
    ("United Kingdom", {"United Kingdom", "United Kingdom of Great Britain and Northern Ireland", "England", "Scotland", "Wales"}),
    ("Switzerland", {"Switzerland"}),
    ("France", {"France"}),
    ("Russia", {"Russia", "Russian Federation"}),
    ("Italy", {"Italy"}),
    ("Austria", {"Austria"}),
    ("Hungary", {"Hungary"}),
    ("Czech Republic", {"Czech Republic", "Czechia"}),
    ("Germany", {"Germany"}),
    ("Spain", {"Spain"}),
    ("Greece", {"Greece"}),
    ("Netherlands", {"Netherlands", "Kingdom of the Netherlands"}),
    ("Poland", {"Poland"}),
    ("Romania", {"Romania"}),
    ("Portugal", {"Portugal"}),
    ("Finland", {"Finland"}),
    ("Ireland", {"Ireland"}),
    ("Iceland", {"Iceland"}),
    ("Norway", {"Norway"}),
]


def _location_tokens(row):
    tokens = set()
    if pd.notna(row["country_names"]):
        tokens.update(t.strip() for t in str(row["country_names"]).split("|") if t.strip())
    if pd.notna(row["place_name"]):
        tokens.add(str(row["place_name"]).strip())
    return tokens


def analyze():
    claims = pd.read_csv(DATA / "claims.csv", low_memory=False)
    places = pd.read_csv(DATA / "places.csv", low_memory=False)
    films = pd.read_csv(DATA / "films.csv", low_memory=False)

    filming = claims[claims["relation"] == "filming"][["subject_id", "object_id"]].drop_duplicates()
    merged = filming.merge(
        places[["place_id", "place_name", "country_names"]],
        left_on="object_id",
        right_on="place_id",
        how="left",
    ).merge(
        films[["film_id", "title", "release_year"]],
        left_on="subject_id",
        right_on="film_id",
        how="left",
    )

    merged["tokens"] = merged.apply(_location_tokens, axis=1)
    # Exclude Indian cities carrying historical colonial polity tags (e.g., Kingdom of England on Mumbai)
    merged["is_india_place"] = merged["tokens"].apply(lambda s: "India" in s)

    all_euro_tokens = set().union(*REGIONS.values())
    euro = merged[(~merged["is_india_place"]) & merged["tokens"].apply(lambda s: bool(s & all_euro_tokens))].copy()
    euro["year"] = pd.to_numeric(euro["release_year"], errors="coerce")

    total_films = int(euro["subject_id"].nunique())
    pre_2019 = int(euro[euro["year"] <= 2018]["subject_id"].nunique())
    post_2018 = int(euro[euro["year"] >= 2019]["subject_id"].nunique())

    region_rows = []
    for region, token_set in REGIONS.items():
        sub = euro[euro["tokens"].apply(lambda s: bool(s & token_set))]
        n_films = int(sub["subject_id"].nunique())
        region_rows.append({
            "region": region,
            "films": n_films,
            "share_pct": round(100.0 * n_films / total_films, 1) if total_films else 0.0,
        })

    country_rows = []
    for cname, token_set in COUNTRY_MAP:
        sub = euro[euro["tokens"].apply(lambda s: bool(s & token_set))]
        n_films = int(sub["subject_id"].nunique())
        country_rows.append({
            "country": cname,
            "films": n_films,
            "share_pct": round(100.0 * n_films / total_films, 1) if total_films else 0.0,
        })
    country_rows.sort(key=lambda r: (-r["films"], r["country"]))

    place_counts = (
        euro.groupby(["object_id", "place_name"], dropna=False)["subject_id"]
        .nunique()
        .reset_index(name="films")
        .sort_values(["films", "place_name"], ascending=[False, True])
    )

    TABLES.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(region_rows).to_csv(TABLES / "european_filming_regions.csv", index=False)
    pd.DataFrame(country_rows).to_csv(TABLES / "european_filming_countries.csv", index=False)
    place_counts.to_csv(TABLES / "european_filming_places.csv", index=False)

    metrics = {
        "total_european_filmed_films": total_films,
        "total_european_filming_claims": int(len(euro)),
        "total_european_places": int(euro["object_id"].nunique()),
        "films_up_to_2018": pre_2019,
        "films_2019_to_2025": post_2018,
        "regions": region_rows,
        "countries": country_rows,
        "top_places": place_counts.head(15).to_dict(orient="records"),
    }
    (RESULTS / "european_filming_metrics.json").write_text(json.dumps(metrics, indent=2), encoding="utf-8")
    return metrics


def main():
    metrics = analyze()
    print(json.dumps(metrics, indent=2))


if __name__ == "__main__":
    main()
