#!/usr/bin/env python3
"""Generate publication-ready figures, tables, and JSON metrics in RESULTS/."""
import collections
import json
import math
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import networkx as nx
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "Dataset" / "integrated"
SONG_REVIEW = ROOT / "Dataset" / "song_review"
RESULTS = ROOT / "RESULTS"
FIGURES = RESULTS / "figures"
TABLES = RESULTS / "tables"

FIGURES.mkdir(parents=True, exist_ok=True)
TABLES.mkdir(parents=True, exist_ok=True)

# Consistent publication style
plt.rcParams.update({
    "figure.dpi": 300,
    "savefig.dpi": 300,
    "font.family": "sans-serif",
    "font.size": 10,
    "axes.titlesize": 12,
    "axes.titleweight": "bold",
    "axes.labelsize": 10,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "axes.grid": True,
    "grid.alpha": 0.25,
    "grid.linestyle": "--",
})

PALETTE = {
    "blue": "#1f77b4",
    "orange": "#ff7f0e",
    "green": "#2ca02c",
    "red": "#d62728",
    "purple": "#9467bd",
    "teal": "#17becf",
    "brown": "#8c564b",
    "pink": "#e377c2",
    "gray": "#7f7f7f",
    "navy": "#1b3b6f",
    "gold": "#d99b26",
}


def haversine_km(lat1, lon1, lat2, lon2):
    """Vectorized Haversine distance in kilometers."""
    r = 6371.0088
    lat1, lon1, lat2, lon2 = map(np.radians, [lat1, lon1, lat2, lon2])
    dlat = lat2 - lat1
    dlon = lon2 - lon1
    a = np.sin(dlat / 2.0) ** 2 + np.cos(lat1) * np.cos(lat2) * np.sin(dlon / 2.0) ** 2
    return 2.0 * r * np.arcsin(np.sqrt(np.clip(a, 0.0, 1.0)))


def load_data():
    films = pd.read_csv(DATA / "films.csv", low_memory=False)
    places = pd.read_csv(DATA / "places.csv", low_memory=False)
    claims = pd.read_csv(DATA / "claims.csv", low_memory=False)
    songs = pd.read_csv(DATA / "songs.csv", low_memory=False)
    people = pd.read_csv(DATA / "people.csv", low_memory=False)
    loc_review = pd.read_csv(DATA / "location_review.csv", low_memory=False)
    issues = pd.read_csv(DATA / "issues.csv", low_memory=False)
    decisions = pd.read_csv(SONG_REVIEW / "decisions.csv", low_memory=False)
    summary = json.loads((DATA / "summary.json").read_text(encoding="utf-8"))
    return {
        "films": films,
        "places": places,
        "claims": claims,
        "songs": songs,
        "people": people,
        "loc_review": loc_review,
        "issues": issues,
        "decisions": decisions,
        "summary": summary,
    }


