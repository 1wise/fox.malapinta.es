// Timestamp: 2026-12-26 | Version: G1.9 | Author & Credits: https://www.alawise.es/1-s
// Trust identity only at the Sites gateway. This module also runs against
// an isolated SQLite adapter in tests, without a gateway or real accounts.
import {revisarAvatar} from './avatar.mjs';
import {proyectos} from './proyectos.mjs';
import {libros} from './libros.mjs';
const campos='ref,alias,estado,rol,honor,rev,alta,cambio';
const roles=['apprentice','analyst','reviewer','admin','owner'];
const estados=['pending','active','rejected','suspended'];
const responder=(datos,status=200)=>Response.json(datos,{status,headers:{
  'Cache-Control':'private, no-store, max-age=0','X-Content-Type-Options':'nosniff',
  'Cross-Origin-Resource-Policy':'same-origin','Vary':'Cookie'
}});
const error=(codigo,status=400)=>responder({error:codigo},status);
const conflicto=()=>error('stale',409);
const denegar=()=>error('denied',403);
const normal=v=>v.normalize('NFKC').toLowerCase();
const valido=a=>/^[\p{L}\p{N}][\p{L}\p{N}_-]{2,27}$/u.test(a)
  && !['admin','administrador','administrator','owner','fox-malapinta','guild'].includes(normal(a));
