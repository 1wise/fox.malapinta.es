// Timestamp: 2026-12-25 | Version: G1.7 | Author & Credits: https://www.alawise.es/1-s
// The caller has checked the Sites identity and same-origin write headers.
const fases=['1','2','3','other'],idiomas=['es','ca','fr','en','other'];
const limite=12;
const limpia=v=>typeof v==='string'&&!/[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]/.test(v);
const formato=(obj,campos)=>Object.keys(obj).sort().join(',')===campos;
const valido=id=>typeof id==='string'&&/^[a-f0-9-]{36}$/.test(id);

async function entrada(req){
  // Cap the stream before parsing. JSON escaping takes more bytes than the prose.
  const max=420000;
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

export async function libros(req,{yo,admin,sql,db,responder,error,param,lectura,sid}){
  const denegar=()=>error('denied',403),conflicto=()=>error('stale',409);
  if(yo?.estado!=='active')return denegar();
  // Recheck the membership revision within every statement, including approvals.
  const actor="EXISTS (SELECT 1 FROM guild_members WHERE sid=? AND ref=? AND rev=? AND estado='active')";
  const cred=[sid,yo.ref,yo.rev];
  if(lectura){
    const vista=param.get('scope')||'mine',id=param.get('id');
    const fase=param.get('fase'),pag=Math.max(0,Math.min(100000,parseInt(param.get('p'),10)||0));
    const args=[...cred],cond=[actor,"m.estado='active'"];
    if(vista==='mine'){cond.push('b.autor=?');args.push(yo.ref)}
    else if(vista==='shared')cond.push("b.estado='shared'");
    else if(vista==='review'&&admin){cond.push("b.estado='pending' AND b.autor<>?");args.push(yo.ref)}
    else return denegar();
    if(id!==null){
      if(!valido(id))return error('invalid');
      cond.push('b.id=?');args.push(id);
    }else{
      if(fase){
        if(!fases.includes(fase))return error('invalid');
        cond.push('b.fase=?');args.push(fase);
      }
      const q=(param.get('q')||'').trim().slice(0,160);
      if(q){cond.push('instr(lower(b.titulo),lower(?))>0');args.push(q)}
    }
    const desde=' FROM guild_books b JOIN guild_members m ON m.ref=b.autor WHERE '+cond.join(' AND ');
    // Do not return aliases or internal IDs on the shared shelf.
    const campos='SELECT b.id,b.titulo,b.idioma,b.fase,b.estado,b.edicion,b.rev,b.fecha,b.cambio';
    if(id){
      const propio=vista==='shared'&&admin;
      const col=propio?',b.autor=? AS propio':'';
      const libro=await sql(campos+',b.texto'+col+desde,...(propio?[yo.ref,...args]:args)).first();
      return libro?responder({libro}):error('missing',404);
    }
    const [n,filas]=await db.batch([
      sql('SELECT count(*) AS n'+desde,...args),
      sql(campos+desde+' ORDER BY b.cambio DESC,b.id LIMIT ? OFFSET ?',...args,limite,pag*limite)
    ]);
    return responder({filas:filas.results,total:n.results[0].n});
  }
  const pet=await entrada(req);
  if(!pet||typeof pet!=='object'||Array.isArray(pet))return error('invalid');
  const {accion,fase,idioma,id,rev}=pet;
  const ahora=new Date().toISOString();
  if(accion==='deposit'){
    if(!formato(pet,'accion,fase,idioma,texto,titulo')||!fases.includes(fase)||!idiomas.includes(idioma)||
       !limpia(pet.titulo)||!limpia(pet.texto)||/[\r\n\t]/.test(pet.titulo))return error('invalid');
    const titulo=pet.titulo.trim().normalize('NFC'),texto=pet.texto.replace(/\r\n?/g,'\n').trim();
    if(!titulo||titulo.length>160||!texto)return error('invalid');
    if(new TextEncoder().encode(texto).length>200000)return error('tooBig',413);
    const nuevo=crypto.randomUUID(),base=[yo.ref,fase,idioma,titulo];
    const serie='autor=? AND fase=? AND idioma=? AND titulo=?';
    const [insertado,igual]=await db.batch([
      sql(`INSERT INTO guild_books(id,autor,fase,idioma,titulo,texto,fecha,cambio,edicion)
        SELECT ?,?,?,?,?,?,?,?,1+(SELECT COALESCE(max(edicion),0) FROM guild_books WHERE ${serie})
        WHERE ${actor} AND (SELECT count(*) FROM guild_books WHERE autor=?)<60
        AND NOT EXISTS(SELECT 1 FROM guild_books WHERE ${serie} AND texto=?)`,
        nuevo,...base,texto,ahora,ahora,...base,...cred,yo.ref,...base,texto),
      sql('SELECT id FROM guild_books WHERE '+serie+' AND texto=? AND '+actor,...base,texto,...cred)
    ]);
    if(insertado.meta.changes===1)return responder({id:nuevo},201);
    if(igual.results.length)return error('duplicate',409);
    return error('full',409);
  }
  if(!formato(pet,'accion,id,rev')||!valido(id)||!Number.isSafeInteger(rev)||rev<1)return error('invalid');
  const pasos={
    propose:["estado IN ('private','returned')",'pending'],
    withdraw:["estado IN ('pending','shared')",'private'],
    approve:["estado='pending'",'shared'],
    reject:["estado IN ('pending','shared')",'returned'],
    delete:['1=1',null]
  };
  if(typeof accion!=='string'||!Object.hasOwn(pasos,accion))return error('invalid');
  const moderar=accion==='approve'||accion==='reject';
  if(moderar&&!admin)return denegar();
  const [previo,destino]=pasos[accion];
  const miembro=moderar?"autor<>? AND EXISTS (SELECT 1 FROM guild_members m WHERE m.ref=guild_books.autor AND m.estado='active')":'autor=?';
  const donde=`id=? AND rev=? AND ${miembro} AND ${previo} AND ${actor}`;
  const args=[id,rev,yo.ref,...cred];
  const resultado=destino?await sql('UPDATE guild_books SET estado=?,rev=rev+1,cambio=? WHERE '+donde,destino,ahora,...args).run():
    await sql('DELETE FROM guild_books WHERE '+donde,...args).run();
  return resultado.meta.changes===1?responder({ok:true}):conflicto();
}
