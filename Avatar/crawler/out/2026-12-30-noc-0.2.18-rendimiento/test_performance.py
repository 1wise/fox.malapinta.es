import json, tempfile, time, unittest
from pathlib import Path
from unittest.mock import patch
from fox_crawler import tag_engine as t, observatory as o, api
class Performance(unittest.TestCase):
    def test_alias_equivalence(self):
        rules=t.registry()[3]
        samples=[a for _,_,aliases in rules for a,_ in aliases]
        for value in samples+['armchair and arm cortex','cryptographie post-quantique','intellection mysqlish GPUx','harvest now decrypt later','kernel linux kernel']:
            normalized=t.normalize(value)
            expected={tag:(implies,match) for tag,implies,aliases in rules
                if (match:=next((a for a,p in aliases if p.search(normalized)),None))}
            self.assertEqual(expected,{tag:(implies,match) for tag,implies,match in t.lexical_matches(normalized)})
    def test_no_reclassification_on_request(self):
        data={'entries':[{'id':'a','title':'Intel firmware','tags':[],'sourceId':'intel-security'}]}
        data=t.snapshot(data)
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/'snapshot.json';p.write_text(json.dumps(data))
            st=p.stat()
            with patch.object(t,'snapshot',side_effect=AssertionError('classification on HTTP path')):
                self.assertEqual(api.tagged_snapshot(p,st.st_ino,st.st_mtime_ns,st.st_size),data)
    def test_large_snapshot_and_queries(self):
        rows=[{'id':str(i),'title':f'OESA-{2020+i%7}-{i}: kernel update openssl glibc virtual machine','sourceId':'openeuler-osv','url':f'https://repo.openeuler.org/security/data/osv/OESA-2026-{i}.json','tags':['openeuler'],'channelFormat':'OESA_INDEX','osvMetadata':{'packages':['kernel','openssl'],'cves':[f'CVE-2026-{10000+i}']}} for i in range(15000)]
        start=time.monotonic();d=t.snapshot({'entries':rows})
        elapsed=time.monotonic()-start
        self.assertEqual(len(d['entries']),15000); self.assertEqual(t.registry()[2],d['tagConfigurationSha256'])
        self.assertEqual(o.query(d)['filteredCount'],15000);self.assertEqual(len(o.query(d,page=500)['entries']),30)
        self.assertEqual(o.query(d,search='openssl',source='openeuler-osv')['filteredCount'],15000)
        self.assertIn('api',d['entries'][0]['tags'])
        print(f'15,000 classified in {elapsed:.2f}s')
if __name__=='__main__': unittest.main()
