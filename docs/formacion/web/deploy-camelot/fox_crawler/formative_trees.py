"""Formative navigation from the conceptual Top144 Atlas, independent of live sources."""
from pathlib import Path
import html
import json
import re
from functools import lru_cache
from urllib.parse import urlencode

ROOT=Path(__file__).resolve().parent.parent/'data'
ATLAS='https://fox.ask-jeeves.pro'
STEPS=('observar','hipotesis','evidencia','contraste','propuesta-reversible','defender')
DISCIPLINES=('datos','sistemas','monitorizacion','analisis_riesgos')
SAFE_ID=re.compile(r'[a-z0-9_-]{1,80}\Z')
ESC=lambda v:html.escape(str(v),quote=True)

@lru_cache(maxsize=1)
def load():
    """Validate editorial table against the two immutable source catalogs."""
    data=json.loads((ROOT/'formative-trees-v1.json').read_text())
    a=json.loads((ROOT/'top144-alertas.json').read_text())['avisos']
    l=json.loads((ROOT/'top144-mantenimiento.json').read_text())['piezas']
    if len(a)!=144 or len(l)!=144 or data['schema']!='fox.formative-trees.v1':
        raise ValueError('Atlas or formative schema')
    for group in (a,l):
        if len({x['codigo'] for x in group})!=144:
            raise ValueError('Duplicate Atlas code')
    roots=data['roots']
    if tuple(x['id'] for x in roots)!=DISCIPLINES:
        raise ValueError('Unexpected disciplines')
    seen_alert=set(); seen_linux=set(); seen_leaf=set()
    for di,d in enumerate(roots):
        if len(d['themes'])!=6 or len({x['id'] for x in d['themes']})!=6:
            raise ValueError('Six unique themes required')
        for ti,t in enumerate(d['themes']):
            if not SAFE_ID.fullmatch(t['id']) or not SAFE_ID.fullmatch(t['tag']):
                raise ValueError('Unsafe theme ID')
            if tuple(x['step'] for x in t['leaves'])!=STEPS:
                raise ValueError('Unexpected formative steps')
            for si,leaf in enumerate(t['leaves']):
                i=di*36+si*6+ti
                rec,maint=a[i],l[i]
                if (leaf['alert']!={'code':rec['codigo'],'title':rec['titulo']}
                    or leaf['maintenance']!={'code':maint['codigo'],'title':maint['nombre']}
                    or rec['disciplina']!=d['id'] or maint['disciplina']!=d['id']
                    or leaf['order']!=si+1):
                    raise ValueError('Atlas binding mismatch')
                if (leaf['id'] in seen_leaf or rec['codigo'] in seen_alert or maint['codigo'] in seen_linux):
                    raise ValueError('Duplicate formative binding')
                seen_leaf.add(leaf['id']);seen_alert.add(rec['codigo']);seen_linux.add(maint['codigo'])
    if len(seen_alert)!=144 or len(seen_linux)!=144:
        raise ValueError('Incomplete Atlas')
    return data

@lru_cache(maxsize=1)
def atlas_tags():
    return {leaf[k]['code']:(d['tag'],t['tag']) for d in load()['roots'] for t in d['themes'] for leaf in t['leaves'] for k in ('alert','maintenance')}

def query(discipline='',theme=''):
    data=load()
    roots=[d for d in data['roots'] if not discipline or d['id']==discipline]
    if not roots or (theme and not discipline):
        raise ValueError('Unknown discipline or missing discipline for theme')
    filtered=[]
    for d in roots:
        themes=[t for t in d['themes'] if not theme or t['id']==theme]
        if not themes:
            raise ValueError('Unknown theme')
        filtered.append({**d,'themes':themes})
    return {**data,'roots':filtered,'filter':{'discipline':discipline,'theme':theme}}

def href(path,**params):
    return ESC(path+('?' + urlencode({k:v for k,v in params.items() if v}) if any(params.values()) else ''))

def atlas_url(code):
    if not re.fullmatch(r'(CRIT|LINUX)-[0-9]{3}',code):
        raise ValueError('Atlas code')
    return ATLAS+'/ficha-'+code.lower()+'.html'

def render(discipline='',theme='',dossier_html=''):
    data=query(discipline,theme)
    pieces=[]
    for d in data['roots']:
        dh=href('/noc-formacion.html',discipline=d['id'])
        pieces.append(f'<section><h2><a href="{dh}">{ESC(d["label"])}</a></h2>')
        for t in d['themes']:
            th=href('/noc-formacion.html',discipline=d['id'],theme=t['id'])
            obs=href(ATLAS+'/observatorio.html',tag=t['tag'])
            hist=href(ATLAS+'/noc-archivo.html',tag=t['tag'])
            cloud=href('/noc-etiquetas.html',tag=t['tag'])
            pieces.append(f'<details{" open" if theme else ""}><summary><strong><a href="{th}">{ESC(t["label"])}</a></strong> · 6 pasos · <a href="{th}#dossier">Dossier documental</a></summary><p><a href="{obs}">Observatorio · etiqueta documental</a> · <a href="{hist}">Archivo histórico · etiqueta documental</a> · <a href="{cloud}">Lecturas y nube temática</a></p><ol>')
            for leaf in t['leaves']:
                a,l=leaf['alert'],leaf['maintenance']
                pieces.append(f'<li><h3>{ESC(leaf["stepLabel"])}</h3><p><a href="{ESC(atlas_url(a["code"]))}">{ESC(a["code"])} · {ESC(a["title"])}</a><br><a href="{ESC(atlas_url(l["code"]))}">{ESC(l["code"])} · {ESC(l["title"])}</a></p><p>{ESC(leaf["question"])}</p></li>')
            pieces.append('</ol></details>')
        pieces.append('</section>')
    nav=' · '.join(f'<a href="{href("/noc-formacion.html",discipline=d["id"])}">{ESC(d["label"])}</a>' for d in load()['roots'])
    return f'''<!doctype html><html lang="es"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="referrer" content="no-referrer"><title>Árboles formativos · FOX</title><style>body{{background:#132033;color:#eff7ff;font:1rem/1.55 system-ui,sans-serif;margin:0}}main{{max-width:72rem;padding:1.5rem;margin:auto}}a{{color:#9ee8ff}}section{{border:1px solid #315776;padding:1rem;margin:1rem 0;border-radius:.4rem}}details{{padding:.5rem;border-bottom:1px solid #315776}}summary{{cursor:pointer}}h1,h2,h3{{line-height:1.25}}li{{margin-block:1rem}}.notice{{border-left:4px solid #9ee8ff;padding:1rem;background:#1b3350}}a:focus{{outline:2px solid #fff}}</style></head><body><main><p>FOX // CÁTEDRA</p><h1>Árboles formativos</h1><nav aria-label="Disciplinas"><a href="/catedra/">Cátedra · mapa mental</a> · <a href="/noc-etiquetas.html">Nube compartida</a> · <a href="/noc-formacion.html">Todas</a> · {nav} · <a href="{href('/noc-formacion.json',discipline=discipline,theme=theme)}">JSON</a></nav><p class="notice">{ESC(data['scope'])} El orden orienta la lectura, no califica ni dicta el desenlace. Las referencias documentales pueden estar vacías.</p><p>4 disciplinas · 24 ramas · 144 itinerarios · 288 referencias conceptuales del Atlas.</p>{dossier_html}{''.join(pieces)}</main></body></html>'''
