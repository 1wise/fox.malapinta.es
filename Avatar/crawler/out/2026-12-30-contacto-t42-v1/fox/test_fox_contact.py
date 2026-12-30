import unittest
from fox_crawler import api,live_views,observatory
from unittest.mock import patch
class ContactLinks(unittest.TestCase):
    def test_contact_frame(self):
        with patch.object(api,'current_or_none',return_value=None):
            r=api.live_document('contacto')
            self.assertIn('frame-src https://t42.pro',r.headers['content-security-policy'])
            self.assertIn(b'<iframe',r.body)
            self.assertIn(b'Abrir formulario directamente',r.body)
    def test_navigation(self):
        self.assertIn('/contacto.html',live_views.render_doc('index',None))
        self.assertIn('fox-crawler-preliminar',live_views.render_doc('index',None))
        self.assertIn('Contacto directo',live_views.render_doc('terminal',None))
        self.assertIn('/contacto.html',observatory.render(observatory.empty(),preview=True))
    def test_other_csp(self):
        with patch.object(api,'current_or_none',return_value=None):
            self.assertNotIn('frame-src',api.live_document('index').headers['content-security-policy'])
if __name__=='__main__':unittest.main()
