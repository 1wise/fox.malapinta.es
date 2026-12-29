import json
from pathlib import Path
import tempfile
import unittest
from cobertura import calculate
class Coverage(unittest.TestCase):
    def test_registry(self):
        raw=Path(__file__).resolve().parents[1]/'data'/'fuentes.xml'
        d=calculate(raw)
        self.assertEqual(d['totalFuentes'],31)
        self.assertEqual(len(d['fuentesConElementoCanal']),9)
        self.assertEqual(len(d['fuentesConAccesoOFormatoDocumentado']),8)
        self.assertEqual(d['elementoCanalSinAccesoDocumentado'],['first-irt-directory'])
        self.assertEqual(len(d['accesoDocumentadoConDerechosNoVerificados']),4)
        self.assertFalse(d['productionEnabled'])
        self.assertTrue(all('note' in g for g in d['lagunas']))
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)/'fuentes.xml';p.write_bytes(raw.read_bytes());self.assertEqual(calculate(p),d)
    def test_dtd_rejected(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)/'fuentes.xml';p.write_text('<!DOCTYPE a><sourceRegistry productionEnabled="false"/>')
            with self.assertRaises(ValueError): calculate(p)
