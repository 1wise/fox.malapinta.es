"""Private read-only status API; no URL input and no remote action endpoint."""
import json, os
from pathlib import Path
from fastapi import FastAPI, HTTPException
app=FastAPI(title='Fox Ask-Jeeves NOC',version='0.1.1',docs_url=None,redoc_url=None,openapi_url=None)
STATE=Path(os.environ.get('FOX_STATE','/var/lib/fox-ask-jeeves'))
@app.get('/health')
@app.get('/api/v1/health')
def health():
    if not (STATE/'public/status.json').is_file():raise HTTPException(status_code=503,detail='No status snapshot')
    return {'status':'ok','service':'fox-ask-jeeves','version':'0.1.1','mode':'documentary'}
@app.get('/api/v1/status')
def status():
    try:return json.loads((STATE/'public/status.json').read_text(encoding='utf-8'))
    except (OSError,ValueError):raise HTTPException(status_code=503,detail='No status snapshot')
