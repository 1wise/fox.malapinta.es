# Timestamp: 2026-12-31 | Version: 1.0.0
# Author & Credits: https://www.alawise.es/1-s
"""Reproduce the frozen FOX audit offline. Never write to a source tree."""
import argparse
import csv
import hashlib
import json
import re
import shutil
import subprocess
import sys
import tempfile
import types
import unittest
from collections import Counter, defaultdict
from pathlib import Path

from jsonschema import Draft202012Validator, FormatChecker

BASE = Path(__file__).resolve().parent
PIN = json.loads((BASE / 'insumos.json').read_bytes())
CORTE = PIN['inputCommit']
HEX = re.compile('[0-9a-f]{64}')
OBS, ARC = 'observatorio', 'archivo'


def validar(cond, msg):
    if not cond:
        raise ValueError(msg)


def sha(buf):
    return hashlib.sha256(buf).hexdigest()


def canon(obj):
    return json.dumps(obj, ensure_ascii=False, sort_keys=True,
                      separators=(',', ':'), allow_nan=False)


def guardar(ruta, obj):
    ruta.parent.mkdir(parents=True, exist_ok=True)
    ruta.write_text(json.dumps(obj, ensure_ascii=False, sort_keys=True,
                               indent=2, allow_nan=False) + '\n', encoding='utf8')


def verificar(ruta, esperado):
    validar(ruta.is_file() and not ruta.is_symlink() and
            sha(ruta.read_bytes()) == esperado, str(ruta))


def verificar_lista(raiz, pin, parcial=False):
    lista = raiz / 'MANIFEST.sha256'
    verificar(lista, pin)
    archivos = {}
    for linea in lista.read_text().splitlines():
        suma, ruta = linea.split('  ', 1)
        validar(HEX.fullmatch(suma) and ruta not in archivos and
                not ruta.startswith('/') and '..' not in ruta.split('/'), ruta)
        verificar(raiz / ruta, suma)
        archivos[ruta] = suma
    reales = {f.relative_to(raiz).as_posix() for f in raiz.rglob('*') if f.is_file()}
    faltan = reales - archivos.keys() - {'MANIFEST.sha256'}
    validar(parcial or not faltan, str(faltan))
    return archivos, sorted(faltan)


def extraer(repo, tmp):
    # Read exact objects, independent of the current branch or uncommitted files.
    for carpeta, ref, rutas in (
        ('data', CORTE, ['feeds/fox-' + k + '/current/' for k in PIN['feeds']]),
        ('contract', PIN['contractCommit'], [PIN['contractPath'] + '/', *PIN['support']]),
        ('avatar', PIN['avatarCommit'], [PIN['avatarPath'] + '/'])
    ):
        git = ['git', '-C', str(repo)]
        nombres = subprocess.check_output(
            git + ['ls-tree', '-rz', '--name-only', ref, '--', *rutas])
        for nombre in nombres.decode().split('\0'):
            if not nombre:
                continue
            validar(any(nombre == p or (p.endswith('/') and nombre.startswith(p))
                        for p in rutas) and '..' not in nombre.split('/'), nombre)
            ruta = tmp / carpeta / nombre
            ruta.parent.mkdir(parents=True, exist_ok=True)
            with ruta.open('xb') as fd:
                subprocess.run(git + ['cat-file', 'blob', ref + ':' + nombre],
                               stdout=fd, check=True)


