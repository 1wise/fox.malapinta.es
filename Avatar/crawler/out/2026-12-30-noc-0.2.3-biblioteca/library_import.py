#!/usr/bin/env python3
"""Local operator-only publication of approved public metadata; no email bodies."""
import argparse,json,os,tempfile,fcntl
from pathlib import Path
from fox_crawler import library
def add(path,manifest):
    if manifest.get('approved_public') is not True or set(manifest)!={'approved_public','publisherId','document'}:raise ValueError('Confirma localmente que son metadatos públicos revisados')
    x=library.validate_new(manifest['document'])
    with open(path.parent/'.biblioteca.lock','a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        d=json.loads(path.read_text())
        p=next((p for p in d['publishers'] if p['id']==manifest['publisherId']),None)
        if p is None:raise ValueError('Editor no registrado')
        if any(x['id']==a['id'] or x['url']==a['url'] for q in d['publishers'] for a in q['documents']):raise ValueError('Referencia duplicada')
        p['documents'].append(x)
        fd,tmp=tempfile.mkstemp(prefix='.biblioteca-',dir=path.parent)
        try:
            with os.fdopen(fd,'w',encoding='utf-8') as f:
                json.dump(d,f,ensure_ascii=False,indent=2);f.write('\n');f.flush();os.fsync(f.fileno())
            os.chmod(tmp,0o644)
            os.replace(tmp,path)
        finally:
            if os.path.exists(tmp):os.unlink(tmp)
if __name__=='__main__':
    pa=argparse.ArgumentParser();pa.add_argument('manifest',type=Path);args=pa.parse_args()
    if os.geteuid()!=0:raise SystemExit('Ejecutar con sudo; no existe API pública de escritura.')
    add(library.DATA,json.loads(args.manifest.read_text()))
    print('Referencia editorial publicada. No se descargó ni copió el documento.')
