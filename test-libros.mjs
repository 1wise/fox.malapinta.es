// Timestamp: 2026-12-25 | Version: G1.7 | Author & Credits: https://www.alawise.es/1-s
import {DatabaseSync} from 'node:sqlite';
import {readFileSync} from 'node:fs';
import {runInNewContext} from 'node:vm';
import {fileURLToPath} from 'node:url';
import assert from 'node:assert/strict';
import {gestionar} from './worker/guild.mjs';
process.chdir(fileURLToPath(new URL('.',import.meta.url)));
const db=new DatabaseSync(':memory:');
db.exec(readFileSync('drizzle/0001_guild.sql','utf8'));
// Exercise the actual bound SQL with the same atomicity as a D1 batch.
const DB={
  prepare(s,params=[]){
    const q=db.prepare(s);
    return {
      bind(...a){return DB.prepare(s,a)},
      first(){return q.get(...params)||null},
      all(){return {results:q.all(...params)}},
      run(){return q.columns().length?this.all():{meta:q.run(...params)}}
    };
  },
  batch(ops){
    db.exec('BEGIN');
    try{const r=ops.map(o=>o.run());db.exec('COMMIT');return r}
    catch(e){db.exec('ROLLBACK');throw e}
  }
};
const env={DB,GUILD_OWNER_EMAIL:'owner@example.invalid'};
const origen='https://guild.example.invalid';
import {createRequire} from 'node:module';
const libros=createRequire(import.meta.url)('./src/libros.js');
db.exec(readFileSync('drizzle/0002_libros.sql','utf8'));
db.exec('PRAGMA foreign_keys=ON');
const modos=['owner','admin','apprentice','reviewer','apprentice'];
for(const [i,rol] of modos.entries())db.prepare(`INSERT INTO guild_members(sid,ref,alias,clave,estado,rol,alta,cambio)
  VALUES(?,?,?,?,?,?,?,?)`).run('sid'+i,'ref'+i,'lector'+i,'lector'+i,i===4?'pending':'active',rol,'2026','2026');
let pruebas=0;
async function pedir(i,pet,code=200,qs='',origin=origen){
  const headers={'x-guild':'1','content-type':'application/json',origin};
  if(i!==null){
    headers['oai-authenticated-user-id']='sid'+i;
    headers['oai-authenticated-user-email']=(i===0?'owner':'lector'+i)+'@example.invalid';
  }
  const req=new Request(origen+'/api/guild?view=books'+qs,{headers,method:pet?'POST':'GET',body:pet?JSON.stringify(pet):undefined});
  const res=await gestionar(req,env),datos=await res.json();
  assert.equal(res.status,code,JSON.stringify([i,pet?.accion,datos.error,qs]));
  assert.match(res.headers.get('cache-control'),/no-store/);
  assert.doesNotMatch(JSON.stringify(datos),/sid[0-9]|lector[0-9]|ref[0-9]|@example.invalid|bookKey|teamName/);
  pruebas++;return datos;
}
const base={fase:'1',titulo:'Las huellas',idioma:'es',texto:'Un folio en la nieve.'};
const nuevo={accion:'deposit',...base};
const mano={schemaVersion:'t42-fox-handoff-v2',clave:'test-only',bookKey:'test-only',bookTitle:base.titulo,
  bookChapters:[{title:'Folio',text:base.texto,content:base.texto}],bookFullText:base.texto,
  extraData:{literatura:'private fixture'},teamName:'test team'};
