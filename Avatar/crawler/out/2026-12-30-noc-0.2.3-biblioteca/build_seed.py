import json,sys,xml.etree.ElementTree as ET
from pathlib import Path

P=Path(__file__).resolve().parent
base=Path(sys.argv[1]) if len(sys.argv)>1 else P.parent/"fox-noc-0.2.0"/"data"
prior=json.loads((P/'prior-references.json').read_text())
registry=ET.parse(base/'fuentes.xml').getroot()
subs={s['sourceId']:s for s in json.loads((base/'suscripciones.json').read_text())['sources']}
publishers={}
def pub(id,name,group,home=None):
    p=publishers.setdefault(id,{'id':id,'name':name,'group':group,'home':home,'sources':[],'channels':[],'documents':[],'notes':[]})
    if not p['home'] and home:p['home']=home
    return p
def channel(p,id,title,kind,status,url,evidence,signup=None,note='',rights='',rights_evidence=None):
    if any(c['id']==id for c in p['channels']):return
    p['channels'].append({'id':id,'title':title,'kind':kind,'status':status,'url':url,'signup':signup,'evidence':evidence,'note':note,'rights':rights,'rightsEvidence':rights_evidence})
def doc(p,id,title,date,kind,url,tags,rights,evidence,note):
    publishers[p]['documents'].append({'id':id,'title':title,'date':date,'kind':kind,'url':url,'tags':tags,'rights':rights,'rightsEvidence':evidence,'note':note,'mode':'reference-only'})
base_ids={'es-ccn-cert':'ccn-cert','fr-cert-avis':'cert-fr','fr-cert-recommandations':'cert-fr','redhat-security-data':'redhat','kernel-lts':'linux-kernel','br-cert':'cert-br','br-cert-cartilha':'cert-br'}
for x in registry.findall('source'):
    sid=x.get('id'); pid=base_ids.get(sid,sid)
    name={'cert-fr':'ANSSI / CERT-FR','ccn-cert':'CCN-CERT','redhat':'Red Hat','linux-kernel':'Linux kernel','cert-br':'CERT.br / NIC.br'}.get(pid,x.findtext('publisher'))
    group='Fabricantes y software' if sid in ['redhat-security-data','debian-security','kernel-lts','intel-security','amd-security','arm-security','oracle-security-alerts','mongodb-security-bulletins'] else 'CERT, CSIRT e instituciones'
    p=pub(pid,name,group,x.findtext('home'));p['sources'].append(sid)
    sub=subs[sid]
    for i,c in enumerate(sub['channels']):
        channel(p,sid+'-sub-'+str(i),c['scope'],c['kind'],'verified',c['url'],c['evidence'],c['url'],c['scope'])
    if not sub['channels']:
        p['notes'].append(sub.get('note') or 'Sin canal de alta verificado en el directorio base.')
candidate_ids={'un-odet-dpi':'un-odet','un-ai-dialogue':'un-ai-dialogue','un-ai-panel':'un-ai-panel','un-igf':'un-igf','undp-digital-development':'undp','un-desa-voice':'un-desa','eff-updates':'eff','fsfe-newsletter':'fsfe','sfc-news':'sfc','letsencrypt-status':'letsencrypt','letsencrypt-api':'letsencrypt','certbot-releases':'certbot','suse-csaf':'suse','redhat-security-data':'redhat','un-ods-documents':'un-ods','un-parallel-corpus':'un-dgacm'}
verified={'un-odet-dpi','un-igf','undp-digital-development','eff-updates','fsfe-newsletter','letsencrypt-api'}
pending={'un-ai-dialogue','sfc-news','letsencrypt-status','un-desa-voice'}
for x in prior['candidates']['sources']:
    sid=x['id']; pid=candidate_ids[sid]
    group='ONU y gobernanza digital' if sid.startswith(('un-','undp-')) else ('Derechos digitales y software libre' if sid in ('eff-updates','fsfe-newsletter','sfc-news') else 'Fabricantes y software')
    p=pub(pid,{'letsencrypt':'ISRG · Let’s Encrypt','certbot':'Certbot','redhat':'Red Hat'}.get(pid,x['publisher']),group,x['url'])
    st='verified' if sid in verified else ('documented-pending' if sid in pending else 'documentary')
    kind={'un-odet-dpi':'email','un-igf':'email','undp-digital-development':'email','un-desa-voice':'email','eff-updates':'rss','fsfe-newsletter':'email/rss','letsencrypt-api':'email/rss','letsencrypt-status':'rss','sfc-news':'rss','redhat-security-data':'api/csaf','suse-csaf':'api/csaf'}.get(sid,x['kind'])
    channel(p,sid+'-extra',x['channel'],kind,st,x['url'],x['accessEvidence'],x['url'] if st=='verified' else None,'Canal documentado; no habilitado automáticamente.',x['rights'],x['rightsEvidence'])
    if x['tags']:p.setdefault('tags',[]);p['tags']=sorted(set(p['tags']+x['tags']))
