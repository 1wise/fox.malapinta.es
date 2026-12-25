// Timestamp: 2026-12-25 | Version: G1.8 | Author & Credits: https://www.alawise.es/1-s
'use strict';
// Only mount in the online edition. Keep account state out of the notebook,
// local storage, public downloads and navigation history.
function iniciarCuenta(raiz,{t,lang,icon,link,sello,esc}){
  const c=t.cuenta,estados=['pending','active','suspended','rejected'];
  const roles=['apprentice','analyst','reviewer','admin','owner'];
  const nombres=[...t.roleNames.split(' · ').slice(1),c.owner];
  const nombre=k=>nombres[roles.indexOf(k)]||'';
  let ses={},vista='profile',pag=0,datos={},filtro={},espera=false;
  const $=s=>raiz.querySelector(s);
  const fecha=(v,h=false)=>new Intl.DateTimeFormat(lang,h?{dateStyle:'medium',timeStyle:'short'}:{dateStyle:'medium'}).format(new Date(v));
  const boton=(k,txt=c[k],cl='btn',extra='')=>`<button type="button" class="${cl}" data-socio="${k}" ${extra}>${txt}</button>`;
  const estado=u=>`<span class="situacion s-${u.estado}">${c[u.estado]}</span>`;
  const marca=u=>u.honor?`<span class="honor">✦ ${c.honor}</span>`:'';
  const ficha=u=>`<span class="referencia">${esc(u.ref.slice(0,8))}</span>`;
  const opcion=(k,v,sel)=>`<option value="${k}" ${k===sel?'selected':''}>${v}</option>`;
  const rolesSel=(sel,lista=roles)=>lista.map(r=>opcion(r,nombre(r),sel)).join('');
  const signIn=`<a class="btn red" href="/signin-with-chatgpt?return_to=%2Fcuenta%2F" target="_top">${icon('account')}${c.signIn}</a>`;
  const signOut=`<a class="text" href="/signout-with-chatgpt?return_to=%2F" target="_top">${c.signOut}</a>`;
  const titulo=(txt,desc='')=>`<div class="intro"><div><h1>${txt}</h1>${desc?`<p>${desc}</p>`:''}</div>${ses.auth?signOut:''}</div>`;
  const lateral=()=>`<aside class="privacidad">${sello()}<h2>${c.dataTitle}</h2><p>${c.data}</p>${link('cv',t.cv,'text','git')}<br>${link('books',t.libros.title,'text','books')}<br>${link('com',t.conduct,'text','charter')}</aside>`;
  const aliasForm=u=>`<form data-form="${u?'rename':'apply'}">
    <label>${c.alias}<input name="alias" autocomplete="off" required minlength="3" maxlength="28" value="${esc(u?.alias||'')}" aria-describedby="alias-tip" spellcheck="false"></label>
    <p id="alias-tip">${c.aliasHint}</p>
    ${u?'':`<label class="toggle"><input type="checkbox" required name="acepta">${c.accept}</label>`}
    <button class="btn red" type="submit">${u?c.rename:c.apply}</button></form>`;
  function acceso(){
    let cuerpo;
    if(!ses.auth)cuerpo=`<p>${c.intro}</p><div class="acciones">${signIn}${link('lib',t.lib,'text','lib')}</div>`;
    else if(ses.activar)cuerpo=`<p>${c.ownerText}</p>${boton('activate',c.activate,'btn red')}`;
    else cuerpo=aliasForm();
    return `<div class="cuenta-grid"><section class="ingreso"><h2>${ses.activar?c.owner:c.join}</h2>${cuerpo}${ses.activar?'':`<p class="nota-ingreso">${c.process}</p>`}</section>${lateral()}</div>`;
  }
  function perfil(){
    const u=ses.yo;
    if(!u)return acceso();
    return `<div class="cuenta-grid"><section class="perfil">
      <div class="linea-alias"><h2>${esc(u.alias)}</h2>${estado(u)}${marca(u)}</div>
      <p>${c[u.estado+'Text']}</p>
      <dl class="roles"><dt>${c.position}</dt><dd>${nombre(u.rol)}</dd>
        <dt>${c.since}</dt><dd>${fecha(u.alta)}</dd><dt>${c.reference}</dt><dd>${ficha(u)}</dd></dl>
      ${u.estado==='active'?link('cv',t.cv,'btn red','git'):''}${u.estado!=='suspended'?`<details><summary>${c.alias}</summary>${aliasForm(u)}</details>`:''}
      <div class="acciones">${boton('export',icon('download')+c.exportProfile,'text')}
        ${u.rol!=='owner'&&u.estado!=='suspended'?boton('leave',u.estado==='pending'?c.withdraw:c.leave,'text riesgo'):''}</div>
      </section>${lateral()}</div>`;
  }
  function opciones(u){
    if(u.ref===ses.yo.ref||u.rol==='owner'||(u.rol==='admin'&&!ses.dueno))return '';
    let acc='';
    if(u.estado==='active'){
      acc=`<label>${c.position}<select name="rol">${rolesSel(u.rol,roles.slice(0,ses.dueno?4:3))}</select>${icon('down')}</label>${boton('role')}${boton(u.honor?'revoke':'award')}${boton('suspend')}`;
    }
    if(u.estado==='pending')acc=boton('approve',c.approve,'btn red')+boton('reject');
    if(u.estado==='rejected')acc=boton('reopen');
    if(u.estado==='suspended')acc=boton('restore');
    return `<details><summary>${c.manage} ${icon('down')}</summary><div class="acciones">${acc}${boton('remove',c.remove,'text riesgo')}</div></details>`;
  }
  function paginas(){
    return `<div class="acciones paginas">${pag?boton('prev'):''}${datos.mas?boton('next'):''}</div>`;
  }
  function lista(){
    return `<p>${c.adminHelp}</p>
      <div class="totales">${estados.map(k=>boton('state',`<strong>${datos.totales[k]||0}</strong>${c[k]}`,'cifra',`data-state="${k}" aria-pressed="${filtro.estado===k}"`)).join('')}</div>
      <form class="buscar-socios" data-form="filter">
        <label>${c.query}<input type="search" name="q" maxlength="64" autocomplete="off" value="${esc(filtro.q||'')}">${icon('desk')}</label>
        <label>${c.state}<select name="estado">${opcion('',c.all,'')+estados.map(k=>opcion(k,c[k],filtro.estado)).join('')}</select>${icon('down')}</label>
        <label>${c.position}<select name="rol">${opcion('',c.all,'')+rolesSel(filtro.rol)}</select>${icon('down')}</label>
        <button class="btn red" type="submit">${c.filter}</button>${boton('clear',c.clear,'text')}
      </form>
      <h2 class="cuenta-total">${c.results} · ${datos.total}</h2>
      ${datos.filas.map(u=>`<article class="socio" data-ref="${esc(u.ref)}"><div class="socio-fila"><div><h3>${esc(u.alias)}</h3>${ficha(u)}</div>
      <div>${nombre(u.rol)}${marca(u)}</div>${estado(u)}<time>${fecha(u.alta)}</time></div>${opciones(u)}</article>`).join('')||`<p>${c.nothing}</p>`}${paginas()}`;
  }
  function registro(){
    const id=(alias,ref)=>`${esc(alias||c.deleted)} ${ficha({ref})}`;
    return `<p>${c.hintLog}</p><ol class="registro">${datos.filas.map(r=>`<li><time>${fecha(r.fecha,true)}</time>
      <strong>${esc(c[r.accion]||r.accion)}${r.dato?' · '+nombre(r.dato):''}</strong>
      <span>${id(r.por,r.autor)} → ${id(r.para,r.destino)}</span></li>`).join('')||`<li>${c.nothing}</li>`}</ol>${paginas()}`;
  }
  const barra=()=>`<div class="cuenta-barra">${(ses.admin?['profile','list','log']:[]).map(k=>boton('tab',c[k],'pestana',`data-tab="${k}" aria-pressed="${vista===k}"`)).join('')}
    ${boton('refresh',icon('reset')+c.refresh,'text')}</div>`;
  function mensaje(k,fallo=false){
    const el=$('.aviso-cuenta');
    if(!el)return;
    el.textContent=c[k]||c.unavailable;el.classList.toggle('riesgo',fallo);
    el.scrollIntoView({block:'nearest'});
  }
  async function api(url,pet){
    const res=await fetch('/api/guild'+url,{cache:'no-store',credentials:'same-origin',
      ...(pet?{method:'POST',headers:{'Content-Type':'application/json','X-Guild':'1'},body:JSON.stringify(pet)}:{})});
    const info=await res.json();
    if(!res.ok)throw new Error(info.error);
    return info;
  }
  async function cargar(aviso='',fallo=false){
    espera=true;raiz.setAttribute('aria-busy','true');
    try{
      ses=await api('');
      if(!ses.admin)vista='profile';
      if(vista!=='profile'){
        datos=await api('?'+new URLSearchParams({view:vista,p:pag,...(vista==='list'?filtro:{})}));
        if(!datos.filas.length&&pag){pag--;return await cargar(aviso,fallo)}
      }
      raiz.innerHTML=titulo(t.account)+(ses.yo?barra():'')+`<p class="aviso-cuenta" role="status"></p>`+
        (vista==='list'?lista():vista==='log'?registro():perfil());
      if(aviso)mensaje(aviso,fallo);
    }catch{
      raiz.innerHTML=titulo(t.account)+`<p role="alert">${c.unavailable}</p><div class="acciones">${boton('refresh')}${link('lib',t.lib,'text')}</div>`;
    }finally{espera=false;raiz.removeAttribute('aria-busy')}
  }
  async function enviar(pet){
    espera=true;raiz.setAttribute('aria-busy','true');
    try{
      await api('',pet);
      if(pet.accion==='activate')vista='list';
      await cargar('success');
    }catch(err){
      if(['denied','stale','login'].includes(err.message))await cargar(err.message,true);
      else mensaje(err.message,true);
    }finally{espera=false;raiz.removeAttribute('aria-busy')}
  }
  raiz.addEventListener('submit',ev=>{
    ev.preventDefault();if(espera)return;
    const form=ev.target,accion=form.dataset.form,val=new FormData(form);
    if(accion==='filter'){pag=0;filtro=Object.fromEntries(val);cargar();return}
    enviar({accion,alias:val.get('alias'),acepta:val.has('acepta'),ref:ses.yo?.ref,rev:ses.yo?.rev});
  });
  raiz.addEventListener('click',ev=>{
    const el=ev.target.closest('[data-socio]');if(!el||espera)return;
    const d=el.dataset,k=d.socio;
    if(k==='refresh'){cargar();return}
    if(k==='tab'){vista=d.tab;pag=0;cargar();return}
    if(k==='state'||k==='clear'){pag=0;filtro=k==='clear'?{}:{estado:d.state};cargar();return}
    if(k==='prev'||k==='next'){pag+=k==='next'?1:-1;cargar();return}
    if(k==='activate'){enviar({accion:k});return}
    if(k==='export'){
      const a=document.createElement('a');
      a.href=URL.createObjectURL(new Blob([JSON.stringify(ses.yo,null,2)],{type:'application/json'}));
      a.download='fox-malapinta-perfil.json';a.click();setTimeout(()=>URL.revokeObjectURL(a.href),2000);return;
    }
    const fila=el.closest('[data-ref]');
    const u=fila?datos.filas.find(r=>r.ref===fila.dataset.ref):ses.yo;
    const rol=k==='role'?fila.querySelector('[name=rol]').value:undefined;
    if(rol&&rol===u.rol)return;
    const borrar=['leave','remove'].includes(k);
    if(window.confirm([c.confirm,el.textContent+' · '+u.alias+(rol?' → '+nombre(rol):''),borrar?c.erase:''].filter(Boolean).join('\n\n')))
      enviar({accion:k,ref:u.ref,rev:u.rev,rol});
  });
  cargar();
}
// Reload a restored account tab after the gateway session may have changed.
window.addEventListener('pageshow',e=>{if(e.persisted&&document.querySelector('#socios,#cv'))location.reload()});
window.addEventListener('pagehide',()=>document.querySelector('#socios,#cv')?.replaceChildren());
