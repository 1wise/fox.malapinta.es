/**
 * Timestamp: 2027-01-01
 * Version: 1.6.0
 * Author & Credits: https://www.alawise.es/1-s
 *
 * Reproducible NVD historical mechanical engine & evidence adapter for FOX (Ei / OpenMinds).
 * Imports compileMechanical(map) directly from the pinned v1.6.0 contract (compiled once per
 * process), applies official data/tag-rules.json aliases with strict word boundaries and
 * vendor/product role separation, emits verifiable Record<string, string[]> tagEvidence,
 * preserves all CWE and CVSS fields without inventing missing providers, and separates
 * unclassifiable records into a dedicated pending stream instead of forcing any discipline.
 */

import { createHash } from 'node:crypto';
import {
  existsSync,
  mkdirSync,
  readFileSync,
  writeFileSync,
} from 'node:fs';
import { join, resolve } from 'node:path';
import {
  compileMechanical,
  type Discipline,
  type MechanicalMap,
  type RecordInput,
  type TagEvidence,
} from '../../../../../work/contract/mechanical/mechanical-intelligence.ts';

// Pinned cryptographic constants for cut 4faa9fe & contract 0.2.29-hardware (v1.6.0)
export const sys_pin_nvd = {
  inp_cmt: '4faa9fe030c6d92729d692ab149356c6245863a9',
  ctr_cmt: 'd82aa695783cdb81fcb157e82bd316b5d5de483f',
  ctr_via: 'Avatar/crawler/out/2026-12-31-noc-0.2.29-hardware',
  drv_sha: '42f3389f1c6b93fddc2969b09368ecb045374107faa97d508cc4811af6f499aa',
  map_sha: 'dcfc224b00f3cdf61ca26dad920467b21f12e44e50e74f1e3d22859ab64ead35',
  tax_sha: 'c2313f1236d7c299020f43d2b322791255058ae3a0264806e4667a4ea20f2995',
  shd_via: 'feeds/fox-archivo/current/records/nvd/2002/000001.jsonl',
  shd_sha: '6be5ddc044b1d6dee4276b70dc8c0d69afc1998b80c0d0d1ab74709c5049de56',
} as const;

export type CvssEnt = {
  version: string;
  score: number;
  severity: string;
  source?: string;
  type?: string;
};

export type ProdEnt = {
  vendor?: string;
  product?: string;
};

export type RegNvd = {
  id: string;
  rowSha256: string;
  source: string;
  partition: string;
  year?: string;
  date?: string | null;
  publisher: string;
  title: string;
  url: string;
  scope: string;
  licenseNotice: string;
  rightsEvidence: string;
  accessEvidence: string;
  fields: {
    cvss?: CvssEnt[];
    cwe?: string[];
    products?: ProdEnt[];
    published?: string;
    lastModified?: string;
    status?: string;
  };
};

type ReglaEtq = {
  id: string;
  aliases: string[];
  implies: string[];
};

type ReglaComp = {
  id: string;
  implies: string[];
  pat_lst: Array<{ ali: string; re: RegExp }>;
};

// Map mechanical Discipline enum to openminds.editorial-proposal.v1 discipline enum
const map_dsc_ed: Record<Discipline, 'data' | 'systems' | 'monitor' | 'penetration'> = {
  datos: 'data',
  sistemas: 'systems',
  monitorizacion: 'monitor',
  analisis_riesgos: 'penetration',
};

// Vendor-only facet tags: matched on vendor role, never promoted to CPU/hardware primary evidence
const etq_vnd_fac = new Set([
  'amd', 'intel', 'nvidia', 'oracle', 'redhat', 'debian', 'mongodb', 'mysql', 'mariadb', 'postgresql',
]);

export function cal_sha(dat_bin: string | Buffer): string {
  return createHash('sha256').update(dat_bin).digest('hex');
}

// Provisional 64-hex recordId derivation documented per contract: SHA256(id|rowSha256)
export function der_rec_id(id_ori: string, row_sha: string): string {
  return cal_sha(`${id_ori}|${row_sha}`);
}

