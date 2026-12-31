"""Read-only status and publication service; all writes remain local operator actions."""
import json, os
from pathlib import Path
from typing import Annotated
from functools import lru_cache
from threading import Lock
from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import HTMLResponse, JSONResponse
from . import observatory as o
from . import worker as w
from . import tag_engine, common_catalog as cc
app=FastAPI(title='Fox Ask-Jeeves NOC',version='0.2.30',docs_url=None,redoc_url=None,openapi_url=None)
STATE=Path(os.environ.get('FOX_STATE','/var/lib/fox-ask-jeeves'))
CONFIG=Path(os.environ.get('FOX_CONFIG','/etc/fox-ask-jeeves/config.json'))
@app.get('/health')
@app.get('/api/v1/health')
def health():
    if not all((STATE/'public'/x).is_file() for x in ('status.json','observatorio.json')):raise HTTPException(status_code=503,detail='No status snapshot')
    return {'status':'ok','service':'fox-ask-jeeves','version':'0.2.30','mode':'documentary'}
@app.get('/api/v1/status')
def status():
    try:return json.loads((STATE/'public/status.json').read_text(encoding='utf-8'))
    except (OSError,ValueError):raise HTTPException(status_code=503,detail='No status snapshot')
@lru_cache(maxsize=2)
def tagged_snapshot(path,inode,mtime,size):
    data=json.loads(path.read_text(encoding="utf-8"))
    if data.get('tagConfigurationSha256')==tag_engine.registry()[2]:
        return data
    # Backward compatibility with older snapshots during the next local tick.
    return tag_engine.snapshot(data)
snapshot_lock=Lock()
def read_public(for_export=False):
    try:
        ids,_=w.config(CONFIG);withheld=set(json.loads(CONFIG.read_text()).get('withheldUrls',[]))
        path=STATE/'public/observatorio.json'; st=path.stat()
        with snapshot_lock:
            st=path.stat()
            d=tagged_snapshot(path,st.st_ino,st.st_mtime_ns,st.st_size)
        # Fail closed if a changed config has not yet been incorporated into the snapshot.
        denied={o.canonical_key(u) for u in withheld}
        if set(d['enabledSourceIds'])!=set(ids) or (denied and any(o.canonical_key(e['url']) in denied for e in d['entries'])):raise ValueError('configuration changed; rebuild pending')
        if not for_export:
            from .git_feed import public_access
            from .observatory import load_policy
            policies=load_policy()
            if any(not public_access(e) or not public_access(policies.get(e.get('sourceId'),{})) for e in d['entries']):raise ValueError('non-public record in public snapshot')
        return d
    except (OSError,ValueError,KeyError,TypeError):raise HTTPException(status_code=503,detail='Public snapshot unavailable; retry after next local tick')
def params(tag,page,ficha,data,source=None,search=None):
    if source and source not in data["enabledSourceIds"]:raise HTTPException(404,"Unknown source")
    if tag and tag not in o.LABELS:raise HTTPException(404,'Unknown tag')
    if ficha and not any(e['id']==ficha for e in data['entries']):raise HTTPException(404,'Unknown record')
    if page>o.query(data,tag,1,ficha,source,search)['pages']:raise HTTPException(404,'Unknown page')
@app.get('/observatorio.html',response_class=HTMLResponse)
def public_html(tag:str|None=None,page:int=Query(1,ge=1),ficha:str|None=None,source:str|None=None,q:Annotated[str,Query(max_length=160)]="",archive_source:str='auto',archive_year:str='',archive_page:int=1):
    d=read_public();params(tag,page,ficha,d,source,q)
    try:
        common='' if ficha else cc.render(cc.snapshot(STATE,d,source,tag,q,archive_source,archive_year,archive_page),'/observatorio.html',recent_entries=o.query(d,tag,page,ficha,source,q)['entries'],recent_page=page)
    except ValueError as exc:raise HTTPException(400,str(exc))
    return HTMLResponse(o.render(d,tag,page,ficha,source=source,search=q,common=common),headers={'Cache-Control':'no-store','Content-Security-Policy':"default-src 'none'; style-src 'self' 'unsafe-inline'; img-src 'self'; base-uri 'none'; frame-ancestors 'none'; form-action 'self'"})
@app.get('/observatorio.json')
def public_json(tag:str|None=None,page:int=Query(1,ge=1),ficha:str|None=None,source:str|None=None,q:Annotated[str,Query(max_length=160)]="",corpus:str="recent",archive_source:str="auto",archive_year:str="",archive_page:int=1):
    d=read_public();params(tag,page,ficha,d,source,q)
    r=o.query(d,tag,page,ficha,source,q)
    if corpus=='common' and not ficha:
        try:r['commonCatalog']=cc.snapshot(STATE,d,source,tag,q,archive_source,archive_year,archive_page)
        except ValueError as exc:raise HTTPException(400,str(exc))
    elif corpus!='recent':raise HTTPException(400,'Unknown catalog scope')
    return JSONResponse(r,headers={'Cache-Control':'no-store'})