def fig1_dataset_overview(d):
    summary = d["summary"]
    films = d["films"].copy()
    claims = d["claims"]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14, 5.5))

    # Panel A: Entity & Relationship Counts
    rel_counts = claims["relation"].value_counts()
    items = [
        ("Entities: Characters", summary["characters"], PALETTE["purple"]),
        ("Entities: People", summary["people"], PALETTE["blue"]),
        ("Entities: Songs", summary["songs"], PALETTE["teal"]),
        ("Entities: Films", summary["films"], PALETTE["navy"]),
        ("Entities: Places", summary["places"], PALETTE["green"]),
        ("Edges: cast_member", int(rel_counts.get("cast_member", 0)), PALETTE["orange"]),
        ("Edges: portrays", int(rel_counts.get("portrays", 0)), PALETTE["orange"]),
        ("Edges: performed_by", int(rel_counts.get("performed_by", 0)), PALETTE["orange"]),
        ("Edges: in_film", int(rel_counts.get("in_film", 0)), PALETTE["orange"]),
        ("Edges: genre", int(rel_counts.get("genre", 0)), PALETTE["orange"]),
        ("Edges: filming", int(rel_counts.get("filming", 0)), PALETTE["red"]),
        ("Edges: director", int(rel_counts.get("director", 0)), PALETTE["orange"]),
        ("Edges: narrative", int(rel_counts.get("narrative", 0)), PALETTE["red"]),
        ("Edges: song_filming", int(rel_counts.get("song_filming", 0)), PALETTE["gold"]),
    ]
    labels = [x[0] for x in items][::-1]
    vals = [x[1] for x in items][::-1]
    colors = [x[2] for x in items][::-1]

    bars = ax1.barh(labels, vals, color=colors, edgecolor="white", linewidth=0.5)
    ax1.set_xscale("log")
    ax1.set_xlabel("Count (log scale)")
    ax1.set_title("A. Knowledge Graph Entity & Relation Scale")
    ax1.set_xlim(10, max(vals) * 4)
    for bar, v in zip(bars, vals):
        ax1.text(v * 1.15, bar.get_y() + bar.get_height() / 2, f"{v:,}", va="center", fontsize=8)

    # Panel B: Temporal Coverage (1970-2025)
    films["year"] = pd.to_numeric(films["release_year"], errors="coerce")
    films_valid = films[(films["year"] >= 1970) & (films["year"] <= 2025)].copy()

    filming_films = set(claims.loc[claims["relation"] == "filming", "subject_id"])
    narrative_films = set(claims.loc[claims["relation"] == "narrative", "subject_id"])

    films_valid["has_filming"] = films_valid["film_id"].isin(filming_films)
    films_valid["has_narrative"] = films_valid["film_id"].isin(narrative_films)

    yearly = films_valid.groupby("year").agg(
        total=("film_id", "count"),
        filming=("has_filming", "sum"),
        narrative=("has_narrative", "sum"),
    ).reset_index()

    ax2.fill_between(yearly["year"], yearly["total"], color=PALETTE["navy"], alpha=0.18, label="Total Films")
    ax2.plot(yearly["year"], yearly["total"], color=PALETTE["navy"], linewidth=2, label="_nolegend_")
    ax2.plot(yearly["year"], yearly["filming"], color=PALETTE["red"], linewidth=2, label="With Filming Location")
    ax2.plot(yearly["year"], yearly["narrative"], color=PALETTE["green"], linewidth=2, linestyle="--", label="With Narrative Setting")
    ax2.set_xlabel("Release Year")
    ax2.set_ylabel("Number of Films")
    ax2.set_title("B. Temporal Distribution & Geospatial Coverage (1970–2025)")
    ax2.legend(frameon=True, facecolor="white", framealpha=0.9)

    plt.tight_layout()
    plt.savefig(FIGURES / "01_dataset_and_kg_overview.png")
    plt.close(fig)

    # Save summary table
    pd.DataFrame([{"category": k, "count": v} for k, v, _ in items]).to_csv(
        TABLES / "entity_edge_summary.csv", index=False
    )
    return {"yearly_peak_year": int(yearly.loc[yearly["total"].idxmax(), "year"]), "yearly_peak_films": int(yearly["total"].max())}


