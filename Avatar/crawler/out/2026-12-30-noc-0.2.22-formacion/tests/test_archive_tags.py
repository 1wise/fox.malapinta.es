import json, tempfile, unittest, sqlite3
from pathlib import Path
from unittest.mock import patch
from fox_archive import archive as a
from fox_archive import archive_tags as t

def row(source,i,year='2025'):
    hosts={'nvd':'nvd.nist.gov','alpine':'secdb.alpinelinux.org','debian':'security-tracker.debian.org'}
    return {'source':source,'id':f'CVE-{year}-{i:04d}' if source=='nvd' else f'{source}:{i}', 'year':year,'title':f'openssl {i}', 'url':'https://'+hosts[source]+'/test','date':None,
            'fields':{'products':[{'vendor':'example','product':'openssl'}]} if source=='nvd' else {'package':'openssl','cves':['CVE-2025-1234'],'fixedVersions':[{'version':'1.0'}]}}

class ArchiveTagTests(unittest.TestCase):
    def test_counts_and_rights_paging_rollback(self):
        with tempfile.TemporaryDirectory() as tmp, a.db(Path(tmp)) as c:
            a.ingest(c,'nvd','2025',[row('nvd',i) for i in range(53)],'a'*64)
            a.ingest(c,'alpine','v3.25.main',[row('alpine',1)],'b'*64)
            a.ingest(c,'debian','tracker',[row('debian',1)],'c'*64)
            d=a.query(c)
            self.assertEqual(d['tagIndexedCount'],54)
            self.assertEqual(d['tagCounts']['openssl'],54)
            self.assertEqual(a.query(c,tag='openssl',page=2)['filteredCount'],54)
            self.assertEqual(len(a.query(c,tag='openssl',page=2)['entries']),4)
            self.assertEqual(a.query(c,tag='openssl',public=False)['filteredCount'],55)
            self.assertNotIn('debian',d['tagCounts'])
            self.assertFalse(d['sourceRights']['debian']['public'])
            self.assertTrue(d['sourceRights']['nvd']['public'])
            self.assertTrue(d['sourceRights']['alpine']['public'])
            self.assertTrue(all(x['source']!='debian' for x in d['entries']))
            self.assertTrue('openssl' in d['entries'][0]['tags'])
            self.assertIn('Nube histórica',a.render(d,tag='openssl'))
            self.assertEqual(a.query(c,source='nvd',tag='openssl')['tagCounts']['openssl'],53)
            self.assertEqual(a.query(c,source='debian',tag='openssl')['filteredCount'],0)
            saved=c.execute('SELECT body FROM records WHERE source="nvd" LIMIT 1').fetchone()[0]
            def broken():
                yield row('nvd',1)
                raise ValueError('broken feed')
            with self.assertRaises(ValueError):a.ingest(c,'nvd','2025',broken(),'d'*64)
            self.assertEqual(a.query(c,tag='openssl')['filteredCount'],54)
            self.assertEqual(saved,c.execute('SELECT body FROM records WHERE source="nvd" LIMIT 1').fetchone()[0])
            self.assertNotIn('tags',json.loads(saved))
    def test_bounded_migration_and_fingerprint(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)
            with a.db(p) as c:
                a.ingest(c,'nvd','2025',[row('nvd',i) for i in range(6)],'a'*64)
                # Simulate legacy archive with records/feeds but no new index.
                c.execute('DROP TABLE archive_record_tags')
                c.execute('DROP TABLE archive_tag_progress')
                c.execute('DROP TABLE archive_tag_counts');c.commit()
            with a.db(p,readonly=True) as c:
                self.assertEqual(a.query(c)['totalDistinct'],6)
                self.assertEqual(a.query(c,tag='openssl')['filteredCount'],0)
            with a.db(p) as c:
                self.assertEqual(t.backfill(c,2),2)
                self.assertEqual(a.query(c,tag='openssl')['filteredCount'],2)
                self.assertEqual(t.backfill(c,2),2)
                self.assertEqual(t.backfill(c,2),2)
                self.assertEqual(t.backfill(c,2),0)
                self.assertEqual(t.scope(c)[0]['openssl'],6)
                with patch.object(t,'fingerprint',return_value='new'):
                    self.assertEqual(a.query(c,tag='openssl')['filteredCount'],0)
                    self.assertEqual(t.backfill(c,3),3)
                    self.assertEqual(t.scope(c)[1],3)
                    self.assertEqual(t.backfill(c,3),3)
                    self.assertEqual(t.backfill(c,3),0)
                    self.assertEqual(t.scope(c)[0]['openssl'],6)
    def test_replace_success(self):
        with tempfile.TemporaryDirectory() as tmp, a.db(Path(tmp)) as c:
            a.ingest(c,'nvd','2025',[row('nvd',i) for i in range(3)],'a'*64)
            self.assertEqual(t.scope(c)[1],3)
            a.ingest(c,'nvd','2025',[row('nvd',9)],'b'*64)
            self.assertEqual(t.scope(c)[1],1)
            self.assertEqual(a.query(c,tag='openssl')['filteredCount'],1)
