"""Documentary dossiers for each formative branch. Read-only, public metadata only.
Explicit pedagogical associations; no inference about local incidents or outcomes.
"""
from __future__ import annotations
from collections import Counter, defaultdict
import html, json, sqlite3
from urllib.parse import urlencode
from . import formative_trees as ft, library, observatory, tag_engine, reference_graph as rg, bugzilla_cache as bc
from fox_archive import archive, archive_tags

# Editorial tags express a study relationship, not proof of a vulnerability.
# Avoid generic tags (observed, rights, origin, alert, risk) as sole matches.
FOCUS={
 'integridad-copia':(('integridad','respaldo','rsync','sistemas-archivos','cifrado'),'¿Qué dato o comprobación permite distinguir una copia íntegra de una copia solamente disponible?'),
 'respaldo-datos':(('respaldo','restauracion','rsync','continuidad','sistemas-archivos'),'¿Cómo se acreditaría que una restauración recupera el estado previsto, sin tocar producción?'),
 'esquemas-datos':(('esquemas-datos','bases-de-datos','postgresql','mariadb','mysql','mongodb'),'¿Qué versión, esquema o dependencia cambia y qué comprobación conserva la compatibilidad?'),
 'registro-cambios':(('registros','journald','auditd','retencion','actualizaciones'),'¿Qué fecha corresponde a publicación, modificación, observación y corte; qué eventos siguen sin evidencia?'),
 'fuentes-contraste':(('cve','cwe','cvss','referencia','licencias'),'¿Qué dice cada editor y qué relación exacta hay entre CVE, CWE, CVSS (versión, emisor, rol) y los gestores de incidencias? ¿Qué falta?'),
 'capacidad-datos':(('capacidad','metricas','sistemas-archivos','bases-de-datos','retencion'),'¿Qué medida de capacidad es pertinente y cómo se verifica sin saturar el servicio?'),
 'redundancia-servicio':(('redundancia','continuidad','disponibilidad','virtualizacion','kubernetes'),'¿Qué componente podría fallar y qué comprobación distingue una réplica disponible de una recuperación probada?'),
 'arranque-configuracion':(('arranque','grub','systemd','configuracion','kernel'),'¿Qué dependencia o configuración documenta la alerta y cómo se comprobaría en un entorno de ensayo?'),
 'dependencia-nodo':(('dependencias','supply-chain','contenedores','kubernetes','paquetes','firmware','inventario'),'¿Qué dependencia queda afectada y cómo se identifica la versión realmente instalada?'),
 'actualizacion-sistema':(('actualizaciones','gestion-parches','paquetes','kernel','glibc'),'¿Qué distribución, release, build y versión están afectados o corregidos? ¿Qué prueba distingue el estado FIXED de un parche instalado?'),
 'control-acceso':(('acceso','autenticacion','identidad','sudo','pam','selinux','openssh','directorio','certificados'),'¿Qué límite de autorización se describe y qué evidencias acreditarían los permisos mínimos?'),
 'capacidad-sistema':(('capacidad','metricas','virtualizacion','contenedores','hardware','embedded','edge-ai'),'¿Qué recursos deben medirse antes de intervenir y qué riesgo introduce un cambio?'),
 'metricas-umbral':(('metricas','prometheus','observabilidad','capacidad'),'¿Qué métrica y periodo permiten distinguir un umbral útil de ruido?'),
 'alertas-silencios':(('observabilidad','anomalias','fail2ban','journald','prometheus'),'¿Qué alerta tiene origen verificable, qué referencias son duplicadas y cuándo hay que contrastar antes de actuar?'),
 'retencion-registros':(('retencion','registros','journald','auditd','privacidad'),'¿Qué registro sería necesario preservar y qué plazo o derecho limita su conservación?'),
 'disponibilidad-servicio':(('disponibilidad','continuidad','denegacion-servicio','redundancia'),'¿Qué señales permiten distinguir indisponibilidad real, degradación y falsa alarma?'),
 'observabilidad-panel':(('observabilidad','metricas','prometheus','journald'),'¿Qué panel o indicador resume los hechos sin sustituir las fuentes originales?'),
 'anomalias-eventos':(('anomalias','registros','auditd','fail2ban','observabilidad'),'¿Qué observación es anómala y qué evidencia independiente permitiría contrastar la hipótesis?'),
 'control-riesgo':(('control','acceso','autenticacion','selinux','cifrado','nftables','openssl','wireguard','privacidad','identidad','certificados'),'¿Qué control reduce el riesgo documentado sin atribuir automáticamente un incidente local?'),
 'impacto':(('evaluacion-impacto','cvss','cwe','confidencialidad','disponibilidad'),'¿Qué escala CVSS, versión, emisor y rol publica la fuente? ¿Qué contexto adicional falta para evaluar exposición e impacto propios?'),
 'dependencia-critica':(('dependencia-critica','supply-chain','dependencias','kernel','firmware'),'¿Qué dependencia crítica está documentada y qué evidencia falta para priorizarla?'),
 'continuidad-prueba':(('continuidad','restauracion','respaldo','redundancia'),'¿Qué resultado verificaría continuidad y cómo se conservaría un punto de recuperación?'),
 'remediacion':(('remediacion','gestion-parches','actualizaciones','criptoagilidad','PostQuantum','certbot'),'¿Qué medida recomienda la fuente y qué prueba reversible permite evaluar su aplicabilidad?'),
 'priorizacion':(('priorizacion','cvss','cisa-kev','evaluacion-impacto','PostQuantum','HNDL'),'¿Cómo se justifica la prioridad contrastando KEV, CVSS, versiones afectadas y exposición comprobada, sin sumar referencias como incidentes?'),
}
# Cross-readings, not alterations of the six-step Atlas exercise bindings.
CROSS_GROUPS=(
 ('integridad-copia','respaldo-datos','continuidad-prueba'),
 ('redundancia-servicio','disponibilidad-servicio','continuidad-prueba'),
 ('metricas-umbral','observabilidad-panel','capacidad-datos','capacidad-sistema'),
 ('dependencia-nodo','dependencia-critica'),
 ('actualizacion-sistema','remediacion','priorizacion'),
 ('fuentes-contraste','registro-cambios','impacto')
)
GAPS={'integridad-copia','respaldo-datos','capacidad-datos','arranque-configuracion','capacidad-sistema','metricas-umbral','retencion-registros','observabilidad-panel','continuidad-prueba'}
TRACKER_THEMES={'fuentes-contraste','dependencia-nodo','actualizacion-sistema','dependencia-critica','remediacion','priorizacion'}
LIMIT=6
# Tags that represent an actual projected structured fact, not source-only generic tags.
STRUCTURED={'cve','cwe','cvss','paquetes','gestion-parches','actualizaciones'}
ESC=lambda x:html.escape(str(x),quote=True)