def fig2_graph_topology(d):
    claims = d["claims"]
    films = d["films"].set_index("film_id")["title"].to_dict()
    places = d["places"].set_index("place_id")["place_name"].to_dict()
    songs = d["songs"].set_index("song_id")["title"].to_dict()
    people = d["people"].set_index("person_id")["name"].to_dict()

    # Build full undirected multigraph-collapsed graph for degree distribution
    G = nx.Graph()
    edge_pairs = claims[["subject_id", "object_id"]].dropna().drop_duplicates()
    G.add_edges_from(edge_pairs.itertuples(index=False, name=None))

    degrees = np.array([deg for _, deg in G.degree()])
    deg_counts = collections.Counter(degrees)
    xs = np.array(sorted(deg_counts.keys()))
    ys = np.array([deg_counts[x] for x in xs])

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14, 5.8))

    # Panel A: Degree Distribution
    ax1.scatter(xs, ys, s=18, alpha=0.75, color=PALETTE["blue"], edgecolors="none")
    ax1.set_xscale("log")
    ax1.set_yscale("log")
    ax1.set_xlabel("Node Degree k (log scale)")
    ax1.set_ylabel("Number of Nodes P(k) (log scale)")
    ax1.set_title("A. Knowledge Graph Degree Distribution (Heavy-Tailed Topology)")

    # Fit power-law slope on k >= 2
    mask = xs >= 2
    if mask.sum() > 2:
        slope, intercept = np.polyfit(np.log10(xs[mask]), np.log10(ys[mask]), 1)
        fit_y = 10 ** (intercept + slope * np.log10(xs[mask]))
        ax1.plot(xs[mask], fit_y, color=PALETTE["red"], linestyle="--", linewidth=1.8,
                 label=f"Power-law fit (γ ≈ {-slope:.2f})")
        ax1.legend(frameon=True, facecolor="white")

    stats_text = (
        f"Nodes: {G.number_of_nodes():,}\n"
        f"Unique Edges: {G.number_of_edges():,}\n"
        f"Mean Degree: {degrees.mean():.2f}\n"
        f"Median Degree: {np.median(degrees):.1f}\n"
        f"Max Degree: {degrees.max():,}"
    )
    ax1.text(0.05, 0.10, stats_text, transform=ax1.transAxes, fontsize=9,
             bbox=dict(boxstyle="round,pad=0.4", facecolor="white", edgecolor="#cccccc"))

    # Panel B: Sampled Ego-Graph around Fanaa (2006)
    fanaa_rows = d["films"][
        d["films"]["title"].astype(str).str.startswith("Fanaa")
        & (pd.to_numeric(d["films"]["release_year"], errors="coerce") == 2006)
    ]
    target_film = fanaa_rows.iloc[0]["film_id"] if len(fanaa_rows) else d["films"].iloc[0]["film_id"]
    target_title = films.get(target_film, "Film")
    target_year = int(pd.to_numeric(fanaa_rows.iloc[0]["release_year"], errors="coerce")) if len(fanaa_rows) else ""

    sub_claims = claims[claims["subject_id"] == target_film]
    song_ids = set(claims[(claims["object_id"] == target_film) & (claims["relation"] == "in_film")]["subject_id"])
    song_loc_claims = claims[(claims["subject_id"].isin(song_ids)) & (claims["relation"] == "song_filming")]

    SG = nx.Graph()
    node_types = {}
    node_labels = {}

    SG.add_node(target_film)
    node_types[target_film] = "Film"
    node_labels[target_film] = f"{target_title}" if "(" in str(target_title) else f"{target_title} ({target_year})"

    # Add limited representative nodes per relation for readability
    limits = {"filming": 4, "narrative": 3, "genre": 3, "director": 2, "cast_member": 4}
    seen_rel = collections.Counter()
    for _, row in sub_claims.iterrows():
        rel = row["relation"]
        if rel not in limits or seen_rel[rel] >= limits[rel]:
            continue
        obj = row["object_id"]
        seen_rel[rel] += 1
        SG.add_edge(target_film, obj, rel=rel)
        if rel in ("filming", "narrative"):
            node_types[obj] = "Heritage" if str(obj).startswith("heritage:") else "Place"
            node_labels[obj] = str(places.get(obj, obj))[:22]
        elif rel == "genre":
            node_types[obj] = "Genre"
            ev = "" if pd.isna(row.get("evidence")) else str(row.get("evidence"))
            glabel = ev.split("genre:", 1)[-1].split(";")[0].strip() if "genre:" in ev else ev.split(";")[0].strip()
            node_labels[obj] = glabel[:20] if glabel else f"Genre #{seen_rel['genre']}"
        else:
            node_types[obj] = "Person"
            node_labels[obj] = str(people.get(obj, obj))[:20]

    for sid in list(song_ids)[:3]:
        SG.add_edge(sid, target_film, rel="in_film")
        node_types[sid] = "Song"
        node_labels[sid] = str(songs.get(sid, sid))[:20]
        for _, srow in song_loc_claims[song_loc_claims["subject_id"] == sid].iterrows():
            pl = srow["object_id"]
            SG.add_edge(sid, pl, rel="song_filming")
            node_types[pl] = "Place"
            node_labels[pl] = str(places.get(pl, pl))[:20]

    type_colors = {
        "Film": PALETTE["navy"],
        "Place": PALETTE["green"],
        "Heritage": PALETTE["gold"],
        "Song": PALETTE["teal"],
        "Person": PALETTE["orange"],
        "Genre": PALETTE["purple"],
    }
    pos = nx.spring_layout(SG, seed=42, k=0.9)
    ax2.grid(False)
    ax2.axis("off")
    ax2.set_title(f"B. Multi-Relational Ego Subgraph: {node_labels[target_film]}")

    nx.draw_networkx_edges(SG, pos, ax=ax2, alpha=0.55, width=1.4, edge_color="#666666")
    for ntype, col in type_colors.items():
        nlist = [n for n in SG.nodes() if node_types.get(n) == ntype]
        if nlist:
            nx.draw_networkx_nodes(
                SG, pos, nodelist=nlist, ax=ax2,
                node_color=col, node_size=480 if ntype == "Film" else 280,
                edgecolors="white", linewidths=1.2, label=ntype
            )
    nx.draw_networkx_labels(SG, pos, labels=node_labels, ax=ax2, font_size=7.5, font_weight="bold")
    ax2.legend(loc="lower left", frameon=True, facecolor="white", fontsize=8, ncol=3)

    plt.tight_layout()
    plt.savefig(FIGURES / "02_graph_topology_and_visualization.png")
    plt.close(fig)

    return {
        "graph_nodes": int(G.number_of_nodes()),
        "graph_unique_edges": int(G.number_of_edges()),
        "mean_degree": round(float(degrees.mean()), 3),
        "median_degree": float(np.median(degrees)),
        "max_degree": int(degrees.max()),
    }


