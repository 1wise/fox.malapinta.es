"""Debian BTS read-only SOAP status adapter (bounded single reference).

Protocol: https://wiki.debian.org/DebbugsSoapInterface
The python-debianbts client confirms HTTPS, Debbugs/SOAP/V1, SOAPAction empty.
https://github.com/venthur/python-debianbts/blob/master/debianbts/debianbts.py
BTS is a public query service; redistribution/DB rights are not confirmed.
Only factual fields are projected and publication must remain in review.
"""
from __future__ import annotations

import datetime as dt
import http.client
import re
import ssl
import xml.etree.ElementTree as ET

BUG = re.compile(r'DEBIAN-BUG-[1-9][0-9]{0,11}\Z')
PACKAGE = re.compile(r'(?:src:)?[a-z0-9][a-z0-9+.-]{0,127}\Z')
VERSION = re.compile(r'(?:[a-z0-9][a-z0-9+.-]{0,127}/)?[0-9][A-Za-z0-9.+:~_-]{0,255}\Z')
SEVERITIES = {'critical','grave','serious','important','normal','minor','wishlist'}
ENDPOINT = 'https://bugs.debian.org/cgi-bin/soap.cgi'
ACCESS = 'https://wiki.debian.org/DebbugsSoapInterface'
POLICY = 'https://www.debian.org/license'
RIGHTS = 'Factual Debian BTS metadata; general Debian WWW licence does not establish BTS database reuse rights; editorial review required; no third-party prose'
SOAPENV = 'http://schemas.xmlsoap.org/soap/envelope/'
SOAPENC = 'http://schemas.xmlsoap.org/soap/encoding/'
XSI = 'http://www.w3.org/2001/XMLSchema-instance'
NS = 'Debbugs/SOAP/V1'
MAX_BYTES = 256 * 1024
MAX_NODES = 8192


class NotPublic(ValueError): pass
class NotFound(ValueError): pass


def checked(ref):
    if not isinstance(ref,str) or not BUG.fullmatch(ref):
        raise ValueError('Debian bug reference')
    return ref


def number(ref): return int(checked(ref).rsplit('-',1)[1])
def official(ref): return f'https://bugs.debian.org/{number(ref)}'


def fetch(ref):
    n = number(ref)
    body = (f'<soap:Envelope xmlns:soap="{SOAPENV}" xmlns:deb="{NS}" '
            f'xmlns:xsi="{XSI}" xmlns:xsd="http://www.w3.org/2001/XMLSchema" '
            f'soap:encodingStyle="{SOAPENC}"><soap:Body><deb:get_status>'
            f'<arg xsi:type="xsd:int">{n}</arg></deb:get_status></soap:Body></soap:Envelope>').encode('ascii')
    conn = http.client.HTTPSConnection('bugs.debian.org',443,timeout=20,context=ssl.create_default_context())
    try:
        conn.request('POST','/cgi-bin/soap.cgi',body=body,headers={
            'Content-Type':'text/xml; charset=utf-8','SOAPAction':'',
            'Accept':'text/xml, application/xml, application/soap+xml','Accept-Encoding':'identity',
            'User-Agent':'FOX-Documental/0.2 (+https://t42.pro/contacto/)'})
        with conn.getresponse() as r:
            if r.status != 200:
                return r.status,b''
            if r.headers.get_content_type() not in ('text/xml','application/xml','application/soap+xml'):
                raise ValueError('unexpected Debian media type')
            if r.headers.get('Content-Encoding','identity').lower() != 'identity':
                raise ValueError('unexpected Debian encoding')
            length = r.headers.get('Content-Length')
            if length is not None and (not length.isdecimal() or int(length)>MAX_BYTES):
                raise ValueError('Debian response too large')
            raw = r.read(MAX_BYTES+1)
            if len(raw)>MAX_BYTES:
                raise ValueError('Debian response too large')
            return r.status,raw
    finally:
        conn.close()


def local(tag): return tag.split('}',1)[-1]


