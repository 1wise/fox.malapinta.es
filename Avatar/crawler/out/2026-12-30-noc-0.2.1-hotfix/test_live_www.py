import json,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from fox_crawler import worker as w, observatory as o, api
def feed(host,title='Fictitious reference'):
 return f'<rss><channel><item><title>{title}</title><link>https://{host}/avis/TEST-WWW/</link></item></channel></rss>'.encode()
class LiveWWW(unittest.TestCase):
 def test_www_and_alias_dedup_and_views(self):
  with tempfile.TemporaryDirectory() as tmp:
   state=Path(tmp);conf=state/'config.json';sid='fr-cert-avis';ids=[sid];reg=w.verify_registry()[1]
   cfg={'schemaVersion':1,'enabledSources':ids,'contactUrl':'https://fox.malapinta.es/','withheldUrls':[]}
   conf.write_text(json.dumps(cfg))
   with w.database(state) as db:
    w.tick(db,ids,cfg['contactUrl'],state,reg,100000,lambda *a:(200,{},feed('www.cert.cyber.gouv.fr')))
    d=json.loads((state/'public/observatorio.json').read_text())
    self.assertEqual(d['totalDistinct'],1)
    self.assertEqual(d['entries'][0]['url'],'https://www.cert.cyber.gouv.fr/avis/TEST-WWW/')
    with patch.object(api,'STATE',state),patch.object(api,'CONFIG',conf):
     for page in ['index','informe','tags','crawler','source-fr-cert-avis','tag-rss','permissions']:
      h=api.live_document(page).body.decode()
      self.assertNotIn('■ OFFLINE · PREVIEW',h)
      if page in ('index','informe','tags','source-fr-cert-avis','tag-rss'):
       self.assertIn('Fictitious reference',h)
     self.assertEqual(json.loads(api.live_report().body)['runtime']['totalDistinct'],1)
    w.tick(db,ids,cfg['contactUrl'],state,reg,186400,lambda *a:(200,{},feed('cert.cyber.gouv.fr','Updated fictitious reference')))
    d=json.loads((state/'public/observatorio.json').read_text());self.assertEqual(d['totalDistinct'],1)
    self.assertEqual(d['entries'][0]['title'],'Updated fictitious reference')
    cfg['withheldUrls']=['https://www.cert.cyber.gouv.fr/avis/TEST-WWW/'];conf.write_text(json.dumps(cfg))
    with patch.object(api,'STATE',state),patch.object(api,'CONFIG',conf):
     with self.assertRaises(api.HTTPException):api.read_public()
    w.snapshot(db,ids,reg,state,cfg['withheldUrls'])
    self.assertEqual(json.loads((state/'public/observatorio.json').read_text())['totalDistinct'],0)
 def test_unknown_path(self):
  from fox_crawler import live_views as lv
  for p in ['../api','no-such-page','../../config']:
   with self.assertRaises(FileNotFoundError):lv.render_doc(p,None)
