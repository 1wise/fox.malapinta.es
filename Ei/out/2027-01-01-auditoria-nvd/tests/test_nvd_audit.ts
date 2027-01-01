/**
 * Timestamp: 2027-01-01
 * Version: 1.6.0
 * Author & Credits: https://www.alawise.es/1-s
 *
 * Integration, negative-case, editorial-schema, and determinism test suite
 * for Ei/out/2027-01-01-auditoria-nvd/ (shard nvd/2002/000001, 6,771 records).
 */

import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { join, resolve } from 'node:path';
import {
  compileMechanical,
  validateMechanicalMap,
  type MechanicalMap,
} from '../../../../../work/contract/mechanical/mechanical-intelligence.ts';
import {
  adp_evd_nvd,
  cal_sha,
  cmp_reg_etq,
  der_rec_id,
  sys_pin_nvd,
  type RegNvd,
} from '../engine/nvd_mechanical_engine.ts';

const dir_wrk = resolve(process.argv[2] ?? '../../../../../work');
const dir_sal = resolve(process.argv[3] ?? '..');

const map_obj = JSON.parse(
  readFileSync(join(dir_wrk, 'contract/data/fox-mechanical-map-v1.6.json'), 'utf8')
) as MechanicalMap;
validateMechanicalMap(map_obj);
const int_mec = compileMechanical(map_obj);
const reg_cmp = cmp_reg_etq(join(dir_wrk, 'contract/data/tag-rules.json'));
const etq_act = new Set(Object.keys(map_obj.labels));
const etq_fac = new Set(map_obj.facetOnly);

// 1. Negative test: generic alert without hardware component NEVER implies hw-disco-salud
const reg_alr: RegNvd = {
  id: 'CVE-2002-9991',
  rowSha256: '1'.repeat(64),
  source: 'nvd',
  partition: '2002',
  publisher: 'NIST / NVD',
  title: 'CVE-2002-9991 · generic vendor generic_app',
  url: 'https://nvd.nist.gov/vuln/detail/CVE-2002-9991',
  scope: 'documentary_reference_not_local_incident',
  licenseNotice: 'NVD factual',
  rightsEvidence: 'https://nvd.nist.gov/developers/terms-of-use',
  accessEvidence: 'https://nvd.nist.gov/vuln/data-feeds',
  fields: { cvss: [{ version: '2.0', score: 7.5, severity: 'HIGH' }], cwe: [], products: [{ vendor: 'acme', product: 'web_portal' }] },
};
const ev_alr = adp_evd_nvd(reg_alr, reg_cmp, etq_act, etq_fac);
const res_alr = int_mec({
  inputCommit: sys_pin_nvd.inp_cmt,
  recordId: der_rec_id(reg_alr.id, reg_alr.rowSha256),
  rowSha256: reg_alr.rowSha256,
  tags: [...ev_alr.tags, 'alertas'],
  tagEvidence: ev_alr.tagEvidence,
});
assert.equal(res_alr.candidates.length, 0, 'Generic alert must produce 0 semantic candidates (no hw-disco-salud, no forced discipline)');

// 2. Negative test: isolated Intel/AMD vendor NEVER implies cpu or direct hardware branch
const reg_vnd: RegNvd = {
  ...reg_alr,
  id: 'CVE-1999-1566',
  rowSha256: '2'.repeat(64),
  fields: { cvss: [{ version: '2.0', score: 5.0, severity: 'MEDIUM' }], cwe: [], products: [{ vendor: 'intel', product: 'iparty' }] },
};
const ev_vnd = adp_evd_nvd(reg_vnd, reg_cmp, etq_act, etq_fac);
assert.ok(ev_vnd.tags.includes('intel'), 'Vendor facet intel should be tagged');
assert.ok(!ev_vnd.tags.includes('cpu'), 'Isolated Intel vendor must NOT imply cpu');
const res_vnd = int_mec({
  inputCommit: sys_pin_nvd.inp_cmt,
  recordId: der_rec_id(reg_vnd.id, reg_vnd.rowSha256),
  rowSha256: reg_vnd.rowSha256,
  tags: ev_vnd.tags,
  tagEvidence: ev_vnd.tagEvidence,
});
assert.equal(
  res_vnd.candidates.filter((c) => c.relation === 'direct_semantic_candidate').length,
  0,
  'Isolated vendor must never produce a direct_semantic_candidate'
);

// 3. Negative test: bare kernel (non-Linux) NEVER implies linux
const reg_krn: RegNvd = {
  ...reg_alr,
  id: 'CVE-2002-9992',
  rowSha256: '3'.repeat(64),
  fields: { cvss: [], cwe: [], products: [{ vendor: 'freebsd', product: 'freebsd_kernel' }] },
};
const ev_krn = adp_evd_nvd(reg_krn, reg_cmp, etq_act, etq_fac);
assert.ok(ev_krn.tags.includes('kernel'), 'Explicit kernel product should match kernel');
assert.ok(!ev_krn.tags.includes('linux'), 'Non-Linux kernel must NOT imply linux');

