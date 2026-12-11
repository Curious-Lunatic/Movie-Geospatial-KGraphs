#!/usr/bin/env python3
"""Prepare India administrative boundaries and global country boundaries for web/QGIS.
Requires Shapely and pyogrio. India downloads are optional; --cache can reuse them.
"""
import argparse
import csv
import hashlib
import json
import re
import unicodedata
import urllib.request
import zipfile
from pathlib import Path
from shapely import make_valid, set_precision
from shapely.geometry import shape, mapping, Point
from shapely.strtree import STRtree

ROOT = Path(__file__).resolve().parents[1]
REVISION = '9469f09'
OUT = ROOT / 'Queries/webmap/data'
COUNTRY_ARCHIVE = OUT / 'world_countries_shapefile.zip'

COUNTRY_ALIASES = {
    'United States of America': ['United States', 'USA', 'US'],
    'United Kingdom': ['UK', 'Britain', 'Great Britain'],
    'Russia': ['Russian Federation'],
    'Dem. Rep. Korea': ['North Korea'],
    'Korea': ['South Korea'],
    'Dem. Rep. Congo': ['Democratic Republic of the Congo', 'DR Congo'],
    'Republic of the Congo': ['Congo-Brazzaville'],
    'Czechia': ['Czech Republic'],
    'eSwatini': ['Eswatini', 'Swaziland'],
    'Macedonia': ['North Macedonia'],
    'Ivory Coast': ["Cote d'Ivoire", 'Côte d’Ivoire'],
    'The Bahamas': ['Bahamas'],
    'The Gambia': ['Gambia'],
    'Bosnia and Herz.': ['Bosnia and Herzegovina'],
    'S. Sudan': ['South Sudan'],
}

# Search fallbacks are place names for which this project does not bundle an
# administrative polygon. They intentionally resolve to the containing
# country boundary rather than acting as country-name synonyms.
COUNTRY_SCOPE_FALLBACKS = {
    'United Arab Emirates': ['Abu Dhabi'],
}


def prepare_countries(cache):
    """Prepare the bundled Natural Earth Admin-0 layer for browser and QGIS use."""
    if not COUNTRY_ARCHIVE.is_file():
        raise FileNotFoundError(f'Country shapefile archive is missing: {COUNTRY_ARCHIVE}')
    try:
        import pyogrio
    except ImportError as error:
        raise RuntimeError('Regenerating country polygons requires pyogrio; install it alongside Shapely.') from error

    source_dir = cache / 'naturalearth-admin0'
    source_dir.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(COUNTRY_ARCHIVE) as archive:
        for name in archive.namelist():
            if Path(name).name != name:
                raise ValueError('Unexpected path in the Natural Earth shapefile archive.')
        archive.extractall(source_dir)
    shp = next(source_dir.glob('*.shp'), None)
    if shp is None:
        raise ValueError('The country shapefile archive does not contain a .shp file.')

    source = pyogrio.read_dataframe(shp)
    features, ids = [], set()
    for _, row in source.iterrows():
        source_name = str(row['name']).strip()
        iso = str(row.get('iso_a3') or '').strip().upper()
        geom = set_precision(make_valid(row.geometry).simplify(.01, preserve_topology=True), .00001)
        if geom.geom_type not in ('Polygon', 'MultiPolygon'):
            raise ValueError('Unexpected country geometry: ' + geom.geom_type)
        slug = re.sub(r'[^a-z0-9]+', '-', source_name.lower()).strip('-') or 'area'
        feature_id = 'NE-' + (iso if iso and iso != '-99' else slug)
        if feature_id in ids:
            feature_id += '-' + slug
        ids.add(feature_id)
        name = ''.join(c for c in unicodedata.normalize('NFKD', source_name)
                       if not unicodedata.combining(c))
        props = {
            'id': feature_id,
            'name': name,
            'source_name': source_name,
            'level': 'COUNTRY',
            'iso_a3': iso if iso != '-99' else '',
            'continent': str(row.get('continent') or ''),
            'aliases': COUNTRY_ALIASES.get(source_name, []),
        }
        if COUNTRY_SCOPE_FALLBACKS.get(source_name):
            props['country_scope_fallbacks'] = COUNTRY_SCOPE_FALLBACKS[source_name]
        features.append(dict(type='Feature', geometry=mapping(geom), properties=props))

    collection = dict(type='FeatureCollection', features=features)
    output = OUT / 'world_countries.geojson'
    output.write_text(json.dumps(collection, ensure_ascii=False, separators=(',', ':')) + '\n', encoding='utf-8')

    metadata_path = OUT / 'boundary_sources.json'
    metadata = json.loads(metadata_path.read_text(encoding='utf-8')) if metadata_path.exists() else {}
    metadata['COUNTRY'] = {
        'boundarySource': 'Natural Earth Admin-0 country and territory boundaries',
        'boundarySourceURL': 'https://www.naturalearthdata.com/downloads/110m-cultural-vectors/110m-admin-0-countries/',
        'boundaryLicense': 'Public domain',
        'scale': '1:110m (generalized world map boundaries)',
        'sourceFiles': 'world_countries_shapefile.zip',
        'sourceArchiveSHA256': hashlib.sha256(COUNTRY_ARCHIVE.read_bytes()).hexdigest(),
        'outputFile': 'world_countries.geojson',
        'processing': 'Shapely make_valid; topology-preserving simplification 0.01 degrees; coordinate precision grid 0.00001 degrees.',
        'featureCount': len(features),
        'notice': 'The source contains generalized country and territory map units. Boundaries are for research and visualization, not legal boundary determination; small islands and disputed areas reflect the source map.',
        'countryScopeFallbacks': {
            'Abu Dhabi': 'United Arab Emirates country polygon; an Abu Dhabi emirate polygon is not bundled.',
        },
    }
    metadata_path.write_text(json.dumps(metadata, indent=2) + '\n', encoding='utf-8')
    return dict(countries=len(features), bytes=output.stat().st_size,
                source_sha256=metadata['COUNTRY']['sourceArchiveSHA256'])