def _map(el):
    """SOAP::Lite Apache Map or struct, without decoding ignored data values."""
    if el.get('href'):
        raise ValueError('unsupported SOAP reference')
    if el.get(f'{{{XSI}}}type','').split(':')[-1]=='Map' or all(local(c.tag)=='item' for c in el):
        result={}
        for item in el:
            if local(item.tag)!='item' or len(item)!=2 or [local(x.tag) for x in item]!=['key','value']:
                raise ValueError('malformed Debian SOAP map')
            key=_scalar(item[0])
            if key in result: raise ValueError('duplicate SOAP key')
            result[key]=item[1]
        return result
    result={}
    for child in el:
        key=local(child.tag)
        if key in result: raise ValueError('duplicate SOAP field')
        result[key]=child
    return result


def _scalar(el):
    if el is None: return ''
    if el.get('href') or len(el):
        raise ValueError('unexpected SOAP scalar')
    return (el.text or '').strip()


def _versions(el):
    if el is None: return []
    if el.get('href'): raise ValueError('unsupported SOAP array reference')
    if not len(el) and not (el.text or '').strip(): return []
    if el.get(f'{{{XSI}}}type','').split(':')[-1] != 'Array' or len(el)>512:
        raise ValueError('Debian versions array')
    return sorted({v for item in el if local(item.tag)=='item' and VERSION.fullmatch(v:=_scalar(item))})


def _timestamp(el):
    raw=_scalar(el)
    if not re.fullmatch(r'[0-9]{1,11}',raw): return None
    try:
        n=int(raw)
        if n<=0: return None
        return dt.datetime.fromtimestamp(n,dt.timezone.utc).isoformat(timespec='seconds').replace('+00:00','Z')
    except (OverflowError,OSError,ValueError):
        return None


def project(ref, raw):
    n=number(ref)
    if not isinstance(raw,bytes) or not (0<len(raw)<=MAX_BYTES):
        raise ValueError('Debian response size/type')
    # Insist on UTF-8: no UTF-16/NUL bypass of DTD/entity rejection.
    xml=raw.decode('utf-8','strict')
    if '\x00' in xml or re.search(r'<!\s*(?:DOCTYPE|ENTITY)',xml,re.I):
        raise ValueError('unsafe XML')
    try:
        root=ET.fromstring(xml)
    except ET.ParseError as e:
        raise ValueError('invalid SOAP XML') from e
    if sum(1 for _ in root.iter())>MAX_NODES or root.tag != f'{{{SOAPENV}}}Envelope':
        raise ValueError('Debian SOAP envelope')
    body=root.find(f'{{{SOAPENV}}}Body')
    if body is None or len(body)!=1:
        raise ValueError('Debian SOAP body')
    response=body[0]
    if response.tag==f'{{{SOAPENV}}}Fault':
        # Do not retain free-text fault, or assert that every fault means absent.
        raise ValueError('Debian SOAP fault')
    if local(response.tag)!='get_statusResponse' or not response.tag.startswith(('{Debbugs/SOAP/V1}','{Debbugs/SOAP}')) or len(response)!=1:
        raise ValueError('Debian SOAP response')
    rows=_map(response[0])
    if not rows: raise NotFound()
    if set(rows)!={str(n)}:
        raise ValueError('Debian bug mismatch')
    r=_map(rows[str(n)])
    v=_scalar(r.get('bug_num')) or _scalar(r.get('id'))
    if v!=str(n): raise ValueError('Debian bug identity mismatch')
    if any(_scalar(r.get(f)).lower() not in ('','0','false') for f in ('private','restricted')):
        raise NotPublic()
    package=_scalar(r.get('package'))
    if not PACKAGE.fullmatch(package):
        raise ValueError('Debian package identity')
    severity=_scalar(r.get('severity'))
    if severity not in SEVERITIES:
        raise ValueError('Debian severity')
    pending=_scalar(r.get('pending'))
    done=bool(_scalar(r.get('done'))) or pending=='done'
    result={'id':n,'source':'debian-bts','reference':ref,'sourceUrl':official(ref),
            'rightsEvidence':POLICY,'accessEvidence':ACCESS,'rights':RIGHTS,
            'reviewRequired':True,'publishable':False,'package':package,
            'status':'done' if done else 'open','isOpen':not done,'severity':severity,
            'fixedVersions':_versions(r.get('fixed_versions')),
            'foundVersions':_versions(r.get('found_versions')),'cves':[]}
    src=_scalar(r.get('source'))
    if PACKAGE.fullmatch(src): result['sourcePackage']=src
    for field,key in (('date','creationTime'),('log_modified','lastChangeTime')):
        date=_timestamp(r.get(field))
        if date is not None: result[key]=date
    return result
