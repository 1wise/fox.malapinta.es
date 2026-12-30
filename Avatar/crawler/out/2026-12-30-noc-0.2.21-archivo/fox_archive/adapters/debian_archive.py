"""Local factual projection of the official Debian Security Tracker JSON.

The tracker JSON is a current cumulative security ledger, not a point-in-time
history of every version or a complete historical archive of all DSA/DLA texts.
The web site's MIT/GPL licensing page does not independently establish blanket
rights to the tracker database or its third-party texts. Keep the original
download private; publish factual projections only under reviewed source rights.
"""
from __future__ import annotations

import json
import re
import stat
from pathlib import Path

SOURCE_URL = "https://security-tracker.debian.org/tracker/data/json"
ACCESS_URL = "https://security-tracker.debian.org/tracker"
RIGHTS_URL = "https://www.debian.org/license"
RIGHTS_NOTICE = (
    "Metadatos factuales del Debian Security Tracker; derechos de la base "
    "y textos de terceros no confirmados por la licencia general del sitio."
)
MAX_BYTES = 256 * 1024 * 1024
MAX_PACKAGE_CHARS = 32 * 1024 * 1024
CHUNK = 64 * 1024
PACKAGE = re.compile(r"[a-z0-9][a-z0-9+.-]{0,127}\Z")
CVE = re.compile(r"CVE-([0-9]{4})-[0-9]{4,12}\Z")
ADVISORY = re.compile(r"(?:DSA|DLA|DTSA)-[0-9]+(?:-[0-9]+)?\Z")
RELEASE = re.compile(r"[a-z0-9][a-z0-9-]{0,63}\Z")
VERSION = re.compile(r"[A-Za-z0-9][A-Za-z0-9.+:~_-]{0,255}\Z")
STATUS = {"open", "resolved", "undetermined", "fixed", "not-affected", "unfixed"}
URGENCY = {"unimportant", "low", "medium", "high", "end-of-life", "not yet assigned",
           "low**", "medium**", "high**", "unknown"}


def _unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("Duplicate Debian JSON key")
        result[key] = value
    return result


def _iter_packages(path: Path):
    """Decode one bounded top-level package object at a time."""
    info = path.stat()
    if not stat.S_ISREG(info.st_mode) or not 0 < info.st_size <= MAX_BYTES:
        raise ValueError("Debian input exceeds size bounds or is not a file")
    decoder = json.JSONDecoder(object_pairs_hook=_unique_object)
    with path.open("r", encoding="utf-8", errors="strict") as stream:
        buf = ""
        eof = False

        def fill():
            nonlocal buf, eof
            piece = stream.read(CHUNK)
            if not piece:
                eof = True
            buf += piece
            if len(buf) > MAX_PACKAGE_CHARS:
                raise ValueError("Debian package object exceeds local resource limit")

        def whitespace():
            nonlocal buf
            while True:
                buf = buf.lstrip()
                if buf or eof:
                    return
                fill()

        def take(ch):
            nonlocal buf
            whitespace()
            if not buf.startswith(ch):
                raise ValueError("Malformed Debian JSON")
            buf = buf[1:]

        def decode():
            nonlocal buf
            whitespace()
            while True:
                try:
                    value, offset = decoder.raw_decode(buf)
                    buf = buf[offset:]
                    return value
                except json.JSONDecodeError as exc:
                    if eof:
                        raise ValueError("Malformed or truncated Debian JSON") from exc
                    fill()

        take("{")
        whitespace()
        seen = set()
        if buf.startswith("}"):
            raise ValueError("Empty Debian Security Tracker")
        while True:
            pkg = decode()
            if not isinstance(pkg, str) or not PACKAGE.fullmatch(pkg) or pkg in seen:
                raise ValueError("Invalid/duplicate Debian package identity")
            seen.add(pkg)
            take(":")
            data = decode()
            if not isinstance(data, dict):
                raise ValueError("Invalid Debian package security data")
            yield pkg, data
            whitespace()
            if buf.startswith("}"):
                take("}")
                whitespace()
                if buf or not eof:
                    raise ValueError("Trailing Debian JSON data")
                break
            take(",")


def _release_data(releases):
    if not isinstance(releases, dict):
        raise ValueError("Malformed Debian releases")
    result = {}
    for suite, data in releases.items():
        if not RELEASE.fullmatch(suite) or not isinstance(data, dict):
            raise ValueError("Malformed Debian release")
        row = {}
        status = data.get("status")
        if status in STATUS:
            row["status"] = status
        elif status is not None:
            raise ValueError("Unknown Debian status; review schema")
        version = data.get("fixed_version")
        if isinstance(version, str) and VERSION.fullmatch(version):
            row["fixedVersion"] = version
        elif version not in ("", None):
            raise ValueError("Malformed Debian fixed version")
        urgency = data.get("urgency")
        if isinstance(urgency, str) and urgency in URGENCY:
            row["urgency"] = urgency
        result[suite] = row
    return result


def iter_records(path: Path):
    """Yield one package/security identifier record (releases nested).

    TEMP-* IDs are intentionally omitted: Debian explicitly warns they are
    unstable; do not conflate such IDs with stable CVE references.
    Import in a transaction and roll back on any malformed/truncated input.
    """
    emitted = 0
    for pkg, vulnerabilities in _iter_packages(Path(path)):
        for identifier, issue in vulnerabilities.items():
            match = CVE.fullmatch(identifier)
            if not match and not ADVISORY.fullmatch(identifier):
                continue
            if not isinstance(issue, dict):
                raise ValueError("Malformed Debian security issue")
            releases = _release_data(issue.get("releases", {}))
            fields = {"package": pkg, "identifier": identifier, "releases": releases}
            bug = issue.get("debianbug")
            if type(bug) is int and 0 < bug <= 9999999999:
                fields["debianBug"] = bug
                fields["debianBugUrl"] = f"https://bugs.debian.org/{bug}"
            if match:
                fields["cve"] = identifier
            emitted += 1
            yield {
                "id": f"{pkg}:{identifier}",
                "source": "debian",
                "year": match.group(1) if match else "undated",
                "title": f"{identifier} · Debian · {pkg}",
                "url": "https://security-tracker.debian.org/tracker/" + identifier,
                "date": None,
                "fields": fields,
            }
    if not emitted:
        raise ValueError("No stable Debian security identifiers found")