def join_places(features):
    geometries = [shape(f['geometry']) for f in features]
    index = STRtree(geometries)
    membership = {}
    with (ROOT / 'Dataset/integrated/places.csv').open() as stream:
        for row in csv.DictReader(stream):
            try:
                point = Point(float(row['longitude']), float(row['latitude']))
            except (ValueError, TypeError):
                continue
            ids = [features[int(i)]['properties']['id'] for i in index.query(point) if geometries[int(i)].covers(point)]
            if ids:
                membership[row['place_id']] = ids
    return membership


def prepare(cache, download=False):
    cache.mkdir(parents=True, exist_ok=True)
    metadata = {}
    for level in ('ADM1', 'ADM2'):
        path = cache / (level + '.geojson')
        meta = cache / (level + '-meta.json')
        if download or not path.exists():
            url = f'https://media.githubusercontent.com/media/wmgeolab/geoBoundaries/{REVISION}/releaseData/gbOpen/IND/{level}/geoBoundaries-IND-{level}_simplified.geojson'
            urllib.request.urlretrieve(url, path)
        if not meta.exists():
            snapshot = OUT / 'boundary_sources.json'
            if snapshot.exists():
                meta.write_text(json.dumps(json.loads(snapshot.read_text())[level]))
            else:
                urllib.request.urlretrieve(f'https://www.geoboundaries.org/api/current/gbOpen/IND/{level}/', meta)
        metadata[level] = json.loads(meta.read_text())
        if REVISION not in metadata[level]['gjDownloadURL']:
            raise ValueError('Metadata revision does not match pinned geometry; update both together.')
        metadata[level]['download_revision'] = REVISION
        metadata[level]['sha256'] = hashlib.sha256(path.read_bytes()).hexdigest()
    layers = {}
    for level in ('ADM1', 'ADM2'):
        layers[level] = []
        source = json.loads((cache / (level + '.geojson')).read_text())
        for feature in source['features']:
            g = set_precision(make_valid(shape(feature['geometry'])).simplify(.001, preserve_topology=True), .00001)
            if g.geom_type not in ('Polygon', 'MultiPolygon'):
                raise ValueError('Unexpected geometry: ' + g.geom_type)
            p = feature['properties']
            name = ''.join(c for c in unicodedata.normalize('NFKD', p['shapeName']) if not unicodedata.combining(c))
            props = dict(id=p['shapeID'], name=name, level=level, source_name=p['shapeName'], year=metadata[level]['boundaryYearRepresented'])
            layers[level].append(dict(type='Feature', geometry=mapping(g), properties=props))
    states = [shape(f['geometry']) for f in layers['ADM1']]
    tree = STRtree(states)
    for district in layers['ADM2']:
        g = shape(district['geometry'])
        overlaps = [(states[int(i)].intersection(g).area, int(i)) for i in tree.query(g)]
        if not overlaps or max(overlaps)[0] == 0:
            raise ValueError('District has no state overlap: ' + district['properties']['name'])
        parent = max(overlaps)[1]
        district['properties']['state_id'] = layers['ADM1'][parent]['properties']['id']
    features = layers['ADM1'] + layers['ADM2']
    membership = join_places(features)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'india_regions.geojson').write_text(json.dumps(dict(type='FeatureCollection', features=features), separators=(',', ':')))
    (OUT / 'region_membership.json').write_text(json.dumps(membership, separators=(',', ':')))
    metadata['processing'] = 'Shapely make_valid; topology-preserving simplification 0.001 degrees; coordinate precision grid 0.00001 degrees; districts assigned by largest polygon overlap; point-in-polygon covers join on published output geometry.'
    metadata['counts'] = {k: len(v) for k, v in layers.items()}
    metadata['notice'] = 'Source metadata reports state year 2011 and district year 2021. Boundaries may not reflect current administrative divisions. These are research layers, not an authoritative boundary statement.'
    (OUT / 'boundary_sources.json').write_text(json.dumps(metadata, indent=2) + '\n')
    country_counts = prepare_countries(cache)
    print(json.dumps(dict(counts=metadata['counts'], joined_places=len(membership),
                          bytes=(OUT / 'india_regions.geojson').stat().st_size, **country_counts)))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--cache', type=Path, default=ROOT / 'outputs/boundary-sources')
    parser.add_argument('--download', action='store_true')
    parser.add_argument('--membership-only', action='store_true',
                        help='Refresh place joins against the already published boundaries')
    parser.add_argument('--countries-only', action='store_true',
                        help='Regenerate the bundled world country/territory polygons only')
    args = parser.parse_args()
    if args.countries_only:
        print(json.dumps(prepare_countries(args.cache)))
    elif args.membership_only:
        features = json.loads((OUT / 'india_regions.geojson').read_text())['features']
        membership = join_places(features)
        (OUT / 'region_membership.json').write_text(json.dumps(membership, separators=(',', ':')))
        print(json.dumps(dict(joined_places=len(membership))))
    else:
        prepare(args.cache, args.download)