const f=await libros.importar(new File([JSON.stringify(mano)],'fixture.json'));
assert.deepEqual({...f,idioma:'es'},base);
assert.deepEqual(libros.deJson(libros.exportar(base)),base);
assert.deepEqual(libros.deJson({...mano,bookFullText:''}).texto,'Folio\n'+base.texto);
assert.throws(()=>libros.deJson({bookKey:'fixture',onlyState:true}));
assert.throws(()=>libros.validar({...base,texto:'ñ'.repeat(100001)}),/tooBig/);
for(const ext of ['txt','md']){
  const v=await libros.importar(new File(['Capítulo\nUn relato'], 'ejemplo.'+ext));
  assert.equal(v.texto,'Capítulo\nUn relato');
}
const loc=libros.anexar([],base);
assert.equal(libros.anexar(loc,{...base,texto:'Otro relato'})[0].edicion,2);
assert.throws(()=>libros.anexar(loc,base),/duplicate/);
await pedir(null,null,401);
await pedir(4,nuevo,403);
await pedir(2,nuevo,403,'','https://otro.invalid');
await pedir(3,{...nuevo,estado:'shared'},400);
await pedir(2,{...nuevo,extraData:{}},400);
await pedir(2,{...nuevo,fase:'0'},400);
await pedir(2,{...nuevo,idioma:'zz'},400);
await pedir(2,{...nuevo,texto:' '},400);
await pedir(2,{...nuevo,texto:'ñ'.repeat(100001)},413);
await pedir(2,{...nuevo,texto:'a'.repeat(450000)},400);
const {id}=await pedir(2,nuevo,201);
await pedir(2,nuevo,409);
const dos=await pedir(2,{...nuevo,texto:'Otro final'},201);
const otra=await pedir(2,{...nuevo,fase:'2'},201);
const propios=await pedir(2,null,200,'&fase=1&q=huellas');
assert.equal(propios.total,2);
assert.equal(propios.filas.find(b=>b.id===dos.id).edicion,2);
assert.ok(propios.filas.every(b=>!Object.hasOwn(b,'texto')&&b.estado==='private'));
const ver=(i,scope,code=200,k=id)=>pedir(i,null,code,'&scope='+scope+'&id='+k);
assert.equal((await ver(2,'mine')).libro.texto,base.texto);
assert.equal((await ver(2,'mine',200,otra.id)).libro.edicion,1);
for(const i of [0,1,3]){
  await ver(i,'mine',404);
  await ver(i,'shared',404);
}
await ver(0,'review',404);
await ver(3,'review',403);
const mov=(i,accion,rev,code=200,k=id)=>pedir(i,{accion,id:k,rev},code);
await mov(1,'approve',1,409);
await mov(3,'delete',1,409);
await mov(2,'propose',1);
await mov(3,'approve',2,403);
await ver(1,'review');
await ver(3,'shared',404);
await mov(0,'approve',1,409);
await mov(0,'approve',2);
await ver(3,'shared');
await ver(1,'review',404);
db.exec("UPDATE guild_members SET estado='suspended',rev=rev+1 WHERE ref='ref2'");
await ver(3,'shared',404);
await pedir(2,null,403);
db.exec("UPDATE guild_members SET estado='active',rev=rev+1 WHERE ref='ref2'");
await mov(2,'withdraw',3);
await ver(3,'shared',404);
await mov(2,'propose',4);
await mov(1,'reject',5);
assert.equal((await ver(2,'mine')).libro.estado,'returned');
await mov(2,'delete',6);
await ver(2,'mine',404);
const yo=await pedir(1,nuevo,201);
await mov(1,'propose',1,200,yo.id);
await mov(1,'approve',2,409,yo.id);
await ver(1,'review',404,yo.id);
await mov(0,'approve',2,200,yo.id);
assert.equal((await ver(1,'shared',200,yo.id)).libro.propio,1);
assert.equal((await ver(0,'shared',200,yo.id)).libro.propio,0);
assert.equal((await ver(3,'shared',200,yo.id)).libro.propio,undefined);
await mov(1,'reject',3,409,yo.id);
await mov(0,'reject',3,200,yo.id);
for(let i=1;i<=60;i++)await pedir(3,{...nuevo,titulo:'Folio '+i},201);
await pedir(3,nuevo,409);
assert.equal((await pedir(3,null,200,'&p=4')).filas.length,12);
db.exec("DELETE FROM guild_members WHERE ref='ref2'");
assert.equal(db.prepare("SELECT COUNT(*) AS n FROM guild_books WHERE autor='ref2'").get().n,0);
assert.equal((await pedir(3)).total,60);
// Use the actual server responses to render the four interfaces, with and without accounts.
for(const lang of ['es','ca','fr','en']){
  const t=JSON.parse(readFileSync('src/i18n/'+lang+'.json','utf8'));
  assert.deepEqual(Object.keys(t.libros),Object.keys(JSON.parse(readFileSync('src/i18n/es.json')).libros));
  for(const [id,archivo] of [[null,true],[null,false],[3,false],[0,false]]){
    const ev={},raiz={setAttribute(){},removeAttribute(){},addEventListener(k,v){ev[k]=v},querySelector(){return null}};
    const ctx={localStorage:{getItem:()=>null},Intl,URLSearchParams,TextEncoder,window:{matchMedia:()=>({matches:false})},
      fetch:async url=>{
        assert.ok(!archivo);
        const scope=url.includes('view=books');
        return {ok:true,json:()=>scope?pedir(id,null,200,url.split('view=books')[1]):{auth:id!==null,yo:id===null?null:{estado:'active'},admin:id===0}};
      }};
    runInNewContext(readFileSync('src/libros.js','utf8')+'\nthis.montar=Libros.iniciar',ctx);
    ctx.montar(raiz,{lang,t,archivo,icon:()=>'',esc:String,link:()=>'',sede:'https://example.invalid/'});
    await new Promise(resolve=>setImmediate(resolve));
    assert.ok(raiz.innerHTML.includes(t.libros.add));
    assert.equal(raiz.innerHTML.includes('data-scope="review"'),id===0);
    assert.equal(raiz.innerHTML.includes('data-scope="shared"'),!archivo);
    assert.doesNotMatch(raiz.innerHTML,/undefined|null/);
  }
}
console.log('Books OK ·',pruebas,'requests, access isolation, submissions, editions, limits, deletion and rendering');
db.close();
