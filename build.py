#!/usr/bin/env python3
# Timestamp: 2026-12-26 | Version: G1.10 | Author & Credits: https://www.alawise.es/1-s
"""Build the site and a standalone edition from an explicit public file list."""
from base64 import b64encode
from hashlib import sha256
import json, shutil, os
from pathlib import Path
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED
os.chdir(Path(__file__).resolve().parent)
src,out=Path('src'),Path('public')
rutas=['','tablon','analista','academia','biblioteca','libros','linux','trayectoria','alertas','mantenimiento','avatar','federacion','comunidad','carta','cuenta','descargas']
idiomas=['es','ca','fr','en']
medios=['img/zorro.svg','img/valle.webp','img/estampas.webp','img/sello.webp',
        'fonts/dmsans.woff','fonts/newsreader-OFL.txt','fonts/dmsans-OFL.txt']
colecciones=['datos/top20-alertas-criticas.json','datos/top20-linux-mantenimiento.json']
datos=colecciones+['datos/catalogo.json','datos/fuentes.json',
       'esquemas/catalogo.json','esquemas/alerta.json','avatar/ejemplo.json','esquemas/avatar.json']+['datos/'+i+'.json' for i in idiomas[1:]]+['i18n/'+i+'.json' for i in idiomas]
publicos=medios+datos+['control.js','ficha.js','oficio.js','curriculum.js','libros.js','avatar.js','canal.js','colecciones.js','app.js','cuentas.js','style.css']
cab='// Timestamp: 2026-12-26 | Version: G1.10 | Author & Credits: https://www.alawise.es/1-s\n'
def leer(p):return (src/p).read_text(encoding='utf8')
def obj(p):return json.loads(leer(p+'.json'))
def volcar(p,v):
    p=out/p
    p.parent.mkdir(exist_ok=True,parents=True)
    p.write_text(v,encoding='utf8',newline='\n')
def uri(p):
    mime={'.webp':'image/webp','.woff':'font/woff','.svg':'image/svg+xml'}[Path(p).suffix]
    return 'data:'+mime+';base64,'+b64encode((src/p).read_bytes()).decode()
def script(data):
    return cab+'const GUILD='+json.dumps(data,ensure_ascii=False,separators=(',',':')).replace('<','\\u003c')+';'
def manifiesto(rutas):
    return json.dumps(dict(edicion='G1.10',demo=True,fecha='2026-12-26',algoritmo='SHA-256',
        archivos={str(p):sha256((out/p).read_bytes()).hexdigest() for p in sorted(rutas)}),
        ensure_ascii=False,indent=2)+'\n'
def plantilla(head,scripts,csp):
    return leer('index.html').replace('@@HEAD@@',head).replace('@@SCRIPT_TAGS@@',scripts).replace('@@SCRIPT@@',csp).replace('@@CONNECT@@',"'self'" if csp=="'self'" else "'none'")
def zip_repro(path,archivos):
    with ZipFile(path,'w') as z:
        for k,v in sorted(archivos.items()):
            info=ZipInfo(k,(2026,12,26,0,0,0))
            info.create_system=3
            info.external_attr=(0o100755 if k.endswith('.sh') else 0o100644)<<16
            z.writestr(info,v.read_bytes(),compress_type=ZIP_DEFLATED,compresslevel=9)