// Normalize CPE vendor/product tokens (underscores/hyphens -> spaces, lowercase)
function nrm_txt(cad: string): string {
  return cad
    .toLowerCase()
    .replace(/[_/.-]+/g, ' ')
    .replace(/\s+/g, ' ')
    .trim();
}

function esc_re(cad: string): string {
  return cad.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
}

// Compile official data/tag-rules.json aliases once with strict word boundaries
export function cmp_reg_etq(rut_reg: string): ReglaComp[] {
  const raw = JSON.parse(readFileSync(rut_reg, 'utf8')) as { rules: ReglaEtq[] };
  return raw.rules.map((r) => ({
    id: r.id,
    implies: r.implies ?? [],
    pat_lst: (r.aliases ?? []).map((ali) => {
      const ali_nrm = nrm_txt(ali);
      return {
        ali,
        re: new RegExp(`(?<![a-z0-9])${esc_re(ali_nrm)}(?![a-z0-9])`, 'i'),
      };
    }),
  }));
}

function agr_evd(evd: TagEvidence, etq: string, raz: string): void {
  if (!evd[etq]) evd[etq] = [];
  if (!evd[etq].includes(raz)) evd[etq].push(raz);
}

// Map CVSS severity string to canonical facet tag without inventing missing values
function sev_a_fac(sev_raw: string | undefined): string | null {
  const s = (sev_raw ?? '').trim().toLowerCase();
  if (s === 'critical' || s === 'critica') return 'severidad-critica';
  if (s === 'high' || s === 'alta') return 'severidad-alta';
  if (s === 'medium' || s === 'media') return 'severidad-media';
  if (s === 'low' || s === 'baja') return 'severidad-baja';
  if (s === 'none' || s === 'ninguna') return 'severidad-ninguna';
  return null;
}

/**
 * Pure evidence adapter for NVD historical records.
 * Uses ONLY explicit record metadata and official tag-rules.json delimited aliases.
 * Distinguishes vendor vs product roles:
 *   - Isolated vendor (e.g. intel/amd) never implies cpu or hardware primary evidence.
 *   - Bare "kernel" never implies "linux".
 *   - Implied tags carry non-qualifying `related:<srcTag>` reason so they never fake direct evidence.
 */