def contrato(src, tmp):
    paq = src / PIN['contractPath']
    lista, _ = verificar_lista(paq, PIN['contractListSha256'])
    validar(lista['mechanical/derivation.json'] == PIN['derivationSha256'], 'derivation')
    der = json.loads((paq / 'mechanical/derivation.json').read_bytes())
    validar(len(der['fileSha256']) == 4 and
            all(lista[k] == v for k, v in der['fileSha256'].items()), 'pins')
    for nombre, huella in PIN['support'].items():
        verificar(src / nombre, huella)
    for prueba in ('test_mechanical.ts', 'test_batch.ts'):
        subprocess.run(['node', str(paq / 'mechanical' / prueba)], check=True)
    # Reconstruct only the curriculum paths used by rag.pick, with a closed
    # namespace for unused network, tracker and database imports.
    tmp.mkdir()
    for ruta in lista:
        if ruta.startswith(('fox_crawler/', 'data/', 'tests/')):
            dst = tmp / ruta
            dst.parent.mkdir(exist_ok=True)
            shutil.copyfile(paq / ruta, dst)
    antiguos = {}
    for nombre in PIN['support']:
        ruta = src / nombre
        if ruta.name in ('rag-tags-v1.3.json', 'tag-rules.json'):
            antiguos[ruta.name] = json.loads(ruta.read_bytes())
        elif ruta.name.startswith('propuestas-'):
            prop = json.loads(ruta.read_bytes())
        elif ruta.name == 'library.py':
            shutil.copyfile(ruta, tmp / 'fox_crawler/library.py')
        elif ruta.parent.name in ('data', 'fox_crawler', 'fox_archive'):
            dst = tmp / ruta.parent.name / ruta.name
            dst.parent.mkdir(exist_ok=True)
            shutil.copyfile(ruta, dst)
    sys.path.insert(0, str(tmp))
    for ns in ('fox_crawler', 'fox_archive'):
        (tmp / ns / '__init__.py').touch()
    for nombre in ('fox_crawler.observatory',
                   'fox_crawler.reference_graph', 'fox_crawler.bugzilla_cache',
                   'fox_archive.archive'):
        sys.modules[nombre] = types.ModuleType(nombre)
    from fox_crawler import mechanical_map as mm, rag, tag_engine as te
    mapa, nav = mm.load()
    tax, ver, config, _ = te.registry()
    validar(config == der['taxonomyConfigurationSha256'] and ver == der['version']
            == mapa['version'] == '1.6.0' and der['mapSha256'] == mm.MAP_SHA, 'config')
    ant = antiguos['rag-tags-v1.3.json']
    reglas = json.loads((tmp / 'data/tag-rules.json').read_bytes())['rules']
    prev = antiguos['tag-rules.json']['rules']
    nuevos = set(tax['labels']) - ant['labels'].keys()
    pendientes = {p['id'] for p in prop['proposals']}
    validar(ant['labels'].items() <= tax['labels'].items() and len(ant['labels']) == 140
            and all(ant[k] == tax[k] for k in ('kindDefaults', 'sourceAdditions'))
            and all(r in reglas for r in prev) and len(reglas) == len(prev) + 40
            and nuevos == set(mapa['activatedTags']) and len(nuevos) == 40
            and len(pendientes) == 40 and not pendientes.intersection(tax['labels']),
            'taxonomy regression')
    casos = unittest.defaultTestLoader.discover(str(tmp / 'tests'), 'test_hardware_taxonomy.py')
    res = unittest.TextTestRunner().run(casos)
    validar(res.wasSuccessful() and res.testsRun == 4, 'hardware')
    rag_qa = {}
    for col, n in [('catedra', 6), ('catedra-v2', 12)]:
        ctx = {}
        for disc in nav['disciplines']:
            perfil = 'riesgos' if disc['id'] == 'analisis_riesgos' else disc['id']
            for rama in disc['branches']:
                if col == 'catedra' and rama['layer'] == 'hardware':
                    continue
                clave = rama['id']
                r = rag.pick('', perfil, col, '', 'gemma', theme=clave)
                item, = r['entries']
                validar(r['matches'] == 1 and item['id'] == clave and
                        item['collection'] == col and r['observatoryAvailable'] is False and
                        r['contextSha256'] == sha(canon(r['entries']).encode()), clave)
                if rama['layer'] == 'hardware':
                    cur = item['curriculum']
                    validar(cur['anchor'] == rama['anchor'] and cur['steps'] == []
                            and cur['atlasBindings'] == [], clave)
                ctx[clave] = r['contextSha256']
        validar(len(ctx) == 4 * n, col)
        rag_qa[col] = {'themes': len(ctx), 'contextsSha256': sha(canon(ctx).encode())}
    try:
        rag.pick('', 'all', 'catedra', '', 'gemma', theme='hw-memoria-volatil')
    except ValueError:
        pass
    else:
        raise ValueError('hardware in v1')
    return paq, te, mapa, dict(der, filesChecked=len(lista), previousLabels=140,
        previousRules=len(prev), hardware=40, groups=len(mapa['groups']), pendingV14=40,
        branches=len(mapa['branches']), connections=len(mapa['connections']),
        rag=rag_qa, hardwareTests=res.testsRun, syntheticRepeat=2000, originalComparisons=100)


