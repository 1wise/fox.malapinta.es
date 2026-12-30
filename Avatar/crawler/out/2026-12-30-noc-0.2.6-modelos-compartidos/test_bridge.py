import unittest
from unittest.mock import patch
from fox_crawler import guild_bridge,api,observatory
class Bridge(unittest.TestCase):
    def test_no_snapshot(self):
        s=guild_bridge.render(None)
        self.assertIn('No hay instantánea',s);self.assertNotIn('class="stat">0',s)
    def test_languages(self):
        for l in guild_bridge.TEXT:
            s=guild_bridge.render(None,l)
            self.assertIn('lang="'+l+'"',s);self.assertIn('/noc-biblioteca.html',s)
    def test_live(self):
        d=observatory.empty();d.update({'generatedAt':'2026-12-30T05:50:00+00:00','totalDistinct':40,'enrichedCount':17,'enabledSourceIds':['fr-cert-avis'],'entries':[{'id':'a'*64,'title':'Exemple <script>','publisher':'CERT-FR','published':'2026-12-29','licence':'Licence Ouverte 2.0','url':'https://cert.cyber.gouv.fr/avis/CERTFR-2026-AVI-1234/','rightsEvidence':'https://cert.cyber.gouv.fr/mentions-legales/','tags':['sistemas'],'detail':{'reference':'CERTFR-2026-AVI-1234','retrievedAt':'2026-12-30','originalSha256':'c'*64,'apiEvidence':'https://cert.cyber.gouv.fr/openapi','summary':'Résumé','affectedGeneral':'','affected':[],'cves':[],'risks':[],'revisions':[],'vendorAdvisories':[],'references':[]}}]})
        s=guild_bridge.render(d,'es')
        self.assertIn('class="stat">40',s);self.assertIn('class="stat">17',s)
        self.assertIn('&lt;script&gt;',s);self.assertNotIn('<script>',s)
        self.assertIn('noc-observatorio.json',s);self.assertIn('ficha=',s)
        self.assertIn('Résumé',guild_bridge.render(d,'fr',ficha='a'*64))
    def test_route(self):
        with patch.object(api,'current_or_none',return_value=None):
            self.assertEqual(api.guild_view('es',None,1,None).status_code,200)
        self.assertEqual(api.guild_library().status_code,200)
if __name__=='__main__':unittest.main()
