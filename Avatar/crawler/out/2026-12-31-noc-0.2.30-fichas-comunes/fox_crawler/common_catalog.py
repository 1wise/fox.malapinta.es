"""Public common catalog: live and historical records on the same page, with independent provenance."""
from __future__ import annotations
import html,json,sqlite3
from urllib.parse import urlencode
from . import observatory as o
from fox_archive import archive
from . import reference_graph as rg
E=lambda v:html.escape(str(v),quote=True)
PUBLIC={'nvd','alpine'}
TEXT={
'es':('Fichas comunes · base compartida','Archivo histórico integrado','Fichas sindicadas recientes','Archivo público','Consultar','Fuente histórica','Todas','Año','Filtrar por texto o CVE','Etiqueta','Página histórica','Anterior','Siguiente','Ficha histórica','Datos documentales','Fuente original','El índice de etiquetas es parcial mientras se actualiza.','Archivo no disponible actualmente.','Estas cifras se solapan; no sumarlas como incidencias.','Sin coincidencias históricas.','Esta referencia NVD también figura en la selección reciente.','No aplicable al canal reciente seleccionado.'),
'ca':('Fitxes comunes · base compartida','Arxiu històric integrat','Fitxes sindicades recents','Arxiu públic','Consulta','Font històrica','Totes','Any','Cerca text o CVE','Etiqueta','Pàgina històrica','Anterior','Següent','Fitxa històrica','Dades documentals','Font original','Índex d’etiquetes parcial durant l’actualització.','Arxiu no disponible ara.','Les xifres se solapen; no sumar-les com a incidents.','Sense coincidències històriques.','Aquesta referència NVD també figura a la selecció recent.','No aplicable al canal recent seleccionat.'),
'fr':('Fiches communes · base partagée','Archive historique intégrée','Fiches récentes syndiquées','Archive publique','Consulter','Source historique','Toutes','Année','Texte ou CVE','Étiquette','Page historique','Précédente','Suivante','Fiche historique','Données documentaires','Source originale','Index des étiquettes partiel pendant la mise à jour.','Archive momentanément indisponible.','Les chiffres se recoupent ; ne pas les additionner comme incidents.','Aucun résultat historique.','Cette référence NVD figure aussi dans la sélection récente.','Non applicable à la source récente choisie.'),
'en':('Shared records · common catalog','Integrated historical archive','Recent syndicated records','Public archive','Search','Historical source','All','Year','Text or CVE','Tag','History page','Previous','Next','Historical record','Documentary data','Original source','Tag index is partial during reindexing.','Archive currently unavailable.','Counts overlap; do not sum them as incidents.','No historical matches.','This NVD reference is also in the recent selection.','Not applicable to the selected recent source.')}

def resolve_source(source,chosen):
    if chosen not in ('auto','','nvd','alpine','none'):raise ValueError('Unknown public archive source')
    if chosen!='auto':return chosen
    if not source:return ''
    if source=='nvd-cve':return 'nvd'
    if source.startswith('alpine-'):return 'alpine'
    return 'none'

def snapshot(state,live,source=None,tag=None,q='',archive_source='auto',archive_year='',archive_page=1):
    chosen=resolve_source(source,archive_source)
    if archive_year and not archive.YEAR.fullmatch(archive_year):raise ValueError('Invalid archive year')
    if not isinstance(archive_page,int) or not 1<=archive_page<=1000000:raise ValueError('Invalid archive page')
    base={'schema':'fox.common-catalog.v1','sourceFilter':source or '', 'archiveSource':chosen,
          'tag':tag or '', 'q':q or '', 'year':archive_year,'archivePage':archive_page,
          'recentCount':live.get('totalDistinct') if live is not None else None,
          'archiveAvailable':False,'archiveTotal':None,'archiveSourceCounts':{},'archive':None}
    try:
        with archive.db(state/'archive',readonly=True) as c:
            counts={r[0]:r[1] for r in c.execute("SELECT source,coalesce(sum(records),0) FROM feeds WHERE source IN ('nvd','alpine') GROUP BY source")}
            base.update(archiveAvailable=True,archiveTotal=sum(counts.values()),archiveSourceCounts=counts)
            if chosen!='none':
                d=archive.query(c,source=chosen,year=archive_year,q=q or '',page=archive_page,public=True,tag=tag or '')
                if archive_page>d['pages']:raise ValueError('Unknown archive page')
                # The public catalog never exposes private source coverage or private job metadata.
                base['archive']={k:d[k] for k in ('filteredCount','page','pages','entries','tagIndexedCount','tagIndexScope','tagConfigurationSha256')}
    except (sqlite3.Error,OSError):
        base.update(archiveAvailable=False,archiveTotal=None,archiveSourceCounts={},archive=None)
    return base