def leer(ruta):
    with ruta.open(encoding='utf8') as fd:
        for linea in fd:
            yield json.loads(linea)


def comprobar_fila(fila):
    datos = {k: v for k, v in fila.items() if k != 'rowSha256'}
    validar(sha(canon(datos).encode()) == fila['rowSha256'], 'rowSha256')


def observatorio(raiz, man, mapa, te, paq, tmp):
    delta = json.loads((raiz / 'delta.json').read_bytes())
    altas, cambios = set(delta['added']), set(delta['updated'])
    validar(not altas & cambios and not delta['removedFromCurrentSnapshot'] and
            len(altas) == len(delta['added']) and len(cambios) == len(delta['updated']), 'delta')
    cola = list(leer(raiz / 'editorial-queue.jsonl'))
    validar([q['recordId'] for q in cola] == sorted(altas | cambios), 'queue keys')
    indice, filas, urls, lenguas = {}, {}, Counter(), Counter()
    fuentes = {src: Counter() for src in man['enabledSourceIds']}
    # Validate the two-row pilot before running all the other sources.
    lotes = sorted((raiz / 'records').glob('*.jsonl'), key=lambda p: (p.stem != 'amd-security', p.name))
    ruta = tmp / 'navegacion.jsonl'
    with ruta.open('w', encoding='utf8') as fd:
        for lote in lotes:
            src = lote.stem
            perm = man['sourcePermissions'][src]
            cuenta = fuentes[src]
            for fila in leer(lote):
                comprobar_fila(fila)
                rid = fila['recordId']
                validar(HEX.fullmatch(rid) and rid not in indice and fila['sourceId'] == src, rid)
                validar(fila['licenseNotice'] == perm['licence'] and
                        all(fila[k] == perm[k] for k in ('rightsEvidence', 'accessEvidence'))
                        and fila['classification'] == 'documentary_reference_not_local_incident'
                        and fila['reuseScope'] == 'bibliographic_metadata_and_factual_identifiers_only',
                        'rights:' + src)
                indice[rid] = fila['rowSha256']
                filas[rid] = fila
                urls[fila['canonicalUrl']] += 1
                lenguas[fila['language']] += 1
                cuenta['records'] += 1
                cuenta['added'] += rid in altas
                cuenta['updated'] += rid in cambios
                cuenta['missingEnrichment'] += not fila.get('enrichments')
                cuenta['hasEvidence'] += bool(fila.get('tagEvidence'))
                cuenta['noTags'] += not fila['tags']
                cuenta['hardwareTags'] += bool(set(fila['tags']) & mapa['activatedTags'].keys())
                cuenta['languageOutsideV1'] += fila['language'] not in ('es', 'ca', 'fr', 'en')
                motivos = te.classify('observatorio', fields={'title': fila['title']})['tagEvidence']
                terminos = {k: [v for v in vs if v.startswith('lexical:title:')]
                            for k, vs in motivos.items() if k in fila['tags']
                            and any(v.startswith('lexical:title:') for v in vs)}
                entrada = {k: fila[k] for k in ('sourceId', 'recordId', 'rowSha256', 'tags', 'tagEvidence') if k in fila}
                fd.write(canon(dict(entrada, inputCommit=CORTE, titleMatches=terminos)) + '\n')
    validar(len(indice) == man['recordsCount'] == len(cola) + delta['unchanged']
            and sha(canon(indice).encode()) == man['recordHashesSha256'], 'record index')
    validar({k: v['records'] for k, v in fuentes.items() if v['records']} == man['sourceCounts'],
            'source counts')
    for q in cola:
        fila = filas[q['recordId']]
        validar(q == dict(recordId=fila['recordId'], sourceId=fila['sourceId'],
                          rowSha256=fila['rowSha256'], title=fila['title'], source=fila['canonicalUrl'],
                          tags=fila['tags'], status='pending_editorial'), 'queue row')
    with ruta.open('rb') as fd:
        rutas = json.loads(subprocess.check_output(
            ['node', str(BASE / 'navegacion.mjs'), str(paq), CORTE], stdin=fd))
    for src, v in rutas['sources'].items():
        fuentes[src].update(v)
    total = Counter()
    for v in fuentes.values():
        total.update(v)
    grupos = defaultdict(list)
    for fila in filas.values():
        if urls[fila['canonicalUrl']] > 1:
            grupos[fila['canonicalUrl']].append(fila)
    cruces = []
    for url, grupo in sorted(grupos.items()):
        campos = ['facts', 'language', 'cves', 'published', 'tags', 'licenseNotice',
                  'publisher', 'metadataSha256', 'rightsEvidence', 'accessEvidence']
        cruces.append(dict(urlSha256=sha(url.encode()), rows=[
            {k: f[k] for k in ('sourceId', 'recordId', 'rowSha256')} for f in grupo],
            differingFields=[k for k in campos if any(f.get(k) != grupo[0].get(k) for f in grupo)]))
    validar(total['missingEnrichment'] == man['enrichmentCoverage']['pendingEnrichmentCount']
            and not total['hasEvidence'] and not total['direct'], 'unexpected evidence')
    # The incremental queue is a change list, not a completeness check.
    pendientes = {rid for rid, fila in filas.items() if not fila.get('enrichments')}
    comunes = set.intersection(*(set(v['tags']) for v in filas.values()))
    ayudas = {k: mapa['tagToBranches'][k] for k in sorted(comunes - set(mapa['facetOnly']))}
    return filas, fuentes, rutas, dict(
        missingEnrichmentInDelta=len(pendientes & (altas | cambios)),
        missingEnrichmentOutsideDelta=len(pendientes - (altas | cambios)),
        sharedNonFacetTags=ayudas,
        pilotInDelta=sum(filas[k]['sourceId'] == 'amd-security' for k in altas | cambios),
        counts=total, languages=lenguas, recordHashesSha256=man['recordHashesSha256'],
        verifiedRows=len(indice), duplicateRecordIds=0, queue=len(cola), unchanged=delta['unchanged'],
        repeatedUrls=len(cruces), sharedReferences=cruces, surplusUrlRows=len(filas)-len(urls),
        navigationResultSha256=rutas['resultSha256'])


