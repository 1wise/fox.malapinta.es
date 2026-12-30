import tempfile,unittest,json,hashlib
from pathlib import Path
from fox_crawler import worker as w,documents as d,observatory as o
SID='eu-cert-security-advisories'
URL='https://cert.europa.eu/publications/security-advisories/TEST-001/'
def rss(url=URL):
 return ('<rss><channel><item><title>Fictitious document</title><link>'+url+'</link><description><![CDATA[<p>First. This is a sufficiently long excerpt for a fictional document.</p><script>Never store this</script><blockquote>Third party quote</blockquote>]]></description></item></channel></rss>').encode()
class Documents(unittest.TestCase):
 def setUp(self):
  self.t=tempfile.TemporaryDirectory();self.state=Path(self.t.name);self.reg=w.verify_registry()[1]
 def tearDown(self):self.t.cleanup()
 def seed(self,db,sid=SID,url=URL):
  self.assertEqual(w.tick(db,[sid],'https://t42.pro/contacto/',self.state,self.reg,100000,lambda *a:(200,{},rss(url))),'ok')
 def snapshot(self):return json.loads((self.state/'public/observatorio.json').read_text())
 def test_feed_projection(self):
  with w.database(self.state) as db:
   self.seed(db)
   r=db.execute('SELECT * FROM document_contents').fetchone()
   self.assertEqual(r['method'],'rss-summary');self.assertNotIn('Never store',r['text']);self.assertNotIn('Third party',r['text'])
   x=self.snapshot()['entries'][0];self.assertIn('document',x);self.assertEqual(x['document']['method'],'rss-summary');self.assertNotIn('text',x['document'])
 def test_letsencrypt_private(self):
  with w.database(self.state) as db:
   self.seed(db,'letsencrypt','https://letsencrypt.org/2026/12/28/sample.html')
   x=self.snapshot()['entries'][0];self.assertIsNone(x['document']['excerpt']);self.assertEqual(x['document']['method'],'rss-text')
 def test_robots_and_article(self):
  with w.database(self.state) as db:
   self.seed(db);calls=[]
   def f(url,contact,kind):
    calls.append(kind)
    return (200,b'User-agent: *\nAllow: /\n') if kind=='robots' else (200,b'<main><div class="publication--body"><p>This is a longer fictional article containing illustrative public facts and safe documentary information.</p><script>BAD</script></div></main>')
   d.poll(db,[SID],'https://t42.pro/contacto/',self.state,self.reg,now=100000+w.PROVIDER_INTERVAL,fetcher=f)
   self.assertEqual(calls,['robots'])
   d.poll(db,[SID],'https://t42.pro/contacto/',self.state,self.reg,now=100000+2*w.PROVIDER_INTERVAL-1,fetcher=f)
   self.assertEqual(calls,['robots'])
   d.poll(db,[SID],'https://t42.pro/contacto/',self.state,self.reg,now=100000+2*w.PROVIDER_INTERVAL,fetcher=f)
   self.assertEqual(calls,['robots','article']);x=self.snapshot()['entries'][0];self.assertEqual(x['document']['method'],'html-article')
   self.assertNotIn('BAD',x['document']['excerpt']);self.assertIn('Ficha de contenido',o.render(self.snapshot(),ficha=x['id']))
 def test_robots_denial(self):
  with w.database(self.state) as db:
   self.seed(db);calls=[]
   def f(url,contact,kind):
    calls.append(kind);return 200,b'User-agent: *\nDisallow: /publications/\n'
   d.poll(db,[SID],'https://t42.pro/contacto/',self.state,self.reg,now=100000+w.PROVIDER_INTERVAL,fetcher=f)
   d.poll(db,[SID],'https://t42.pro/contacto/',self.state,self.reg,now=100000+2*w.PROVIDER_INTERVAL,fetcher=f)
   self.assertEqual(calls,['robots'])
 def test_suspension(self):
  with w.database(self.state) as db:
   self.seed(db)
   d.poll(db,[SID],'https://t42.pro/contacto/',self.state,self.reg,now=100000+w.PROVIDER_INTERVAL,fetcher=lambda *a:(429,b''))
   self.assertEqual(w.provider_gate(db,'eu-cert-security-guidance',200000),'paused')
 def test_html_target(self):
  self.assertEqual(d.extract('<main><p>outside</p></main>','article-body'),'')
  self.assertEqual(d.extract('<div class="article-body">inside<blockquote>quote</blockquote><script>bad</script></div>outside','article-body'),'inside')
 def test_public_excerpt_limit(self):
  with w.database(self.state) as db:
   body=' '.join(['test']*100);d.save(db,SID,URL,'m','html-article',body.encode(),body,1000)
   r=db.execute('SELECT * FROM document_contents').fetchone()
   self.assertEqual(len(d.public_projection(r,SID)['excerpt'].split()),25)
if __name__=='__main__':unittest.main()