def build():
    if out.is_symlink():raise RuntimeError('Unexpected symlink')
    if out.exists():shutil.rmtree(out)
    for ruta in publicos:
        (out/ruta).parent.mkdir(exist_ok=True,parents=True)
        shutil.copyfile(src/ruta,out/ruta)
    # The installer contains no issued credentials or environment state.
    kit={Path(k).name:src/k for k in ['avatar.js','avatar/enviar.mjs','avatar/README.md',
        'avatar/ejemplo.json','esquemas/avatar.json','package.json']}
    zip_repro(out/'avatar/kit.zip',kit)
    data=dict(alertas=obj('datos/top20-alertas-criticas'),mantenimiento=obj('datos/top20-linux-mantenimiento'),
              ejemplo=obj('avatar/ejemplo'),ui={l:obj('i18n/'+l) for l in idiomas},trad={l:obj('datos/'+l) for l in idiomas[1:]},
              cat=obj('datos/catalogo'),fuentes=obj('datos/fuentes'),esq=obj('esquemas/catalogo'))
    assert all(d.keys()==data['ui']['es'].keys() for d in data['ui'].values())
    volcar('datos.js',script(data))
    for r in rutas:
        p='../' if r else './'
        head=f'<link rel="icon" href="{p}img/zorro.svg"><link rel="stylesheet" href="{p}style.css">'
        scripts=''.join(f'<script src="{p}{k}.js"></script>' for k in ['datos','control','ficha','oficio','curriculum','libros','avatar','canal','colecciones','cuentas','app'])
        volcar(Path(r)/'index.html',plantilla(head,scripts,"'self'"))
    # Route shells are public. Use absolute paths for deep links without a slash.
    shell=(out/'index.html').read_text().replace('="./','="/')
    Path('worker/shell.mjs').write_text(cab+'export const rutas='+json.dumps(['/'+r if r else '' for r in rutas])+';\nexport const plantilla='+json.dumps(shell)+';\n')
    # The offline manifest covers only the bundled public documents. It never
    # refers to itself or to a containing file, so there is no circular hash.
    data['img']={'sello':uri('img/sello.webp')}
    data['recursos']={n:leer(n) for n in colecciones+['datos/catalogo.json','esquemas/catalogo.json','esquemas/alerta.json','avatar/ejemplo.json','esquemas/avatar.json']}
    data['recursos']['manifiesto.json']=manifiesto(data['recursos'])
    css=leer('style.css')
    for m in medios:
        if 'url('+m+')' in css:css=css.replace('url('+m+')','url('+uri(m)+')')
    css+='\n/*\n'+leer('fonts/newsreader-OFL.txt')+leer('fonts/dmsans-OFL.txt')+'*/'
    js=script(data)+'\n'+leer('control.js')+'\n'+leer('ficha.js')+'\n'+leer('oficio.js')+'\n'+leer('curriculum.js')+'\n'+leer('libros.js')+'\n'+leer('avatar.js')+'\n'+leer('canal.js')+'\n'+leer('colecciones.js')+'\n'+leer('app.js')
    assert '</script' not in js.lower() and 'url(img/' not in css
    head='<link rel="icon" href="'+uri('img/zorro.svg')+'"><style>'+css+'</style>'
    csp="'sha256-"+b64encode(sha256(js.encode()).digest()).decode()+"'"
    volcar('guild-offline.html',plantilla(head,'<script>'+js+'</script>',csp))
    items={p.relative_to(out).as_posix():p for p in out.rglob('*') if p.is_file()}
    volcar('manifiesto.json',manifiesto(items))
    items['manifiesto.json']=out/'manifiesto.json'
    return items
if __name__=='__main__':
    archivos=build()
    print('Static output:',len(archivos),'files')
    if os.environ.get('GUILD_EXPORT'):
        folder=Path(os.environ['GUILD_EXPORT']).resolve()
        folder.mkdir(parents=True,exist_ok=True)
        posts={'public/'+k:v for k,v in archivos.items()}
        posts.update({'src/'+k:src/k for k in publicos+['avatar/enviar.mjs','avatar/README.md','index.html','package.json','fonts/newsreader.woff']})
        posts.update({k:Path(k) for k in ['build.py','README.md','test.mjs','test-guild.mjs','test-libros.mjs','test-oficio.mjs','test-avatar.mjs','test-colecciones.mjs','package.json','package-lock.json','vite.config.ts','tsconfig.json','hosting.example.json','.npmrc','.gitignore']})
        for d in ['drizzle','worker','app','scripts','vendor']:
            posts.update({p.as_posix():p for p in Path(d).rglob('*') if p.is_file() and not p.is_symlink() and p.suffix in ('.sh','.ts','.tsx','.mjs','.css','.sql','.md','.LICENSE')})
        # Export only the reviewed sender documents and configuration templates.
        for k in ['README.md','OPERACION.md','fox-avatar.conf','fox-avatar.service','fox-avatar.timer']:
            posts['Avatar/'+k]=Path('Avatar')/k
        zip_repro(folder/'Fox-Malapinta-Guild-G1.zip',posts)
