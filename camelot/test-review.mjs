import {test} from 'node:test';
import assert from 'node:assert/strict';
import {emptyWorkspace,putCatalog,restoreWorkspace,listRecords,filterRecords,getStats,saveReview,exportReady} from '../src/revision/review-core.js';
const a=code=>({codigo:code,disciplina:'datos',titulo:'Copia ficticia',demo:true,hecho:'No observado'});
const p={codigo:'LINUX-001',disciplina:'sistemas',nombre:'Componente ficticio',factorSucesion:{busFactor:2}};
const alerts={total:2,distribucion:{datos:2,sistemas:0,monitorizacion:0,analisis_riesgos:0},avisos:[a('CRIT-001'),a('CRIT-002')]};
const linux={total:1,piezas:[p]};
const complete={estado:'listo',clasificacion:'simulado',titulo:'Copia de prueba',situacion:'Archivo ficticio',evidencia:'Dos identificadores distintos',pregunta:'¿Es íntegra?',medida:'Comprobar copia',cruce:'sistemas'};
test('Importaciones separadas, agrupación, estado y exportación no publicada',()=>{
 let w=putCatalog(putCatalog(emptyWorkspace(),alerts),linux);
 let rows=listRecords(w);assert.deepEqual(getStats(rows),{total:3,groups:2,exactDuplicates:1,status:{pendiente:3,corregir:0,duplicado:0,listo:0},alerts:2,maintenance:1});
 assert.equal(filterRecords(rows,{duplicates:true}).length,2);
 assert.equal(filterRecords(rows,{q:'CRIT-002'})[0].key,'alertas:CRIT-002');
 assert.throws(()=>saveReview(w,'alertas:CRIT-001',{estado:'listo'}),/obligatorios/);
 assert.throws(()=>saveReview(w,'alertas:CRIT-001',{...complete,clasificacion:'documentado'}),/fuente/);
 assert.throws(()=>saveReview(w,'alertas:CRIT-001',{estado:'duplicado',canonico:'CRIT-001'}),/canónica/);
 w=saveReview(w,'alertas:CRIT-002',{estado:'duplicado',canonico:'CRIT-001'});
 w=saveReview(w,'alertas:CRIT-001',complete);
 w=restoreWorkspace(JSON.parse(JSON.stringify(w)));
 const got=exportReady(w);assert.equal(got.total,1);assert.equal(got.publicado,false);assert.equal(got.casos[0].codigo,'CRIT-001');assert.equal(got.casos[0].publicado,false);
 assert.equal(w.catalogos.alertas.avisos.length,2);
 w=putCatalog(w,{...alerts,avisos:[{...alerts.avisos[0],hecho:'Otro hecho'},alerts.avisos[1]]});
 assert.equal(exportReady(w).total,0);assert.equal(w.revisiones['alertas:CRIT-001'].desactualizada,true);
});
test('Deniega entradas repetidas e inconsistencias de distribución',()=>{
 assert.throws(()=>putCatalog(emptyWorkspace(),{...alerts,avisos:[a('CRIT-001'),a('CRIT-001')]}),/Código repetido/);
 assert.throws(()=>putCatalog(emptyWorkspace(),{...alerts,total:12}),/total declarado/);
});
test('Una ficha documentada necesita cotejo editorial de licencia CC BY 4.0',()=>{
 const w=putCatalog(emptyWorkspace(),alerts);
 const input={...complete,clasificacion:'documentado',fuente:'https://example.org/aviso',fechaFuente:'2026-12-26',licencia:'CC BY 4.0'};
 assert.throws(()=>saveReview(w,'alertas:CRIT-001',input),/confirmación de licencia/);
 assert.throws(()=>saveReview(w,'alertas:CRIT-001',{...input,licencia:'CC BY-NC 4.0',licenciaVerificada:true}),/CC BY 4.0/);
 const next=saveReview(w,'alertas:CRIT-001',{...input,licenciaVerificada:true});
 const ready=exportReady(restoreWorkspace(JSON.parse(JSON.stringify(next))));
 assert.equal(ready.casos[0].publicablePorRevision,true);
 assert.equal(ready.casos[0].publicado,false);
});
