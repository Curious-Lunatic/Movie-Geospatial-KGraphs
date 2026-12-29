"""Python 3.12. Pass the project root after rebuilding df6a487 with build_integrated_graph.py."""
from pathlib import Path
import collections,csv,json,random,sys,re,unicodedata,statistics
from urllib.parse import unquote,urlsplit
root=Path(sys.argv[1])
d=root/'Dataset'
g=d/'integrated'
out=Path(sys.argv[2])
out.mkdir(exist_ok=True,parents=True)
def read(p):
    with p.open(encoding='utf-8-sig',newline='') as f:
        for r in csv.DictReader(f):
            yield {k:(v or '').strip() for k,v in r.items()}
def save(name,rows):
    with (out/name).open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
def norm(s):
    return ' '.join(re.findall(r'\w+',unicodedata.normalize('NFKC',s).casefold()))
films={x['film_id']:x for x in read(g/'films.csv')}
groups=collections.defaultdict(list)
refs={}
for x in read(g/'film_crosswalk.csv'):
    if x['scope']=='included':
        groups[x['film_id']].append(x)
        refs[x['source_file'],x['source_row']]=x['film_id']
sources={s:list(read(d/s)) for s in {k[0] for k in refs}}
sources['enriched/location_assertions.csv']=list(read(d/'enriched/location_assertions.csv'))
cache=json.loads((d/'wikidata_cache.json').read_text(encoding='utf-8-sig'))
heritage=json.loads((root/'Queries/heritage_expansion/reviewed_claims.json').read_text(encoding='utf8'))
aliases={norm(x['alias']):x['heritage_id'] for x in read(root/'Queries/heritage_enrichment/site_aliases.csv')}
places={x['place_id']:x for x in read(g/'places.csv')}
directors=collections.defaultdict(set)
nodes=set()
for fname in ['films','songs','people','characters','genres','places']:
    nodes.update(next(iter(r.values())) for r in read(g/(fname+'.csv')))
nodes.update(places)
print('nodes',len(nodes))
for x in read(d/'tmdb_directors.csv'):
    directors[x['tmdb_id']].add(x['name'])
def source(x):
    return sources[x['source_file']][int(x['source_row'])-2]
ids=['tmdb_id','imdb_id','wikidata_id','filmapia_film_id','wikipedia_url']
enriched={source(x)['film_id']:fid for fid,a in groups.items() for x in a if x['source_file']=='enriched/films_enriched.csv'}
def fields(r):
    vals={(k,r[k]) for k in ids[:-1] if r.get(k)}
    url=r.get('wikipedia_url','')
    if 'en.wikipedia.org/wiki/' in url:
        vals.add(('page',unquote(urlsplit(url).path.split('/wiki/')[-1]).replace('_',' ')))
    return vals
def cluster(fid):
    f=films[fid]
    a=groups[fid]
    rr=[source(x) for x in a]
    links=[fields(r) for r in rr]
    found={0}
    for _ in a:
        common=set.union(*(links[i] for i in found))
        found.update(i for i,b in enumerate(links) if b & common)
    years={x['source_year'] for x in a if x['source_year']}
    titles={norm(r['title']) for r in rr}
    dirs=set()
    for r in rr:
        if r.get('director'):
            dirs.add(r['director'])
        if r.get('tmdb_id'):
            dirs.update(directors[r['tmdb_id']])
    consistent=all(r['title']==x['source_title'] and (r.get('release_year') or r.get('release_date',''))[:4]==x['source_year'] for x,r in zip(a,rr))
    byfile=collections.defaultdict(set)
    for x,r in zip(a,rr):
        if r.get('director'):
            byfile[x['source_file']].update(norm(t) for t in re.split('[;|]',r['director']) if norm(t))
    credits=list(byfile.values())
    if directors[f['tmdb_id']]:
        credits.append({norm(t) for t in directors[f['tmdb_id']] if norm(t)})
    comparable=len(credits)>1
    agreement=comparable and bool(set.intersection(*credits))
    return dict(id=fid,title=f['title'],year=f['release_year'],rows=len(a),sources=len(set(x['source_file'] for x in a)),same_title_year=int(len(years)==1 and len(titles)==1 and all(x['source_year'] for x in a)),year_disagreement=int(len(years)>1),shared_id_path=int(len(found)==len(a)),source_trace=int(consistent),director_comparable=int(comparable),director_overlap=int(agreement),director_names=' / '.join(sorted(dirs)),credits_by_file=json.dumps(dict(zip(list(byfile)+['tmdb_directors.csv'],[sorted(c) for c in credits])),ensure_ascii=False),evidence=' || '.join(x['source_file']+' #'+x['source_row']+' '+x['source_title']+' '+x['source_year']+' '+' '.join(v for k,v in sorted(b)) for x,b in zip(a,links)))
