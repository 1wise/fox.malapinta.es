#!/usr/bin/env python3
"""Generate a no-JS, server-renderable prototype from the reviewed XML registry."""
from pathlib import Path
from collections import Counter
import hashlib, json, html, shutil, xml.etree.ElementTree as E
BASE=Path(__file__).parent
DIST=BASE/'dist'
DIST.mkdir(exist_ok=True)
for asset in (BASE/'assets').iterdir():
    if asset.is_file(): shutil.copy2(asset,DIST/asset.name)
raw=(BASE/'data/fuentes.xml').read_bytes()
root=E.fromstring(raw)
assert root.get('productionEnabled')=='false'
assert root.get('registryVersion')=='0.4'
region={'world':'Internacional / global','europe':'Europa','americas':'Américas','africa':'África','arab':'Región árabe','asia-central':'Asia Central','asia-pacific':'Asia-Pacífico'}
lang={'ar':'Árabe','ca':'Catalán','en':'Inglés','es':'Castellano','fr':'Francés','ja':'Japonés','pt':'Portugués','ru':'Ruso','kk':'Kazajo'}
state={'discovery':'Por verificar','permission-pending':'Permiso pendiente','pilot-candidate':'Candidata a piloto'}
access={'pending':'Pendiente','documented-feed':'Feed documentado','documented-api':'API documentada','documented-format':'Formato CSAF documentado'}
rights={'unverified':'Sin verificar','conditional':'Condicional','written-permission-required':'Permiso escrito','no-derivatives':'Sin derivados'}
kind={'directory':'Directorio','national-cert':'CERT / nacional','regional-cert':'CERT / regional','vendor':'Fabricante','hardware':'Silicio / firmware','education':'Formación','project':'Proyecto libre'}
esc=lambda v:html.escape(str(v),quote=True)
def txt(e,k):return (e.findtext(k) or '').strip()
def link(url,label,cls=''):return '<a class="'+esc(cls)+'" href="'+esc(url)+'">'+esc(label)+'</a>'
def chip(t,c=''):return '<span class="pill '+esc(c)+'">'+esc(t)+'</span>'
def detail_file(s):return 'source-'+s['id']+'.html'
records=[]
for elem in root.findall('source'):
    a,r=elem.find('access'),elem.find('rights')
    assert a is not None and r is not None
    d={**elem.attrib,'publisher':txt(elem,'publisher'),'home':txt(elem,'home'),'channels':[{'type':c.get('type'),'url':(c.text or '').strip()} for c in elem.findall('channel')], 'access':dict(a.attrib),'rights':dict(r.attrib),'note':txt(elem,'note') or None,'enabled':False}
    assert all(d.get(k) for k in ('id','publisher','region','country','lang','kind','state','home'))
    assert d['home'].startswith('https://')
    records.append(d)
assert len(records)==31 and len(set(x['id'] for x in records))==31
taxonomy=json.loads((BASE/'data/tags.json').read_text())
labels=taxonomy['labels']
subscriptions=json.loads((BASE/'data/suscripciones.json').read_text())
subby={x['sourceId']:x for x in subscriptions['sources']}
assert set(subby)=={r['id'] for r in records}
for r in records: r['subscription']=subby[r['id']]
SUB=sum(bool(r['subscription']['channels']) for r in records)
EMAIL=sum(any(c['kind']=='email' for c in r['subscription']['channels']) for r in records)
RSS=sum(any(c['kind']=='rss' for c in r['subscription']['channels']) for r in records)

assert set(taxonomy['sourceAdditions']) <= {r['id'] for r in records}
for r in records:
    tags=taxonomy['kindDefaults'][r['kind']]+taxonomy['sourceAdditions'].get(r['id'],[])
    ch={'documented-feed':'rss','documented-api':'api'}.get(r['access']['status'])
    if ch: tags=tags+[ch]
    if any(c['type']=='rss' for c in r['channels']): tags=tags+['rss']
    assert set(tags)<=set(labels)
    r['tags']=list(dict.fromkeys(tags))
T=Counter(t for r in records for t in r['tags'])
disciplines=('datos','sistemas','monitorizacion','riesgos')
def taglinks(r):
    return ' '.join(link('tag-'+t+'.html',labels[t],'tag-mini') for t in r['tags'])
def cloud():
    items=sorted(T,key=lambda t:(-T[t],labels[t].casefold()))
    return '<div class="tag-cloud">'+''.join('<a style="font-size:'+str(round(0.98+0.85*T[t]/max(T.values()),2))+'rem" href="tag-'+t+'.html">'+esc(labels[t])+' <small>'+str(T[t])+'</small></a>' for t in items)+'</div>'
def discipline_links():
    return '<div class="disciplines">'+''.join('<a href="tag-'+t+'.html" class="discipline '+t+'"><strong>'+esc(labels[t])+'</strong><span>'+str(T[t])+' fuentes</span></a>' for t in disciplines)+'</div>' 