def fig3_multihop_analysis(d):
    claims = d["claims"]
    places = d["places"].set_index("place_id")["place_name"].to_dict()
    people = d["people"].set_index("person_id")["name"].to_dict()

    film_filming = claims[claims["relation"] == "filming"][["subject_id", "object_id"]].drop_duplicates()
    film_narrative = claims[claims["relation"] == "narrative"][["subject_id", "object_id"]].drop_duplicates()
    film_loc_any = pd.concat([film_filming, film_narrative]).drop_duplicates()
    person_film = claims[claims["relation"].isin(["cast_member", "director"])][["object_id", "subject_id"]].drop_duplicates()
    person_film.columns = ["person_id", "film_id"]

    # 2-hop: Person -> Film -> Filming Place
    p2loc = person_film.merge(film_filming, left_on="film_id", right_on="subject_id")
    top_people = (
        p2loc.groupby("person_id")
        .agg(distinct_places=("object_id", "nunique"), distinct_films=("film_id", "nunique"))
        .sort_values(["distinct_places", "distinct_films"], ascending=False)
        .head(12)
        .reset_index()
    )
    top_people["name"] = top_people["person_id"].map(lambda x: people.get(x, x))
    top_people.to_csv(TABLES / "multihop_top_people.csv", index=False)

    # Multi-hop reachability from Heritage Sites
    heritage_ids = set(
        d["places"].loc[
            d["places"]["place_id"].astype(str).str.startswith("heritage:")
            | (d["places"]["heritage_kind"].notna() & (d["places"]["heritage_kind"] != "")),
            "place_id",
        ]
    )
    # 1-hop: Films filmed/set at heritage sites
    h_films_filming = set(film_filming[film_filming["object_id"].isin(heritage_ids)]["subject_id"])
    h_films_narrative = set(film_narrative[film_narrative["object_id"].isin(heritage_ids)]["subject_id"])
    h_films_all = h_films_filming | h_films_narrative

    # 2-hop: People & Songs connected to those heritage-linked films
    h_people = set(person_film[person_film["film_id"].isin(h_films_all)]["person_id"])
    song_film = claims[claims["relation"] == "in_film"][["subject_id", "object_id"]].drop_duplicates()
    h_songs = set(song_film[song_film["object_id"].isin(h_films_all)]["subject_id"])

    # 3-hop: Other non-heritage places co-visited by heritage-linked films
    h_co_places = set(film_loc_any[film_loc_any["subject_id"].isin(h_films_all)]["object_id"]) - heritage_ids

    # Song-location vs Film-location trap (3-hop Song -> Film -> Place)
    song_filming_direct = set(claims[claims["relation"] == "song_filming"]["subject_id"])
    songs_in_filming_films = set(song_film[song_film["object_id"].isin(set(film_filming["subject_id"]))]["subject_id"])

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14, 5.8))

    # Panel A: 2-Hop Person -> Film -> Filming Place
    tp = top_people.iloc[::-1]
    y_pos = np.arange(len(tp))
    ax1.barh(y_pos, tp["distinct_places"], color=PALETTE["blue"], label="Distinct Filming Places (2-hop)")
    ax1.set_yticks(y_pos)
    ax1.set_yticklabels(tp["name"], fontsize=9)
    ax1.set_xlabel("Distinct Filming Locations Reached via 2-Hop Traversal")
    ax1.set_title("A. 2-Hop Reasoning: Top Cast/Directors by Filming Footprint")
    for idx, (_, row) in enumerate(tp.iterrows()):
        ax1.text(row["distinct_places"] + 0.8, idx, f"{row['distinct_places']} places ({row['distinct_films']} films)",
                 va="center", fontsize=8)
    ax1.set_xlim(0, tp["distinct_places"].max() * 1.35)

    # Panel B: Multi-Hop Expansion from UNESCO Heritage Sites
    hop_labels = [
        "0-hop: Linked\nHeritage Sites",
        "1-hop: Films\n(filmedAt / setIn)",
        "2-hop: Film-Linked\nSongs",
        "2-hop: Cast &\nDirectors",
        "3-hop: Co-Filmed\nOther Places",
    ]
    linked_heritage = len(set(film_loc_any[film_loc_any["object_id"].isin(heritage_ids)]["object_id"]))
    hop_vals = [linked_heritage, len(h_films_all), len(h_songs), len(h_people), len(h_co_places)]
    hop_cols = [PALETTE["gold"], PALETTE["navy"], PALETTE["teal"], PALETTE["orange"], PALETTE["green"]]

    bars = ax2.bar(hop_labels, hop_vals, color=hop_cols, edgecolor="white")
    ax2.set_yscale("log")
    ax2.set_ylabel("Reachable Entities (log scale)")
    ax2.set_title("B. Multi-Hop Knowledge Expansion from Heritage Sites")
    ax2.set_ylim(1, max(hop_vals) * 3)
    for bar, v in zip(bars, hop_vals):
        ax2.text(bar.get_x() + bar.get_width() / 2, v * 1.18, f"{v:,}", ha="center", fontsize=9, fontweight="bold")

    plt.tight_layout()
    plt.savefig(FIGURES / "03_multihop_analysis.png")
    plt.close(fig)

    return {
        "heritage_linked_sites": linked_heritage,
        "heritage_1hop_films": len(h_films_all),
        "heritage_2hop_songs": len(h_songs),
        "heritage_2hop_people": len(h_people),
        "heritage_3hop_co_places": len(h_co_places),
        "songs_with_direct_filming_evidence": len(song_filming_direct),
        "songs_in_films_with_filming_locs": len(songs_in_filming_films),
    }


