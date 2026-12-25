// Timestamp: 2026-12-25 | Version: G1.8 | Author & Credits: https://www.alawise.es/1-s
'use strict';
// Local portfolio entries are untrusted, even when they look like a verified export.
const Curriculum=(()=>{
  const clave='fox-malapinta.cv.1';
  function locales(){
    try{
      const a=JSON.parse(localStorage.getItem(clave)||'[]');
      if(!Array.isArray(a))throw Error();
      return a.map(r=>{
        if(!/^[a-f0-9-]{36}$/.test(r.id))throw Error();
        return {id:r.id,estado:'private',ficha:Ficha.validar(r.ficha)};
      });
    }catch{throw Error('storage')}
  }
  function escribir(lista){
    try{localStorage.setItem(clave,JSON.stringify(lista))}catch{throw Error('storage')}
  }
  function inicio(raiz,{t,lang,icon,esc,link,archivo,bajar,sede,pieza}){
    const u=t.oficio,c=t.cuenta;
    const $=s=>raiz.querySelector(s);
    const dic=(ids,nombres)=>Object.fromEntries(ids.map((id,i)=>[id,nombres.split(' · ')[i]]));
    const cargos=dic(Ficha.cargos,u.roles),areas=dic(Ficha.areas,u.areas);
    const piezas={'':u.none,...Object.fromEntries(Object.entries(Ficha.piezas).map(([k,[n]])=>[k,n]))};
    const boton=(k,label=u[k],cl='btn',ic='',extra='')=>`<button type="button" data-cv="${k}" class="${cl}" ${extra}>${icon(ic)}${label}</button>`;
    const ref=url=>`<a class="cv-url" href="${esc(url===Ficha.piezas.glibc[2]?'https://www.sourceware.org/glibc/sources.html':url)}" target="_blank" rel="noopener noreferrer nofollow ugc">${esc(url.replace(/^https:\/\//,''))}${icon('external')}</a>`;
    const fecha=s=>new Intl.DateTimeFormat(lang,{dateStyle:'medium',timeZone:'UTC'}).format(new Date(s));
    let ses={},vista='local',filas=[],ocupado=false,edicion=null;
    const activo=()=>ses.yo?.estado==='active';
    const cubierta=()=>!archivo&&!activo()?`<p class="fine">${u.guest} ${link('account',t.account,'text')}</p>`:'';
    const error=k=>Object.hasOwn(u,k)?u[k]:Object.hasOwn(c,k)?c[k]:c.unavailable;
    const marco=html=>{raiz.innerHTML=`<p id="cv-msg" role="status" tabindex="-1"></p>${html}`};
    function aviso(s,mal=false){
      const el=$('#cv-msg');if(!el)return;
      el.textContent=s;el.classList.toggle('error',mal);
      if(mal)el.focus();
    }
    async function api(pet){
      const url='/api/guild?view=cv&scope='+(vista==='review'?'review':'mine');
      const res=await fetch(url,{credentials:'same-origin',cache:'no-store',...(pet?{
        method:'POST',headers:{'Content-Type':'application/json','X-Guild':'1'},body:JSON.stringify(pet)}:{})});
      const r=await res.json();if(!res.ok)throw Error(r.error);return r;
    }
    async function actuar(fn){
      if(ocupado)return;
      ocupado=true;raiz.setAttribute('aria-busy','true');
      try{await fn()}catch(e){aviso(error(e.message),true)}
      finally{ocupado=false;raiz.removeAttribute('aria-busy')}
    }
    function barra(){
      const tabs=archivo?['local']:['local','mine',...(ses.admin?['review']:[])];
      return `<nav class="bandejas" aria-label="${t.cv}">${tabs.map(k=>boton('tab',u[k],'','',`aria-pressed="${k===vista}" data-tab="${k}"`)).join('')}</nav>`;
    }
    function controles(r){
      const b=(k,cl='text')=>boton(k,u[k],cl,'','data-id="'+r.id+'"');
      if(vista==='review')return b('approve','btn red')+b('return','btn');
      const propio=vista==='mine';
      return (r.estado!=='pending'?b('edit'):b('withdraw'))+
        (!propio&&activo()?b('copy'):'')+
        (propio&&r.ficha.pruebas&&['private','returned'].includes(r.estado)?b('propose','btn'):'')+
        b('delete','text riesgo');
    }
    function entrada(r){
      const f=r.ficha,estado=Ficha.estado(r);
      const row=(k,v)=>`<dt>${u[k]}</dt><dd>${v}</dd>`;
      return `<article class="aportacion">
        <div class="spread"><h3 dir="auto">${esc(f.nombre)}</h3><span class="sello-cv cv-${estado}">${u[estado]}</span></div>
        <p class="cv-meta">${r.alias?esc(r.alias)+' · ':''}${cargos[f.cargo]} · ${areas[f.area]} · ${fecha(f.inicio)} – ${f.fin?fecha(f.fin):u.ongoing}</p>
        <p class="cv-texto" dir="auto">${esc(f.aporte)}</p>
        <dl>${row('repo',ref(f.repo))}${f.fork?row('fork',ref(f.fork)):''}
        ${f.pieza?row('pieza',link('linux',piezas[f.pieza],'text').replace('data-page=',`data-componente="${f.pieza}" data-page=`)):''}
        ${f.pruebas?row('pruebas',f.pruebas.split('\n').map(ref).join('<br>')):''}</dl>
        <div class="actions">${controles(r)}</div></article>`;
    }
    const resumen=()=>{
      const n=Ficha.resumen(filas);
      return `<dl class="cv-totales">${[['projects',n.proyectos],['forks',n.forks],['verifiedCount',n.validados]].map(([k,v])=>`<div><dt>${u[k]}</dt><dd>${v}</dd></div>`).join('')}</dl>`;
    };
    function lateral(){
      return `<aside class="cv-ayuda"><div class="area"><header><h2>${icon('checklist')}${vista==='review'?u.review:u.entries}</h2></header>
        <p>${vista==='review'?u.reviewHelp:u.meaning}</p>
        ${vista==='review'?'':`<p>${vista==='local'?u.localHelp:u.mineHelp}</p>${cubierta()}`}
        ${archivo?`<a class="text" href="${sede}trayectoria/" target="_blank" rel="noopener noreferrer">${c.online}</a>`:''}</div>
        ${link('linux',t.linux,'text','tool')}</aside>`;
    }
    async function listar(msg=''){
      edicion=null;
      const bloqueada=vista!=='local'&&!activo(),revision=vista==='review';
      let falla='';
      try{filas=vista==='local'?locales():bloqueada?[]:(await api()).filas}
      catch(e){filas=[];falla=error(e.message)}
      const agregar=boton('add',u.add,'btn red','git');
      const cuerpo=bloqueada?`<div class="cv-vacio">${icon('account')}<h2>${t.libros.members}</h2><p>${ses.error?c.unavailable:u.guest}</p>${link('account',t.account,'btn red','account')}</div>`:
        falla?`<div class="cv-vacio">${boton('refresh',c.refresh,'btn','reset')}</div>`:
        `${revision?'':resumen()}${filas.length?
          `<div class="spread cv-cab"><h2>${revision?u.review:u.entries}</h2><div class="actions">${revision?boton('refresh',c.refresh,'text','reset'):boton('export',u.export,'text','download')+agregar}</div></div>${filas.map(entrada).join('')}`:
          `<div class="cv-vacio">${icon(revision?'checklist':'git')}<h2>${revision?u.nothing:u.empty}</h2>${revision?boton('refresh',c.refresh,'text','reset'):`<p>${u.start}</p>${agregar}`}</div>`}`;
      marco(`<div class="cv-grid"><section class="area cv-lista">${barra()}${cuerpo}</section>${lateral()}</div>`);
      if(falla||msg)aviso(falla||msg,!!falla);
    }
    function editar(reg=null,idPieza=''){
      edicion=reg;
      const ficha=reg?.ficha||{},plantilla=Ficha.piezas[idPieza];
      const f=reg?ficha:{nombre:plantilla?.[0]||'',repo:plantilla?.[2]||'',pieza:idPieza};
      const etiqueta=(k,opt)=>u[k]+(opt?` <span>(${u.optional})</span>`:'');
      const input=(k,tipo,largo,opt=false,ej='')=>`<label>${etiqueta(k,opt)}<input name="${k}" type="${tipo}" ${opt?'':'required'} maxlength="${largo}" value="${esc(f[k]||'')}" placeholder="${ej}"></label>`;
      const select=(k,dic)=>`<label>${u[k]}<select name="${k}">${Object.entries(dic).map(([val,n])=>`<option value="${val}" ${val===f[k]?'selected':''}>${n}</option>`).join('')}</select>${icon('down')}</label>`;
      const area=(k,opt=false)=>`<label>${etiqueta(k,opt)}<textarea name="${k}" dir="auto" maxlength="${opt?1800:1200}" ${opt?'':'required'} rows="3">${esc(f[k]||'')}</textarea></label>`;
      marco(`<div class="cv-grid"><section class="area"><header><h2>${icon('git')}${reg?u.edit:u.add}</h2>${boton('cancel',u.cancel,'text')}</header>
      <form class="cv-form" autocomplete="off">
      <div class="cv-par">${input('nombre','text',100)}${select('pieza',piezas)}</div>
      ${input('repo','url',400,false,'https://github.com/…')}${input('fork','url',400,true,'https://codeberg.org/…')}
      <p class="fine">${u.urlHelp}</p>
      <div class="cv-par">${select('cargo',cargos)}${select('area',areas)}</div>
      <div class="cv-par">${input('inicio','date',10)}${input('fin','date',10,true)}</div>
      ${area('aporte')}${area('pruebas',true)}<p class="fine">${u.proofHelp}</p>
      <div class="actions"><button class="btn red" type="submit">${icon('save')}${vista==='local'?u.save:u.store}</button>${boton('cancel',u.cancel,'text')}</div></form></section>${lateral()}</div>`);
      $('.cv-form input')?.focus({preventScroll:true});
    }
    function local(r,f){
      const anterior=locales();
      if(r&&!anterior.some(x=>x.id===r.id&&JSON.stringify(x.ficha)===JSON.stringify(r.ficha)))throw Error('stale');
      const resto=anterior.filter(x=>x.id!==r?.id);
      if(f){
        if(resto.some(x=>JSON.stringify(x.ficha)===JSON.stringify(f)))throw Error('duplicate');
        resto.unshift({id:r?.id||crypto.randomUUID(),ficha:f});
      }
      escribir(resto);
    }
    const claveFila=r=>({id:r.id,rev:r.rev});
    raiz.addEventListener('input',ev=>{if(ev.target.form)ev.target.form.dataset.dirty='1'});
    raiz.addEventListener('submit',ev=>{
      ev.preventDefault();
      actuar(async()=>{
        const f=Ficha.validar(Object.fromEntries(new FormData(ev.target)));
        if(edicion?.estado==='verified'&&!window.confirm(u.recheck))return;
        if(vista==='local')local(edicion,f);
        else await api(edicion?{accion:'edit',...claveFila(edicion),ficha:f}:{accion:'add',ficha:f});
        await listar(c.success);raiz.scrollIntoView({block:'start'});
      });
    });
    raiz.addEventListener('click',ev=>{
      const btn=ev.target.closest('[data-cv]');if(!btn)return;
      const {cv:k,id,tab}=btn.dataset;
      actuar(async()=>{
        const r=filas.find(x=>x.id===id);
        if(k==='tab'){vista=tab;await listar();$('[aria-pressed=true]')?.focus({preventScroll:true});return}
        if(k==='refresh'){await listar();return}
        if(k==='export'){bajar('Fox-CV-'+vista+'.json',Ficha.informe(filas));return}
        if(k==='cancel'){
          if($('.cv-form')?.dataset.dirty&&!window.confirm(t.libros.cancel))return;
          await listar();
        }else if(k==='add'||k==='edit')editar(r);
        else if(r){
          const ask=k==='propose'?u.reviewAsk:k==='delete'?u.erase:u[k]+' · '+u.confirm;
          if(!window.confirm(ask+'\n\n'+r.ficha.nombre))return;
          if(k==='copy'){await api({accion:'add',ficha:r.ficha});vista='mine'}
          else if(vista==='local'&&k==='delete')local(r,null);
          else await api({accion:k,...claveFila(r)});
          await listar(c.success);
        }
        raiz.scrollIntoView({block:'start'});
      });
    });
    marco(`<p>${c.wait}</p>`);
    actuar(async()=>{
      if(!archivo){
        try{ses=await (await fetch('/api/guild',{cache:'no-store',credentials:'same-origin'})).json()}
        catch{ses={error:true}}
      }
      if(activo())vista='mine';
      if(Object.hasOwn(Ficha.piezas,pieza))editar(null,pieza);
      else await listar();
    });
  }
  return {inicio};
})();
