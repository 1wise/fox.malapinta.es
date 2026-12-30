// Timestamp: 2026-12-26 | Version: G1.10 | Author & Credits: https://www.alawise.es/1-s
(() => {
'use strict';
const {ui,cat:original,trad,esq,fuentes,img,recursos}=GUILD;
const $=s=>document.querySelector(s),esc=v=>String(v).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const raiz=$('#site'),archivo=!!img, base=archivo?'':new URL('.',document.currentScript.src).pathname;
const rutas={home:'',board:'tablon/',desk:'analista/',lib:'biblioteca/',books:'libros/',linux:'linux/',cv:'trayectoria/',alerts:'alertas/',maintenance:'mantenimiento/',avatar:'avatar/',academy:'academia/',fed:'federacion/',com:'comunidad/',charter:'carta/',downloads:'descargas/'};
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
let piezaNueva='';
const ico={
  tool:'<path d="M14 6a5 5 0 0 0-1 5L4 19a1.8 1.8 0 0 0 2.5 2.5l8.5-9a5 5 0 0 0 6.3-6.3l-3.6 3.6-3.4-3.4 3.6-3.6A5 5 0 0 0 14 6Z"/>',
  grid:'<rect x="3" y="3" width="7" height="7" rx="1.4"/><rect x="14" y="3" width="7" height="7" rx="1.4"/><rect x="3" y="14" width="7" height="7" rx="1.4"/><rect x="14" y="14" width="7" height="7" rx="1.4"/>',
  people:'<circle cx="9" cy="8" r="3.5"/><path d="M2 20v-1a6 5 0 0 1 6-5h2a6 5 0 0 1 6 5v1m0-15a3 3 0 0 1 0 6m2 3c2.5.6 4 2.3 4 5v1"/>',
  checklist:'<rect x="3" y="3" width="18" height="18" rx="4"/><path d="m7.5 12 3 3 6-6"/>',
  books:'<path d="M4 5h4v15H4zM10 3h4v17h-4zM16 6l3-1 3 14-3 1z"/>',
  shelf:'<path d="M4 4v16M8 4v16M12 4v16m3-15 5 14"/>',
  bell:'<path d="M5 10a7 7 0 0 1 14 0c0 5 2 5 2 7H3c0-2 2-2 2-7m5 10a2.5 2.5 0 0 0 4 0"/>',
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
const zorro=`<svg class="fox" aria-hidden="true" viewBox="0 0 52 50">
  <path fill="#ff4c63" d="M2 1l16 10 8-2 8 2L50 1l-4 23 4 8-12 4-12 12-12-12-12-4 4-8z"/>
  <path fill="#ce2245" d="M2 1l16 10 8 26 8-26L50 1 37 22l-11 19-11-19z"/>
  <path fill="#0a1019" d="M7 9l10 8-6 4zm38 0-10 8 6 4zM7 28l11-2 8 12 8-12 11 2-11 6-8 9-8-9z"/>
  <path fill="#ffe1d7" d="M10 29l8 .2 3 4.4zm32 0-8 .2-3 4.4z"/>
  <path fill="#ff5367" d="M21 34h10l-5 5z"/></svg>`;
const marca=()=>link('home',zorro+`<span>Fox Malapinta<small>IT Breach Intelligence Guild</small></span>`,'brand');
const dibujo=k=>icon(k);
const revisionLink=()=>GUILD.revisionLocal?`<a href="${base}catalogo-top144/">Catálogo Top144 · Avatar</a><a href="${base}revision/">Mesa editorial</a>`:'';
const principales=['home','board','desk','lib','books'],otras=['alerts','maintenance','avatar','linux','cv','academy','fed','com','charter','downloads'];
const miCuenta=()=>archivo?`<a class="btn red" href="https://fox-malapinta-guild.workspace-441958.chatgpt.site/cuenta/" target="_blank" rel="noopener noreferrer">${t.cuenta.online}</a>`:link('account',t.account,'btn red','account');
function cabecera(){
  return `<a href="#main" class="skip">${t.skip}</a><header class="top"><div class="wrap top-row">
    ${marca()}
    <nav class="wide" aria-label="${t.menu}">${principales.map(k=>link(k,t[k],'',k==='home'?'grid':k)).join('')}
      <details class="pop"><summary class="${otras.includes(pag)?'active':''}">${t.more}${icon('down')}</summary>
        <div>${otras.map(k=>link(k)).join('')}${revisionLink()}</div></details>
    </nav>
    <div class="switch">${archivo?'':link('account','<span>'+t.account+'</span>','cuenta-nav','account')}<details class="pop"><summary aria-label="${t.lang} · ${idiomas[lang]}">${icon('globe')}${lang.toUpperCase()}${icon('down')}</summary><div>
      ${Object.entries(idiomas).map(([k,v])=>btn('lang',v+(k===lang?icon('check'):''),'','','lang="'+k+'" data-lang="'+k+'" aria-pressed="'+(k===lang)+'"')).join('')}</div></details>
    <details class="pop phone"><summary aria-label="${t.menu}">${icon('menu')}</summary><div>${[...principales,...otras,...(archivo?[]:["account"])].map(k=>link(k)).join('')}${revisionLink()}</div></details></div>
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
        ${archivo?externo(sede+'descargas/',t.webGet):link('downloads','Fox Malapinta Guild · G1.10')}
        ${externo('https://fox.t42.pro/descargas.html','Fox · Mama Office')}</div>
      <div><h2>${icon('git')}${t.repository}</h2>
        ${externo(repo,'1wise/fox.malapinta.es','repo-name')}
        ${externo(repo+'/archive/refs/heads/main.zip',t.gitGet+' · ZIP')}</div>
      <div><h2>${icon('lib')}${t.training}</h2>
        ${link('academy',t.course)}${link('linux',t.linux)}
        ${externo('https://fox.t42.pro/',t.saga)}</div>
    </nav>
    <div class="foot-text"><span>${t.demo} ${t.privacy}</span><div>${externo(aula,'OpenMinds · 1wise')}<small>${archivo?t.local:t.proto} · 2026</small></div></div></div></footer>`;
}
const barra=()=>Colecciones.barra({t,icon,link});
const panel=k=>Colecciones.modelo({t,k,esc,icon,link,recurso,lang,ruta,cambiar:()=>pintar()});
function descargas(){
  return titulo('downloads',t.downloadLead,'lib')+`<div class="rows descargas">
    <article><h2>${t.local}</h2><div><p>${t.offlineP}</p>
      <div class="actions">${archivo?externo(sede+'descargas/',t.webGet,'btn red'):recurso('guild-offline.html','HTML · G1.10','btn red')}
      ${recurso('datos/catalogo.json',t.initial+' · JSON')}
      ${recurso('manifiesto.json','SHA-256','text')}</div></div></article>
    <article><h2>${t.cl.title}</h2><div><p>${t.cl.desc}</p><div class="actions">${Colecciones.descargas({t,recurso})}</div></div></article>
    <article><h2>${t.avatar}</h2><div><p>${t.av.info}</p><div class="actions">
      ${link('avatar',t.avatar,'btn','upload')}${recurso('avatar/ejemplo.json',t.av.sample)}</div></div></article>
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
// A single selection links the notice list, its summary and the full desk.
// Untrusted catalog prose is escaped in both the list and the detail view.
function resumenPortada(){
  const f=ficha(activo());
  return `<div class="extracto">
    <div class="ref-caso"><bdi>${esc(f.codigo)}</bdi><span>${t.origin} · ${esc(f.fuente)}</span></div>
    <h3 lang="${f.idiomaTexto}">${esc(f.titulo)}</h3>
    <p lang="${f.idiomaTexto}">${esc(f.resumen)}</p>
    <div class="pendiente"><h4>${icon('checklist')}${t.pending}</h4>
      <p lang="${f.idiomaTexto}">${esc(f.pendiente)}</p></div>
    ${f.respaldo?`<p class="fine">${t.fallback}</p>`:''}
  </div>
  <div class="resolver">${link('desk',t.inspect,'btn red','desk',f.codigo)}${btn('ficha',icon('download'),'descarga-ficha','',`data-id="${f.codigo}" aria-label="${t.file}" title="${t.file}"`)}</div>`;
}
function avisoBreve(f){
  return `<button type="button" class="aviso-breve" data-act="ver-caso" data-id="${esc(f.codigo)}" aria-pressed="${activo().codigo===f.codigo}" aria-controls="resumen">
    <span class="cab-aviso"><span class="estado-caso ${f.estado}">${t[f.estado]}</span>
    <time datetime="${f.fecha}">${fecha(f.fecha)}</time></span>
    <strong lang="${f.idiomaTexto}">${esc(f.titulo)}</strong>
    <span class="tema-aviso">${t[f.categoria]}</span>
  </button>`;
}
function accesos(){
  // Resolve the same curated links used in the Library, without prefetching.
  const idiomaCA=lang==='fr'?'fr':'en';
  const ca=fuentes.canada.find(f=>f.id==='CA-CYBER').links.find(a=>a[0]===idiomaCA);
  const fr=fuentes.france.find(f=>f.id==='FR-CERT').links[1];
  const lista=[['AD','ANC-AD',fuentes.instit[0][1],t.paisAD],
    ['ES','CCN-CERT',fuentes.instit[1][1],t.paisES],
    ['FR','CERT-FR',fr[2],t.france],
    ['CA',idiomaCA==='fr'?'Centre pour la cybersécurité':'Cyber Centre',ca[2],t.canada]];
  return lista.map(([cod,n,url,pais])=>externo(esc(url),`<span class="pais">${cod}</span><span>${n}<small>${pais}</small></span>`,'institucion')).join('');
}
function portada(){
  const lema=t.tag.split(' '),verbo=lema.pop();
  const lista=fichas().map(ficha).sort((a,b)=>b.fecha.localeCompare(a.fecha));
  const cab=(k,ic=k,extra='')=>`<header><h2>${icon(ic)}${t[k]}</h2>${extra}</header>`;
  return `<section class="portada">
    <div class="panorama" aria-hidden="true"></div>
    <div class="wrap"><h1>${lema.join(' ')} <span>${verbo}</span></h1>
      <p>${t.lead}</p>
      <div class="actions">${link('charter',t.charter,'btn','charter')}${link('com',t.com,'text','people')}${link('linux',t.linux,'text','tool')}</div>
    </div>
  </section>
  <div class="wrap cl-portada">${barra()}</div>
  <div class="wrap columnas">
    <section class="area avisos">${cab('board','bell',`<span class="demo-etiqueta" title="${t.demo}">DEMO</span>`)}
      <div class="bandeja">${lista.map(avisoBreve).join('')}</div>
      <div class="pie-area">${link('board',t.go,'text','board')}</div>
    </section>
    <section class="area lectura">${cab('desk')}
      <div id="resumen" aria-live="polite" aria-atomic="true">${resumenPortada()}</div>
    </section>
    <div class="consulta">
      <section class="area directorio">${cab('lib')}
        <div class="referencias">${accesos()}</div>
        <div class="pie-area">${link('lib',t.verLib,'text','shelf')}${link('books',t.books,'text','books')}</div>
      </section>
      ${link('academy',`<div><h2>${t.academy}</h2><span>${t.practicas}</span></div>`,'area estudiar')}
    </div>
  </div>`;
}

function carta(){
  return `<article class="column prose">${titulo('charter',t.mission)}
    <div class="prose-body">${sello()}<p>${t.m1}</p><blockquote>${t.quote}</blockquote><p>${t.m2}</p><p>${t.m3}</p><h2>${t.oficio.title}</h2><p>${t.oficio.mission}</p>${link('linux',t.oficio.lesson,'text','tool')}<h2>${t.method}</h2><p>${t.quoteP}</p>${fichas().some(f=>f.codigo==='ECHO-DEMO-01')?link('desk',t.example,'text','desk','ECHO-DEMO-01'):link('lib',t.rest,'text','lib')}</div>
    <div class="actions">${link('academy',t.method,'btn red','lib')}${link('com',t.com,'btn')}</div></article>`;
}
function academia(){
  return titulo('academy',t.academyLead,'lib')+`<div class="rows">${original.avisos.map((a,i)=>{
    const disponible=fichas().some(f=>f.id===a.id);
    return `<article><h2>${t.tag.split(' ')[i].replace(/[,.]/,'').replace(/^./,s=>s.toUpperCase())}</h2><div><p>${t.exercise.split(' · ')[i]}</p>
      ${disponible?link('desk',a.codigo+' · DEMO','text','desk',a.codigo):link('lib',t.rest,'text')}</div></article>`}).join('')}<article><h2>${t.oficio.lesson}</h2><div><p>${t.oficio.task}</p>${link('linux',t.linux,'text','tool')}</div></article></div>`;
}
function comunidad(){
  return `<div class="column prose">${titulo('com')}${sub(t.cuenta.join,t.cuenta.intro)}${miCuenta()}${sub(t.conduct,t.conductP)}
    <section><h2>${t.roles}</h2><dl class="roles">${t.roleNames.split(' · ').map((n,i)=>`<dt>${n}</dt><dd>${t.roleDesc.split(' · ')[i]}</dd>`).join('')}</dl></section>
    ${sub(t.cv,t.oficio.cvLead)}${link('cv',t.cv,'text','git')}${sub(t.membership,t.membershipP)}${link('charter',t.charter,'btn','charter')}</div>`;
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
  return titulo('board',t.demo,'board')+`<section class="av av-board box" id="av-board">
      <h2>${archivo?link('avatar',t.avatar,'','external'):t.avatar}</h2>
      <div id="av-public">${archivo?t.av.offline:t.cuenta.wait}</div></section><div class="filters"><label>${t.find}<input type="search" data-fil="q" maxlength="120" value="${esc(fil.q)}" placeholder="${t.hint}">${icon('desk')}</label>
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
    <section class="libro-enlace"><h2>${t.libros.title}</h2><p>${t.libros.lead}</p>${link('books',t.books,'btn','books')}</section>
    <h2>${t.sources}</h2><p>${t.rights}</p>${Object.entries(fuentes).map(([k,fs])=>`<h3 id="ref-${k}">${t[k]}</h3>${fs.map(referencia).join('')}`).join('')}
    <h2>${t.resources}</h2><div class="actions">${link('charter',t.charter,'btn','charter')}${link('fed',t.integrity,'btn')}</div></div>
    <aside><section class="box"><h2>${t.avatar}</h2><p>${t.av.lead}</p>${link('avatar',t.avatar,'text','upload')}</section>
    <section class="box"><h2>${t.linux}</h2><p>${t.oficio.task}</p>${link('linux',t.oficio.sheet,'text','tool')}</section><section class="box"><h2>${t.io}</h2>
    <p class="meta">${chip('DEMO','redtag')} ${Control.igual(cat,original)?t.initial:t.loaded} · ${valor(fichas().length)}</p>
    <p>${t.license} ${t.ioHelp}</p><div class="actions">${btn('catalog',t.cat,'btn red','download')}${btn('import',t.import,'btn','upload')}
    <input hidden type="file" accept=".json,application/json" id="input-json">
    ${!Control.igual(cat,original)?btn('restore',t.rest,'text','reset'):''}</div>${alerta()}</section>
    <section class="box"><h2>${t.local}</h2><p>${t.offlineP}</p>${archivo?'':recurso('guild-offline.html',t.offline)}</section></aside></div>`;
}
function federacion(){
  return `<article class="column prose">${titulo('fed',t.fedLead)}<p>${t.fedP}</p>
    <div class="actions">${link('avatar',t.avatar,'btn','upload')}${recurso('esquemas/avatar.json',t.av.schema+' · Avatar')}</div>
    ${sub(t.integrity,t.sha)}<div class="actions">${recurso('manifiesto.json',t.manifest)}${recurso('esquemas/alerta.json',t.schema)}${recurso('esquemas/catalogo.json',t.catalogSchema)}</div>
    <h2>${t.guide}</h2><ol class="timeline">${[1,2,3].map(n=>`<li>${t['g'+n]}</li>`).join('')}</ol>
    <div class="actions">${recurso('datos/catalogo.json',t.initial,'btn red')}${link('lib',t.lib,'btn','lib')}</div></article>`;
}
function coleccion(){
  return `<div class="intro libros-intro"><div><h1>${t.libros.title}</h1><p>${t.libros.lead}</p></div>
    ${link('lib',t.lib,'text','lib')}</div><div id="libros" class="libros"><div data-bmsg role="status">${t.cuenta.wait}</div></div>`;
}
const vistas={alerts:()=>panel('alerts').pagina(),maintenance:()=>panel('maintenance').pagina(),avatar:()=>Canal.pagina({t,archivo,icon,link,externo,sede,recurso}),linux:()=>Oficio.linux({t,icon,link,externo,esc}),
  cv:()=>`<div class="intro intro-oficio"><div><h1>${t.cv}</h1><p>${t.oficio.cvLead}</p></div>${archivo?'':link('account',t.account,'text','account')}</div><div id="cv" class="curriculum"></div>`,
  books:coleccion,downloads:descargas,account:()=>`<div id="socios" class="socios"><p role="status">${t.cuenta.wait}</p></div>`,home:portada,board:tablon,desk:mesa,lib:biblioteca,com:comunidad,fed:federacion,charter:carta,academy:academia};
function pintar(){
  t=ui[lang];
  document.documentElement.lang=lang;
  document.documentElement.dir= /^(ar|he|fa|ur)(-|$)/i.test(lang)?'rtl':'ltr';
  document.title=(pag==='home'?'Fox Malapinta · IT Breach Intelligence Guild':t[pag]+' · Fox Malapinta');
  const coleccion=['alerts','maintenance'].includes(pag);
  const accesos=coleccion||['board','lib','linux','academy','avatar','downloads'].includes(pag)?barra():'';
  raiz.innerHTML=cabecera()+`<main id="main" tabindex="-1" class="${pag==='home'?'':'wrap inside'}">${accesos}${vistas[pag]()}</main>`+pie();
  if(coleccion)panel(pag).iniciar($('#cl-panel'),bajar);
  if(pag==='avatar'||pag==='board')Canal.iniciar($(pag==='avatar'?'#av':'#av-board'),{t,archivo,esc,bajar,link,lang});
  if(pag==='books')Libros.iniciar($('#libros'),{t,lang,icon,esc,link,archivo,bajar,sede,salirLibro});
  if(pag==='linux')Oficio.iniciarLinux($('#oficio'),{t,pintar,bajar,abrirProyecto:k=>{piezaNueva=k;abrir('cv')}});
  if(pag==='cv'){
    Curriculum.inicio($('#cv'),{t,lang,icon,esc,link,archivo,bajar,sede,pieza:piezaNueva});
    piezaNueva='';
  }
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
// Never persist an unreviewed manuscript just to survive a route change.
function borradorAbierto(){
  if(pag==='cv')return !!$('.cv-form')?.dataset.dirty;
  const form=pag==='books'&&$('.editor-libro');
  if(!form)return false;
  const {titulo,texto}=form.elements;
  return titulo.value!==titulo.defaultValue||texto.value!==texto.defaultValue;
}
const salirLibro=()=>!borradorAbierto()||window.confirm(t.libros.cancel);
window.addEventListener('beforeunload',ev=>{
  if(borradorAbierto()){ev.preventDefault();ev.returnValue=true}
});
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
    ev.preventDefault();if(!salirLibro())return;
    if(el.dataset.componente)Oficio.elegir(el.dataset.componente);
    if(el.dataset.id){sel=el.dataset.id;guardar()}abrir(el.dataset.page);return;
  }
  const f=activo(),k=llave(f),d=el.dataset;
  switch(d.act){
    case 'ver-caso':{
      if(!fichas().some(a=>a.codigo===d.id))break;
      sel=d.id;guardar();
      for(const boton of document.querySelectorAll('.aviso-breve'))
        boton.setAttribute('aria-pressed',String(boton.dataset.id===sel));
      $('#resumen').innerHTML=resumenPortada();
      // Stack the reader below the list on small screens and bring it into view.
      if(window.matchMedia('(max-width: 750px)').matches){
        const area=$('.lectura');
        area.setAttribute('tabindex','-1');area.focus({preventScroll:true});
        area.scrollIntoView({block:'start'});
      }
      break;
    }
    case 'lang':if(salirLibro())cambiarIdioma(d.lang);break;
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
window.addEventListener(archivo?'hashchange':'popstate',()=>{
  if(pag===actual())return;
  if(salirLibro())abrir(actual(),false);
  else if(archivo)location.replace(ruta(pag));
  else history.pushState(null,'',ruta(pag));
});
pintar();
})();
