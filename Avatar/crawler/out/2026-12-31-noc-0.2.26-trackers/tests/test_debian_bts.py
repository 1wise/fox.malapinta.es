import unittest
from unittest.mock import patch,MagicMock
from fox_crawler import debian_bts as b


def resp(n=123, ident=None, extra=''):
    return f'''<soap:Envelope xmlns:soap="{b.SOAPENV}" xmlns:deb="{b.NS}"
    xmlns:xsi="{b.XSI}" xmlns:xsd="http://www.w3.org/2001/XMLSchema"
    xmlns:apache="http://xml.apache.org/xml-soap" xmlns:enc="{b.SOAPENC}">
    <soap:Body><deb:get_statusResponse><return xsi:type="apache:Map"><item>
    <key>{n}</key><value><bug_num>{n if ident is None else ident}</bug_num>
    <severity>important</severity><package>example</package><source>example-source</source>
    <done>person@example.invalid</done><pending>done</pending><log_modified>1700000000</log_modified>
    <fixed_versions xsi:type="enc:Array"><item>example/1:2.3~deb1</item></fixed_versions>
    <found_versions xsi:type="enc:Array"><item>1.0-1</item></found_versions>
    <subject>secret CVE-2026-9999</subject><originator>name@example.invalid</originator>
    {extra}</value></item></return></deb:get_statusResponse></soap:Body></soap:Envelope>'''.encode()


class DebianBTS(unittest.TestCase):
    def test_projection(self):
        d=b.project('DEBIAN-BUG-123',resp())
        self.assertEqual(d['id'],123); self.assertEqual(d['status'],'done')
        self.assertEqual(d['sourcePackage'],'example-source')
        self.assertEqual(d['fixedVersions'],['example/1:2.3~deb1'])
        self.assertEqual(d['foundVersions'],['1.0-1'])
        self.assertEqual(d['lastChangeTime'],'2023-11-14T22:13:20Z')
        self.assertTrue(d['reviewRequired']);self.assertFalse(d['publishable'])
        self.assertEqual(d['cves'],[]);self.assertNotIn('@',str(d));self.assertNotIn('secret',str(d))
    def test_mismatch_and_parse_rejection(self):
        for raw in (resp(n=124),resp(ident=124),resp(extra='<bug_num>123</bug_num>'),
                    b'<!DOCTYPE x [<!ENTITY e "x">]>'+resp(),resp().decode().encode('utf-16')):
            with self.subTest(raw=raw[:100]),self.assertRaises(ValueError): b.project('DEBIAN-BUG-123',raw)
        with self.assertRaises(ValueError): b.project('DEBIAN-BUG-00123',resp())
    def test_notpublic(self):
        with self.assertRaises(b.NotPublic): b.project('DEBIAN-BUG-123',resp(extra='<private>1</private>'))
    def test_empty(self):
        raw=f'<s:Envelope xmlns:s="{b.SOAPENV}" xmlns:d="{b.NS}"><s:Body><d:get_statusResponse><return/></d:get_statusResponse></s:Body></s:Envelope>'.encode()
        with self.assertRaises(b.NotFound): b.project('DEBIAN-BUG-123',raw)
    def test_transport_no_redirect(self):
        with patch.object(b.http.client,'HTTPSConnection') as c:
            conn=c.return_value;r=conn.getresponse.return_value.__enter__.return_value
            r.status=302
            self.assertEqual(b.fetch('DEBIAN-BUG-123'),(302,b''))
            self.assertEqual(conn.request.call_count,1)
            args,kwargs=conn.request.call_args
            self.assertEqual(args,('POST','/cgi-bin/soap.cgi'))
            self.assertIn(b'get_status',kwargs['body']);self.assertIn(b'>123<',kwargs['body'])
            self.assertEqual(kwargs['headers']['SOAPAction'],'')
            self.assertTrue(conn.close.called)

if __name__=='__main__': unittest.main()
