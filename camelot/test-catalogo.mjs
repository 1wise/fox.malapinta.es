import {test} from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {emptyWorkspace,putCatalog,listRecords,getStats,filterRecords} from '../src/revision/review-core.js';
const load=name=>JSON.parse(readFileSync(new URL('../src/catalogo-top144/'+name,import.meta.url),'utf8'));
test('Atlas Avatar aprobado, 288 posiciones sin afirmaciones no verificadas',()=>{
 const a=load('top144-alertas.json'),b=load('top144-mantenimiento.json');
 assert.equal(a.total,144);assert.equal(b.total,144);assert.equal(a.estadoEditorial,'vocabulario_aprobado');assert.equal(b.estadoEditorial,'vocabulario_aprobado');
 const aKeys=['codigo','disciplina','titulo','categoria','prioridadEditorial'].sort(),bKeys=['codigo','disciplina','nombre','categoria'].sort();
 for(const r of a.avisos)assert.deepEqual(Object.keys(r).sort(),aKeys);
 for(const r of b.piezas)assert.deepEqual(Object.keys(r).sort(),bKeys);
 const w=putCatalog(putCatalog(emptyWorkspace(),a),b),rows=listRecords(w);const s=getStats(rows);assert.equal(s.total,288);assert.equal(s.groups,46);assert.equal(s.alerts,144);assert.equal(s.maintenance,144);
 assert.equal(new Set(rows.map(r=>r.original.codigo)).size,288);
 assert.equal(filterRecords(rows,{q:'CRIT-001'}).length,1);
 assert.equal(new Set(rows.filter(r=>r.kind==='alertas').map(r=>r.group)).size,24);
 assert.equal(new Set(rows.filter(r=>r.kind==='mantenimiento').map(r=>r.group)).size,22);
});
