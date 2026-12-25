// Timestamp: 2026-12-25 | Version: G1.8 | Author & Credits: https://www.alawise.es/1-s
'use strict';
// Use the same rules offline and in the Worker. A link is evidence, never a credential.
const Ficha=(()=>{
  const piezas={
    xz:['XZ Utils / liblzma','https://tukaani.org/xz/','https://github.com/tukaani-project/xz'],
    kernel:['Linux','https://www.kernel.org/doc/html/latest/process/maintainers.html','https://github.com/torvalds/linux'],
    glibc:['glibc','https://sourceware.org/glibc/','https://sourceware.org/git/glibc.git'],
    systemd:['systemd','https://systemd.io/CONTRIBUTING/','https://github.com/systemd/systemd'],
    ssh:['OpenSSH Portable','https://www.openssh.org/portable.html','https://github.com/openssh/openssh-portable']
  };
  const cargos=['study','author','contributor','reviewer','maintainer','mentor','steward'];
  const areas=['systems','data','monitor','security','documentation','other'];
  const claves=['nombre','repo','fork','cargo','area','inicio','fin','aporte','pruebas','pieza'];
  const largo={nombre:100,repo:400,fork:400,cargo:20,area:20,inicio:10,fin:10,aporte:1200,pruebas:1800,pieza:12};
  function enlace(s,prueba=false){
    if(!s)return '';
    if(!/^https:\/\/[a-z0-9.-]+\/[a-z0-9_./~-]+(?:#[\w.-]+)?$/i.test(s)||s.length>400)throw Error('badUrl');
    if(/\/\.\.?(?:\/|$)/.test(s))throw Error('badUrl');
    const url=new URL(s);
    if(!['github.com','gitlab.com','codeberg.org','salsa.debian.org','sourceware.org','git.kernel.org'].includes(url.hostname)
      ||/\/\.\.?(?:\/|$)|\/\//.test(url.pathname)||url.pathname.split('/').filter(Boolean).length<2)throw Error('badUrl');
    if(!prueba){
      if(url.hash||(['github.com','codeberg.org'].includes(url.hostname)&&url.pathname.split('/').filter(Boolean).length!==2)
        ||url.pathname.includes('/-/'))throw Error('badUrl');
      url.pathname=url.pathname.replace(/\/$/,'');
      if(!['git.kernel.org','sourceware.org'].includes(url.hostname))url.pathname=url.pathname.replace(/\.git$/i,'');
    }else if(['github.com','codeberg.org','gitlab.com','salsa.debian.org'].includes(url.hostname)&&
      url.pathname.split('/').filter(Boolean).length<3){
      throw Error('badEvidence');
    }
    return url.href;
  }
  function fecha(s){
    return /^(19|20)\d\d-\d\d-\d\d$/.test(s)&&Number.isFinite(Date.parse(s))&&new Date(s).toISOString().startsWith(s);
  }
  function validar(d){
    if(!d||typeof d!=='object'||Array.isArray(d)||Object.keys(d).length!==claves.length)throw Error('badForm');
    const f={};
    for(const k of claves){
      if(typeof d[k]!=='string'||d[k].length>largo[k]||/[\x00-\x08\x0b-\x1f\x7f\u202a-\u202e\u2066-\u2069]/.test(d[k]))throw Error('badForm');
      f[k]=d[k].trim().normalize('NFC');
    }
    if(!f.nombre||f.nombre.includes('\n')||!f.aporte||!areas.includes(f.area)||!cargos.includes(f.cargo)||
      (f.pieza&&!Object.hasOwn(piezas,f.pieza)))throw Error('badForm');
    if(!fecha(f.inicio)||f.fin&&(!fecha(f.fin)||f.fin<f.inicio))throw Error('badDates');
    f.repo=enlace(f.repo);f.fork=enlace(f.fork);
    if(!f.repo||f.fork&&f.repo.toLowerCase()===f.fork.toLowerCase())throw Error('badFork');
    const refs=[...new Set(f.pruebas.split('\n').map(x=>enlace(x.trim(),true)).filter(Boolean))];
    const canon=x=>x.split('#')[0].replace(/\/$/,'').replace(/\.git$/i,'').toLowerCase();
    if(refs.length>5||refs.some(x=>[canon(f.repo),canon(f.fork)].includes(canon(x))))throw Error('badEvidence');
    f.pruebas=refs.join('\n');
    return f;
  }
  const estado=r=>r.estado==='private'?(r.ficha.pruebas?'documented':'declared'):r.estado;
  const resumen=filas=>({proyectos:new Set(filas.map(r=>r.ficha.repo)).size,
    forks:new Set(filas.map(r=>r.ficha.fork).filter(Boolean)).size,validados:filas.filter(r=>r.estado==='verified').length});
  function informe(filas){
    return {formato:'fox-guild.cv.v1',fecha:new Date().toISOString(),...resumen(filas),
      entradas:filas.map(r=>({...validar(r.ficha),estado:estado(r),revision:r.revision||null}))};
  }
  return {piezas,cargos,areas,claves,validar,estado,resumen,informe};
})();
if(typeof module!=='undefined')module.exports=Ficha;