export function adp_evd_nvd(
  reg: RegNvd,
  reg_cmp: ReglaComp[],
  etq_act: Set<string>,
  etq_fac: Set<string>
): { tags: string[]; tagEvidence: TagEvidence; entityRoles: { vendors: string[]; products: string[] } } {
  const etq_set = new Set<string>();
  const evd: TagEvidence = {};

  // 1. Documentary & provenance facets (all facetOnly in v1.6.0, never force branches)
  const agr_fac = (etq: string, raz: string) => {
    if (etq_act.has(etq)) {
      etq_set.add(etq);
      agr_evd(evd, etq, raz);
    }
  };
  agr_fac('cve', `structured:nvd.id:${reg.id}`);
  agr_fac('nvd', `structured:nvd.source:${reg.source}`);
  agr_fac('archivo-historico', `structured:nvd.partition:${reg.partition}`);
  agr_fac('referencia', `structured:nvd.scope:${reg.scope}`);
  agr_fac('procedencia', 'documentary-metadata');
  agr_fac('derechos', 'documentary-metadata');
  agr_fac('observado', 'documentary-metadata');

  const fld = reg.fields ?? {};
  const cwe_lst = Array.isArray(fld.cwe) ? fld.cwe : [];
  if (cwe_lst.length > 0) {
    for (const cwe_val of cwe_lst) {
      agr_fac('cwe', `structured:nvd.cwe:${cwe_val}`);
    }
  }
  const cvss_lst = Array.isArray(fld.cvss) ? fld.cvss : [];
  if (cvss_lst.length > 0) {
    for (const cv of cvss_lst) {
      agr_fac('cvss', `structured:nvd.cvss:${cv.version}:${cv.score}:${cv.severity}`);
      const fac_sev = sev_a_fac(cv.severity);
      if (fac_sev) agr_fac(fac_sev, `structured:nvd.cvss.severity:${cv.severity}`);
    }
  }

  // 2. Explicit vendor and product entity roles from fields.products
  const prd_lst = Array.isArray(fld.products) ? fld.products : [];
  const vnd_uni = [...new Set(prd_lst.map((p) => (p.vendor ?? '').trim()).filter(Boolean))].sort();
  const prd_uni = [
    ...new Set(
      prd_lst
        .map((p) => {
          const v = (p.vendor ?? '').trim();
          const pr = (p.product ?? '').trim();
          return pr ? (v ? `${v}/${pr}` : pr) : '';
        })
        .filter(Boolean)
    ),
  ].sort();

  const dir_imp: Array<{ src: string; implies: string[] }> = [];

  for (const r of reg_cmp) {
    if (!etq_act.has(r.id)) continue;

    // Check product role (full product name, normalized with strict word boundaries)
    for (const p of prd_lst) {
      const pr_raw = (p.product ?? '').trim();
      const vn_raw = (p.vendor ?? '').trim();
      if (!pr_raw) continue;
      const pr_nrm = nrm_txt(pr_raw);

      for (const { re } of r.pat_lst) {
        if (re.test(pr_nrm)) {
          // Guard: do not emit 'linux' from a non-linux product (re already enforces word boundary)
          // Guard: do not emit 'cpu' solely from vendor name (we are checking product field only)
          etq_set.add(r.id);
          const ctx_val = vn_raw ? `${vn_raw}/${pr_raw}` : pr_raw;
          agr_evd(evd, r.id, `structured:nvd.product:${ctx_val}`);
          if (r.implies.length) dir_imp.push({ src: r.id, implies: r.implies });
          break;
        }
      }
    }

    // Check vendor role: ONLY for vendor-designated tags or explicit facet tags (never hardware/cpu)
    if (etq_vnd_fac.has(r.id) || etq_fac.has(r.id)) {
      for (const vn_raw of vnd_uni) {
        const vn_nrm = nrm_txt(vn_raw);
        for (const { re } of r.pat_lst) {
          if (re.test(vn_nrm)) {
            etq_set.add(r.id);
            agr_evd(evd, r.id, `structured:nvd.vendor:${vn_raw}`);
            if (r.implies.length) dir_imp.push({ src: r.id, implies: r.implies });
            break;
          }
        }
      }
    }
  }

  // 3. Apply rule.implies strictly as non-qualifying `related:<src>` (never faking direct evidence)
  for (const { src, implies } of dir_imp) {
    for (const imp_id of implies) {
      if (!etq_act.has(imp_id)) continue;
      // Extra guard: vendor facets (intel/amd/nvidia) NEVER imply cpu; hardware/silicio only as related
      if (etq_vnd_fac.has(src) && imp_id === 'cpu') continue;
      etq_set.add(imp_id);
      agr_evd(evd, imp_id, `related:${src}`);
    }
  }

  // Canonical ordering for deterministic hashing
  const tags = [...etq_set].sort((a, b) => (a < b ? -1 : a > b ? 1 : 0));
  const tagEvidence: TagEvidence = {};
  for (const k of Object.keys(evd).sort((a, b) => (a < b ? -1 : a > b ? 1 : 0))) {
    tagEvidence[k] = [...new Set(evd[k])].sort((a, b) => (a < b ? -1 : a > b ? 1 : 0));
  }

  return { tags, tagEvidence, entityRoles: { vendors: vnd_uni, products: prd_uni } };
}

