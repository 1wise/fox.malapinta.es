import json,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from fox_archive import archive as a
from fox_crawler import api,observatory as o,common_catalog as cc
from test_catedra_rag import asgi_get
def row(source,i):
    ident=f'CVE-2026-{10000+i}' if source=='nvd' else f'alpine-{i}'
    return {'id':ident,'source':source,'year':'2026','title':f'{ident} NVMe <test>','url':{'nvd':'https://nvd.nist.gov/vuln/detail/'+ident,'alpine':'https://secdb.alpinelinux.org/v3.25/main.json','debian':'https://security-tracker.debian.org/tracker/CVE-2026-10000'}[source],'date':None,'fields':{'description':'<non-executable factual test>','cves':['CVE-2026-10000']}}
class CommonCatalog(unittest.TestCase):
 def setUp(self):
    self.tmp=tempfile.TemporaryDirectory();self.state=Path(self.tmp.name)
    with a.db(self.state/'archive') as c:
        a.ingest(c,'nvd','2026',(row('nvd',i) for i in range(151)),'a'*64)
        a.ingest(c,'alpine','v3.25.main',[row('alpine',1)],'b'*64)
        a.ingest(c,'debian','tracker',[row('debian',1)],'c'*64)
    self.live=o.empty();self.live.update(totalDistinct=0,enabledSourceIds=['nvd-cve','fr-cert-avis'],sourceCounts={})
 def tearDown(self):self.tmp.cleanup()
 def test_both_domains_common_html_and_pagination(self):
    with patch.object(api,'STATE',self.state),patch.object(api,'read_public',return_value=self.live):
        for path in ['/observatorio.html','/guild-observatorio.html']:
            status,_,body=asgi_get(path,{'source':'nvd-cve','archive_page':4})
            text=body.decode()
            self.assertEqual(status,200);self.assertIn('Fichas comunes',text)
            self.assertIn('151',text);self.assertIn('CVE-2026-10150',text)
            self.assertNotIn('alpine-1 NVMe',text);self.assertNotIn('debian-1 NVMe',text);self.assertIn('&lt;test&gt;',text)
            self.assertIn('archive_page=3',text)
 def test_json_compatible_and_shared(self):
    with patch.object(api,'STATE',self.state),patch.object(api,'read_public',return_value=self.live):
        d=json.loads(asgi_get('/observatorio.json')[2]);self.assertNotIn('commonCatalog',d)
        d=json.loads(asgi_get('/observatorio.json',{'corpus':'common','archive_source':'nvd','archive_page':4})[2])['commonCatalog']
        self.assertEqual(d['archiveTotal'],152);self.assertEqual(d['archiveSourceCounts'],{'nvd':151,'alpine':1})
        self.assertEqual(d['archive']['filteredCount'],151);self.assertEqual(len(d['archive']['entries']),1)
        self.assertNotIn('debian',json.dumps(d))
        self.assertEqual(asgi_get('/observatorio.json',{'corpus':'common','archive_source':'debian'})[0],400)
 def test_shared_query_and_tag(self):
    d=cc.snapshot(self.state,self.live,'nvd-cve','nvme','CVE-2026-10000','auto','2026',1)
    self.assertGreater(d['archive']['filteredCount'],0)
    self.assertTrue(all(x['source']=='nvd' and 'nvme' in x['tags'] for x in d['archive']['entries']))
    d=cc.snapshot(self.state,self.live,'fr-cert-avis')
    self.assertIsNone(d['archive']);self.assertEqual(d['archiveTotal'],152)
 def test_duplicate_visible_nvd_link_not_repeated_card(self):
    d=cc.snapshot(self.state,self.live,'nvd-cve')
    recent=[{'id':'a'*64,'url':row('nvd',0)['url']}]
    text=cc.render(d,'/observatorio.html',recent_entries=recent)
    self.assertIn('también figura',text);self.assertIn('ficha='+recent[0]['id'],text)
 def test_missing_archive_is_not_zero(self):
    with tempfile.TemporaryDirectory() as td:
        d=cc.snapshot(Path(td),self.live)
        self.assertIsNone(d['archiveTotal']);self.assertFalse(d['archiveAvailable'])
if __name__=='__main__':unittest.main()