from . import live_views as lv
HEADERS={'Cache-Control':'no-store','Content-Security-Policy':"default-src 'none'; style-src 'self' 'unsafe-inline'; img-src 'self'; base-uri 'none'; frame-ancestors 'none'; form-action 'self'"}
def current_or_none():
    try:return read_public()
    except HTTPException:return None
@app.get('/informe.json')
def live_report():
    return JSONResponse(lv.report(current_or_none()),headers={'Cache-Control':'no-store'})
from . import rag
@app.get('/taller-rag.html',response_class=HTMLResponse)
def rag_page():
    h=HEADERS.copy();h['Content-Security-Policy']+="; form-action 'self'"
    return HTMLResponse(rag.page(),headers=h)
@app.get('/rag-export.html')
def rag_export(q:str=Query('',max_length=240),profile:str='all',collection:str='all',tag:Annotated[str,Query(max_length=64)]='',model:str='gemma',theme:str=''):
    try:d=rag.pick(q,profile,collection,tag,model,None if collection in ('catedra','catedra-v2') else current_or_none(),state=STATE,theme=theme)
    except ValueError as exc:raise HTTPException(400,str(exc))
    return JSONResponse(d,headers={'Cache-Control':'no-store','Content-Disposition':'attachment; filename="fox-rag.json"'})
from . import guild_bridge as gb
@app.get('/guild-observatorio.html',response_class=HTMLResponse)
def guild_view(lang:str='es',tag:str|None=None,page:int=Query(1,ge=1),ficha:str|None=None,source:str|None=None,q:Annotated[str,Query(max_length=160)]="",archive_source:str='auto',archive_year:str='',archive_page:int=1):
    if lang not in gb.TEXT:raise HTTPException(400,'Unknown language')
    d=current_or_none()
    if d is not None:params(tag,page,ficha,d,source,q)
    elif tag and tag not in o.LABELS:raise HTTPException(404,'Unknown tag')
    try:
        common='' if ficha else cc.render(cc.snapshot(STATE,d,source,tag,q,archive_source,archive_year,archive_page),'/noc-observatorio.html',lang,o.query(d,tag,page,ficha,source,q)['entries'] if d else (),page)
    except ValueError as exc:raise HTTPException(400,str(exc))
    return HTMLResponse(gb.render(d,lang,tag,page,ficha,source=source,search=q,common=common),headers=HEADERS)
@app.get('/biblioteca.json')
@app.get('/guild-biblioteca.json')
def guild_library():
    return JSONResponse(gb.lib.data(),headers={'Cache-Control':'no-store'})
@app.get('/noc-biblioteca.html',response_class=HTMLResponse)
def guild_library_home():return guild_library_page('')
@app.get('/noc-biblioteca-{part}.html',response_class=HTMLResponse)
def guild_library_page(part:str):
    name='biblioteca'+('-'+part if part else '')
    try:body=gb.lib.render(name)
    except FileNotFoundError:raise HTTPException(404,'Unknown editor')
    body=body.replace('href="/biblioteca','href="/noc-biblioteca').replace('href="/index.html"','href="/"').replace('href="/observatorio.html"','href="/noc-observatorio.html"').replace('href="/suscripciones.html','href="https://fox.ask-jeeves.pro/suscripciones.html').replace('href="/taller-rag.html"','href="https://fox.ask-jeeves.pro/taller-rag.html"').replace('href="/contacto.html"','href="https://t42.pro/contacto/?origen=fox-malapinta"').replace('href="/source-','href="https://fox.ask-jeeves.pro/source-').replace('href="/noc.css"','href="/noc-guild.css"').replace('href="/fox.svg"','href="/img/zorro.svg"')
    return HTMLResponse(body,headers=HEADERS)
# Public historical index, paginated and filtered by reuse rights; Debian is local only.
from fox_archive import archive as history
import sqlite3
def history_query(source,year,q,page,tag=""):
    try:
        with history.db(STATE/'archive',readonly=True) as c:
            return history.query(c,source,year,q,page,public=True,tag=tag)
    except ValueError:raise HTTPException(400,'Invalid archive query')
    except (OSError,sqlite3.Error):raise HTTPException(503,'Archive index unavailable')
@app.get('/noc-archivo.html',response_class=HTMLResponse)
def history_html(source:str='',year:str='',q:str=Query('',max_length=160),page:int=Query(1,ge=1,le=1000000),tag:Annotated[str,Query(max_length=64)]=''):
    return HTMLResponse(history.render(history_query(source,year,q,page,tag),source,year,q,tag),headers=HEADERS)
@app.get('/noc-archivo.json')
def history_json(source:str='',year:str='',q:str=Query('',max_length=160),page:int=Query(1,ge=1,le=1000000),tag:Annotated[str,Query(max_length=64)]=''):
    return JSONResponse(history_query(source,year,q,page,tag),headers={'Cache-Control':'no-store'})

