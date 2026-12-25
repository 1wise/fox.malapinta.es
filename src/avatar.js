// Timestamp: 2026-12-26 | Version: G1.9 | Author & Credits: https://www.alawise.es/1-s
'use strict';
// Use one validator in the browser, the uploader and the Worker. Rebuild in
// schema order so that whitespace and property order cannot change replay results.
const Avatar=(()=>{
  const max=128000,bytes=s=>new TextEncoder().encode(s).length;
  const exigir=(ok,ruta)=>{if(!ok)throw Error(ruta)};
  const texto=n=>s=>typeof s==='string'&&!!s&&s.trim()===s&&Array.from(s).length<=n
    &&!/[<>\u0000-\u001f\u007f-\u009f\u202a-\u202e\u2066-\u2069\ud800-\udfff]/u.test(s);
  const codigo=s=>typeof s==='string'&&/^AV-[A-Z0-9][A-Z0-9-]{2,44}$/.test(s);
  const fecha=s=>typeof s==='string'&&/^20\d\d-\d\d-\d\d$/.test(s)&&
    Number.isFinite(Date.parse(s))&&new Date(s).toISOString().slice(0,10)===s;
  // Never load a supplied URL. Keep only plain public HTTPS references,
  // without login information, ports, query strings or literal IP addresses.
  function enlace(s){
    if(!texto(900)(s)||!/^https:\/\/[A-Za-z0-9.-]+(?:\/[^\s<>?@\\]*)?$/.test(s))return false;
    try{
      const h=new URL(s).hostname;
      return h.length<=253&&/^[a-z]{2,63}$/.test(h.split('.').at(-1))&&h.includes('.')&&
        !/\.(local|localhost|internal|lan|invalid|test|example|home|onion)$/.test(h)&&
        h.split('.').every(x=>/^[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?$/.test(x));
    }catch{return false}
  }
  const fuente={titulo:texto(250),autor:texto(180),url:enlace,licencia:s=>s==='CC BY 4.0',
    urlLicencia:s=>s==='https://creativecommons.org/licenses/by/4.0/',prueba:enlace,
    cambios:texto(600),avisos:texto(800)};
  const campos={codigo,revision:n=>Number.isInteger(n)&&n>=1&&n<=999999,fecha,
    idioma:s=>['es','ca','fr','en'].includes(s),
    categoria:s=>['acceso','cambio','mensajes','linux','continuidad'].includes(s),
    titulo:texto(140),resumen:texto(1200),pendiente:texto(600),medida:texto(800),fuente:()=>true};
  function revisar(o,reglas,ruta){
    exigir(o&&typeof o==='object'&&!Array.isArray(o),ruta);
    const resultado={};
    for(const k of Object.keys(reglas)){
      exigir(Object.hasOwn(o,k)&&reglas[k](o[k]),ruta+'.'+k);
      resultado[k]=o[k];
    }
    exigir(Object.keys(o).length===Object.keys(reglas).length,ruta+'.*');
    return resultado;
  }
  function validar(o){
    const d=revisar(o,{formato:s=>s==='fox-guild.avatar.v1',lote:codigo,
      casos:a=>Array.isArray(a)&&a.length>=1&&a.length<=20},'$');
    const vistos=new Set();
    d.casos=d.casos.map((f,i)=>{
      const k='$.casos['+i+']',c=revisar(f,campos,k);
      exigir(!vistos.has(c.codigo),k+'.codigo');
      vistos.add(c.codigo);
      c.fuente=revisar(f.fuente,fuente,k+'.fuente');
      return c;
    });
    exigir(bytes(JSON.stringify(d))<=max,'128000 B');
    return d;
  }
  function leer(s){
    exigir(typeof s==='string'&&bytes(s)<=max,'128000 B');
    let d;
    try{d=JSON.parse(s)}catch{throw Error('JSON')}
    return validar(d);
  }
  return {validar,leer,codigo,max};
})();
if(typeof module!=='undefined')module.exports=Avatar;
