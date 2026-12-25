// Timestamp: 2026-12-25 | Version: G1.8 | Author & Credits: https://www.alawise.es/1-s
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
let pruebas=0;
import Ficha from './src/ficha.js';
db.exec('PRAGMA foreign_keys=ON');
for(const f of ['0002_libros','0003_proyectos'])db.exec(readFileSync('drizzle/'+f+'.sql','utf8'));
for(const [n,rol] of ['owner','admin','apprentice','reviewer','apprentice'].entries()){
  db.prepare('INSERT INTO guild_members (sid,ref,alias,clave,estado,rol,alta,cambio) VALUES(?,?,?,?,?,?,?,?)')
    .run('private'+n,'ref'+n,'alias'+n,'alias'+n,n===4?'pending':'active',rol,'2026','2026');
}
async function api(n,pet=null,code=200,scope='mine',origin=origen){
  const headers={origin,'X-Guild':'1','Content-Type':'application/json'};
  if(n!==null){
    headers['oai-authenticated-user-id']='private'+n;
    headers['oai-authenticated-user-email']=(n===0?'owner':'member'+n)+'@example.invalid';
  }
  const req=new Request(origen+'/api/guild?view=cv&scope='+scope,{method:pet?'POST':'GET',headers,body:pet?JSON.stringify(pet):undefined});
  const res=await gestionar(req,env),txt=await res.text();
  assert.equal(res.status,code,JSON.stringify([n,pet?.accion,scope,txt.slice(0,100)]));
  assert.match(res.headers.get('cache-control'),/no-store/);
  assert.doesNotMatch(txt,/private[0-9]|ref[0-9]|@example.invalid/);
  pruebas++;return JSON.parse(txt);
}
const f={nombre:'Lab',repo:'https://github.com/example/lab',fork:'https://gitlab.com/test/abc',cargo:'contributor',area:'documentation',
  inicio:'2026-02-01',fin:'',aporte:'Test exercise',pruebas:'',pieza:'xz'};