function cal_clv_cac(inp: RecordInput, drv_sha: string): string {
  const etq_ord = [...new Set(inp.tags)].sort((a, b) => (a < b ? -1 : a > b ? 1 : 0));
  const evd_ord: Record<string, string[]> = {};
  if (inp.tagEvidence) {
    for (const k of Object.keys(inp.tagEvidence).sort((a, b) => (a < b ? -1 : a > b ? 1 : 0))) {
      evd_ord[k] = [...new Set(inp.tagEvidence[k])].sort((a, b) => (a < b ? -1 : a > b ? 1 : 0));
    }
  }
  return cal_sha([inp.recordId, inp.rowSha256, JSON.stringify(etq_ord), JSON.stringify(evd_ord), drv_sha].join('|'));
}

// Preserve all CVSS fields present in the cut without inventing missing provider/type
function cln_cvss(lst: CvssEnt[] | undefined): CvssEnt[] {
  if (!Array.isArray(lst)) return [];
  return lst.map((cv) => {
    const out: CvssEnt = {
      version: String(cv.version),
      score: Number(cv.score),
      severity: String(cv.severity),
    };
    if (cv.source !== undefined && cv.source !== null && cv.source !== '') out.source = String(cv.source);
    if (cv.type !== undefined && cv.type !== null && cv.type !== '') out.type = String(cv.type);
    return out;
  });
}

// Write a stream of JSONL lines split into fixed-size parts for GitHub size limits
function esc_prt(
  dir_prt: string,
  prf_arc: string,
  lin_lst: string[],
  tam_prt: number
): {
  totalLines: number;
  globalSha256: string;
  parts: Array<{ file: string; lines: number; bytes: number; sha256: string; order: number }>;
} {
  mkdirSync(dir_prt, { recursive: true });
  const txt_glb = lin_lst.length ? lin_lst.join('\n') + '\n' : '';
  const sha_glb = cal_sha(txt_glb);
  const parts: Array<{ file: string; lines: number; bytes: number; sha256: string; order: number }> = [];

  if (lin_lst.length === 0) {
    const nom = `${prf_arc}.part-001.jsonl`;
    writeFileSync(join(dir_prt, nom), '', 'utf8');
    parts.push({ file: nom, lines: 0, bytes: 0, sha256: cal_sha(''), order: 1 });
    return { totalLines: 0, globalSha256: sha_glb, parts };
  }

  let ord = 1;
  for (let i = 0; i < lin_lst.length; i += tam_prt) {
    const seg = lin_lst.slice(i, i + tam_prt);
    const txt = seg.join('\n') + '\n';
    const nom = `${prf_arc}.part-${String(ord).padStart(3, '0')}.jsonl`;
    writeFileSync(join(dir_prt, nom), txt, 'utf8');
    parts.push({
      file: nom,
      lines: seg.length,
      bytes: Buffer.byteLength(txt, 'utf8'),
      sha256: cal_sha(txt),
      order: ord,
    });
    ord++;
  }
  return { totalLines: lin_lst.length, globalSha256: sha_glb, parts };
}