def fig4_geospatial_distribution(d):
    places = d["places"].copy()
    claims = d["claims"]

    places["lat"] = pd.to_numeric(places["latitude"], errors="coerce")
    places["lon"] = pd.to_numeric(places["longitude"], errors="coerce")
    geo = places.dropna(subset=["lat", "lon"]).copy()

    filming_pids = set(claims.loc[claims["relation"] == "filming", "object_id"])
    narrative_pids = set(claims.loc[claims["relation"] == "narrative", "object_id"])
    heritage_pids = set(
        places.loc[
            places["place_id"].astype(str).str.startswith("heritage:")
            | (places["heritage_kind"].notna() & (places["heritage_kind"] != "")),
            "place_id",
        ]
    )

    geo["role"] = "Other / Unlinked"
    geo.loc[geo["place_id"].isin(narrative_pids), "role"] = "Narrative Only"
    geo.loc[geo["place_id"].isin(filming_pids), "role"] = "Filming Only"
    geo.loc[geo["place_id"].isin(filming_pids & narrative_pids), "role"] = "Both Filming & Narrative"
    geo.loc[geo["place_id"].isin(heritage_pids & (filming_pids | narrative_pids)), "role"] = "Linked Heritage Site"

    fig = plt.figure(figsize=(15, 9.5))
    gs = fig.add_gridspec(2, 2, height_ratios=[1.15, 1.0])
    ax_map = fig.add_subplot(gs[0, :])
    ax_top = fig.add_subplot(gs[1, 0])
    ax_prox = fig.add_subplot(gs[1, 1])

    # Panel A: Global Spatial Footprint
    role_styles = [
        ("Narrative Only", PALETTE["green"], 14, 0.45),
        ("Filming Only", PALETTE["blue"], 16, 0.55),
        ("Both Filming & Narrative", PALETTE["purple"], 22, 0.7),
        ("Linked Heritage Site", PALETTE["gold"], 45, 0.95),
    ]
    for rname, col, sz, alp in role_styles:
        sub = geo[geo["role"] == rname]
        ax_map.scatter(sub["lon"], sub["lat"], s=sz, c=col, alpha=alp, label=f"{rname} ({len(sub):,})", edgecolors="none")

    ax_map.set_xlim(-175, 180)
    ax_map.set_ylim(-60, 82)
    ax_map.set_xlabel("Longitude")
    ax_map.set_ylabel("Latitude")
    ax_map.set_title("A. Global Geospatial Footprint of Hindi Cinema Locations (1970–2025)")
    ax_map.legend(loc="lower left", frameon=True, facecolor="white", ncol=4, fontsize=9)

    # Panel B: Top 12 Filming vs Narrative Locations
    pnames = places.set_index("place_id")["place_name"].to_dict()
    f_counts = claims[claims["relation"] == "filming"]["object_id"].value_counts()
    n_counts = claims[claims["relation"] == "narrative"]["object_id"].value_counts()
    top_ids = list(pd.concat([f_counts, n_counts], axis=1).fillna(0).sum(axis=1).sort_values(ascending=False).head(12).index)

    comp = pd.DataFrame({
        "place": [str(pnames.get(pid, pid))[:24] for pid in top_ids],
        "filming": [int(f_counts.get(pid, 0)) for pid in top_ids],
        "narrative": [int(n_counts.get(pid, 0)) for pid in top_ids],
    })
    comp.to_csv(TABLES / "top_filming_vs_narrative_places.csv", index=False)

    comp_rev = comp.iloc[::-1]
    y = np.arange(len(comp_rev))
    h = 0.38
    ax_top.barh(y + h / 2, comp_rev["filming"], height=h, color=PALETTE["blue"], label="Filming (filmedAt)")
    ax_top.barh(y - h / 2, comp_rev["narrative"], height=h, color=PALETTE["green"], label="Narrative (setIn)")
    ax_top.set_yticks(y)
    ax_top.set_yticklabels(comp_rev["place"], fontsize=8.5)
    ax_top.set_xlabel("Number of Film Claims")
    ax_top.set_title("B. Top Places: Real Filming vs. Story Setting")
    ax_top.legend(frameon=True, facecolor="white")

    # Panel C: Distance of Filming Locations to Nearest UNESCO Heritage Site
    her_geo = geo[geo["place_id"].astype(str).str.startswith("heritage:")].dropna(subset=["lat", "lon"])
    film_geo = geo[geo["place_id"].isin(filming_pids)].dropna(subset=["lat", "lon"])

    h_lats = her_geo["lat"].values
    h_lons = her_geo["lon"].values
    min_dists = []
    for lat, lon in zip(film_geo["lat"].values, film_geo["lon"].values):
        dists = haversine_km(lat, lon, h_lats, h_lons)
        min_dists.append(float(dists.min()))
    min_dists = np.array(min_dists)

    bins = [0, 1, 5, 25, 100, 500, 25000]
    bin_labels = ["< 1 km", "1–5 km", "5–25 km", "25–100 km", "100–500 km", "> 500 km"]
    cats = pd.cut(min_dists, bins=bins, labels=bin_labels, include_lowest=True)
    bcounts = cats.value_counts().reindex(bin_labels)

    bars = ax_prox.bar(bin_labels, bcounts.values, color=PALETTE["gold"], edgecolor="white")
    ax_prox.set_ylabel("Number of Geocoded Filming Places")
    ax_prox.set_ylim(0, bcounts.values.max() * 1.15)
    ax_prox.set_xlabel("Distance to Nearest UNESCO World Heritage Property")
    ax_prox.set_title("C. Filming Place Proximity to UNESCO Heritage Properties")
    for bar, v in zip(bars, bcounts.values):
        ax_prox.text(bar.get_x() + bar.get_width() / 2, v + 8, f"{v:,}", ha="center", fontsize=8.5)

    pd.DataFrame({"distance_band": bin_labels, "filming_places": bcounts.values}).to_csv(
        TABLES / "heritage_proximity_stats.csv", index=False
    )

    plt.tight_layout()
    plt.savefig(FIGURES / "04_geospatial_distribution.png")
    plt.close(fig)

    return {
        "geocoded_places": int(len(geo)),
        "filming_places_within_5km_heritage": int((min_dists <= 5.0).sum()),
        "filming_places_within_25km_heritage": int((min_dists <= 25.0).sum()),
        "median_heritage_distance_km": round(float(np.median(min_dists)), 2),
    }