// 4. Verify generated manifest, PARTS.json concatenation hashes, accounting (6,771), and editorial schema
const man = JSON.parse(readFileSync(join(dir_sal, 'manifest.json'), 'utf8'));
const prt = JSON.parse(readFileSync(join(dir_sal, 'PARTS.json'), 'utf8'));
assert.equal(man.pins.inputShardSha256, sys_pin_nvd.shd_sha);
assert.equal(man.determinismCheck.identicalByteForByte, true);
assert.equal(man.counts.totalRecords, 6771);
assert.equal(man.counts.proposalsEmitted + man.counts.pendingUnclassifiable, 6771);
assert.equal(man.counts.associationsEmitted, 6771);

const ver_str = (nom: 'proposals' | 'associations' | 'pending') => {
  const s = prt.streams[nom];
  let cat = '';
  let lin = 0;
  for (const p of s.parts) {
    const buf = readFileSync(join(dir_sal, s.directory, p.file));
    assert.equal(cal_sha(buf), p.sha256, `Part SHA mismatch: ${p.file}`);
    cat += buf.toString('utf8');
    lin += p.lines;
  }
  assert.equal(lin, s.totalLines, `Total line mismatch in ${nom}`);
  assert.equal(cal_sha(cat), s.globalSha256, `Global concatenated SHA mismatch in ${nom}`);
  return cat.split(/\r?\n/).filter(Boolean).map((l) => JSON.parse(l));
};

const prp_lst = ver_str('proposals');
const aso_lst = ver_str('associations');
const pnd_lst = ver_str('pending');
assert.equal(prp_lst.length + pnd_lst.length, 6771);
assert.equal(aso_lst.length, 6771);

// Strict openminds.editorial-proposal.v1 schema validation (additionalProperties: false)
const clv_per = new Set([
  'schema', 'project', 'dataset', 'inputCommit', 'recordId', 'rowSha256',
  'language', 'discipline', 'title', 'orientation', 'question', 'sourceRefs', 'status',
]);
const dsc_val = new Set(['data', 'systems', 'monitor', 'penetration']);
for (const p of prp_lst) {
  assert.equal(Object.keys(p).length, clv_per.size, 'Editorial proposal must have exact schema keys');
  for (const k of Object.keys(p)) assert.ok(clv_per.has(k), `Disallowed key: ${k}`);
  assert.equal(p.schema, 'openminds.editorial-proposal.v1');
  assert.equal(p.status, 'pending_human_review');
  assert.ok(/^[a-f0-9]{64}$/.test(p.recordId));
  assert.ok(/^[a-f0-9]{64}$/.test(p.rowSha256));
  assert.ok(/^[a-f0-9]{40}$/.test(p.inputCommit));
  assert.ok(dsc_val.has(p.discipline), `Invalid editorial discipline: ${p.discipline}`);
  assert.ok(p.title.length >= 1 && p.title.length <= 240);
  assert.ok(p.orientation.length >= 1 && p.orientation.length <= 1200);
  assert.ok(p.question.length >= 1 && p.question.length <= 220);
  assert.ok(Array.isArray(p.sourceRefs) && p.sourceRefs.length >= 1);
}

// 5. Verify CVE-1999-0001 and CVE-1999-0002 exact provenance, CWE, and CVSS preservation
const by_id = new Map(aso_lst.map((a) => [a.originalId, a]));
const c1 = by_id.get('CVE-1999-0001');
const c2 = by_id.get('CVE-1999-0002');
assert.ok(c1 && c2, 'CVE-1999-0001 and CVE-1999-0002 must be present');
assert.equal(c1.rowSha256, 'e88a6621d9c4db18ecf42e8675194a02e491660451642dc4cd682b1692284a99');
assert.deepEqual(c1.cwe, ['CWE-20']);
assert.deepEqual(c1.cvss, [{ version: '2.0', score: 5, severity: 'MEDIUM' }]);
assert.equal(c1.classificationOutcome, 'pending_unclassifiable');
assert.equal(c1.mechanicalResult.candidates.length, 0);

assert.equal(c2.rowSha256, 'c1581ef29a64af5ea5e7d6e9aa2edd923c1accf11b10087aa7f594302ceef12f');
assert.deepEqual(c2.cwe, ['CWE-119']);
assert.deepEqual(c2.cvss, [{ version: '2.0', score: 10, severity: 'HIGH' }]);
assert.equal(c2.classificationOutcome, 'pending_unclassifiable');
assert.equal(c2.mechanicalResult.candidates.length, 1);
assert.equal(c2.mechanicalResult.candidates[0].branchId, 'actualizacion-sistema');
assert.equal(c2.mechanicalResult.candidates[0].relation, 'requires_review');

console.log('PASS: NVD audit integration suite (negative guards, schema v1, 6,771 accounting, part concatenation, CVE-1999-0001/0002 verified).');
