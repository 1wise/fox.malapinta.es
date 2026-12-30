import json
import tempfile
import unittest
from pathlib import Path
from fox_archive.adapters import debian_archive as a


class DebianArchiveTest(unittest.TestCase):
    def parse(self, value):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "fixture.json"
            path.write_text(value if isinstance(value, str) else json.dumps(value))
            return list(a.iter_records(path))

    def test_metadata_only(self):
        rows = self.parse({
            "example": {"CVE-2026-0001": {
                "description": "proprietary prose not allowed", "debianbug": 123456,
                "releases": {"bookworm": {"status": "resolved", "fixed_version": "1:2.3+deb12u1",
                                             "urgency": "medium", "nodsa": "private note"},
                             "trixie": {"status": "open", "urgency": "high"}}},
                "TEMP-0000000-ABCDEF": {"description": "unstable reference"}},
            "example2": {"CVE-2026-0001": {"releases": {"sid": {"status": "undetermined"}}},
                         "DSA-9999-1": {"releases": {}}}
        })
        self.assertEqual(len(rows), 3)
        self.assertEqual(len({r["id"] for r in rows}), 3)
        self.assertEqual(rows[0]["fields"]["releases"]["bookworm"]["fixedVersion"], "1:2.3+deb12u1")
        self.assertEqual(rows[0]["fields"]["debianBug"], 123456)
        self.assertEqual(rows[0]["date"], None)
        self.assertEqual(rows[2]["year"], "undated")
        self.assertNotIn("private note", repr(rows))
        self.assertNotIn("proprietary prose", repr(rows))

    def test_rejects_corrupt_or_duplicate_input(self):
        for text in ("{}", '{"example":', '{"example":{},"example":{}}',
                     '{"example":{"CVE-2026-0001":{"releases":{"sid":{"status":"misleading text"}}}}}',
                     '{"example":{}} trailing'):
            with self.subTest(text=text), self.assertRaises(ValueError):
                self.parse(text)

    def test_chunks(self):
        data = {"example": {f"CVE-2026-{i:04}": {"releases": {"sid": {"status":"open"}},
                                               "description": "x"*500}
                            for i in range(1, 200)}}
        self.assertEqual(len(self.parse(data)), 199)


if __name__ == "__main__":
    unittest.main()
