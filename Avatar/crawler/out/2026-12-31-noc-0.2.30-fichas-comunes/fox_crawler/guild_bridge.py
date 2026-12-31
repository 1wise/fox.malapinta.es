"""Read-only Guild view of the existing NOC publication snapshot."""
from __future__ import annotations
from urllib.parse import urlencode
import html
from . import observatory as o, library as lib
NOC='https://fox.ask-jeeves.pro'
TEXT={
 'es':{'title':'Observatorio documental en vivo','home':'Guild','library':'Biblioteca de editores','rag':'Taller RAG','source':'Fuente original','detail':'Ficha y contexto','status':'Estado documental','none':'No hay instantánea disponible; no se muestran ceros ficticios.','note':'Referencias de publicaciones externas, no incidentes del Guild ni casos formativos de Avatar. Los documentos permanecen en su editor.','total':'Referencias distintas','enriched':'Fichas enriquecidas','channels':'Canales habilitados','date':'Generada','page':'Página','all':'Todas','tag':'Etiqueta','noresult':'No hay referencias en esta vista. No significa ausencia de alertas.','librarycount':'Referencias bibliográficas','last':'Último intento','play':'Juego FOX T42'},
 'ca':{'title':'Observatori documental en directe','home':'Gremi','library':'Biblioteca d’editors','rag':'Taller RAG','source':'Font original','detail':'Fitxa i context','status':'Estat documental','none':'No hi ha cap instantània disponible; no es mostren zeros ficticis.','note':'Referències de publicacions externes, no incidents del gremi ni casos formatius d’Avatar. Els documents es mantenen a l’editor.','total':'Referències diferents','enriched':'Fitxes enriquides','channels':'Canals habilitats','date':'Generada','page':'Pàgina','all':'Totes','tag':'Etiqueta','noresult':'No hi ha referències en aquesta vista. No implica absència d’alertes.','librarycount':'Referències bibliogràfiques','last':'Darrer intent','play':'Joc FOX T42'},
 'fr':{'title':'Observatoire documentaire en direct','home':'Guilde','library':'Bibliothèque des éditeurs','rag':'Atelier RAG','source':'Source originale','detail':'Fiche et contexte','status':'État documentaire','none':'Instantané indisponible ; aucun zéro fictif.','note':'Références de publications externes, ni incidents de la guilde ni cas fictifs d’Avatar. Les documents restent chez leurs éditeurs.','total':'Références distinctes','enriched':'Fiches enrichies','channels':'Canaux activés','date':'Généré','page':'Page','all':'Toutes','tag':'Étiquette','noresult':'Aucune référence dans cette vue. Cela ne signifie pas absence d’alertes.','librarycount':'Références bibliographiques','last':'Dernière tentative','play':'Jeu FOX T42'},
 'en':{'title':'Live documentary observatory','home':'Guild','library':'Publisher library','rag':'RAG workshop','source':'Original source','detail':'Record and context','status':'Documentary status','none':'Snapshot unavailable; no fictional zero counts.','note':'References to external publications, not Guild incidents or fictional Avatar cases. Documents stay with their publishers.','total':'Distinct references','enriched':'Enriched records','channels':'Enabled channels','date':'Generated','page':'Page','all':'All','tag':'Tag','noresult':'No references in this view. This does not mean there are no alerts.','librarycount':'Bibliographic references','last':'Last attempt','play':'FOX T42 game'}
}
def esc(x):return html.escape(str(x or ''),quote=True)
def href(lang='es',**kw):return '/noc-observatorio.html?'+esc(urlencode(dict(lang=lang,**{k:v for k,v in kw.items() if v is not None})))
def external(url,title):
    return f'<a href="{esc(url)}" rel="noopener noreferrer">{esc(title)}</a>' if lib.safe_url(url) else esc(title)
