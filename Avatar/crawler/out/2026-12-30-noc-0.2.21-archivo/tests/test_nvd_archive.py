import gzip, hashlib, json, tempfile, unittest
from pathlib import Path
from fox_archive.adapters import nvd_archive as nvd

class NvdArchiveTests(unittest.TestCase):
    def test_projection_and_integrity(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp); raw=p/"data.json"; gz=p/"data.gz"
            cve={"id":"CVE-2026-12345","published":"2026-01-01T00:00:00","lastModified":"2026-01-02T00:00:00","vulnStatus":"Analyzed","descriptions":[{"lang":"en","value":"NOT PUBLISHED"}],"metrics":{"cvssMetricV31":[{"cvssData":{"baseScore":9.1,"version":"3.1","baseSeverity":"CRITICAL","vectorString":"NOT PUBLISHED"}}]},"weaknesses":[{"description":[{"value":"CWE-79"}]}]}
            b=json.dumps({"format":"NVD_CVE","version":"2.0","totalResults":1,"vulnerabilities":[{"cve":cve}]}).encode()
            gz.write_bytes(gzip.compress(b)); meta=nvd.parse_meta(f"lastModifiedDate:2026-01-03T00:00:00+00:00\nsize:{len(b)}\ngzSize:{gz.stat().st_size}\nsha256:{hashlib.sha256(b).hexdigest()}\n".encode())
            nvd.verify_and_unpack(gz,meta,raw)
            [r]=nvd.iter_records(raw,year=2026); self.assertEqual(r["id"],cve["id"]); self.assertEqual(r["fields"]["cvss"][0]["score"],9.1); self.assertEqual(r["fields"]["cwe"],["CWE-79"]); self.assertNotIn("NOT PUBLISHED",str(r))
            with self.assertRaises(ValueError):nvd.verify_and_unpack(gz,{**meta,"sha256":"0"*64},p/"bad.json")
            self.assertFalse((p/"bad.json").exists())
            with self.assertRaises(ValueError):list(nvd.iter_records(raw,year=2025))
            raw.write_bytes(b[:-2])
            with self.assertRaises(ValueError):list(nvd.iter_records(raw,year=2026))
    def test_large_record_chunks_and_incomplete_count(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/"f"; obj={"format":"NVD_CVE","version":"2.0","totalResults":2,"vulnerabilities":[{"cve":{"id":"CVE-2001-1234","published":"2002-01-01","lastModified":"2020-01-01","descriptions":[{"value":"X"*100000}]}}]}
            p.write_text(json.dumps(obj))
            with self.assertRaises(ValueError):list(nvd.iter_records(p,year=2002))
            obj["totalResults"]=1;p.write_text(json.dumps(obj))
            self.assertEqual(len(list(nvd.iter_records(p,year=2002))),1)
if __name__=="__main__":unittest.main()