def archivo(raiz, man, lista, filas):
    conteo, partes, cuentas = Counter(), Counter(), Counter()
    # One local key per partition. A repeated identifier in two partitions
    # must be reported, never silently merged or promoted to a recordId.
    ids = defaultdict(Counter)
    comunes = {v['canonicalUrl'] for v in filas.values()}
    amd = {v['canonicalUrl']: v for v in filas.values() if v['sourceId'] == 'amd-security'}
    espejo = []
    cruces, pares = set(), set()
    lotes = {}
    for lote in man['shards']:
        ruta = lote['file']
        _, src, parte, _ = ruta.split('/')
        validar(src in ('alpine', 'nvd') and ruta not in lotes and
                lote['sha256'] == lista[ruta], ruta)
        derechos = man['sourceRights'][src]
        n = 0
        for fila in leer(raiz / ruta):
            comprobar_fila(fila)
            validar(fila['public'] is True and fila['source'] == src and fila['partition'] == parte
                    and fila['scope'] == 'documentary_reference_not_local_incident'
                    and derechos.items() <= fila.items(), ruta)
            clave = (src, parte, fila['id'])
            validar(clave not in pares, 'duplicate native key')
            pares.add(clave)
            ids[src][fila['id']] += 1
            cuentas['withRecordId'] += 'recordId' in fila
            cuentas['withTagEvidence'] += 'tagEvidence' in fila
            cuentas['withTags'] += 'tags' in fila
            if fila['url'] in comunes:
                cruces.add(fila['url'])
                cuentas['rowsSharingObservatoryUrl'] += 1
            if fila['url'] in amd:
                reciente = amd[fila['url']]
                espejo.append(dict(recordId=reciente['recordId'], partition=parte, source=src,
                    archivalRowSha256=fila['rowSha256'],
                    sameCve=fila['id'] in reciente['cves'],
                    sameStatus=fila['fields'].get('status') == reciente['facts']['nvd']['vulnStatus']))
            n += 1
        validar(n == lote['count'] and 0 < n <= 10000, ruta)
        conteo[src] += n
        partes[src, parte] += n
        lotes[ruta] = n
    esperadas = {(p['source'], p['partition']): p['records'] for p in man['partitions']}
    validar(len(esperadas) == len(man['partitions']) and partes == Counter(esperadas) and
            conteo == man['sourceCounts'] and sum(conteo.values()) == man['recordCount'] and
            set(lotes) == {k for k in lista if k.startswith('records/')}, 'archive')
    return lotes, dict(verifiedRows=len(pares), sourceCounts=conteo, duplicateNativeKeys=0,
        shards=len(lotes), declaredPartitions=len(esperadas), partitionsWithRows=len(partes),
        uniqueIdsPerSource={s: len(v) for s, v in ids.items()},
        idsInMultiplePartitions={s: sum(n > 1 for n in v.values()) for s, v in ids.items()},
        distinctSharedUrls=len(cruces), pilotUrlMatches=espejo, **cuentas)


