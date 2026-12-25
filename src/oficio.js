// Timestamp: 2026-12-25 | Version: G1.8 | Author & Credits: https://www.alawise.es/1-s
'use strict';
// Only the component ID crosses from a lab exercise to a new project form.
const Oficio=(()=>{
  const piezas=Ficha.piezas,campos=['origin','team','test','next'];
  const guias={
    xzCase:['XZ Utils · 2024','https://tukaani.org/xz-backdoor/'],
    fundCase:['Sovereign Tech Fellowship','https://www.sovereign.tech/programs/fellowship'],
    frCase:['Gendarmerie nationale · PDF','https://www.gendarmerie.interieur.gouv.fr/crgn/content/download/27357/file/Revue%20N%C2%B0263.pdf?inLanguage=fre-FR&version=10#page=26']
  };
  const clave='fox-malapinta.linux.1.';
  const temporal=new Map();
  let actual='xz';
  function leer(k){
    if(temporal.has(k))return temporal.get(k);
    try{
      const d=JSON.parse(localStorage.getItem(clave+k)||'{}');
      return Object.fromEntries(campos.map(c=>[c,typeof d[c]==='string'?d[c].slice(0,800):'']));
    }catch{return {}}
  }
  const avance=d=>campos.filter(c=>d[c]?.trim()).length;
  const progreso=d=>campos.map((c,i)=>`<i class="${i<avance(d)?'hecho':''}"></i>`).join('');
  function linux({t,icon,link,externo,esc}){
    const u=t.oficio,d=leer(actual),[nom,url]=piezas[actual];
    const cab=(ic,s)=>`<header><h2>${icon(ic)}${s}</h2></header>`;
    const item=(k,n)=>`<button class="pieza" data-pieza="${k}" aria-pressed="${k===actual}">
        <span>${n}</span><small>${u[k]}</small><span class="tramos" aria-hidden="true" data-bar="${k}">${progreso(leer(k))}</span></button>`;
    const apunte=c=>`<label>${u[c]}<textarea name="${c}" rows="2" maxlength="800" placeholder="${u[c+'Ex']}">${esc(d[c]||'')}</textarea></label>`;
    return `<div class="intro intro-oficio"><div><h1>${u.title}</h1><p>${u.lead}</p></div>${link('cv',t.cv,'text','git')}</div>
    <div id="oficio" class="oficio">
      <div class="piezas area">${cab('tool',u.components)}<div class="piezas-lista">${Object.entries(piezas).map(([k,[n]])=>item(k,n)).join('')}</div>
      <section class="donde"><h3>${u.help}</h3><p>${u.helpBody}</p>${externo('https://www.debian.org/devel/wnpp/','Debian · WNPP','text')}</section></div>
      <section class="area relevo" tabindex="-1">${cab('checklist',u.sheet)}
        <div class="trabajo"><div class="spread"><h3>${nom}</h3>${externo(url,u.projectLink,'text')}</div>
        <p>${u[actual+'Test']}</p>
        <div class="linea-progreso">${u.fields}<span id="total-campos">${avance(d)} / 4</span></div>
        <div class="guia">${campos.map(apunte).join('')}</div>
        <div class="actions"><button type="button" data-tarea="json" class="btn red">${icon('download')}${u.export}</button>
        <button type="button" data-tarea="clear" class="text">${u.clear}</button></div>
        <p class="fine" id="localidad" role="status">${temporal.has(actual)?t.temporary:u.exercise}</p>
        <button type="button" class="text registrar" data-tarea="credit">${icon('git')}${u.record}</button></div>
      </section>
      <aside class="area casos-linux">${cab('lib',u.cases)}${Object.entries(guias).map(([k,[nombre,dir]])=>
        `<article>${externo(esc(dir),nombre,'text')}<p>${u[k]}</p></article>`).join('')}</aside>
    </div>`;
  }
  function iniciarLinux(raiz,{t,abrirProyecto,pintar,bajar}){
    const $=s=>raiz.querySelector(s);
    raiz.addEventListener('input',ev=>{
      if(!campos.includes(ev.target.name))return;
      const d=leer(actual);d[ev.target.name]=ev.target.value;
      try{
        localStorage.setItem(clave+actual,JSON.stringify(d));temporal.delete(actual);
        $('#localidad').textContent=t.oficio.saved+' · '+t.oficio.exercise;
      }catch{temporal.set(actual,d);$('#localidad').textContent=t.temporary}
      $('#total-campos').textContent=avance(d)+' / 4';
      $('[data-bar="'+actual+'"]').innerHTML=progreso(d);
    });
    raiz.addEventListener('click',ev=>{
      const btn=ev.target.closest('button');if(!btn)return;
      const k=btn.dataset.pieza,tarea=btn.dataset.tarea;
      if(Object.hasOwn(piezas,k)){
        actual=k;pintar();
        const movil=window.matchMedia('(max-width: 850px)').matches;
        const foco=document.querySelector(movil?'.relevo':'[data-pieza="'+k+'"]');
        foco.focus({preventScroll:true});if(movil)foco.scrollIntoView({block:'start'});
      }else if(tarea==='clear'&&window.confirm(t.oficio.clearAsk)){
        try{localStorage.removeItem(clave+actual);temporal.delete(actual);pintar();document.querySelector('.guia textarea').focus()}
        catch{$('#localidad').textContent=t.oficio.storage}
      }else if(tarea==='credit')abrirProyecto(actual);
      else if(tarea==='json')bajar('Fox-Linux-'+actual+'.json',{formato:'fox-guild.linux.v1',pieza:actual,
        proyecto:piezas[actual][0],fuente:piezas[actual][1],fecha:new Date().toISOString(),practica:leer(actual)});
    });
  }
  return {linux,iniciarLinux,elegir:k=>{if(Object.hasOwn(piezas,k))actual=k}};
})();
