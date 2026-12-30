"""Official NVD annual JSON 2.0 feed, factual projection, bounded streaming.
https://nvd.nist.gov/vuln/data-feeds
Caller must consume iterator fully within an atomic import transaction, and
remove the temporary verified feed after processing. No raw files published.
"""
import datetime as dt
import gzip
import hashlib
import json
import math
import re
import time
import urllib.request
from pathlib import Path

BASE = "https://nvd.nist.gov/feeds/json/cve/2.0/"
MAX_COMPRESSED = 512 * 1024 ** 2
MAX_RAW = 4 * 1024 ** 3
MAX_META = 8192
MAX_VALUE = 32 * 1024 ** 2
CHUNK = 65536
CVE = re.compile(r"CVE-(\d{4})-\d{4,}")
CWE = re.compile(r"CWE-\d+")
NOTICE = "Data from NIST's National Vulnerability Database; not endorsed or certified by NVD."
ACCESS = "https://nvd.nist.gov/vuln/data-feeds"
RIGHTS = "https://nvd.nist.gov/general/legal-disclaimer"

def feed_urls(year):
    if type(year) is not int or not 2002 <= year <= dt.date.today().year:
        raise ValueError("year outside annual feed range")
    url = BASE + f"nvdcve-2.0-{year}"
    return url + ".meta", url + ".json.gz"

def parse_meta(raw):
    if len(raw) > MAX_META:
        raise ValueError("META too large")
    rows = {}
    for line in raw.decode("ascii").splitlines():
        if not line.strip(): continue
        k, v = line.split(":", 1)
        if k in rows: raise ValueError("duplicate META key")
        rows[k] = v.strip()
    if not re.fullmatch(r"[A-Fa-f0-9]{64}", rows.get("sha256", "")):
        raise ValueError("invalid META hash")
    for key, limit in (("size", MAX_RAW), ("gzSize", MAX_COMPRESSED)):
        if not re.fullmatch(r"[0-9]{1,12}", rows.get(key, "")):
            raise ValueError("invalid META size")
        rows[key] = int(rows[key])
        if not 0 < rows[key] <= limit: raise ValueError("META exceeds bounds")
    dt.datetime.fromisoformat(rows["lastModifiedDate"].replace("Z", "+00:00"))
    rows["sha256"] = rows["sha256"].lower()
    return rows

class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        raise ValueError("Unexpected NVD feed redirect")

def _get(url, limit, path=None, contact="https://t42.pro/contacto/"):
    request = urllib.request.Request(url, headers={"User-Agent":f"FoxMalapinta-Documental/0.2 (+{contact})", "Accept-Encoding":"identity"})
    opener = urllib.request.build_opener(_NoRedirect(),urllib.request.ProxyHandler({}))
    deadline = time.monotonic() + 900
    size = 0
    chunks = []
    with opener.open(request, timeout=45) as response:
        if response.status != 200 or response.geturl() != url:
            raise ValueError("unexpected NVD response")
        if response.headers.get("Content-Encoding","identity").lower() != "identity":
            raise ValueError("unexpected Content-Encoding")
        content_len = response.headers.get("Content-Length")
        if content_len is not None and int(content_len) > limit:
            raise ValueError("NVD Content-Length exceeds bound")
        file = path.open("xb") if path is not None else None
        try:
            while True:
                if time.monotonic() > deadline: raise TimeoutError("NVD fetch deadline")
                part = response.read(min(CHUNK, limit-size+1))
                if not part: break
                size += len(part)
                if size > limit: raise ValueError("NVD download exceeds bound")
                if file: file.write(part)
                else: chunks.append(part)
        finally:
            if file: file.close()
    return b"".join(chunks)

def verify_and_unpack(compressed, meta, destination):
    """Only a fresh temporary directory should be used. Remove partial output on error."""
    compressed, destination = Path(compressed), Path(destination)
    if compressed.stat().st_size != meta["gzSize"] or meta["size"] > MAX_RAW:
        raise ValueError("compressed size or unpack bound")
    h = hashlib.sha256()
    size = 0
    # Never overwrite an existing verified file.
    with destination.open("xb") as out:
        try:
            with gzip.open(compressed, "rb") as src:
                while True:
                    part = src.read(min(CHUNK, meta["size"]-size+1))
                    if not part: break
                    size += len(part)
                    if size > meta["size"]: raise ValueError("unpacked size exceeds META")
                    h.update(part); out.write(part)
            if size != meta["size"] or h.hexdigest() != meta["sha256"]:
                raise ValueError("unpacked size or SHA256 mismatch")
        except BaseException:
            destination.unlink(missing_ok=True)
            raise
    return destination

def fetch_feed(year, directory, previous_sha256=None, contact="https://t42.pro/contacto/"):
    meta_url, gz_url = feed_urls(year)
    meta = parse_meta(_get(meta_url, MAX_META, contact=contact))
    if previous_sha256 == meta["sha256"]:
        return None, meta
    directory = Path(directory)
    archive = directory / f"nvd-{year}.json.gz"
    raw = directory / f"nvd-{year}.json"
    if archive.exists() or raw.exists():
        raise FileExistsError("fresh staging directory required")
    try:
        _get(gz_url, meta["gzSize"], archive, contact)
        return verify_and_unpack(archive, meta, raw), meta
    finally:
        archive.unlink(missing_ok=True)