def location(x):
    s,n,rel,pid,fid=x['source_file'],x['source_row'],x['relation'],x['object_id'],x['subject_id']
    p=places[pid]
    f=films[fid]
    if s=='wikidata_cache.json':
        film=f['wikidata_id']==n
        labels=list(cache[n][rel])
        link=True
    elif s.startswith('../'):
        r=heritage[int(n)-1]
        film=fid==r['film_id'] and f['title']==r['title']
        labels=[r['place_id']]
        link=rel=='filming' and r['source_url']==x['source_url']
    elif s.startswith('enriched/'):
        r=source(x)
        film=enriched.get(r['film_id'])==fid
        labels=[r['place_name']]
        link=r['relation']==rel and r['status']=='source_supported'
    else:
        r=source(x)
        film=refs[s,n]==fid
        if s.startswith('filmapia'):
            labels=[v.strip().split(' -- ')[0] for v in r['place_name'].split('|')]
            link=rel=='filming' and x['evidence'].split('; Reviewed same-site')[0] in [v.strip() for v in r['place_name'].split('|')]
        else:
            labels=r[rel+'_location'].split('|')
            link=bool(r[rel+'_location'])
    exact=any(norm(v) and norm(v)==norm(p['place_name']) for v in labels)
    match=exact or any(aliases.get(norm(v))==pid for v in labels) or (s.startswith('../') and pid in labels)
    statement=''
    if x['method'] in ('wikipedia_category','wikipedia_location_category'):
        prefix='Category:Films '+('shot' if rel=='filming' else 'set')+' in '
        statement=int(x['evidence'].startswith(prefix) and norm(x['evidence'].split('; entry:')[0][len(prefix):])==norm(labels[0]))
    if x['method']=='wikidata_geographic_query':
        prop='P915' if rel=='filming' else 'P840'
        statement=int(x['evidence'].split(';')[0].split()==[r['film_id'],prop,r['place_id']])
    if s.startswith('enriched/'):
        place_check=(r['place_id']==pid) if r['place_id'] else exact
        route='place ID' if r['place_id'] else 'label'
    elif s.startswith('../'):
        place_check=pid==r['place_id']
        route='heritage ID'
    elif s.startswith('filmapia'):
        label=x['evidence'].split(' -- ')[0]
        place_check=bool(norm(label)) and (norm(label)==norm(p['place_name']) or aliases.get(norm(label))==pid or ('Reviewed same-site identity:' in x['evidence'] and x['evidence'].endswith('-> '+pid)))
        route='directory label or documented mapping'
    else:
        place_check=exact
        route='label'
    return dict(id=x['claim_id'],title=f['title'],year=f['release_year'],film_id=fid,relation=rel,place=p['place_name'],place_id=pid,source_trace=int(film and link and match),film_relation=int(film and link),label_agrees=int(exact),place_rule=route,source_reconciled=int(film and link and place_check),evidence_pattern=statement,has_url=int(x['source_url'].startswith(('http://','https://'))),source=s,record=n,source_labels=' | '.join(labels),evidence=x['evidence'],url=x['source_url'],method=x['method'])
allfilms=[cluster(i) for i in sorted(films)]
F=[r for r in allfilms if r['rows']>1]
L=[]
edges=set()
bad=[]
count=0
for x in read(g/'claims.csv'):
    count+=1
    edge=(x['subject_id'],x['relation'],x['object_id'])
    edges.add(edge)
    if edge[0] not in nodes or edge[2] not in nodes:
        bad.append(x['claim_id'])
    if x['relation'] in ('filming','narrative'):
        L.append(location(x))
