// Timestamp: 2026-12-31 | Version: 1.0.0
// Author & Credits: https://www.alawise.es/1-s
// Aggregate navigation in isolation. Only the pinned interpreter may qualify a field.
import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {readFileSync} from 'node:fs';
import {pathToFileURL} from 'node:url';
import {createInterface} from 'node:readline';

const [dir, corte] = process.argv.slice(2);
const {compileMechanical} = await import(pathToFileURL(dir + '/mechanical/mechanical-intelligence.ts'));
const mapa = JSON.parse(readFileSync(dir + '/data/fox-mechanical-map-v1.6.json', 'utf8'));
const evaluar = compileMechanical(mapa);
const resumen = {}, matriz = {}, piloto = {};
const lote = [];
const huella = createHash('sha256');
for (const id of Object.keys(mapa.branches)) matriz[id] = {};
for await (const linea of createInterface({input: process.stdin})) {
  const {sourceId: fuente, titleMatches: terminos, ...fila} = JSON.parse(linea);
  assert.equal(fila.inputCommit, corte);
  if (fuente === 'amd-security') lote.push(fila);
  const res = evaluar(fila);
  assert.equal(res.countsAsGameplayEvidence, false);
  assert.equal(res.status, 'pending_human_review');
  huella.update(JSON.stringify(res) + '\n');
  const total = resumen[fuente] ??= {
    navigation: 0, multipleRoutes: 0, direct: 0, titleCheck: 0, unknownTags: 0
  };
  // A second, diagnostic pass uses title matches on existing tags only.
  // Never serialize these extra reasons as evidence from a contributor.
  const prueba = Object.keys(terminos).length ?
    evaluar({...fila, tagEvidence: terminos}).candidates : [];
  const tit = new Set(prueba.filter(x => x.relation === 'direct_semantic_candidate')
    .map(x => x.branchId));
  const rutas = [], directas = [];
  for (const c of res.candidates) {
    const f = matriz[c.branchId][fuente] ??= {navigation: 0, direct: 0, titleCheck: 0};
    f.navigation++;
    rutas.push(c.branchId);
    if (tit.has(c.branchId)) f.titleCheck++;
    if (c.relation === 'direct_semantic_candidate') {
      f.direct++;
      directas.push(c.branchId);
    }
  }
  total.navigation += Number(rutas.length > 0);
  total.multipleRoutes += Number(rutas.length > 1);
  total.direct += Number(directas.length > 0);
  total.titleCheck += Number(tit.size > 0);
  total.unknownTags += Number(res.unknownTags.length > 0);
  if (fuente === 'amd-security') {
    piloto[fila.recordId] = {navigationOnly: rutas, direct: directas, titleCheck: [...tit]};
    if (lote.length === 2) {
      // This replays the audit only, never the author's generation process.
      const repetir = compileMechanical(mapa);
      assert.deepEqual(lote.map(evaluar), lote.map(repetir));
    }
  }
}
assert.equal(lote.length, 2);
console.log(JSON.stringify({sources: resumen, matrix: matriz, pilot: piloto,
  resultSha256: huella.digest('hex')}));
