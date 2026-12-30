#!/usr/bin/env python3
"""Build a distinct native preview. The Sites and standalone builds stay intact."""
import hashlib, json, pathlib, shutil, subprocess, sys, re
root=pathlib.Path(__file__).resolve().parent.parent
subprocess.run([sys.executable,str(root/'build.py')],check=True)
src=root/'public'
out=root/'public-native'
if out.is_symlink(): raise RuntimeError('Unexpected output link')
if out.exists(): shutil.rmtree(out)
shutil.copytree(src,out)
p=out/'datos.js'
prefix,raw=p.read_text().split('const GUILD=',1)
d=json.loads(raw.rstrip().removesuffix(';'))
d['revisionLocal']=True
d['maintenanceChannels']=json.loads((root/'src/datos/canales-mantenimiento.json').read_text())
shutil.copyfile(root/'src/datos/canales-mantenimiento.json',out/'datos/canales-mantenimiento.json')
shutil.copyfile(root/'src/esquemas/mantenimiento-canales.json',out/'esquemas/mantenimiento-canales.json')
d['top144']={
    'alerts':json.loads((root/'src/catalogo-top144/top144-alertas.json').read_text()),
    'maintenance':json.loads((root/'src/catalogo-top144/top144-mantenimiento.json').read_text())
}
(out/'revision').mkdir(exist_ok=True)
for name in ('index.html','review.css','review.js','review-core.js'):
    shutil.copyfile(root/'src'/'revision'/name,out/'revision'/name)
(out/'catalogo-top144').mkdir(exist_ok=True)
for name in ('index.html','catalogo.js','catalogo.css','top144-alertas.json','top144-mantenimiento.json'):
    shutil.copyfile(root/'src'/'catalogo-top144'/name,out/'catalogo-top144'/name)
labels={
'es':('Entrar en Camelot','La identidad de acceso local y el cuaderno no se eliminan.'),
'ca':('Entra a Camelot','La identitat d’accés local i el quadern no s’eliminen.'),
'fr':('Se connecter à Camelot','L’identité locale et le carnet restent intacts.'),
'en':('Sign in to Camelot','The local login and notebook remain intact.')
}
atlas_labels={'es':'Alertas Top144','ca':'Alertes Top144','fr':'Alertes Top144','en':'Alerts Top144'}
for lang,(label,erase) in labels.items():
    d['ui'][lang]['alerts']=atlas_labels[lang]
    d['ui'][lang]['proto']=d['ui'][lang]['proto'].replace('G1.10','G1.16 Camelot · canales de mantenimiento')
    c=d['ui'][lang]['cuenta']
    c['signIn']=label
    c['erase']=c['erase'].replace(
        {'es':'La cuenta de ChatGPT y el cuaderno local seguirán intactos.',
        'ca':'El compte de ChatGPT i el quadern local es mantindran intactes.',
        'fr':'Le compte ChatGPT et le carnet local resteront intacts.',
        'en':'Your ChatGPT account and local notebook will stay intact.'}[lang],erase)
    (out/'i18n'/f'{lang}.json').write_text(json.dumps(d['ui'][lang],ensure_ascii=False,indent=2)+'\n')
p.write_text(prefix+'const GUILD='+json.dumps(d,ensure_ascii=False,separators=(',',':')).replace('<','\\u003c')+';')
for name in ('cuentas.js','libros.js'):
    p=out/name
    p.write_text(p.read_text().replace('/signin-with-chatgpt','/auth/login').replace('/signout-with-chatgpt','/auth/logout'))
p=out/'app.js'
p.write_text(p.read_text().replace('Fox Malapinta Guild · G1.10','Fox Malapinta Guild · G1.16 Camelot · canales de mantenimiento'))
for p in out.rglob('index.html'):
    html=p.read_text().replace('<meta name="referrer" content="no-referrer">','<meta name="referrer" content="same-origin">')
    html=re.sub(r'(src|href)="([^"]+\.(?:js|css))"',lambda m:m.group(1)+'="'+m.group(2)+'?v=g116"',html)
    p.write_text(html)
p=out/'manifiesto.json'
m=json.loads(p.read_text())
m['edicion']='G1.16-camelot-canales-mantenimiento'
m['archivos']={f.relative_to(out).as_posix():hashlib.sha256(f.read_bytes()).hexdigest()
    for f in sorted(out.rglob('*')) if f.is_file() and f!=p}
p.write_text(json.dumps(m,ensure_ascii=False,indent=2)+'\n')
print('Native preview:',out,len(m['archivos'])+1,'files')