R=Counter(x['region'] for x in records)
L=Counter(x['lang'] for x in records)
S=Counter(x['state'] for x in records)
A=Counter(x['access']['status'] for x in records)
W=Counter(x['rights']['status'] for x in records)
N=len(records)
documented=sum(v for k,v in A.items() if k.startswith('documented-'))
stamp='29 DIC 2026 · REGISTRO v0.4'
sha=hashlib.sha256(raw).hexdigest()
GIT='https://github.com/1wise/fox.malapinta.es/blob/edicion/fox-crawler-preliminar/Avatar/crawler/out/2026-12-29-noc-0.1.4-review/data/fuentes.xml'
nav=[('index.html','Consola'),('crawler.html','Mandos'),('informe.html','Informe'),('genericos.html','Atlas'),('tags.html','Etiquetas'),('sources.html','Directorio'),('suscripciones.html','Suscripciones'),('hardware.html','Silicio'),('permissions.html','Permisos'),('workflow.html','Flujo editorial'),('terminal.html','Links / texto')]
def page(title,active,content,eyebrow='FOX // DOCUMENTACIÓN'):
    nav_html=''.join('<li><a href="'+href+'"'+(' aria-current="page"' if active==href else '')+'>'+esc(label)+'</a></li>' for href,label in nav)
    return f'''<!doctype html>
<html lang="es"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="robots" content="noindex,nofollow"><title>{esc(title)} | FOX Ask-Jeeves NOC</title>
<link rel="icon" href="fox.svg" type="image/svg+xml"><link rel="stylesheet" href="noc.css"></head>
<body><a href="#main" class="skip">Saltar al contenido</a>
<header><div class="topbar"><a class="brand" href="index.html"><img src="fox.svg" alt="Fox Malapinta"><div><strong>FOX // ASK-JEEVES</strong><span>DOCUMENTAL NOC · 16 BIT</span></div></a><span class="flag">■ OFFLINE · PREVIEW</span></div><ul class="nav" aria-label="Navegación">{nav_html}</ul></header>
<main id="main" class="shell"><p class="eyebrow">{esc(eyebrow)}</p><h1>{esc(title)}</h1>{content}</main>
<footer>FOX MALAPINTA / OPENMINDS · {esc(stamp)} · <a href="terminal.html">Vista Links</a> · <a href="fuentes.xml">XML</a> · <a href="{GIT}">Procedencia</a><br>Prototipo visual independiente. Sin recogida activa, sin telemetría y sin aval institucional.</footer>
</body></html>'''
def put(name,body): (DIST/name).write_text(body,encoding='utf-8')
def panel(title,body,tag=''):
    return f'<section class="panel"><div class="panel-head"><h2>{esc(title)}</h2><span class="small">{esc(tag)}</span></div>{body}</section>'
def subscription_detail(s):
    sub=s['subscription']
    if not sub['channels']:
        status='Canal documentado, ruta de alta pendiente' if sub['status']=='documented-pending' else 'Sin canal verificado'
        return '<p>'+chip(status,'amber')+'</p><p>'+esc(sub['note'])+'</p>'+link(sub['evidence'],'Consultar fuente oficial')
    return '<ul class="links">'+''.join('<li>'+chip('CORREO' if c['kind']=='email' else 'RSS','cyan')+' '+link(c['url'],c['scope'])+' · '+link(c['evidence'],'Evidencia')+'</li>' for c in sub['channels'])+'</ul>'
def source_card(s):
    a=s['access']['status'];r=s['rights']['status']; st=s['state']
    return f'''<li class="source"><div><h3>{link(detail_file(s),s['publisher'])}</h3><p>{esc(s['country'])} / {esc(region[s['region']])} · {esc(kind[s['kind']])}</p><div class="meta">{chip(s['lang'].upper(),'cyan')}{chip(state[st],'amber' if st!='discovery' else '')}</div><div class="source-tags">{taglinks(s)}</div></div><div class="status">{chip(access[a],'green' if a.startswith('documented-') else 'amber')}{chip(rights[r],'violet' if r=='conditional' else 'amber' if r in ('written-permission-required','no-derivatives') else '')}<span class="small">Rastreo: NO</span></div></li>'''
def links(items,active=None):
    return '<ul class="links">'+''.join('<li>'+link(h,label,'current' if h==active else '')+'</li>' for label,h in items)+'</ul>'
def region_links(active=None):
    return links([(f'{region[k]} · {R[k]}',f'region-{k}.html') for k in region if R[k]],active)
def lang_links(active=None):
    return links([(f'{lang.get(k,k)} · {L[k]}',f'lang-{k}.html') for k in sorted(L)],active)
def state_links(active=None):
    return links([(f'{state[k]} · {S[k]}',f'state-{k}.html') for k in state if S[k]],active)
def stat(n,label,color,sub):
    return f'<div class="stat"><span class="tag">{esc(label)}</span><strong class="num {esc(color)}">{n:02d}</strong><span class="small">{esc(sub)}</span></div>'
