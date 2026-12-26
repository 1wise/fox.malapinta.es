// Timestamp: 2026-12-26 | Version: G1.10 | Author & Credits: https://www.alawise.es/1-s
'use strict';
// Curated exercises never enter the review queue or the editable DEMO catalog.
// Switching collections keeps the current selection and filters in this tab.
const Colecciones=(()=>{
  const rutas={alerts:'datos/top20-alertas-criticas.json',maintenance:'datos/top20-linux-mantenimiento.json'};
  const series={alerts:GUILD.alertas.avisos,maintenance:GUILD.mantenimiento.piezas};
  const filtro={},clave='fox-malapinta.guild.top20.r1';
  const codigos=new Set(Object.values(series).flat().map(d=>d.codigo));
  const normal=s=>s.normalize('NFD').replace(/[\u0300-\u036f]/g,'').toLowerCase();
  const nombre=d=>d.titulo||d.nombre;
  const nivel=d=>d.prioridadEditorial||d.factorSucesion.planSucesion;
  let vistos=new Set(),temporal=false;
  try{
    const lista=JSON.parse(localStorage.getItem(clave)||'[]');
    if(Array.isArray(lista))vistos=new Set(lista.filter(k=>codigos.has(k)));
  }catch{temporal=true}
  function barra({link,icon,t}){
    const item=(k,ic,cifra)=>link(k,`${icon(ic)}<span>${t[k]}</span><b>${cifra}</b>`,'cl-enlace cl-'+k);
    return `<nav class="cl-barra" aria-label="${t.cl.title}">
      ${item('alerts','bell',series.alerts.length)}
      ${item('maintenance','tool',series.maintenance.length)}
      ${item('avatar','globe','CC BY 4.0')}</nav>`;
  }
  function descargas({t,recurso}){
    return Object.keys(rutas).map(k=>recurso(rutas[k],t[k]+' · JSON')).join('');
  }
  function modelo({t,k,esc,icon,link,recurso,lang,ruta}){
    const u=t.cl,linux=k==='maintenance',datos=series[k];
    const f=filtro[k]??={q:'',nivel:'',id:datos[0].codigo};
    const niveles=linux?['ausente','informal','documentado']:['alta','media','baja'];
    const etiqueta=n=>linux?u[n]:t[n];
    const grupo=n=>`<span class="cl-tag cl-${n}">${etiqueta(n)}</span>`;
    const total=n=>datos.filter(d=>nivel(d)===n).length;
    const opciones=niveles.map(n=>`<option value="${n}" ${f.nivel===n?'selected':''}>${etiqueta(n)} (${total(n)})</option>`).join('');
    function buscar(){
      const q=normal(f.q.trim());
      return datos.filter(d=>(!f.nivel||nivel(d)===f.nivel)&&(!q||
        normal([d.codigo,nombre(d),d.categoria,etiqueta(nivel(d)),d.resumen,d.hecho,d.pendiente,d.medida,
        d.riesgosPrincipales?.join(' '),d.accionesEducativas?.join(' '),t[d.categoria]||''].join(' ')).includes(q)));
    }
    function detalle(d,filas){
      if(!d)return `<p class="cl-vacio">${t.empty}</p>`;
      const pos=filas.indexOf(d),v=vistos.has(d.codigo);
      const marca=`<div class="cl-codigo"><b>${esc(d.codigo)}</b>${grupo(nivel(d))}<span>DEMO · ES</span></div>`;
      const tema=linux?d.categoria:t[d.categoria]||t.av[d.categoria];
      const campo=(h,txt)=>`<section><h3>${h}</h3><p lang="es">${esc(txt)}</p></section>`;
      const lista=(h,a,tag)=>`<section><h3>${h}</h3><${tag} lang="es">${a.map(s=>'<li>'+esc(s)+'</li>').join('')}</${tag}></section>`;
      const comp=({'LINUX-01':'kernel','LINUX-03':'systemd','LINUX-04':'ssh','LINUX-05':'glibc'})[d.codigo];
      const cuerpo=linux?`<div class="cl-datos">
        <div>${u.status}<strong>${d.estadoMantenimiento==='lts'?'LTS':u.active}</strong></div>
        <div>${u.factor}<strong>${d.factorSucesion.busFactor}</strong></div>
        <div>${u.plan}<strong>${etiqueta(nivel(d))}</strong></div></div>
        <p class="fine">${u.factorHint}</p>${lista(u.risks,d.riesgosPrincipales,'ul')}
        ${lista(u.actions,d.accionesEducativas,'ol')}`:
        `<p lang="es">${esc(d.resumen)}</p>${campo(t.hecho,d.hecho)}
        <div class="cl-pregunta">${campo(t.pending,d.pendiente)}</div>
        <details><summary>${t.medida}</summary><p lang="es">${esc(d.medida)}</p></details>`;
      return `<div class="cl-art">${marca}<h2 lang="es">${esc(nombre(d))}</h2>
        <p class="cl-meta">${esc(tema)} · ${esc(d.fecha||GUILD.mantenimiento.fecha)}</p>
        ${cuerpo}
        <div class="actions"><button type="button" data-cl="done" aria-pressed="${v}" class="btn ${v?'red':''}">${icon('check')}${v?u.done:u.mark}</button>
        <button type="button" data-cl="json" class="text">${icon('download')}${t.file}</button>
        ${comp?`<a class="text" href="${ruta('linux')}" data-page="linux" data-componente="${comp}">${icon('tool')}${u.lab}</a>`:''}</div>
        <p class="fine cl-guardado" role="status">${temporal?t.temporary:u.local}</p></div>
        <div class="cl-pasos"><button type="button" class="text" data-cl="prev" ${pos===0?'disabled':''}>← ${t.av.prev}</button>
        <span>${pos+1} / ${filas.length}</span>
        <button type="button" class="text" data-cl="next" ${pos===filas.length-1?'disabled':''}>${t.av.next} →</button></div>`;
    }
    function filas(){
      const res=buscar();
      if(!res.some(d=>d.codigo===f.id))f.id=res[0]?.codigo||'';
      const actual=res.find(d=>d.codigo===f.id);
      const cuenta=datos.reduce((n,d)=>n+Number(vistos.has(d.codigo)),0);
      const items=res.map(d=>`<button class="cl-fila" type="button" data-ref-cl="${esc(d.codigo)}" aria-controls="cl-detalle" aria-pressed="${d.codigo===f.id}">
        <span class="cl-codigo"><b>${esc(d.codigo)}</b>${vistos.has(d.codigo)?`<span aria-label="${u.done}">✓</span>`:''}${grupo(nivel(d))}</span>
        <strong lang="es">${esc(nombre(d))}</strong></button>`).join('');
      return {items:items||`<p class="cl-vacio">${t.empty}</p>`,lector:detalle(actual,res),actual,res,
        cuenta:`${t.results} · ${res.length} / ${datos.length}　 ${u.progress} · ${cuenta}`};
    }
    // Keep the historical packaging notice outside the simulated dataset and progress count.
    function referencia(){
      const w=u.wx;
      const fuente=(url,tit)=>`<a href="${url}" target="_blank" rel="noopener noreferrer">${tit}</a>`;
      return `<details class="cl-ref" id="openweather"><summary>${w.title}</summary>
        <p>${w.note}</p><p>${w.task}</p>
        <div class="actions">
          ${fuente('https://www.mail-archive.com/devel-announce%40lists.fedoraproject.org/msg03498.html',w.call)}
          ${fuente('https://packages.fedoraproject.org/pkgs/gnome-shell-extension-openweather/gnome-shell-extension-openweather/',w.pkg)}
          ${fuente('https://extensions.gnome.org/extension/750/openweather/',w.ext)}
        </div></details>`;
    }
    function pagina(){
      const r=filas();
      return `<div class="cl-intro"><div><h1>${t[k]}</h1><p>${linux?u.linuxIntro:u.alert}${lang!=='es'?' '+u.spanish:''}</p></div>
        <div class="actions">${linux?link('linux',u.lab,'text','tool'):''}${recurso(rutas[k],u.download)}</div></div>
        ${linux?referencia():''}
        <section id="cl-panel" class="cl-panel">
        <div class="cl-buscar"><label>${t.find}<input type="search" id="cl-q" maxlength="120" placeholder="${u.search}" value="${esc(f.q)}">${icon('desk')}</label>
        <label>${linux?u.plan:t.priority}<select id="cl-nivel"><option value="">${linux?t.all:t.any}</option>${opciones}</select>${icon('down')}</label>
        <button type="button" class="text" data-cl="reset">${icon('reset')}${t.reset}</button></div>
        <div class="cl-total" role="status">${r.cuenta}</div>
        <div class="cl-grid"><div id="cl-lista">${r.items}</div>
          <article id="cl-detalle" tabindex="-1" aria-live="polite">${r.lector}</article></div></section>`;
    }
    function iniciar(el,bajar){
      if(el?.nodeType!==1)return;
      const $=s=>el.querySelector(s),lista=$('#cl-lista'),vista=$('#cl-detalle');
      function pintar(accion){
        const abierto=vista.querySelector('details')?.open;
        const r=filas(),pos=lista.scrollTop;
        lista.innerHTML=r.items;vista.innerHTML=r.lector;$('.cl-total').textContent=r.cuenta;
        lista.scrollTop=accion==='filter'?0:pos;
        const btn=lista.querySelector('[aria-pressed=true]');
        if(accion==='done'){
          if(abierto&&vista.querySelector('details'))vista.querySelector('details').open=true;
          vista.querySelector('[data-cl=done]').focus({preventScroll:true});
        }else if(accion==='move'){
          btn?.scrollIntoView({block:'nearest'});
          if(window.matchMedia('(max-width: 780px)').matches){
            vista.focus({preventScroll:true});vista.scrollIntoView({block:'start'});
          }else btn?.focus({preventScroll:true});
        }
      }
      $('#cl-q').oninput=e=>{f.q=e.target.value;pintar('filter')};
      $('#cl-nivel').onchange=e=>{f.nivel=e.target.value;pintar('filter')};
      el.addEventListener('click',e=>{
        const b=e.target.closest('button');
        if(!b||b.disabled)return;
        const {cl,refCl}=b.dataset;
        if(cl==='reset'){
          f.q=f.nivel=$('#cl-q').value=$('#cl-nivel').value='';f.id=datos[0].codigo;pintar('filter');$('#cl-q').focus();return;
        }
        const res=buscar(),i=res.findIndex(x=>x.codigo===f.id);
        if(i<0)return;
        if(cl==='json')return bajar(f.id+'.json',res[i]);
        if(cl==='done'){
          if(vistos.has(f.id))vistos.delete(f.id);else vistos.add(f.id);
          try{localStorage.setItem(clave,JSON.stringify([...vistos]));temporal=false}catch{temporal=true}
          pintar('done');return;
        }
        const proximo=refCl||res[i+(cl==='next'?1:-1)]?.codigo;
        if(proximo){f.id=proximo;pintar('move')}
      });
      const sel=lista.querySelector('[aria-pressed=true]');
      if(sel)lista.scrollTop=sel.getBoundingClientRect().top-lista.getBoundingClientRect().top;
    }
    return {pagina,iniciar};
  }
  return {barra,descargas,modelo};
})();
