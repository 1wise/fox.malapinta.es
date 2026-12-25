// Timestamp: 2026-12-25 | Version: G1.7 | Author & Credits: https://www.alawise.es/1-s
'use strict';
// Treat a game export as a source of prose, never a login or proof of completion.
const Libros=(()=>{
  const fases=['1','2','3','other'],idiomas=['es','ca','fr','en','other'];
  const bytes=s=>new TextEncoder().encode(s).length;
  const plano=s=>typeof s==='string'?s.trim().replace(/\r\n?/g,'\n'):'';
  const limpio=s=>!/[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]/.test(s);
  function validar({titulo,fase,idioma,texto}){
    titulo=plano(titulo).normalize('NFC');texto=plano(texto);
    if(!titulo||titulo.length>160||!limpio(titulo)||/[\n\t]/.test(titulo)||!texto||!limpio(texto)
      ||!fases.includes(fase)||!idiomas.includes(idioma))throw Error('invalid');
    if(bytes(texto)>200000)throw Error('tooBig');
    return {titulo,fase,idioma,texto};
  }
  // Only read named narrative fields. A save without narrative is not a book.
  function deJson(d){
    if(!d||typeof d!=='object'||Array.isArray(d))throw Error('badFile');
    const b=d.libro??d.book??{},cap=d.bookChapters??d.capitulos??d.chapters??b.chapters??b.capitulos??b.pages;
    const titulo=plano(d.bookTitle??b.title??b.titulo??d.titulo??d.title);
    let texto=plano(d.bookFullText??b.fullText??b.texto??b.text??d.texto??(typeof b==='string'?b:''));
    if(!texto&&Array.isArray(cap))texto=cap.map(h=>{
      if(typeof h==='string')return plano(h);
      const prosa=plano(h?.text??h?.texto??h?.content??h?.relato);
      return prosa?[plano(h.title??h.titulo),prosa].filter(Boolean).join('\n'):'';
    }).filter(Boolean).join('\n\n');
    if(!texto)throw Error('badFile');
    const fase=d.schemaVersion==='t42-fox-handoff-v2'?'1':String(d.fase);
    return {titulo,texto,fase:fases.includes(fase)?fase:'',idioma:idiomas.includes(d.idioma)?d.idioma:''};
  }
  function deHtml(s){
    // Template contents remain inert. Never connect game markup to the page.
    const tpl=document.createElement('template');
    tpl.innerHTML=s;
    const raiz=tpl.content;
    raiz.querySelectorAll('script,style,svg,iframe,object,form,template,.paso,.acta,.estampa,details').forEach(el=>el.remove());
    const hojas=[...raiz.querySelectorAll('.hist')];
    const texto=hojas.map(h=>[...h.children].filter(el=>el.matches('h3,p,blockquote'))
      .map(el=>plano(el.textContent)).filter(Boolean).join('\n')).filter(Boolean).join('\n\n');
    if(!texto)throw Error('badFile');
    return {titulo:plano(raiz.querySelector('h2')?.textContent),texto,fase:'1'};
  }
  async function importar(f){
    if(!f||!/\.(json|md|txt|html?)$/i.test(f.name)||f.size>8000000)throw Error('badFile');
    const s=new TextDecoder('utf-8',{fatal:true}).decode(await f.arrayBuffer()).trim();
    if(!s)throw Error('badFile');
    let d;
    if(/\.json$/i.test(f.name))d=deJson(JSON.parse(s));
    else if(/\.html?$/i.test(f.name))d=deHtml(s);
    else{
      if(/^(?:\{\s*"|\[\s*\{)/.test(s)||/^<(!doctype|html)/i.test(s))throw Error('badFile');
      const cab=s.split('\n',1)[0].replace(/^#+\s*/,'').trim();
      d={texto:s,titulo:cab.length<=110?cab:''};
    }
    if(!limpio(d.texto))throw Error('badFile');
    if(bytes(d.texto)>200000)throw Error('tooBig');
    return d;
  }
  function exportar(lib){
    const {fase,idioma,titulo,texto}=validar(lib);
    return {schemaVersion:'fox-guild.book.v1',fase,idioma,bookTitle:titulo,bookFullText:texto};
  }
  function anexar(lista,d){
    const base=validar(d);
    const prev=lista.filter(b=>b.fase===base.fase&&b.titulo===base.titulo&&b.idioma===base.idioma);
    if(prev.some(b=>b.texto===base.texto))throw Error('duplicate');
    const edicion=1+Math.max(0,...prev.map(b=>b.edicion));
    return [{...base,edicion,id:crypto.randomUUID(),fecha:new Date().toISOString(),estado:'local'},...lista];
  }

  function iniciar(raiz,{t,lang,icon,esc,link,archivo,bajar,sede,salirLibro}){
    const l=t.libros,c=t.cuenta,clave='fox-malapinta.guild.books.1';
    const $=s=>raiz.querySelector(s);
    const op=(v,txt,d)=>`<option value="${v}" ${v===d?'selected':''}>${esc(txt)}</option>`;
    const etiquetas={'1':l.uno,'2':l.dos,'3':l.tres,other:l.other};
    const lenguas={es:'Castellano',ca:'Català',fr:'Français',en:'English',other:l.anyLang};
    const boton=(act,txt,ic='',cl='btn',extra='')=>`<button type="button" data-book="${act}" class="${cl}" ${extra}>${icon(ic)}${esc(txt)}</button>`;
    const claveId=id=>'data-book-id="'+esc(id)+'"';
    let ses={},vista='local',fase='',q='',pag=0,actual,ocupado=false;
    const activo=()=>ses.yo?.estado==='active';
    const fecha=s=>new Intl.DateTimeFormat(lang,{dateStyle:'medium'}).format(new Date(s));
    function locales(){
      try{
        const vals=JSON.parse(localStorage.getItem(clave)||'[]');
        if(!Array.isArray(vals))throw Error();
        return vals.map(d=>{
          if(typeof d.id!=='string'||!Number.isInteger(d.edicion)||!Number.isFinite(Date.parse(d.fecha)))throw Error();
          return {...validar(d),id:d.id,estado:'local',edicion:d.edicion,fecha:d.fecha};
        });
      }catch{throw Error('storage')}
    }
    function escribir(lista){
      try{localStorage.setItem(clave,JSON.stringify(lista))}catch{throw Error('storage')}
    }
    async function api(params={},pet=null){
      const url='/api/guild?'+new URLSearchParams(params);
      const res=await fetch(url,{credentials:'same-origin',cache:'no-store',...(pet?{method:'POST',
        headers:{'Content-Type':'application/json','X-Guild':'1'},body:JSON.stringify(pet)}:{})});
      const datos=await res.json();
      if(!res.ok)throw Error(datos.error||'unavailable');
      return datos;
    }
    function aviso(txt,error=false){
      const el=$('[data-bmsg]');el.textContent=txt;el.classList.toggle('error',error);
      if(error)el.focus();
    }
    function marco(cuerpo){
      raiz.innerHTML=`<div data-bmsg class="aviso-libro" role="status" tabindex="-1"></div>${cuerpo}`;
    }
    function fallo(e){
      const k=e?.message;
      const msg=Object.hasOwn(l,k)&&typeof l[k]==='string'?l[k]:
        Object.hasOwn(c,k)&&typeof c[k]==='string'?c[k]:l.unavailable;
      aviso(msg,true);
    }
    async function ejecutar(fn){
      if(ocupado)return;
      ocupado=true;raiz.setAttribute('aria-busy','true');
      try{await fn()}catch(e){fallo(e)}finally{ocupado=false;raiz.removeAttribute('aria-busy')}
    }
    const acceso=()=>archivo?`<a href="${sede}libros/" target="_blank" rel="noopener noreferrer" class="text">${l.online}</a>`:
      ses.auth?link('account',t.account,'text','account'):`<a class="text" target="_top" href="/signin-with-chatgpt?return_to=%2Flibros%2F">${c.signIn}</a>`;
    const datos=b=>`<div class="datos-libro"><span>${esc(etiquetas[b.fase])}</span><span>${esc(lenguas[b.idioma])}</span><span>${l.edition} ${b.edicion}</span><time>${fecha(b.fecha)}</time></div>`;
    const ayudaLocal=()=>l.device+(archivo?'':' '+l.syncHint);
    const estado=b=>`<span class="estado-libro b-${esc(b.estado)}">${esc(l[b.estado])}</span>`;
    function fila(b){
      return `<article class="ficha-libro">
        <div><h3>${boton('read',b.titulo,'','titulo-libro',claveId(b.id))}</h3>${datos(b)}</div>
        ${estado(b)}</article>`;
    }
    function navegacion(){
      const tabs=archivo?['local']:['local','mine','shared',...(ses.admin?['review']:[])];
      return `<nav class="bandejas" aria-label="${l.title}">${tabs.map(v=>boton('scope',l[v],'','',`data-scope="${v}" aria-pressed="${v===vista}"`)).join('')}</nav>`;
    }
    async function listar(msg=''){
      actual=null;
      const local=vista==='local',bloqueo=!local&&!activo();
      let filas=[],total=0;
      if(local){
        const lista=locales().filter(b=>(!fase||b.fase===fase)&&b.titulo.toLocaleLowerCase().includes(q.toLocaleLowerCase()));
        total=lista.length;pag=Math.min(pag,Math.max(0,Math.ceil(total/12)-1));filas=lista.slice(pag*12,pag*12+12);
      }else if(!bloqueo){
        const res=await api({view:'books',scope:vista,fase,q,p:pag});filas=res.filas;total=res.total;
        if(!filas.length&&pag>0){pag=0;return listar(msg)}
      }
      const izq=`<aside class="area tomos"><header><h2>${icon('shelf')}${l.phases}</h2></header>
        ${['',...fases].map((v,i)=>boton('phase',v?etiquetas[v]:l.all,'','',`data-fase="${v}" aria-pressed="${fase===v}"`)).join('')}
        <p>${l.keep}</p></aside>`;
      const centro=bloqueo?`<div class="sin-libros">${icon('account')}<h2>${l.members}</h2><p>${ses.error?l.unavailable:l.memberHelp}</p>${acceso()}</div>`:
        `<form class="buscalibro"><label>${t.find}<input type="search" name="q" placeholder="${l.search}" maxlength="160" value="${esc(q)}"></label>
        <button type="submit" class="btn">${icon('desk')}${c.filter}</button>
        ${(total||fase||q)&&['local','mine'].includes(vista)?boton('add',l.add,'upload','btn red'):''}</form>
        ${total?`<div class="lista-libros">${filas.map(fila).join('')}</div>
          <div class="spread paginar-libros"><span>${c.results} · ${total}</span><div>${pag?boton('prev',c.prev):''}${(pag+1)*12<total?boton('next',c.next):''}</div></div>`:
          `<div class="sin-libros">${icon('lib')}<h2>${fase||q?c.nothing:l.empty}</h2>
            <p>${fase||q?'':l[vista+'Hint']}</p>
            ${fase||q?boton('clear',c.clear,'reset','text'):['local','mine'].includes(vista)?boton('add',l.add,'upload','btn red'):''}</div>`}`;
      marco(`<div class="archivo-libros">${izq}<div class="area estante">${navegacion()}${centro}
        <div class="pie-libros">${local?ayudaLocal():vista==='mine'?l.privateHint:total?l[vista+'Hint']:l.keep} ${archivo?acceso():''}</div></div></div>`);
      if(msg)aviso(msg);
    }
    function formulario(b={}){
      const f=b.fase||fase||'1';
      marco(`<div class="libro-cab">${boton('back',l.back,'shelf','text')}<h2>${b.id?l.newEdition:l.add}</h2></div>
      <form class="editor-libro"><div class="area importar-libro">
        <h3>${l.import}</h3><p>${l.formats}</p>
        <label class="btn">${icon('upload')}${l.selectFile}<input type="file" id="prosa" accept=".txt,.md,.json,.html,.htm"></label>
        <p class="fine" data-file-status role="status">${l.noFile}</p>
        <h3>${l.caption}</h3><p>${l.guard}</p>
        <p>${l.keep}</p></div>
        <div class="campos-libro">
        <label>${l.name}<input name="titulo" maxlength="160" required value="${esc(b.titulo||'')}" autocomplete="off"></label>
        <div class="par-libro"><label>${l.phase}<select name="fase">${fases.map(v=>op(v,etiquetas[v],f)).join('')}</select>${icon('down')}</label>
        <label>${t.lang}<select name="idioma">${idiomas.map(v=>op(v,lenguas[v],b.idioma||lang)).join('')}</select>${icon('down')}</label></div>
        <label>${l.text}<textarea name="texto" required dir="auto" rows="11" placeholder="${l.paste}">${esc(b.texto||'')}</textarea></label>
        <div class="tam-libro"></div>
        <div class="acciones"><button type="submit" class="btn red">${icon('save')}${l.save}</button>
        ${activo()?boton('deposit',l.deposit,'upload'):acceso()}</div>
        <p class="fine">${l.device} ${activo()?l.privateHint:l.memberHelp}</p></div>
      </form>`);
      medir();
    }
    function medir(){
      const campo=$('[name=texto]'),medida=$('.tam-libro');
      medida.textContent=bytes(campo.value).toLocaleString(lang)+' / '+(200000).toLocaleString(lang)+' bytes';
      medida.classList.toggle('error',bytes(campo.value)>200000);
    }
    async function leer(id){
      actual=vista==='local'?locales().find(b=>b.id===id):(await api({view:'books',scope:vista,id})).libro;
      if(!actual)throw Error('missing');
      const b=actual,acciones=[boton('download',l.download,'download'),boton('txt',l.txt,'download')];
      if(['local','mine'].includes(vista)){
        acciones.push(boton('edit',l.newEdition,'lib'));
        if(vista==='local')acciones.push(activo()?boton('deposit',l.deposit,'upload','btn red'):acceso());
        if(vista==='mine')acciones.push(['pending','shared'].includes(b.estado)?
          boton('withdraw',l.withdraw):boton('propose',l.propose,'people','btn red'));
        acciones.push(boton('delete',l.delete,'','text riesgo'));
      }
      if(vista==='review')acciones.push(boton('approve',l.approve,'check','btn red'),boton('reject',l.reject));
      if(vista==='shared'&&ses.admin&&!b.propio)acciones.push(boton('reject',l.reject));
      marco(`<div class="libro-cab">${boton('back',l.back,'shelf','text')}${estado(b)}</div>
        <article class="lectura-libro"><h2 dir="auto">${esc(b.titulo)}</h2>${datos(b)}
        <div class="acciones">${acciones.join('')}</div>
        <p class="fine">${vista==='local'?ayudaLocal():vista==='mine'?l.privateHint:l[vista+'Hint']}</p>
        <div class="prosa-libro" dir="auto" lang="${b.idioma==='other'?'und':b.idioma}">${esc(b.texto)}</div></article>`);
    }
    function campos(){
      const f=$('.editor-libro');
      if(!f)return validar(actual);
      if(!f.reportValidity())return null;
      return validar(Object.fromEntries(new FormData(f)));
    }
    async function guardar(remoto){
      const b=campos();if(!b)return;
      if(remoto){
        if(!window.confirm(l.depositAsk+'\n\n'+b.titulo))return;
        await api({view:'books'},{accion:'deposit',...b});
      }else escribir(anexar(locales(),b));
      vista=remoto?'mine':'local';fase=b.fase;q='';pag=0;
      await listar(remoto?l.deposited:l.saved);
    }
    async function cambio(accion){
      const b=actual;
      if(!b||!window.confirm(l[accion+'Ask']+'\n\n'+b.titulo))return;
      if(vista==='local'){
        if(accion!=='delete')return;
        escribir(locales().filter(v=>v.id!==b.id));
      }else await api({view:'books'},{accion,id:b.id,rev:b.rev});
      await listar(c.success);
    }
    function descargar(txt){
      const b=actual,nom='Fox-'+b.fase+'-v'+b.edicion;
      if(!txt){bajar(nom+'.json',exportar(b));return}
      const a=document.createElement('a');
      a.href=URL.createObjectURL(new Blob([b.titulo+'\n\n'+b.texto+'\n'],{type:'text/plain;charset=utf-8'}));
      a.download=nom+'.txt';a.click();setTimeout(()=>URL.revokeObjectURL(a.href),2000);
    }
    raiz.addEventListener('input',ev=>{if(ev.target.name==='texto')medir()});
    raiz.addEventListener('change',ev=>{
      if(ev.target.id!=='prosa'||!ev.target.files?.length)return;
      const f=ev.target.files[0];ev.target.value='';
      ejecutar(async()=>{
        const form=$('.editor-libro'),cam=form.elements;
        if((cam.texto.value.trim()||cam.titulo.value.trim())&&!window.confirm(l.replace))return;
        let d;
        try{d=await importar(f)}catch(e){throw Error(e.message==='tooBig'?'tooBig':'badFile')}
        cam.titulo.value=d.titulo;cam.texto.value=d.texto;
        if(d.fase)cam.fase.value=d.fase;if(d.idioma)cam.idioma.value=d.idioma;
        medir();aviso('');$('[data-file-status]').textContent=l.loaded;
        cam.titulo.focus();
      });
    });
    raiz.addEventListener('submit',ev=>{
      ev.preventDefault();
      ejecutar(async()=>{
        if(ev.target.matches('.buscalibro')){
          q=ev.target.elements.q.value.trim();pag=0;await listar();
          $('[name=q]')?.focus();
        }else await guardar(false);
      });
    });
    raiz.addEventListener('click',ev=>{
      const el=ev.target.closest('[data-book]');if(!el)return;
      const d=el.dataset,k=d.book;
      ejecutar(async()=>{
        switch(k){
          case 'scope':vista=d.scope;pag=0;q='';await listar();break;
          case 'phase':fase=d.fase;pag=0;await listar();break;
          case 'clear':fase='';q='';pag=0;await listar();break;
          case 'prev':case 'next':pag+=k==='next'?1:-1;await listar();break;
          case 'back':
            if(!salirLibro())return;
            await listar();break;
          case 'read':await leer(d.bookId);break;
          case 'add':formulario();break;
          case 'edit':formulario(actual);break;
          case 'deposit':await guardar(true);break;
          case 'download':case 'txt':descargar(k==='txt');return;
          case 'propose':case 'withdraw':case 'approve':case 'reject':case 'delete':await cambio(k);break;
          default:return;
        }
        const foco=$('[data-bmsg]:not(:empty)')||$('[aria-pressed=true][data-'+(k==='scope'?'scope':'fase')+']')||$('.libro-cab button');
        foco?.focus({preventScroll:true});
        if(!['phase','scope'].includes(k)||window.matchMedia('(max-width: 750px)').matches)
          ($('[data-bmsg]:not(:empty)')||$('.estante')||raiz).scrollIntoView({block:'start'});
      });
    });
    marco(`<p>${c.wait}</p>`);
    ejecutar(async()=>{
      if(!archivo){
        try{ses=await api()}catch{ses={error:true}}
      }
      if(activo())vista='mine';
      try{await listar()}
      catch(e){
        marco(`<div class="estante">${navegacion()}${boton('add',l.add,'upload')}</div>`);fallo(e);
      }
    });
  }
  return {iniciar,importar,deJson,validar,anexar,exportar};
})();
if(typeof module!=='undefined')module.exports=Libros;