def list_sources(items):return '<ul class="cards">'+''.join(source_card(s) for s in items)+'</ul>'
coverage='<ul class="coverage">'+''.join(f'<li><a href="region-{k}.html"><span>{esc(region[k])}</span><span class="bar-track" aria-hidden="true"><span class="bar" style="width:{R[k]/max(R.values())*100:.1f}%"></span></span><span class="bar-num">{R[k]:02d}</span></a></li>' for k in region if R[k])+'</ul>'
gate='<ul class="state-list"><li><span>Registro XML</span><strong class="good">VALIDADO</strong></li><li><span>Habilitación de orígenes</span><strong>0 / '+str(N)+'</strong></li><li><span>Captura de documentos</span><strong>NO INICIADA</strong></li><li><span>Exportación institucional</span><strong>BLOQUEADA</strong></li></ul><p class="small" style="margin-top:14px">El estado corresponde al registro de trabajo, no a sondas ni a una monitorización de la red.</p>'
flow='<ol class="flows"><li><strong>01 / FUENTES</strong>Directorio y original</li><li class="block"><strong>02 / PERMISOS</strong>Acceso y uso</li><li><strong>03 / COT EJO</strong>Propuestas y revisión</li><li><strong>04 / CORE</strong>Entrega autorizada</li></ol>'.replace('COT EJO','COTEJO')
controls = [('Planificar piloto','crawler.html#plan'),('Iniciar / ejecutar','crawler.html#inicio'),('Pausar','crawler.html#pausa'),('Reanudar','crawler.html#reanudar'),('Bitácora','crawler.html#bitacora'),('Generar / leer informe','informe.html')]
overview=panel('Mandos del crawler', '<p>Consola de operación · Camelot sin conectar. Selecciona una operación para consultar su comando real y su efecto.</p>'+links(controls),'OFFLINE')+panel('Suscripciones oficiales',f'<p>{SUB} de {N} fuentes con canal documentado; {N-SUB} pendientes de verificar.</p>'+links([('Abrir directorio de suscripciones','suscripciones.html')]),'RECEPCIÓN VOLUNTARIA')+panel('Disciplinas formativas',discipline_links(),'4 EJES')+panel('Nube de etiquetas',cloud()+'<p class="small">Tamaño proporcional al número de fuentes etiquetadas; no representa frecuencia de alertas.</p>','REGISTRO v0.4')
home=f'''<p class="intro">Centro documental mundial para prevención, mantenimiento libre y formación. Una consola de orientación editorial, no un sistema de vigilancia de terceros.</p>
<div class="notice"><strong>ESTADO / SIN RASTREO</strong> · Directorio v0.4 revisado. Las fuentes son candidatas; las condiciones y cada uso requieren validación. No hay alertas en vivo.</div>
<div class="stats">{stat(N,'FUENTES','cyan','29 previas + 2 de bases de datos')}{stat(len(R),'REGIONES','green','Cobertura inicial')}{stat(documented,'CANALES','amber','Documentados; no activos')}{stat(0,'RASTREOS','red','Producción deshabilitada')}</div>
{overview}
<div class="dashboard"><div>{panel('Cobertura mundial',coverage,'FUENTES / REGIÓN')}{panel('Circuito editorial',flow,'04 ETAPAS')}{panel('Entorno OpenMinds',links([('Guild','https://fox.malapinta.es/'),('AlaWise','https://www.alawise.es/'),('Ask-Jeeves','https://ask-jeeves.pro/'),('Código y revisión',GIT)]),'SERVICIOS RELACIONADOS')}</div>
<div>{panel('Estado del circuito',gate,'CONTROL')+panel('Silicio y firmware',list_sources([s for s in records if s['kind']=='hardware']),'INTEL / AMD / ARM')}{panel('Candidatas a piloto',list_sources([s for s in records if s['state']=='pilot-candidate']),'NO ACTIVADAS')}{panel('Acceso compatible con terminal','<p>Todos los enlaces y las vistas filtradas son HTML estático. No dependen de JavaScript.</p>'+links([('Abrir Links / texto','terminal.html'),('Directorio XML','fuentes.xml'),('Descargar JSON','fuentes.json')]),'HTML / UTF-8')}</div></div>'''
put('index.html',page('Centro de operaciones documentales','index.html',home,'FOX // NOC DOCUMENTAL'))
def directory(name,items,active,description):
    body=f'<p class="intro">{esc(description)}</p><div class="dirgrid"><div><div class="panel-head"><h2>{len(items)} fuentes candidatas</h2>{link("sources.html","Ver todas")}</div>{list_sources(items)}</div><aside>{panel("Regiones",region_links(active))}{panel("Lengua original",lang_links(active))}{panel("Estado editorial",state_links(active))}{panel("Etiquetas",cloud())}{panel("Intercambio",links([("XML","fuentes.xml"),("JSON","fuentes.json"),("Texto","terminal.html")]))}</aside></div>'
    put(active,page(name,'hardware.html' if active=='hardware.html' else 'tags.html' if active.startswith('tag-') else 'sources.html',body,'FOX // DIRECTORIO'))
directory('Directorio de fuentes',records,'sources.html','31 fuentes candidatas. Selecciona una región, idioma o estado. Ninguna fuente está habilitada.')
directory('Silicio y firmware',[s for s in records if s['kind']=='hardware'],'hardware.html','Fuentes oficiales de Intel, AMD y Arm para mantenimiento y actualización defensiva. Las tres permanecen sin rastreo.')
put('tags.html',page('Etiquetas y disciplinas','tags.html','<p class="intro">Clasificación editorial ampliable por fuente. Las etiquetas describen áreas de consulta, no CVEs observados ni actividad de sistemas. Una fuente puede pertenecer a varias disciplinas.</p>'+panel('Cuatro disciplinas',discipline_links())+panel('Nube documental',cloud())+panel('Taxonomía abierta','<p>Las etiquetas se definen en un JSON versionado. Añadir términos no habilita rastreo.</p>'+links([('Taxonomía JSON','tags.json'),('Registro completo','fuentes.json')])),'FOX // TAXONOMÍA'))
for tag,n in T.items():
    directory(labels[tag],[r for r in records if tag in r['tags']],f'tag-{tag}.html','Filtro editorial por etiqueta. El recuento corresponde a fuentes, no a alertas recogidas.')
