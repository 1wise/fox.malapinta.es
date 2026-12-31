"""Build deterministic candidate taxonomy & branch relations from pinned public inputs."""
import hashlib,json
from pathlib import Path
B=Path(__file__).resolve().parent
old=json.loads((B/'taxonomy-v1.5.0.json').read_text())
tree=json.loads((B/'mapa.json').read_text())
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
assert len(old['labels'])==140 and tree['schema']=='fox.catedra-navigation.v2'
branches={b['id']:{'discipline':d['id'],'layer':b['layer'],'label':b['label'],'anchor':b.get('anchor'),'focusTag':b.get('tag'),'studyTags':b.get('studyTags',[])} for d in tree['disciplines'] for b in d['branches']}
assert len(branches)==48
# Candidate hardware terms only; exact qualifying words/fields, not broad guesses.
hardware=[
('memoria-volatil','Memoria volátil','DRAM; SRAM; RAM; caché física','Tipo de memoria mencionado explícitamente. RAM aislada puede ser ambigua; exigir contexto de hardware.'),
('memoria-persistente','Memoria persistente','ROM; EEPROM; flash; eMMC','Medio persistente concreto; no inferir que toda base de datos está en SSD.'),
('vram','Memoria de vídeo (VRAM)','VRAM; video RAM; graphics memory','VRAM o memoria de vídeo explicitada, no toda GPU.'),
('swap','Paginación / swap','swap; swap space; pagefile','Paginación de memoria o swap explícitos, no cualquier intercambio.'),
('particiones','Particiones y tablas','partition table; GPT; MBR; partición de disco','Contexto de discos/volúmenes; GPT solo no basta para evitar confundir modelo IA.'),
('volumenes','Volúmenes y montajes','logical volume; LVM; mount point; volumen lógico','Volumen de almacenamiento/montaje, no volumen genérico.'),
('ecc','ECC e integridad de memoria','ECC memory; error correcting code; memoria ECC','ECC de memoria explícito; no confundir criptografía elliptic curve.'),
('checksum','Sumas de comprobación','checksum; SHA-256; checksum de bloque','Integridad comprobable; algoritmo solo si se documenta uso de checksum, no autenticación.'),
('io-almacenamiento','E/S y colas de almacenamiento','I/O queue; storage I/O; latencia disco','Flujo físico o lógico de E/S documentado; no toda I/O.'),
('sanitizacion-medios','Sanitización de medios','media sanitization; secure erase; borrado seguro','Retirada o saneamiento de medio explícito; no confundir eliminación de archivo.'),
('cpu','CPU y procesadores','CPU; processor; procesador','Producto CPU explícito, no todo fabricante.'),
('soc','Sistemas en chip','SoC; system on chip; système sur puce','Arquitectura SoC explícita.'),
('risc-v','Arquitectura RISC-V','RISC-V; RISCV','Identificador exacto.'),
('npu','Aceleradores NPU','NPU; neural processing unit','Acelerador de inferencia explícito, no toda IA.'),
('numa','Memoria NUMA','NUMA; non-uniform memory access','Topología NUMA explícita.'),
('chipset','Chipset y controladoras','chipset; memory controller; chipset de placa','Componente explícito.'),
('uefi','BIOS / UEFI','UEFI; BIOS; boot firmware','BIOS o UEFI explícitos.'),
('microcodigo','Microcódigo','microcode; microcódigo; microcode update','Actualizar microcódigo no prueba que esté aplicado en un equipo.'),
('tpm','Trusted Platform Module','TPM; trusted platform module','Módulo TPM explícito; no toda autenticación.'),
('acpi','ACPI','ACPI; advanced configuration and power interface','Interfaz ACPI explícita.'),
('nvme','NVMe','NVMe; NVM Express','Protocolo o dispositivo explícito.'),
('sata-sas','SATA / SAS','SATA; serial attached SCSI; SAS disk','Interfaz documentada; SAS solo puede ser ambiguo.'),
('raid','RAID','RAID; disk array; RAID array','Matriz RAID explícita.'),
('energia','Potencia y alimentación','power supply; UPS; consumo eléctrico','Alimentación/potencia del equipo, no energía genérica.'),
('refrigeracion','Refrigeración y temperatura','cooling fan; heatsink; thermal sensor; refrigeración','Fenómeno térmico o ventilación explícito; no prueba un defecto.'),
('pcie','PCI Express','PCIe; PCI Express','Bus explícito.'),
('usb','USB','USB; Universal Serial Bus','Dispositivo/bus explícito.'),
('nic','Interfaz física de red','NIC; network interface card; tarjeta de red','NIC física o virtual identificada; no toda conectividad.'),
('sensores','Sensores y telemetría física','thermal sensor; voltage sensor; fan RPM; sensor físico','Sensor o magnitud explícitos. No confundir con métricas observadas propias.'),
('ras','RAS de hardware','hardware RAS; reliability availability serviceability','RAS de hardware explícito; no acceso remoto RAS.'),
('edac','EDAC','EDAC; error detection and correction','Subsistema EDAC del hardware, no corrección genérica.'),
('smart-disco','SMART de almacenamiento','S.M.A.R.T.; SMART disk; SMART attribute','Dato SMART del disco, no adjetivo smart.'),
('desgaste-medios','Desgaste de almacenamiento','wear leveling; TBW; endurance SSD','Indicador de desgaste explícito.'),
('throttling','Reducción térmica de rendimiento','thermal throttling; power throttling','Causa térmica/energética explícita; no toda limitación de API.'),
('aer-pcie','PCIe AER','PCIe AER; advanced error reporting','AER de PCIe explícito.'),
('bmc','Gestión BMC','BMC; baseboard management controller','Componente BMC explícito.'),
('iommu','IOMMU / DMA','IOMMU; DMA remapping; direct memory access','Mención explícita con contexto técnico; no prueba explotación.'),
('acceso-fisico','Acceso y custodia física','physical access; tamper evidence; custodia física','Condición física expresamente documentada.'),
('obsolescencia','Obsolescencia y soporte de hardware','end-of-life hardware; EOL hardware; fin de soporte equipo','Estado o fecha documentados por fuente, no inferir de la antigüedad.'),
('ups','SAI / UPS','uninterruptible power supply; sistema alimentación ininterrumpida','Equipo UPS explícito; siglas UPS requieren contexto.')]
# Group assignment: preserve IDs, distinguish publisher provenance from technology.
moves={
 'disciplinas':['datos','sistemas','monitorizacion','riesgos'],
 'tipoFuente':['cert','directorio','vendor','proyecto-libre','formacion','alertas'],
 'canal':['rss','api','csaf','canal','conjunto-datos'],
 'estadoDocumental':['observado','hipotesis','laguna','referencia','archivo-historico','cobertura'],
 'derechos':['derechos','procedencia','licencias'],
 'entidades-productos-editores':['cert-eu','cert-fr','cisa-kev','eff','letsencrypt','nvd','bosslinux','cnnvd','cert-in','bdu','intel','amd','nvidia','redhat','oracle','mongodb','postgresql','mysql','mariadb'],
 'ecosistemas':['linux','debian','fedora','alpine','openeuler','altlinux','kernel','software-libre'],
 'hardware':['hardware','silicio','firmware','x86','arm','gpu','edge-ai','embedded'],
 'tecnologia':['bases-de-datos','openssl','openssh','nginx','kubernetes','virtualizacion','contenedores','certificados','systemd','journald','rsync','grub','glibc','sudo','fail2ban','auditd','prometheus','cron','selinux','nftables','pam','certbot','wireguard','sistemas-archivos','paquetes','red'],
 'operaciones':['mantenimiento','respaldo','integridad','continuidad','configuracion','actualizaciones','registros','trazabilidad','capacidad','metricas','disponibilidad','dependencias','acceso','autenticacion','control','inventario','esquemas-datos','redundancia','arranque','retencion','observabilidad','anomalias','evaluacion-impacto','dependencia-critica','remediacion','priorizacion','gestion-parches','identidad','lectura-critica','evidencia','restauracion'],
 'temas':['PostQuantum','HNDL','criptografia','confidencialidad','criptoagilidad','derechos-digitales','desarrollo-sostenible','gobernanza-digital','ia-responsable','privacidad','infraestructura-publica-digital','ciencia','multilingue','denegacion-servicio','supply-chain','cifrado'],
 'evaluacionDocumentada':['cve','cvss','cwe','severidad-critica','severidad-alta','severidad-media','severidad-baja','severidad-ninguna']}
