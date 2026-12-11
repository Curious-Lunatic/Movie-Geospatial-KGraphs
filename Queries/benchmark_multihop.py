"""Reproducible multi-hop graph-vs-relational query timing on the current snapshot.

Measures query execution only after data loading/index setup. It reports no claim of
accuracy; result-set equality is checked for the sampled query patterns.
"""
import csv,json,statistics,time,contextlib
from pathlib import Path
from atlas_catalog import Catalog
ROOT=Path(__file__).resolve().parents[1];D=ROOT/'Dataset/integrated';OUT=ROOT/'outputs/research-paper/multihop-benchmark.json'

def read(name):
 with (D/name).open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
def timed_pair(gfn,rfn,n=101):
 gfn();rfn() # warm both paths
 gv=[];rv=[];gres=rres=None
 for i in range(n):
  seq=((gfn,gv),(rfn,rv)) if i%2==0 else ((rfn,rv),(gfn,gv))
  for fn,vals in seq:
   t=time.perf_counter_ns();res=fn();ms=(time.perf_counter_ns()-t)/1e6;vals.append(ms)
   if fn is gfn:gres=res
   else:rres=res
 def stats(vals):
  vals=sorted(vals);return {'median_ms':round(statistics.median(vals),3),'p95_ms':round(vals[int(.95*(len(vals)-1))],3),'min_ms':round(vals[0],3),'runs':n}
 return gres,rres,stats(gv),stats(rv)
# Build normalized, unique relation tables in memory for relational join baseline.
claims=read('claims.csv');places=read('places.csv');genres=read('genres.csv');songs=read('songs.csv');films=read('films.csv');people=read('people.csv')
rels={}
for rel in ('genre','in_film','performed_by','composed_by','filming'):
 rels[rel]=sorted({(r['subject_id'],r['object_id']) for r in claims if r['relation']==rel})
parent=sorted({(p['place_id'],p['heritage_parent_id']) for p in places if p.get('heritage_parent_id')})
romance={r['genre_id'] for r in genres if r['name'].casefold()=='romance'}
if not romance:raise SystemExit('Romance genre not present')
# Resolve an actual point place for the third query without hard-coding a movie or heritage example.
place_id=next((p['place_id'] for p in places if p['place_name'].casefold()=='ooty'),None)
if not place_id:raise SystemExit('Ooty place identity not present')
# Graph style: query the current indexed catalogue edge/node tables by hop relation.
cat=Catalog()
with contextlib.closing(cat.connect()) as con:
 db=con.execute('pragma database_list').fetchone()['file']
# use current db read-only connection and indexed relation walks
def graph_q1():
 with contextlib.closing(cat.connect()) as c:
  return c.execute("""SELECT DISTINCT g.subject,fs.subject,cr.object FROM edges g JOIN edges fs ON fs.object=g.subject AND fs.relation='in_film' JOIN edges cr ON cr.subject=fs.subject AND cr.relation='performed_by' WHERE g.relation='genre' AND g.object IN (%s)"""%','.join('?'*len(romance)),tuple(romance)).fetchall()
def graph_q2():
 with contextlib.closing(cat.connect()) as c:
  return c.execute("""SELECT DISTINCT fg.subject,fp.object,ph.object FROM edges fg JOIN edges fp ON fp.subject=fg.subject AND fp.relation='filming' JOIN edges ph ON ph.subject=fp.object AND ph.relation='part_of_heritage' WHERE fg.relation='genre' AND fg.object IN (%s)"""%','.join('?'*len(romance)),tuple(romance)).fetchall()
def graph_q3():
 with contextlib.closing(cat.connect()) as c:
  return c.execute("""SELECT DISTINCT f.subject,s.subject,c.object FROM edges f JOIN edges s ON s.object=f.subject AND s.relation='in_film' JOIN edges c ON c.subject=s.subject AND c.relation='composed_by' WHERE f.relation='filming' AND f.object=?""",(place_id,)).fetchall()
# Relational baseline: equivalent joins over normalized edge relations loaded once.
def relational_q1():
 gs=[(f,g) for f,g in rels['genre'] if g in romance]; films_genre={f for f,_ in gs}
 songs_by_film={f:set() for f in films_genre}
 for song,f in rels['in_film']:
  if f in songs_by_film:songs_by_film[f].add(song)
 out=set()
 credit_by_song={}
 for song,p in rels['performed_by']:credit_by_song.setdefault(song,set()).add(p)
 for f in films_genre:
  for s in songs_by_film[f]:
   for p in credit_by_song.get(s,()):out.add((f,s,p))
 return out
def relational_q2():
 films_genre={f for f,g in rels['genre'] if g in romance};place_by_film={}
 for f,p in rels['filming']:
  if f in films_genre:place_by_film.setdefault(f,set()).add(p)
 heritage_by_place={}
 for p,h in parent:heritage_by_place.setdefault(p,set()).add(h)
 return {(f,p,h) for f,ps in place_by_film.items() for p in ps for h in heritage_by_place.get(p,())}
def relational_q3():
 films_at={f for f,p in rels['filming'] if p==place_id};songs_by_film={}
 for s,f in rels['in_film']:
  if f in films_at:songs_by_film.setdefault(f,set()).add(s)
 comp_by_song={}
 for s,p in rels['composed_by']:comp_by_song.setdefault(s,set()).add(p)
 return {(f,s,p) for f,ss in songs_by_film.items() for s in ss for p in comp_by_song.get(s,())}
queries=[('Romance film → soundtrack song → performer',graph_q1,relational_q1),('Romance film → filming place → heritage property',graph_q2,relational_q2),('Ooty → filmed-at film → soundtrack song → composer',graph_q3,relational_q3)]
results=[]
for label,gfn,rfn in queries:
 g,r,gt,rt=timed_pair(gfn,rfn);gset={tuple(x) for x in g};rset=set(r);results.append({'query':label,'graph_result_rows':len(gset),'relational_result_rows':len(rset),'same_results':gset==rset,'graph_indexed_sql':gt,'relational_join_baseline':rt,'speedup_graph_vs_relational':round(rt['median_ms']/gt['median_ms'],2) if gt['median_ms'] else None})
# Query-document counts for context. No semantic gold answers were supplied.
report={'snapshot_summary':{k:json.load(open(D/'summary.json'))[k] for k in ('films','songs','distinct_relationships','claims')},'graph_database':str(db),'method':'101 warmed executions/query, alternating graph and baseline order; query execution only, after loading/normalizing the relation lists; indexed SQLite edge traversal compared with equivalent in-memory relational joins; result IDs compared exactly. One process/machine/snapshot; descriptive only.','results':results}
OUT.parent.mkdir(parents=True,exist_ok=True);OUT.write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