for key in region:
    if R[key]:directory(region[key],[s for s in records if s['region']==key],f'region-{key}.html','Vista filtrada por región. Cobertura documental, no incidentes ni vigilancia.')
for key in L:directory('Lengua · '+lang.get(key,key),[s for s in records if s['lang']==key],f'lang-{key}.html','Vista por lengua indicada en el registro; no exige traducción.')
for key in S:directory(state[key],[s for s in records if s['state']==key],f'state-{key}.html','Clasificación editorial. No concede derecho de rastreo ni reutilización.')
def field(label,value):return '<dt>'+esc(label)+'</dt><dd>'+value+'</dd>'
for s in records:
    a=s['access'];r=s['rights']
    origins=field('Entidad',esc(s['publisher']))+field('ID',esc(s['id']))+field('País / región',esc(s['country']+' / '+region[s['region']]))+field('Lengua declarada',esc(lang.get(s['lang'],s['lang'])))+field('Tipo documental',esc(kind[s['kind']]))+field('Portal o página oficial',link(s['home'],s['home']))
    if s['channels']:origins+=field('Canales documentados / candidatos','<ul>'+''.join('<li>'+esc(c['type'])+': '+link(c['url'],c['url'])+'</li>' for c in s['channels'])+'</ul>')
    perm=field('Estado de acceso',chip(access[a['status']],'green' if a['status'].startswith('documented-') else 'amber'))+field('Evidencia acceso',link(a['evidence'],a['evidence']) if a.get('evidence') else 'Pendiente')+field('Derechos',chip(rights[r['status']],'amber'))+field('Licencia declarada',esc(r.get('licence','No verificada')))+field('Evidencia de derechos',link(r['evidence'],r['evidence']) if r.get('evidence') else 'Pendiente')+field('Rastreo de producción',chip('DESHABILITADO','red'))+field('Estado editorial',esc(state[s['state']]))
    body=f'<a class="back" href="sources.html">Volver al directorio</a><div class="notice"><strong>NO HABILITADA</strong> · La existencia de un canal público no autoriza automáticamente los usos posteriores.</div><div class="detail">{panel("Identidad y origen","<dl>"+origins+"</dl>")}{panel("Acceso y derechos","<dl>"+perm+"</dl>")}</div>'
    body+=panel('Suscripción voluntaria',subscription_detail(s),'NO ES AUTORIZACIÓN DE RASTREO')
    body+=panel('Etiquetas y disciplinas',taglinks(s))
    if s['note']:body+=panel('Nota editorial','<p>'+esc(s['note'])+'</p>')
    body+=panel('Acciones disponibles',links([('Consultar el portal oficial',s['home']),('Volver al directorio','sources.html'),('Registro XML','fuentes.xml')])+'<p class="small" style="margin-top:12px">No existe un botón de activación. La autorización será gestionada en el futuro Core editorial.</p>')
    put(detail_file(s),page(s['publisher'],'sources.html',body,'FOX // FICHA DOCUMENTAL'))
subpage='<p class="intro">Canales de recepción voluntaria: correo, newsletter y RSS. El alta se realiza en el servicio oficial, no aquí. No se han probado entregas ni activado fuentes. Recibir información no autoriza su redistribución ni indexación.</p>'+ '<div class="stats">'+stat(SUB,'CON CANAL','green','Personas, no rastreo')+stat(EMAIL,'CORREO','cyan','Incluye altas con cuenta')+stat(RSS,'RSS','cyan','Puede solaparse con correo')+stat(N-SUB,'PENDIENTES','amber','Sin alta verificada')+'</div>'
for x in sorted(records,key=lambda r:(not bool(r['subscription']['channels']),r['publisher'].casefold())):
    subpage+=panel(x['publisher'],subscription_detail(x)+'<p>'+link(detail_file(x),'Ficha documental')+'</p>',x['subscription']['status'])