seen=[t for a in moves.values() for t in a]
assert len(seen)==len(set(seen))==140 and set(seen)==set(old['labels']), (set(old['labels'])-set(seen),set(seen)-set(old['labels']))
# Branches primary evidence tags vs related navigation terms. Never use facet-only as a direct match.
relations={
'integridad-copia':('integridad checksum ecc','respaldo trazabilidad evidencia'),
'respaldo-datos':('respaldo restauracion','rsync continuidad registros integridad'),
'esquemas-datos':('esquemas-datos bases-de-datos particiones volumenes','sistemas-archivos postgresql mysql mariadb mongodb oracle'),
'registro-cambios':('registros trazabilidad','configuracion actualizaciones inventario journald'),
'fuentes-contraste':('lectura-critica evidencia','trazabilidad derechos procedencia referencia'),
'capacidad-datos':('capacidad io-almacenamiento memoria-volatil memoria-persistente vram swap','bases-de-datos metricas sistemas-archivos'),
'hw-memoria-volatil':('memoria-volatil vram swap','ecc gpu capacidad'),
'hw-memoria-persistente':('memoria-persistente nvme sata-sas','sistemas-archivos integridad capacidad'),
'hw-particiones':('particiones volumenes','sistemas-archivos nvme sata-sas respaldo'),
'hw-integridad-medios':('ecc checksum edac smart-disco','integridad ras desgaste-medios'),
'hw-io-datos':('io-almacenamiento pcie nvme sata-sas','capacidad metricas raid'),
'hw-retencion':('sanitizacion-medios desgaste-medios','respaldo restauracion retencion memoria-persistente privacidad'),
'redundancia-servicio':('redundancia raid','continuidad disponibilidad dependencia-critica ups'),
'arranque-configuracion':('arranque configuracion grub uefi acpi','firmware microcodigo tpm'),
'dependencia-nodo':('dependencias dependencia-critica','inventario supply-chain virtualizacion contenedores'),
'actualizacion-sistema':('actualizaciones gestion-parches paquetes microcodigo','kernel firmware linux configuracion'),
'control-acceso':('acceso autenticacion identidad control','pam sudo selinux certificados openssh'),
'capacidad-sistema':('capacidad cpu gpu npu','memoria-volatil metricas contenedores virtualizacion energia'),
'hw-arquitectura':('cpu soc x86 arm risc-v gpu npu','silicio embedded edge-ai vram'),
'hw-placa':('chipset numa ecc','cpu soc memoria-volatil firmware'),
'hw-arranque':('uefi firmware microcodigo acpi tpm','arranque grub control'),
'hw-almacenamiento':('nvme sata-sas raid','redundancia memoria-persistente desgaste-medios respaldo'),
'hw-energia':('energia refrigeracion ups','sensores capacidad disponibilidad'),
'hw-perifericos':('pcie usb nic embedded','virtualizacion edge-ai io-almacenamiento'),
'metricas-umbral':('metricas sensores','prometheus observabilidad capacidad'),
'alertas-silencios':('observabilidad anomalias','alertas disponibilidad smart-disco'),
'retencion-registros':('retencion registros','journald auditd trazabilidad'),
'disponibilidad-servicio':('disponibilidad redundancia','red continuidad wireguard nic'),
'observabilidad-panel':('observabilidad prometheus','metricas journald registros sensores'),
'anomalias-eventos':('anomalias edac ras','registros auditd cwe sensores'),
'hw-sensores':('sensores energia refrigeracion','metricas ups bmc'),
'hw-ras-memoria':('ras edac ecc','memoria-volatil anomalias'),
'hw-disco-salud':('smart-disco desgaste-medios nvme','refrigeracion sensores alertas'),
'hw-rendimiento':('throttling vram io-almacenamiento','cpu gpu metricas capacidad energia'),
'hw-buses-red':('aer-pcie pcie nic','red disponibilidad wireguard'),
'hw-baselines':('bmc ups','retencion registros refrigeracion metricas mantenimiento'),
'control-riesgo':('control acceso autenticacion cifrado','confidencialidad privacidad identidad selinux'),
'impacto':('evaluacion-impacto confidencialidad integridad disponibilidad','cvss cwe cve severidad-critica'),
'dependencia-critica':('dependencia-critica supply-chain dependencias','inventario proyecto-libre firmware'),
'continuidad-prueba':('continuidad restauracion redundancia','respaldo disponibilidad evidencia'),
'remediacion':('remediacion gestion-parches actualizaciones','PostQuantum HNDL criptoagilidad paquetes'),
'priorizacion':('priorizacion evaluacion-impacto','cvss cwe cisa-kev severidad-critica severidad-alta'),
'hw-confianza-firmware':('firmware microcodigo uefi tpm','control supply-chain'),
'hw-acceso-fisico':('acceso-fisico','inventario control acceso privacidad hardware'),
'hw-aislamiento':('iommu bmc usb','pcie virtualizacion control acceso'),
'hw-datos-riesgo':('sanitizacion-medios memoria-persistente memoria-volatil','cifrado privacidad confidencialidad retencion'),
'hw-procedencia':('obsolescencia','supply-chain inventario vendor intel amd nvidia firmware silicio'),
'hw-resiliencia':('energia refrigeracion ups desgaste-medios raid','continuidad redundancia disponibilidad sensores')
}
# Validate every ID. Related overlap is explicit, not evidence inheritance.
proposals={k:{'label':label,'aliases':a.split('; '),'activationGate':reason,'state':'candidate_not_active'} for k,label,a,reason in hardware}
facet_only=set(moves['disciplinas']+moves['tipoFuente']+moves['canal']+moves['estadoDocumental']+moves['derechos']+moves['entidades-productos-editores']+moves['evaluacionDocumentada'])
# context-only tags are never proof of topic relevance by their presence alone.
label_facets={k:g for g,ids in moves.items() for k in ids}
assert set(relations)==set(branches)
rel={}
for k,(p,r) in relations.items():
 primary=sorted(set(p.split()));related=sorted((set(r.split())|set(branches[k]['studyTags'])|({branches[k]['focusTag']} if branches[k]['focusTag'] else set()))-set(primary))
 assert set(primary+related)<=set(old['labels'])|set(proposals),(k,set(primary+related)-set(old['labels'])-set(proposals))
 assert not(set(primary)&facet_only),(k,set(primary)&facet_only)
 rel[k]={'primaryTags':primary,'relatedTags':related,'discipline':branches[k]['discipline'],'label':branches[k]['label'],'layer':branches[k]['layer'],'anchor':branches[k]['anchor'],'originalFocusTag':branches[k]['focusTag'],'originalStudyTags':branches[k]['studyTags']}
