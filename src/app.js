// Timestamp: 2026-12-25 | Version: G1.4 | Author & Credits: https://www.alawise.es/1-s
(() => {
'use strict';
const {ui,cat:original,trad,esq,fuentes,img,recursos}=GUILD;
const $=s=>document.querySelector(s),esc=v=>String(v).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const raiz=$('#site'),archivo=!!img, base=archivo?'':new URL('.',document.currentScript.src).pathname;
const rutas={home:'',board:'tablon/',desk:'analista/',lib:'biblioteca/',academy:'academia/',fed:'federacion/',com:'comunidad/',charter:'carta/',downloads:'descargas/'};
if(!archivo)rutas.account='cuenta/';
const ruta=k=>archivo?'#/'+rutas[k]:base+rutas[k];
const actual=()=>{
  const dest=archivo?location.hash:location.pathname.replace(/index[.]html$/,'');
  return Object.keys(rutas).find(k=>ruta(k)===dest||ruta(k)===dest+'/')||'home';
};
let pag=actual(), temporal=false, aviso='',fallo=false;
const clave='fox-malapinta.guild.g1.'+(archivo?'offline':'web');
function leer(){try{return JSON.parse(localStorage.getItem(clave))||{}}catch{return {}}}
const prev=leer(), idiomas={es:'Castellano',ca:'Català',fr:'Français',en:'English'};
let lang=Object.hasOwn(idiomas,prev.lang)?prev.lang:'es', t=ui[lang];
let cat=Control.valido(prev.cat,esq)?prev.cat:original;
let fil={q:'',categoria:'',prioridadEditorial:'',estado:''};
let sel=prev.sel||'ECHO-DEMO-01', notas=prev.notas||{}, borr=prev.borr||{}, lab=!!prev.lab;
const fichas=()=>cat.avisos;
const activo=()=>fichas().find(a=>a.codigo===sel)||fichas()[0];
const llave=f=>f.codigo+'@'+f.revision;
const fecha=d=>new Intl.DateTimeFormat(lang,{day:'numeric',month:'short',year:'numeric',timeZone:'UTC'}).format(new Date(d+'T00:00:00Z'));
const valor=n=>new Intl.NumberFormat(lang).format(n);
function guardar(){
  try{localStorage.setItem(clave,JSON.stringify({lang,sel,cat,notas,borr,lab}));temporal=false}
  catch{temporal=true}
}
function ficha(f){
  const tr=trad[lang]?.[f.codigo];
  const base=original.avisos.find(a=>a.id===f.id);
  if(lang==='es')return {...f,idiomaTexto:'es'};
  if(!tr||tr.original!==f.id||tr.revisionOrigen!==f.revision||!Control.igual(base,f))return {...f,respaldo:true,idiomaTexto:'es'};
  return {...f,...tr,idiomaTexto:lang};
}
const ico={
  external:'<path d="M6 18 18 6M7 6h11v11"/>',
  git:'<circle cx="6" cy="5" r="2.4"/><circle cx="6" cy="19" r="2.4"/><circle cx="18" cy="5" r="2.4"/><path d="M6 7.5v9M18 7.5v1A5.5 5.5 0 0 1 12.5 14H11a5 5 0 0 0-4.3 2.6"/>',
  globe:'<circle cx="12" cy="12" r="9.5"/><ellipse cx="12" cy="12" rx="4.2" ry="9.5"/><path d="M2.5 12h19"/>',
  down:'<path d="m6 9 6 6 6-6"/>',
  menu:'<path d="M3 5h18M3 12h18M3 19h18"/>',
  close:'<path d="m5 5 14 14M19 5 5 19"/>',
  account:'<circle cx="12" cy="7" r="4"/><path d="M4.5 21v-2a7.5 6 0 0 1 15 0v2z"/>',
  board:'<rect x="4" y="5" width="16" height="16" rx="2"/><rect x="8" y="2" width="8" height="5" rx="1.5" fill="var(--button-bg)"/><path d="M8 11h8M8 15h8"/>',
  charter:'<path d="M18 16V5a2 2 0 0 1 4 0v3h-4M20 3H7a3 3 0 0 0-3 3v10m-2 0h13v2a2.5 2.5 0 0 0 5 0v-2h-2m-.5 4.5H5A3 3 0 0 1 2 18v-2M8 8h6m-6 4h6"/>',
  lib:'<path d="M12 6Q7 3 2 5v14q5-2 10 1 5-3 10-1V5Q17 3 12 6v14"/>',
  desk:'<circle cx="10" cy="10" r="7"/><path d="m15 15 6 6"/>',
  download:'<path d="M3 15v5h18v-5M12 3v12m-5-5 5 5 5-5"/>',
  upload:'<path d="M3 15v5h18v-5M12 15V3m-5 5 5-5 5 5"/>',
  save:'<path d="M4 3h12l5 5v13H3V3h1Zm3 18v-8h10v8M8 3v5h7V3"/>',
  reset:'<path d="M4 5v6h6M4 11a8.3 8.3 0 1 1 1 6"/>',
  check:'<path d="m4 12 5 5L20 6"/>'
};
const icon=k=>ico[k]?`<svg aria-hidden="true" viewBox="0 0 24 24" class="icon" stroke="currentColor" stroke-width="1.7" fill="none" stroke-linecap="round" stroke-linejoin="round">${ico[k]}</svg>`:'';
const link=(k,label=t[k],cls='',ico='',id='')=>`<a href="${ruta(k)}" data-page="${k}" class="${cls}" ${k==='account'?'title="'+t.account+'"':''} ${id?'data-id="'+id+'"':''} ${pag===k?'aria-current="page"':''}>${icon(ico)}${label}</a>`;
const btn=(accion,label,cl='btn',ic='',extra='')=>`<button type="button" class="${cl}" data-act="${accion}" ${extra}>${icon(ic)}${label}</button>`;
const recurso=(n,label,cl='btn')=>btn('recurso',label,cl,'download','data-res="'+n+'"');
const sello=()=>`<img src="${archivo?img.sello:base+'img/sello.webp'}" width="62" height="62" alt="">`;
const marca=()=>link('home',sello()+`<span>Fox Malapinta<small>IT Breach Intelligence Guild</small></span>`,'brand');
const dibujo=k=>`<span class="print ${k}" aria-hidden="true"></span>`;
const principales=['home','board','desk','lib'],otras=['academy','fed','com','charter','downloads'];
const miCuenta=()=>archivo?`<a class="btn red" href="https://fox-malapinta-guild.workspace-441958.chatgpt.site/cuenta/" target="_blank" rel="noopener noreferrer">${t.cuenta.online}</a>`:link('account',t.account,'btn red','account');
function cabecera(){
  return `<a href="#main" class="skip">${t.skip}</a><header class="top"><div class="wrap top-row">
    ${marca()}
    <nav class="wide" aria-label="${t.menu}">${principales.map(k=>link(k)).join('')}
      <details class="pop"><summary class="${otras.includes(pag)?'active':''}">${t.more}${icon('down')}</summary>
        <div>${otras.map(k=>link(k)).join('')}</div></details>
    </nav>
    <div class="switch">${archivo?'':link('account','<span>'+t.account+'</span>','cuenta-nav','account')}<details class="pop"><summary aria-label="${t.lang} · ${idiomas[lang]}">${icon('globe')}${lang.toUpperCase()}${icon('down')}</summary><div>
      ${Object.entries(idiomas).map(([k,v])=>btn('lang',v+(k===lang?icon('check'):''),'','','lang="'+k+'" data-lang="'+k+'" aria-pressed="'+(k===lang)+'"')).join('')}</div></details>
    <details class="pop phone"><summary aria-label="${t.menu}">${icon('menu')}</summary><div>${[...principales,...otras,...(archivo?[]:["account"])].map(k=>link(k)).join('')}</div></details></div>
    </div></header>`;
}
// Keep the Guild's source separate from the training projects.
const sede='https://fox-malapinta-guild.workspace-441958.chatgpt.site/';
const repo='https://github.com/1wise/fox.malapinta.es';
const fox='https://github.com/1wise/fox.t42.pro';
const laberinto='https://github.com/1wise/labyrinth.t42.pro';
const aula='https://www.alawise.es/1-s';
const foxZip=fox+'/raw/2adf4989184a49ef66a8b6d81018f321e3fd30bc/releases/fox-mama-office-1.2.2.zip';
const externo=(url,n,cl='')=>`<a href="${url}" target="_blank" rel="noopener noreferrer" class="${cl}">${n}${icon('external')}</a>`;
function pie(){
  return `<footer><div class="wrap"><div class="foot-top">${marca()}<nav aria-label="${t.menu}">${['charter','fed','com','lib'].map(k=>link(k)).join('')}</nav></div>
    <nav class="foot-links" aria-label="${t.foundations}">
      <div><h2>${link('downloads',t.downloads,'','download')}</h2>
        ${archivo?externo(sede+'descargas/',t.webGet):link('downloads','Fox Malapinta Guild · G1.4')}
        ${externo('https://fox.t42.pro/descargas.html','Fox · Mama Office')}</div>
      <div><h2>${icon('git')}${t.repository}</h2>
        ${externo(repo,'1wise/fox.malapinta.es','repo-name')}
        ${externo(repo+'/archive/refs/heads/main.zip',t.gitGet+' · ZIP')}</div>
      <div><h2>${icon('lib')}${t.training}</h2>
        ${link('academy',t.course)}
        ${externo('https://fox.t42.pro/',t.saga)}</div>
    </nav>
    <div class="foot-text"><span>${t.demo} ${t.privacy}</span><div>${externo(aula,'OpenMinds · 1wise')}<small>${archivo?t.local:t.proto} · 2026</small></div></div></div></footer>`;
}
function descargas(){
  return titulo('downloads',t.downloadLead,'lib')+`<div class="rows descargas">
    <article><h2>${t.local}</h2><div><p>${t.offlineP}</p>
      <div class="actions">${archivo?externo(sede+'descargas/',t.webGet,'btn red'):recurso('guild-offline.html','HTML · G1.4','btn red')}
      ${recurso('datos/catalogo.json',t.initial+' · JSON')}
      ${recurso('manifiesto.json','SHA-256','text')}</div></div></article>
    <article><h2>${t.repository}</h2><div><h3>${externo(repo,'1wise/fox.malapinta.es')}</h3><p>${t.gitInfo}</p>
      <div class="actions">${externo(repo+'/archive/refs/heads/main.zip',t.gitGet+' · ZIP','btn')}${externo(repo+'#readme','README','text')}</div>
      <p class="fine">${t.gitHow}</p><pre dir="ltr"><code>git clone https://github.com/1wise/fox.malapinta.es.git</code></pre></div></article>
    <article><h2>${t.training}</h2><div><p>${t.learnText}</p>
      <div class="actions">${link('academy',t.course,'btn','lib')}${externo(aula,'OpenMinds · 1wise','text')}</div>
      <div class="anexos">${externo(foxZip,t.projectZip+' · ZIP')}${externo(fox,'Git · 1wise/fox.t42.pro')}${externo(laberinto,'Git · 1wise/labyrinth.t42.pro')}</div>
    </div></article></div>`;
}
const titulo=(k,p='',img='')=>`<div class="intro"><div><h1>${t[k]}</h1>${p?`<p>${p}</p>`:''}</div>${img?dibujo(img):''}</div>`;
const sub=(h,p)=>`<section><h2>${h}</h2><p>${p}</p></section>`;
function portada(){
  const palabras=t.tag.split(' ');
  return `<section class="hero"><div class="vista"></div><div class="wrap"><div class="hero-copy">
    <h1>${palabras.map((p,i)=>`<span>${p}</span>`).join(' ')}</h1>
    <p>${t.lead}</p><div class="actions">${link('board',t.go,'btn red','board')}${link('charter',t.charter,'btn','charter')}</div>
    </div></div></section>
    <section class="wrap areas" aria-label="${t.areas}"><div class="tiles">${['board','desk','lib'].map(k=>link(k,`${dibujo(k)}<div><h2>${t[k]}</h2><p>${t[k+'Intro']}</p></div>`,'tile')).join('')}</div></section>
    <section class="wrap method"><div><p class="eyebrow">${t.method}</p><h2>${t.quote}</h2></div><div><p>${t.quoteP}</p>
    ${fichas().some(f=>f.codigo==='ECHO-DEMO-01')?link('desk',t.example,'text','desk','ECHO-DEMO-01'):link('academy',t.academy,'text','lib')}</div></section>`;
}
function carta(){
  return `<article class="column prose">${titulo('charter',t.mission)}
    <div class="prose-body">${sello()}<p>${t.m1}</p><blockquote>${t.quote}</blockquote><p>${t.m2}</p><p>${t.m3}</p></div>
    <div class="actions">${link('academy',t.method,'btn red','lib')}${link('com',t.com,'btn')}</div></article>`;
}
function academia(){
  return titulo('academy',t.academyLead,'lib')+`<div class="rows">${original.avisos.map((a,i)=>{
    const disponible=fichas().some(f=>f.id===a.id);
    return `<article><h2>${t.tag.split(' ')[i].replace(/[,.]/,'').replace(/^./,s=>s.toUpperCase())}</h2><div><p>${t.exercise.split(' · ')[i]}</p>
      ${disponible?link('desk',a.codigo+' · DEMO','text','desk',a.codigo):link('lib',t.rest,'text')}</div></article>`}).join('')}</div>`;
}
function comunidad(){
  return `<div class="column prose">${titulo('com')}${sub(t.cuenta.join,t.cuenta.intro)}${miCuenta()}${sub(t.conduct,t.conductP)}
    <section><h2>${t.roles}</h2><dl class="roles">${t.roleNames.split(' · ').map((n,i)=>`<dt>${n}</dt><dd>${t.roleDesc.split(' · ')[i]}</dd>`).join('')}</dl></section>
    ${sub(t.membership,t.membershipP)}${link('charter',t.charter,'btn','charter')}</div>`;
}
const alerta=()=>`<p class="msg${fallo?' error':''}" role="status">${temporal?t.temporary:aviso}</p>`;
const chip=(txt,c='')=>`<span class="chip ${c}">${txt}</span>`;
const meta=f=>`<div class="meta">${chip('DEMO','redtag')}<bdi>${f.codigo}</bdi><time datetime="${f.fecha}">${fecha(f.fecha)}</time></div>`;
function idioma(f){
  if(lang==='es')return '';
  return `<div class="translation">${f.respaldo?t.fallback:t.translated} · ${btn('ficha',t.original+' · '+t.revisionLabel+' '+valor(f.revision),'plain','','data-id="'+f.codigo+'"')}</div>`;
}
const descFicha=f=>btn('ficha',t.file,'btn','download','data-id="'+f.codigo+'"');
function filtro(k,n,l,all='all'){
  return `<label>${t[n]}<select data-fil="${k}"><option value="">${t[all]}</option>${l.map(v=>`<option value="${v}" ${v===fil[k]?'selected':''}>${t[v]}</option>`).join('')}</select>${icon('down')}</label>`;
}
function tablon(){
  return titulo('board',t.demo,'board')+`<div class="filters"><label>${t.find}<input type="search" data-fil="q" maxlength="120" value="${esc(fil.q)}" placeholder="${t.hint}">${icon('desk')}</label>
    ${filtro('categoria','theme',['acceso','cambio','mensajes'])}
    ${filtro('prioridadEditorial','priority',['baja','media','alta'],'any')}
    ${filtro('estado','state',['abierto','revision','cotejo'])}</div><div id="list">${lista()}</div>`;
}
function lista(){
  const res=Control.filtrar(fichas().map(ficha),fil);
  return `<div class="spread result"><strong aria-live="polite">${t.results} · ${valor(res.length)} / ${valor(fichas().length)}</strong>${btn('reset',t.reset,'text','reset')}</div>`+
    (res.length?res.map(f=>`<article class="record"><div>${meta(f)}
      <h2 lang="${f.idiomaTexto}">${link('desk',esc(f.titulo),'','',f.codigo)}</h2>
      <p lang="${f.idiomaTexto}">${esc(f.resumen)}</p><p><strong>${t.pending}.</strong> <span lang="${f.idiomaTexto}">${esc(f.pendiente)}</span></p>${idioma(f)}
      <div class="actions">${link('desk',t.inspect,'btn red','desk',f.codigo)}${descFicha(f)}</div></div>
      <dl class="specs">${[[t.origin,f.fuente],[t.theme,t[f.categoria]],[t.priority,t[f.prioridadEditorial]],[t.state,t[f.estado]]].map(([a,b])=>`<dt>${a}</dt><dd>${b}</dd>`).join('')}</dl></article>`).join(''):`<p class="box">${t.empty}</p>`);
}
function procedencia(f){
  if(f.fuente!=='SRC-A')return `<p><bdi>${f.fuente}</bdi> · ${t.single}</p>`;
  const g=Control.grafo(f,lab);
  return `<div class="graph"><h3 aria-live="polite">${g.raices===1?t.echo1:t.echo2}</h3>
    <div class="nodes"><div><b>SRC-A</b>${t.report}</div><div><b>PUB-B</b>${t.summary}</div><div><b>PUB-C</b>${t.translation}</div></div>
    <label class="toggle"><input type="checkbox" id="lab" ${lab?'checked':''}>${t.lab}</label>
    ${lab?`<div class="lab"><b>LAB-OBS-D</b><p>${t.labP}</p></div><p>${t.echoNote}</p>`:`<p>${t.quote}</p>`}</div>`;
}
function cuaderno(f){
  const k=llave(f),hist=notas[k]||[],txt=borr[k]??hist[0]?.conclusion??'';
  return `<section class="box notebook"><h2>${t.note}</h2><p>${t.private}</p>
    <label>${t.conclusion}<textarea maxlength="3000" id="nota" rows="7" dir="auto" placeholder="${t.prompt}">${esc(txt)}</textarea></label>
    <div class="actions">${btn('save',t.save,'btn red','save')}${btn('note',t.export,'btn','download')}</div>${alerta()}
    ${hist.length?`<details><summary>${t.hist} (${hist.length})</summary>${hist.map((h,i)=>`<div class="entry"><time>${new Date(h.fecha).toLocaleString(lang)}${h.laboratorio?' · LAB-OBS-D':''}</time>
      <p dir="auto">${esc(h.conclusion)}</p>${btn('recover',t.use,'text','','data-index="'+i+'"')}</div>`).join('')}</details>`:''}</section>`;
}
function mesa(){
  const f=ficha(activo());
  return `<div class="intro deskhead"><h1>${t.desk}</h1><label>${t.select}<select id="select">${fichas().map(a=>`<option value="${a.codigo}" ${a.id===f.id?'selected':''}>${a.codigo} · ${esc(ficha(a).titulo)}</option>`).join('')}</select>${icon('down')}</label></div>
    <div class="split"><article class="case">${meta(f)}<h2 lang="${f.idiomaTexto}">${esc(f.titulo)}</h2><p lang="${f.idiomaTexto}">${esc(f.resumen)}</p>${idioma(f)}
    <p class="fine">${t.demo}</p>
    <h2>${t.graph}</h2><div id="graph">${procedencia(f)}</div>
    <h2>${t.chron}</h2><ol class="timeline">${['inicio','medio','fin'].map(k=>`<li lang="${f.idiomaTexto}">${esc(f[k])}</li>`).join('')}</ol>
    <h2>${t.evidence}</h2>${['hecho','declaracion','observacion','contradiccion','pendiente','medida'].map(k=>`<h3>${t[k==='pendiente'?'pending':k]}</h3><p lang="${f.idiomaTexto}">${esc(f[k])}</p>`).join('')}
    <div class="actions">${descFicha(f)}${link('board',t.board,'btn','board')}</div>
    </article><aside>${cuaderno(f)}</aside></div>`;
}
// A translation belongs to its issuing body. Links open only on reader action.
function referencia(f){
  if(Array.isArray(f)){
    const [n,url]=f;
    return `<a class="source" href="${esc(url)}" target="_blank" rel="noopener noreferrer">${esc(n)}<span>${esc(url)}</span></a>`;
  }
  // Prefer the current reading language while preserving the original source key.
  const enlaces=lista=>[...lista].sort(([a],[b])=>Number(b===lang)-Number(a===lang)).map(([idi,n,url])=>
    `<a lang="${idi}" hreflang="${idi}" href="${esc(url)}" target="_blank" rel="noopener noreferrer"><span>${idi.toUpperCase()}</span>${esc(n)}</a>`).join('');
  return `<article class="agency" data-origin="${f.id}">
    <div class="languages">${enlaces(f.links)}</div><p>${t[f.desc]}</p>
    ${f.bulletins?`<div class="bulletins">${enlaces(f.bulletins)}</div><p class="fine">${t[f.note]}</p>`:''}
    </article>`;
}
function biblioteca(){
  return titulo('lib',t.libIntro,'lib')+`<div class="split"><div class="resources">
    <h2>${t.sources}</h2><p>${t.rights}</p>${Object.entries(fuentes).map(([k,fs])=>`<h3 id="ref-${k}">${t[k]}</h3>${fs.map(referencia).join('')}`).join('')}
    <h2>${t.resources}</h2><div class="actions">${link('charter',t.charter,'btn','charter')}${link('fed',t.integrity,'btn')}</div></div>
    <aside><section class="box"><h2>${t.io}</h2>
    <p class="meta">${chip('DEMO','redtag')} ${Control.igual(cat,original)?t.initial:t.loaded} · ${valor(fichas().length)}</p>
    <p>${t.license} ${t.ioHelp}</p><div class="actions">${btn('catalog',t.cat,'btn red','download')}${btn('import',t.import,'btn','upload')}
    <input hidden type="file" accept=".json,application/json" id="input-json">
    ${!Control.igual(cat,original)?btn('restore',t.rest,'text','reset'):''}</div>${alerta()}</section>
    <section class="box"><h2>${t.local}</h2><p>${t.offlineP}</p>${archivo?'':recurso('guild-offline.html',t.offline)}</section></aside></div>`;
}
function federacion(){
  return `<article class="column prose">${titulo('fed',t.fedLead)}<p>${t.fedP}</p>
    ${sub(t.integrity,t.sha)}<div class="actions">${recurso('manifiesto.json',t.manifest)}${recurso('esquemas/alerta.json',t.schema)}${recurso('esquemas/catalogo.json',t.catalogSchema)}</div>
    <h2>${t.guide}</h2><ol class="timeline">${[1,2,3].map(n=>`<li>${t['g'+n]}</li>`).join('')}</ol>
    <div class="actions">${recurso('datos/catalogo.json',t.initial,'btn red')}${link('lib',t.lib,'btn','lib')}</div></article>`;
}
const vistas={downloads:descargas,account:()=>`<div id="socios" class="socios"><p role="status">${t.cuenta.wait}</p></div>`,home:portada,board:tablon,desk:mesa,lib:biblioteca,com:comunidad,fed:federacion,charter:carta,academy:academia};
function pintar(){
  t=ui[lang];
  document.documentElement.lang=lang;
  document.documentElement.dir= /^(ar|he|fa|ur)(-|$)/i.test(lang)?'rtl':'ltr';
  document.title=(pag==='home'?'Fox Malapinta · IT Breach Intelligence Guild':t[pag]+' · Fox Malapinta');
  raiz.innerHTML=cabecera()+`<main id="main" tabindex="-1" class="${pag==='home'?'':'wrap inside'}">${vistas[pag]()}</main>`+pie();
  if(pag==='account')iniciarCuenta($('#socios'),{t,lang,icon,link,sello,esc});
}
function abrir(k,hist=true){
  if(hist&&pag!==k){
    if(archivo)location.hash=ruta(k);else history.pushState(null,'',ruta(k));
  }
  pag=k;aviso='';fallo=false;pintar();
  $('#main').focus({preventScroll:true}); window.scrollTo(0,0);
}
async function descargar(n,el){
  // Bundle resources for the standalone edition. Web downloads only read
  // a named static asset from this same site, with no user input attached.
  el.disabled=true;
  try{
    let data;
    if(archivo)data=recursos[n];
    else{
      const r=await fetch(base+n,{mode:'same-origin'});
      if(!r.ok)throw Error('resource');
      data=await r.text();
      if(n.endsWith('.json'))JSON.parse(data);
      else if(!data.includes('const GUILD='))throw Error('resource');
    }
    bajar(n.split('/').pop(),data);
  }catch{
    let err=document.createElement('p');err.className='error';err.role='alert';
    err.textContent=t.noDownload;el.after(err);
  }finally{el.disabled=false}
}
function bajar(nombre,obj){
  const a=document.createElement('a');
  a.href=URL.createObjectURL(new Blob([typeof obj==='string'?obj:JSON.stringify(obj,null,2)+'\n'],{type:nombre.endsWith('.html')?'text/html;charset=utf-8':'application/json'}));
  a.download=nombre;a.hidden=true;document.body.append(a);a.click();a.remove();
  setTimeout(()=>URL.revokeObjectURL(a.href),20000);
}
function mensaje(k,err=false){
  fallo=err;aviso=t[k];
  const n=$('.msg');if(!n)return;
  n.classList.toggle('error',err);n.textContent=temporal?t.temporary:aviso;
}
function registrar(n){
  const k=llave(activo());
  notas[k]=[n,...(notas[k]||[])].slice(0,10);
  borr[k]=n.conclusion;
  if(activo().fuente==='SRC-A')lab=n.laboratorio;
  guardar();
}
async function importar(file){
  if(!file)return;
  try{
    if(file.size>128000)throw Error('size');
    const r=Control.leer(await file.text(),cat,esq);
    if(r.nota){
      sel=fichas().find(a=>a.id===r.nota.id).codigo;registrar(r.nota);abrir('desk');
    } else {
      cat=r.cat;sel=r.id||activo().codigo;fil={q:''};guardar();pintar();
    }
    mensaje('ok');
  }catch{mensaje('bad',true)}
}
function cambiarIdioma(k){
  const abierto=$('.notebook details')?.open;
  lang=k;aviso='';guardar();pintar();
  if(abierto&&$('.notebook details'))$('.notebook details').open=true;
  $('.switch summary').focus({preventScroll:true});
}
raiz.addEventListener('click',ev=>{
  const el=ev.target.closest('[data-act],[data-page]');
  if(ev.target.closest('.skip')){ev.preventDefault();$('#main').focus();return}
  if(!el)return;
  if(el.dataset.page){
    if(ev.ctrlKey||ev.metaKey||ev.altKey||ev.shiftKey)return;
    ev.preventDefault();if(el.dataset.id){sel=el.dataset.id;guardar()}abrir(el.dataset.page);return;
  }
  const f=activo(),k=llave(f),d=el.dataset;
  switch(d.act){
    case 'lang':cambiarIdioma(d.lang);break;
    case 'reset':fil={q:''};pintar();$('[data-fil="q"]').focus({preventScroll:true});break;
    case 'ficha':bajar(d.id+'.json',fichas().find(x=>x.codigo===d.id));break;
    case 'catalog':bajar('fox-guild-catalogo.json',cat);break;
    case 'recurso':descargar(d.res,el);break;
    case 'import':$('#input-json').click();break;
    case 'restore':
      if(window.confirm(t.confirm)){cat=original;fil={q:''};guardar();pintar()}break;
    case 'save':case 'note':{
      const txt=$('#nota').value.trim();
      if(!txt){mensaje('blank',true);$('#nota').focus();break}
      const n={formato:'fox-guild.note.g1',id:f.id,revision:f.revision,fecha:new Date().toISOString(),conclusion:txt,laboratorio:f.fuente==='SRC-A'&&lab};
      if(d.act==='note')bajar(f.codigo+'-nota.json',n);
      else{registrar(n);$('aside').innerHTML=cuaderno(f);mensaje('saved');$('[data-act="save"]').focus({preventScroll:true})}
      break;
    }
    case 'recover':{
      const n=notas[k][Number(d.index)];borr[k]=n.conclusion;
      if(f.fuente==='SRC-A')lab=n.laboratorio;
      guardar();pintar();$('#nota').focus();break;
    }
  }
});
raiz.addEventListener('input',({target:el})=>{
  if(el.dataset.fil){fil[el.dataset.fil]=el.value;$('#list').innerHTML=lista()}
  if(el.id==='nota'){borr[llave(activo())]=el.value;guardar();aviso='';$('.msg').textContent=temporal?t.temporary:''}
});
raiz.addEventListener('change',({target:el})=>{
  if(el.id==='select'){sel=el.value;aviso='';guardar();pintar();$('#select').focus({preventScroll:true})}
  if(el.id==='lab'){lab=el.checked;guardar();$('#graph').innerHTML=procedencia(activo());$('#lab').focus({preventScroll:true})}
  if(el.id==='input-json'){const f=el.files[0];el.value='';importar(f)}
});
document.addEventListener('click',ev=>document.querySelectorAll('.pop[open]').forEach(p=>{if(!p.contains(ev.target))p.open=false}));
document.addEventListener('keydown',ev=>{
  if(ev.key==='Escape')document.querySelectorAll('.pop[open]').forEach(p=>{p.open=false;p.querySelector('summary').focus()});
});
window.addEventListener(archivo?'hashchange':'popstate',()=>{if(pag!==actual())abrir(actual(),false)});
pintar();
})();
