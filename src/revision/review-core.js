// Fox Malapinta · revisión editorial local. No network or publication.
export const DISCIPLINES = ['datos','sistemas','monitorizacion','analisis_riesgos'];
export const STATES = ['pendiente','corregir','duplicado','listo'];
export const WORKSPACE = 'fox-guild.review-workspace.v1';
const kinds = ['alertas','mantenimiento'];
const allowedKind = k => kinds.includes(k);
const object = v => v !== null && typeof v === 'object' && !Array.isArray(v);
const text = (v,max=2000) => typeof v === 'string' ? v.trim().slice(0,max) : '';
const fold = v => String(v ?? '').normalize('NFD').replace(/[\u0300-\u036f]/g,'').toLowerCase().trim().replace(/\s+/g,' ');
const stable = v => Array.isArray(v) ? '['+v.map(stable).join(',')+']' :
  object(v) ? '{'+Object.keys(v).sort().map(k=>JSON.stringify(k)+':'+stable(v[k])).join(',')+'}' : JSON.stringify(v);
export const fingerprint = r => stable(r);
export const exactSignature = r => stable(Object.fromEntries(Object.entries(r).filter(([k])=>k!=='codigo')));
export const titleOf = r => text(r.titulo || r.nombre,300);
export function parseCatalog(raw) {
  if(!object(raw)) throw Error('El catálogo debe ser un objeto JSON.');
  const kind = Array.isArray(raw.avisos) && !Array.isArray(raw.piezas) ? 'alertas' :
      Array.isArray(raw.piezas) && !Array.isArray(raw.avisos) ? 'mantenimiento' : null;
  if(!kind) throw Error('No se reconoce un catálogo de avisos o piezas.');
  const list=raw[kind==='alertas'?'avisos':'piezas'];
  if(!list.length||list.length>2000) throw Error('El catálogo debe tener entre 1 y 2.000 registros.');
  const seen=new Set(), distribution=Object.fromEntries(DISCIPLINES.map(k=>[k,0]));
  for(const r of list){
    if(!object(r)||!new RegExp(kind==='alertas'?'^CRIT-[0-9]{3,8}$':'^LINUX-[0-9]{3,8}$').test(r.codigo||'')||!titleOf(r)||!DISCIPLINES.includes(r.disciplina))
      throw Error('Registro inválido: código, título o disciplina no reconocidos.');
    if(seen.has(r.codigo)) throw Error('Código repetido dentro del archivo: '+r.codigo);
    seen.add(r.codigo);distribution[r.disciplina]++;
  }
  if(raw.total!==undefined&&raw.total!==list.length) throw Error('El total declarado no coincide con los registros.');
  if(object(raw.distribucion)&&DISCIPLINES.some(k=>raw.distribucion[k]!==distribution[k]))
    throw Error('La distribución declarada no coincide con los registros.');
  return {kind,catalog:raw};
}
export const emptyWorkspace = ()=>({formato:WORKSPACE,catalogos:{},revisiones:{}});
export const keyOf=(kind,code)=>kind+':'+code;
export function listRecords(work){
  const rows=[];
  for(const kind of kinds){
    const raw=work.catalogos[kind];if(!raw)continue;
    for(const original of raw[kind==='alertas'?'avisos':'piezas']){
      const key=keyOf(kind,original.codigo),review=work.revisiones[key]||null;
      rows.push({key,kind,original,title:titleOf(original),review,
        status:review?.estado||'pendiente',group:[kind,original.disciplina,fold(titleOf(original))].join('|'),
        signature:exactSignature(original)});
    }
  }
  const groups=new Map(),exact=new Map();
  for(const r of rows){groups.set(r.group,(groups.get(r.group)||0)+1);const sig=r.kind+'|'+r.signature;exact.set(sig,(exact.get(sig)||0)+1);}
  return rows.map(r=>({...r,similar:groups.get(r.group),identical:exact.get(r.kind+'|'+r.signature)}));
}
export function putCatalog(work,raw) {
  const {kind,catalog}=parseCatalog(raw);
  const out={formato:WORKSPACE,catalogos:{...work.catalogos,[kind]:catalog},revisiones:{...work.revisiones}};
  const live=new Map(listRecords(out).map(r=>[r.key,r]));
  for(const [k,v] of Object.entries(out.revisiones)){
    const r=live.get(k);if(!r){delete out.revisiones[k];continue}
    if(v.fingerprint!==fingerprint(r.original))out.revisiones[k]={...v,estado:'pendiente',desactualizada:true};
  }
  return out;
}
export function getStats(rows){
  const groups=new Set(rows.map(x=>x.group)), exact=new Set(rows.map(x=>x.kind+'|'+x.signature));
  const status=Object.fromEntries(STATES.map(x=>[x,rows.filter(r=>r.status===x).length]));
  return {total:rows.length,groups:groups.size,exactDuplicates:rows.length-exact.size,status,
    alerts:rows.filter(r=>r.kind==='alertas').length,maintenance:rows.filter(r=>r.kind==='mantenimiento').length};
}
export function filterRecords(rows,filters={}){
  const q=fold(filters.q);
  return rows.filter(r=>(!filters.kind||r.kind===filters.kind)&&(!filters.branch||r.original.disciplina===filters.branch)
    &&(!filters.status||r.status===filters.status)&&(!filters.duplicates||r.similar>1)
    &&(!q||fold([r.original.codigo,r.title,r.original.disciplina,r.review?.titulo,r.review?.nota].join(' ')).includes(q)));
}
const validHttps=v=>{try{return new URL(v).protocol==='https:'}catch{return false}};
const allowedClassification=['simulado','documentado'];
export function validateReview(row,input,rows){
  const estado=STATES.includes(input.estado)?input.estado:'pendiente';
  const review={
    estado,clasificacion:allowedClassification.includes(input.clasificacion)?input.clasificacion:'',
    titulo:text(input.titulo,300),situacion:text(input.situacion,4000),evidencia:text(input.evidencia,4000),
    pregunta:text(input.pregunta,2000),medida:text(input.medida,4000),
    cruce:DISCIPLINES.includes(input.cruce)&&input.cruce!==row.original.disciplina?input.cruce:'',
    fuente:text(input.fuente,1000),fechaFuente:text(input.fechaFuente,10),licencia:text(input.licencia,300),licenciaVerificada:input.licenciaVerificada===true||input.licenciaVerificada==='on',
    nota:text(input.nota,4000),canonico:text(input.canonico,40),fingerprint:fingerprint(row.original),
    actualizado:new Date().toISOString(),desactualizada:false
  };
  if(estado==='duplicado'){
    const canonical=rows.find(r=>r.key===keyOf(row.kind,review.canonico)&&r.key!==row.key&&r.group===row.group);
    if(!canonical) throw Error('Selecciona otro código de la misma familia como ficha canónica.');
  }
  if(estado==='listo'){
    if(!review.clasificacion||!review.titulo||!review.situacion||!review.evidencia||!review.pregunta||!review.medida||!review.cruce)
      throw Error('Para segunda revisión: clasificación, título, situación, evidencia, pregunta, medida y cruce de rama son obligatorios.');
    if(review.clasificacion==='documentado'&&(!validHttps(review.fuente)||!/^\d{4}-\d\d-\d\d$/.test(review.fechaFuente)||!/^cc[ -]by[ -]4[.]0$/i.test(review.licencia)||!review.licenciaVerificada))
      throw Error('Para una ficha documentada lista se requiere fuente HTTPS, fecha y confirmación de licencia CC BY 4.0 de esa fuente concreta.');
  }
  return review;
}
export function saveReview(work,key,input){
  const rows=listRecords(work),row=rows.find(r=>r.key===key);
  if(!row)throw Error('Ficha no encontrada.');
  return {...work,revisiones:{...work.revisiones,[key]:validateReview(row,input,rows)}};
}
export function restoreWorkspace(raw){
  if(!object(raw)||raw.formato!==WORKSPACE||!object(raw.catalogos)||!object(raw.revisiones))throw Error('Formato de cuaderno no reconocido.');
  let w=emptyWorkspace();
  for(const k of kinds)if(raw.catalogos[k]){const p=parseCatalog(raw.catalogos[k]);if(p.kind!==k)throw Error('Tipo de catálogo incorrecto.');w=putCatalog(w,raw.catalogos[k]);}
  const rows=listRecords(w);
  for(const r of rows){
    const old=raw.revisiones[r.key];if(!object(old))continue;
    const outdated=old.fingerprint!==fingerprint(r.original)||old.desactualizada===true;
    const candidate={...old,estado:outdated?'pendiente':old.estado};
    try{const v=validateReview(r,candidate,rows);w.revisiones[r.key]={...v,desactualizada:outdated};}
    catch{w.revisiones[r.key]={...validateReview(r,{...candidate,estado:'pendiente'},rows),desactualizada:true};}
  }
  return w;
}
export function exportReady(work){
  const rows=listRecords(work).filter(r=>r.status==='listo'&&!r.review.desactualizada&&r.review.fingerprint===fingerprint(r.original));
  return {formato:'fox-guild.casos-en-segunda-revision.v1',publicado:false,fecha:new Date().toISOString(),
    total:rows.length,casos:rows.map(r=>{
      const v=r.review;
      return {codigo:r.original.codigo,coleccion:r.kind,disciplina:r.original.disciplina,titulo:v.titulo,
      clasificacion:v.clasificacion,situacion:v.situacion,evidencia:v.evidencia,pregunta:v.pregunta,
      medidaDefensiva:v.medida,cruceDisciplina:v.cruce,fuente:v.fuente||null,fechaFuente:v.fechaFuente||null,
      licencia:v.licencia||null,licenciaVerificada:v.licenciaVerificada,publicablePorRevision:v.clasificacion==='documentado'&&v.licenciaVerificada,notaEditorial:v.nota||null,estado:'segunda_revision',publicado:false};
    })};
}