subpage+=panel('Registro ampliable',links([('Descargar suscripciones JSON','suscripciones.json')]))
put('suscripciones.html',page('Suscripciones oficiales','suscripciones.html',subpage,'FOX // RECEPCIÓN VOLUNTARIA'))
put('suscripciones.json',json.dumps(subscriptions,ensure_ascii=False,indent=2)+'\n')
permstats='<div class="stats">'+stat(S.get('permission-pending',0),'SOLICITUDES','amber','Por preparar / confirmar')+stat(W.get('conditional',0),'CONDICIONALES','cyan','Licencia y alcance por pieza')+stat(W.get('unverified',0),'SIN VERIFICAR','amber','Revisión documental')+stat(0,'AUTORIZADAS','red','Ninguna activación')+'</div>'
perms='<p class="intro">Separación estricta entre acceso automatizado y derechos de uso. Una autorización de lectura no es un permiso de reproducción, indexación, traducción ni redistribución.</p>'+permstats+panel('Fuentes con solicitud específica pendiente',list_sources([s for s in records if s['state']=='permission-pending']))+panel('Fuentes con licencia o restricción declarada',list_sources([s for s in records if s['rights']['status']!='unverified']))+panel('Operaciones que se resuelven por separado','<ul><li>Acceso automatizado: canal, periodicidad, alcance, identificación.</li><li>Consulta y enlace.</li><li>Reproducción e indexación RAG privada.</li><li>Traducción y adaptación.</li><li>Redistribución, paquetes offline y federación.</li><li>Corrección, revocación y retirada.</li></ul><p>Ninguna solicitud se envía desde esta maqueta. Toda aprobación requiere documentación y revisión del responsable.</p>')
put('permissions.html',page('Control de permisos','permissions.html',perms,'FOX // PUERTA EDITORIAL'))
gap_html='<ul>'+''.join('<li><strong>'+esc(g.attrib['region'])+'</strong> · '+esc(g.attrib['note'])+'</li>' for g in root.findall('gap'))+'</ul>'
workflow='<p class="intro">Contrato de integración para el futuro servicio PHP/Twig y Python/FastAPI. Este sitio representa la interfaz y el directorio real, no ejecuta el backend.</p>'+panel('Ruta de una publicación',flow+'<p style="margin-top:15px">Los orígenes deben quedar autorizados antes de recopilar. Se preserva idioma original y procedencia, se separa el hecho de su interpretación y solo se realiza entrega tras revisión.</p>')+panel('Lagunas declaradas',gap_html)+panel('Integridad del registro',f'<p>31 identificadores únicos. Registro original reproducible.</p><pre>FUENTES v0.4\nSHA-256\n{sha}\nPRODUCCIÓN: NO HABILITADA</pre>'+links([('XML original','fuentes.xml'),('JSON derivado','fuentes.json'),('Revisión documental',GIT)]))+panel('Próximas integraciones','<p>Core AlaWise: indexación autorizada, referencias originales y versionado. Modelos locales: propuesta de clasificación y cotejo, nunca aprobación automática. Guild: biblioteca y ficha formativa separadas.</p><p>El diseño es HTML/CSS estático. No hay credenciales ni redirecciones de administración, ingestión, modelos o servicios activos en este Site.</p>')
put('workflow.html',page('Flujo de conocimiento','workflow.html',workflow,'FOX // ASSEMBLER'))
# Unstyled HTML4 text mirror: native Links can navigate every ordinary link without JS or CSS.
terminal_rows=''.join(f'<li><a href="{detail_file(s)}">{esc(s["publisher"])}</a> [{esc(s["country"])}, {esc(s["lang"])}] — {esc(access[s["access"]["status"]])}; {esc(rights[s["rights"]["status"]])}; rastreo NO.</li>' for s in records)
terminal=f'''<!DOCTYPE HTML PUBLIC "-//W3C//DTD HTML 4.01 Transitional//EN" "http://www.w3.org/TR/html4/loose.dtd">
<html lang="es"><head><title>FOX Ask-Jeeves / Consola Links</title><meta http-equiv="Content-Type" content="text/html; charset=utf-8"><meta name="robots" content="noindex,nofollow"></head>
<body><h1>FOX // ASK-JEEVES NOC</h1><pre>+------------------------------------------+
| DOCUMENTAL v0.4         RASTREO: NO      |
| FUENTES: 31   HABILITADAS: 00             |
| MODO: PROTOTIPO / SIN RED                 |
+------------------------------------------+</pre>
<p><a href="index.html">Consola gráfica</a> | <a href="sources.html">Directorio</a> | <a href="suscripciones.html">Suscripciones</a> | <a href="crawler.html">Mandos</a> | <a href="informe.html">Informe</a> | <a href="genericos.html">Atlas</a> | <a href="tags.html">Etiquetas</a> | <a href="hardware.html">Silicio</a> | <a href="permissions.html">Permisos</a> | <a href="workflow.html">Flujo</a></p>
<h2>Regiones</h2><ul>{''.join('<li>'+link('region-'+k+'.html',region[k]+' ('+str(R[k])+')')+'</li>' for k in region if R[k])}</ul>
<h2>Lenguas</h2><ul>{''.join('<li>'+link('lang-'+k+'.html',lang.get(k,k)+' ('+str(L[k])+')')+'</li>' for k in sorted(L))}</ul>
<h2>Etiquetas</h2><ul>{''.join('<li>'+link('tag-'+t+'.html',labels[t]+' ('+str(T[t])+')')+'</li>' for t in sorted(T))}</ul>
<h2>Directorio completo</h2><ol>{terminal_rows}</ol>
<p><a href="fuentes.xml">XML</a> | <a href="fuentes.json">JSON</a> | <a href="{GIT}">Procedencia documentada</a></p><hr><p>Fox Malapinta / OpenMinds. No se ejecuta rastreo automático. La interfaz de producción y su autenticación se validarán en Camelot/Excalibur.</p></body></html>'''
put('terminal.html',terminal)
(DIST/'fuentes.xml').write_bytes(raw)
put('fuentes.json',json.dumps({'registryVersion':'0.4','productionEnabled':False,'sha256Xml':sha,'sources':records},ensure_ascii=False,indent=2)+'\n')
print(f'{N} fuentes, {len(R)} regiones, {len(L)} idiomas, {documented} canales documentados; {len(list(DIST.glob("*.html")))} HTML.')

