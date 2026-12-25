// Timestamp: 2026-12-25 | Version: G1.3 | Author & Credits: https://www.alawise.es/1-s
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
async function pedir(id,pet=null,estado=200,query='',origin=origen){
  const headers=new Headers({'X-Guild':'1','Content-Type':'application/json',origin});
  if(id){
    headers.set('oai-authenticated-user-id','internal-'+id);
    headers.set('oai-authenticated-user-email',id+'@example.invalid');
  }
  const req=new Request(origen+'/api/guild'+query,{headers,method:pet?'POST':'GET',body:pet?JSON.stringify(pet):undefined});
  const res=await gestionar(req,env),txt=await res.text();
  assert.equal(res.status,estado,[id,pet?.accion,txt.slice(0,90)].join(' '));
  assert.match(res.headers.get('cache-control'),/no-store/);
  assert.doesNotMatch(txt,/internal-|example\.invalid|GUILD_OWNER_EMAIL/);
  pruebas++;
  return JSON.parse(txt);
}
const perfil=async id=>(await pedir(id)).yo;
const solicitud=(id,alias,estado=201)=>pedir(id,{accion:'apply',alias,acepta:true,rol:'owner',honor:1},estado);
const mod=async (id,k,obj,estado=200,campos={})=>{
  const {ref,rev}=typeof obj==='string'?await perfil(obj):obj;
  return pedir(id,{accion:k,ref,rev,...campos},estado);
};
const lista=(id,estado=200,f='')=>pedir(id,null,estado,'?view=list'+f);
assert.deepEqual(await pedir(''),{auth:false});
await lista('',401);
await pedir('',{accion:'apply'},401);
await pedir('one',{accion:'activate'},403);
await pedir('owner',{accion:'activate'},403,'','https://foreign.example.invalid');
await solicitud('one','incorrect@name',400);
await solicitud('one','fox-malapinta',400);
await solicitud('one','Àliga');
await solicitud('two','àliga',409);
await solicitud('one','newuser',409);
await lista('one',403);
assert.equal((await pedir('owner')).activar,true);
await pedir('owner',{accion:'activate'},201);
await mod('owner','leave','owner',403);
const antes=await perfil('one');
assert.equal(antes.rol,'apprentice');assert.equal(antes.honor,0);
await mod('one','approve',antes,403);
await mod('owner','reject',antes);
await mod('owner','approve',antes,409);
await mod('owner','reopen','one');
await mod('owner','approve','one');
await mod('owner','award','one');
assert.equal((await perfil('one')).honor,1);
await lista('one',403);
await mod('owner','revoke','one');
await mod('owner','role','one',200,{rol:'admin'});
await mod('one','suspend','owner',403);
await solicitud('two','Robin');
await mod('one','approve','two');
await mod('one','role','two',403,{rol:'admin'});
await mod('one','role','two',200,{rol:'reviewer'});
await mod('two','role','two',403,{rol:'admin'});
await mod('two','rename','two',200,{alias:'Revisor-2'});
assert.equal((await lista('owner',200,'&q=revi&estado=active&rol=reviewer')).total,1);
await mod('one','suspend','two');
await mod('two','leave','two',403);
await mod('two','rename','two',403,{alias:'changed'});
await mod('one','restore','two');
await mod('owner','role','two',200,{rol:'admin'});
await mod('two','remove','one',403);
await mod('owner','suspend','one');
await lista('one',403);
await mod('owner','restore','one');
await mod('owner','role','one',200,{rol:'analyst'});
await lista('one',403);
await mod('owner','remove','two');
assert.equal(await perfil('two'),null);
await mod('one','leave','one');
assert.equal(await perfil('one'),null);
await solicitud('three','Pardal');
await mod('three','leave','three');
for(let i=0;i<14;i++)await solicitud('sample'+i,'Unit-'+i);
assert.equal((await lista('owner')).filas.length,12);
assert.equal((await lista('owner',200,'&p=1&estado=pending')).filas.length,2);
await pedir('sample3',null,403,'?view=log');
const log=await pedir('owner',null,200,'?view=log');
assert.equal(log.mas,true);
assert.equal(db.prepare("SELECT COUNT(*) n FROM guild_log WHERE accion='reject'").get().n,1);
const u=await perfil('sample3');
const lotes=await Promise.all([gestionar(new Request(origen+'/api/guild',{method:'POST',headers:{
  origin:origen,'X-Guild':'1','Content-Type':'application/json','oai-authenticated-user-id':'internal-owner',
  'oai-authenticated-user-email':env.GUILD_OWNER_EMAIL},body:JSON.stringify({accion:'approve',ref:u.ref,rev:u.rev})}),env),
  gestionar(new Request(origen+'/api/guild',{method:'POST',headers:{origin:origen,'X-Guild':'1','Content-Type':'application/json',
  'oai-authenticated-user-id':'internal-owner','oai-authenticated-user-email':env.GUILD_OWNER_EMAIL},
  body:JSON.stringify({accion:'reject',ref:u.ref,rev:u.rev})}),env)]);
assert.deepEqual(lotes.map(x=>x.status).sort(),[200,409]);
// Render the real account template in memory. No fake account or preview
// switch is embedded in the live service.
for(const lang of ['es','ca','fr','en']){
  const t=JSON.parse(readFileSync('src/i18n/'+lang+'.json','utf8'));
  const c=t.cuenta;
  for(const id of ['', 'owner','sample4','new']){
    const ev={},root={innerHTML:'',setAttribute(){},removeAttribute(){},addEventListener(k,v){ev[k]=v}};
    const ctx={window:{addEventListener(){}},Intl,URLSearchParams,
      fetch:async url=>({ok:true,json:()=>pedir(id,null,200,url.replace('/api/guild',''))})};
    runInNewContext(readFileSync('src/cuentas.js','utf8'),ctx);
    ctx.iniciarCuenta(root,{t,lang,icon:()=>'',link:()=>'',sello:()=>'',esc:String});
    const fin=()=>new Promise(resolve=>setImmediate(resolve));
    await fin();
    assert.ok(root.innerHTML.includes(id==='owner'?c.list:id==='new'?c.apply:id?c.withdraw:c.signIn));
    assert.equal(root.innerHTML.includes('data-tab="list"'),id==='owner');
    if(id==='owner')for(const tab of ['list','log']){
      ev.click({target:{closest:()=>({dataset:{socio:'tab',tab}})}});
      await fin();assert.ok(root.innerHTML.includes(tab==='list'?c.approve:c.hintLog));
      assert.doesNotMatch(root.innerHTML,/undefined|null/);
    }
  }
}
console.log('Guild OK ·',pruebas,'checks, atomic updates, profile and admin UI in four languages.');
db.close();
