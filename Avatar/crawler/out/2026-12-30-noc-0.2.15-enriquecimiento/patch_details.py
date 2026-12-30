from pathlib import Path
import sys
p=Path(sys.argv[1]);s=p.read_text()
a='now=None,fetcher=fetch):';b='now=None,fetcher=fetch,publish=True):'
c='    w.snapshot(db,enabled,reg_hash,state,withheld)';d='    if publish:w.snapshot(db,enabled,reg_hash,state,withheld)'
assert s.count(a)==1 and s.count(c)==1, 'details.py no coincide con interfaz conocida'
p.write_text(s.replace(a,b).replace(c,d))