# Operator screens map to the installed service; these static controls never issue network requests.
pilot_ids=('fr-cert-avis','fr-cert-recommandations')
pilot_sources=[r for r in records if r['id'] in pilot_ids]
def command_card(anchor,title,desc,command):
    return '<section class="panel" id="'+anchor+'"><h2>'+esc(title)+'</h2><p>'+esc(desc)+'</p><pre>'+esc(command)+'</pre></section>'
ops='<p class="intro">Panel operativo del colector documental. Este Site aún no tiene conexión con Camelot. Los mandos muestran las operaciones y los comandos de la edición 0.1.1; no ejecutan procesos desde el navegador.</p>'
ops+='<div class="notice"><strong>CAM ELOT / SIN CONEXIÓN</strong> · Estado de ejecución no disponible. Ningún botón de esta maqueta activa orígenes o simula alertas reales.</div>'.replace('CAM ELOT','CAMELOT')
ops+=panel('Acciones disponibles',links([('Planificar','#plan'),('Iniciar','#inicio'),('Pausar','#pausa'),('Reanudar','#reanudar'),('Consultar bitácora','#bitacora'),('Informe generado','informe.html')]),'MANDOS')
ops+=panel('Plan del piloto · dos canales', '<p>Una consulta global cada 12 horas como máximo, al menos 24 horas por canal. La cadencia la valida el trabajador; la planificación no concede permiso a nuevas fuentes.</p>'+list_sources(pilot_sources)+'<p>Las restantes '+str(N-2)+' fuentes están excluidas del adaptador del piloto. Una respuesta 403/429 suspende ese origen hasta revisión.</p>','SIN EJECUCIÓN').replace('<section class="panel">','<section class="panel" id="plan">',1)
ops+=command_card('inicio','Iniciar / ejecutar una consulta elegible','Tras instalar la versión piloto en Camelot. El inicio del temporizador reanuda la planificación; la ejecución manual sigue respetando los intervalos y suspensiones.','sudo systemctl start fox-ask-jeeves-tick.timer\nsudo systemctl start fox-ask-jeeves-tick.service')
ops+=command_card('pausa','Pausar la planificación','Detiene nuevas activaciones del temporizador; una consulta ya iniciada puede terminar. No elimina evidencia, configuración ni propuestas.','sudo systemctl stop fox-ask-jeeves-tick.timer')
ops+=command_card('reanudar','Reanudar la planificación','Reanuda el temporizador. No levanta un bloqueo de origen 403/429; dichos casos requieren revisión individual.','sudo systemctl start fox-ask-jeeves-tick.timer')
ops+=command_card('bitacora','Consultar el estado y las propuestas','Comandos del operador, no petición pública. La API sólo escucha por loopback; la cola privada no se muestra ni se publica en este Site.','curl -fsS http://127.0.0.1:8790/api/v1/status | python3 -m json.tool\nsudo journalctl -u fox-ask-jeeves-tick.service -n 20 --no-pager\nsudo fox-noc proposals')
ops+=panel('Informes y salida', '<p>El informe inicial está generado a partir del registro existente. El informe de ejecución (consultas realizadas y propuestas) queda pendiente del primer arranque real. No confundir el informe inicial con resultados de rastreo.</p>'+links([('Ver informe documental','informe.html'),('Descargar informe JSON','informe.json'),('Descargar informe Markdown','informe.md')]))
put('crawler.html',page('Mandos del crawler','crawler.html',ops,'FOX // OPERACIONES'))
report={
    'reportId':'FOX-NOC-DOCUMENTAL-2026-12-29-v0.4-atlas',
    'date':'2026-12-29',
    'type':'preoperational_source_registry',
    'registryVersion':'0.4','registrySha256':sha,'taxonomyVersion':taxonomy['version'],
    'sources':N,'regions':dict(R),'languages':dict(L),'access':dict(A),'rights':dict(W),
    'subscriptions':{'documented':SUB,'email':EMAIL,'rss':RSS,'pending':N-SUB},'disciplines':{t:T[t] for t in disciplines},'tags':dict(T),
    'pilotCandidates':list(pilot_ids),'enabledInRegistry':0,
    'runtime':{'connected':False,'lastAttempt':None,'successfulFetches':None,'proposalsPending':None,'note':'Sin ejecución verificada. No son ceros observados.'},
    'institutionalStatus':'Borrador interno; solicitudes no enviadas desde el NOC; no acredita autorización',
    'sourcesByTag':{t:[r['id'] for r in records if t in r['tags']] for t in T}
}
# Original editorial vocabulary: conceptual catalogue, never a live feed or inventory.
atlasbase='https://github.com/1wise/fox.malapinta.es/blob/81df00ca87cc54decaca58a013abca5211271adc/src/catalogo-top144/'
atlasdisc={'datos':'Datos','sistemas':'Sistemas','monitorizacion':'Monitorización','analisis_riesgos':'Análisis de riesgos'}
atlas={}
for key,field in [('alertas','avisos'),('mantenimiento','piezas')]:
    filename='top144-'+key+'.json'
    raw_atlas=(BASE/'data'/filename).read_bytes()
    obj=json.loads(raw_atlas); items=obj[field]
    assert obj['total']==144 and len(items)==144 and len({p['codigo'] for p in items})==144
    assert Counter(p['disciplina'] for p in items)=={k:36 for k in atlasdisc}
    assert obj['autor']=='Avatar · Fox Malapinta Guild'
    atlas[key]={'source':atlasbase+filename,'sha256':hashlib.sha256(raw_atlas).hexdigest(),'catalogue':obj}
    (DIST/filename).write_bytes(raw_atlas)