def theme_focus(theme):
    tags,q=FOCUS[theme]
    if not set(tags)<=tag_engine.registry()[0]['labels'].keys():raise ValueError('Unknown dossier tag')
    return tags,q

def links(tag):
    """Cloud ↔ curriculum, including editorial relations, without changing taxonomy."""
    result=[]
    for d in ft.load()['roots']:
        for t in d['themes']:
            focus,_=theme_focus(t['id'])
            if tag in (d['tag'],t['tag']) or tag in focus:
                result.append({'discipline':d['id'],'theme':t['id'],'label':d['label']+' · '+t['label'],
                               'relation':'rama principal' if tag in (d['tag'],t['tag']) else 'tema de estudio relacionado'})
    return result

def observed_matches(row,focus):
    tags=set(row.get('tags',[])); reasons=row.get('tagEvidence') or {}
    matches=[]
    for t in focus:
        if t not in tags:continue
        why=[r for r in reasons.get(t,[]) if isinstance(r,str) and (r.startswith(('lexical:','document:lexical:','related:','document:related:','structured-')))]
        if t in STRUCTURED:
            # Structured source metadata from the public projection; no external inspection.
            n=row.get('nvdMetadata') or {};nv=row.get('nvidiaMetadata') or {};d=row.get('detail') or {}
            osv=row.get('osvMetadata') or {};b=row.get('bodhiMetadata') or {};alt=row.get('altMetadata') or {};fix=row.get('securityFixes') or []
            proven={'cve':bool(n or nv.get('cve') or d.get('cves') or (row.get('kevMetadata') or {}).get('cveID') or row.get('securityFixes')),
                    'cwe':bool(n.get('cwes') or any(p.get('cwe') for p in nv.get('products',[]) if isinstance(p,dict))),
                    'cvss':bool(n.get('scores') or any(p.get('baseScore') is not None for p in nv.get('products',[]) if isinstance(p,dict))),
                    'paquetes':bool(fix or osv.get('packages') or b.get('builds') or alt.get('package')),
                    'gestion-parches':bool(fix or osv.get('fixedVersions') or b.get('builds') or any(p.get('fixedIn') for p in nv.get('products',[]) if isinstance(p,dict))),
                    'actualizaciones':bool(fix or osv.get('fixedVersions') or b.get('builds'))}[t]
            if proven:why.append('campo factual de la ficha')
        if why:matches.append({'tag':t,'basis':sorted(set(why))[:3]})
    return matches

