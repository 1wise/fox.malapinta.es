// Timestamp: 2026-12-25 | Version: G1.8 | Author & Credits: https://www.alawise.es/1-s
import Ficha from '../src/ficha.js';

// Reject unknown keys, especially client-supplied ownership and validation fields.
const forma=(p,k)=>Object.keys(p).sort().join(',')===k;
async function entrada(req){
  const max=24576;
  if(!req.body||Number(req.headers.get('content-length'))>max)return null;
  const buf=new Uint8Array(max),lector=req.body.getReader();
  let n=0;
  for(;;){
    const {value,done}=await lector.read();
    if(done)break;
    if(n+value.length>max){await lector.cancel();return null}
    buf.set(value,n);n+=value.length;
  }
  try{return JSON.parse(new TextDecoder('utf-8',{fatal:true}).decode(buf.subarray(0,n)))}
  catch{return null}
}
export async function proyectos(req,{yo,admin,sql,responder,error,param,lectura,sid}){
  const denegar=()=>error('denied',403),conflicto=()=>error('stale',409);
  if(yo?.estado!=='active')return denegar();
  const actor="EXISTS (SELECT 1 FROM guild_members WHERE sid=? AND ref=? AND rev=? AND estado='active')";
  const cred=[sid,yo.ref,yo.rev],propio='autor=? AND '+actor;
  const ahora=new Date().toISOString();
  if(lectura){
    const vista=param.get('scope')||'mine',revista=vista==='review';
    if(vista!=='mine'&&!(revista&&admin))return denegar();
    const col=revista?',m.alias':'';
    const consulta=revista?"p.autor<>? AND p.estado='pending'":"p.autor=?";
    const orden=revista?'ASC':'DESC';
    const datos=await sql(`SELECT p.id,p.ficha,p.estado,p.rev,p.revision,p.cambio${col}
      FROM guild_projects p JOIN guild_members m ON m.ref=p.autor
      WHERE ${consulta} AND m.estado='active' AND ${actor}
      ORDER BY p.cambio ${orden},p.id LIMIT 60`,yo.ref,...cred).all();
    return responder({filas:datos.results.map(r=>({...r,ficha:JSON.parse(r.ficha)}))});
  }
  const pet=await entrada(req);
  if(!pet||typeof pet!=='object'||Array.isArray(pet))return error('badForm');
  const {accion,id,rev}=pet;
  if(accion!=='add'&&(!/^[a-f0-9-]{36}$/.test(String(id))||typeof id!=='string'||!Number.isSafeInteger(rev)||rev<1))return error('badForm');
  if(accion==='add'||accion==='edit'){
    if(!forma(pet,accion==='add'?'accion,ficha':'accion,ficha,id,rev'))return error('badForm');
    let dato;
    try{dato=JSON.stringify(Ficha.validar(pet.ficha))}catch(e){return error(e.message==='Invalid URL'?'badUrl':e.message)}
    if(dato.length>6000)return error('badForm');
    if(accion==='add'){
      const nuevo=crypto.randomUUID();
      const ret=await sql(`INSERT INTO guild_projects (id,autor,ficha,cambio)
        SELECT ?,?,?,? WHERE ${actor} AND (SELECT COUNT(*) FROM guild_projects WHERE autor=?)<60`,
        nuevo,yo.ref,dato,ahora,...cred,yo.ref).run();
      return ret.meta.changes===1?responder({id:nuevo},201):error('full',409);
    }
    // A review applies only to the exact version that was submitted.
    const ret=await sql(`UPDATE guild_projects SET ficha=?,estado='private',revisor=NULL,revision=NULL,cambio=?,rev=rev+1
      WHERE id=? AND rev=? AND estado<>'pending' AND ${propio}`,dato,ahora,id,rev,yo.ref,...cred).run();
    return ret.meta.changes===1?responder({ok:true}):conflicto();
  }
  if(!forma(pet,'accion,id,rev'))return error('badForm');
  const args=[id,rev,yo.ref,...cred];
  let ret;
  if(accion==='delete'){
    ret=await sql('DELETE FROM guild_projects WHERE id=? AND rev=? AND '+propio,...args).run();
  }else if(accion==='propose'||accion==='withdraw'){
    const enviar=accion==='propose';
    const previo=enviar?"estado IN ('private','returned') AND length(json_extract(ficha,'$.pruebas'))>0":"estado='pending'";
    ret=await sql(`UPDATE guild_projects SET estado=?,revisor=NULL,revision=NULL,cambio=?,rev=rev+1
      WHERE id=? AND rev=? AND ${previo} AND ${propio}`,enviar?'pending':'private',ahora,...args).run();
  }else if(accion==='approve'||accion==='return'){
    if(!admin)return denegar();
    ret=await sql(`UPDATE guild_projects SET estado=?,revisor=?,revision=?,cambio=?,rev=rev+1
      WHERE id=? AND rev=? AND autor<>? AND estado='pending' AND ${actor}
      AND EXISTS (SELECT 1 FROM guild_members m WHERE m.ref=guild_projects.autor AND m.estado='active')`,
      accion==='approve'?'verified':'returned',yo.ref,ahora,ahora,...args).run();
  }else return error('badForm');
  return ret.meta.changes===1?responder({ok:true}):conflicto();
}
