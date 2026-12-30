#!/usr/bin/env python3
"""Preview editorial tags locally; never writes records or starts a crawl."""
import argparse,json
from collections import Counter
from pathlib import Path
from fox_crawler import tag_engine as engine
p=argparse.ArgumentParser(description='Simulación de clasificación FOX sin inferencia')
p.add_argument('--collection',choices=['observatorio','biblioteca','atlas'],default='biblioteca')
p.add_argument('--title',default='')
p.add_argument('--note',default='')
p.add_argument('--snapshot',type=Path)
a=p.parse_args()
if a.snapshot:
    raw=json.loads(a.snapshot.read_text())
    d=engine.snapshot(raw)
    print(json.dumps({'count':len(d['entries']),'before':dict(Counter(t for x in raw['entries'] for t in x['tags'])),'after':dict(Counter(t for x in d['entries'] for t in x['tags'])),'entries':[{'id':x['id'],'tags':x['tags'],'tagEvidence':x['tagEvidence']} for x in d['entries']]},ensure_ascii=False,indent=2))
else:
    print(json.dumps(engine.classify(a.collection,fields={'title':a.title,'note':a.note}),ensure_ascii=False,indent=2))