L.sort(key=lambda x:x['id'])
print('graph',count,len(edges),len(bad),'film rows',len(refs),sum(x['source_trace'] for x in allfilms))
print('director',sum(x['director_comparable'] for x in F),sum(x['director_overlap'] for x in F))
print('evidence',collections.Counter((x['method'],x['evidence_pattern']) for x in L if x['evidence_pattern']!=''))
print('film + relation',sum(x['film_relation'] for x in L))
print('places',len(set((x['film_id'],x['relation'],x['place_id']) for x in L)))
print('location reconciliation',collections.Counter((x['place_rule'],x['source_reconciled']) for x in L))
print('director by ID linkage',collections.Counter((x['shared_id_path'],x['director_comparable'],x['director_overlap']) for x in F))
save('Place_variants.csv',[x for x in L if not x['source_trace']])
save('Film_flags.csv',[x for x in F if not x['shared_id_path'] or x['year_disagreement'] or (x['director_comparable'] and not x['director_overlap'])])
save('Graph.csv',[dict(nodes=len(nodes),assertions=count,distinct_edges=len(edges),missing_endpoints=len(bad),film_rows=len(refs),film_clusters=len(allfilms),distinct_location_triples=len(set((x['film_id'],x['relation'],x['place_id']) for x in L)))])
assert len(F)==9167 and len(L)==15406
print(collections.Counter(x['source'] for x in L if not x['source_trace']))
print([(x['title'],x['place'],x['source_labels'][:60]) for x in L if not x['source_trace']][:12])
print([(x['title'],x['evidence'][:80]) for x in F if not x['source_trace']][:3])
runs=[]
metrics=[]
for kind,rows,keys in [('Films',F,['source_trace','same_title_year','year_disagreement','shared_id_path','director_comparable','director_overlap']),('Locations',L,['source_trace','label_agrees','has_url','source_reconciled'])]:
    draws=[random.Random(seed).sample(rows,200) for seed in range(20261228,20261248)]
    unique=set()
    for i,draw in enumerate(draws):
        unique.update(x['id'] for x in draw)
        runs.append(dict(group=kind,run=i+1,seed=20261228+i,n=len(draw),**{k:sum(x.get(k,0) for x in draw) if k in keys else '' for k in ['source_trace','same_title_year','year_disagreement','shared_id_path','director_comparable','director_overlap','label_agrees','has_url','source_reconciled']}))
    print(kind,len(unique))
    for k in keys:
        counts=[sum(x[k] for x in a) for a in draws]
        print(k,sum(x[k] for x in rows),statistics.mean(counts)/2,min(counts)/2,max(counts)/2,statistics.stdev(counts)/2)
        metrics.append(dict(group=kind,metric=k,population=len(rows),total=sum(x[k] for x in rows),unique_sampled=len(unique),mean_pct=statistics.mean(counts)/2,min_pct=min(counts)/2,max_pct=max(counts)/2,sd_pp=round(statistics.stdev(counts)/2,4)))
    membership=collections.defaultdict(list)
    for i,a in enumerate(draws):
        for j,x in enumerate(a):
            membership[x['id']].append(f'{i+1}/{j+1}')
    save(kind+'.csv',[dict(run_draw=' '.join(membership[x['id']]),**x) for x in (allfilms if kind=='Films' else rows)])
    old=Path('output')/('Film_merges_200.csv' if kind=='Films' else 'Location_assertions_200.csv')
    if old.exists():
        assert [x['id'] for x in draws[0]]==[x['film_id' if kind=='Films' else 'claim_id'] for x in read(old)]
save('Runs.csv',runs)
save('Summary.csv',metrics)
song=list(read(d/'song_review/decisions.csv'))
save('Song_counts.csv',[dict(outcome=k,rows=v) for k,v in collections.Counter(x['status'] for x in song).items()])
save('Location_breakdown.csv',[dict(relation=rel,total=len(items),labels=sum(x['label_agrees'] for x in items),urls=sum(x['has_url'] for x in items),reconciled=sum(x['source_reconciled'] for x in items),evidence_parsed=sum(x['evidence_pattern']!='' for x in items),evidence_matched=sum(x['evidence_pattern']==1 for x in items)) for rel in ['filming','narrative'] for items in [[x for x in L if x['relation']==rel]]])
save('Director_check.csv',[dict(connected_by_id=k,eligible=len(a),compared=sum(x['director_comparable'] for x in a),agree=sum(x['director_overlap'] for x in a)) for k in (0,1) for a in [[x for x in F if x['shared_id_path']==k]]])
assert (len(nodes),count,len(edges),len(bad),len(refs),len(allfilms))==(125223,244989,236672,0,31439,9510)
print(len(set(r['candidate_csv_row'] for r in song)),collections.Counter(x['status'] for x in song))
print(collections.Counter(x['relation'] for x in L))
print(collections.Counter(x['source'] for x in L if not x['has_url']))