// Run one pure pass over the shard rows and return the three canonical JSONL line arrays + stats
export function eje_pas_nvd(
  lin_ent: string[],
  int_mec: ReturnType<typeof compileMechanical>,
  reg_cmp: ReglaComp[],
  map_obj: MechanicalMap,
  drv_sha: string,
  inp_cmt: string,
  shd_nom: string
) {
  const etq_act = new Set(Object.keys(map_obj.labels));
  const etq_fac = new Set(map_obj.facetOnly);

  const lin_prp: string[] = [];
  const lin_aso: string[] = [];
  const lin_pnd: string[] = [];

  const cnt_dsc: Record<string, number> = {
    data: 0,
    systems: 0,
    monitor: 0,
    penetration: 0,
    pending_unclassifiable: 0,
  };
  const cnt_ram: Record<string, { direct: number; requiresReview: number; total: number; layer: string; discipline: string }> = {};
  for (const [bId, b] of Object.entries(map_obj.branches)) {
    cnt_ram[bId] = { direct: 0, requiresReview: 0, total: 0, layer: b.layer, discipline: b.discipline };
  }

  const ids_vis = new Set<string>();
  const rec_vis = new Set<string>();
  let ult_id = '';
  let ult_rec = '';

  for (const lin of lin_ent) {
    const reg = JSON.parse(lin) as RegNvd;
    if (ids_vis.has(reg.id)) throw new Error(`Duplicate source id detected: ${reg.id}`);
    ids_vis.add(reg.id);

    const rec_id = der_rec_id(reg.id, reg.rowSha256);
    if (rec_vis.has(rec_id)) throw new Error(`Derived recordId collision detected for ${reg.id}`);
    rec_vis.add(rec_id);

    ult_id = reg.id;
    ult_rec = rec_id;

    const { tags, tagEvidence, entityRoles } = adp_evd_nvd(reg, reg_cmp, etq_act, etq_fac);
    const inp_mec: RecordInput = {
      inputCommit: inp_cmt,
      recordId: rec_id,
      rowSha256: reg.rowSha256,
      tags,
      tagEvidence,
    };
    const sal_mec = int_mec(inp_mec);
    const clv_cac = cal_clv_cac(inp_mec, drv_sha);

    const cwe_lst = Array.isArray(reg.fields?.cwe) ? reg.fields.cwe : [];
    const cvss_lst = cln_cvss(reg.fields?.cvss);

    for (const c of sal_mec.candidates) {
      cnt_ram[c.branchId].total++;
      if (c.relation === 'direct_semantic_candidate') cnt_ram[c.branchId].direct++;
      else cnt_ram[c.branchId].requiresReview++;
    }

    // Determine discipline ONLY from a direct_semantic_candidate (never force default)
    const dir_cnd = sal_mec.candidates.filter((c) => c.relation === 'direct_semantic_candidate');
    const es_cls = dir_cnd.length > 0;
    const dsc_ed = es_cls ? map_dsc_ed[dir_cnd[0].discipline] : null;

    if (es_cls && dsc_ed) {
      cnt_dsc[dsc_ed]++;
      const cvss_txt = cvss_lst.length
        ? cvss_lst.map((c) => `CVSS ${c.version} ${c.score} (${c.severity}${c.source ? `, ${c.source}` : ''})`).join('; ')
        : 'none';
      const cwe_txt = cwe_lst.length ? cwe_lst.join(', ') : 'none';
      const ram_top = dir_cnd[0].branchId;
      const ori = (
        `Documentary NVD historical reference for ${reg.id} (cut ${inp_cmt.slice(0, 7)}, shard ${shd_nom}). ` +
        `Explicit metadata: status ${reg.fields?.status ?? 'unknown'}, published ${reg.fields?.published ?? reg.date ?? 'unknown'}, ` +
        `CWE: ${cwe_txt}; ${cvss_txt}. ` +
        `Mechanical direct branch: ${ram_top} (${dir_cnd[0].discipline}). ` +
        `No body text copied; no local impact asserted. License: ${reg.licenseNotice}`
      ).slice(0, 1200);

      // Strictly adheres to openminds.editorial-proposal.v1 (additionalProperties: false)
      const prp_obj = {
        schema: 'openminds.editorial-proposal.v1',
        project: 'fox.malapinta.es',
        dataset: 'archivo',
        inputCommit: inp_cmt,
        recordId: rec_id,
        rowSha256: reg.rowSha256,
        language: 'en',
        discipline: dsc_ed,
        title: reg.title.slice(0, 240),
        orientation: ori,
        question: `What explicit NVD metadata links ${reg.id} to ${ram_top} without inferring local impact?`.slice(0, 220),
        sourceRefs: [reg.url],
        status: 'pending_human_review',
      };
      lin_prp.push(JSON.stringify(prp_obj));
    } else {
      cnt_dsc.pending_unclassifiable++;
      const mot = sal_mec.candidates.length === 0
        ? 'no_semantic_candidate_from_explicit_metadata'
        : 'only_requires_review_no_direct_semantic_candidate';
      const pnd_obj = {
        schema: 'fox.ei.nvd-pending.v1',
        status: 'pending_human_review',
        countsAsGameplayEvidence: false,
        inputCommit: inp_cmt,
        source: reg.source,
        shard: shd_nom,
        originalId: reg.id,
        recordId: rec_id,
        recordIdDerivation: 'sha256(originalId|rowSha256)',
        rowSha256: reg.rowSha256,
        reason: mot,
        entityRoles,
        cwe: cwe_lst,
        cvss: cvss_lst,
        url: reg.url,
        licenseNotice: reg.licenseNotice,
        rightsEvidence: reg.rightsEvidence,
        candidateBranchIds: sal_mec.candidates.map((c) => c.branchId),
      };
      lin_pnd.push(JSON.stringify(pnd_obj));
    }

    // Complete auditable association + evidence record (100% of shard)
    const aso_obj = {
      schema: 'fox.ei.nvd-association.v1',
      status: 'pending_human_review',
      countsAsGameplayEvidence: false,
      inputCommit: inp_cmt,
      source: reg.source,
      shard: shd_nom,
      originalId: reg.id,
      recordId: rec_id,
      recordIdDerivation: 'sha256(originalId|rowSha256)',
      rowSha256: reg.rowSha256,
      cacheKeySha256: clv_cac,
      derivationManifestSha256: drv_sha,
      classificationOutcome: es_cls ? 'proposal_emitted' : 'pending_unclassifiable',
      editorialDiscipline: dsc_ed,
      entityRoles,
      cwe: cwe_lst,
      cvss: cvss_lst,
      bibliographicRef: {
        title: reg.title,
        url: reg.url,
        publisher: reg.publisher,
        published: reg.fields?.published ?? reg.date ?? null,
        lastModified: reg.fields?.lastModified ?? null,
        nvdStatus: reg.fields?.status ?? null,
        licenseNotice: reg.licenseNotice,
        rightsEvidence: reg.rightsEvidence,
        accessEvidence: reg.accessEvidence,
      },
      tags,
      tagEvidence,
      mechanicalResult: sal_mec,
    };
    lin_aso.push(JSON.stringify(aso_obj));
  }

  return {
    lin_prp,
    lin_aso,
    lin_pnd,
    cnt_dsc,
    cnt_ram,
    ult_id,
    ult_rec,
    totalRecords: lin_ent.length,
  };
}

