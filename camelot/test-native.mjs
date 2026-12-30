// Real HTTP tests with disposable identities, SQLite, and a restored backup.
import assert from 'node:assert/strict';
import {mkdtempSync,rmSync} from 'node:fs';
import {tmpdir} from 'node:os';
import {join} from 'node:path';
import {once} from 'node:events';
import {crear} from './server.mjs';
import {provision} from './auth.mjs';
import {copia} from './db.mjs';
const temp=mkdtempSync(join(tmpdir(),'fox-native-')),dbPath=join(temp,'guild.sqlite');
const origin='http://127.0.0.1:18046';
let app=crear({dbPath,origin});
async function start(){app.server.listen(18046,'127.0.0.1');await once(app.server,'listening')}
async function stop(){await new Promise(r=>app.server.close(r));app.db.close()}
async function get(path,token,extra={}){
  return fetch(origin+path,{redirect:'manual',headers:{connection:'close',...(token?{cookie:token}:{}),...extra}})
}
async function post(path,body,token,status=200,extra={}){
  const r=await fetch(origin+path,{method:'POST',redirect:'manual',
    headers:{connection:'close',origin,'X-Guild':'1','Content-Type':'application/json',...(token?{cookie:token}:{}),...extra},
    body:JSON.stringify(body)});
  assert.equal(r.status,status,await r.clone().text());return r.json();
}
async function login(login,password){
  const r=await fetch(origin+'/auth/login',{method:'POST',redirect:'manual',
    headers:{connection:'close',origin,'Content-Type':'application/x-www-form-urlencoded'},
    body:new URLSearchParams({login,password,return_to:'/cuenta/'})});
  assert.equal(r.status,303);
  assert.equal(r.headers.get('location'),'/cuenta/');
  const c=r.headers.get('set-cookie');
  assert.match(c,/Secure; HttpOnly; SameSite=Strict/);
  return c.split(';')[0];
}
const me=async token=>(await (await get('/api/guild',token)).json());
try{
  const ownerSecret=await provision(app.db,'test-owner',true);
  const aSecret=await provision(app.db,'test-alice'),bSecret=await provision(app.db,'test-bob');
  await start();
  const form=await get('/auth/login');
  assert.equal(form.headers.get('referrer-policy'),'same-origin');
  const accountPage=await get('/cuenta/');
  assert.equal(accountPage.headers.get('referrer-policy'),'same-origin');
  assert.match(await accountPage.text(),/<meta name="referrer" content="same-origin">/);
  const opaque=await fetch(origin+'/auth/login',{method:'POST',redirect:'manual',
    headers:{connection:'close',origin:'null','Content-Type':'application/x-www-form-urlencoded'},
    body:new URLSearchParams({login:'test-owner',password:ownerSecret})});
  assert.equal(opaque.status,403);assert.equal(opaque.headers.get('set-cookie'),null);
  const bad=await fetch(origin+'/auth/login',{method:'POST',redirect:'manual',
    headers:{connection:'close',origin:'https://evil.invalid','Content-Type':'application/x-www-form-urlencoded'},
    body:new URLSearchParams({login:'test-owner',password:ownerSecret})});
  assert.equal(bad.status,403);assert.equal(bad.headers.get('set-cookie'),null);
  const wrong=await fetch(origin+'/auth/login',{method:'POST',redirect:'manual',
    headers:{connection:'close',origin,'Content-Type':'application/x-www-form-urlencoded'},
    body:new URLSearchParams({login:'test-owner',password:'not-a-valid-credential'})});
  assert.equal(wrong.status,401);assert.equal(wrong.headers.get('set-cookie'),null);
  let aUser=await login('test-alice',aSecret),bUser=await login('test-bob',bSecret),owner=await login('test-owner',ownerSecret);
  assert.equal((await get('/')).status,200);
  assert.equal((await get('/cuenta/')).status,200);
  assert.equal((await get('/.git/config')).status,404);
  assert.match(await (await get('/cuentas.js')).text(),/\/auth\/login/);
  assert.equal((await (await get('/manifiesto.json')).json()).edicion,'G1.16-camelot-canales-mantenimiento');
  assert.equal((await get('/catalogo-top144/')).status,200);
  assert.equal((await get('/revision/')).status,200);
  assert.equal((await get('/revision/top144-alertas-criticas.json')).status,404);
  assert.deepEqual(await me(null),{auth:false});
  assert.deepEqual(await (await get('/api/guild',null,{'oai-authenticated-user-id':'fake','oai-authenticated-user-email':'owner@camelot.invalid'})).json(),{auth:false});
  assert.equal((await me(owner)).activar,true);
  await post('/api/guild',{accion:'activate'},aUser,403);
  await post('/api/guild',{accion:'activate'},owner,201);
  const apply=(cookie,alias)=>post('/api/guild',{accion:'apply',alias,acepta:true},cookie,201);
  await apply(aUser,'Zorro-Prueba');await apply(bUser,'Buho-Prueba');
  assert.equal((await me(aUser)).yo.estado,'pending');
  assert.equal((await get('/api/guild?view=list',aUser)).status,403);
  for(const token of [aUser,bUser]){
    const {ref,rev}=(await me(token)).yo;
    await post('/api/guild',{accion:'approve',ref,rev},owner);
  }
  await post('/api/guild',{accion:'rename',ref:(await me(aUser)).yo.ref,rev:(await me(aUser)).yo.rev,alias:'Otro'},aUser,403,{origin:'https://other.invalid'});
  const libro={accion:'deposit',fase:'1',idioma:'es',titulo:'Prueba sintética',texto:'Cuaderno de ficción, sin datos personales.'};
  const made=await post('/api/guild?view=books',libro,aUser,201);
  const list=await (await get('/api/guild?view=books&scope=mine',aUser)).json();
  assert.equal(list.total,1);
  const id=list.filas[0].id;
  assert.equal((await get('/api/guild?view=books&scope=mine&id='+id,bUser)).status,404);
  assert.equal((await get('/api/guild?view=books&scope=shared&id='+id,bUser)).status,404);
  assert.equal((await get('/api/guild?view=books&scope=mine&id='+id,owner)).status,404);
  assert.equal((await get('/api/guild?view=books&scope=mine&id='+id,aUser)).status,200);
  await post('/api/avatar',{},null,503);
  await stop();app=crear({dbPath,origin});await start();
  assert.equal((await me(aUser)).yo.estado,'active');
  const copy=join(temp,'backup.sqlite');await copia(app.db,copy);
  assert.equal((await me(aUser)).yo.estado,'active'); // snapshot never logs out live account
  await stop();app=crear({dbPath:copy,origin});await start();
  for(const stale of [aUser,bUser,owner])assert.deepEqual(await me(stale),{auth:false});
  aUser=await login('test-alice',aSecret);bUser=await login('test-bob',bSecret);owner=await login('test-owner',ownerSecret);
  assert.equal((await me(aUser)).yo.estado,'active');
  assert.equal((await (await get('/api/guild?view=books&scope=mine&id='+id,aUser)).json()).libro.texto,libro.texto);
  assert.equal((await get('/api/guild?view=books&scope=mine&id='+id,bUser)).status,404);
  const r=await fetch(origin+'/auth/logout',{method:'POST',redirect:'manual',headers:{connection:'close',origin,cookie:aUser}});
  assert.equal(r.status,303);assert.deepEqual(await me(aUser),{auth:false});
  const rotated=await provision(app.db,'test-bob',false,true);
  assert.deepEqual(await me(bUser),{auth:false});
  const newB=await login('test-bob',rotated);assert.equal((await me(newB)).yo.estado,'active');
  assert.equal(app.db.prepare('PRAGMA integrity_check').get().integrity_check,'ok');
  assert.deepEqual(app.db.prepare('PRAGMA foreign_key_check').all(),[]);
  console.log('Camelot native OK · HTTP login, header spoofing, owner, approval, private book isolation, CSRF, backup/restore, revocation.');
}finally{await stop();rmSync(temp,{recursive:true,force:true})}