def revisar_amd(src, carpeta, filas, mapa, rutas, destino):
    raiz = carpeta / PIN['avatarPath']
    for nombre, pin in PIN['avatar'].items():
        verificar(carpeta / nombre, pin)
    lotes, fuera = verificar_lista(raiz, PIN['avatar'][PIN['avatarPath'] + '/MANIFEST.sha256'], True)
    validar(fuera == ['README.md', 'manifest.json'] and len(lotes) == 1, 'avatar files')
    man = json.loads((raiz / 'manifest.json').read_bytes())
    validar(man['inputCommit'] == CORTE and man['shard'] == 'amd-security' and
            man['taxonomyConfigurationSha256'] == mapa['taxonomyConfigurationSha256']
            and man['taxonomy'] == '1.6.0' and 'derivationSha256' not in man, 'avatar manifest')
    esquema = next(src / p for p in PIN['support'] if p.endswith('schema.json'))
    val = Draft202012Validator(json.loads(esquema.read_bytes()), format_checker=FormatChecker())
    dictamen = {}
    for p in leer(raiz / 'proposals-amd-security.jsonl'):
        val.validate(p)
        rid = p['recordId']
        fila = filas[rid]
        validar(rid not in dictamen and fila['sourceId'] == man['shard'] and
                p['inputCommit'] == CORTE and p['rowSha256'] == fila['rowSha256']
                and p['language'] == fila['language'] and p['sourceRefs'] == [fila['canonicalUrl']]
                and p['project'] == 'fox.malapinta.es' and p['dataset'] == OBS
                and mapa['disciplineAliases'][p['discipline']] == 'sistemas', rid)
        # These are literal checks for this pilot, not a general fact extractor.
        dato = fila['facts']['nvd']
        punto, = dato['scores']
        cve, = fila['cves']
        cwe, = dato['cwes']
        esperados = [cve, cwe, dato['vulnStatus'], dato['published'][:10],
                     punto['type'].lower() + ' CVSS ' + punto['version'],
                     'baseScore ' + str(punto['baseScore']), punto['source']]
        validar(all(v in p['orientation'] for v in esperados) and cve in p['title']
                and not dato['products'] and 'tagEvidence' not in fila and
                {'amd', 'hardware', 'silicio'}.issubset(fila['tags']), rid)
        nav = rutas['pilot'][rid]
        validar(not nav['direct'], 'unsubstantiated route')
        dictamen[rid] = dict(inputCommit=CORTE, recordId=rid, rowSha256=fila['rowSha256'],
            sourceId=fila['sourceId'], language=fila['language'], source=fila['canonicalUrl'],
            publisher=fila['publisher'], licenseNotice=fila['licenseNotice'],
            rightsEvidence=fila['rightsEvidence'], accessEvidence=fila['accessEvidence'],
            avatarCommit=PIN['avatarCommit'], proposalCanonicalSha256=sha(canon(p).encode()),
            tagsSha256=sha(canon(fila['tags']).encode()), tagEvidenceSha256=None,
            tagsAndEvidenceSha256=None, avatarDerivationSha256=None,
            auditDerivationSha256=PIN['derivationSha256'], navigation=nav,
            factualCheck='pass', editorialStatus='pending_human_review',
            integration='blocked', ccEligible=False, countsAsGameplayEvidence=False)
    validar(len(dictamen) == man['recordsProcessed'] == 2, 'pilot size')
    (destino / 'revision-amd.jsonl').write_text(''.join(canon(dictamen[k]) + '\n'
        for k in sorted(dictamen)), encoding='utf8')
    return dict(verified=len(dictamen), pending=len(dictamen), acceptedForIntegration=0, rejectedRows=0,
        hashesListed=lotes, notCoveredByAuthor=fuera, generatedAtDeclared=man['generatedAt'],
        derivationProvided=False, evidenceProvided=False, authorReplayVerified=False,
        auditReplayVerified=True, cacheable=0)