for x in prior['maintenance']['proyectos']:
    pid=x['id'];p=pub(pid,x['nombre'],'Mantenimiento Linux')
    if pid not in base_ids.values() and p['group']=='Fabricantes y software':pass
    for c in x['canales']:
        if not p['home']:p['home']=c['urlFuente']
        channel(p,c['id'],c['titulo'],c['tipo'],'verified' if c['urlSuscripcion'] else 'documentary',c['urlCanal'],c['urlFuente'],c['urlSuscripcion'],c['nota'],'Canal técnico; licencia de cada mensaje por verificar.')
    if not x['canales']:p['notes'].append('Proyecto identificado; canal de mantenimiento todavía sin verificar.')
p=pub('un-pact','ONU · Pacto para el Futuro','ONU y gobernanza digital','https://www.un.org/pact-for-the-future/en/get-involved')
channel(p,'un-pact-newsletter','Boletín del Pacto para el Futuro','email','verified','https://www.un.org/pact-for-the-future/en/get-involved','https://www.un.org/pact-for-the-future/en/get-involved','https://www.un.org/pact-for-the-future/en/get-involved','Alta voluntaria en la web oficial.')
p=pub('nist','NIST · Computer Security Resource Center','CERT, CSIRT e instituciones','https://csrc.nist.gov/')
channel(p,'nist-csrc-email','Actualizaciones CSRC por correo','email','verified','https://csrc.nist.gov/','https://csrc.nist.gov/','https://csrc.nist.gov/','La página oficial ofrece el enlace de suscripción.','Publicaciones oficiales generalmente de dominio público en EE.UU.; comprobar material de terceros.','https://www.nist.gov/nist-research-library/library-faqs')
ccn='https://www.ccn-cert.cni.es/es/aviso-legal.html'; unr='https://digitallibrary.un.org/record/142743/files/ST_AI_189_Add-9_Rev-2-EN.pdf#page=3'; unr2='https://uncitral.un.org/sites/default/files/media-documents/uncitral/en/policy_manual_rev_sept_2020.pdf#page=46'; nist='https://www.nist.gov/nist-research-library/library-faqs'
ccnright='Consulta por enlace; reproducción/adaptación requiere autorización escrita. No archivado íntegro.'
unright='Documento oficial: regla general dominio público salvo excepciones y publicaciones editoriales; referencia sin copia.'
unnews='Boletín informativo ONU: regla general dominio público para material propio, excepciones y terceros por comprobar; sólo referencia.'
nistRight='Publicación oficial NIST: regla general dominio público en EE.UU.; excepciones de terceros; sólo referencia.'
pq=['PostQuantum','criptografia','sistemas','riesgos']; hndl=pq+['HNDL','confidencialidad']
doc('ccn-cert','ccn-bp37','CCN-TEC 009 BP/37 · Recomendaciones para una transición postcuántica segura','2026-07','guía','https://www.ccn-cert.cni.es/es/informes/informes-de-buenas-practicas-bp/7476-ccn-cert-bp-37-transicionpqc/file.html',pq+['criptoagilidad'],ccnright,ccn,'Lectura orientativa para inventario, evaluación y planificación de la migración.')
doc('ccn-cert','ccn-guia862','CCN-STIC-862 · Criterios de aplicabilidad de las medidas del ENS ante la amenaza cuántica','2026-11','guía','https://www.ccn-cert.cni.es/es/pdf/guias/series-ccn-stic/800-guia-esquema-nacional-de-seguridad/7532-ccn-stic-862-criterios-de-aplicabilidad-de-las-medidas-del-ens-ante-la-amenaza-cuantica/file.html',hndl,ccnright,ccn,'Orientación sobre el horizonte de protección y gestión del riesgo durante el ciclo de vida.')
doc('ccn-cert','ccn-hoja-ruta','Hoja de ruta de la transición a la criptografía postcuántica en España','2026-11-19','novedad institucional','https://www.ccn-cert.cni.es/en/updated-security/ccn-news/13212-el-centro-criptologico-nacional-publica-la-hoja-de-ruta-de-la-transicion-a-la-criptografia-postcuantica-en-espana.html',pq+['criptoagilidad'],ccnright,ccn,'Referencia de planificación nacional y organizativa.')
doc('ccn-cert','ccn-dic04','Transición postcuántica: comunicado sobre los avances recientes en IA','2026-12-04','novedad institucional','https://www.ccn-cert.cni.es/es/seguridad-al-dia/actualidad-ccn/13220-el-ccn-pide-mantener-el-ritmo-de-la-transicion-postcuantica-los-avances-recientes-en-ia-no-cambian-el-riesgo-actual-pero-refuerzan-la-necesidad-de-planifica.html',pq+['ia-responsable'],ccnright,ccn,'Diferenciar investigación reciente, riesgo actual y horizonte de transición.')
doc('ccn-cert','ccn-dic14','Actualización CCN-STIC 221 y 807 y sello Quantum Resistant','2026-12-14','novedad institucional','https://www.ccn-cert.cni.es/es/seguridad-al-dia/novedades-ccn-cert/13225-el-ccn-actualiza-sus-guias-de-criptografia-y-lanza-el-sello-quantum-resistant-para-facilitar-la-transicion-a-la-criptografia-postcuantica.html',pq+['mantenimiento'],ccnright,ccn,'Consultar mecanismos criptográficos y requisitos de transición actualizados.')
doc('ccn-cert','ccn-jornadas-hndl','XX Jornadas STIC · Automatización y criptografía postcuántica en un SOC institucional','2026-11','ponencia (programa)','https://jornadas.ccn-cert.cni.es/es/programa-xxjornadas/xx-jornadas/ponencia/del-soar-al-soc-ag-ntico-automatizaci-n-ia-y-criptograf-a-postcu-ntica-en-un-soc-institucional',hndl+['monitorizacion'],ccnright,ccn,'Ejemplo formativo de HNDL y de inventariado de activos criptográficos.')
doc('nist','nist-ir8547','NIST IR 8547 · Transition to Post-Quantum Cryptography Standards','2026-10-27','informe','https://csrc.nist.gov/pubs/ir/8547/final',pq+['criptoagilidad'],nistRight,nist,'Contraste internacional con los plazos y la metodología de migración.')
doc('nist','nist-pqc','Post-Quantum Cryptography · FIPS 203, 204 y 205','2024-08','programa de estándares','https://csrc.nist.gov/Projects/Post-Quantum-Cryptography',pq+['mantenimiento'],nistRight,nist,'Distinguir establecimiento de claves de firmas digitales.')
doc('nist','nist-hndl','What Is Post-Quantum Cryptography?','2024','orientación','https://www.nist.gov/cybersecurity-and-privacy/what-post-quantum-cryptography',hndl,nistRight,nist,'Introducción al riesgo de datos cifrados con confidencialidad prolongada.')
doc('nist','nist-dic03','NIST Statement on Implications of Recent Research on Cryptographic Security','2026-12-03','comunicado','https://www.nist.gov/pqc/nist-statement-implications-recent-research-cryptographic-security',pq,nistRight,nist,'Actualización sobre investigación y prioridades de transición.')
doc('un-ods','un-res-79-325','A/RES/79/325 · Panel científico internacional y Diálogo mundial de gobernanza de IA','2025-08-26','resolución oficial','https://digitallibrary.un.org/record/4087699?ln=es',['gobernanza-digital','ia-responsable','riesgos'],unright,unr,'Signatura y documento oficial de referencia.')
doc('un-ods','un-res-79-1','A/RES/79/1 · Pacto para el Futuro y Pacto Digital Global','2024-09-22','resolución oficial','https://docs.un.org/es/A/RES/79/1',['gobernanza-digital','desarrollo-sostenible'],unright,unr,'Marco formal de cooperación y gobernanza.')
doc('un-pact','un-pact-march','Pact for the Future newsletter · marzo 2026','2026-03','boletín','https://www.un.org/pact-for-the-future/en/media/80',['gobernanza-digital','desarrollo-sostenible'],unnews,unr2,'Edición pública del boletín, no copia de correspondencia personal.')
doc('un-pact','un-pact-april','Pact for the Future newsletter · abril 2026','2026-04','boletín','https://www.un.org/pact-for-the-future/en/media/85',['gobernanza-digital','desarrollo-sostenible'],unnews,unr2,'Edición pública de abril.')
doc('un-pact','un-pact-may','Pact for the Future newsletter · mayo 2026','2026-05','boletín','https://www.un.org/pact-for-the-future/en/media/88',['gobernanza-digital','desarrollo-sostenible'],unnews,unr2,'Edición pública de mayo.')
doc('un-desa','un-desa-dec','UN DESA Voice · diciembre 2026','2026-12','boletín','https://desapublications.un.org/un-desa-voice/december-2026',['gobernanza-digital','ia-responsable','derechos-digitales'],unnews,unr2,'Boletín público con gobernanza de Internet y gobierno digital.')
doc('un-igf','igf-nairobi','IGF Nairobi 2026 · resultados y materiales oficiales','2026-12','directorio de actas','https://www.intgovforum.org/en/dashboard/igf-2026',['gobernanza-digital','derechos-digitales'],unright,unr,'Directorio de resultados, no boletín recibido personalmente.')
doc('un-ai-panel','un-ai-preliminary','Informe preliminar del Panel científico internacional sobre IA','2026-07','informe editorial','https://moldova.un.org/en/318912-independent%C2%A0international%C2%A0scientific%C2%A0panel%C2%A0%C2%A0ai-launches%C2%A0preliminary%C2%A0report%C2%A0%C2%A0ai%C2%A0opportunities',['ia-responsable','datos','riesgos'],'Copyright y reserva de derechos de la ONU; verificar permisos específicos. Sólo referencia.','https://moldova.un.org/sites/default/files/2026-07/en_Preliminary%20Report_.pdf#page=2','Distinguir evaluación científica de documentos oficiales de dominio público.')
doc('undp','undp-digital-archive','Digital for Development · archivo de newsletters','2026','directorio de boletines','https://www.undp.org/digital/newsletters',['gobernanza-digital','desarrollo-sostenible'],'Política PNUD: reproducción sistemática requiere permiso; sólo referencia.','https://www.undp.org/copyright-terms-use','Archivo público de ediciones, no copias del correo recibido.')
# Deliberately avoid publishing personally received mail or activating any channel.
for p in publishers.values():
    p['notes']=list(dict.fromkeys(p['notes']))
d={'schemaVersion':1,'reviewedOn':'2026-12-30','collectionMode':'referencias-editoriales','sourceCommits':['e5a3a5a1ff73d30fb46d5661c881f92dae3fd7db','81df00ca87cc54decaca58a013abca5211271adc'],'publishers':sorted(publishers.values(),key=lambda x:(x['group'],x['name'].casefold()))}
(P/'biblioteca.json').write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n')
print(len(d['publishers']),sum(len(p['channels']) for p in d['publishers']),sum(len(p['documents']) for p in d['publishers']))