export function eje_aud_nvd(dir_wrk: string, dir_sal: string): void {
  const dir_ctr = join(dir_wrk, 'contract');
  const rut_shd = join(dir_wrk, sys_pin_nvd.shd_via);

  // 1. Verify contract derivation manifest + 4 pinned files + input shard SHA-256
  const drv_buf = readFileSync(join(dir_ctr, 'mechanical/derivation.json'));
  const drv_sha = cal_sha(drv_buf);
  if (drv_sha !== sys_pin_nvd.drv_sha) throw new Error(`Derivation SHA mismatch: ${drv_sha}`);
  const drv_obj = JSON.parse(drv_buf.toString('utf8')) as {
    fileSha256: Record<string, string>;
    taxonomyConfigurationSha256: string;
    mapSha256: string;
  };
  for (const [rut_rel, esp_sha] of Object.entries(drv_obj.fileSha256)) {
    const real_sha = cal_sha(readFileSync(join(dir_ctr, rut_rel)));
    if (real_sha !== esp_sha) throw new Error(`Contract file mismatch: ${rut_rel}`);
  }

  const shd_buf = readFileSync(rut_shd);
  const shd_sha = cal_sha(shd_buf);
  if (shd_sha !== sys_pin_nvd.shd_sha) throw new Error(`Input shard SHA mismatch: ${shd_sha}`);

  // 2. Compile mechanical map and official tag-rules ONCE per process
  const map_obj = JSON.parse(readFileSync(join(dir_ctr, 'data/fox-mechanical-map-v1.6.json'), 'utf8')) as MechanicalMap;
  if (map_obj.mapSha256 !== sys_pin_nvd.map_sha) throw new Error('Map SHA pin mismatch');
  if (map_obj.taxonomyConfigurationSha256 !== sys_pin_nvd.tax_sha) throw new Error('Taxonomy SHA pin mismatch');
  const int_mec = compileMechanical(map_obj);
  const reg_cmp = cmp_reg_etq(join(dir_ctr, 'data/tag-rules.json'));

  const lin_ent = shd_buf.toString('utf8').split(/\r?\n/).filter(Boolean);
  if (lin_ent.length !== 6771) throw new Error(`Expected 6771 rows, got ${lin_ent.length}`);

  // 3. Run the ENTIRE shard TWICE to prove byte-for-byte determinism
  const pas_1 = eje_pas_nvd(lin_ent, int_mec, reg_cmp, map_obj, drv_sha, sys_pin_nvd.inp_cmt, '2002/000001');
  const pas_2 = eje_pas_nvd(lin_ent, int_mec, reg_cmp, map_obj, drv_sha, sys_pin_nvd.inp_cmt, '2002/000001');

  const sha_prp_1 = cal_sha(pas_1.lin_prp.join('\n') + '\n');
  const sha_prp_2 = cal_sha(pas_2.lin_prp.join('\n') + '\n');
  const sha_aso_1 = cal_sha(pas_1.lin_aso.join('\n') + '\n');
  const sha_aso_2 = cal_sha(pas_2.lin_aso.join('\n') + '\n');
  const sha_pnd_1 = cal_sha(pas_1.lin_pnd.join('\n') + '\n');
  const sha_pnd_2 = cal_sha(pas_2.lin_pnd.join('\n') + '\n');

  if (sha_prp_1 !== sha_prp_2 || sha_aso_1 !== sha_aso_2 || sha_pnd_1 !== sha_pnd_2) {
    throw new Error('Determinism failure between Run 1 and Run 2');
  }
  if (pas_1.lin_prp.length + pas_1.lin_pnd.length !== pas_1.totalRecords) {
    throw new Error('Accounting mismatch: proposals + pending != totalRecords');
  }

  // 4. Write fractionated JSONL parts (<= 1,000 lines/part for safe GitHub publishing)
  const dir_prt = join(dir_sal, 'parts');
  const res_prp = esc_prt(join(dir_prt, 'proposals'), 'proposals-nvd-2002-000001', pas_1.lin_prp, 1000);
  const res_aso = esc_prt(join(dir_prt, 'associations'), 'associations-nvd-2002-000001', pas_1.lin_aso, 500);
  const res_pnd = esc_prt(join(dir_prt, 'pending'), 'pending-nvd-2002-000001', pas_1.lin_pnd, 1000);

  const prt_idx = {
    schema: 'fox.ei.parts-index.v1',
    inputCommit: sys_pin_nvd.inp_cmt,
    source: 'nvd',
    shard: '2002/000001',
    concatenationRule: 'Concatenate parts in ascending numeric order (part-001, part-002, ...) to reproduce globalSha256.',
    streams: {
      proposals: { directory: 'parts/proposals', ...res_prp },
      associations: { directory: 'parts/associations', ...res_aso },
      pending: { directory: 'parts/pending', ...res_pnd },
    },
  };
  writeFileSync(join(dir_sal, 'PARTS.json'), JSON.stringify(prt_idx, null, 2) + '\n', 'utf8');

  // 5. Write branch & discipline statistics
  const est_sal = {
    schema: 'fox.ei.nvd-stats.v1',
    inputCommit: sys_pin_nvd.inp_cmt,
    source: 'nvd',
    shard: '2002/000001',
    totalRecords: pas_1.totalRecords,
    proposalsEmitted: pas_1.lin_prp.length,
    pendingUnclassifiable: pas_1.lin_pnd.length,
    byEditorialDiscipline: pas_1.cnt_dsc,
    byBranch: Object.entries(pas_1.cnt_ram)
      .map(([branchId, v]) => ({ branchId, ...v }))
      .sort((a, b) => b.direct - a.direct || b.total - a.total || (a.branchId < b.branchId ? -1 : 1)),
  };
  writeFileSync(join(dir_sal, 'estadisticas-ramas-disciplinas.json'), JSON.stringify(est_sal, null, 2) + '\n', 'utf8');

  // 6. Write resumable checkpoint
  const chk_sal = {
    schema: 'fox.ei.checkpoint.v1',
    inputCommit: sys_pin_nvd.inp_cmt,
    source: 'nvd',
    shard: '2002/000001',
    inputFile: sys_pin_nvd.shd_via,
    inputSha256: shd_sha,
    derivationManifestSha256: drv_sha,
    recordsProcessed: pas_1.totalRecords,
    proposalsEmitted: pas_1.lin_prp.length,
    pendingUnclassifiable: pas_1.lin_pnd.length,
    lastOriginalId: pas_1.ult_id,
    lastRecordId: pas_1.ult_rec,
    status: 'verified_local_pending_publish',
  };
  writeFileSync(join(dir_sal, 'checkpoint.json'), JSON.stringify(chk_sal, null, 2) + '\n', 'utf8');

  // 7. Write master manifest.json
  const man_sal = {
    schema: 'fox.ei.nvd-audit-batch.v1',
    status: 'pending_human_review',
    countsAsGameplayEvidence: false,
    publicationState: {
      localGenerationVerified: true,
      publishedToGitHubFromSandbox: false,
      targetBranch: `propuestas/ei/${sys_pin_nvd.inp_cmt}`,
      targetDirectory: 'Ei/out/2027-01-01-auditoria-nvd/',
    },
    generatedAt: '2027-01-01T20:50:00Z',
    pins: {
      inputCommit: sys_pin_nvd.inp_cmt,
      inputShardPath: sys_pin_nvd.shd_via,
      inputShardSha256: shd_sha,
      contractCommit: sys_pin_nvd.ctr_cmt,
      contractPath: sys_pin_nvd.ctr_via,
      derivationManifestSha256: drv_sha,
      derivationFilesSha256: drv_obj.fileSha256,
      mapSha256: sys_pin_nvd.map_sha,
      taxonomyVersion: '1.6.0',
      taxonomyConfigurationSha256: sys_pin_nvd.tax_sha,
    },
    identityPolicy: {
      originalIdPreserved: true,
      rowSha256Preserved: true,
      provisionalRecordIdFormula: 'sha256(originalId|rowSha256)',
      collisionsDetected: 0,
    },
    determinismCheck: {
      runsExecuted: 2,
      identicalByteForByte: true,
      proposalsGlobalSha256: sha_prp_1,
      associationsGlobalSha256: sha_aso_1,
      pendingGlobalSha256: sha_pnd_1,
    },
    counts: {
      totalRecords: pas_1.totalRecords,
      proposalsEmitted: pas_1.lin_prp.length,
      pendingUnclassifiable: pas_1.lin_pnd.length,
      associationsEmitted: pas_1.lin_aso.length,
      byEditorialDiscipline: pas_1.cnt_dsc,
    },
    partsIndexFile: 'PARTS.json',
  };
  writeFileSync(join(dir_sal, 'manifest.json'), JSON.stringify(man_sal, null, 2) + '\n', 'utf8');

  console.log(
    `OK: 2x deterministic run on nvd/2002/000001 (${pas_1.totalRecords} records): ` +
    `proposals=${pas_1.lin_prp.length}, pending=${pas_1.lin_pnd.length}, ` +
    `disciplines=${JSON.stringify(pas_1.cnt_dsc)}`
  );
}

const rut_scr = process.argv[1] ? resolve(process.argv[1]) : '';
if (rut_scr.endsWith('nvd_mechanical_engine.ts')) {
  const dir_wrk = resolve(process.argv[2] ?? '../../../../../work');
  const dir_sal = resolve(process.argv[3] ?? '..');
  if (!existsSync(dir_wrk)) throw new Error(`Work directory not found: ${dir_wrk}`);
  eje_aud_nvd(dir_wrk, dir_sal);
}
