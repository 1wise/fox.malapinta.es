// Timestamp: 2026-12-26 | Version: G1.10 | Author & Credits: https://www.alawise.es/1-s
'use strict';
// Curated exercises never enter the review queue or the editable DEMO catalog.
// Switching collections keeps the current selection and filters in this tab.
const Colecciones=(()=>{
  const rutas={alerts:'datos/top20-alertas-criticas.json',maintenance:'datos/top20-linux-mantenimiento.json'};
  const series={alerts:GUILD.alertas.avisos,maintenance:GUILD.mantenimiento.piezas};
  const atlas=GUILD.top144?{alerts:GUILD.top144.alerts.avisos,maintenance:GUILD.top144.maintenance.piezas}:null;
  const modos={},fAtlas={},claveAtlas='fox-malapinta.guild.top144.r1';
  const ramaLabels={datos:'Datos',sistemas:'Sistemas',monitorizacion:'Monitorización',analisis_riesgos:'Análisis de riesgos'};
  let vistosAtlas=new Set();try{const x=JSON.parse(localStorage.getItem(claveAtlas)||'[]');if(Array.isArray(x))vistosAtlas=new Set(x)}catch{}
  const filtro={},clave='fox-malapinta.guild.top20.r1';
  const codigos=new Set(Object.values(series).flat().map(d=>d.codigo));
  const normal=s=>s.normalize('NFD').replace(/[\u0300-\u036f]/g,'').toLowerCase();
  const nombre=d=>d.titulo||d.nombre;
  const channels=d=>(GUILD.maintenanceChannels?.proyectos||[]).filter(p=>p.coincidenciasExactas.includes(nombre(d)));
  function canalDetalle(d,esc){
    if(!GUILD.maintenanceChannels)return '';
    const safe=url=>{try{const u=new URL(url);return u.protocol==='https:'&&!u.username&&!u.password&&!u.port&&!u.search?u.href:null}catch{return null}};
    const enlace=(url,texto)=>{const u=safe(url);return u?'<a href="'+esc(u)+'" target="_blank" rel="noopener noreferrer">'+esc(texto)+'</a>':esc(texto)};
    const ps=channels(d);
    return '<section lang="es"><h3>Canales oficiales de mantenimiento</h3><p class="fine">Cotejo documental; no equivale a suscripción, estado de soporte ni licencia de contenido.</p>'+
      (ps.length?ps.map(p=>'<h4>'+esc(p.nombre)+'</h4>'+
        (p.canales.length?'<ul>'+p.canales.map(c=>'<li><strong>'+enlace(c.urlCanal,c.titulo)+'</strong> · '+esc(c.tipo.replaceAll('_',' '))+'<br>'+
          (c.urlSuscripcion?enlace(c.urlSuscripcion,c.metodoSuscripcion==='instrucciones_correo'?'Instrucciones de suscripción':'Suscripción / alta'):'Alta: no verificada')+' · '+enlace(c.urlFuente,'Fuente oficial')+' ('+esc(c.verificadoEl)+')<br><small>'+esc(c.nota)+'</small></li>').join('')+'</ul>':'<p>Sin canal verificado.</p>')).join(''):
        '<p>Sin correspondencia oficial verificada para esta ficha.</p>')+'</section>';
  }
  const nivel=d=>d.prioridadEditorial||d.factorSucesion.planSucesion;
  let vistos=new Set(),temporal=false;
  try{
    const lista=JSON.parse(localStorage.getItem(clave)||'[]');
    if(Array.isArray(lista))vistos=new Set(lista.filter(k=>codigos.has(k)));
  }catch{temporal=true}
  function barra({link,icon,t}){
    const item=(k,ic,cifra)=>link(k,`${icon(ic)}<span>${t[k]}</span><b>${cifra}</b>`,'cl-enlace cl-'+k);
    return `<nav class="cl-barra" aria-label="${t.cl.title}">
      ${item('alerts','bell',(atlas||series).alerts.length)}
      ${item('maintenance','tool',(atlas||series).maintenance.length)}
      ${item('avatar','globe','CC BY 4.0')}</nav>`;
  }
  function descargas({t,recurso}){
    return (GUILD.maintenanceChannels?recurso('datos/canales-mantenimiento.json','Canales de mantenimiento · JSON'):'')+(atlas?recurso('catalogo-top144/top144-alertas.json','Alertas · Top144 JSON')+recurso('catalogo-top144/top144-mantenimiento.json','Mantenimiento · Top144 JSON'):'')+Object.keys(rutas).map(k=>recurso(rutas[k],t[k]+' · Top20 JSON')).join('');
  }
  function modelo20({t,k,esc,icon,link,recurso,lang,ruta,cambiar}){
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
        ${linux?canalDetalle(d,esc):''}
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
        ${atlas?'<div class="actions" style="margin-bottom:12px"><button type="button" data-cl="atlas" class="btn red">Volver a Top144 · Avatar</button><span class="fine">Top20 · colección anterior</span></div>':''}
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
        if(cl==='atlas'){modos[k]='atlas';cambiar();return}
        if(cl==='reset'){
          f.q=f.nivel=$('#cl-q').value=$('#cl-nivel').value='';f.id=datos[0].codigo;pintar('filter');$('#cl-q').focus();return;
        }
        const res=buscar(),i=res.findIndex(x=>x.codigo===f.id);
        if(i<0)return;
        if(cl==='json')return bajar(f.id+'.json',linux&&GUILD.maintenanceChannels?{...res[i],canalesComunidad:channels(res[i])}:res[i]);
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
  function modeloAtlas({t,k,esc,icon,link,recurso,ruta,cambiar}){
    const linux=k==='maintenance',datos=atlas[k],f=fAtlas[k]??={q:'',rama:'',prio:'',id:datos[0]?.codigo||''};
    const catalogPath=linux?'catalogo-top144/top144-mantenimiento.json':'catalogo-top144/top144-alertas.json';
    const grupo=d=>linux?'':d.prioridadEditorial||'';
    const etiqueta=d=>ramaLabels[d.disciplina]||d.disciplina;
    const key=d=>k+':'+d.codigo;
    const seen=d=>vistosAtlas.has(key(d));
    const familia=d=>datos.filter(x=>x.disciplina===d.disciplina&&normal(nombre(x))===normal(nombre(d)));
    const search=()=>datos.filter(d=>(!f.rama||d.disciplina===f.rama)&&(!f.prio||grupo(d)===f.prio)&&
      (!f.q.trim()||normal([d.codigo,nombre(d),etiqueta(d),grupo(d)].join(' ')).includes(normal(f.q.trim()))));
    const mark=d=>linux?'': '<span class="cl-tag cl-'+esc(grupo(d))+'">'+esc(grupo(d))+' · propuesta</span>';
    const branchOptions=Object.entries(ramaLabels).map(([n,l])=>'<option value="'+n+'" '+(f.rama===n?'selected':'')+'>'+l+' ('+datos.filter(d=>d.disciplina===n).length+')</option>').join('');
    const priorityOptions=['alta','media','baja'].map(n=>'<option value="'+n+'" '+(f.prio===n?'selected':'')+'>'+n+'</option>').join('');
    function detalle(d,rs){
      if(!d)return '<p class="cl-vacio">'+t.empty+'</p>';
      const pos=rs.indexOf(d),group=familia(d);
      return '<div class="cl-art"><div class="cl-codigo"><b>'+esc(d.codigo)+'</b>'+mark(d)+'<span>AVATAR · TOP144</span></div>'+
        '<h2 lang="es">'+esc(nombre(d))+'</h2><p class="cl-meta">'+esc(etiqueta(d))+' · 26 dic 2026</p>'+
        '<section><h3>Alcance</h3><p>'+ (linux?'Componente o ámbito de mantenimiento. Su estado, sucesión y cantidad de mantenedores no se dan por acreditados.':'Término general de alerta y prioridad editorial de selección. No implica un incidente confirmado.') +'</p></section>'+
        (linux?canalDetalle(d,esc):'')+
        '<section><h3>Familia de conceptos ('+group.length+' códigos)</h3><p>'+group.map(x=>'<bdi class="cl-tag">'+esc(x.codigo)+'</bdi>').join(' · ')+'</p></section>'+
        '<div class="actions"><button type="button" data-atlas="seen" class="btn '+(seen(d)?'red':'')+'" aria-pressed="'+seen(d)+'">'+icon('check')+(seen(d)?'Visto':'Marcar visto')+'</button><button type="button" data-atlas="json" class="text">'+icon('download')+'JSON</button><a class="text" href="'+ruta('alerts').replace(/alertas\/$/,'revision/')+'">Mesa editorial</a></div>'+
        '<p class="fine">Selección de Avatar · vocabulario aprobado por el titular del Guild. El cotejo documental se realiza por separado.</p></div>'+
        '<div class="cl-pasos"><button type="button" class="text" data-atlas="prev" '+(pos===0?'disabled':'')+'>← Anterior</button><span>'+(pos+1)+' / '+rs.length+'</span><button type="button" class="text" data-atlas="next" '+(pos===rs.length-1?'disabled':'')+'>Siguiente →</button></div>';
    }
    function filas(){
      const rs=search();if(!rs.some(d=>d.codigo===f.id))f.id=rs[0]?.codigo||'';
      const d=rs.find(d=>d.codigo===f.id);
      return {rs,d,items:rs.map(x=>'<button type="button" class="cl-fila" data-atlas-ref="'+esc(x.codigo)+'" aria-controls="cl-detalle" aria-pressed="'+(x.codigo===f.id)+'"><span class="cl-codigo"><b>'+esc(x.codigo)+'</b>'+mark(x)+(seen(x)?'<span>✓</span>':'')+'</span><strong lang="es">'+esc(nombre(x))+'</strong><small class="cl-meta">'+esc(etiqueta(x))+'</small></button>').join('')||'<p class="cl-vacio">'+t.empty+'</p>',detail:detalle(d,rs),count:'Resultados · '+rs.length+' / '+datos.length+'　 Vistos · '+datos.filter(seen).length};
    }
    function pagina(){
      const r=filas();
      return '<div class="cl-intro"><div><h1>'+ (linux?'Mantenimiento Linux':'Alertas') +' · Top144</h1><p>Catálogo de términos generales de Avatar. 36 posiciones por disciplina; cada código se conserva aunque pertenezca a una familia repetida.</p></div><div class="actions">'+recurso(catalogPath,'Top144 · JSON')+(linux&&GUILD.maintenanceChannels?recurso('datos/canales-mantenimiento.json','Canales oficiales · JSON'):'')+'</div></div>'+
      '<section class="cl-panel" id="cl-panel"><div class="actions" style="margin-bottom:12px"><button type="button" class="btn" data-atlas="legacy">Ver las 20 fichas anteriores</button><a class="text" href="'+ruta('alerts').replace(/alertas\/$/,'catalogo-top144/')+'">Atlas completo · 288 códigos</a></div>'+
      '<div class="cl-buscar"><label>Buscar<input type="search" id="atlas-q" maxlength="120" placeholder="Código, concepto o rama" value="'+esc(f.q)+'">'+icon('desk')+'</label><label>Disciplina<select id="atlas-rama"><option value="">Todas</option>'+branchOptions+'</select>'+icon('down')+'</label>'+
      (linux?'':'<label>Prioridad<select id="atlas-prio"><option value="">Todas</option>'+priorityOptions+'</select>'+icon('down')+'</label>')+
      '<button type="button" class="text" data-atlas="reset">'+icon('reset')+'Restablecer</button></div><div class="cl-total" role="status">'+r.count+'</div><div class="cl-grid"><div id="cl-lista">'+r.items+'</div><article id="cl-detalle" tabindex="-1" aria-live="polite">'+r.detail+'</article></div></section>';
    }
    function iniciar(el,bajar){
      if(el?.nodeType!==1)return;
      const $=s=>el.querySelector(s),lista=$('#cl-lista'),vista=$('#cl-detalle');
      const draw=(mode)=>{const top=lista.scrollTop,r=filas();lista.innerHTML=r.items;vista.innerHTML=r.detail;$('.cl-total').textContent=r.count;lista.scrollTop=mode==='filter'?0:top;const b=lista.querySelector('[aria-pressed=true]');if(mode==='move'){b?.scrollIntoView({block:'nearest'});if(window.matchMedia('(max-width: 780px)').matches){vista.focus({preventScroll:true});vista.scrollIntoView({block:'start'})}else b?.focus({preventScroll:true})}return r};
      $('#atlas-q').oninput=e=>{f.q=e.target.value;draw('filter')};
      $('#atlas-rama').onchange=e=>{f.rama=e.target.value;draw('filter')};
      if($('#atlas-prio'))$('#atlas-prio').onchange=e=>{f.prio=e.target.value;draw('filter')};
      el.addEventListener('click',e=>{
        const b=e.target.closest('button');if(!b||b.disabled)return;
        const {atlas:act,atlasRef:ref}=b.dataset;
        if(act==='legacy'){modos[k]='top20';cambiar();return}
        if(act==='reset'){f.q=f.rama=f.prio='';$('#atlas-q').value=$('#atlas-rama').value='';if($('#atlas-prio'))$('#atlas-prio').value='';draw('filter');return}
        const rs=search(),i=rs.findIndex(d=>d.codigo===f.id),d=rs[i];if(!d)return;
        if(act==='json'){bajar(d.codigo+'.json',linux&&GUILD.maintenanceChannels?{...d,canalesComunidad:channels(d)}:d);return}
        if(act==='seen'){if(seen(d))vistosAtlas.delete(key(d));else vistosAtlas.add(key(d));try{localStorage.setItem(claveAtlas,JSON.stringify([...vistosAtlas]))}catch{}draw('seen');return}
        const next=ref||rs[i+(act==='next'?1:-1)]?.codigo;if(next){f.id=next;draw('move')}
      });
    }
    return {pagina,iniciar};
  }
  function modelo(args){
    return atlas&&modos[args.k]!=='top20'?modeloAtlas(args):modelo20(args);
  }
  return {barra,descargas,modelo};
})();