def edicion_cc(man, listas, lotes, filas, destino):
    # Each file is already a projection of a single licensed source.
    # Keep pointers and source terms only. Never reproduce protected text.
    cc = man['cc']
    lista = []
    cantidades = {OBS: Counter(), ARC: Counter()}
    permisos = {}
    editores = defaultdict(set)
    for fila in filas.values():
        editores[fila['sourceId']].add(fila['publisher'])
    for corpus in (OBS, ARC):
        validar(cc['upstream'][corpus] == dict(generatedAt=man[corpus]['generatedAt'],
                manifestSha256=listas[corpus]['manifest.json']), 'upstream')
    for ruta, huella in sorted(listas['cc'].items()):
        if not ruta.endswith('.jsonl'):
            continue
        origen, rel = ruta.split('/', 1)
        validar(huella == listas[origen][rel], ruta)
        if origen == OBS:
            src = Path(rel).stem
            n = man[OBS]['sourceCounts'][src]
            lic = cc['sourceLicenses'][src]
            aviso = man[OBS]['sourcePermissions'][src]
            texto = aviso['licence']
            atrib = sorted(editores[src])
        else:
            src = rel.split('/')[1]
            validar(origen == ARC and src == 'alpine', ruta)
            n = lotes[rel]
            lic = cc['archiveLicense']
            aviso = man[ARC]['sourceRights'][src]
            texto = aviso['licenseNotice']
            atrib = [aviso['attribution']]
        prefijo = {'CC0-1.0': 'CC0 1.0', 'CC-BY-4.0': 'CC BY 4.0',
                   'CC-BY-SA-4.0': 'CC BY-SA 4.0'}[lic]
        validar(texto.startswith(prefijo) and src != 'nvd', 'license ' + src)
        cantidades[origen][src] += n
        key = origen + '/' + src
        permisos[key] = dict(license=lic, attribution=atrib, licenseNotice=texto, rightsEvidence=aviso['rightsEvidence'],
                             accessEvidence=aviso['accessEvidence'])
        lista.append(dict(path=ruta, sha256=huella, sourceKey=key, records=n))
    validar(cantidades == cc['sourceCounts'] and
            {k: sum(v.values()) for k, v in cantidades.items()} == cc['recordsCount'], 'CC totals')
    guardar(destino / 'cc/indice.json', dict(inputCommit=CORTE, root='feeds/fox-cc/current',
            scope='pointers_to_public_metadata_only', upstream=cc['upstream'], sourceTerms=permisos,
            originalNotice='LICENSE-DATA.md', recordsByCorpus=cc['recordsCount'], files=lista,
            proposalCount=0, publicationAuthorized=False))
    return dict(files=len(lista), identicalToUpstream=len(lista), records=cc['recordsCount'],
                proposals=0, sourceCounts=cantidades)


