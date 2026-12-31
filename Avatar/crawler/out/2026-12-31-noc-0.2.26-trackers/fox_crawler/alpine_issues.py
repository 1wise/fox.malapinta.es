"""One-at-a-time anonymous lookup of public Alpine aports issue facts.

Official Alpine project (id=1, public, alpine/aports) and issue 17571
verified anonymously via the GitLab API. See documented single-issue endpoint:
https://docs.gitlab.com/api/issues/#retrieve-a-project-issue
Access is not a licence to copy reports. No blanket issue reuse permission was
found; this adapter is intended for opt-in, reviewed factual references only.
The caller must enforce authorization, provider pacing, withdrawal and publication
policy. Raw response bytes are transient and must never be cached or published.
"""
from __future__ import annotations
import datetime as dt
import json
import re
import urllib.error
import urllib.request
from . import reference_cache as shared

BUG = re.compile(r'ALPINE-APORTS-[1-9][0-9]{0,11}\Z')
HOST = 'https://gitlab.alpinelinux.org'
PROJECT = 'alpine/aports'
PROJECT_ID = 1
ENDPOINT = HOST + '/api/v4/projects/alpine%2Faports/issues/'
POLICY = 'https://alpinelinux.org/privacy-policy/'
ACCESS = 'https://docs.gitlab.com/api/issues/#retrieve-a-project-issue'
MAX_BYTES = 256 * 1024

class NotPublic(ValueError): pass
class NotFound(ValueError): pass

def checked(ref):
    if not isinstance(ref,str) or not BUG.fullmatch(ref):
        raise ValueError('Alpine aports issue reference')
    return ref

def number(ref):
    return int(checked(ref).rsplit('-',1)[1])

def official(ref):
    # The live API now returns /-/work_items/<iid> for issues.
    return f'{HOST}/{PROJECT}/-/work_items/{number(ref)}'

def fetch(ref):
    url = ENDPOINT + str(number(ref))
    req = urllib.request.Request(url, method='GET', headers={
        'Accept':'application/json','Accept-Encoding':'identity',
        'User-Agent':'FOX-Documental/0.2 (+https://t42.pro/contacto/)'})
    op = urllib.request.build_opener(shared.NoRedirect(), urllib.request.ProxyHandler({}))
    try:
        with op.open(req, timeout=20) as r:
            if (r.status != 200 or r.geturl() != url
                    or r.headers.get_content_type() != 'application/json'
                    or r.headers.get('Content-Encoding','identity').lower() != 'identity'):
                raise ValueError('unexpected response')
            raw = r.read(MAX_BYTES+1)
            if len(raw) > MAX_BYTES:
                raise ValueError('response too large')
            return 200, raw
    except urllib.error.HTTPError as e:
        # Do not access error bodies or retry authentication/redirect.
        return e.code, b''

def utc(value):
    if not isinstance(value,str) or not re.fullmatch(
            r'[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}(?:\.[0-9]{1,6})?Z',value):
        raise ValueError('timestamp')
    return dt.datetime.fromisoformat(value.replace('Z','+00:00')).isoformat(timespec='microseconds').replace('+00:00','Z')

def unique(pairs):
    out={}
    for key,value in pairs:
        if key in out:raise ValueError('duplicate JSON key')
        out[key]=value
    return out

def project(ref,raw):
    n = number(ref)
    if not isinstance(raw,(str,bytes,bytearray)) or len(raw)>MAX_BYTES:
        raise ValueError('response too large or not JSON')
    d = json.loads(raw,object_pairs_hook=unique)
    if not isinstance(d,dict): raise ValueError('issue response')
    if d.get('message') in ('404 Not Found','404 Issue Not Found'):raise NotFound()
    if d.get('message') in ('401 Unauthorized','403 Forbidden'):raise NotPublic()
    if type(d.get('iid')) is not int or d['iid'] != n:raise ValueError('issue mismatch')
    if type(d.get('project_id')) is not int or d['project_id'] != PROJECT_ID:
        raise ValueError('project mismatch')
    if d.get('confidential') is not False:raise NotPublic()
    urls = {official(ref),f'{HOST}/{PROJECT}/-/issues/{n}',f'{HOST}/{PROJECT}/issues/{n}'}
    if not isinstance(d.get('web_url'),str) or d['web_url'] not in urls:raise ValueError('issue URL mismatch')
    if 'references' in d and (not isinstance(d['references'],dict) or
        d['references'].get('full') != f'{PROJECT}#{n}'):
        raise ValueError('issue reference mismatch')
    state = d.get('state')
    if state not in ('opened','closed'):raise ValueError('issue state')
    c,u=utc(d.get('created_at')),utc(d.get('updated_at'))
    closed = utc(d['closed_at']) if d.get('closed_at') is not None else None
    if c>u or (closed is not None and not c<=closed<=u):
        raise ValueError('timestamp ordering')
    if state=='opened' and closed is not None:raise ValueError('inconsistent issue state')
    # GitLab has no authoritative CVE identifier field for regular aports
    # issues. User labels/title/body do not establish a structured link.
    return {'id':n,'reference':ref,'source':'alpine-aports','sourceUrl':d['web_url'],
            'rightsEvidence':POLICY,'accessEvidence':ACCESS,
            'rights':'Public metadata only; issue reuse licence not established; opt-in factual review, no bulk or raw publication',
            'reviewRequired':True,'publishable':False,'state':state,'status':state,'isOpen':state=='opened','creationTime':c,
            'lastChangeTime':u,'closedTime':closed,'cves':[]}
