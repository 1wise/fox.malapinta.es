#!/usr/bin/env python3
"""Static JSON-to-HTML navigation. No JS/cookies/CDN or user inputs."""
from pathlib import Path
from html import escape as E
import json, hashlib, re, argparse
from urllib.parse import urlencode
HERE=Path(__file__).resolve().parent
COLORS={'datos':'#79e7b4','sistemas':'#ffe38a','monitorizacion':'#82d9fa','analisis_riesgos':'#ffada8'}
HOST='https://fox.ask-jeeves.pro'
def link(h,s,cls=''):
 return '<a href="'+E(h,quote=True)+'"'+(' class="'+E(cls)+'"' if cls else '')+'>'+E(s)+'</a>'
def uid(i):return 'rama-'+i
def dossier(d,t):return HOST+'/noc-formacion.html?'+urlencode({'discipline':d,'theme':t})+'#dossier'
def atlas(code):
 assert re.fullmatch(r'(CRIT|LINUX)-\d{3}',code)
 return HOST+'/ficha-'+code.lower()+'.html'
def xml(s):return E(str(s),quote=True)
def wraps(label,limit=28):
 words=label.split(); lines=['']
 for word in words:
  if len(lines[-1])+len(word)+1>limit and lines[-1]:lines.append(word)
  else:lines[-1]+=(' ' if lines[-1] else '')+word
 return lines