def render(d,path,lang='es',recent_entries=(),recent_page=1):
    t=TEXT.get(lang,TEXT['es'])
    def link(**kw):
        params=dict(source=d['sourceFilter'],tag=d['tag'],q=d['q'],page=recent_page,
                    archive_source=d['archiveSource'],archive_year=d['year'],archive_page=d['archivePage'])
        if path.startswith('/noc-'):params['lang']=lang
        params.update(kw);return E(path+'?'+urlencode({k:v for k,v in params.items() if v not in (None,'')}))+'#archivo-integrado'
    def num(v):return '—' if v is None else E(v)
    out=['<section class="panel" id="fichas-comunes"><h2>'+E(t[0])+'</h2><p><strong>'+num(d['recentCount'])+'</strong> '+E(t[2])+' · <strong>'+num(d['archiveTotal'])+'</strong> '+E(t[3])+'. '+E(t[18])+'</p><p>']
    out.append(' · '.join('<a href="'+link(archive_source=k,archive_page=1)+'">'+E(archive.SOURCES[k]['publisher'])+': '+num(d['archiveSourceCounts'].get(k))+'</a>' for k in ('nvd','alpine')))
    out.append('</p><p><a href="#archivo-integrado">'+E(t[1])+'</a> · <a href="#fichas-recientes">'+E(t[2])+'</a> · <a href="'+E(path.replace('.html','.json')+'?'+urlencode(dict(corpus='common',source=d['sourceFilter'],tag=d['tag'],q=d['q'],archive_source=d['archiveSource'],archive_year=d['year'],archive_page=d['archivePage'],page=recent_page)))+'">JSON</a></p></section>')
    out.append('<section class="panel" id="archivo-integrado"><h2>'+E(t[1])+'</h2>')
    if not d['archiveAvailable']:return ''.join(out)+'<p>'+E(t[17])+'</p></section>'
    # Keep the same text and label filters, allow historical family/year selection independently.
    def opt(v,label,current):return '<option value="'+E(v)+'"'+(' selected' if v==current else '')+'>'+E(label)+'</option>'
    opts=opt('',t[6],d['archiveSource'])+''.join(opt(k,archive.SOURCES[k]['publisher'],d['archiveSource']) for k in ('nvd','alpine'))
    opts+=opt('none','—',d['archiveSource'])
    labels=archive.at.labels()
    tag_opts=opt('',t[6],d['tag'])+''.join(opt(k,v,d['tag']) for k,v in sorted(labels.items(),key=lambda x:x[1].casefold()))
    hidden='<input type="hidden" name="source" value="'+E(d['sourceFilter'])+'">'
    if path.startswith('/noc-'):hidden+='<input type="hidden" name="lang" value="'+E(lang)+'">'
    out.append('<form method="get" action="'+E(path)+'#archivo-integrado">'+hidden+'<label>'+E(t[5])+' <select name="archive_source">'+opts+'</select></label> <label>'+E(t[7])+' <input name="archive_year" maxlength="7" value="'+E(d['year'])+'"></label> <label>'+E(t[8])+' <input name="q" maxlength="160" value="'+E(d['q'])+'"></label> <label>'+E(t[9])+' <select name="tag">'+tag_opts+'</select></label> <button>'+E(t[4])+'</button></form>')
    h=d['archive']
    if h is None:return ''.join(out)+'<p>'+E(t[21])+'</p></section>'
    total_source=d['archiveSourceCounts'].get(d['archiveSource'],d['archiveTotal'])
    out.append('<p><strong>'+num(h['filteredCount'])+'</strong> '+E(t[1])+' · '+E(t[10])+' '+num(h['page'])+'/'+num(h['pages'])+'.</p>')
    if h['tagIndexedCount']<total_source:out.append('<p>'+E(t[16])+' '+num(h['tagIndexedCount'])+' / '+num(total_source)+'.</p>')
    # Exact NVD URL overlap on this page links to the existing recent detail; no duplicate card.
    recent_urls={r.get('url'):r for r in recent_entries if r.get('url','').startswith('https://nvd.nist.gov/vuln/detail/')}
    for row in h['entries']:
        label=E(row['title']);url=row['url']
        if row['source']=='nvd' and url in recent_urls:
            ref=recent_urls[url]
            target=path+'?'+urlencode(dict(ficha=ref['id'],**({'lang':lang} if path.startswith('/noc-') else {})))
            out.append('<p><a href="'+E(target)+'">'+label+'</a> · '+E(t[20])+'</p>')
            continue
        publisher=archive.SOURCES[row['source']]['publisher']
        tags=' · '.join('<a href="'+link(tag=k,archive_page=1)+'">'+E(labels.get(k,k))+'</a>' for k in row.get('tags',[]))
        out.append('<article class="panel"><h3>'+label+'</h3><p>'+E(t[13])+' · '+E(publisher)+' · '+E(row['year'])+' · '+E(row['partition'])+'</p><p>'+tags+'</p><p><a rel="noopener noreferrer" href="'+E(url)+'">'+E(t[15])+'</a> · '+rg.links(sorted(rg.archive_refs(row)))+'</p><details><summary>'+E(t[14])+'</summary><pre style="white-space:pre-wrap;overflow-wrap:anywhere">'+E(json.dumps(row['fields'],ensure_ascii=False,indent=2))+'</pre><small>SHA-256 '+E(row['rowSha256'])+'</small></details><small>'+E(row['licenseNotice'])+'</small></article>')
    if not h['entries']:out.append('<p>'+E(t[19])+'</p>')
    p=h['page'];pages=h['pages']
    pager=([('<a href="'+link(archive_page=p-1)+'">'+E(t[11])+'</a>')] if p>1 else [])+['<a href="'+link(archive_page=i)+'">'+E(i)+'</a>' for i in o.page_numbers(p,pages)]+([('<a href="'+link(archive_page=p+1)+'">'+E(t[12])+'</a>')] if p<pages else [])
    out.append('<p>'+E(t[10])+' '+num(p)+'/'+num(pages)+' · '+' · '.join(pager)+'</p></section>')
    return ''.join(out)
