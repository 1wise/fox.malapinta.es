import tempfile,unittest,csv,io,json
from pathlib import Path
from fox_crawler import worker as w,nvidia as n,observatory as o,rag,guild_bridge,git_feed
def csv_bytes(rows):
    out=io.StringIO();writer=csv.writer(out,delimiter=';');writer.writerow(n.HEADER);writer.writerows(rows)
    return out.getvalue().encode()
ROW=['CVE-2026-99999','8.1','HIGH','IGNORE-VECTOR','CWE-20','9991','Jetson Orin','< 1.0','1.0']
class Nvidia(unittest.TestCase):
    def test_integrated(self):
        with tempfile.TemporaryDirectory() as t:
            state=Path(t); sid='nvidia-psirt-2026'; ids=[sid]; reg=w.verify_registry()[1]
            raw=csv_bytes([ROW,ROW,ROW[:6]+['GPU','< 2','2']])
            with w.database(state) as db:
                self.assertEqual(w.tick(db,ids,'https://t42.pro/contacto/',state,reg,100000,lambda *a:(200,{},raw)),'ok')
                data=json.loads((state/'public/observatorio.json').read_text());e=data['entries'][0]
                self.assertEqual(data['totalDistinct'],1)
                self.assertEqual(data['structuredEnrichedCount'],1);self.assertEqual(data['totalEnrichedCount'],1)
                self.assertEqual(len(e['nvidiaMetadata']['products']),2)
                self.assertTrue({'nvidia','cve','edge-ai','gpu','embedded'}<=set(e['tags']))
                self.assertNotIn('rss',e['tags']);self.assertIsNone(e['published'])
                self.assertNotIn('IGNORE-VECTOR',json.dumps(data))
                self.assertIn('CSAF original',o.render(data,ficha=e['id']))
                self.assertIn('Jetson',o.render(data,ficha=e['id']))
                self.assertEqual(o.query(data,search='Jetson')['filteredCount'],1)
                self.assertTrue(any('NVIDIA PSIRT' in x['text'] for x in rag.records(data)))
                self.assertEqual(git_feed.project(e,o.load_policy())['facts']['nvidia']['bulletin'],'9991')
                self.assertFalse(o.allowed_record('nvidia-psirt-2025',e['url']))
                # Bad refreshed data never clears or partially replaces the current catalog.
                self.assertEqual(w.tick(db,ids,'https://t42.pro/contacto/',state,reg,100000+w.DAY,lambda *a:(200,{},b'bad')),'error')
                self.assertEqual(json.loads((state/'public/observatorio.json').read_text())['totalDistinct'],1)
    def test_catalog_no_record_cap(self):
        rows=[[f'CVE-2026-{10000+i}',*ROW[1:]] for i in range(1100)]
        self.assertEqual(len(n.parse(csv_bytes(rows),2026)),1100)
    def test_provider_and_url(self):
        self.assertEqual(w.provider_key('nvidia-psirt-2026'),w.provider_key('intel-security'))
        self.assertIsNone(n.record_path(n.BASE+'2026/9991/CVE-2026-99999.json?test'))
        with self.assertRaises(ValueError):n.parse(csv_bytes([ROW[:6]+['<script>alert(1)</script>','a','b']]),2026)