def render(snapshot,lang='es',tag=None,page=1,ficha=None,source=None,search=None,common=""):
    common_header,marker,common_body=common.partition('<section class="panel" id="archivo-integrado">')
    common_body=marker+common_body
    t=TEXT[lang]
    nav=f'<p><a href="/">{esc(t["home"])}</a> · <a href="/noc-biblioteca.html">{esc(t["library"])}</a> · <a href="/noc-archivo.html">Archivo histórico</a> · <a href="/noc-formacion.html">Árboles formativos</a> · <a href="/noc-etiquetas.html">Nube común</a> · <a href="{NOC}/taller-rag.html">{esc(t["rag"])}</a> · <a href="https://fox.t42.pro/">{esc(t["play"])}</a> · <a href="{NOC}/observatorio.html">FOX Ask-Jeeves NOC</a></p>'
    langs=' '.join(f'<a href="{href(k,tag=tag,page=page,ficha=ficha,source=source,q=search)}" lang="{k}">{k.upper()}</a>' for k in TEXT)
    head=f'''<!doctype html><html lang="{lang}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{esc(t['title'])} · Fox Malapinta</title><link rel="icon" href="/img/zorro.svg"><style>
:root{{color-scheme:dark;--bg:#0a0f17;--p:#101a28;--line:#34465b;--text:#e8ecf1;--accent:#ff6e80;--cyan:#8ee4df}}*{{box-sizing:border-box}}body{{margin:0;background:var(--bg);color:var(--text);font:16px/1.55 system-ui,sans-serif;overflow-wrap:anywhere}}main{{max-width:1100px;margin:auto;padding:20px}}a{{color:var(--cyan)}}h1{{font-size:clamp(1.7rem,4vw,2.5rem);line-height:1.15}}h2{{font-size:1.2rem}}.panel{{background:var(--p);border:1px solid var(--line);border-radius:8px;padding:16px;margin:12px 0}}.meta{{color:#b9c5d1;font-size:.9rem}}.grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(165px,1fr));gap:10px}}.stat{{display:block;font-size:1.6rem;color:var(--accent);font-weight:bold}}.tags a{{display:inline-block;border:1px solid var(--line);border-radius:4px;padding:5px 8px;margin:2px}}.notice{{border-left:4px solid var(--accent);padding:12px;background:#20151d}}footer{{border-top:1px solid var(--line);padding-top:12px}}</style></head><body><main><p class="meta">FOX MALAPINTA / ASK-JEEVES NOC</p><h1>{esc(t['title'])}</h1>{nav}<p>{langs}</p>{common_header}<p class="notice">{esc(t['note'])}</p>'''
    try:nd=lib.counts(lib.data())[2]; library_info=f'<p><a href="/noc-biblioteca.html">{esc(t["library"])}</a> · {nd} {esc(t["librarycount"])} · <a href="/noc-biblioteca-postquantum.html">PostQuantum</a></p>'
    except (OSError,ValueError,KeyError):library_info=f'<p><a href="/noc-biblioteca.html">{esc(t["library"])}</a></p>'
    if snapshot is None:return head+'<div class="panel">'+esc(t['none'])+'</div>'+library_info+common_body+'</main></body></html>'
    q=o.query(snapshot,tag,page,ficha,source,search)
    last=q.get('lastAttempt')
    top='<p class="meta">This product uses data from the NVD API but is not endorsed or certified by the NVD.</p><div class="grid">'+''.join(f'<div class="panel"><span class="stat">{int(n)}</span>{esc(k)}</div>' for (n,k) in [(q['totalDistinct'],t['total']),(q.get('totalEnrichedCount',q.get('enrichedCount',0)),t['enriched']),(len(q['enabledSourceIds']),t['channels'])])+'</div>'
    top+=f'<p class="meta">{esc(t["date"])}: {esc(q["generatedAt"])} · {esc(t["last"])}: {esc(last.get("at") if last else "—")} · {esc(last.get("source_id") if last else "—")}</p>'+library_info
    top+='<div class="tags"><a href="'+href(lang)+'">'+esc(t['all'])+'</a>'+''.join(f'<a href="{href(lang,tag=k,source=source,q=search)}">{esc(o.LABELS.get(k,k))} · {n}</a>' for k,n in sorted(q['tagCounts'].items(),key=lambda x:(-x[1],x[0])))+'</div>'
    top+=o.enrichment_panel(q).replace('/observatorio.html?','/noc-observatorio.html?')
    top+='<div id="fichas-recientes"></div>'+o.search_form(q,'/noc-observatorio.html',tag,source,search,lang)
    cards=''
    for e in q['entries']:
        cards+=f'<article class="panel"><h2><a href="{href(lang,ficha=e["id"])}">{esc(e["title"])}</a></h2><p class="meta">{esc(e["publisher"])} · {esc(e["published"] or "—")} · {esc(e["licence"])}</p>'
        if ficha:
            cards+=o.render_document(e)+o.tag_evidence(e)+('' if any(e.get(k) for k in ('nvdMetadata','securityFixes','kevMetadata','intelMetadata','debianMetadata','bodhiMetadata','osvMetadata','altMetadata','nvidiaMetadata','oesaModified')) else o.render_detail(e.get('detail')))
            if e.get('manufacturerReference'):cards+='<p>'+external(e['manufacturerReference'],'Referencia oficial del fabricante citada por NVD')+'</p>'
            cards+=f'<p class="meta">SHA-256 {esc(e.get("metadataSha256"))}</p>'
        if not ficha:cards+=o.structured_summary(e)
        cards+='<p class="tags">'+''.join(f'<a href="{href(lang,tag=k,source=source,q=search)}">{esc(o.LABELS.get(k,k))}</a>' for k in e['tags'])+'</p>'
        cards+=f'<p>{external(e["url"],t["source"])} · {external(e["rightsEvidence"],e["licence"])} · <a href="{href(lang,ficha=e["id"])}">{esc(t["detail"])}</a></p></article>'
    if not cards:cards='<p>'+esc(t['noresult'])+'</p>'
    pager=' · '.join(f'<a href="{href(lang,tag=tag,page=p,source=source,q=search)}">{p}</a>' for p in o.page_numbers(page,q['pages']))
    return head+top+cards+f'<p>{esc(t["page"])} {page}/{q["pages"]} · {pager}</p>{common_body}<footer><a href="/noc-observatorio.json">JSON · observatorio</a> · <a href="/noc-biblioteca.json">JSON · biblioteca</a></footer></main></body></html>'