from . import formative_trees as ft, tag_cloud as tc, formative_dossiers as fd
@app.get('/noc-formacion.html',response_class=HTMLResponse)
def formative_html(discipline:str=Query('',max_length=40),theme:str=Query('',max_length=80)):
    try:
        dossier=fd.render(fd.build(discipline,theme,current_or_none(),STATE)) if discipline and theme else ''
        return HTMLResponse(ft.render(discipline,theme,dossier),headers=HEADERS)
    except ValueError:raise HTTPException(400,'Unknown formative route')
@app.get('/noc-formacion.json')
def formative_json(discipline:str=Query('',max_length=40),theme:str=Query('',max_length=80)):
    try:
        data=ft.query(discipline,theme)
        if discipline and theme:data['dossier']=fd.build(discipline,theme,current_or_none(),STATE)
        return JSONResponse(data,headers={'Cache-Control':'no-store'})
    except ValueError:raise HTTPException(400,'Unknown formative route')
@app.get('/noc-etiquetas.html',response_class=HTMLResponse)
def cloud_html(tag:Annotated[str,Query(max_length=64)]=''):
    try:return HTMLResponse(tc.render(tc.snapshot(current_or_none(),STATE,tag)),headers=HEADERS)
    except ValueError:raise HTTPException(400,'Unknown tag')
@app.get('/noc-etiquetas.json')
def cloud_json(tag:Annotated[str,Query(max_length=64)]=''):
    try:return JSONResponse(tc.snapshot(current_or_none(),STATE,tag),headers={'Cache-Control':'no-store'})
    except ValueError:raise HTTPException(400,'Unknown tag')

# Read-only reference navigation; explicit, constrained documentary queue.
from . import reference_graph as rg, reference_cache as rc, bugzilla_cache as bc
from fastapi import Request
from fastapi.responses import RedirectResponse
from urllib.parse import parse_qs
@app.get('/noc-referencia.html',response_class=HTMLResponse)
def reference_html(ref:str=Query('',max_length=64),page:int=Query(1,ge=1,le=100000)):
    try:return HTMLResponse(rg.render(rg.query(STATE,current_or_none(),ref,page)) if ref else rg.render_overview(rg.overview(STATE,current_or_none())),headers=HEADERS)
    except ValueError:raise HTTPException(400,'Invalid reference')
@app.get('/noc-referencia.json')
def reference_json(ref:str=Query('',max_length=64),page:int=Query(1,ge=1,le=100000)):
    try:return JSONResponse(rg.query(STATE,current_or_none(),ref,page) if ref else rg.overview(STATE,current_or_none()),headers={'Cache-Control':'no-store'})
    except ValueError:raise HTTPException(400,'Invalid reference')
@app.post('/noc-referencia-solicitar')
async def reference_request(request:Request):
    # No raw URL, credentials, personal identity, or automatic request on GET/prefetch.
    host=request.headers.get('host','')
    if host not in ('fox.ask-jeeves.pro','fox.malapinta.es') or request.headers.get('origin') not in (None,'https://'+host):raise HTTPException(403,'Origin')
    if request.headers.get('content-type','').split(';')[0]!='application/x-www-form-urlencoded':raise HTTPException(415,'Form only')
    try:
        n=int(request.headers.get('content-length','0'))
        if not 1<=n<=512:raise ValueError('size')
        body=await request.body()
        if len(body)>512:raise ValueError('size')
        q=parse_qs(body.decode('ascii'),strict_parsing=True,max_num_fields=1)
        if set(q)!={'ref'} or len(q['ref'])!=1:raise ValueError('form')
        ref=rg.normalize_ref(q['ref'][0])
        d=rg.query(STATE,current_or_none(),ref,1)
        if rg.trackers.matches(ref):bc.request(STATE,ref,d['canRequest'])
        else:rc.request(STATE,ref,d['canRequest'])
        return RedirectResponse(rg.href(ref),status_code=303)
    except ValueError:raise HTTPException(400,'Reference unavailable or invalid')
    except (OSError,sqlite3.Error):raise HTTPException(503,'Queue unavailable')

@app.get('/{page_name}.html',response_class=HTMLResponse)
def live_document(page_name:str):
    h=HEADERS.copy()
    if page_name=='contacto':
        h['Content-Security-Policy']+='; frame-src https://t42.pro'
    try:return HTMLResponse(lv.render_doc(page_name,current_or_none()),headers=h)
    except FileNotFoundError:raise HTTPException(404,'Unknown document')

# Private, authenticated service-to-service route. Public Nginx /api/ remains closed.
from fastapi import Header
from . import labyrinth_rag as lr

@app.post('/api/v1/labyrinth/rag')
def labyrinth_rag(request: lr.Request, authorization: Annotated[str | None, Header()] = None):
    if not lr.authorized(authorization):
        raise HTTPException(401, 'Unauthorized')
    try:
        return JSONResponse(lr.retrieve(request, read_public), headers={'Cache-Control':'no-store'})
    except ValueError:
        raise HTTPException(503, 'Documentary corpus unavailable')