def diverse(items,limit=LIMIT):
    """Bound examples and balance publishers; counts stay independent by corpus."""
    groups=defaultdict(list)
    for x in items:groups[x['publisher']].append(x)
    result=[]
    while groups and len(result)<limit:
        for p in list(groups):
            if len(result)>=limit:break
            result.append(groups[p].pop(0))
            if not groups[p]:del groups[p]
    return result

def observed(live,focus):
    if live is None:return None,[],None
    policies=observatory.load_policy()
    counts=Counter();candidates=[];guidance=[]
    from .git_feed import public_access
    for r in live.get('entries',[]):
        if not public_access(r):continue
        matches=observed_matches(r,focus)
        if not matches:continue
        policy=policies.get(r.get('sourceId'))
        if not policy or r.get('licence')!=policy['licence'] or r.get('rightsEvidence')!=policy['rightsEvidence'] or not observatory.allowed_record(r['sourceId'],r.get('url','')):continue
        counts.update(m['tag'] for m in matches)
        record={'id':r['id'],'publisher':r['publisher'],'title':r['title'],'source':r['url'],'date':r.get('published'),
                'rights':r['licence'],'rightsEvidence':r['rightsEvidence'],'matches':matches,'references':sorted(rg.live_refs(r))[:12],'mode':'public-metadata-only'}
        if r['sourceId'] in ('eu-cert-security-guidance','fr-cert-recommandations'):
            guidance.append(dict(record,kind='orientación sindicada'))
        else:candidates.append(dict(record,kind='publicación sindicada'))
    def sort(x):return (str(x.get('date') or ''),len(x['matches']),x['id'])
    candidates.sort(key=sort,reverse=True);guidance.sort(key=sort,reverse=True)
    return dict(counts),diverse(candidates),diverse(guidance,3)

def historical(state,focus):
    try:
        with archive.db(state/'archive',readonly=True) as c:
            if not archive_tags.available(c):return None,[],None
            counts,indexed=archive_tags.scope(c,public=True)
            # Each lookup starts at the covering index, not a full archive scan.
            fp=archive_tags.fingerprint();picked={}
            for tag in focus:
                for source in ('nvd','alpine'):
                    rows=c.execute("""SELECT r.body FROM archive_record_tags t INDEXED BY archive_tag_lookup
                       JOIN archive_tag_progress v USING(source,partition)
                       JOIN records r USING(source,partition,id)
                       WHERE t.tag=? AND t.source=? AND v.fingerprint=?
                       ORDER BY t.partition DESC,t.id DESC LIMIT 2""",(tag,source,fp))
                    for row in rows:
                        r=json.loads(row[0]);key=(source,r['partition'],r['id'])
                        if key not in picked:
                            picked[key]={'id':r['id'],'publisher':archive.SOURCES[source]['publisher'],'title':r['title'],
                                         'source':r['url'],'date':r['date'] or r['year'],'partition':r['partition'],
                                         'rights':r['licenseNotice'],'rightsEvidence':r['rightsEvidence'],
                                         'kind':'registro factual histórico','mode':'public-metadata-only','references':sorted(rg.archive_refs(r))[:12],'matches':[]}
                        picked[key]['matches'].append({'tag':tag,'basis':['índice derivado del registro factual']})
            total=c.execute("SELECT coalesce(sum(records),0) FROM feeds WHERE source IN ('nvd','alpine')").fetchone()[0]
            return {t:counts.get(t,0) for t in focus},diverse(list(picked.values())),{'indexed':indexed,'public':total}
    except (OSError,sqlite3.Error):return None,[],None

