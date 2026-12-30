import unittest,time,urllib.parse
from unittest.mock import patch
import contact
class ContactTest(unittest.TestCase):
    def setUp(self):
        self.meta=contact.source_meta({'origen':['fox-ask-jeeves'],'pagina':['/contacto.html']},'https://fox.ask-jeeves.pro/anything?private=1')
        self.form={'token':contact.token(self.meta),'topic':'consulta','email':'admin@example.org','message':'Consulta de prueba local: no enviar.','notice':'1','website':''}
    def raw(self,**kwargs):
        return urllib.parse.urlencode(dict(self.form,**kwargs)).encode()
    def test_source(self):
        self.assertEqual(self.meta['observed'],'https://fox.ask-jeeves.pro')
        self.assertEqual(self.meta['page'],'/contacto.html')
        self.assertNotIn('private',str(self.meta))
    def test_validate(self):
        topic,email,msg,meta=contact.validated(self.raw(),'https://t42.pro')
        out=contact.make_message(topic,email,msg,meta,'203.0.113.9')
        self.assertEqual(out['To'],'info@t42.pro')
        self.assertEqual(out['Reply-To'],'admin@example.org')
        self.assertIn('203.0.113.9',out.get_content())
        self.assertIn('https://fox.ask-jeeves.pro/contacto.html',out.get_content())
    def test_token_expired(self):
        with self.assertRaises(ValueError):contact.validated(self.raw(token=contact.token(self.meta,time.time()-3700)),'')
    def test_token_changed(self):
        with self.assertRaises(ValueError):contact.validated(self.raw(token='xx.'+self.form['token'].split('.')[1]),'')
    def test_outside_origin(self):
        with self.assertRaises(ValueError):contact.validated(self.raw(),'https://evil.example')
    def test_header_injection(self):
        with self.assertRaises(ValueError):contact.validated(self.raw(email='a@example.org\r\nBcc:b@example.org'),'')
    def test_honeypot_consent(self):
        for bad in [{'website':'bot'},{'notice':''}]:
            with self.assertRaises(ValueError):contact.validated(self.raw(**bad),'')
    def test_fallback(self):
        m=contact.source_meta({'origen':['evil'],'pagina':['//evil.example']},'https://evil.example')
        self.assertEqual(m,{'source':'t42','page':'/','observed':''})
        view=contact.render(m)
        self.assertIn('mailto:info@t42.pro',view)
        self.assertIn('IP observada',view)
        self.assertNotIn('evil.example',view)
    def test_mail_tls(self):
        from unittest.mock import MagicMock
        smtp=MagicMock();smtp.__enter__.return_value=smtp;smtp.send_message.return_value={}
        with patch.object(contact,'PinnedSMTP',return_value=smtp) as ctor:
            contact.deliver(contact.make_message('consulta','','Prueba',self.meta,'no disponible'))
            ctor.assert_called_once_with('mail.t42.pro',25,timeout=7,local_hostname='t42.pro')
            smtp.starttls.assert_called_once()
            self.assertEqual(smtp.send_message.call_args.kwargs['to_addrs'],['info@t42.pro'])
    def test_http_form(self):
        import re,threading,urllib.request
        from http.server import ThreadingHTTPServer
        server=ThreadingHTTPServer(('127.0.0.1',0),contact.Handler)
        thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
        base='http://127.0.0.1:'+str(server.server_port)+'/contacto/'
        try:
            req=urllib.request.Request(base+'?origen=fox-ask-jeeves&pagina=/contacto.html',headers={'X-T42-Referrer':'https://fox.ask-jeeves.pro/'})
            with urllib.request.urlopen(req) as r:
                self.assertIn('https://fox.ask-jeeves.pro',r.headers['Content-Security-Policy'])
                t=re.search(r'name="token" value="([^"]+)"',r.read().decode()).group(1)
            with patch.object(contact,'deliver') as send:
                req=urllib.request.Request(base,data=self.raw(token=t),headers={'Origin':'https://t42.pro','X-T42-Client-IP':'203.0.113.9','Content-Type':'application/x-www-form-urlencoded'})
                with urllib.request.urlopen(req) as r:self.assertIn('Consulta aceptada',r.read().decode())
                self.assertEqual(send.call_count,1)
                self.assertIn('https://fox.ask-jeeves.pro/contacto.html',send.call_args.args[0].get_content())
                self.assertIn('203.0.113.9',send.call_args.args[0].get_content())
        finally:
            server.shutdown();server.server_close();thread.join()
if __name__=='__main__':unittest.main()