report['formativeAtlas']={'classification':'conceptual_vocabulary_not_observed_alerts','author':'Avatar · Fox Malapinta Guild','totalEntries':288,'disciplines':{key:{'alertas':36,'mantenimiento':36} for key in atlasdisc},'collections':atlas}
def atlas_sections(k):
    a=[x for x in atlas['alertas']['catalogue']['avisos'] if x['disciplina']==k]
    m=[x for x in atlas['mantenimiento']['catalogue']['piezas'] if x['disciplina']==k]
    return '<div class="detail">'+panel('36 conceptos de alerta','<ul class="links">'+''.join('<li><strong>'+esc(x['codigo'])+'</strong> · '+esc(x['titulo'])+' '+chip(x['prioridadEditorial']+' · editorial','amber')+'</li>' for x in a)+'</ul>')+panel('36 referencias de mantenimiento','<ul class="links">'+''.join('<li><strong>'+esc(x['codigo'])+'</strong> · '+esc(x['nombre'])+'</li>' for x in m)+'</ul>')+'</div>'
atlas_intro='<div class="notice"><strong>ATLAS FORMATIVO / DATOS GENÉRICOS</strong> · Taxonomía conceptual de Avatar: no son incidentes comprobados, CVE nuevos ni el estado de mantenimiento de tecnologías reales. La prioridad corresponde al orden editorial de estudio, no a gravedad técnica.</div>'
atlas_stats='<div class="stats">'+stat(144,'CONCEPTOS DE ALERTA','amber','No observados')+stat(144,'MANTENIMIENTO','green','No inventario real')+stat(4,'DISCIPLINAS','cyan','36 + 36 por disciplina')+stat(288,'REFERENCIAS','violet','Vocabulario formativo')+'</div>'
atlaslinks=links([(name+' · 72 referencias','atlas-'+k+'.html') for k,name in atlasdisc.items()])
atlas_provenance='<p>Autor: Avatar · Fox Malapinta Guild. Catálogos originales de 26/12/2026, versión fijada en Git, sin editar títulos ni prioridades.</p>'+links([('JSON original de alertas','top144-alertas.json'),('JSON original de mantenimiento','top144-mantenimiento.json'),('Procedencia de alertas',atlas['alertas']['source']),('Procedencia de mantenimiento',atlas['mantenimiento']['source'])])
for k,name in atlasdisc.items():
    put('atlas-'+k+'.html',page('Atlas · '+name,'genericos.html',atlas_intro+'<p>'+link('genericos.html','Volver al Atlas')+'</p>'+atlas_sections(k)+panel('Procedencia',atlas_provenance),'FOX // FORMACIÓN'))
put('genericos.html',page('Atlas conceptual de Avatar','genericos.html',atlas_intro+atlas_stats+panel('Cuatro disciplinas',atlaslinks)+panel('Procedencia y descargas',atlas_provenance),'FOX // FORMACIÓN'))
put('informe.json',json.dumps(report,ensure_ascii=False,indent=2)+'\n')
md=['# FOX · Ask-Jeeves NOC — Informe documental inicial','',
    'Fecha: 29/12/2026 · Registro v0.4 · Taxonomía v1.1',
    '', '## Resumen',f'- {N} fuentes, {len(R)} regiones, {len(L)} lenguas, {documented} canales o formatos documentados.',
    '- 0 fuentes habilitadas en el registro. Piloto previsto de dos canales CERT-FR.',
    '- Estado de Camelot: sin conexión verificada. Última consulta, alertas y propuestas: no disponibles. No equivale a cero alertas.',
    '', '## Cuatro disciplinas (fuentes, clasificación múltiple)']