def bibliography(focus):
    refs=[]
    for p,d in library.docs(library.data()):
        if d.get('mode')!='reference-only' or not library.safe_url(d.get('url')):continue
        tags=set(d.get('tags',[]));matches=[{'tag':t,'basis':['etiqueta bibliográfica']} for t in focus if t in tags]
        if not matches:continue
        refs.append({'id':d['id'],'publisher':p['name'],'title':d['title'],'source':d['url'],'date':d.get('date'),'rights':d['rights'],
                     'rightsEvidence':d.get('rightsEvidence'),'matches':matches,'kind':d['kind'],'mode':'reference-only',
                     'sectionLocator':None,'excerpt':None})
    refs.sort(key=lambda x:(len(x['matches']),x['date'] or '',x['id']),reverse=True)
    return diverse(refs,LIMIT)

def cross_readings(theme):
    peers={x for group in CROSS_GROUPS if theme in group for x in group if x!=theme}
    return [{'discipline':d['id'],'theme':t['id'],'label':d['label']+' · '+t['label']} for d in ft.load()['roots'] for t in d['themes'] if t['id'] in peers]
def tracker_readings(theme,state):
    if theme not in TRACKER_THEMES:return []
    records=sorted(bc.records(state),key=lambda r:(r.get('lastChangeTime') or '',r['reference']),reverse=True)
    # Reading suggestions only, not inferred CVE impact, or evidence about the player/host.
    return [{'id':r['reference'],'title':rg.trackers.LABEL[rg.trackers.provider(r['reference'])]+' '+str(r['id'])+' · '+str(r.get('product') or r.get('package') or r.get('sourcePackage') or r.get('status') or r.get('state') or ''),
             'publisher':rg.trackers.LABEL[rg.trackers.provider(r['reference'])],'source':r['sourceUrl'],'date':r.get('lastChangeTime'),'status':r.get('status') or r.get('state'),
             'resolution':r.get('resolution'),'rightsEvidence':r['rightsEvidence'],'references':[r['reference'],*r['cves'][:10]],
             'basis':'Metadatos del ticket público: componente, estado y alias declarados; no prueba de parche instalado.'} for r in records[:LIMIT]]

def build(discipline,theme,live,state):
    selected=ft.query(discipline,theme)['roots'][0]['themes'][0]
    if not theme:raise ValueError('Theme required')
    focus,q=theme_focus(theme);s,recent,guidance=observed(live,focus);h,history,coverage=historical(state,focus)
    return {'schema':'fox.formative-dossier.v1','discipline':discipline,'theme':theme,'title':selected['label'],'focus':list(focus),
            'question':q,'observatoryGeneratedAt':(live or {}).get('generatedAt'),
            'observatoryTopicCounts':s,'archiveTopicCounts':h,'archiveCoverage':coverage,'recent':recent,'historical':history,
            'guidance':guidance or [],'bibliography':bibliography(focus),'sampleLimitPerCorpus':LIMIT,
            'crossReadings':cross_readings(theme),'trackerReadings':tracker_readings(theme,state),
            'evidenceGap':'Las alertas no prueban esta práctica: hacen falta una guía autorizada y/o un ensayo verificable de laboratorio.' if theme in GAPS else None,
            'studySteps':['Identificar la fuente original y su fecha.','Separar hechos de hipótesis; anotar información ausente.',
                          'Contrastar con una segunda fuente o guía, si existe.','Proponer una verificación reversible en laboratorio.',
                          'Defender la conclusión con citas y límites de la evidencia.'],
            'scope':'Selecciones documentales por coincidencia temática, no incidentes locales ni prueba de causalidad o explotación. No sumar recuentos de etiquetas o corpus.',
            'guidePolicy':'Solo metadatos y enlaces. Sección/extracto permanecen nulos hasta verificar la edición, localización y permiso de reproducción/adaptación.'}

