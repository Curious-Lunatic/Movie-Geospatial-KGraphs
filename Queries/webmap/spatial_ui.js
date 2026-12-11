/* Six spatial tools, one movie-selection engine and one map. */
'use strict';
function initSpatialExplorer({data,openFilm}){
 const $=id=>document.getElementById(id),engine=SpatialSearch.createEngine(data),S=SpatialTools;
 const nodes=data.nodes,edges=data.edges,years=data.summary.year_range,router=S.createRouter();
 const descriptions={
  nearby:['Point + buffer','Nearby movies','Find movies around a place or a point on the map.','Nearby exploration'],
  heritage:['Heritage + proximity','Near a heritage site','Choose a heritage site, then explore recorded filming and story locations nearby.','Heritage proximity'],
  region:['Overlay + spatial join','States & districts','Explore a state, then compare its districts by distinct movies and recorded locations.','States & districts'],
  polygon:['Draw + spatial selection','Draw a search area','Draw an area on the map to discover the movies connected to places inside it.','Custom area'],
  route:['Road route + corridor','Along your route','Choose your start and destination. Find movie locations near the road between them.','Route corridor'],
  time:['Road network + reachable area','Within travel time','Choose a starting point and travel time to explore a modelled reachable area.','Travel-time exploration']
 };
 let mode='nearby',center=null,centerName='',end=null,endName='',target='start';
 let map,markers,referenceLayer,analysisLayer,contextLayer,drawingLayer,pointLayer,filmMapLayer,drawPoints=[],drawn=null,drawing=false,referenceFrame;
 let selectedFilm=null,filmMapView='india';try{const savedExtent=localStorage.getItem('places-stories-map-extent');if(savedExtent==='world')filmMapView='world';}catch{}
 let results=[],shown=0,last=null,revision=0,controller=null,regions=null,regionPromise=null,applyChatAnswer;
 let analysisFeatures=[];
 const el=(tag,text,parent)=>{const e=document.createElement(tag);if(text!=null)e.textContent=text;if(parent)parent.append(e);return e;};
 const link=(parent,text,url)=>{const a=el('a',text,parent);a.href=url;a.target='_blank';a.rel='noopener';return a;};
 const mapsUrl=p=>'https://www.google.com/maps/search/?api=1&query='+encodeURIComponent(p.lat+','+p.lon);
 const scope=p=>SpatialSearch.placeLabel(p);
 const point=p=>[p.lat,p.lon];
 const explore=initPlacePanel((p,r)=>{switchTool('nearby');choose(point(p),p.name);$('radiusKm').value=r;run(true);},{describe:createPlaceContext(data),openFilm});
 const discover=(parent,p)=>{const b=el('button','Explore this place',parent);b.type='button';b.onclick=()=>explore(p);};
 $('discoverCenter').onclick=()=>{if(center)explore(engine.places.find(p=>p.name===centerName&&p.lat===center[0]&&p.lon===center[1])||{name:centerName,lat:center[0],lon:center[1]});};
 function error(message){$('spatialError').hidden=!message;$('spatialError').textContent=message||'';}
 function controls(){return {center,radiusKm:Number($('radiusKm').value),relation:$('spatialRelation').value,genre:$('spatialGenre').value,yearFrom:Number($('yearFrom').value),yearTo:Number($('yearTo').value),heritageOnly:$('heritageOnly').checked,excludeBroad:$('excludeBroad').checked};}
 function apply(o){for(const [id,key] of [['radiusKm','radiusKm'],['spatialRelation','relation'],['spatialGenre','genre'],['yearFrom','yearFrom'],['yearTo','yearTo']])$(id).value=o[key];$('radiusSlider').value=o.radiusKm;$('heritageOnly').checked=!!o.heritageOnly;$('excludeBroad').checked=!!o.excludeBroad;}
 function empty(title,text){$('spatialResults').replaceChildren();const box=el('div',null,$('spatialResults'));box.className='atlas-empty';el('span','◎',box).ariaHidden='true';el('h4',title,box);el('p',text,box);}
 function invalidate(message='Ready when you are.'){
  revision++;controller?.abort();controller=null;$('runSpatial').disabled=false;$('cancelSpatial').hidden=true;
  results=[];shown=0;last=null;analysisFeatures=[];analysisLayer?.clearLayers();$('downloadSpatial').disabled=true;$('downloadAnalysis').disabled=true;$('moreSpatial').hidden=true;$('districtRanking').hidden=true;
  $('spatialSummary').textContent=message;$('interpretedQuery').textContent='Choose your area and select Find movies.';error('');empty('Your next discovery','Run a search to see movies connected to this area.');
 }
 function initializeMap(){
  if(map)return;
  map=L.map('cinemaMap',{preferCanvas:true,scrollWheelZoom:true,zoomSnap:.25,wheelPxPerZoomLevel:80}).setView([22.5,79],5);
  L.tileLayer('https://tile.openstreetmap.org/{z}/{x}/{y}.png',{maxZoom:19,attribution:'&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'}).on('tileerror',()=>{$('mapStatus').textContent='Background tiles unavailable. Stored locations and spatial searches still work.';}).addTo(map);
  contextLayer=L.featureGroup().addTo(map);analysisLayer=L.featureGroup().addTo(map);drawingLayer=L.featureGroup().addTo(map);referenceLayer=L.layerGroup().addTo(map);markers=L.layerGroup().addTo(map);pointLayer=L.layerGroup().addTo(map);filmMapLayer=L.layerGroup().addTo(map);
  map.on('moveend',()=>{cancelAnimationFrame(referenceFrame);referenceFrame=requestAnimationFrame(drawReferences);});
  map.on('click',e=>{
   const p=[e.latlng.lat,((e.latlng.lng+180)%360+360)%360-180];
   if(mode==='polygon'){if(drawing)addDrawPoint(p);return;}
   if(mode==='heritage'){$('mapStatus').textContent='Choose a heritage site using the place search.';return;}
   if(mode==='region')return;
   choose(p,'Selected map point');if(mode==='nearby')run(false);
  });
  map.getContainer().addEventListener('keydown',e=>{if(e.key==='Escape'&&drawing){drawing=false;map.getContainer().classList.remove('drawing-map');$('drawStatus').textContent='Drawing paused. Finish your area or start again.';}});
  drawMarkers(engine.visiblePlaces(controls()));document.querySelectorAll('[data-film-view]').forEach(b=>b.setAttribute('aria-pressed',String(b.dataset.filmView===filmMapView)));fitDefaultMapView();$('mapStatus').textContent='Choose a place or click the map to begin.';
 }
 function fitDefaultMapView(){if(!map)return;if(filmMapView==='india')map.fitBounds([[6,68],[38,98]],{padding:[18,18]});else map.setView([20,0],2);}
 function renderSelectedFilmLocations(){
  if(!map||!filmMapLayer)return;filmMapLayer.clearLayers();markers.clearLayers();analysisLayer.clearLayers();contextLayer.clearLayers();referenceLayer.clearLayers();
  const title=$('filmMapTitle'),summary=$('filmMapSummary'),groups=new Map();
  document.querySelectorAll('[data-film-view]').forEach(b=>b.setAttribute('aria-pressed',String(b.dataset.filmView===filmMapView)));
  if(selectedFilm==null){title.textContent='Choose a movie in the graph';summary.textContent='Its recorded locations will appear here.';$('clearFilmSelection').hidden=true;drawMarkers(engine.visiblePlaces(controls()));fitDefaultMapView();$('mapStatus').textContent=filmMapView==='india'?'India extent · choose a movie or place to explore.':'World extent · choose a movie or place to explore.';return;}
  $('clearFilmSelection').hidden=false;
  title.textContent=nodes[selectedFilm][1]+(nodes[selectedFilm][3]?' · '+nodes[selectedFilm][3]:'');
  let unmapped=0;
  edges.forEach((edge,index)=>{
   if(edge[0]!==selectedFilm||!['filming','narrative'].includes(edge[1]))return;
   const p=engine.byNode.get(edge[2]);if(!p){unmapped++;return;}
   if(!groups.has(edge[2]))groups.set(edge[2],{place:p,relations:new Set(),evidence:[]});
   const row=groups.get(edge[2]);row.relations.add(edge[1]);row.evidence.push({edge,index});
  });
  const all=[...groups.values()],counts={filming:all.filter(x=>x.relations.has('filming')).length,narrative:all.filter(x=>x.relations.has('narrative')).length};
  const visible=all;
  summary.textContent='Filming '+counts.filming+' · Story setting '+counts.narrative+' · '+visible.length+' mapped worldwide'+(unmapped?' · '+unmapped+' without coordinates':'');
  for(const row of visible){
   const p=row.place,coords=point(p),both=row.relations.size===2;
   const popup=el('div');el('strong',p.name,popup);
   el('p',both?'Filming location and story setting':row.relations.has('filming')?'Filming location':'Story setting',popup);
   if(p.locality)el('p',p.locality,popup);el('p',SpatialSearch.precisionNote(p),popup);
   for(const item of row.evidence){const e=item.edge;const source=el('p',e[1]==='filming'?'Filming source':'Story-setting source',popup);if(/^https?:\/\//.test(e[5])){const a=el('a','Open evidence ↗',source);a.href=e[5];a.target='_blank';a.rel='noopener';}else source.textContent+=' · '+e[4];if(e[6])el('small',e[6],popup);}
   let marker;
   if(both)marker=L.circleMarker(coords,{radius:8,color:'#9b78bd',fillColor:'#258674',fillOpacity:.95,weight:3,bubblingMouseEvents:false}).addTo(filmMapLayer);
   else {const story=row.relations.has('narrative');marker=L.circleMarker(coords,{radius:8,color:story?'#9b78bd':'#258674',fillColor:story?'#b99dca':'#63a797',fillOpacity:.9,weight:2,bubblingMouseEvents:false}).addTo(filmMapLayer);}
   marker.bindPopup(popup).bindTooltip(p.name);
  }
  if(filmMapView==='india')map.fitBounds([[6,68],[38,98]],{padding:[18,18]});
  else if(visible.length>1)map.fitBounds(L.latLngBounds(visible.map(r=>point(r.place))),{padding:[30,30],maxZoom:5});
  else if(visible.length===1)map.setView(point(visible[0].place),5);
  else map.setView([18,0],2);
  $('mapStatus').textContent=visible.length?(filmMapView==='india'?'India extent · select World to zoom out to all recorded locations.':'World extent · all geocoded filming and story references.'):'No geocoded locations are recorded for this film.';
 }
 function showFilmLocations(filmIndex){initializeMap();selectedFilm=filmIndex;renderSelectedFilmLocations();}
 function setMapExtent(view){filmMapView=view;try{localStorage.setItem('places-stories-map-extent',view)}catch{}document.querySelectorAll('[data-film-view]').forEach(b=>b.setAttribute('aria-pressed',String(b.dataset.filmView===filmMapView)));initializeMap();if(selectedFilm!=null){renderSelectedFilmLocations();return;}fitDefaultMapView();$('mapStatus').textContent=filmMapView==='india'?'India extent · choose World to zoom out.':'World extent · choose India to focus on India.';}
 function drawMarkers(places){
  markers.clearLayers();for(const p of places){
   const story=$('spatialRelation').value==='narrative';
   const marker=L.circleMarker(point(p),{radius:p.broad?7:5,color:p.heritage?'#b87537':story?'#80678f':'#28564d',fillColor:p.heritage?'#dcab6e':story?'#b99dca':'#649b8e',fillOpacity:p.broad?.15:.9,weight:p.broad?2:1.5,bubblingMouseEvents:false}).addTo(markers);
   const popup=el('div');el('strong',p.name,popup);el('span',scope(p),popup).className='place-badge';if(p.locality)el('p',p.locality,popup);el('p',SpatialSearch.precisionNote(p),popup);if(p.filmCount!=null)el('p',p.filmCount+' distinct film connections',popup);
   const use=el('button',mode==='route'?(target==='end'?'Use as destination':'Use as start'):'Explore nearby',popup);use.type='button';use.onclick=()=>{map.closePopup();if(mode!=='route'&&mode!=='time')switchTool('nearby');choose(point(p),p.name);if(mode==='nearby')run(true);};
   discover(popup,p);link(popup,'Google Maps ↗',mapsUrl(p));marker.bindPopup(popup);
  }
  drawReferences();
 }
 function drawReferences(){
  if(!map||!referenceLayer)return;referenceLayer.clearLayers();
  if(!$('showHeritageReferences').checked){$('referenceCount').textContent='';return;}
  const bounds=map.getBounds().pad(.08),zoom=map.getZoom();
  const candidates=engine.places.filter(p=>p.heritage&&(!p.parentId||zoom>=11)&&bounds.contains(point(p)));
  const shown=candidates.slice(0,350);
  for(const p of shown){
   const marker=L.circleMarker(point(p),{radius:6,color:'#527fb6',fillColor:'#78a3d5',fillOpacity:.2,weight:1.5,dashArray:'3 3',bubblingMouseEvents:false}).addTo(referenceLayer);
   const popup=el('div');el('strong',p.name,popup);el('p',scope(p)+(p.locality?' · '+p.locality:''),popup);el('p','Heritage catalogue reference. Inclusion here does not establish a film connection.',popup);discover(popup,p);if(p.identitySource)link(popup,'Site identity source ↗',p.identitySource);marker.bindPopup(popup);
  }
  $('referenceCount').textContent=shown.length+' named references in view'+(candidates.length>shown.length?' · zoom in for more':'');
 }
 function renderPoints(){
  if(!map)return;pointLayer.clearLayers();
  for(const [p,name,color] of [[center,centerName,'#b98740'],[mode==='route'?end:null,endName,'#2a7787']])if(p)L.circleMarker(p,{radius:7,color,fillColor:color,fillOpacity:1,weight:3,interactive:false}).bindTooltip(name).addTo(pointLayer);
 }
 function choose(p,name,heritage=false){
  if(mode==='heritage'&&!heritage){error('Choose a heritage site from the search results.');return;}
  invalidate();if(mode==='route'&&target==='end'){end=p;endName=name;}else{center=p;centerName=name;}
  $('placeSearch').value=name;updatePointLabels();$('placeChoices').replaceChildren();renderPoints();
 }
 function updatePointLabels(){
  $('discoverCenter').hidden=!center; $('centerLabel').textContent=center?(mode==='route'?'Start: ':'')+centerName+' · '+center.map(v=>v.toFixed(4)).join(', '):'Choose a place or click the map.';
  $('endLabel').textContent=end?'To: '+endName+' · '+end.map(v=>v.toFixed(4)).join(', '):'Destination not selected.';
 }
 function resolvePlace(text,after){
  error('');let matches=engine.findPlaces(text,{heritageOnly:mode==='heritage'});
  $('placeChoices').replaceChildren();
  const accept=p=>{choose(point(p),p.name,p.heritage);after?.();};
  if(!matches.length){error(mode==='heritage'?'No matching heritage site. Try Taj Mahal, Agra Fort or Amber Fort.':'No matching place in the stored data. Try another name or select a map point.');return;}
  if(matches.length===1){accept(matches[0]);return;}
  el('p','Choose a place ('+matches.length+' matches):',$('placeChoices')).className='control-note';
  for(const p of matches.slice(0,30)){const b=el('button',p.name+' · '+scope(p)+' · '+(p.locality||p.country||'')+' · '+p.lat.toFixed(3)+', '+p.lon.toFixed(3),$('placeChoices'));b.type='button';b.onclick=()=>accept(p);}
  if(matches.length>30)el('p','Refine the name to narrow these matches.',$('placeChoices')).className='control-note';
 }
 async function loadRegions(){
  if(regions)return regions;if(regionPromise)return regionPromise;
  regionPromise=(async()=>{
   const urls=['india_regions.geojson','region_membership.json','world_countries.geojson'];const responses=await Promise.all(urls.map(url=>fetch(url)));if(responses.some(r=>!r.ok))throw Error('Country and India boundary layers could not be loaded. Check your connection and try Regions again.');
   const [india,membership,world]=await Promise.all(responses.map(r=>r.json()));
   const features=[...world.features,...india.features];
   regions={features,membership,byId:new Map(features.map(f=>[f.properties.id,f]))};
   const stateNames=new Set(features.filter(f=>f.properties.level==='ADM1').map(f=>SpatialSearch.normalize(f.properties.name)));
   const countryNames=new Set(features.filter(f=>f.properties.level==='COUNTRY').flatMap(f=>[f.properties.name,...(f.properties.aliases||[])]).map(SpatialSearch.normalize));
   regions.countryReferences=engine.places.filter(p=>SpatialSearch.normalize(p.name)==='india').map(p=>nodes[p.node][0]);
   regions.broadReferences=engine.places.filter(p=>stateNames.has(SpatialSearch.normalize(p.name))||countryNames.has(SpatialSearch.normalize(p.name))||p.kind==='country').map(p=>nodes[p.node][0]);
   const state=$('stateRegion');state.replaceChildren();option(state,'','Choose a country or state…');
   for(const [label,level] of [['Countries and territories','COUNTRY'],['Indian states and union territories','ADM1']]){const group=el('optgroup',null,state);group.label=label;for(const f of features.filter(f=>f.properties.level===level).sort((a,b)=>a.properties.name.localeCompare(b.properties.name)))option(group,f.properties.id,f.properties.name);}
   return regions;
  })().catch(err=>{regionPromise=null;throw err;});return regionPromise;
 }
 function option(select,value,text){const o=el('option',text,select);o.value=value;}
 async function runRegionQuery(plan){
  await switchTool('region');apply(plan);const r=await loadRegions();let textRegion=plan.regionText,level;
  if(/\s+district$/i.test(textRegion)){level='ADM2';textRegion=textRegion.replace(/\s+district$/i,'');}
  else if(/\s+(?:state|union territory)$/i.test(textRegion)){level='ADM1';textRegion=textRegion.replace(/\s+(?:state|union territory)$/i,'');}
  else if(/\s+country$/i.test(textRegion)){level='COUNTRY';textRegion=textRegion.replace(/\s+country$/i,'');}
  const matches=r.features.filter(f=>(!level||f.properties.level===level)&&[f.properties.name,...(f.properties.aliases||[]),...(f.properties.country_scope_fallbacks||[])].some(n=>SpatialSearch.normalize(n)===SpatialSearch.normalize(textRegion)));
  if(!matches.length)throw Error('No country, state or district boundary matches “'+plan.regionText+'”. Try a recorded name such as Poland or Rajasthan.');
  if(matches.length>1)throw Error('That boundary name is ambiguous. Add “country”, “state” or “district” to specify which area.');
  const feature=matches[0],parent=feature.properties.level==='ADM2'?feature.properties.state_id:feature.properties.id;
  $('stateRegion').value=parent;populateDistricts();$('districtRegion').value=feature.properties.level==='ADM2'?feature.properties.id:'';regionContext();await run(true);
 }
 function populateDistricts(){
  $('districtRegion').replaceChildren();option($('districtRegion'),'','All districts');
  for(const f of districts())option($('districtRegion'),f.properties.id,f.properties.name);
  $('districtRegionControl').hidden=regions?.byId.get($('stateRegion').value)?.properties.level!=='ADM1';
 }
 function districts(){return regions?regions.features.filter(f=>f.properties.level==='ADM2'&&f.properties.state_id===$('stateRegion').value).sort((a,b)=>a.properties.name.localeCompare(b.properties.name)):[];}
 function regionContext(fit=false){
  if(!map||!regions||mode!=='region')return;contextLayer.clearLayers();
  const state=regions.byId.get($('stateRegion').value);
  const features=state?(state.properties.level==='ADM1'?[state,...districts()]:[state]):regions.features.filter(f=>f.properties.level==='COUNTRY');
  L.geoJSON(features,{style:f=>({color:['COUNTRY','ADM1'].includes(f.properties.level)?'#52796f':'#889b95',weight:['COUNTRY','ADM1'].includes(f.properties.level)?2:1,fillOpacity:.04}),onEachFeature:(f,layer)=>{
   layer.bindTooltip(f.properties.name);layer.on('click',e=>{L.DomEvent.stopPropagation(e);invalidate();if(['COUNTRY','ADM1'].includes(f.properties.level)){$('stateRegion').value=f.properties.id;populateDistricts();$('districtRegion').value='';}else $('districtRegion').value=f.properties.id;regionContext();run(true);});
  }}).addTo(contextLayer);
  if(fit&&contextLayer.getLayers().length)map.fitBounds(contextLayer.getBounds(),{padding:[20,20]});
 }
 async function switchTool(next){
  $('tajExample').hidden=next!=='heritage';
  mode=next;invalidate();initializeMap();drawing=false;map.getContainer().classList.remove('drawing-map');drawingLayer.clearLayers();contextLayer.clearLayers();
  document.querySelectorAll('[data-tool]').forEach(b=>b.setAttribute('aria-pressed',String(b.dataset.tool===mode)));
  const d=descriptions[mode];['toolOperation','toolTitle','toolDescription','activeMapTool'].forEach((id,i)=>$(id).textContent=d[i]);
  $('pointControls').hidden=['region','polygon'].includes(mode);$('regionControls').hidden=mode!=='region';$('drawControls').hidden=mode!=='polygon';$('routeTarget').hidden=mode!=='route';$('endLabel').hidden=mode!=='route';
  $('radiusControl').hidden=!['nearby','heritage','route'].includes(mode);$('radiusKm').disabled=$('radiusControl').hidden;
  const max=mode==='route'?S.MAX_CORRIDOR_KM:SpatialSearch.MAX_RADIUS_KM;
  $('radiusKm').max=$('radiusSlider').max=max;if(Number($('radiusKm').value)>max)$('radiusKm').value=max;
  $('radiusSlider').value=$('radiusKm').value;
  $('radiusHint').textContent='Custom '+(mode==='route'?'corridor':'radius')+': 0.1–'+max.toLocaleString()+' km. Presets are shortcuts.';
  document.querySelectorAll('[data-radius]').forEach(b=>b.hidden=Number(b.dataset.radius)>max);
  $('radiusLabel').textContent=mode==='route'?'Distance from route · km':'Search radius · km';
  $('travelControls').hidden=!['route','time'].includes(mode);$('timeControl').hidden=mode!=='time';$('travelMinutes').disabled=mode!=='time';
  $('placeSearchLabel').textContent=mode==='heritage'?'Find a heritage site':'Find a place';$('placeSearch').placeholder=mode==='heritage'?'Taj Mahal, Agra Fort…':'Jaipur, Agra Fort…';$('placeChoices').replaceChildren();
  if(mode==='heritage'){center=null;centerName='';$('radiusKm').value=5;}
  target='start';$('pickStart').setAttribute('aria-pressed','true');$('pickEnd').setAttribute('aria-pressed','false');$('placeSearch').value=centerName;
  document.querySelector('.atlas-controls').scrollTop=0;updatePointLabels();renderPoints();drawMarkers(engine.visiblePlaces(controls()));
  $('mapStatus').textContent=mode==='polygon'?'Start drawing, then click around your area.':mode==='region'?'Choose a state or click a boundary.':mode==='heritage'?'Find a heritage site using the search.':mode==='route'?'Choose start and destination using search or the map.':'Choose a place or click the map.';
  if(mode==='polygon')renderDrawing();
  if(mode==='region'){try{await loadRegions();if(mode==='region')regionContext(true);}catch(e){if(mode==='region')error(e.message);}}
 }
 function renderDrawing(){
  drawingLayer.clearLayers();map.getContainer().classList.toggle('drawing-map',drawing);
  if(drawPoints.length>1)(drawn?L.polygon(drawPoints,{color:'#b98740',fillOpacity:.12,interactive:false}):L.polyline(drawPoints,{color:'#b98740',dashArray:'5 5',interactive:false})).addTo(drawingLayer);
  drawPoints.forEach(p=>L.circleMarker(p,{radius:4,color:'#b98740',fillOpacity:1,interactive:false}).addTo(drawingLayer));
  $('drawStatus').textContent=drawPoints.length+' point'+(drawPoints.length===1?'':'s')+(drawn?' · area ready':drawing?' · click the map to add more':'');
 }
 function addDrawPoint(p){if(!p.every(Number.isFinite)||Math.abs(p[0])>90||Math.abs(p[1])>180){error('Enter valid latitude and longitude.');return;}if(drawPoints.length>=100){error('Use at most 100 points.');return;}invalidate();drawn=null;drawPoints.push(p);renderDrawing();}
 function finishDrawing(){try{drawn=S.polygon(drawPoints);drawing=false;renderDrawing();error('');run(true);}catch(e){error(e.message);}}
 function fitSelection(){if(analysisLayer?.getLayers().length)map.fitBounds(analysisLayer.getBounds(),{padding:[28,28],maxZoom:14});else if(drawingLayer?.getLayers().length)map.fitBounds(drawingLayer.getBounds(),{padding:[28,28],maxZoom:14});else if(center)map.setView(center,11);}
 async function run(fit=true){
  invalidate('Searching your area…');initializeMap();const token=revision,o=controls(),searchMode=mode;
  // Validate shared movie filters before any external road request.
  try{engine.selected({...o,radiusKm:1},new Map());}catch(e){error(e.message);return;}
  let selected=[],features=[],label='',metric='',notes='',road=null;
  try{
   if(['nearby','heritage'].includes(searchMode)){
    selected=engine.search(o);features=[S.circle(center,o.radiusKm)];label=centerName+' · within '+o.radiusKm+' km';metric='distance from centre';
    notes=searchMode==='heritage'?'Near this heritage reference point; proximity does not prove filming at the site.':'Straight-line distance from the selected reference point.';
   }else if(searchMode==='polygon'){
    if(!drawn)throw Error('Draw and finish an area first.');selected=engine.searchArea(o,drawn);features=[drawn];label='Your drawn area';notes='Locations inside your polygon, including its boundary.';
   }else if(searchMode==='region'){
    const r=await loadRegions();if(token!==revision)return;
    const feature=r.byId.get($('districtRegion').value||$('stateRegion').value);if(!feature)throw Error('Choose a country, state or district first.');
    if(feature.properties.level==='ADM2')o.excludePlaces=r.broadReferences;else if(feature.properties.level==='ADM1')o.excludePlaces=r.countryReferences;
    selected=engine.searchArea(o,feature);features=[feature];label=feature.properties.name+' · '+({COUNTRY:'country / territory',ADM1:'state / union territory',ADM2:'district'}[feature.properties.level]);notes=feature.properties.level==='COUNTRY'?'Generalized Natural Earth country boundary overlay.':feature.properties.level==='ADM2'?'Published district boundary overlay; broad country and state references are excluded.':'Published Indian state boundary overlay; the broad India country reference is excluded.';if(feature.properties.country_scope_fallbacks?.length)notes+=' Abu Dhabi searches use the full United Arab Emirates country outline because no emirate polygon is bundled.';
   }else{
    if(!center)throw Error('Choose a starting point first.');if(searchMode==='route'&&!end)throw Error('Choose a destination first.');
    const costing=$('travelMode').value,minutes=Number($('travelMinutes').value),travelLabel=$('travelMode').selectedOptions[0].textContent;
    if(searchMode==='route'&&SpatialSearch.distanceKm(center,end)>1500)throw Error('Choose a route under 1,500 km between endpoints.');
    if(searchMode==='route'&&(!Number.isFinite(o.radiusKm)||o.radiusKm<.1||o.radiusKm>S.MAX_CORRIDOR_KM))throw Error('Choose a route corridor between 0.1 and '+S.MAX_CORRIDOR_KM+' km.');
    controller=new AbortController();$('runSpatial').disabled=true;$('cancelSpatial').hidden=false;$('mapStatus').textContent='Calculating on the road network…';
    if(searchMode==='route'){
     road=await router.route([...center],[...end],costing,controller.signal);if(token!==revision)return;
     const area=S.corridor(road.geometry,o.radiusKm);selected=engine.searchArea(o,area,p=>S.routeDistance(p,road.geometry));features=[area,{type:'Feature',geometry:road.geometry,properties:{role:'road_route'}}];
     label=centerName+' → '+endName+' · '+(road.distance/1000).toFixed(1)+' km route · '+Math.round(road.duration/60)+' min';metric='distance from route';notes=o.radiusKm+' km corridor on each side · '+travelLabel+'. Corridor distance is not a driving detour.';
    }else{
     const area=await router.reachable([...center],minutes,costing,controller.signal);if(token!==revision)return;
     selected=engine.searchArea(o,area.features);features=area.features;label=centerName+' · '+minutes+' minutes · '+travelLabel;notes='Estimated reachable area from the road network. No live traffic or per-location arrival-time guarantee.';
    }
   }
   if(token!==revision)return;
   results=selected;shown=0;analysisFeatures=features;last={mode:searchMode,label,metric,notes,options:{...o,center:center?[...center]:null},stateId:$('stateRegion').value,districtId:$('districtRegion').value,travelMode:$('travelMode').value,travelMinutes:Number($('travelMinutes').value)};
   analysisLayer.clearLayers();drawingLayer.clearLayers();
   features.forEach(f=>L.geoJSON(f,{style:{color:f.geometry.type==='LineString'?'#286e82':'#b98740',weight:f.geometry.type==='LineString'?3:2,fillColor:'#c7a16c',fillOpacity:.13},interactive:false}).addTo(analysisLayer));
   const places=new Map();for(const row of results)for(const m of row.matches){if(!places.has(m.place.node))places.set(m.place.node,{...m.place,films:new Set()});places.get(m.place.node).films.add(row.film);}
   drawMarkers([...places.values()].map(p=>({...p,filmCount:p.films.size})));renderPoints();if(fit)fitSelection();
   $('spatialSummary').textContent=results.length+' movie'+(results.length===1?'':'s')+' · '+places.size+' location'+(places.size===1?'':'s');
   const relation={filming:'Filming locations',narrative:'Story settings',both:'Filming + story settings'}[o.relation];
   $('interpretedQuery').textContent=label+' · '+relation+' · '+(o.genre||'All genres')+' · '+o.yearFrom+'–'+o.yearTo+(o.heritageOnly?' · Heritage locations only':'')+'. '+notes;
   $('mapStatus').textContent=searchMode==='route'||searchMode==='time'?'Road analysis: Valhalla / FOSSGIS · © OpenStreetMap contributors':'Selection complete · '+places.size+' matching locations';
   $('downloadSpatial').disabled=!results.length;$('downloadAnalysis').disabled=false;$('spatialResults').replaceChildren();
   if(!results.length)empty('No recorded matches here.','Try a wider area or different movie filters. Locations without coordinates cannot appear.');more();
   if(searchMode==='region'&&regions.byId.get($('districtRegion').value||$('stateRegion').value)?.properties.level==='ADM1')renderRanking(o);
  }catch(e){if(token!==revision)return;error(e.message);$('spatialSummary').textContent='Search could not be completed.';$('mapStatus').textContent='Adjust your selection and try again.';}
  finally{if(token===revision){$('runSpatial').disabled=false;$('cancelSpatial').hidden=true;controller=null;}}
 }
 function renderRanking(o){
  const container=$('districtRanking');container.replaceChildren();const list=districts();if(!list.length)return;
  el('h4','Districts in this state · known state/country references excluded',container);const buttons=el('div',null,container);
  const districtFilters={...o,excludePlaces:regions.broadReferences};
  const places=engine.visiblePlaces(districtFilters),ranked=list.map(f=>{const selection=new Map(places.filter(p=>regions.membership[nodes[p.node][0]]?.includes(f.properties.id)).map(p=>[p.node,null]));return {feature:f,count:engine.selected(districtFilters,selection).length,places:selection.size};}).sort((a,b)=>b.count-a.count||a.feature.properties.name.localeCompare(b.feature.properties.name));
  const displayed=ranked.filter(row=>row.count>0).slice(0,10);
  if(!displayed.length)el('p','No districts have recorded matches for these filters.',container).className='control-note';
  else el('p','Top matching districts. Use the district selector to explore any of the '+list.length+' districts.',container).className='control-note';
  for(const row of displayed){const b=el('button',row.feature.properties.name,buttons);b.type='button';el('strong',row.count+' film'+(row.count===1?'':'s')+' · '+row.places+' place'+(row.places===1?'':'s'),b);b.onclick=()=>{$('districtRegion').value=row.feature.properties.id;run(true);};}
  container.hidden=false;
 }
 function more(){
  const next=results.slice(shown,shown+18);
  for(const row of next){const n=nodes[row.film],card=el('article',null,$('spatialResults'));card.className='spatial-card';const head=el('div',null,card);head.className='spatial-card-head';
   if(n[5]){const img=el('img',null,head);img.src=n[5];img.alt='Poster for '+n[1];img.loading='lazy';img.width=64;img.height=96;img.onerror=()=>img.remove();}
   const body=el('div',null,head);el('h4',n[1],body);el('p',n[3]+(row.distanceKm==null?' · Inside selected area':' · '+row.distanceKm.toFixed(2)+' km '+last.metric),body);
   const go=el('button','Open movie graph ↗',body);go.type='button';go.onclick=()=>openFilm(row.film);const list=el('ul',null,card);
   for(const m of row.matches.slice(0,4)){const p=m.place,li=el('li',p.name+(m.distanceKm==null?'':' · '+m.distanceKm.toFixed(2)+' km'),list);el('span',scope(p),li).className='place-badge';if(p.locality)el('small',p.locality,li);el('small',(m.relation==='filming'?'Filming connection':'Story setting')+' · '+SpatialSearch.precisionNote(p),li);const actions=el('div',null,li);actions.className='result-actions';discover(actions,p);link(actions,'Google Maps ↗',mapsUrl(p));const edge=edges[m.edgeIndex];if(/^https?:\/\//.test(edge[5]))link(actions,'Source ↗',edge[5]);else el('small','Source: '+edge[4],actions);}
   if(last.mode==='heritage'){
    const credits=el('details',null,card);
    const cast=Array.from(castByFilm.get(row.film)||[]).sort();
    el('summary','Credited cast ('+cast.length+')',credits);
    el('p',cast.join(', ')||'No cast credits recorded.',credits);
   }
   if(row.matches.length>4)el('p','+'+(row.matches.length-4)+' connections included in the export.',card);
  }
  shown+=next.length;$('moreSpatial').hidden=shown>=results.length;
 }
 function download(name,content,type){const url=URL.createObjectURL(new Blob([content],{type}));const a=el('a');a.href=url;a.download=name;document.body.append(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(url),1000);}
 $('downloadSpatial').onclick=()=>{
  if(!last)return;const cell=v=>{let s=String(v??'');if(/^[=+@-]/.test(s))s="'"+s;return '"'+s.replaceAll('"','""')+'"';};
  const rows=[['movie_id','movie','year','place_id','place','relationship','latitude','longitude','distance_km','distance_type','coordinate_scope','source_url','source_reference','analysis','search','filters','place_type','location_precision']];
  for(const row of results)for(const m of row.matches){const n=nodes[row.film],p=m.place,e=edges[m.edgeIndex];rows.push([n[0],n[1],n[3],nodes[p.node][0],p.name,m.relation,p.lat,p.lon,m.distanceKm==null?'':m.distanceKm.toFixed(4),last.metric,p.scope,e[5],e[4],last.mode,last.label,JSON.stringify(last.options),p.kind,p.precision]);}
  download('cinema-'+last.mode+'-results.csv','\uFEFF'+rows.map(row=>row.map(cell).join(',')).join('\r\n'),'text/csv;charset=utf-8');
 };
 $('downloadAnalysis').onclick=()=>{
  if(!last)return;const features=analysisFeatures.map(f=>({...f,properties:{...f.properties,role:f.properties?.role||'search_area',analysis:last.mode,search:last.label,filters:JSON.stringify(last.options),method:last.notes}}));
  for(const row of results)for(const m of row.matches){const p=m.place,n=nodes[row.film],e=edges[m.edgeIndex];features.push({type:'Feature',geometry:{type:'Point',coordinates:[p.lon,p.lat]},properties:{role:'movie_location',movie_id:n[0],movie:n[1],year:n[3],place_id:nodes[p.node][0],place:p.name,relationship:m.relation,distance_km:m.distanceKm,distance_type:last.metric,coordinate_scope:p.scope,place_type:p.kind,location_precision:p.precision,source_url:e[5],source_reference:e[4]}});}
  download('cinema-'+last.mode+'-analysis.geojson',JSON.stringify({type:'FeatureCollection',features}),'application/geo+json');
 };
 const taj=engine.places.find(place=>nodes[place.node][0]==='heritage:252');
 const castByFilm=new Map();
 for(const [film,relation,person] of edges){
  if(relation!=='cast_member')continue;
  if(!castByFilm.has(film))castByFilm.set(film,new Set());
  castByFilm.get(film).add(nodes[person][1]);
 }
 for(const button of document.querySelectorAll('[data-taj]')){
  button.disabled=!taj;
  button.onclick=()=>{
   apply({radiusKm:5,relation:'filming',genre:'',yearFrom:years[0],yearTo:years[1],heritageOnly:button.dataset.taj==='heritage'});
   $('filterSummary').textContent='All genres · '+years.join('–');
   choose(point(taj),taj.name,true);
   run(true);
   $('spatialSummary').scrollIntoView({block:'center'});
  };
 }
 $('tajQuery').onclick=()=>{
  const query=$('tajQueryText').textContent.replace('VALUES ?heritageOnly { false }','VALUES ?heritageOnly { '+$('heritageOnly').checked+' }');
  download('taj-mahal-5km-filming-cast.rq',query,'application/sparql-query');
 };
 $('placeForm').onsubmit=e=>{e.preventDefault();resolvePlace($('placeSearch').value);};
 $('radiusForm').onsubmit=e=>{e.preventDefault();run(true);};
 $('spatialQueryForm').onsubmit=async e=>{e.preventDefault();try{const parsed=SpatialSearch.parseQuery($('spatialQuery').value,engine.genres,years);if(parsed.intent==='region'){await runRegionQuery(parsed);return;}await switchTool('nearby');apply(parsed);if(parsed.place===null){if(!center)throw Error('Choose a point before asking about “here”.');run(true);}else{$('placeSearch').value=parsed.place;resolvePlace(parsed.place,()=>run(true));}}catch(err){error(err.message);}};
 $('stateRegion').onchange=()=>{invalidate();populateDistricts();regionContext(true);};$('districtRegion').onchange=()=>invalidate();
 document.querySelectorAll('[data-tool]').forEach(b=>b.onclick=()=>switchTool(b.dataset.tool));
 document.querySelectorAll('[data-radius]').forEach(b=>b.onclick=()=>{$('radiusKm').value=$('radiusSlider').value=b.dataset.radius;invalidate();});
 $('radiusSlider').oninput=()=>{$('radiusKm').value=$('radiusSlider').value;};$('radiusSlider').onchange=()=>invalidate();
 $('showHeritageReferences').onchange=drawReferences;
 document.querySelectorAll('[data-film-view]').forEach(button=>button.onclick=()=>setMapExtent(button.dataset.filmView));
 for(const id of ['radiusKm','spatialRelation','spatialGenre','yearFrom','yearTo','heritageOnly','excludeBroad','travelMode','travelMinutes'])$(id).addEventListener('change',()=>{invalidate();$('radiusSlider').value=$('radiusKm').value;$('filterSummary').textContent=($('spatialGenre').value||'All genres')+' · '+$('yearFrom').value+'–'+$('yearTo').value;});
 function setTarget(value){target=value;$('pickStart').setAttribute('aria-pressed',String(value==='start'));$('pickEnd').setAttribute('aria-pressed',String(value==='end'));$('placeSearch').value='';$('mapStatus').textContent='Choose '+(value==='start'?'the starting point':'the destination')+' using search or the map.';}
 $('pickStart').onclick=()=>setTarget('start');$('pickEnd').onclick=()=>setTarget('end');
 $('drawStart').onclick=()=>{invalidate();drawPoints=[];drawn=null;drawing=true;renderDrawing();};
 $('drawUndo').onclick=()=>{invalidate();drawPoints.pop();drawn=null;drawing=true;renderDrawing();};
 $('drawFinish').onclick=finishDrawing;$('drawClear').onclick=()=>{invalidate();drawPoints=[];drawn=null;drawing=false;renderDrawing();};
 $('drawAdd').onclick=()=>{if(!$('drawLat').value||!$('drawLon').value){error('Enter both latitude and longitude.');return;}drawing=true;addDrawPoint([Number($('drawLat').value),Number($('drawLon').value)]);};
 $('cancelSpatial').onclick=()=>invalidate('Calculation cancelled.');$('fitAnalysis').onclick=()=>{initializeMap();fitSelection();};
 function resetMap(){
  selectedFilm=null;try{localStorage.removeItem('places-stories-selected-film');sessionStorage.removeItem('places-stories-selected-film');}catch{}
  const url=new URL(location.href);if(url.searchParams.has('film')){url.searchParams.delete('film');history.replaceState(history.state,'',url);}
  window.dispatchEvent(new Event('places-stories-clear-film-selection'));
  center=end=null;centerName=endName='';drawPoints=[];drawn=null;drawing=false;map?.closePopup();$('showHeritageReferences').checked=true;
  apply({radiusKm:10,relation:'filming',genre:'',yearFrom:years[0],yearTo:years[1],heritageOnly:false,excludeBroad:false});$('placeSearch').value='';$('spatialQuery').value='';$('placeChoices').replaceChildren();$('placePanel').hidden=true;
  $('stateRegion').value='';populateDistricts();
  switchTool('nearby').then(()=>{renderSelectedFilmLocations();fitDefaultMapView();$('mapStatus').textContent=filmMapView==='india'?'India extent · no movie selected.':'World extent · no movie selected.';});
 }
 $('clearFilmSelection').onclick=resetMap;$('resetMap').onclick=resetMap;
 $('moreSpatial').onclick=more;apply({radiusKm:10,relation:'filming',genre:'',yearFrom:years[0],yearTo:years[1]});for(const genre of engine.genres)option($('spatialGenre'),genre,genre);$('spatialControls').disabled=false;
 const openPlace=p=>{switchTool('nearby');choose(point(p),p.name);$('showHeritageReferences').checked=true;map.setView(point(p),13);explore(p);$('spatial').scrollIntoView({block:'start'});};
 initSongGeotagging({data,getPoint:()=>({center,name:centerName})});
 initCinemaChat({data,engine,getRegions:loadRegions,openFilm,openPlace,syncSongs:async answer=>{
  await switchTool('nearby');center=end=null;centerName=endName='';updatePointLabels();renderPoints();analysisLayer.clearLayers();markers.clearLayers();
  const points=[];
  for(const item of answer.items){const p=engine.byNode.get(item.place);if(!p)continue;const marker=L.circleMarker(point(p),{radius:8,color:'#8661a9',fillColor:'#b490d5',fillOpacity:.8,weight:2,bubblingMouseEvents:false}).addTo(markers);const popup=el('div');el('strong',data.nodes[item.song][1],popup);el('p',data.nodes[item.film][1]+' · '+p.name,popup);el('p',SongGeo.precisionLabels[item.precision]||item.precision,popup);link(popup,'Song-location evidence ↗',item.source);discover(popup,p);marker.bindPopup(popup);points.push(point(p));}
  if(points.length)map.fitBounds(L.latLngBounds(points),{padding:[30,30],maxZoom:11});
  $('spatialSummary').textContent=answer.summary;$('interpretedQuery').textContent=answer.note;empty('Song location references','Purple points represent the precision disclosed in each source-supported tag. Use chat to inspect or export the evidence.');$('mapStatus').textContent='Song-specific evidence · reference points, not camera positions';
 },syncCatalog:async answer=>{
  await switchTool('nearby');apply(answer.plan);choose(answer.plan.center,answer.plan.placeText);$('showHeritageReferences').checked=true;
  const area=S.circle(answer.plan.center,answer.plan.radiusKm);L.geoJSON(area,{style:{color:'#527fb6',fillOpacity:.08},interactive:false}).addTo(analysisLayer);fitSelection();drawMarkers([]);
  $('spatialSummary').textContent=answer.summary;$('interpretedQuery').textContent=answer.note;$('spatialResults').replaceChildren();
  for(const p of answer.items.slice(0,30)){const card=el('article',null,$('spatialResults'));card.className='spatial-card';el('h4',p.name,card);el('span',scope(p),card).className='place-badge';el('p',(p.locality||p.country)+' · '+p.distanceKm.toFixed(2)+' km',card);el('p',p.directFilmCount+' direct film connections recorded',card);discover(card,p);if(p.identitySource)link(card,'Site identity source ↗',p.identitySource);}
  $('mapStatus').textContent='Heritage reference catalogue · no filming relationship inferred';
 },syncSpatial:applyChatAnswer=async answer=>{
  initializeMap();
  const p=answer.plan;
  if(p.intent==='route'){
   await switchTool('route');
   apply({...p,radiusKm:p.corridorKm});
   target='start';choose(p.startCenter,p.startPlace,true);
   target='end';choose(p.endCenter,p.endPlace,true);
   target='start';$('travelMode').value=p.travelMode||'auto';
   await run(true);
   return;
  }
  if(p.intent==='isochrone'){
   await switchTool('time');
   apply(p);
   choose(p.center,p.startPlace,true);
   $('travelMode').value=p.travelMode||'auto';
   $('travelMinutes').value=String(p.minutes||60);
   await run(true);
   return;
  }
  if(p.intent==='polygon'){
   await switchTool('polygon');
   apply(p);
   if(p.coordinates&&p.coordinates.length>=3){
    drawPoints=p.coordinates.map(pt=>[pt[0],pt[1]]);
    drawn=S.polygon(drawPoints);drawing=false;renderDrawing();
    await run(true);
   }else{
    drawPoints=[];drawn=null;drawing=true;renderDrawing();
    $('spatial').scrollIntoView({behavior:'smooth'});
   }
   return;
  }
  await switchTool(p.intent==='region'?'region':'nearby');
  apply(p);
  if(p.intent==='region'){
   const r=await loadRegions(),f=r.byId.get(p.regionId);
   $('stateRegion').value=p.stateId;populateDistricts();$('districtRegion').value=f.properties.level==='ADM2'?p.regionId:'';regionContext();
  }else choose(p.center,p.placeText,true);
  await run(true);
  if(!last)throw Error('The map selection could not be completed. Check the map controls and try again.');
  const expected=answer.resultCount??answer.results?.length;if(expected!=null&&results.length!==expected)throw Error('The map filters changed during the question. Please ask again.');
  if(p.intent==='nearby'&&Array.isArray(p.center)){const radius=Number(p.radiusKm)||10,zoom=Math.max(7,Math.min(13,Math.round(14-Math.log2(Math.max(1,radius/2)))));map.setView(p.center,zoom);}
 }});
 if('IntersectionObserver' in window){const observer=new IntersectionObserver(entries=>{if(entries.some(e=>e.isIntersecting)){initializeMap();observer.disconnect();}},{rootMargin:'100px'});observer.observe($('cinemaMap'));}else initializeMap();
 return {engine,async focusPlace(node){const p=engine.byNode.get(node);if(!p)return;await switchTool('nearby');choose(point(p),p.name);$('spatial').scrollIntoView({behavior:'smooth'});await run(true);map.setView(point(p),12);},showFilmLocations,applyChatAnswer,setMapExtent};
}
