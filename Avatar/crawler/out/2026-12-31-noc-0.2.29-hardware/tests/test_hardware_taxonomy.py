import unittest,json
from pathlib import Path
from fox_crawler import tag_engine as te,mechanical_map as mm,rag
from fox_archive import archive_tags as at
class HardwareTaxonomy(unittest.TestCase):
 def test_every_new_id_and_rule(self):
  m,_=mm.load();self.assertEqual(len(m['activatedTags']),40)
  self.assertEqual(te.registry()[1],'1.6.0')
  for key,entry in m['activatedTags'].items():
   with self.subTest(tag=key):
    for alias in entry['aliases']:
     d=te.classify('observatorio',fields={'title':alias})
     self.assertIn(key,d['tags'])
     self.assertTrue(any(x.startswith('lexical:title:') for x in d['tagEvidence'][key]))
    self.assertTrue(mm.links(key))
 def test_ambiguous_terms(self):
  pairs={'particiones':'GPT model and MBR business report','memoria-volatil':'RAM brand truck','memoria-persistente':'Adobe Flash and ROM writing','swap':'swap currencies','ecc':'ECC elliptic curve cryptography','checksum':'SHA-256 signature','soc':'SOC security operations center','npu':'NPU attendance','tpm':'TPM production management','sata-sas':'SAS analytics','raid':'police raid','energia':'green energy policy','smart-disco':'smart city','throttling':'API throttling','ras':'remote access RAS','aer-pcie':'AER airline','bmc':'BMC software','ups':'UPS parcel delivery','iommu':'DMA advertising','obsolescencia':'old system','nic':'NIC code administrative registry'}
  for tag,title in pairs.items():
   with self.subTest(tag=tag):
    self.assertNotIn(tag,te.classify('observatorio',fields={'title':title})['tags'])
 def test_no_automatic_hardware_from_vendor(self):
  d=te.classify('observatorio',existing=['nvidia'],fields={'title':'NVIDIA security update'})
  self.assertFalse(set(d['tags']) & set(mm.load()[0]['activatedTags']))
 def test_historical_projection(self):
  row={'source':'nvd','partition':'2026','title':'NVMe controller and PCIe AER','fields':{'products':[]},'year':'2026'}
  tags=at.classify(row);self.assertIn('nvme',tags);self.assertIn('aer-pcie',tags)
if __name__=='__main__':unittest.main()