def fig5_real_vs_fake_provenance(d):
    claims = d["claims"]
    places = d["places"]
    decisions = d["decisions"]
    issues = d["issues"]
    loc_review = d["loc_review"]

    # 1. Real vs Unverified / Quality Issues across the entire KG
    accepted_loc = len(claims[claims["relation"].isin(["filming", "narrative", "song_filming"])])
    review_only_loc = len(loc_review)

    # 2. Song-location 437-row human verification funnel
    dec_counts = decisions["status"].value_counts()

    # 3. Real Filming Country vs Fictional Narrative Country (for films having BOTH)
    p_country = places.set_index("place_id")["country_names"].to_dict()
    f_df = claims[claims["relation"] == "filming"][["subject_id", "object_id"]].copy()
    n_df = claims[claims["relation"] == "narrative"][["subject_id", "object_id"]].copy()
    f_df["country"] = f_df["object_id"].map(p_country).fillna("")
    n_df["country"] = n_df["object_id"].map(p_country).fillna("")

    f_by_film = f_df[f_df["country"] != ""].groupby("subject_id")["country"].apply(lambda s: set("|".join(s).split("|")) - {""})
    n_by_film = n_df[n_df["country"] != ""].groupby("subject_id")["country"].apply(lambda s: set("|".join(s).split("|")) - {""})

    both_films = sorted(set(f_by_film.index) & set(n_by_film.index))
    exact_match = 0
    partial_overlap = 0
    complete_mismatch = 0
    for fid in both_films:
        fc = f_by_film[fid]
        nc = n_by_film[fid]
        if fc == nc:
            exact_match += 1
        elif fc & nc:
            partial_overlap += 1
        else:
            complete_mismatch += 1

    fig, (ax1, ax2, ax3) = plt.subplots(1, 3, figsize=(16, 5.2))

    # Panel A: Verified vs Review-Only vs Issue Claims
    cat_labels = [
        "Accepted\nLocs",
        "Review-Only\nLocs",
        "Song Rows\nFlagged",
        "Year\nConflicts",
        "Unresolved\nSong-Film",
    ]
    cat_vals = [
        accepted_loc,
        review_only_loc,
        int((issues["kind"] == "song_row_needs_review").sum()),
        int((issues["kind"] == "release_year_disagreement").sum()),
        int((issues["kind"] == "unresolved_song_film").sum()),
    ]
    cat_cols = [PALETTE["green"], PALETTE["gold"], PALETTE["orange"], PALETTE["red"], PALETTE["purple"]]
    bars1 = ax1.bar(cat_labels, cat_vals, color=cat_cols, edgecolor="white")
    ax1.set_ylabel("Record Count")
    ax1.set_ylim(0, max(cat_vals) * 1.16)
    ax1.set_title("A. Accepted Claims vs. Quarantined / Flagged Data")
    ax1.tick_params(axis="x", labelsize=8.5)
    for bar, v in zip(bars1, cat_vals):
        ax1.text(bar.get_x() + bar.get_width() / 2, v + 300, f"{v:,}", ha="center", fontsize=8.5, fontweight="bold")

    # Panel B: Song-Location Candidate Verification (437 scraped candidates)
    s_labels = ["Rejected\n(Generic/False)", "Rejected /\nDuplicate", "Needs\nReview", "Verified\n(Supported)"]
    s_vals = [
        int(dec_counts.get("rejected", 0)),
        int(dec_counts.get("rejected_or_duplicate", 0)),
        int(dec_counts.get("needs_review", 0)),
        int(dec_counts.get("source_supported", 0)),
    ]
    s_cols = [PALETTE["red"], PALETTE["orange"], PALETTE["gold"], PALETTE["green"]]
    bars2 = ax2.bar(s_labels, s_vals, color=s_cols, edgecolor="white")
    ax2.set_ylabel("Candidate Count (Total = 437)")
    ax2.set_ylim(0, max(s_vals) * 1.18)
    ax2.set_title("B. Real vs. False-Positive Song Location Candidates")
    for bar, v in zip(bars2, s_vals):
        pct = 100.0 * v / sum(s_vals)
        ax2.text(bar.get_x() + bar.get_width() / 2, v + 6, f"{v}\n({pct:.1f}%)", ha="center", fontsize=8.5, fontweight="bold")

    # Panel C: Real Filming Country vs Fictional Narrative Country
    div_labels = ["Exact Country\nMatch", "Partial Country\nOverlap", "Complete\nDivergence"]
    div_vals = [exact_match, partial_overlap, complete_mismatch]
    div_cols = [PALETTE["green"], PALETTE["teal"], PALETTE["red"]]
    bars3 = ax3.bar(div_labels, div_vals, color=div_cols, edgecolor="white")
    ax3.set_ylabel(f"Films with Both Labels (n = {len(both_films)})")
    ax3.set_ylim(0, max(div_vals) * 1.18)
    ax3.set_title("C. Real Filming vs. Fictional Setting Divergence")
    for bar, v in zip(bars3, div_vals):
        pct = 100.0 * v / len(both_films) if both_films else 0.0
        ax3.text(bar.get_x() + bar.get_width() / 2, v + 14, f"{v}\n({pct:.1f}%)", ha="center", fontsize=8.5, fontweight="bold")

    plt.tight_layout()
    plt.savefig(FIGURES / "05_real_vs_fake_provenance.png")
    plt.close(fig)

    pd.DataFrame({
        "metric": cat_labels + ["Song: " + x for x in s_labels] + ["Country: " + x for x in div_labels],
        "count": cat_vals + s_vals + div_vals,
    }).to_csv(TABLES / "real_vs_fake_breakdown.csv", index=False)

    return {
        "accepted_location_claims": accepted_loc,
        "quarantined_review_only_claims": review_only_loc,
        "song_candidates_reviewed": int(sum(s_vals)),
        "song_candidates_verified": int(dec_counts.get("source_supported", 0)),
        "song_candidate_precision_pct": round(100.0 * dec_counts.get("source_supported", 0) / sum(s_vals), 2),
        "films_with_both_filming_and_narrative_country": len(both_films),
        "country_exact_match": exact_match,
        "country_partial_overlap": partial_overlap,
        "country_complete_divergence": complete_mismatch,
    }


