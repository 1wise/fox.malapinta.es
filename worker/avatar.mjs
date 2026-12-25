// Timestamp: 2026-12-26 | Version: G1.9 | Author & Credits: https://www.alawise.es/1-s
import Avatar from '../src/avatar.js';

const resp=(d,status=200)=>Response.json(d,{status,headers:{
  'Cache-Control':'private, no-store','X-Content-Type-Options':'nosniff',
  'Cross-Origin-Resource-Policy':'same-origin'}});
const error=(error,status=400)=>resp({error},status);
const denegar=()=>error('denied',403);
const pag=url=>Math.max(0,Math.min(100000,parseInt(new URL(url).searchParams.get('p'),10)||0));
async function entrada(req,max){
  if(!req.body||Number(req.headers.get('content-length'))>max)throw Error('size');
  const buf=new Uint8Array(max),lector=req.body.getReader();
  let n=0;
  for(;;){
    const {value,done}=await lector.read();
    if(done)break;
    if(n+value.length>max){await lector.cancel();throw Error('size')}
    buf.set(value,n);n+=value.length;
  }
  return new TextDecoder('utf-8',{fatal:true}).decode(buf.subarray(0,n));
}
// A single statement reserves all codes. A pending revision cannot race
// another submission. Withdrawals keep the high-water mark for each code.
async function ingresar(sql,actor,args,datos){
  const {lote}=datos,cuerpo=JSON.stringify(datos),fecha=new Date().toISOString();
  const alta=await sql(`INSERT INTO guild_avatar_lotes(lote,contenido,fecha,cambio)
    SELECT ?,?,?,? WHERE ${actor}
    AND (SELECT count(*) FROM guild_avatar_lotes WHERE estado='pending')<50
    AND NOT EXISTS (
      SELECT 1 FROM guild_avatar_lotes l, json_each(l.contenido,'$.casos') a, json_each(?,'$.casos') b
      WHERE l.estado!='rejected' AND json_extract(a.value,'$.codigo')=json_extract(b.value,'$.codigo')
      AND (l.estado='pending' OR json_extract(a.value,'$.revision')>=json_extract(b.value,'$.revision'))
    ) ON CONFLICT(lote) DO NOTHING RETURNING lote,estado`,lote,cuerpo,fecha,fecha,...args,cuerpo).first();
  if(alta)return resp(alta,201);
  const previo=await sql(`SELECT lote,estado FROM guild_avatar_lotes WHERE lote=? AND contenido=? AND ${actor}`,
    lote,cuerpo,...args).first();
  return previo?resp(previo):error('conflict',409);
}
// Rank before filtering withdrawals. Removing a correction must never restore
// a superseded edition. Only approved case data crosses the public boundary.
async function publicados(db,p){
  const filas=await db.prepare(`SELECT ficha FROM (
    SELECT a.value AS ficha,l.estado,l.cambio,row_number() OVER (
      PARTITION BY json_extract(a.value,'$.codigo') ORDER BY json_extract(a.value,'$.revision') DESC
    ) AS puesto FROM guild_avatar_lotes l, json_each(l.contenido,'$.casos') a
    WHERE l.estado IN ('approved','withdrawn')
  ) WHERE puesto=1 AND estado='approved' ORDER BY cambio DESC,json_extract(ficha,'$.codigo') LIMIT 13 OFFSET ?`)
    .bind(12*p).all();
  return resp({casos:filas.results.slice(0,12).map(f=>JSON.parse(f.ficha)),mas:filas.results.length>12,pag:p});
}
export async function canal(req,{DB}){
  try{
    if(req.method==='GET')return await publicados(DB,pag(req.url));
    if(req.method!=='POST')return error('method',405);
    if(req.headers.has('origin')||req.headers.get('content-type')?.split(';')[0]!=='application/json')return denegar();
    const clave=req.headers.get('x-avatar-key')||'';
    if(!/^[a-f0-9]{64}$/.test(clave))return denegar();
    const hash=await crypto.subtle.digest('SHA-256',new TextEncoder().encode(clave));
    const resumen=Array.from(new Uint8Array(hash),b=>b.toString(16).padStart(2,'0')).join('');
    const sql=(s,...args)=>DB.prepare(s).bind(...args);
    const actor='EXISTS(SELECT 1 FROM guild_avatar_key WHERE slot=1 AND resumen=?)';
    if(!await sql('SELECT 1 WHERE '+actor,resumen).first())return denegar();
    let datos;
    try{datos=Avatar.leer(await entrada(req,Avatar.max))}catch{return error('invalid')}
    return await ingresar(sql,actor,[resumen],datos);
  }catch{return error('unavailable',503)}
}
export async function revisarAvatar(req,{yo,admin,dueno,sid,sql,param,lectura}){
  if(!admin)return denegar();
  const actor="EXISTS(SELECT 1 FROM guild_members WHERE sid=? AND ref=? AND rev=? AND estado='active' AND rol=?)";
  const args=[sid,yo.ref,yo.rev,yo.rol],fecha=new Date().toISOString();
  if(lectura){
    const estado=param.get('estado')==='approved'?'approved':'pending',p=pag(req.url);
    const r=await sql(`SELECT lote,contenido,cambio FROM guild_avatar_lotes
      WHERE estado=? AND ${actor} ORDER BY cambio DESC,lote LIMIT 5 OFFSET ?`,estado,...args,p*4).all();
    const clave=dueno?await sql('SELECT fecha FROM guild_avatar_key WHERE slot=1').first():null;
    return resp({filas:r.results.slice(0,4).map(f=>JSON.parse(f.contenido)),mas:r.results.length>4,pag:p,
      estado,dueno,clave:clave?.fecha||null});
  }
  let d;
  try{d=JSON.parse(await entrada(req,Avatar.max+256))}catch{return error('invalid')}
  if(!d||typeof d!=='object'||Array.isArray(d))return error('invalid');
  const {accion,lote,resumen}=d;
  if(accion==='submit'){
    let datos;
    try{datos=Avatar.validar(d.datos)}catch{return error('invalid')}
    return ingresar(sql,actor,args,datos);
  }
  if(accion==='register'||accion==='revoke'){
    if(!dueno)return denegar();
    // Only the SHA-256 verifier is registered. Never receive a clear key
    // through an owner's session or return the verifier to the browser.
    if(accion==='register'&&(typeof resumen!=='string'||!/^[0-9a-f]{64}$/.test(resumen)))return error('invalid');
    const ok=accion==='register'?
      await sql(`INSERT INTO guild_avatar_key(slot,resumen,fecha) SELECT 1,?,? WHERE ${actor}
        ON CONFLICT(slot) DO UPDATE SET resumen=excluded.resumen,fecha=excluded.fecha RETURNING slot`,
        resumen,fecha,...args).first():
      await sql(`DELETE FROM guild_avatar_key WHERE slot=1 AND ${actor} RETURNING slot`,...args).first();
    return ok?resp({ok:true}):error('conflict',409);
  }
  if(!['approve','reject','withdraw'].includes(accion)||!Avatar.codigo(lote))return error('invalid');
  const previo=accion==='withdraw'?'approved':'pending';
  const estado={approve:'approved',reject:'rejected',withdraw:'withdrawn'}[accion];
  const ok=await sql(`UPDATE guild_avatar_lotes SET estado=?,cambio=?,revisor=? WHERE lote=?
    AND estado=? AND ${actor} RETURNING lote,estado`,estado,fecha,yo.ref,lote,previo,...args).first();
  return ok?resp(ok):error('conflict',409);
}
