import json,tempfile,unittest
from pathlib import Path
from fox_crawler import worker as w,observatory as o,rag,tag_engine as t
def rss(path,title="Fictitious publication"):
    return f'<rss><channel><item><title>{title}</title><link>https://cert.europa.eu/publications/{path}/test-001/</link><pubDate>Tue, 01 Dec 2026 15:10:00 CET</pubDate><description>DO NOT COPY BODY</description></item></channel></rss>'.encode()
def catalog(*refs):
    return json.dumps({'count':len(refs),'vulnerabilities':[{'cveID':r,'vendorProject':'Example','product':'Fiction','dateAdded':'2026-12-28','shortDescription':'DO NOT COPY BODY'} for r in refs]}).encode()
class Sources(unittest.TestCase):
    def setUp(self):
        self.t=tempfile.TemporaryDirectory();self.state=Path(self.t.name);self.reg=w.verify_registry()[1]
    def tearDown(self):self.t.cleanup()
    def tick(self,db,sid,now,body,status=200):
        return w.tick(db,[sid],'https://t42.pro/contacto/',self.state,self.reg,now,lambda *a:(status,{},body))
    def snapshot(self):return json.loads((self.state/'public/observatorio.json').read_text())
    def test_eu_separate(self):
        for k in w.EU_CATEGORIES:
            p=w.PILOTS['eu-cert-'+k];a=w.parse_rss(rss(k),p)
            self.assertEqual(len(a),1); self.assertEqual(a[0]['published'],'2026-12-01T14:10:00+00:00');self.assertNotIn('description',a[0])
            other=next(x for x in w.EU_CATEGORIES if x!=k)
            self.assertEqual(w.parse_rss(rss(other),p),[])
    def test_eu_rag(self):
        sid='eu-cert-security-advisories'
        with w.database(self.state) as db:
            self.assertEqual(self.tick(db,sid,100000,rss('security-advisories')),'ok')
            d=self.snapshot()
            self.assertEqual(d['totalDistinct'],1);e=d['entries'][0]
            self.assertIn('cert-eu',e['tags']);self.assertEqual(e['licence'],'CC BY 4.0')
            self.assertTrue(any(r['collection']=='observatorio' for r in rag.records(d)))
    def test_catalog(self):
        with w.database(self.state) as db:
            self.assertEqual(self.tick(db,'us-cisa',100000,catalog('CVE-2026-99999','CVE-2026-99998')),'ok')
            d=self.snapshot();self.assertEqual(d['totalDistinct'],2)
            self.assertEqual(d['entries'][0]['kevMetadata']['shortDescription'],'DO NOT COPY BODY');self.assertEqual(d['entries'][0]['licence'],'CC0 1.0')
            self.assertEqual(d['sourceCounts'],{'us-cisa':2})
            tag=t.observe(d['entries'][0])['tags'];self.assertIn('conjunto-datos',tag);self.assertNotIn('rss',tag)
            self.assertEqual(self.tick(db,'us-cisa',186400,catalog('CVE-2026-99998','CVE-2026-99997')),'ok')
            self.assertEqual(self.snapshot()['totalDistinct'],2);self.assertEqual(db.execute('SELECT count(*) FROM proposals').fetchone()[0],3)
            self.assertEqual(self.tick(db,'us-cisa',272800,catalog('CVE-2026-99999','CVE-2026-99997')),'ok')
            self.assertEqual(self.snapshot()['totalDistinct'],2);self.assertEqual(db.execute('SELECT count(*) FROM proposals').fetchone()[0],3)
    def test_invalid_catalog_preserves(self):
        with w.database(self.state) as db:
            self.tick(db,'us-cisa',100000,catalog('CVE-2026-99999'))
            self.assertEqual(self.tick(db,'us-cisa',186400,b'{"count":2,"vulnerabilities":[]}'),'error')
            self.assertEqual(self.snapshot()['totalDistinct'],1)
    def test_links(self):
        self.assertIsNone(w.valid_link('https://cert.europa.eu.evil/publications/security-advisories/test/'))
        self.assertIsNone(w.valid_link(w.CISA_BASE+'CVE-2026-99999&x=y'))
        self.assertNotEqual(o.canonical_key(w.CISA_BASE+'CVE-2026-99999'),o.canonical_key(w.CISA_BASE+'CVE-2026-99998'))
    def test_cadence(self):
        with w.database(self.state) as db:
            ids=['fr-cert-avis','fr-cert-recommandations','eu-cert-security-advisories','eu-cert-security-guidance','eu-cert-threat-intelligence','us-cisa']
            self.assertEqual(len(ids),6)
            first=w.next_source(db,ids,100000); self.assertIsNotNone(first)
            db.execute("INSERT INTO attempts(source_id,at,outcome) VALUES(?,?,'ok')",(first,100000))
            db.execute("UPDATE sources SET last_attempt=? WHERE id=?",(100000,first));db.commit()
            self.assertNotEqual(w.provider_key(w.next_source(db,ids,100000)),w.provider_key(first))
            siblings=[x for x in ids if w.provider_key(x)==w.provider_key(first)]
            self.assertIsNone(w.next_source(db,siblings,100000+w.PROVIDER_INTERVAL-1))
            self.assertNotEqual(w.next_source(db,siblings,100000+w.PROVIDER_INTERVAL),first)
    def test_redhat_inactive(self):
        self.assertNotIn('redhat-security-data',w.PILOTS)
if __name__=='__main__':unittest.main()