def fig6_temporal_internationalization_and_provenance(d):
    claims = d["claims"]
    films = d["films"][["film_id", "release_year"]].copy()
    films["year"] = pd.to_numeric(films["release_year"], errors="coerce")
    places = d["places"][["place_id", "country_codes", "country_names"]].copy()

    filming = claims[claims["relation"] == "filming"][["subject_id", "object_id", "method"]].merge(
        films, left_on="subject_id", right_on="film_id", how="left"
    ).merge(places, left_on="object_id", right_on="place_id", how="left")

    filming = filming[(filming["year"] >= 1970) & (filming["year"] <= 2025)].copy()
    has_country = filming["country_codes"].fillna("").ne("") | filming["country_names"].fillna("").ne("")
    filming = filming[has_country].copy()
    filming["decade"] = (filming["year"] // 10 * 10).astype(int).astype(str) + "s"
    filming["is_india"] = (
        filming["country_codes"].fillna("").str.contains(r"\bIN\b", regex=True)
        | filming["country_names"].fillna("").str.contains(r"\bIndia\b", regex=True)
    )

    dec_stats = filming.groupby("decade").agg(
        total=("claim_id", "count") if "claim_id" in filming else ("subject_id", "count"),
        india=("is_india", "sum"),
    ).reset_index()
    dec_stats["international"] = dec_stats["total"] - dec_stats["india"]
    dec_stats["intl_pct"] = 100.0 * dec_stats["international"] / dec_stats["total"]
    dec_stats.to_csv(TABLES / "decade_internationalization.csv", index=False)

    # Provenance method breakdown for location claims
    loc_claims = claims[claims["relation"].isin(["filming", "narrative", "song_filming"])]
    method_counts = loc_claims["method"].value_counts().head(8)[::-1]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14, 5.2))

    # Panel A: Decade Internationalization
    x = np.arange(len(dec_stats))
    w = 0.55
    ax1.bar(x, dec_stats["india"], width=w, color=PALETTE["orange"], label="India Filming Claims")
    ax1.bar(x, dec_stats["international"], width=w, bottom=dec_stats["india"], color=PALETTE["blue"], label="International Filming Claims")
    ax1.set_xticks(x)
    ax1.set_xticklabels(dec_stats["decade"])
    ax1.set_ylabel("Filming Location Claims")
    ax1.set_title("A. Internationalization of Hindi Cinema Filming (1970s–2020s)")
    ax1.legend(frameon=True, facecolor="white")
    for idx, row in dec_stats.iterrows():
        ax1.text(idx, row["total"] + 30, f"{row['intl_pct']:.1f}% intl", ha="center", fontsize=8.5, fontweight="bold")

    # Panel B: Provenance Method Breakdown for Geospatial Claims
    bars = ax2.barh(method_counts.index, method_counts.values, color=PALETTE["teal"], edgecolor="white")
    ax2.set_xlabel("Number of Location Claims")
    ax2.set_title("B. Source & Extraction Method Provenance (Location Claims)")
    ax2.set_xlim(0, method_counts.max() * 1.18)
    for bar, v in zip(bars, method_counts.values):
        ax2.text(v + 60, bar.get_y() + bar.get_height() / 2, f"{v:,}", va="center", fontsize=8.5)

    plt.tight_layout()
    plt.savefig(FIGURES / "06_heritage_and_temporal_geography.png")
    plt.close(fig)

    return {"decades": dec_stats.to_dict(orient="records")}


def main():
    print("Loading integrated graph data...", flush=True)
    d = load_data()
    metrics = {
        "overview": fig1_dataset_overview(d),
        "topology": fig2_graph_topology(d),
        "multihop": fig3_multihop_analysis(d),
        "geospatial": fig4_geospatial_distribution(d),
        "real_vs_fake": fig5_real_vs_fake_provenance(d),
        "temporal_and_provenance": fig6_temporal_internationalization_and_provenance(d),
    }
    (RESULTS / "paper_metrics.json").write_text(json.dumps(metrics, indent=2), encoding="utf-8")
    print(json.dumps(metrics, indent=2))
    print(f"Saved 6 figures to {FIGURES}, CSV tables to {TABLES}, and metrics to {RESULTS / 'paper_metrics.json'}")


if __name__ == "__main__":
    main()
