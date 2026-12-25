// Timestamp: 2026-12-25 | Version: G1.0 | Author & Credits: https://www.alawise.es/1-s
'use strict';
const Control = (() => {
  // Only the schema vocabulary shipped with G1 is accepted. Never run an
  // expression, resolve a URL or load a schema from an imported document.
  const igual = (a,b) => {
    if(a===b) return true;
    if(!a||!b||typeof a!=='object'||typeof b!=='object'||Array.isArray(a)!==Array.isArray(b))return false;
    return Object.keys(a).length===Object.keys(b).length &&
      Object.keys(a).every(k=>Object.hasOwn(b,k)&&igual(a[k],b[k]));
  };
  function valido(a,s) {
    if('const' in s)return igual(a,s.const);
    if(s.oneOf)return s.oneOf.filter(o=>valido(a,o)).length===1;
    if(s.type==='integer')return Number.isSafeInteger(a)&&a>=s.minimum&&a<=s.maximum;
    if(s.type==='string')return typeof a==='string' && a.length<=s.maxLength &&
      a.length>=s.minLength && !/[<>\x00-\x1f]/.test(a) && !!a.trim();
    if(s.type==='array')return Array.isArray(a) && a.length>=s.minItems && a.length<=s.maxItems &&
      a.every(e=>valido(e,s.items)) && new Set(a.map(e=>e.codigo)).size===a.length;
    if(s.type==='object')return a!==null && !Array.isArray(a) && typeof a==='object' &&
      Object.keys(a).length===s.required.length &&
      s.required.every(k=>Object.hasOwn(a,k)&&valido(a[k],s.properties[k]));
    return false;
  }
  function nota(a,cat) {
    const f=cat.avisos.find(x=>x.id===a?.id && x.revision===a?.revision);
    return !!f && Object.keys(a).sort().join(',')==='conclusion,fecha,formato,id,laboratorio,revision' &&
      a.formato==='fox-guild.note.g1' && typeof a.conclusion==='string' && !!a.conclusion.trim() &&
      a.conclusion.length<=3000 && typeof a.laboratorio==='boolean' && (!a.laboratorio||f.fuente==='SRC-A') &&
      typeof a.fecha==='string' && Number.isFinite(Date.parse(a.fecha)) && new Date(a.fecha).toISOString()===a.fecha;
  }
  // Build a replacement in memory. The caller commits only after full validation.
  function leer(txt,cat,esq) {
    if(new TextEncoder().encode(txt).length>128000)throw Error('size');
    const d=JSON.parse(txt);
    if(nota(d,cat))return {nota:d};
    if(valido(d,esq))return {cat:d};
    if(valido(d,esq.properties.avisos.items)) {
      const avisos=[...cat.avisos], i=avisos.findIndex(f=>f.id===d.id);
      if(i===-1)avisos.push(d); else avisos[i]=d;
      const nuevo={...cat,avisos};
      if(valido(nuevo,esq))return {cat:nuevo,id:d.codigo};
    }
    throw Error('schema');
  }
  const normal=s=>s.normalize('NFD').replace(/\p{M}/gu,'').toLowerCase().trim();
  function filtrar(lista,fil){
    return lista.filter(a=>['categoria','prioridadEditorial','estado'].every(k=>!fil[k]||a[k]===fil[k])&&
      normal([a.codigo,a.titulo,a.resumen,a.pendiente,a.fuente,...a.procedencia.map(x=>x.id)].join(' ')).includes(normal(fil.q)));
  }
  function grafo(f,lab){
    const nodos=[...f.procedencia];
    if(lab&&f.fuente==='SRC-A')nodos.push({id:'LAB-OBS-D',tipo:'observacion',de:null});
    return {nodos,raices:nodos.filter(n=>!n.de).length,menciones:nodos.filter(n=>n.de).length};
  }
  return {valido,nota,igual,leer,filtrar,grafo};
})();
if(typeof module!=='undefined')module.exports=Control;