# hardware candidates get their own group; prior accepted tags remain all unchanged.
groups={k:sorted(v) for k,v in moves.items()};groups['hardware']=sorted(groups['hardware']+list(proposals))
assert len({t for a in groups.values() for t in a})==140+len(proposals)
by_tag={id:{'primary':[],'related':[]} for id in [*old['labels'],*proposals]}
for k,v in rel.items():
 for tag in v['primaryTags']:by_tag[tag]['primary'].append(k)
 for tag in v['relatedTags']:by_tag[tag]['related'].append(k)
for t in by_tag.values():
 t['primary'].sort();t['related'].sort()
out={'schema':'fox.catedra-mechanical-map.v1','status':'proposal_not_active','version':'1.6.0-candidate','mapSha256':sha(B/'mapa.json'),'taxonomyConfigurationSha256':'fbb80a04fa15331bc8776c802c68fddb0a23e1fd105626eaf933ad9a40f9335e','baseTaxonomyVersion':'1.5.0','legacyProposalsStatus':'v1.4 proposals remain separately pending; no automatic activation','disciplineAliases':{'data':'datos','systems':'sistemas','sys':'sistemas','monitor':'monitorizacion','penetration':'analisis_riesgos','risk_analysis':'analisis_riesgos','riesgos':'analisis_riesgos'},'labels':old['labels'],'candidateTags':proposals,'groups':groups,'facetOnly':sorted(facet_only),'requiresContextTags':['capacidad','integridad','registros','acceso','control','disponibilidad','dependencias','identidad','metricas','trazabilidad','configuracion','mantenimiento','actualizaciones','red'],'branches':rel,'connections':tree['connections'],'tagToBranches':by_tag,'policy':{'allExistingTagsPreserved':True,'entityIdentity':'Same tag may denote publisher, product or mere mention. Role must be stored separately; vendor tag alone cannot establish affected product.','newTagsActive':False,'primary':'Semantically precise route; requires record-level supporting evidence for a direct candidate. Not gameplay evidence.','related':'Contextual navigation, never promoted merely by number of tags.','facet':'Metadata, identity, rights, source or severity may filter but cannot alone create a direct learning branch.','candidate':'New labels require editorial approval and source-specific rules before classification.','crossLinks':'Map connection is a suggestion of complementary study, never an assertion of factual causality.'}}
(B/'catedra-mechanical-map-v1.6-candidate.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n')
print('map',len(rel),'branches',len(old['labels']),'existing labels',len(proposals),'hardware candidates',len(groups),'groups',sum(bool(v['primary']) for t,v in by_tag.items() if t in old['labels']),'existing direct tag routes')