def build(base,hardware,guide,out):
 out.mkdir(exist_ok=True,parents=True)
 b=json.loads(base.read_text());h=json.loads(hardware.read_text())
 assert h['baseMapSha256']==hashlib.sha256(base.read_bytes()).hexdigest()
 assert b['layout']==h['layout']
 h['status']='editorial-extension';h['schema']='fox.catedra-hardware.v1'
 h.pop('scope',None)
 h['scope']='Capa formativa de hardware; no equivale a incidencias reales ni añade fichas Atlas. Lectura, ensayo de laboratorio autorizado y reversible; sin inferencias sobre personas.'
 data={'schema':'fox.catedra-navigation.v2','layout':b['layout'],'principle':b['principle'],'accessibility':b['accessibility'],'commonObligations':b['commonObligations'],'stepLabels':b['stepLabels'],'sourceSha256':b['sourceSha256'],'baseMapSha256':h['baseMapSha256'],'hardwareSources':h['sources'],'hardwareScope':h['scope'],'disciplines':[]}
 lookup={}
 for d,hd in zip(b['disciplines'],h['disciplines']):
  assert d['id']==hd['id'] and d['complement']==hd['complement']
  row={k:v for k,v in d.items() if k!='branches'}
  row['branches']=[dict(t,layer='fundamentos') for t in d['branches']]
  row['branches'] += [dict(t,layer='hardware') for t in hd['branches']]
  data['disciplines'].append(row)
  for t in row['branches']:
   assert re.fullmatch('[a-z0-9-]+',t['id']) and t['id'] not in lookup
   lookup[t['id']]=(row,t)
 assert len(lookup)==48
 # Bidirectional, labelled links. Existing readings remain educational associations.
 adj={k:{} for k in lookup}
 def connect(a,c,kind):
  assert a in lookup and c in lookup and a!=c
  adj[a][c]=kind;adj[c][a]=kind
 for i,(d,t) in lookup.items():
  if t['layer']=='fundamentos':
   for x in t['crossReadings']:connect(i,x,'Lectura transversal')
  else:
   connect(i,t['anchor'],'Fundamento asociado');connect(i,t['crossReading'],'Disciplina complementaria')
 data['connections']=[{'from':i,'to':j,'kind':kind} for i,a in adj.items() for j,kind in a.items() if i<j]
 assert len({x['from']+'|'+x['to'] for x in data['connections']})==len(data['connections'])
 assert len({s['id'] for d,t in lookup.values() if t['layer']=='fundamentos' for s in t['steps']})==144
 assert len({s[k] for d,t in lookup.values() if t['layer']=='fundamentos' for s in t['steps'] for k in ('alert','maintenance')})==288
 assert all(not t['atlasBindings'] for d,t in lookup.values() if t['layer']=='hardware')
 (out/'mapa.json').write_text(json.dumps(data,ensure_ascii=False,separators=(',',':'))+'\n')
 # No external CSS or JS; all nodes directly navigable. Overview renders axes; local graph renders explicit per-branch connections.
 css=""":root{color-scheme:dark;--ink:#e9f2f6;--muted:#b3c6d0;--line:#395466;--bg:#0b141e;--panel:#132330;--accent:#8ce8fb}*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);font:16px/1.55 system-ui,sans-serif}main{max-width:105rem;margin:auto;padding:clamp(1rem,3vw,2.5rem)}h1{font-size:clamp(2rem,4vw,3.2rem);line-height:1.12;margin:.4rem 0}h2,h3{line-height:1.2}a{color:var(--accent);text-underline-offset:3px}a:focus-visible,summary:focus-visible{outline:3px solid white;outline-offset:3px}.eyebrow{font:700 .85rem ui-monospace,monospace;letter-spacing:.08em;color:var(--accent)}.muted{color:var(--muted)}.nav{display:flex;gap:.7rem;flex-wrap:wrap}.pill{border:1px solid var(--line);border-radius:2rem;padding:.2rem .65rem;text-decoration:none}.compass{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));grid-template-rows:auto auto auto;align-items:center;gap:1rem;position:relative;isolation:isolate;margin:2rem 0}.axes{position:absolute;inset:0;width:100%;height:100%;z-index:-1}.hub{grid-area:2/2;text-align:center;border:2px solid #8ce8fb;border-radius:1rem;background:#172e3e;padding:1.4rem}.hub strong{font-size:1.4rem}.d{padding:1rem;border:1px solid var(--color);border-left:5px solid var(--color);background:var(--panel);border-radius:.7rem;min-width:0}.d h2{color:var(--color);font-size:1.25rem}.d0{grid-area:1/2}.d1{grid-area:2/3}.d2{grid-area:3/2}.d3{grid-area:2/1}.d ul{padding-left:1.15rem;margin:.65rem 0}.d a{color:var(--ink)}summary{cursor:pointer;color:var(--color);font-weight:700;padding:.35rem 0}summary::marker{color:var(--color)}.branch{border:1px solid var(--color);border-left:5px solid var(--color);background:var(--panel);border-radius:.7rem;margin:1rem 0;padding:1rem;scroll-margin-top:1rem}.branch:target{outline:3px solid var(--color)}.branch h2{color:var(--color)}.branch:not(:target)>.body{display:none}.branch:target>.body{display:block}.branch:not(:target){padding:.65rem .9rem}.branch:not(:target) h2{font-size:1rem;margin:.25rem}.branch h2 a{color:inherit}.cards{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:.75rem}.card{border:1px solid var(--line);background:#0e1c28;padding:.8rem;border-radius:.4rem}.card h3{font-size:1rem;margin:.2rem 0 .5rem;color:var(--color)}.card p{margin:.25rem 0}.graph{width:100%;height:auto;border:1px solid var(--line);background:#0b1722;border-radius:.5rem}.graph a:hover rect,.graph a:focus rect{stroke:white;stroke-width:3px}.graph text{font-family:system-ui,sans-serif;fill:var(--ink);font-size:15px}.graph .small{font-size:12px;fill:#b3c6d0}.connections{display:flex;flex-wrap:wrap;gap:.5rem}.connections a{border:1px solid var(--line);padding:.35rem .65rem;border-radius:1rem}.stage{margin-top:1.2rem}.note{border-left:4px solid #ffe38a;padding:.5rem 1rem;background:#202b31}footer{margin:2rem 0;border-top:1px solid var(--line);padding-top:1rem}@media(max-width:900px){.compass{display:flex;flex-direction:column;align-items:stretch}.hub{order:-1}.axes{display:none}.cards{grid-template-columns:1fr}.graph{display:none}}@media print{body{background:white;color:black}.d,.branch,.card,.hub{background:white;color:black;box-shadow:none}.branch>.body{display:block!important}.axes,.graph,.nav{display:none}}"""
 title='FOX · Cátedra — navegador del mapa'
 body=['<!doctype html><html lang="es"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="referrer" content="no-referrer"><title>'+title+'</title><style>'+css+'</style></head><body><main id="inicio"><p class="eyebrow">OPENMINDS / 1WISE · FOX CÁTEDRA · MAPA NAVEGABLE</p><h1>'+title+'</h1><p class="muted">Edición 2 · Fundamentos y hardware · 4 disciplinas · 48 ramas · 144 itinerarios Atlas y 24 ramas hardware sin fichas asignadas.</p><nav class="nav">'+link('guia.html','Guía completa','pill')+link('mapa.json','JSON del plano','pill')+link('#mapa','Mapa cardinal','pill')+link('#ramas','Índice de ramas','pill')+link(HOST+'/taller-rag.html','Taller RAG','pill')+'</nav><p class="note">'+E(data['principle'])+' '+E(h['scope'])+'</p>']
 body.append('<section id="mapa"><h2>Las cuatro orientaciones</h2><p class="muted">Elige una rama. El mapa local muestra sus conexiones directas y permite navegar de una a otra. En pantallas pequeñas dispones del mismo recorrido como enlaces.</p><div class="compass"><svg class="axes" viewBox="0 0 1000 1000" preserveAspectRatio="none" aria-hidden="true"><g fill="none" stroke-width="2.7"><path d="M500 500V150" stroke="#79e7b4"/><path d="M500 500H850" stroke="#ffe38a"/><path d="M500 500V850" stroke="#82d9fa"/><path d="M500 500H150" stroke="#ffada8"/></g></svg><div class="hub"><strong>FOX · CÁTEDRA</strong><div class="muted">Observar · contrastar · defender</div><p>Datos ↕ Monitorización<br>Sistemas ↔ Riesgos</p>'+link('guia.html','Abrir guía completa')+'</div>')
 for i,d in enumerate(data['disciplines']):
  body.append(f'<article class="d d{i}" style="--color:{COLORS[d["id"]]}"><h2>{["N","E","S","O"][i]} · {E(d["label"])}</h2>')
  for layer,lab in [('fundamentos','Fundamentos'),('hardware','Hardware')]:
   body.append('<details'+(' open' if layer=='fundamentos' else '')+'><summary>'+lab+' · 6 ramas</summary><ul>')
   for t in d['branches']:
    if t['layer']==layer:body.append('<li>'+link('#'+uid(t['id']),t['label'])+'</li>')
   body.append('</ul></details>')
  body.append('</article>')
 body.append('</div></section><section id="ramas"><h2>Ramas y conexiones</h2><p class="muted">Selecciona un encabezado para abrir su ficha de navegación. Sin conexiones inventadas a incidencias ni rutas de juego.</p>')
 def graph(i):
  d,t=lookup[i];neighbors=list(adj[i]);n=len(neighbors)
  # Fit cards into left/right columns with fixed width; central node visually connected.
  left=(n+1)//2;right=n-left;height=max(240,126*max(left,right)+30);cy=height/2;cx=480
  pos=[]
  for ix,j in enumerate(neighbors):
   side=0 if ix<left else 1
   index=ix if side==0 else ix-left
   count=left if side==0 else right
   x=12 if side==0 else 650
   y=(height-(count*112+(count-1)*14))/2+index*126
   pos.append((j,x,y))
  svg=[f'<svg role="img" aria-label="Conexiones de {xml(t["label"])}" class="graph" viewBox="0 0 960 {height}"><title>{xml(t["label"])}</title>']
  for j,x,y in pos:
   nd,nt=lookup[j];endx=x+298 if x<cx else x;endy=y+56
   svg.append(f'<path d="M{cx} {cy} C{(cx+endx)/2} {cy} {(cx+endx)/2} {endy} {endx} {endy}" fill="none" stroke="{COLORS[nd["id"]]}" stroke-width="2.2"><title>{xml(adj[i][j])}</title></path>')
  def label(x,y,w,h,label,color,href=None,sub=''):
   out=[]
   if href:out.append(f'<a href="{href}" tabindex="0"><title>{xml(label)}</title>')
   out.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="10" fill="#172b39" stroke="{color}" stroke-width="2"/>')
   lines=wraps(label,27 if w>=300 else 24)
   for index,line in enumerate(lines[:4]):out.append(f'<text x="{x+12}" y="{y+23+index*18}">{xml(line)}</text>')
   if sub:out.append(f'<text class="small" x="{x+12}" y="{y+h-10}">{xml(sub)}</text>')
   if href:out.append('</a>')
   return ''.join(out)
  svg.append(label(330,cy-57,300,114,t['label'],COLORS[d['id']],sub='Rama actual'))
  for j,x,y in pos:
   nd,nt=lookup[j];svg.append(label(x,y,298,112,nt['label'],COLORS[nd['id']],href='#'+uid(j),sub='Hardware' if nt['layer']=='hardware' else nd['label']))
  if not neighbors:svg.append('<text x="18" y="30">Sin conexiones directas adicionales</text>')
  svg.append('</svg>')
  return ''.join(svg)
 for i,(d,t) in lookup.items():
  color=COLORS[d['id']];layer=t['layer'];body.append(f'<article class="branch" id="{uid(i)}" style="--color:{color}"><h2>{link("#"+uid(i),d["label"]+" · "+t["label"])}</h2><div class="body"><p class="eyebrow">{E(layer.upper())}</p><div class="nav">{link("#mapa","← Mapa general","pill")}{link("guia.html#"+(uid(i) if layer=="hardware" else "theme-"+d["id"]+"-"+i),"Guía completa","pill")}</div><div class="cards">')
  for label,key in [('Obligación de aprendizaje','obligation'),('Evidencia de la práctica','evidence')] if layer=='hardware' else [('Obligación de aprendizaje','obligation'),('Tendencia que potenciar','tendency'),('Práctica complementaria','complementaryPractice'),('Pregunta documental','question')]:
   body.append('<section class="card"><h3>'+label+'</h3><p>'+E(t[key])+'</p></section>')
  body.append('</div><h3>Conexiones directas</h3>'+graph(i)+'<ul class="connections">')
  for j,kind in adj[i].items():
   nd,nt=lookup[j];body.append('<li>'+link('#'+uid(j),nd['label']+' · '+nt['label'])+' <small>('+E(kind)+')</small></li>')
  body.append('</ul>')
  if layer=='fundamentos':
   body.append('<h3>Itinerarios Atlas</h3><p>'+link(dossier(d['id'],i),'Dossier vivo')+'</p><ol>')
   for s in t['steps']:body.append('<li>'+E(data['stepLabels'][s['step']])+' · '+link(atlas(s['alert']),s['alert'])+' · '+link(atlas(s['maintenance']),s['maintenance'])+'</li>')
   body.append('</ol>')
  else:body.append('<p class="note">Nueva rama hardware. Sin fichas Atlas asignadas; se usa el método común y documentación primaria de la guía.</p>')
  body.append('</div></article>')
 body.append('</section><footer><p>'+E(data['accessibility'])+'</p><p>'+link('guia.html','Guía completa')+' · '+link('mapa.json','JSON')+' · '+link('#inicio','Inicio')+' · '+link('https://github.com/1wise/fox.malapinta.es/tree/main/docs/formacion','Git')+'</p></footer></main></body></html>')
 (out/'index.html').write_text(''.join(body))
 # Full edition preserves the approved original full guide and appends hardware material.
 g=guide.read_text();assert '</main></body></html>' in g
 g=g.replace('EDICIÓN 1 · 31 DICIEMBRE 2026','EDICIÓN 2 · 31 DICIEMBRE 2026').replace('Mapa mental formativo · edición 1','Mapa mental formativo · edición 2').replace('<nav class="nav" aria-label="Navegación">','<nav class="nav" aria-label="Navegación">'+link('index.html','Mapa navegable')+link('#hardware','Hardware')+link('mapa.json','JSON') )
 extended=['<section id="hardware"><h2>06 · Hardware: 24 ramas complementarias</h2><p>'+E(h['scope'])+'</p><p>Las especificaciones nominales, tolerancias y límites dependen del componente; no son equivalentes a magnitudes dinámicas observadas. Registrar unidad, instrumento, condiciones, intervalo, línea base, dato ausente y procedencia; no inferir intrusión de un sensor o contador aislado. Intervenir sólo en equipos autorizados y con criterio de reversión.</p>']
 for d in data['disciplines']:
  extended.append('<section class="discipline" style="--color:'+COLORS[d['id']]+'"><h2>'+E(d['label'])+' · hardware</h2>')
  for t in d['branches']:
   if t['layer']!='hardware':continue
   x=lookup[t['crossReading']]
   extended.append('<article class="theme" id="'+uid(t['id'])+'"><h3>'+E(t['label'])+'</h3><p><b>Obligación:</b> '+E(t['obligation'])+'</p><p><b>Evidencia y práctica:</b> '+E(t['evidence'])+'</p><p><b>Fundamento:</b> '+link('#theme-'+d['id']+'-'+t['anchor'],lookup[t['anchor']][1]['label'])+' · <b>Complemento:</b> '+link('#theme-'+x[0]['id']+'-'+t['crossReading'],x[1]['label'])+' · '+link('index.html#'+uid(t['id']),'Ver conexiones')+'</p></article>')
  extended.append('</section>')
 extended.append('<h3>Fuentes primarias de la capa hardware</h3><ul>'+''.join('<li>'+link(x['url'],x['label'])+'</li>' for x in h['sources'])+'</ul><p>Las fuentes se enlazan con atribución; cada una conserva sus derechos. Las 288 fichas del Atlas original no se reasignan.</p>'+link('index.html','Volver al mapa navegable')+'</section>')
 g=g.replace('</main></body></html>',''.join(extended)+'</main></body></html>')
 (out/'guia.html').write_text(g)
 guidehash=hashlib.sha256(guide.read_bytes()).hexdigest()
 meta={'schema':'fox.catedra.web.v2','counts':{'disciplines':4,'fundamentals':24,'hardware':24,'atlasItineraries':144,'atlasReferences':288,'connections':len(data['connections'])},'sourceGuideSha256':guidehash,'sources':{'base':hashlib.sha256(base.read_bytes()).hexdigest(),'hardware':hashlib.sha256(hardware.read_bytes()).hexdigest()}}
 (out/'edicion.json').write_text(json.dumps(meta,ensure_ascii=False,indent=2)+'\n')
 (out/'SHA256SUMS').write_text(''.join(hashlib.sha256((out/f).read_bytes()).hexdigest()+'  '+f+'\n' for f in ['index.html','guia.html','mapa.json','edicion.json']))
 return meta
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--base',type=Path,required=True);p.add_argument('--hardware',type=Path,required=True);p.add_argument('--guide',type=Path,required=True);p.add_argument('--out',type=Path,required=True)
 a=p.parse_args();print(json.dumps(build(a.base,a.hardware,a.guide,a.out),ensure_ascii=False))
