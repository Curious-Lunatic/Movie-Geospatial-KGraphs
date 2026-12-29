#!/usr/bin/env python3
"""Generate 14 distinct, single-topic publication-ready figures, CSV tables, Markdown/LaTeX tables, and JSON metrics in RESULTS/."""
import collections
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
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

plt.rcParams.update({
    "figure.dpi": 300,
    "savefig.dpi": 300,
    "font.family": "sans-serif",
    "font.size": 10.5,
    "axes.titlesize": 12.5,
    "axes.titleweight": "bold",
    "axes.labelsize": 10.5,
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
    return {
        "films": pd.read_csv(DATA / "films.csv", low_memory=False),
        "places": pd.read_csv(DATA / "places.csv", low_memory=False),
        "claims": pd.read_csv(DATA / "claims.csv", low_memory=False),
        "songs": pd.read_csv(DATA / "songs.csv", low_memory=False),
        "people": pd.read_csv(DATA / "people.csv", low_memory=False),
        "loc_review": pd.read_csv(DATA / "location_review.csv", low_memory=False),
        "issues": pd.read_csv(DATA / "issues.csv", low_memory=False),
        "decisions": pd.read_csv(SONG_REVIEW / "decisions.csv", low_memory=False),
        "summary": json.loads((DATA / "summary.json").read_text(encoding="utf-8")),
    }


def generate_overview_figures(d):
    summary = d["summary"]
    films = d["films"].copy()
    claims = d["claims"]

    rel_counts = claims["relation"].value_counts()
    entity_rows = [
        ("Entity", "Characters (Film-Scoped Roles)", "gwm:Character", summary["characters"], PALETTE["purple"]),
        ("Entity", "People (Cast, Directors, Music)", "gwm:Person", summary["people"], PALETTE["blue"]),
        ("Entity", "Songs", "gwm:Song", summary["songs"], PALETTE["teal"]),
        ("Entity", "Films (1970–2025)", "gwm:Film", summary["films"], PALETTE["navy"]),
        ("Entity", "Places & Heritage Sites", "gwm:Place", summary["places"], PALETTE["green"]),
        ("Entity", "Genres", "gwm:Genre", summary["genres"], PALETTE["gray"]),
    ]
    edge_rows = [
        ("Edge", "Cast Membership", "gwm:castMember", int(rel_counts.get("cast_member", 0)), PALETTE["orange"]),
        ("Edge", "Character Portrayal", "gwm:portrays", int(rel_counts.get("portrays", 0)), PALETTE["orange"]),
        ("Edge", "Character-in-Film", "gwm:characterInFilm", int(rel_counts.get("character_in_film", 0)), PALETTE["orange"]),
        ("Edge", "Song Performer", "gwm:performedBy", int(rel_counts.get("performed_by", 0)), PALETTE["orange"]),
        ("Edge", "Song-in-Film", "gwm:inFilm", int(rel_counts.get("in_film", 0)), PALETTE["orange"]),
        ("Edge", "Film Genre", "gwm:hasGenre", int(rel_counts.get("genre", 0)), PALETTE["orange"]),
        ("Edge", "Film Filming Location", "gwm:filmedAt", int(rel_counts.get("filming", 0)), PALETTE["red"]),
        ("Edge", "Film Director", "gwm:directedBy", int(rel_counts.get("director", 0)), PALETTE["orange"]),
        ("Edge", "Film Narrative Setting", "gwm:setIn", int(rel_counts.get("narrative", 0)), PALETTE["red"]),
        ("Edge", "Song Lyricist", "gwm:lyricsBy", int(rel_counts.get("lyrics_by", 0)), PALETTE["orange"]),
        ("Edge", "Song Composer", "gwm:composedBy", int(rel_counts.get("composed_by", 0)), PALETTE["orange"]),
        ("Edge", "Song Filming Location", "gwm:songFilmedAt", int(rel_counts.get("song_filming", 0)), PALETTE["gold"]),
    ]

    # Fig 01: Entity & Relation Scale
    plot_items = [(f"{r[0]}: {r[1]} ({r[2]})", r[3], r[4]) for r in (entity_rows[:5] + edge_rows[:9] + [edge_rows[-1]])]
    labels = [x[0] for x in plot_items][::-1]
    vals = [x[1] for x in plot_items][::-1]
    colors = [x[2] for x in plot_items][::-1]

    fig, ax = plt.subplots(figsize=(10.5, 6.2))
    bars = ax.barh(labels, vals, color=colors, edgecolor="white", linewidth=0.6)
    ax.set_xscale("log")
    ax.set_xlabel("Record Count (log10 scale)")
    ax.set_title("Knowledge Graph Entity & Relationship Inventory (1970–2025)")
    ax.set_xlim(10, max(vals) * 5)
    for bar, v in zip(bars, vals):
        ax.text(v * 1.15, bar.get_y() + bar.get_height() / 2, f"{v:,}", va="center", fontsize=8.5)
    plt.tight_layout()
    plt.savefig(FIGURES / "fig01_entity_relation_scale.png")
    plt.close(fig)

    # Fig 02: Temporal Film Coverage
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

    fig, ax = plt.subplots(figsize=(10, 5.2))
    ax.fill_between(yearly["year"], yearly["total"], color=PALETTE["navy"], alpha=0.16, label="Total Catalogued Films")
    ax.plot(yearly["year"], yearly["total"], color=PALETTE["navy"], linewidth=2.2)
    ax.plot(yearly["year"], yearly["filming"], color=PALETTE["red"], linewidth=2.2, label="Films with Filming Location (gwm:filmedAt)")
    ax.plot(yearly["year"], yearly["narrative"], color=PALETTE["green"], linewidth=2.2, linestyle="--", label="Films with Narrative Setting (gwm:setIn)")
    ax.set_xlabel("Release Year")
    ax.set_ylabel("Number of Films")
    ax.set_title("Temporal Film Coverage & Geospatial Linking (1970–2025)")
    ax.legend(frameon=True, facecolor="white", framealpha=0.95)
    plt.tight_layout()
    plt.savefig(FIGURES / "fig02_temporal_film_coverage.png")
    plt.close(fig)

    total_entities = sum(r[3] for r in entity_rows)
    total_claims = sum(r[3] for r in edge_rows)
    table_rows = []
    for kind, label, onto, count, _ in entity_rows:
        table_rows.append({"kind": kind, "label": label, "ontology_term": onto, "count": count, "share_within_kind_pct": round(100.0 * count / total_entities, 2)})
    for kind, label, onto, count, _ in edge_rows:
        table_rows.append({"kind": kind, "label": label, "ontology_term": onto, "count": count, "share_within_kind_pct": round(100.0 * count / total_claims, 2)})
    pd.DataFrame(table_rows).to_csv(TABLES / "entity_edge_summary.csv", index=False)

    return {
        "total_catalogued_entities": int(total_entities),
        "total_sourced_claims": int(total_claims),
        "distinct_relationships": int(summary["distinct_relationships"]),
        "films_total": int(summary["films"]),
        "films_with_filming_locations": int(summary["films_with_filming_locations"]),
        "films_with_filming_pct": round(100.0 * summary["films_with_filming_locations"] / summary["films"], 2),
        "films_with_narrative_locations": int(summary["films_with_narrative_locations"]),
        "films_with_narrative_pct": round(100.0 * summary["films_with_narrative_locations"] / summary["films"], 2),
        "yearly_peak_year": int(yearly.loc[yearly["total"].idxmax(), "year"]),
        "yearly_peak_films": int(yearly["total"].max()),
    }


def generate_topology_figures(d):
    claims = d["claims"]
    summary = d["summary"]
    films = d["films"].set_index("film_id")["title"].to_dict()
    places = d["places"].set_index("place_id")["place_name"].to_dict()
    songs = d["songs"].set_index("song_id")["title"].to_dict()
    people = d["people"].set_index("person_id")["name"].to_dict()

    G = nx.Graph()
    edge_pairs = claims[["subject_id", "object_id"]].dropna().drop_duplicates()
    G.add_edges_from(edge_pairs.itertuples(index=False, name=None))

    degrees = np.array([deg for _, deg in G.degree()])
    deg_counts = collections.Counter(degrees)
    xs = np.array(sorted(deg_counts.keys()))
    ys = np.array([deg_counts[x] for x in xs])

    components = sorted((len(c) for c in nx.connected_components(G)), reverse=True)
    lcc_nodes = components[0] if components else 0
    total_catalogued = (
        summary["films"] + summary["songs"] + summary["people"]
        + summary["places"] + summary["characters"] + summary["genres"]
    )
    isolated_nodes = total_catalogued - G.number_of_nodes()

    # Fig 03: Degree Distribution
    fig, ax = plt.subplots(figsize=(9.5, 5.8))
    ax.scatter(xs, ys, s=22, alpha=0.75, color=PALETTE["blue"], edgecolors="none")
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_xlabel("Node Degree k (log10 scale)")
    ax.set_ylabel("Number of Nodes P(k) (log10 scale)")
    ax.set_title("Knowledge Graph Degree Distribution (Heavy-Tailed Topology)")

    mask = xs >= 2
    gamma_est = None
    if mask.sum() > 2:
        slope, intercept = np.polyfit(np.log10(xs[mask]), np.log10(ys[mask]), 1)
        gamma_est = round(float(-slope), 2)
        fit_y = 10 ** (intercept + slope * np.log10(xs[mask]))
        ax.plot(xs[mask], fit_y, color=PALETTE["red"], linestyle="--", linewidth=2,
                label=f"Log-log linear fit (γ ≈ {gamma_est:.2f})")
        ax.legend(frameon=True, facecolor="white")

    stats_text = (
        f"Active Nodes: {G.number_of_nodes():,} (Isolated: {isolated_nodes:,})\n"
        f"Unique Undirected Edges: {G.number_of_edges():,}\n"
        f"Connected Components: {len(components):,}\n"
        f"Largest Component: {lcc_nodes:,} ({100.0 * lcc_nodes / G.number_of_nodes():.2f}%)\n"
        f"Mean / Median Degree: {degrees.mean():.2f} / {np.median(degrees):.1f}\n"
        f"Max Degree: {degrees.max():,}"
    )
    ax.text(0.04, 0.06, stats_text, transform=ax.transAxes, fontsize=9,
            bbox=dict(boxstyle="round,pad=0.5", facecolor="white", edgecolor="#cccccc"))
    plt.tight_layout()
    plt.savefig(FIGURES / "fig03_degree_distribution.png")
    plt.close(fig)

    # Fig 04: Fanaa (2006) Ego Subgraph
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
    node_types, node_labels = {}, {}
    SG.add_node(target_film)
    node_types[target_film] = "Film"
    node_labels[target_film] = f"{target_title}" if "(" in str(target_title) else f"{target_title} ({target_year})"

    limits = {"filming": 3, "narrative": 2, "genre": 2, "director": 1, "cast_member": 4}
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
            node_labels[obj] = glabel[:18] if glabel else f"Genre #{seen_rel['genre']}"
        else:
            node_types[obj] = "Person"
            node_labels[obj] = str(people.get(obj, obj))[:20]

    for sid in list(song_ids)[:3]:
        SG.add_edge(sid, target_film, rel="in_film")
        node_types[sid] = "Song"
        node_labels[sid] = str(songs.get(sid, sid))[:22]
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
    fig, ax = plt.subplots(figsize=(9.5, 6.2))
    pos = nx.spring_layout(SG, seed=42, k=1.1)
    ax.grid(False)
    ax.axis("off")
    ax.set_title(f"Multi-Relational Ego Subgraph: {node_labels[target_film]}")
    nx.draw_networkx_edges(SG, pos, ax=ax, alpha=0.55, width=1.6, edge_color="#666666")
    for ntype, col in type_colors.items():
        nlist = [n for n in SG.nodes() if node_types.get(n) == ntype]
        if nlist:
            nx.draw_networkx_nodes(
                SG, pos, nodelist=nlist, ax=ax,
                node_color=col, node_size=620 if ntype == "Film" else 340,
                edgecolors="white", linewidths=1.4, label=ntype
            )
    nx.draw_networkx_labels(SG, pos, labels=node_labels, ax=ax, font_size=8.5, font_weight="bold")
    ax.legend(loc="lower left", frameon=True, facecolor="white", fontsize=9, ncol=3)
    plt.tight_layout()
    plt.savefig(FIGURES / "fig04_fanaa_ego_subgraph.png")
    plt.close(fig)

    topo = {
        "total_catalogued_entities": int(total_catalogued),
        "active_connected_nodes": int(G.number_of_nodes()),
        "isolated_unlinked_entities": int(isolated_nodes),
        "unique_undirected_edges": int(G.number_of_edges()),
        "graph_density": round(float(nx.density(G)), 7),
        "connected_components": int(len(components)),
        "largest_connected_component_nodes": int(lcc_nodes),
        "largest_connected_component_pct": round(100.0 * lcc_nodes / G.number_of_nodes(), 2),
        "mean_degree": round(float(degrees.mean()), 3),
        "std_degree": round(float(degrees.std()), 3),
        "degree_p25": float(np.percentile(degrees, 25)),
        "degree_median": float(np.median(degrees)),
        "degree_p75": float(np.percentile(degrees, 75)),
        "degree_p95": float(np.percentile(degrees, 95)),
        "degree_p99": float(np.percentile(degrees, 99)),
        "max_degree": int(degrees.max()),
        "power_law_exponent_gamma": gamma_est,
    }
    pd.DataFrame([{"metric": k.replace("_", " ").title(), "value": v} for k, v in topo.items()]).to_csv(
        TABLES / "graph_topology_summary.csv", index=False
    )
    return topo


def generate_multihop_figures(d):
    claims = d["claims"]
    people = d["people"].set_index("person_id")["name"].to_dict()

    film_filming = claims[claims["relation"] == "filming"][["subject_id", "object_id"]].drop_duplicates()
    film_narrative = claims[claims["relation"] == "narrative"][["subject_id", "object_id"]].drop_duplicates()
    film_loc_any = pd.concat([film_filming, film_narrative]).drop_duplicates()
    person_film = claims[claims["relation"].isin(["cast_member", "director"])][["object_id", "subject_id"]].drop_duplicates()
    person_film.columns = ["person_id", "film_id"]

    p2loc = person_film.merge(film_filming, left_on="film_id", right_on="subject_id")
    top_people = (
        p2loc.groupby("person_id")
        .agg(distinct_places=("object_id", "nunique"), distinct_films=("film_id", "nunique"))
        .sort_values(["distinct_places", "distinct_films"], ascending=False)
        .head(12)
        .reset_index()
    )
    top_people["name"] = top_people["person_id"].map(lambda x: people.get(x, x))
    top_people["places_per_film"] = (top_people["distinct_places"] / top_people["distinct_films"]).round(2)
    top_people[["name", "distinct_places", "distinct_films", "places_per_film", "person_id"]].to_csv(
        TABLES / "multihop_top_people.csv", index=False
    )

    # Fig 05: 2-Hop Person -> Film -> Filming Place
    fig, ax = plt.subplots(figsize=(9.5, 5.8))
    tp = top_people.iloc[::-1]
    y_pos = np.arange(len(tp))
    ax.barh(y_pos, tp["distinct_places"], color=PALETTE["blue"])
    ax.set_yticks(y_pos)
    ax.set_yticklabels(tp["name"], fontsize=9.5)
    ax.set_xlabel("Distinct Filming Locations Reached (2-Hop: Person → Film → Place)")
    ax.set_title("2-Hop Reasoning: Top 12 Cast & Directors by Filming Footprint")
    for idx, (_, row) in enumerate(tp.iterrows()):
        ax.text(row["distinct_places"] + 2.5, idx, f"{row['distinct_places']} places ({row['distinct_films']} films)",
                va="center", fontsize=8.5)
    ax.set_xlim(0, tp["distinct_places"].max() * 1.35)
    plt.tight_layout()
    plt.savefig(FIGURES / "fig05_multihop_person_footprint.png")
    plt.close(fig)

    # Fig 06: Multi-Hop Expansion from Heritage Sites
    heritage_ids = set(
        d["places"].loc[
            d["places"]["place_id"].astype(str).str.startswith("heritage:")
            | (d["places"]["heritage_kind"].notna() & (d["places"]["heritage_kind"] != "")),
            "place_id",
        ]
    )
    h_films_all = set(film_loc_any[film_loc_any["object_id"].isin(heritage_ids)]["subject_id"])
    h_people = set(person_film[person_film["film_id"].isin(h_films_all)]["person_id"])
    song_film = claims[claims["relation"] == "in_film"][["subject_id", "object_id"]].drop_duplicates()
    h_songs = set(song_film[song_film["object_id"].isin(h_films_all)]["subject_id"])
    h_co_places = set(film_loc_any[film_loc_any["subject_id"].isin(h_films_all)]["object_id"]) - heritage_ids
    linked_heritage = len(set(film_loc_any[film_loc_any["object_id"].isin(heritage_ids)]["object_id"]))

    song_filming_direct = set(claims[claims["relation"] == "song_filming"]["subject_id"])
    songs_in_filming_films = set(song_film[song_film["object_id"].isin(set(film_filming["subject_id"]))]["subject_id"])

    hop_labels = [
        "0-hop:\nHeritage Sites",
        "1-hop:\nLinked Films",
        "2-hop:\nFilm Songs",
        "2-hop:\nCast & Crew",
        "3-hop:\nCo-Filmed Places",
    ]
    hop_vals = [linked_heritage, len(h_films_all), len(h_songs), len(h_people), len(h_co_places)]
    hop_cols = [PALETTE["gold"], PALETTE["navy"], PALETTE["teal"], PALETTE["orange"], PALETTE["green"]]

    fig, ax = plt.subplots(figsize=(9, 5.4))
    bars = ax.bar(hop_labels, hop_vals, color=hop_cols, edgecolor="white", width=0.55)
    ax.set_yscale("log")
    ax.set_ylabel("Reachable Entities (log10 scale)")
    ax.set_title("Multi-Hop Knowledge Expansion from Linked UNESCO Heritage Sites")
    ax.set_ylim(1, max(hop_vals) * 3.5)
    for bar, v in zip(bars, hop_vals):
        ax.text(bar.get_x() + bar.get_width() / 2, v * 1.18, f"{v:,}", ha="center", fontsize=9.5, fontweight="bold")
    plt.tight_layout()
    plt.savefig(FIGURES / "fig06_multihop_heritage_expansion.png")
    plt.close(fig)

    return {
        "heritage_linked_sites": linked_heritage,
        "heritage_1hop_films": len(h_films_all),
        "heritage_2hop_songs": len(h_songs),
        "heritage_2hop_people": len(h_people),
        "heritage_3hop_co_places": len(h_co_places),
        "songs_with_direct_filming_evidence": len(song_filming_direct),
        "songs_in_films_with_filming_locs": len(songs_in_filming_films),
        "song_inheritance_risk_pct": round(100.0 * len(song_filming_direct) / len(songs_in_filming_films), 2),
    }


def generate_geospatial_figures(d):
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

    # Fig 07: Global Geospatial Footprint
    fig, ax = plt.subplots(figsize=(13, 5.8))
    role_styles = [
        ("Narrative Only", PALETTE["green"], 16, 0.5),
        ("Filming Only", PALETTE["blue"], 18, 0.6),
        ("Both Filming & Narrative", PALETTE["purple"], 24, 0.75),
        ("Linked Heritage Site", PALETTE["gold"], 52, 0.95),
    ]
    for rname, col, sz, alp in role_styles:
        sub = geo[geo["role"] == rname]
        ax.scatter(sub["lon"], sub["lat"], s=sz, c=col, alpha=alp, label=f"{rname} (n={len(sub):,})", edgecolors="none")
    ax.set_xlim(-175, 180)
    ax.set_ylim(-60, 82)
    ax.set_xlabel("Longitude (°)")
    ax.set_ylabel("Latitude (°)")
    ax.set_title("Global Geospatial Footprint of Hindi Cinema Locations (1970–2025)")
    ax.legend(loc="lower left", frameon=True, facecolor="white", ncol=4, fontsize=9)
    plt.tight_layout()
    plt.savefig(FIGURES / "fig07_global_spatial_footprint.png")
    plt.close(fig)

    # Fig 08: Top 12 Filming vs Narrative Places
    pnames = places.set_index("place_id")["place_name"].to_dict()
    f_counts = claims[claims["relation"] == "filming"]["object_id"].value_counts()
    n_counts = claims[claims["relation"] == "narrative"]["object_id"].value_counts()
    top_ids = list(pd.concat([f_counts, n_counts], axis=1).fillna(0).sum(axis=1).sort_values(ascending=False).head(12).index)

    comp = pd.DataFrame({
        "place": [str(pnames.get(pid, pid)) for pid in top_ids],
        "filming_claims": [int(f_counts.get(pid, 0)) for pid in top_ids],
        "narrative_claims": [int(n_counts.get(pid, 0)) for pid in top_ids],
    })
    comp["total_claims"] = comp["filming_claims"] + comp["narrative_claims"]
    comp.to_csv(TABLES / "top_filming_vs_narrative_places.csv", index=False)

    fig, ax = plt.subplots(figsize=(9.5, 5.8))
    comp_rev = comp.iloc[::-1]
    y = np.arange(len(comp_rev))
    h = 0.38
    ax.barh(y + h / 2, comp_rev["filming_claims"], height=h, color=PALETTE["blue"], label="Filming (gwm:filmedAt)")
    ax.barh(y - h / 2, comp_rev["narrative_claims"], height=h, color=PALETTE["green"], label="Narrative (gwm:setIn)")
    ax.set_yticks(y)
    ax.set_yticklabels([p[:26] for p in comp_rev["place"]], fontsize=9)
    ax.set_xlabel("Number of Sourced Film Claims")
    ax.set_title("Top 12 Places: Real Filming (filmedAt) vs. Story Setting (setIn)")
    ax.legend(frameon=True, facecolor="white", fontsize=9)
    plt.tight_layout()
    plt.savefig(FIGURES / "fig08_top_filming_vs_narrative_places.png")
    plt.close(fig)

    # Fig 09: Heritage Proximity Distribution
    her_geo = geo[geo["place_id"].astype(str).str.startswith("heritage:")].dropna(subset=["lat", "lon"])
    film_geo = geo[geo["place_id"].isin(filming_pids)].dropna(subset=["lat", "lon"])
    h_lats, h_lons = her_geo["lat"].values, her_geo["lon"].values
    min_dists = np.array([float(haversine_km(lat, lon, h_lats, h_lons).min()) for lat, lon in zip(film_geo["lat"].values, film_geo["lon"].values)])

    bins = [0, 1, 5, 25, 100, 500, 25000]
    bin_labels = ["< 1 km", "1–5 km", "5–25 km", "25–100 km", "100–500 km", "> 500 km"]
    cats = pd.cut(min_dists, bins=bins, labels=bin_labels, include_lowest=True)
    bcounts = cats.value_counts().reindex(bin_labels)

    fig, ax = plt.subplots(figsize=(9, 5.4))
    bars = ax.bar(bin_labels, bcounts.values, color=PALETTE["gold"], edgecolor="white", width=0.58)
    ax.set_ylabel("Geocoded Filming Places (Count)")
    ax.set_ylim(0, bcounts.values.max() * 1.22)
    ax.set_xlabel("Haversine Distance to Nearest UNESCO Heritage Property")
    ax.set_title("Filming Place Proximity to UNESCO World Heritage Properties")
    for bar, v in zip(bars, bcounts.values):
        pct = 100.0 * v / len(min_dists)
        ax.text(bar.get_x() + bar.get_width() / 2, v + 4, f"{v:,}\n({pct:.1f}%)", ha="center", fontsize=8.5, fontweight="bold")
    plt.tight_layout()
    plt.savefig(FIGURES / "fig09_heritage_proximity_distribution.png")
    plt.close(fig)

    pd.DataFrame({
        "distance_band": bin_labels,
        "filming_places": bcounts.values,
        "share_pct": [round(100.0 * v / len(min_dists), 2) for v in bcounts.values],
    }).to_csv(TABLES / "heritage_proximity_stats.csv", index=False)

    prec_counts = places["location_precision"].fillna("unclassified").value_counts()
    prec_labels = {
        "site_reference": "Named Site / Landmark Reference",
        "locality_reference": "City / Town / Locality Reference",
        "region_reference": "State / Province / Region Reference",
        "country_reference": "Country-Level Reference",
        "unknown_reference": "Unresolved / Missing Granularity",
    }
    pd.DataFrame([
        {
            "location_precision": k,
            "description": prec_labels.get(k, k),
            "places_count": int(v),
            "share_pct": round(100.0 * v / len(places), 2),
        }
        for k, v in prec_counts.items()
    ]).to_csv(TABLES / "geospatial_precision_summary.csv", index=False)

    geocoded_set = set(geo["place_id"])
    filming_claims_df = claims[claims["relation"] == "filming"]
    narrative_claims_df = claims[claims["relation"] == "narrative"]

    return {
        "total_places": int(len(places)),
        "geocoded_places": int(len(geo)),
        "geocoded_places_pct": round(100.0 * len(geo) / len(places), 2),
        "geocoded_filming_places": int(len(film_geo)),
        "filming_claims_total": int(len(filming_claims_df)),
        "filming_claims_geocoded_pct": round(100.0 * filming_claims_df["object_id"].isin(geocoded_set).mean(), 2),
        "narrative_claims_total": int(len(narrative_claims_df)),
        "narrative_claims_geocoded_pct": round(100.0 * narrative_claims_df["object_id"].isin(geocoded_set).mean(), 2),
        "filming_places_within_5km_heritage": int((min_dists <= 5.0).sum()),
        "filming_places_within_25km_heritage": int((min_dists <= 25.0).sum()),
        "median_heritage_distance_km": round(float(np.median(min_dists)), 2),
        "mean_heritage_distance_km": round(float(np.mean(min_dists)), 2),
    }


def generate_provenance_figures(d):
    claims = d["claims"]
    places = d["places"]
    decisions = d["decisions"]
    issues = d["issues"]
    loc_review = d["loc_review"]

    accepted_loc = len(claims[claims["relation"].isin(["filming", "narrative", "song_filming"])])
    review_only_loc = len(loc_review)
    dec_counts = decisions["status"].value_counts()

    p_country = places.set_index("place_id")["country_names"].to_dict()
    f_df = claims[claims["relation"] == "filming"][["subject_id", "object_id"]].copy()
    n_df = claims[claims["relation"] == "narrative"][["subject_id", "object_id"]].copy()
    f_df["country"] = f_df["object_id"].map(p_country).fillna("")
    n_df["country"] = n_df["object_id"].map(p_country).fillna("")

    f_by_film = f_df[f_df["country"] != ""].groupby("subject_id")["country"].apply(lambda s: set("|".join(s).split("|")) - {""})
    n_by_film = n_df[n_df["country"] != ""].groupby("subject_id")["country"].apply(lambda s: set("|".join(s).split("|")) - {""})

    both_films = sorted(set(f_by_film.index) & set(n_by_film.index))
    exact_match, partial_overlap, complete_mismatch = 0, 0, 0
    for fid in both_films:
        fc, nc = f_by_film[fid], n_by_film[fid]
        if fc == nc:
            exact_match += 1
        elif fc & nc:
            partial_overlap += 1
        else:
            complete_mismatch += 1

    # Fig 10: Provenance Quality Gate
    cat_labels = ["Accepted\nLocation Claims", "Quarantined\nReview-Only Locs", "Flagged Song\nRows", "Release-Year\nConflicts", "Unresolved\nSong-Film"]
    cat_vals = [
        accepted_loc,
        review_only_loc,
        int((issues["kind"] == "song_row_needs_review").sum()),
        int((issues["kind"] == "release_year_disagreement").sum()),
        int((issues["kind"] == "unresolved_song_film").sum()),
    ]
    cat_cols = [PALETTE["green"], PALETTE["gold"], PALETTE["orange"], PALETTE["red"], PALETTE["purple"]]
    fig, ax = plt.subplots(figsize=(9, 5.2))
    bars1 = ax.bar(cat_labels, cat_vals, color=cat_cols, edgecolor="white", width=0.58)
    ax.set_ylabel("Record Count")
    ax.set_ylim(0, max(cat_vals) * 1.15)
    ax.set_title("Provenance Quality Gate: Accepted Claims vs. Quarantined / Flagged Data")
    for bar, v in zip(bars1, cat_vals):
        ax.text(bar.get_x() + bar.get_width() / 2, v + 300, f"{v:,}", ha="center", fontsize=9, fontweight="bold")
    plt.tight_layout()
    plt.savefig(FIGURES / "fig10_provenance_quality_gate.png")
    plt.close(fig)

    # Fig 11: Song Candidate Audit (437 rows)
    s_labels = ["Rejected\n(Generic / False)", "Rejected /\nDuplicate", "Needs\nReview", "Verified\n(Source-Supported)"]
    s_vals = [
        int(dec_counts.get("rejected", 0)),
        int(dec_counts.get("rejected_or_duplicate", 0)),
        int(dec_counts.get("needs_review", 0)),
        int(dec_counts.get("source_supported", 0)),
    ]
    s_cols = [PALETTE["red"], PALETTE["orange"], PALETTE["gold"], PALETTE["green"]]
    fig, ax = plt.subplots(figsize=(8.5, 5.2))
    bars2 = ax.bar(s_labels, s_vals, color=s_cols, edgecolor="white", width=0.55)
    ax.set_ylabel("Candidate Count (n = 437)")
    ax.set_ylim(0, max(s_vals) * 1.18)
    ax.set_title("Real vs. False-Positive Song-Location Candidates (437-Row Human Audit)")
    for bar, v in zip(bars2, s_vals):
        pct = 100.0 * v / sum(s_vals)
        ax.text(bar.get_x() + bar.get_width() / 2, v + 6, f"{v}\n({pct:.1f}%)", ha="center", fontsize=9, fontweight="bold")
    plt.tight_layout()
    plt.savefig(FIGURES / "fig11_song_candidate_audit.png")
    plt.close(fig)

    # Fig 12: Real Filming vs Fictional Narrative Country Divergence
    div_labels = ["Exact Country\nMatch", "Partial Country\nOverlap", "Complete Country\nDivergence"]
    div_vals = [exact_match, partial_overlap, complete_mismatch]
    div_cols = [PALETTE["green"], PALETTE["teal"], PALETTE["red"]]
    fig, ax = plt.subplots(figsize=(8.5, 5.2))
    bars3 = ax.bar(div_labels, div_vals, color=div_cols, edgecolor="white", width=0.52)
    ax.set_ylabel(f"Films with Both Labels (n = {len(both_films):,})")
    ax.set_ylim(0, max(div_vals) * 1.18)
    ax.set_title("Real Filming Country vs. Fictional Narrative Setting Divergence")
    for bar, v in zip(bars3, div_vals):
        pct = 100.0 * v / len(both_films) if both_films else 0.0
        ax.text(bar.get_x() + bar.get_width() / 2, v + 14, f"{v}\n({pct:.1f}%)", ha="center", fontsize=9, fontweight="bold")
    plt.tight_layout()
    plt.savefig(FIGURES / "fig12_filming_vs_narrative_divergence.png")
    plt.close(fig)

    clean_rows = [
        {"group": "Graph Quality Gate", "metric": "Accepted Geospatial Claims (filming, narrative, song_filming)", "count": accepted_loc, "share_pct": round(100.0 * accepted_loc / (accepted_loc + review_only_loc), 2)},
        {"group": "Graph Quality Gate", "metric": "Quarantined Review-Only Location Claims", "count": review_only_loc, "share_pct": round(100.0 * review_only_loc / (accepted_loc + review_only_loc), 2)},
        {"group": "Graph Quality Gate", "metric": "Flagged Song Rows Needing Review", "count": cat_vals[2], "share_pct": ""},
        {"group": "Graph Quality Gate", "metric": "Release-Year Disagreements", "count": cat_vals[3], "share_pct": ""},
        {"group": "Graph Quality Gate", "metric": "Unresolved Song-Film Links", "count": cat_vals[4], "share_pct": ""},
        {"group": "437-Row Song Audit", "metric": "Rejected (Generic / Ambiguous / Non-Location)", "count": s_vals[0], "share_pct": round(100.0 * s_vals[0] / sum(s_vals), 2)},
        {"group": "437-Row Song Audit", "metric": "Rejected or Duplicate / Unrelated Token", "count": s_vals[1], "share_pct": round(100.0 * s_vals[1] / sum(s_vals), 2)},
        {"group": "437-Row Song Audit", "metric": "Held for Further Review", "count": s_vals[2], "share_pct": round(100.0 * s_vals[2] / sum(s_vals), 2)},
        {"group": "437-Row Song Audit", "metric": "Verified (Source-Supported)", "count": s_vals[3], "share_pct": round(100.0 * s_vals[3] / sum(s_vals), 2)},
        {"group": "Filming vs Narrative Country", "metric": "Exact Country Match", "count": exact_match, "share_pct": round(100.0 * exact_match / len(both_films), 2)},
        {"group": "Filming vs Narrative Country", "metric": "Partial Country Overlap", "count": partial_overlap, "share_pct": round(100.0 * partial_overlap / len(both_films), 2)},
        {"group": "Filming vs Narrative Country", "metric": "Complete Country Divergence", "count": complete_mismatch, "share_pct": round(100.0 * complete_mismatch / len(both_films), 2)},
    ]
    pd.DataFrame(clean_rows).to_csv(TABLES / "real_vs_fake_breakdown.csv", index=False)

    return {
        "accepted_location_claims": accepted_loc,
        "quarantined_review_only_claims": review_only_loc,
        "song_candidates_reviewed": int(sum(s_vals)),
        "song_candidates_verified": int(dec_counts.get("source_supported", 0)),
        "song_candidate_precision_pct": round(100.0 * dec_counts.get("source_supported", 0) / sum(s_vals), 2),
        "films_with_both_filming_and_narrative_country": len(both_films),
        "country_exact_match": exact_match,
        "country_exact_match_pct": round(100.0 * exact_match / len(both_films), 2),
        "country_partial_overlap": partial_overlap,
        "country_partial_overlap_pct": round(100.0 * partial_overlap / len(both_films), 2),
        "country_complete_divergence": complete_mismatch,
        "country_complete_divergence_pct": round(100.0 * complete_mismatch / len(both_films), 2),
    }


def generate_temporal_and_method_figures(d):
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
        total_claims=("subject_id", "count"),
        india_claims=("is_india", "sum"),
    ).reset_index()
    dec_stats["india_claims"] = dec_stats["india_claims"].astype(int)
    dec_stats["international_claims"] = (dec_stats["total_claims"] - dec_stats["india_claims"]).astype(int)
    dec_stats["india_pct"] = (100.0 * dec_stats["india_claims"] / dec_stats["total_claims"]).round(2)
    dec_stats["international_pct"] = (100.0 * dec_stats["international_claims"] / dec_stats["total_claims"]).round(2)

    total_row = pd.DataFrame([{
        "decade": "Total (1970–2025)",
        "total_claims": int(dec_stats["total_claims"].sum()),
        "india_claims": int(dec_stats["india_claims"].sum()),
        "international_claims": int(dec_stats["international_claims"].sum()),
        "india_pct": round(100.0 * dec_stats["india_claims"].sum() / dec_stats["total_claims"].sum(), 2),
        "international_pct": round(100.0 * dec_stats["international_claims"].sum() / dec_stats["total_claims"].sum(), 2),
    }])
    pd.concat([dec_stats, total_row], ignore_index=True).to_csv(TABLES / "decade_internationalization.csv", index=False)

    # Fig 13: Decade Internationalization
    fig, ax = plt.subplots(figsize=(9, 5.2))
    x = np.arange(len(dec_stats))
    w = 0.55
    ax.bar(x, dec_stats["india_claims"], width=w, color=PALETTE["orange"], label="India Filming Claims")
    ax.bar(x, dec_stats["international_claims"], width=w, bottom=dec_stats["india_claims"], color=PALETTE["blue"], label="International Filming Claims")
    ax.set_xticks(x)
    ax.set_xticklabels(dec_stats["decade"])
    ax.set_ylabel("Country-Resolved Filming Claims")
    ax.set_ylim(0, dec_stats["total_claims"].max() * 1.15)
    ax.set_title("Decade-by-Decade Internationalization of Hindi Cinema Filming")
    ax.legend(frameon=True, facecolor="white")
    for idx, row in dec_stats.iterrows():
        ax.text(idx, row["total_claims"] + 38, f"{row['international_pct']:.1f}% intl", ha="center", fontsize=8.5, fontweight="bold")
    plt.tight_layout()
    plt.savefig(FIGURES / "fig13_decade_internationalization.png")
    plt.close(fig)

    # Fig 14: Location Provenance Methods
    loc_claims = claims[claims["relation"].isin(["filming", "narrative", "song_filming"])]
    method_counts = loc_claims["method"].value_counts().head(8)[::-1]
    fig, ax = plt.subplots(figsize=(9.5, 5.2))
    bars = ax.barh(method_counts.index, method_counts.values, color=PALETTE["teal"], edgecolor="white")
    ax.set_xlabel("Number of Accepted Location Claims")
    ax.set_title("Source & Extraction Method Provenance (Accepted Location Claims)")
    ax.set_xlim(0, method_counts.max() * 1.2)
    for bar, v in zip(bars, method_counts.values):
        ax.text(v + 70, bar.get_y() + bar.get_height() / 2, f"{v:,}", va="center", fontsize=8.5)
    plt.tight_layout()
    plt.savefig(FIGURES / "fig14_location_provenance_methods.png")
    plt.close(fig)

    return {"decades": dec_stats.to_dict(orient="records")}


def write_paper_tables(metrics):
    ov = metrics["overview"]
    tp = metrics["topology"]
    mh = metrics["multihop"]
    gs = metrics["geospatial"]
    rv = metrics["real_vs_fake"]
    dec = metrics["temporal_and_provenance"]["decades"]

    ent_df = pd.read_csv(TABLES / "entity_edge_summary.csv")
    prec_df = pd.read_csv(TABLES / "geospatial_precision_summary.csv")

    md = [
        "# Publication-Ready Tables (`RESULTS/PAPER_TABLES.md`)",
        "",
        "All numbers below are computed directly from `Dataset/integrated/` and `Dataset/song_review/decisions.csv`.",
        "",
        "## Table 1: Knowledge Graph Entity & Relationship Inventory (1970–2025)",
        "",
        "| Category | Concept / Relation | Ontology Term | Count | Share within Category |",
        "|---|---|---|---:|---:|",
    ]
    for _, r in ent_df.iterrows():
        md.append(f"| {r['kind']} | {r['label']} | `{r['ontology_term']}` | {int(r['count']):,} | {r['share_within_kind_pct']:.2f}% |")

    md += [
        "",
        "## Table 2: Structural Graph Topology & Connectivity",
        "",
        "| Metric | Value | Notes |",
        "|---|---:|---|",
        f"| Total Catalogued Entities | {tp['total_catalogued_entities']:,} | Sum of Films, Songs, People, Places, Characters, Genres |",
        f"| Active Connected Nodes | {tp['active_connected_nodes']:,} | Nodes with degree $\\ge 1$ in `claims.csv` |",
        f"| Isolated Entities | {tp['isolated_unlinked_entities']:,} | Primarily unlinked UNESCO heritage components |",
        f"| Unique Undirected Edges | {tp['unique_undirected_edges']:,} | Collapsed from {ov['total_sourced_claims']:,} sourced claims |",
        f"| Graph Density | {tp['graph_density']:.7f} | Sparse multi-relational network |",
        f"| Connected Components | {tp['connected_components']:,} | Largest component covers {tp['largest_connected_component_pct']:.2f}% ({tp['largest_connected_component_nodes']:,} nodes) |",
        f"| Degree (Mean $\\pm$ SD) | {tp['mean_degree']:.3f} $\\pm$ {tp['std_degree']:.3f} | Heavy-tailed distribution ($\\gamma \\approx {tp['power_law_exponent_gamma']}$) |",
        f"| Degree Quantiles (P25 / Median / P75 / P95 / Max) | {int(tp['degree_p25'])} / {int(tp['degree_median'])} / {int(tp['degree_p75'])} / {int(tp['degree_p95'])} / {tp['max_degree']:,} | Hub-dominated structure |",
        "",
        "## Table 3: Geospatial Coverage & Coordinate Precision",
        "",
        "| Precision Tier | Description | Places ($n$) | Share (%) |",
        "|---|---|---:|---:|",
    ]
    for _, r in prec_df.iterrows():
        md.append(f"| `{r['location_precision']}` | {r['description']} | {int(r['places_count']):,} | {r['share_pct']:.2f}% |")
    md += [
        f"| **Geocoded Coverage** | **Places with valid WGS 84 coordinates** | **{gs['geocoded_places']:,} / {gs['total_places']:,}** | **{gs['geocoded_places_pct']:.2f}%** |",
        f"| **Filming Claim Geocoding** | **Filming claims linked to geocoded places** | **{gs['filming_claims_total']:,} claims** | **{gs['filming_claims_geocoded_pct']:.2f}%** |",
        f"| **Narrative Claim Geocoding** | **Narrative claims linked to geocoded places** | **{gs['narrative_claims_total']:,} claims** | **{gs['narrative_claims_geocoded_pct']:.2f}%** |",
        "",
        "## Table 4: Provenance Quality Control & Real vs. Fictional Divergence",
        "",
        "| Evaluation Dimension | Outcome / Category | Count ($n$) | Share (%) |",
        "|---|---|---:|---:|",
        f"| Geospatial Claims Gate | Accepted Location Claims | {rv['accepted_location_claims']:,} | {100.0 * rv['accepted_location_claims'] / (rv['accepted_location_claims'] + rv['quarantined_review_only_claims']):.2f}% |",
        f"| Geospatial Claims Gate | Quarantined Review-Only Claims | {rv['quarantined_review_only_claims']:,} | {100.0 * rv['quarantined_review_only_claims'] / (rv['accepted_location_claims'] + rv['quarantined_review_only_claims']):.2f}% |",
        f"| 437-Row Song Scraper Audit | Verified Source-Supported | {rv['song_candidates_verified']} | {rv['song_candidate_precision_pct']:.2f}% |",
        f"| 437-Row Song Scraper Audit | Rejected / Duplicate / Needs Review | {rv['song_candidates_reviewed'] - rv['song_candidates_verified']} | {100.0 - rv['song_candidate_precision_pct']:.2f}% |",
        f"| Real Filming vs. Story Country ($n={rv['films_with_both_filming_and_narrative_country']:,}$) | Exact Country Match | {rv['country_exact_match']} | {rv['country_exact_match_pct']:.2f}% |",
        f"| Real Filming vs. Story Country ($n={rv['films_with_both_filming_and_narrative_country']:,}$) | Partial Country Overlap | {rv['country_partial_overlap']} | {rv['country_partial_overlap_pct']:.2f}% |",
        f"| Real Filming vs. Story Country ($n={rv['films_with_both_filming_and_narrative_country']:,}$) | Complete Country Divergence | {rv['country_complete_divergence']} | {rv['country_complete_divergence_pct']:.2f}% |",
        "",
        "## Table 5: Decade-by-Decade Internationalization of Filming Locations",
        "",
        "| Decade | Resolved Claims ($n$) | India ($n$) | India (%) | International ($n$) | International (%) |",
        "|---|---:|---:|---:|---:|---:|",
    ]
    for r in dec:
        md.append(f"| {r['decade']} | {r['total_claims']:,} | {r['india_claims']:,} | {r['india_pct']:.2f}% | {r['international_claims']:,} | {r['international_pct']:.2f}% |")

    (RESULTS / "PAPER_TABLES.md").write_text("\n".join(md) + "\n", encoding="utf-8")

    tex = [
        "% Auto-generated publication tables (requires \\usepackage{booktabs})",
        "\\begin{table}[htbp]",
        "\\centering",
        "\\caption{Knowledge Graph Structural Topology and Geospatial Coverage (1970--2025).}",
        "\\label{tab:kg_topology}",
        "\\begin{tabular}{lr}",
        "\\toprule",
        "Metric & Value \\\\",
        "\\midrule",
        f"Total Catalogued Entities & {tp['total_catalogued_entities']:,} \\\\",
        f"Active Connected Nodes ($\\deg \\ge 1$) & {tp['active_connected_nodes']:,} \\\\",
        f"Unique Undirected Edges & {tp['unique_undirected_edges']:,} \\\\",
        f"Total Sourced Claims & {ov['total_sourced_claims']:,} \\\\",
        f"Largest Connected Component & {tp['largest_connected_component_nodes']:,} ({tp['largest_connected_component_pct']:.2f}\\%) \\\\",
        f"Mean / Median / Max Degree & {tp['mean_degree']:.2f} / {int(tp['degree_median'])} / {tp['max_degree']:,} \\\\",
        f"Geocoded Places & {gs['geocoded_places']:,} / {gs['total_places']:,} ({gs['geocoded_places_pct']:.2f}\\%) \\\\",
        f"Filming Places $\\le 5$\\,km of UNESCO Heritage & {gs['filming_places_within_5km_heritage']} \\\\",
        "\\bottomrule",
        "\\end{tabular}",
        "\\end{table}",
        "",
        "\\begin{table}[htbp]",
        "\\centering",
        "\\caption{Internationalization of Hindi Cinema Filming Locations by Decade.}",
        "\\label{tab:decade_intl}",
        "\\begin{tabular}{lrrrrr}",
        "\\toprule",
        "Decade & Claims ($n$) & India ($n$) & India (\\%) & Intl. ($n$) & Intl. (\\%) \\\\",
        "\\midrule",
    ]
    for r in dec:
        tex.append(f"{r['decade']} & {r['total_claims']:,} & {r['india_claims']:,} & {r['india_pct']:.2f}\\% & {r['international_claims']:,} & {r['international_pct']:.2f}\\% \\\\")
    tex += ["\\bottomrule", "\\end{tabular}", "\\end{table}"]
    (RESULTS / "paper_tables.tex").write_text("\n".join(tex) + "\n", encoding="utf-8")


def main():
    print("Loading integrated graph data...", flush=True)
    d = load_data()
    metrics = {
        "overview": generate_overview_figures(d),
        "topology": generate_topology_figures(d),
        "multihop": generate_multihop_figures(d),
        "geospatial": generate_geospatial_figures(d),
        "real_vs_fake": generate_provenance_figures(d),
        "temporal_and_provenance": generate_temporal_and_method_figures(d),
    }
    (RESULTS / "paper_metrics.json").write_text(json.dumps(metrics, indent=2), encoding="utf-8")
    write_paper_tables(metrics)
    print(f"Saved 14 distinct single-topic figures, CSV tables, PAPER_TABLES.md, paper_tables.tex, and paper_metrics.json to {RESULTS}")


if __name__ == "__main__":
    main()