md += [f'- {labels[t]}: {T[t]}' for t in disciplines]
md+=['','## Etiquetas']+[f'- {labels[t]}: {T[t]}' for t in sorted(T,key=lambda t:-T[t])]
md+=['','## Suscripciones',f'- {SUB}/{N} fuentes con canal documentado; {EMAIL} correo, {RSS} RSS, {N-SUB} pendientes.','- La recepción no autoriza rastreo ni reutilización.']; md+=['','## Acceso y derechos']+[f'- {access[k]}: {v}' for k,v in A.items()]+[f'- {rights[k]}: {v}' for k,v in W.items()]
md+=['','## Registro y fuentes']+[f'- [{r["publisher"]}]({r["home"]}) — {", ".join(labels[t] for t in r["tags"])}; {access[r["access"]["status"]]}; {rights[r["rights"]["status"]]}.' for r in records]
md+=['','## Procedencia y próximos pasos',f'- SHA-256 XML: `{sha}`',f'- [Registro Git]({GIT})','- Revisión previa a la instalación; verificar la primera consulta, su resultado y las referencias antes de declarar un informe de ejecución.','- Memoria institucional: borrador independiente, sin aval ni permisos presumidos.','']
md+=['','## Atlas formativo de Avatar · 288 referencias','Vocabulario conceptual, no incidentes observados, CVE nuevos ni inventario de mantenimiento. Las prioridades son editoriales, no CVSS. Autor: Avatar · Fox Malapinta Guild, 26/12/2026.']
for key,x in atlas.items():
    md += [f"- [Origen {key}]({x['source']}) · SHA-256 `{x['sha256']}`"]
for k,name in atlasdisc.items():
    md += ['', '### '+name, '#### Conceptos de alerta']
    md += [f"- {x['codigo']} · {x['titulo']} (prioridad editorial: {x['prioridadEditorial']})" for x in atlas['alertas']['catalogue']['avisos'] if x['disciplina']==k]
    md += ['#### Referencias de mantenimiento']
    md += [f"- {x['codigo']} · {x['nombre']}" for x in atlas['mantenimiento']['catalogue']['piezas'] if x['disciplina']==k]
put('informe.md','\n'.join(md)+'\n')
def count_list(c, names):
    return '<ul class="state-list">'+''.join('<li><span>'+esc(names[k])+'</span><strong>'+str(v)+'</strong></li>' for k,v in c.items())+'</ul>'
report_html='<p class="intro">Informe documental generado a partir de los datos reales del registro XML y de la taxonomía. No es un boletín de vulnerabilidades ni un informe de un rastreo que todavía no se ha ejecutado.</p>'
report_html+='<div class="notice"><strong>INFORME PREOPERATIVO / 29 DIC 2026</strong> · Identificador '+esc(report['reportId'])+'</div>'
report_html+='<div class="stats">'+stat(N,'FUENTES','cyan','Registro verificado')+stat(len(R),'REGIONES','green','Cobertura inicial')+stat(documented,'CANALES / FORMATOS','amber','Documentados')+stat(0,'HABILITADAS','red','Registro sin activar')+'</div>'
report_html+=panel('Atlas conceptual · Avatar',atlas_intro+atlas_stats+atlaslinks+'<p>Consultar los 288 genéricos por disciplina o consultar el informe Markdown/JSON completo.</p>'+links([('Abrir el Atlas','genericos.html'),('Informe Markdown completo','informe.md'),('Informe JSON completo','informe.json')]))
report_html+=panel('Suscripciones voluntarias',f'<p>{SUB}/{N} con canal documentado · {EMAIL} correo · {RSS} RSS · {N-SUB} pendientes.</p>'+links([('Ver suscripciones','suscripciones.html')]))
report_html+=panel('Cuatro disciplinas',discipline_links()+'<p class="small">Clasificación múltiple: la suma de los cuatro recuentos puede superar '+str(N)+'.</p>')+panel('Nube de etiquetas',cloud())
report_html+='<div class="detail">'+panel('Acceso documentado y pendiente',count_list(A,access))+panel('Derechos de uso',count_list(W,rights))+'</div>'
report_html+=panel('Informe de ejecución · pendiente','<ul class="state-list"><li><span>Conexión Camelot</span><strong>NO VERIFICADA</strong></li><li><span>Última consulta</span><strong>NO DISPONIBLE</strong></li><li><span>Resultado / HTTP</span><strong>NO DISPONIBLE</strong></li><li><span>Propuestas recogidas</span><strong>NO DISPONIBLE</strong></li><li><span>Alertas revisadas y publicadas</span><strong>NO DISPONIBLE</strong></li></ul><p>La ausencia de datos operativos no acredita ausencia de alertas.</p>'+links([('Mandos y bitácora','crawler.html#bitacora')]))
report_html+=panel('Memoria institucional y procedencia','<p>Informe preliminar para el Guild y futuras solicitudes individualizadas. No declara permisos ni aval institucional. El registro y su revisión están versionados.</p><pre>SHA-256 XML\n'+sha+'</pre>'+links([('Registro v0.4 en Git',GIT),('Revisión de Avatar v0.1','https://github.com/1wise/fox.malapinta.es/blob/edicion/fox-crawler-preliminar/Avatar/crawler/out/2026-12-28-revision-v0.1.md'),('Cierre v0.2','https://github.com/1wise/fox.malapinta.es/blob/edicion/fox-crawler-preliminar/Avatar/crawler/out/2026-12-28-cierre-directorio-v0.2.md'),('Informe Markdown','informe.md'),('Informe JSON','informe.json'),('XML','fuentes.xml')]))
put('informe.html',page('Informe documental','informe.html',report_html,'FOX // INFORMES'))
put('tags.json',json.dumps(taxonomy,ensure_ascii=False,indent=2)+'\n')
print('Mandos, informe JSON/Markdown/HTML y '+str(len(T))+' etiquetas generados.')
