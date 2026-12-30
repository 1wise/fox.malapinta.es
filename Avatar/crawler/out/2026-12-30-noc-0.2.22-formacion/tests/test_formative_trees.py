"""Atlas coverage, stable pairing, filtering and render safety."""
import unittest
from fox_crawler import formative_trees as ft

class FormativeTrees(unittest.TestCase):
    def test_exact_atlas_coverage(self):
        data=ft.load()
        self.assertEqual(len(data['roots']),4)
        leaves=[x for d in data['roots'] for t in d['themes'] for x in t['leaves']]
        self.assertEqual(len(leaves),144)
        self.assertEqual({x['alert']['code'] for x in leaves},{f'CRIT-{i:03}' for i in range(1,145)})
        self.assertEqual({x['maintenance']['code'] for x in leaves},{f'LINUX-{i:03}' for i in range(1,145)})
        self.assertEqual(len({x['id'] for x in leaves}),144)

    def test_filters_and_ordinal(self):
        d=ft.query('datos','integridad-copia')['roots'][0]
        leaves=d['themes'][0]['leaves']
        self.assertEqual([x['alert']['code'] for x in leaves],[f'CRIT-{i:03}' for i in range(1,32,6)])
        self.assertEqual([x['step'] for x in leaves],list(ft.STEPS))
        for args in [('other',''),('datos','other'),('','integridad-copia')]:
            with self.assertRaises(ValueError):ft.query(*args)

    def test_render_links(self):
        body=ft.render('datos','integridad-copia')
        self.assertIn('https://fox.ask-jeeves.pro/ficha-crit-001.html',body)
        self.assertIn('https://fox.ask-jeeves.pro/ficha-linux-031.html',body)
        self.assertIn('/noc-formacion.json?discipline=datos&amp;theme=integridad-copia',body)
        self.assertIn('/observatorio.html?tag=integridad',body)
        self.assertIn('/noc-archivo.html?tag=integridad',body)
        self.assertNotIn('<script',body)
        with self.assertRaises(ValueError):ft.atlas_url('../bad')
