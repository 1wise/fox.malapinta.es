#!/usr/bin/env python3
from pathlib import Path
import sys
p=Path(sys.argv[1]);s=p.read_text()
old="""    sr=db.execute('SELECT suspended FROM sources WHERE id=?',(SOURCE,)).fetchone()
    if not sr or sr['suspended']:db.commit();return 'detail-suspended'
    last=db.execute('SELECT max(at) FROM detail_attempts').fetchone()[0]
    rss=db.execute('SELECT max(at) FROM attempts').fetchone()[0]
    if (last is not None and now-last<INTERVAL) or (rss is not None and now-rss<300):
        db.commit();return 'detail-wait'"""
new="""    sr=db.execute('SELECT suspended FROM sources WHERE id=?',(SOURCE,)).fetchone()
    gate=w.provider_gate(db,SOURCE,now)
    if not sr or sr['suspended'] or gate=='paused':db.commit();return 'detail-suspended'
    last=db.execute('SELECT max(at) FROM detail_attempts').fetchone()[0]
    if gate=='wait' or (last is not None and now-last<INTERVAL):
        db.commit();return 'detail-wait'"""
if s.count(old)!=1:raise SystemExit('Bloque de detalle inesperado; no se modifica')
p.write_text(s.replace(old,new,1))
