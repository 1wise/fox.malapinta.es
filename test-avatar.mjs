// Timestamp: 2026-12-26 | Version: G1.9 | Author & Credits: https://www.alawise.es/1-s
import {DatabaseSync} from 'node:sqlite';
import {readFileSync} from 'node:fs';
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

import {enviar as cliente} from './src/avatar/enviar.mjs';
import {canal} from './worker/avatar.mjs';
import {randomBytes,createHash} from 'node:crypto';
import Avatar from './src/avatar.js';
import {execFileSync} from 'node:child_process';
import {mkdtempSync,statSync,rmSync} from 'node:fs';
import {tmpdir} from 'node:os';
import {join} from 'node:path';

db.exec(readFileSync('drizzle/0004_avatar.sql','utf8'));
const ejemplo=JSON.parse(readFileSync('src/avatar/ejemplo.json','utf8'));
const base=ejemplo.casos[0],fuente=base.fuente;
const nuevo=(n,c={},resto=[])=>({...ejemplo,lote:'AV-TEST-'+n,casos:[{...base,...c},...resto]});
const leer=(d)=>Avatar.leer(JSON.stringify(d));
assert.deepEqual(leer(ejemplo),ejemplo);
for(const d of [null,{}, {...ejemplo,casos:[]}, {...ejemplo,casos:Array(21).fill(base)},
  {...ejemplo,formato:'v2'}, {...ejemplo,rol:'owner'},nuevo(1,{},[base]),nuevo(1,{fecha:'2026-02-30'}),
  nuevo(1,{codigo:'ECHO-DEMO-01'}),nuevo(1,{revision:'1'}),nuevo(1,{idioma:'xx'}),nuevo(1,{medida:' '}),
  nuevo(1,{titulo:'<script>'}),nuevo(1,{titulo:'ab\u202ec'}),nuevo(1,{fuente:null}),
  ...['CC BY-ND 4.0','CC BY-SA 4.0','CC BY-NC 4.0','CC0'].map(licencia=>nuevo(1,{fuente:{...fuente,licencia}})),
  ...['','javascript:void(0)','https://localhost/','https://127.1','https://a:b@example.org/',
      'https://host.test','https://example.org/?secret=1','http://example.org/'].map(url=>nuevo(1,{fuente:{...fuente,url}})),
  ...Object.keys(fuente).map(k=>nuevo(1,{fuente:{...fuente,[k]:''}}))]){
  assert.throws(()=>leer(d));pruebas++;
}
assert.throws(()=>Avatar.leer(' '.repeat(128001)));
const adm=(id,d=null,status=200,q='')=>pedir(id,d,status,'?view=avatar'+q);
const ver=async(p=0)=>await(await canal(new Request(origen+'/api/avatar?p='+p),env)).json();
const enviar=async(d,k,status=201,extra={})=>{
  const headers={'Content-Type':'application/json','X-Avatar-Key':k,...extra};
  const r=await canal(new Request(origen+'/api/avatar',{method:'POST',headers,body:typeof d==='string'?d:JSON.stringify(d)}),env);
  assert.equal(r.status,status);
  const s=await r.text();
  assert.ok(!s.includes(k)&&!s.includes('revisor')&&!s.includes('internal-'));
  pruebas++;
  return JSON.parse(s);
};
const crear=()=>randomBytes(32).toString('hex');
const huella=k=>createHash('sha256').update(k).digest('hex');
const reg=k=>({accion:'register',resumen:huella(k)});
const act=(accion,n)=>({accion,lote:'AV-TEST-'+n});
const k=crear(),otra=crear();
await pedir('owner',{accion:'activate'},201);
await solicitud('one','Avinguda');
await mod('owner','approve','one');
await adm('',null,401);
await adm('one',null,403);
await adm('one',act('approve',1),403);
await mod('owner','role','one',200,{rol:'admin'});
await adm('one',reg(k),403);
await enviar(nuevo(1),k,403);
await adm('owner',{accion:'register',resumen:'abc'},400);
await adm('owner',reg(k));
assert.ok(!(JSON.stringify(await adm('owner'))).includes(huella(k)));
assert.notEqual(db.prepare('SELECT resumen FROM guild_avatar_key').get().resumen,k);
await enviar(nuevo(1),k,403,{origin:origen});
await enviar(nuevo(1),k,403,{'Content-Type':'text/plain'});
await enviar('{',k,400);
await enviar('x'.repeat(128001),k,400);
await enviar(nuevo(1,{},[{...base,codigo:'AV-CA-009',fuente:{...fuente,autor:''}}]),k,400);
assert.deepEqual((await adm('owner')).filas,[]);
const lote=nuevo(1);
assert.equal((await enviar(lote,k)).estado,'pending');
const reordenado={lote:lote.lote,casos:lote.casos,formato:lote.formato};
assert.equal((await enviar(reordenado,k,200)).estado,'pending');
await enviar(nuevo(1,{revision:2}),k,409);
await enviar(nuevo(2,{revision:2}),k,409);
assert.deepEqual((await ver()).casos,[]);
assert.deepEqual((await adm('one')).filas,[lote]);
await adm('one',act('approve',1));
await adm('owner',act('reject',1),409);
assert.deepEqual((await ver()).casos,[base]);
await enviar(nuevo(2),k,409);
await enviar(nuevo(2,{revision:2}),k);
assert.deepEqual((await ver()).casos,[base]);
await adm('owner',act('reject',2));
assert.equal((await enviar(nuevo(2,{revision:2}),k,200)).estado,'rejected');
assert.deepEqual((await ver()).casos,[base]);
await adm('one',{accion:'submit',datos:nuevo(3,{revision:2,titulo:'Edición corregida'})},201);
await adm('one',act('approve',3));
assert.equal((await ver()).casos[0].revision,2);
assert.equal((await ver()).casos.length,1);
await adm('owner',act('withdraw',3));
assert.deepEqual((await ver()).casos,[]);
await enviar(nuevo(4,{revision:2}),k,409);
await adm('owner',reg(otra));
await enviar(nuevo(4,{revision:3}),k,403);
const extras=Array.from({length:12},(_,i)=>({...base,codigo:'AV-CASO-'+i}));
await enviar(nuevo(4,{revision:3},extras),otra);
await adm('owner',act('approve',4));
assert.equal((await ver()).casos.length,12);
assert.equal((await ver()).mas,true);
assert.equal((await ver(1)).casos.length,1);
await adm('one',{accion:'revoke'},403);
await adm('owner',{accion:'revoke'});
await enviar(nuevo(5,{revision:4}),otra,403);
assert.equal((await adm('owner')).clave,null);
const tmp=mkdtempSync(join(tmpdir(),'fox-av-'));
try{
  const cli=(...a)=>execFileSync(process.execPath,['src/avatar/enviar.mjs',...a],{encoding:'utf8',stdio:'pipe'}).trim();
  const p=join(tmp,'clave');
  assert.match(cli('--check','src/avatar/ejemplo.json'),/OK$/);
  const id=cli('--init',p);
  assert.match(id,/^sha256:[a-f0-9]{64}$/);
  assert.equal(statSync(p).mode&0o777,0o600);
  assert.equal(id,cli('--fingerprint',p));
  // Exercise the unmodified uploader against the in-memory endpoint only.
  await adm('owner',{accion:'register',resumen:id.slice(7)});
  let recibido=false;
  await cliente(['--send','src/avatar/ejemplo.json',p],async(url,opt)=>{
    assert.equal(url,'https://fox-malapinta-guild.workspace-441958.chatgpt.site/api/avatar');
    assert.equal(opt.redirect,'error');
    const r=await canal(new Request(url,opt),env);
    // An old revision is rejected even when delivered by the authentic uploader.
    assert.equal(r.status,409);
    recibido=true;
    return r;
  }).then(()=>assert.fail('Expected stale revision'),e=>assert.equal(e.message,'HTTP 409'));
  assert.ok(recibido);
  await adm('one',act('withdraw',4));
  assert.equal((await ver()).casos.length,0);
  await adm('owner',{accion:'revoke'});
  assert.throws(()=>cli('--init',p));
  assert.throws(()=>cli('--check','src/datos/catalogo.json'));
}finally{rmSync(tmp,{recursive:true,force:true})}
console.log('Avatar OK ·',pruebas,'checks plus CLI, isolation, replay, revisions, withdrawal and pagination.');
