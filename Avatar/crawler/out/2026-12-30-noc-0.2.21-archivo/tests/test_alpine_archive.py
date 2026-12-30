import json
import tempfile
from pathlib import Path
from unittest import TestCase
from unittest.mock import patch
from fox_archive.adapters import alpine_archive as a

class AlpineArchive(TestCase):
    def records(self, obj, release="v3.25", repo="main"):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "secdb.json"
            p.write_text(json.dumps(obj))
            return list(a.iter_records(p, release=release, repo=repo))

    def sample(self, release="v3.25", repo="main"):
        return {"distroversion": release, "reponame": repo, "packages": [
            {"pkg": {"name": "openssl", "secfixes": {
                "3.5-r1": ["CVE-2026-1234", "CVE-2026-1234", "GHSA-xxxx-yyyy-zzzz", "Original prose here"],
                "3.5-r0": ["CVE-2026-9999"]}, "notes": "NOT PROJECTED"}},
            {"pkg": {"name": "empty", "secfixes": {}}},
        ]}

    def test_history_and_provenance(self):
        [r] = self.records(self.sample())
        self.assertEqual(r["id"], "v3.25:main:openssl")
        self.assertEqual(r["year"], "undated")
        self.assertIsNone(r["date"])
        self.assertEqual(r["fields"]["cves"], ["CVE-2026-1234", "CVE-2026-9999"])
        self.assertEqual(len(r["fields"]["fixedVersions"]), 2)
        self.assertEqual(r["fields"]["fixedVersions"][1]["otherUnprojectedReferences"], 1)
        self.assertIn("GHSA-xxxx-yyyy-zzzz", str(r))
        self.assertNotIn("NOT PROJECTED", str(r))
        self.assertNotIn("Original prose", str(r))
        self.assertEqual(r["fields"]["licence"], "CC BY-SA 4.0")
        self.assertEqual(r["url"], "https://secdb.alpinelinux.org/v3.25/main.json")
        [old] = self.records(self.sample("v3.2"), "v3.2")
        self.assertNotEqual(old["id"], r["id"])
        [edge] = self.records(self.sample("edge"), "edge")
        self.assertEqual(edge["id"], "edge:main:openssl")

    def test_sources(self):
        self.assertEqual(len(a.SOURCES), 49)
        self.assertIn(("edge", "community"), a.SOURCES)
        self.assertNotIn(("v3.2", "community"), a.SOURCES)
        for pair in (("../x", "main"), ("v3.26", "main"), ("v3.2", "community"), ("v3.25", "../main")):
            with self.assertRaises(ValueError):
                a.source_url(*pair)

    def test_malformed_duplicate_and_bounds(self):
        bad = self.sample()
        bad["packages"].append(bad["packages"][0])
        with self.assertRaises(ValueError):
            self.records(bad)
        with self.assertRaises(ValueError):
            self.records(self.sample("v3.20"))
        with patch.object(a, "MAX_BYTES", 12), self.assertRaises(ValueError):
            self.records(self.sample())
        self.assertEqual(self.records({"distroversion":"v3.3","reponame":"community","packages":[]}, "v3.3", "community"), [])
