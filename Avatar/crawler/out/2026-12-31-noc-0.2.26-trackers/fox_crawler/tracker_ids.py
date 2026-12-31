"""Exact official tracker identifiers extracted from approved documents, not prose or arbitrary URL fetches."""
import re
from urllib.parse import urlsplit, parse_qs
PATTERNS={
 'redhat':re.compile(r'BUGZILLA-REDHAT-[1-9][0-9]{0,11}\Z'),
 'debian':re.compile(r'DEBIAN-BUG-[1-9][0-9]{0,11}\Z'),
 'alpine':re.compile(r'ALPINE-APORTS-[1-9][0-9]{0,11}\Z')}
PREFIX={'redhat':'BUGZILLA-REDHAT-','debian':'DEBIAN-BUG-','alpine':'ALPINE-APORTS-'}
LABEL={'redhat':'Red Hat Bugzilla','debian':'Debian BTS','alpine':'Alpine Aports'}
POLICY={'redhat':'https://bugzilla.redhat.com/page.cgi?id=faq.html','debian':'https://www.debian.org/license','alpine':'https://alpinelinux.org/privacy-policy/'}
def provider(ref):
    if isinstance(ref,str):
        for name,p in PATTERNS.items():
            if p.fullmatch(ref):return name
    raise ValueError('tracker identifier')
def matches(ref):
    try:provider(ref);return True
    except ValueError:return False
def official(ref):
    p=provider(ref);n=ref.rsplit('-',1)[1]
    return {'redhat':'https://bugzilla.redhat.com/show_bug.cgi?id='+n,'debian':'https://bugs.debian.org/'+n,'alpine':'https://gitlab.alpinelinux.org/alpine/aports/-/work_items/'+n}[p]
def from_url(url):
    """Discard URLs, retain only IDs from fixed, canonical HTTP(S) source patterns.
    No URL ever passed from this function to a network client."""
    if not isinstance(url,str) or not 0<len(url)<=2048 or any(ord(c)<33 for c in url):return None
    try:
        u=urlsplit(url)
        if u.scheme not in ('http','https') or u.username or u.password or u.port is not None or u.fragment:return None
        n=None;p=None
        if u.hostname=='bugs.debian.org':
            m=re.fullmatch(r'/([1-9][0-9]{0,11})/?',u.path)
            if m and not u.query:n=m[1];p='debian'
            elif u.path=='/cgi-bin/bugreport.cgi':
                q=parse_qs(u.query,strict_parsing=True,max_num_fields=1)
                if set(q)=={'bug'} and len(q['bug'])==1:n=q['bug'][0];p='debian'
        elif u.hostname=='gitlab.alpinelinux.org' and not u.query:
            m=re.fullmatch(r'/alpine/aports/(?:-/)?(?:issues|work_items)/([1-9][0-9]{0,11})/?',u.path)
            if m:n=m[1];p='alpine'
        elif u.hostname=='bugzilla.redhat.com' and u.path=='/show_bug.cgi':
            q=parse_qs(u.query,strict_parsing=True,max_num_fields=1)
            if set(q)=={'id'} and len(q['id'])==1:n=q['id'][0];p='redhat'
        candidate=PREFIX[p]+n if p and n else None
        return candidate if matches(candidate) else None
    except (ValueError,TypeError):return None