const pagina=param=>Math.min(100000,Math.max(0,parseInt(param.get('p'),10)||0));
const limite=12;
const auditar='INSERT INTO guild_log (fecha,autor,destino,accion,dato)';
export async function gestionar(req,env){
  try{return await servir(req,env)}
  catch(err){
    // Do not send constraint details, SQL or identity headers to visitors.
    if(/unique constraint failed: guild_members.clave/i.test(String(err)))return error('taken',409);
    if(/unique constraint failed: guild_projects/i.test(String(err)))return error('duplicate',409);
    if(/unique constraint/i.test(String(err)))return conflicto();
    return error('unavailable',503);
  }
}
async function servir(req,env){
  const url=new URL(req.url), param=url.searchParams, lectura=req.method==='GET';
  if(!lectura&&req.method!=='POST')return error('invalid',405);
  if(!lectura&&(req.headers.get('origin')!==url.origin||
      req.headers.get('x-guild')!=='1'||
      req.headers.get('content-type')?.split(';')[0]!=='application/json'))return denegar();
  const sid=req.headers.get('oai-authenticated-user-id');
  const correo=req.headers.get('oai-authenticated-user-email')?.trim().toLowerCase();
  const vista=param.get('view')||'me';
  if(!sid||!correo)return lectura&&vista==='me'?responder({auth:false}):error('login',401);
  const titular=!!env.GUILD_OWNER_EMAIL&&correo===env.GUILD_OWNER_EMAIL.trim().toLowerCase();
  const db=env.DB;
  const sql=(s,...args)=>args.length?db.prepare(s).bind(...args):db.prepare(s);
  const yo=await sql(`SELECT ${campos} FROM guild_members WHERE sid=?`,sid).first();
  const dueno=titular&&yo?.rol==='owner';
  const admin=yo?.estado==='active'&&(dueno||yo.rol==='admin');
  if(vista==='avatar')return revisarAvatar(req,{yo,admin,dueno,sid,sql,param,lectura});
  if(vista==='cv')return proyectos(req,{yo,admin,sql,responder,error,param,lectura,sid});
  if(vista==='books')return libros(req,{yo,admin,sql,db,responder,error,param,lectura,sid});
  if(lectura){
    if(vista==='me'){
      const activar=titular&&!yo&&!(await sql("SELECT 1 FROM guild_members WHERE rol='owner'").first());
      return responder({auth:true,yo,admin,dueno,activar});
    }
    if(!admin)return denegar();
    const pag=pagina(param);
    if(vista==='log'){
      const filas=(await sql(`SELECT l.fecha,l.accion,l.dato,l.autor,l.destino,a.alias AS por,d.alias AS para
        FROM guild_log l LEFT JOIN guild_members a ON a.ref=l.autor
        LEFT JOIN guild_members d ON d.ref=l.destino ORDER BY l.num DESC LIMIT ? OFFSET ?`,limite+1,pag*limite).all()).results;
      return responder({filas:filas.slice(0,limite),mas:filas.length>limite,pag});
    }
    if(vista!=='list')return error('invalid');
    const q=normal((param.get('q')||'').trim().slice(0,64)),estado=param.get('estado'),rol=param.get('rol');
    const args=[],cond=['1=1'];
    if(q){cond.push('(instr(clave,?)>0 OR instr(ref,?)>0)');args.push(q,q)}
    if(estados.includes(estado)){cond.push('estado=?');args.push(estado)}
    if(roles.includes(rol)){cond.push('rol=?');args.push(rol)}
    const filtro=cond.join(' AND ');
    const [totales,n,filas]=await db.batch([
      sql('SELECT estado,count(*) AS n FROM guild_members GROUP BY estado'),
      sql('SELECT count(*) AS n FROM guild_members WHERE '+filtro,...args),
      sql(`SELECT ${campos} FROM guild_members WHERE ${filtro}
        ORDER BY (estado='pending') DESC,alta DESC,ref LIMIT ? OFFSET ?`,...args,limite,pag*limite)
    ]);
    return responder({totales:Object.fromEntries(totales.results.map(t=>[t.estado,t.n])),
      total:n.results[0].n,filas:filas.results,mas:(pag+1)*limite<n.results[0].n,pag});
  }
  // Cap the incoming stream even for requests with no Content-Length.
  if(!req.body||Number(req.headers.get('content-length'))>2048)return error('invalid');
  const lector=req.body.getReader(),bytes=new Uint8Array(2048);
  let tam=0;
  while(true){
    const {done,value}=await lector.read();if(done)break;
    if(tam+value.length>bytes.length){await lector.cancel();return error('invalid')}
    bytes.set(value,tam);tam+=value.length;
  }
  let pet;
  try{pet=JSON.parse(new TextDecoder().decode(bytes.subarray(0,tam)))}catch{return error('invalid')}
  if(!pet||typeof pet.accion!=='string')return error('invalid');
  const {accion,ref,rev,rol}=pet,fecha=new Date().toISOString();
  const alias=typeof pet.alias==='string'?pet.alias.trim().normalize('NFKC'):'';
  if(accion==='activate'||accion==='apply'){
    if(yo)return conflicto();
    const alta=accion==='activate';
    if(alta!==titular)return denegar();
    if(!alta&&(!valido(alias)||pet.acepta!==true))return error('invalidAlias');
    const nombre=alta?'Fox-Malapinta':alias,id=crypto.randomUUID();
    await db.batch([
      sql(`INSERT INTO guild_members(sid,ref,alias,clave,estado,rol,alta,cambio)
        VALUES(?,?,?,?,?,?,?,?)`,sid,id,nombre,normal(nombre),alta?'active':'pending',alta?'owner':'apprentice',fecha,fecha),
      sql(auditar+' VALUES(?,?,?,?,?)',fecha,id,id,accion,'')
    ]);
    return responder({ok:true},201);
  }
  if(!yo)return denegar();
  if(typeof ref!=='string'||!Number.isSafeInteger(rev))return error('invalid');
  const propio=ref===yo.ref;
  if(!propio&&!admin)return denegar();
  const obj=propio?yo:await sql(`SELECT ${campos} FROM guild_members WHERE ref=?`,ref).first();
  if(!obj||obj.rev!==rev)return conflicto();
  let campo='',valor='',dato='',borrar=false;
  if(propio){
    if(yo.estado==='suspended')return denegar();
    if(accion==='rename'){
      if(!valido(alias))return error('invalidAlias');
      campo='alias=?,clave=?';valor=[alias,normal(alias)];
    }else if(accion==='leave'&&yo.rol!=='owner')borrar=true;
    else return denegar();
  }else{
    // The owner is immutable. Delegates cannot change each other or grant
    // their own permissions. A distinction is independent of access control.
    if(obj.rol==='owner'||(obj.rol==='admin'&&!dueno))return denegar();
    const trans={approve:['pending','active'],reject:['pending','rejected'],reopen:['rejected','pending'],
      suspend:['active','suspended'],restore:['suspended','active']};
    if(Object.hasOwn(trans,accion)){
      const [antes,despues]=trans[accion];
      if(obj.estado!==antes)return conflicto();
      campo='estado=?';valor=[despues];
    }else if(accion==='role'&&obj.estado==='active'&&roles.slice(0,dueno?4:3).includes(rol)){
      campo='rol=?';valor=[rol];dato=rol;
    }else if(['award','revoke'].includes(accion)&&obj.estado==='active'){
      campo='honor=?';valor=[Number(accion==='award')];
    }else if(accion==='remove')borrar=true;
    else return denegar();
  }
  // Recheck both revisions in the same transaction as the audit event.
  // An old screen cannot overwrite a decision or reuse revoked authority.
  const donde='ref=? AND rev=? AND EXISTS (SELECT 1 FROM guild_members AS actor WHERE actor.sid=? AND actor.rev=? AND actor.ref=?)';
  const args=[ref,rev,sid,yo.rev,yo.ref];
  const cambio=borrar?sql('DELETE FROM guild_members WHERE '+donde,...args):
    sql(`UPDATE guild_members SET ${campo},cambio=?,rev=rev+1 WHERE ${donde}`,...valor,fecha,...args);
  const [,res]=await db.batch([
    sql(auditar+' SELECT ?,?,ref,?,? FROM guild_members WHERE '+donde,fecha,yo.ref,accion,dato,...args),
    cambio
  ]);
  return res.meta.changes===1?responder({ok:true}):conflicto();
}