def tablas(destino, fuentes, rutas, mapa, filas):
    with (destino / 'pendientes.csv').open('w', encoding='utf8', newline='') as fd:
        w = csv.writer(fd, lineterminator='\n')
        w.writerow(['inputCommit', 'sourceId', 'recordId', 'rowSha256', 'language', 'reason'])
        for v in sorted(filas.values(), key=lambda x: (x['sourceId'], x['recordId'])):
            clave = [CORTE, v['sourceId'], v['recordId'], v['rowSha256'], v['language']]
            if not v.get('enrichments'):
                w.writerow([*clave, 'missing_enrichment'])
            if v['language'] not in ('es', 'ca', 'fr', 'en'):
                w.writerow([*clave, 'language_outside_editorial_v1'])

    cols = ['records', 'added', 'updated', 'missingEnrichment', 'languageOutsideV1',
            'noTags', 'hasEvidence', 'unknownTags', 'hardwareTags', 'navigation',
            'multipleRoutes', 'direct', 'titleCheck']
    with (destino / 'fuentes.csv').open('w', encoding='utf8', newline='') as fd:
        w = csv.writer(fd, lineterminator='\n')
        w.writerow(['sourceId', *cols, 'avatar', 'ei', 'integrated'])
        for src, v in sorted(fuentes.items()):
            w.writerow([src, *[v[k] for k in cols], 2 if src == 'amd-security' else 0, 0, 0])
    with (destino / 'ramas.csv').open('w', encoding='utf8', newline='') as fd:
        w = csv.writer(fd, lineterminator='\n')
        w.writerow(['branchId', 'discipline', 'layer', 'anchor', 'navigation',
                    'direct', 'titleCheck', 'ei', 'integrated'])
        for k, v in sorted(mapa['branches'].items()):
            n = Counter()
            for f in rutas['matrix'][k].values():
                n.update(f)
            w.writerow([k, v['discipline'], v['layer'], v['anchor'], n['navigation'],
                        n['direct'], n['titleCheck'], 0, 0])
    guardar(destino / 'ramas-por-fuente.json', rutas['matrix'])


def ejecutar(src, destino, tmp):
    listas, man, total = {}, {}, {}
    for k, pin in PIN['feeds'].items():
        raiz = src / 'data/feeds' / ('fox-' + k) / 'current'
        listas[k], _ = verificar_lista(raiz, pin)
        validar(listas[k]['manifest.json'] == PIN['manifestSha256'][k], 'manifest ' + k)
        man[k] = json.loads((raiz / 'manifest.json').read_bytes())
        total[k] = dict(files=len(listas[k]), manifestSha256=listas[k]['manifest.json'],
                        sha256List=pin, bytesChecked=sum((raiz / p).stat().st_size for p in listas[k]))
    paq, te, mapa, controles = contrato(src / 'contract', tmp / 'modulos')
    validar(man[OBS]['tagConfigurationSha256'] == mapa['taxonomyConfigurationSha256'], 'taxonomy')
    destino.mkdir(parents=True, exist_ok=False)
    filas, fuentes, rutas, obs = observatorio(src / 'data/feeds/fox-observatorio/current',
            man[OBS], mapa, te, paq, tmp)
    amd = revisar_amd(src / 'contract', src / 'avatar', filas, mapa, rutas, destino)
    tablas(destino, fuentes, rutas, mapa, filas)
    lotes, hist = archivo(src / 'data/feeds/fox-archivo/current', man[ARC], listas[ARC], filas)
    cc = edicion_cc(man, listas, lotes, filas, destino)
    guardar(destino / 'resultados.json', dict(inputCommit=CORTE, integrity=total,
            derivationSha256=PIN['derivationSha256'], contract=controles, observatorio=obs,
            archivo=hist, cc=cc, avatar=amd, eiCommit=PIN['eiCommit']))


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    modo = cli.add_mutually_exclusive_group(required=True)
    modo.add_argument('--repo', type=Path, help='Local Git clone with pinned objects')
    modo.add_argument('--snapshots', type=Path, help='Pre-extracted data, contract and avatar trees')
    cli.add_argument('--out', type=Path, required=True, help='New output directory')
    args = cli.parse_args()
    with tempfile.TemporaryDirectory() as carpeta:
        tmp = Path(carpeta)
        if args.repo:
            extraer(args.repo, tmp)
        ejecutar(tmp if args.repo else args.snapshots.resolve(), args.out, tmp)
