"""Historical Alpine SecDB factual projection.

Official release directory and each repository index confirmed on 2026-12-30.
Only data files explicitly advertised by the official SecDB are selected.
No network fetching, source prose, or executable content is handled here.
"""
from pathlib import Path
import json
import re

BASE_URL = "https://secdb.alpinelinux.org/"
ACCESS_EVIDENCE = BASE_URL
RIGHTS_EVIDENCE = BASE_URL + "license.txt"
LICENCE = "CC BY-SA 4.0"
ATTRIBUTION = "Alpine Linux Security Database"
RELEASES = (*tuple(f"v3.{i}" for i in range(2, 26)), "edge")
SOURCES = tuple((rel, repo) for rel in RELEASES
                for repo in (("main",) if rel == "v3.2" else ("main", "community")))
MAX_BYTES = 16 * 1024 * 1024
# Bounds are input safety guards, not a result/sample limit.
PACKAGE = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.+-]{0,255}\Z")
VERSION = re.compile(r"[\x21-\x7E]{1,256}\Z")
REFERENCE = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.:+/-]{0,255}\Z")
CVE = re.compile(r"CVE-[0-9]{4}-[0-9]{4,10}\Z", re.I)

def source_url(release: str, repo: str) -> str:
    if (release, repo) not in SOURCES:
        raise ValueError("Alpine source not present in verified SecDB inventory")
    return f"{BASE_URL}{release}/{repo}.json"

def _unique_keys(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("Duplicate JSON key in Alpine SecDB")
        result[key] = value
    return result

def iter_records(path: Path, *, release: str, repo: str):
    """Yield one record per package with a nonempty secfix history.

    A release/repository/package, not each CVE, is the unit of identity.
    Preserve all well-formed identifiers and explicitly distinguish CVEs.
    Invalid input raises: the importer must commit the shard atomically.
    """
    url = source_url(release, repo)
    with Path(path).open("rb") as f:
        raw = f.read(MAX_BYTES + 1)
    if len(raw) > MAX_BYTES:
        raise ValueError("Alpine SecDB exceeds input size safety guard")
    data = json.loads(raw, object_pairs_hook=_unique_keys)
    expected_release = (release, release.removeprefix("v"))
    if (not isinstance(data, dict) or data.get("distroversion") not in expected_release
            or data.get("reponame") != repo or not isinstance(data.get("packages"), list)):
        raise ValueError("Alpine SecDB release/repository/format mismatch")
    seen = set()
    for entry in data["packages"]:
        if not isinstance(entry, dict) or not isinstance(entry.get("pkg"), dict):
            raise ValueError("Invalid Alpine package entry")
        pkg = entry["pkg"]
        name, secfixes = pkg.get("name"), pkg.get("secfixes")
        if not isinstance(name, str) or not PACKAGE.fullmatch(name) or name in seen:
            raise ValueError("Invalid or duplicate Alpine package identity")
        seen.add(name)
        if not isinstance(secfixes, dict):
            raise ValueError("Invalid Alpine secfix history")
        fixes, refs = [], set()
        for version, identifiers in secfixes.items():
            if not VERSION.fullmatch(version) or not isinstance(identifiers, list):
                raise ValueError("Invalid Alpine fixed version or identifier array")
            normalized = set()
            unknown_count = 0
            for ref in identifiers:
                if not isinstance(ref, str):
                    raise ValueError("Invalid Alpine fix identifier")
                if not REFERENCE.fullmatch(ref):
                    # Old SecDB entries may contain notes: do not copy their prose.
                    unknown_count += 1
                    continue
                normalized.add(ref.upper() if CVE.fullmatch(ref) else ref)
            refs.update(normalized)
            fixes.append({"version": version, "references": sorted(normalized),
                          "cves": sorted(r for r in normalized if CVE.fullmatch(r)),
                          "otherUnprojectedReferences": unknown_count})
        if not fixes:
            continue
        yield {"id": f"{release}:{repo}:{name}", "source": "alpine", "year": "undated",
               "title": f"Alpine {release} · {repo} · {name}", "url": url, "date": None,
               "fields": {"release": release, "repository": repo, "package": name,
                          "fixedVersions": sorted(fixes, key=lambda r: r["version"]),
                          "cves": sorted(r for r in refs if CVE.fullmatch(r)),
                          "attribution": ATTRIBUTION, "licence": LICENCE,
                          "rightsEvidence": RIGHTS_EVIDENCE,
                          "projection": "Package security fix history, not unique incidents"}}