def render(d):
    labels=tag_engine.registry()[0]['labels']
    out=['<section id="dossier"><h2>Dossier vivo · '+ESC(d['title'])+'</h2><p>'+ESC(d['scope'])+'</p><p><strong>Pregunta de trabajo:</strong> '+ESC(d['question'])+'</p><p>Etiquetas del itinerario: '+' · '.join('<a href="/noc-etiquetas.html?'+ESC(urlencode({'tag':t}))+'">'+ESC(labels[t])+'</a>' for t in d['focus'])+'</p>']
    if d.get('evidenceGap'):out.append('<p><strong>Laguna de evidencia:</strong> '+ESC(d['evidenceGap'])+'</p>')
    if d.get('crossReadings'):
        out.append('<p><strong>Lecturas transversales:</strong> '+' · '.join('<a href="/noc-formacion.html?'+ESC(urlencode({'discipline':x['discipline'],'theme':x['theme']}))+'">'+ESC(x['label'])+'</a>' for x in d['crossReadings'])+'</p>')
    out.append('<table><caption>Cobertura por tema, no sumar etiquetas</caption><thead><tr><th>Etiqueta</th><th>Observatorio (evidencia temática)</th><th>Histórico (índice)</th></tr></thead><tbody>')
    for t in d['focus']:
        s=d['observatoryTopicCounts'];h=d['archiveTopicCounts']
        out.append('<tr><th>'+ESC(labels[t])+'</th><td><a href="https://fox.ask-jeeves.pro/observatorio.html?'+ESC(urlencode({'tag':t}))+'">'+ESC('No disponible' if s is None else s.get(t,0))+'</a></td><td><a href="/noc-archivo.html?'+ESC(urlencode({'tag':t}))+'">'+ESC('No disponible' if h is None else h.get(t,0))+'</a></td></tr>')
    out.append('</tbody></table>')
    if d['archiveCoverage'] is not None:out.append('<p>Archivo indexado: '+ESC(d['archiveCoverage']['indexed'])+' / '+ESC(d['archiveCoverage']['public'])+'. Muestras limitadas; no es cobertura exhaustiva de un tema.</p>')
    for key,title in [('recent','Publicaciones reales del observatorio'),('historical','Archivo histórico · muestras factuales'),('guidance','Orientación sindicada'),('bibliography','Guías y referencias bibliográficas')]:
        out.append('<h3>'+ESC(title)+'</h3>')
        if not d[key]:out.append('<p>No hay coincidencias documentales acreditadas en esta selección. Una ausencia aquí no demuestra ausencia de alertas.</p>')
        for r in d[key]:
            url=r['source']
            title=ESC(r['title'])
            if library.safe_url(url):title='<a href="'+ESC(url)+'" rel="noopener noreferrer">'+title+'</a>'
            out.append('<article><p><strong>'+title+'</strong> · '+ESC(r['publisher'])+' · '+ESC(r.get('date') or 'sin fecha')+'</p><p>'+ESC(r['kind'])+' · '+ESC(r.get('partition',''))+' · Relación: '+ESC(', '.join(labels[m['tag']] for m in r['matches']))+'</p><small>'+ESC(r['rights'])+'</small></article>')
            if r.get('references'):out.append('<p>Referencias cruzadas: '+rg.links(r['references'])+'</p>')
            if r.get('matches'):out.append('<p><small>Base de asociación: '+ESC('; '.join(m['tag']+': '+', '.join(m['basis']) for m in r['matches']))+'</small></p>')
    if d['theme'] in TRACKER_THEMES:
        out.append('<h3>Tickets de mantenimiento · lectura transversal (corpus separado)</h3>')
        if not d.get('trackerReadings'):out.append('<p>Aún no hay fichas públicas cotejadas bajo demanda.</p>')
        for r in d.get('trackerReadings',[]):
            out.append('<article><p>'+rg.link(r['id'],r['title'])+' · '+ESC(r['status'])+' · '+ESC(r.get('resolution') or 'sin resolución')+'</p><p>'+ESC(r['basis'])+' · '+rg.links(r['references'])+'</p></article>')
    out.append('<p>'+ESC(d['guidePolicy'])+'</p><h3>Entregable de estudio</h3><ol>'+''.join('<li>'+ESC(x)+'</li>' for x in d['studySteps'])+'</ol></section>')
    return ''.join(out)