class _Reader:
    """Incremental JSON parser for top-level object and individual CVE values."""
    def __init__(self, f):
        self.f = f
        self.buf = ""
        self.pos = 0
        self.eof = False
        self.decoder = json.JSONDecoder(parse_constant=self._invalid)
    @staticmethod
    def _invalid(value): raise ValueError("nonstandard JSON constant")
    def _read(self):
        self.buf = self.buf[self.pos:]
        self.pos = 0
        tail = self.f.read(CHUNK)
        self.buf += tail
        self.eof = not tail
        if len(self.buf) > MAX_VALUE: raise ValueError("NVD JSON item exceeds bound")
    def peek(self):
        while True:
            while self.pos < len(self.buf) and self.buf[self.pos] in " \r\n\t": self.pos += 1
            if self.pos < len(self.buf): return self.buf[self.pos]
            if self.eof: return ""
            self._read()
    def take(self, char):
        if self.peek() != char: raise ValueError("invalid NVD JSON delimiter")
        self.pos += 1
    def value(self):
        if not self.peek(): raise ValueError("unexpected EOF")
        while True:
            try:
                val, end = self.decoder.raw_decode(self.buf, self.pos)
                # An exact boundary may be a partial scalar (e.g. count).
                if end == len(self.buf) and not self.eof:
                    self._read()
                    continue
                self.pos = end
                return val
            except json.JSONDecodeError:
                if self.eof: raise ValueError("invalid or truncated NVD JSON")
                self._read()

def _timestamp(value):
    if not isinstance(value, str) or len(value)>40: raise ValueError("invalid date")
    dt.datetime.fromisoformat(value.replace("Z", "+00:00"))
    return value

def _project(item, year):
    c = item["cve"]
    ident = c["id"]
    match = CVE.fullmatch(ident)
    if not match or (int(match[1]) != year and not (year == 2002 and int(match[1]) < 2002)):
        raise ValueError("CVE outside annual feed")
    published, modified = _timestamp(c["published"]), _timestamp(c["lastModified"])
    fields = {"published":published,"lastModified":modified}
    status = c.get("vulnStatus")
    if isinstance(status,str) and re.fullmatch(r"[A-Za-z ]{1,40}",status): fields["status"]=status
    cvss = set()
    for key in ("cvssMetricV40","cvssMetricV31","cvssMetricV30","cvssMetricV2"):
        for metric in c.get("metrics",{}).get(key,[]):
            data = metric.get("cvssData",{})
            score = data.get("baseScore")
            version = data.get("version")
            severity = data.get("baseSeverity",metric.get("baseSeverity"))
            if type(score) in (int,float) and math.isfinite(score) and 0<=score<=10 and version in ("2.0","3.0","3.1","4.0"):
                severity = severity if severity in ("NONE","LOW","MEDIUM","HIGH","CRITICAL") else ""
                cvss.add((version,float(score),severity))
    fields["cvss"] = [{"version":v,"score":s,**({"severity":sev} if sev else {})} for v,s,sev in sorted(cvss)]
    fields["cwe"] = sorted({desc["value"] for w in c.get("weaknesses",[]) for desc in w.get("description",[]) if isinstance(desc.get("value"),str) and CWE.fullmatch(desc["value"])})
    # Factual vendor/product identifiers from vulnerable CPEs only; no vectors, versions or payloads.
    products=set()
    for config in c.get("configurations",[]):
        for node in config.get("nodes",[]):
            for match in node.get("cpeMatch",[]):
                criteria=match.get("criteria")
                if match.get("vulnerable") is not True or not isinstance(criteria,str):continue
                m=re.match(r"^cpe:2\.3:[aho]:([A-Za-z0-9_.+~-]{1,100}):([A-Za-z0-9_.+~-]{1,100}):",criteria)
                if m:products.add(m.groups())
    fields["products"]=[{"vendor":v,"product":p} for v,p in sorted(products)]
    title=ident+(" · "+" / ".join(v+" "+p for v,p in sorted(products)[:2]) if products else "")
    return {"id":ident,"source":"nvd","year":str(year),"title":title,"url":"https://nvd.nist.gov/vuln/detail/"+ident,"date":published[:10],"fields":fields}

def iter_records(path, *, year):
    feed_urls(year)
    path = Path(path)
    if path.stat().st_size > MAX_RAW: raise ValueError("NVD feed too large")
    with path.open("r",encoding="utf-8") as f:
        r = _Reader(f); r.take("{")
        meta = {}; seen = set(); count = 0
        while r.peek() != "}":
            k = r.value()
            if not isinstance(k,str) or k in meta: raise ValueError("duplicate/invalid feed key")
            r.take(":")
            if k == "vulnerabilities":
                meta[k]=True; r.take("[")
                if r.peek() != "]":
                    while True:
                        record = _project(r.value(), year)
                        if record["id"] in seen: raise ValueError("duplicate CVE")
                        seen.add(record["id"]); count += 1
                        yield record
                        if r.peek() == "]": break
                        r.take(",")
                r.take("]")
            else:
                meta[k]=r.value()
            if r.peek() == "}": break
            r.take(",")
            if r.peek() == "}": raise ValueError("trailing feed comma")
        r.take("}")
        if r.peek() or meta.get("version") != "2.0" or meta.get("format") != "NVD_CVE" or meta.get("vulnerabilities") is not True or type(meta.get("totalResults")) is not int or meta["totalResults"] != count:
            raise ValueError("incomplete or unexpected NVD feed")
