// Timestamp: 2026-12-26 | Version: G1.10 | Author & Credits: https://www.alawise.es/1-s
'use strict';
// Preview and publication have separate containers. No local file, account
// detail or pending draft is ever stored in the shared practice catalog.
const Canal=(()=>{
  function pagina({t,archivo,icon,link,externo,sede,recurso}){
    const a=t.av;
    return `<div class="intro intro-oficio"><div><h1>${t.avatar}</h1><p>${a.lead}</p></div>
      ${archivo?externo(sede+'avatar/',t.webGet,'text'):link('account',t.account,'text','account')}</div>
      <div class="av" id="av"><div class="split"><div>
      <section class="box"><h2>${a.public}</h2>
        <div id="av-public" aria-live="polite">${archivo?a.offline:t.cuenta.wait}</div></section>
      <section class="box av-check"><h2>${a.validate}</h2><p>${a.hint}</p>
        <div class="actions"><button class="btn red" data-av="file">${icon('upload')}${a.choose}</button>
        <input type="file" accept=".json,application/json" hidden id="av-file">
        <button class="btn" data-av="example">${icon('checklist')}${a.example}</button></div>
        <div id="av-preview" aria-live="polite"></div>
      </section>
        </div><aside><section class="box av-kit"><div class="av-mark">CC BY 4.0</div><h2>${a.kit}</h2>
        <p>${a.info}</p><div class="actions">
        ${archivo?externo(sede+'avatar/kit.zip',a.get+' · ZIP','btn'):`<a download href="/avatar/kit.zip" class="btn">${icon('download')}${a.get} · ZIP</a>`}
        ${recurso('avatar/ejemplo.json',a.sample,'text')}${recurso('esquemas/avatar.json',a.schema,'text')}</div>
        <p class="fine">${a.verify}</p></section></aside></div>
        <p role="status" id="av-msg"></p><div id="av-review"></div></div>`;
  }
  function iniciar(el,{t,archivo,esc,bajar,link,lang}){
    if(el?.nodeType!==1)return;
    const a=t.av,$=s=>el.querySelector(s),zona=$('#av-public');
    const boton=(k,txt=a[k],id='',cls='btn')=>`<button type="button" class="${cls}" data-av="${k}" data-ref="${esc(id)}">${txt}</button>`;
    const msg=s=>{$('#av-msg').textContent=s};
    const externo=(url,s)=>`<a href="${esc(url)}" target="_blank" rel="noopener noreferrer">${esc(s)}</a>`;
    let admin=false,local=null,muestra=false,actual=[],estado='pending',pagina=0;
    function ficha(c,publica=false,abierta=false){
      const f=c.fuente;
      // File previews show unverified URLs as text. Only approved records
      // get clickable external links. The reviewer can inspect the full host.
      const ref=(url,s)=>publica?externo(url,s):esc(s)+`<small dir="ltr">${esc(url)}</small>`;
      return `<details class="av-card" ${abierta?'open':''}><summary>
        <span class="av-mark">${esc(c.codigo)} · r${c.revision} · ${esc(c.fecha)}</span>
        <span lang="${c.idioma}">${esc(c.titulo)}</span></summary>
        <div lang="${c.idioma}"><p>${esc(c.resumen)}</p>
        <h4 lang="${lang}">${t.pending}</h4><p>${esc(c.pendiente)}</p>
        <h4 lang="${lang}">${a.step}</h4><p>${esc(c.medida)}</p></div>
        <div class="av-source"><b>${t.origin} · ${esc(f.autor)}</b><p>${ref(f.url,f.titulo)}</p>
        <p>${externo(f.urlLicencia,f.licencia)} · ${ref(f.prueba,a.proof)}</p>
        <p>${a.changes} · ${esc(f.cambios)}</p><p>${esc(f.avisos)}</p>
        <p>${t.theme} · ${esc(c.categoria==='linux'?t.maintenance:t[c.categoria]||a[c.categoria])} · ${c.idioma.toUpperCase()}</p></div>
        ${publica?boton('download',t.file,c.codigo,'text'):''}</details>`;
    }
    async function api(url,pet){
      const r=await fetch(url,{cache:'no-store',credentials:'same-origin',mode:'same-origin',
        ...(pet?{method:'POST',headers:{'Content-Type':'application/json','X-Guild':'1'},body:JSON.stringify(pet)}:{})});
      if(!r.ok)throw Error(r.status===409?'conflict':'err');
      return r.json();
    }
    const nav=(d,k)=>`<div class="actions">${d.pag?boton(k,a.prev,d.pag-1):''}${d.mas?boton(k,a.next,d.pag+1):''}</div>`;
    async function publicarLista(p=0){
      try{
        const d=await api('/api/avatar?p='+p);
        actual=el.id==='av'?d.casos:d.casos.slice(0,3);
        zona.innerHTML=(actual.length?actual.map((c,i)=>ficha(c,true,el.id==='av'&&i===0)).join(''):`<p>${a.empty}</p>`)
          +(el.id==='av'?nav(d,'public'):link('avatar',t.avatar,'text','external'));
      }catch{zona.textContent=a.err}
    }
    function mostrar(){
      if(!local)return;
      $('#av-preview').innerHTML=`<div class="av-mark">${a.preview} · ${a.ok} · ${local.lote}</div>`+
        local.casos.map((c,i)=>ficha(c,false,!i)).join('')+
        (admin&&!muestra?boton('submit',a.submit,'','btn red'):'');
    }
    function validar(s,ejemplo=false){
      muestra=ejemplo;
      local=null;
      try{local=Avatar.leer(s);mostrar()}
      catch(e){$('#av-preview').textContent=a.bad+' · '+e.message}
    }
    async function revision(k='pending',p=0){
      const d=await api('/api/guild?view=avatar&estado='+k+'&p='+p);
      estado=k;pagina=p;
      const ajustes=d.dueno?`<details><summary>${a.config}</summary>
        <p>${d.clave?a.enabled+' · '+esc(d.clave.slice(0,10)):a.disabled}</p>
        <label>${a.finger}<input type="text" autocomplete="off" id="av-hash" spellcheck="false" maxlength="71" placeholder="sha256:…"></label>
        <div class="actions">${boton('register')}${d.clave?boton('revoke'):''}</div></details>`:'';
      $('#av-review').innerHTML=`<section class="box"><h2>${a.review}</h2>${ajustes}
        <div class="actions">${['pending','approved'].map(x=>boton(x,a[x],'',x===k?'btn red':'btn')).join('')}</div>
        ${d.filas.map(v=>`<article><h3>${v.lote}</h3>${v.casos.map(c=>ficha(c)).join('')}
          <div class="actions">${(k==='pending'?['approve','reject']:['withdraw']).map(x=>boton(x,a[x],v.lote)).join('')}</div></article>`).join('')||`<p>${a.none}</p>`}
        ${nav(d,'page')}</section>`;
    }
    el.addEventListener('click',async ev=>{
      const b=ev.target.closest('button[data-av]');
      if(!b)return;
      const {av:k,ref}=b.dataset;
      if(k==='download'){
        const c=actual.find(x=>x.codigo===ref);
        if(c)bajar(c.codigo+'-r'+c.revision+'.json',{formato:'fox-guild.avatar.v1',lote:'AV-EXPORT-'+c.revision+'-'+c.codigo.slice(3,34),casos:[c]});
        return;
      }
      if(k==='public')return publicarLista(Number(ref));
      if(k==='file')return $('#av-file').click();
      if(k==='example')return validar(JSON.stringify(GUILD.ejemplo),true);
      if(!admin)return;
      b.disabled=true;msg('');
      try{
        if(k==='page')return await revision(estado,Number(ref));
        if(['pending','approved'].includes(k))return await revision(k);
        const pet={accion:k};
        if(k==='register'){
          const s=$('#av-hash').value.trim();
          if(!/^sha256:[a-f0-9]{64}$/.test(s))return msg(a.finger);
          pet.resumen=s.slice(7);
        }
        if(k==='submit')pet.datos=local;
        if(['approve','reject','withdraw'].includes(k))pet.lote=ref;
        if(!window.confirm(k==='approve'?a.rights:a.confirm))return;
        const r=await api('/api/guild?view=avatar',pet);
        msg(a.saved+(r.lote?' · '+r.lote+' · '+r.estado:''));
        if(k==='submit'){local=null;$('#av-preview').textContent='';estado='pending'}
        await revision(estado);await publicarLista();
      }catch(e){msg(e.message==='conflict'?a.conflict:a.err)}finally{b.disabled=false}
    });
    if(!archivo)publicarLista();
    if(el.id!=='av')return;
    $('#av-file').addEventListener('change',async ev=>{
      const f=ev.target.files[0];ev.target.value='';
      if(!f)return;
      try{
        if(f.size>Avatar.max)throw Error('size');
        validar(new TextDecoder('utf-8',{fatal:true}).decode(await f.arrayBuffer()));
      }catch{local=null;$('#av-preview').textContent=a.bad+' · UTF-8 / 128000 B'}
    });
    if(!archivo)api('/api/guild').then(async d=>{
      if(d.admin){admin=true;mostrar();await revision()}
    }).catch(()=>msg(a.err));
  }
  return {pagina,iniciar};
})();
