import {emptyWorkspace,putCatalog,restoreWorkspace,listRecords,filterRecords,getStats,saveReview,exportReady,keyOf,WORKSPACE} from './review-core.js';
const $=id=>document.getElementById(id), storageKey='fox-malapinta.review.local.v1';
const branches={datos:'Datos',sistemas:'Sistemas',monitorizacion:'Monitorización',analisis_riesgos:'Análisis de riesgos'};
const states={pendiente:'Pendiente',corregir:'Corregir',duplicado:'Duplicado',listo:'Segunda revisión'};
let work=emptyWorkspace(),selected=null,page=1,dirty=false;
const pageSize=40;
function message(txt,error=false){$('message').textContent=txt;$('message').className=error?'error':'success'}
try{const saved=localStorage.getItem(storageKey);if(saved)work=restoreWorkspace(JSON.parse(saved));}catch{message('No se pudo recuperar el cuaderno guardado. Importa una copia de seguridad.',true)}
function persist(){try{localStorage.setItem(storageKey,JSON.stringify(work));return true}catch{message('No se pudo guardar en el navegador. Exporta el cuaderno antes de cerrar.',true);return false}}
const make=(tag,txt,cls)=>{const el=document.createElement(tag);if(txt!==undefined)el.textContent=txt;if(cls)el.className=cls;return el};
const rows=()=>listRecords(work);
const filters=()=>({q:$('search').value,kind:$('kind').value,branch:$('branch').value,status:$('status').value,duplicates:$('duplicates').checked});
function renderList(){
  const all=rows(),stats=getStats(all);
  $('m-alerts').textContent=stats.alerts;$('m-maint').textContent=stats.maintenance;$('m-families').textContent=stats.groups;
  $('m-dupes').textContent=stats.exactDuplicates;$('m-ready').textContent=stats.status.listo;
  const matched=filterRecords(all,filters()),totalPages=Math.max(1,Math.ceil(matched.length/pageSize));
  page=Math.min(page,totalPages);$('count').textContent=matched.length+' de '+all.length;
  $('page').textContent=page+' / '+totalPages;$('prev').disabled=page===1;$('next').disabled=page===totalPages;
  const list=$('case-list');list.replaceChildren();
  if(!matched.length){list.append(make('p',all.length?'No hay casos que coincidan con los filtros.':'Importa los JSON para empezar.','notice'));return}
  for(const r of matched.slice((page-1)*pageSize,page*pageSize)){
    const b=make('button',undefined,'case-row');b.type='button';b.setAttribute('aria-pressed',String(selected===r.key));
    b.append(make('span',r.original.codigo+' · '+branches[r.original.disciplina],'case-meta'),make('span',r.title,'case-title'),make('span',states[r.status]+(r.similar>1?' · Familia '+r.similar+' · Idénticos '+r.identical:''),'case-summary'));
    b.addEventListener('click',()=>select(r.key));list.append(b);
  }
}
function select(key){if(dirty&&!confirm('Hay cambios sin guardar. ¿Cambiar de ficha?'))return;dirty=false;selected=key;renderList();renderDetail();if(window.innerWidth<=960)$('detail').scrollIntoView({block:'start',behavior:'smooth'})}
function addKV(dl,k,v){if(v===undefined||v===null)return;let display=Array.isArray(v)?v.join('\n'):typeof v==='object'?Object.entries(v).map(([a,b])=>a+': '+b).join('\n'):String(v);dl.append(make('dt',k),make('dd',display));}
function renderDetail(){
  const all=rows(),r=all.find(x=>x.key===selected);$('empty').hidden=!!r;$('detail').hidden=!r;
  if(!r)return;
  $('case-code').textContent=r.original.codigo;$('case-title').textContent=r.title;$('case-branch').textContent=branches[r.original.disciplina];$('save-msg').textContent='';$('save-msg').className='';
  const original=$('original');original.replaceChildren();
  for(const [k,v] of Object.entries(r.original)){if(!['codigo','disciplina','titulo','nombre'].includes(k))addKV(original,k,v)}
  const family=all.filter(x=>x.group===r.group);$('group-summary').textContent='Familia: '+family.length+' ficha(s), '+r.identical+' idéntica(s); incluido este registro';
  const exactPending=family.filter(f=>f.key!==r.key&&f.signature===r.signature&&f.status==='pendiente');$('mark-duplicates').hidden=!exactPending.length||r.status==='duplicado';$('mark-duplicates').textContent='Marcar '+exactPending.length+' copias exactas como duplicadas de '+r.original.codigo;
  const area=$('family');area.replaceChildren();for(const f of family){const item=make('div',undefined,'family-row');const info=make('span',f.original.codigo+' · '+states[f.status]+(f.signature===r.signature?' · exacta':' · variante'),f.signature===r.signature?'same':'');item.append(info);if(f.key!==r.key){const b=make('button','Abrir');b.type='button';b.addEventListener('click',()=>select(f.key));item.append(b)}area.append(item)}
  const form=$('editor');form.reset();const canonical=form.elements.canonico;canonical.replaceChildren(make('option','Seleccionar otro caso'));canonical.firstElementChild.value='';
  for(const f of family.filter(f=>f.key!==r.key)){const op=make('option',f.original.codigo);op.value=f.original.codigo;canonical.append(op)}
  form.elements.titulo.value=r.title;form.elements.clasificacion.value=r.original.demo===true?'simulado':'';
  for(const [k,v] of Object.entries(r.review||{})){const control=form.elements.namedItem(k);if(control&&typeof v==='string')control.value=v;else if(control?.type==='checkbox'&&typeof v==='boolean')control.checked=v}
  [...form.elements.cruce.options].forEach(o=>{o.disabled=o.value===r.original.disciplina});
  if(r.review?.desactualizada){$('save-msg').textContent='Origen modificado: revisa de nuevo antes de aprobar.';$('save-msg').className='error'}
  dirty=false;
}
$('editor').addEventListener('input',()=>dirty=true);
$('editor').addEventListener('submit',ev=>{ev.preventDefault();try{work=saveReview(work,selected,Object.fromEntries(new FormData(ev.currentTarget)));dirty=false;const saved=persist();renderList();renderDetail();$('save-msg').textContent=saved?'Revisión guardada en este navegador.':'Revisión en memoria; expórtala.';$('save-msg').className=saved?'success':'error';
if(ev.submitter?.id==='save-next'){const candidates=filterRecords(rows(),{...filters(),status:'pendiente'}),next=candidates.find(x=>x.key!==selected);if(next)select(next.key);else message('No quedan otros casos pendientes en estos filtros.')}}catch(e){$('save-msg').textContent=e.message;$('save-msg').className='error'}});
$('mark-duplicates').onclick=()=>{
  if(dirty){message('Guarda primero los cambios de la ficha seleccionada.',true);return}
  const all=rows(),r=all.find(x=>x.key===selected);if(!r||r.status==='duplicado')return;
  const copies=all.filter(f=>f.key!==r.key&&f.group===r.group&&f.signature===r.signature&&f.status==='pendiente');
  if(!copies.length||!confirm('Marcar '+copies.length+' copias idénticas como duplicadas de '+r.original.codigo+'? Conservaremos los registros originales.'))return;
  let next=work;for(const f of copies){next=saveReview(next,f.key,{...f.review,estado:'duplicado',canonico:r.original.codigo,nota:'Coincidencia exacta del contenido salvo el código; revisión de familia.'});}
  work=next;dirty=false;const saved=persist();renderList();renderDetail();if(saved)message(copies.length+' duplicados guardados; no se ha eliminado ninguna ficha.');
};
$('files').addEventListener('change',async ev=>{
  if(dirty&&!confirm('Hay cambios sin guardar. ¿Importar archivos?')){ev.target.value='';return}
  const files=[...ev.target.files];if(!files.length)return;
  let next=work;try{for(const f of files){if(f.size>4*1024*1024)throw Error('Archivo demasiado grande: '+f.name);const j=JSON.parse(await f.text());if(j.formato===WORKSPACE){if(files.length!==1)throw Error('Importa el cuaderno completo por separado.');if(rows().length&&!confirm('¿Sustituir el cuaderno local por el archivo importado?'))return;next=restoreWorkspace(j)}else next=putCatalog(next,j)}
  work=next;dirty=false;page=1;selected=null;const saved=persist();renderList();renderDetail();if(saved)message('Importación local completada: '+rows().length+' fichas. Ningún dato se ha enviado.');}
  catch(e){message('Importación cancelada: '+e.message,true)}finally{ev.target.value=''}
});
for(const id of ['search','kind','branch','status','duplicates'])$(id).addEventListener(id==='search'?'input':'change',()=>{page=1;renderList()});
$('prev').onclick=()=>{page=Math.max(1,page-1);renderList()};$('next').onclick=()=>{page++;renderList()};
function download(obj,name){const a=make('a');a.href=URL.createObjectURL(new Blob([JSON.stringify(obj,null,2)+'\n'],{type:'application/json'}));a.download=name;document.body.append(a);a.click();setTimeout(()=>{URL.revokeObjectURL(a.href);a.remove()},1000)}
$('export-work').onclick=()=>download(work,'fox-cuaderno-revision.json');
$('export-ready').onclick=()=>{const ready=exportReady(work);if(!ready.total){message('Todavía no hay fichas listas para segunda revisión.',true);return}download(ready,'fox-casos-segunda-revision.json')};
$('clear').onclick=()=>{if(!confirm('¿Vaciar solo este cuaderno local? Exporta una copia primero si quieres conservarlo.'))return;work=emptyWorkspace();try{localStorage.removeItem(storageKey)}catch{}selected=null;dirty=false;page=1;renderList();renderDetail();message('Cuaderno local vacío.')};
window.addEventListener('beforeunload',ev=>{if(dirty){ev.preventDefault();ev.returnValue=''}});
renderList();renderDetail();