const add=(n,d=f,c=201)=>api(n,{accion:'add',ficha:d},c);
const proof={...f,pruebas:'https://github.com/example/lab/pull/19\nhttps://codeberg.org/test/demo/issues/8'};
assert.equal(Ficha.validar({...f,repo:f.repo+'.git'}).repo,f.repo);
assert.equal(Ficha.validar({...f,repo:'https://gitlab.com/org/group/repo'}).repo,'https://gitlab.com/org/group/repo');
for(const [k,p] of Object.entries(Ficha.piezas))if(p[2])assert.equal(Ficha.validar({...f,pieza:k,repo:p[2]}).repo,p[2]);
await api(null,null,401);await add(4,f,403);
await api(2,{accion:'add',ficha:f},403,'mine','https://unrelated.invalid');
await api(2,{accion:'add',ficha:f,estado:'verified'},400);
for(const patch of [{repo:'javascript:alert(1)'},{repo:'https://github.com/@a/b'},{repo:'https://github.com.evil.invalid/org/demo'},
  {repo:'https://account:password@github.com/a/b'},{repo:'https://github.com/a/b?token=demo'},{repo:'https://github.com/a/b#key'},
  {repo:'https://github.com/a/b/issues/1'},{repo:''},{fork:f.repo+'.git'},{inicio:'2026-02-30'},{fin:'2026-01-01'},{estado:'verified'},
  {cargo:'owner'},{area:'fake'},{pieza:'__proto__'},{pruebas:'https://other.invalid/1/2'},{pruebas:f.repo},{pruebas:f.fork+'#readme'},{pruebas:'https://github.com/other/test'},{repo:'https://github.com/a/demo/../b'},{aporte:' '},{aporte:'x'.repeat(1201)}]){
  await add(2,{...f,...patch},400);
}
const {id}=await add(2);
const action=(n,accion,rev,code=200,key=id)=>api(n,{accion,id:key,rev},code);
const edit=(n,rev,ficha,code=200)=>api(n,{accion:'edit',id,rev,ficha},code);
await add(2,f,409);
assert.equal((await api(2)).filas.length,1);
for(const n of [0,1,3])assert.equal((await api(n)).filas.length,0);
await api(2,null,403,'review');
await api(3,null,403,'all');
await action(3,'delete',1,409);
await edit(1,1,proof,409);
await action(2,'propose',1,409);
await edit(2,1,proof);
assert.equal((await api(0,null,200,'review')).filas.length,0);
await action(2,'propose',2);
await action(3,'approve',3,403);
await edit(2,3,f,409);
const revisables=await api(1,null,200,'review');
assert.equal(revisables.filas[0].alias,'alias2');
assert.equal(revisables.filas[0].ficha.pruebas,proof.pruebas);
await action(2,'withdraw',3);
await action(1,'approve',3,409);
assert.equal((await api(0,null,200,'review')).filas.length,0);
await action(2,'propose',4);
await action(0,'return',5);
await action(2,'propose',6);
db.exec("UPDATE guild_members SET estado='suspended',rev=rev+1 WHERE ref='ref2'");
await api(2,null,403);
assert.equal((await api(1,null,200,'review')).filas.length,0);
await action(1,'approve',7,409);
db.exec("UPDATE guild_members SET estado='active',rev=rev+1 WHERE ref='ref2'");
await action(1,'approve',7);
const fin=await api(2);
assert.equal(fin.filas[0].estado,'verified');
assert.equal(Ficha.informe(fin.filas).validados,1);
assert.equal(Ficha.resumen([...fin.filas,...fin.filas]).forks,1);
assert.equal(Ficha.resumen([...fin.filas,...fin.filas]).proyectos,1);
assert.ok(!JSON.stringify(Ficha.informe(fin.filas)).includes(id));
await edit(2,8,f);
assert.equal(Ficha.estado((await api(2)).filas[0]),'declared');
assert.equal((await api(2)).filas[0].revision,null);
await action(2,'delete',9);
const propia=await add(1,proof);
await action(1,'propose',1,200,propia.id);
assert.equal((await api(1,null,200,'review')).filas.length,0);
await action(1,'approve',2,409,propia.id);
await action(1,'return',2,409,propia.id);
await action(0,'approve',2,200,propia.id);
await add(2,proof);
for(const lang of ['es','ca','fr','en']){
  const t=JSON.parse(readFileSync('src/i18n/'+lang+'.json'));
  for(const [n,archivo] of [[null,true],[null,false],[2,false],[0,false],[1,false]]){
    const eventos={},root={addEventListener(k,v){eventos[k]=v},querySelector(){return null},setAttribute(){},removeAttribute(){},scrollIntoView(){}};
    const ctx={URL,Intl,localStorage:{getItem:()=>JSON.stringify([{id,estado:'verified',ficha:f}])},
      fetch:async url=>{assert.ok(!archivo);return {ok:true,json:()=>url.includes('?')?api(n):{auth:n!==null,yo:n===null?null:{estado:'active'},admin:n===0||n===1}}}};
    runInNewContext(readFileSync('src/ficha.js','utf8')+'\n'+readFileSync('src/curriculum.js','utf8')+'\nthis.inicio=Curriculum.inicio',ctx);
    ctx.inicio(root,{t,lang,archivo,link:()=>'',esc:String,icon:()=>'',sede:origen});
    await new Promise(f=>setImmediate(f));
    assert.doesNotMatch(root.innerHTML,/undefined|null/);
    assert.ok(root.innerHTML.includes(t.oficio.add));
    if(n===null)assert.ok(root.innerHTML.includes(t.oficio.declared));
    if(n===1)assert.ok(root.innerHTML.includes(t.oficio.verified));
    if(n===2)assert.ok(root.innerHTML.includes(t.oficio.propose));
  }
}
for(let i=1;i<60;i++)await add(2,{...f,nombre:'Project '+i});
await add(2,{...f,nombre:'overflow'},409);
db.exec("DELETE FROM guild_members WHERE ref='ref2'");
assert.equal(db.prepare("SELECT COUNT(*) n FROM guild_projects WHERE autor='ref2'").get().n,0);
console.log('Portfolio OK ·',pruebas,'requests, access, review, storage, export, links and all locales');
db.close();
