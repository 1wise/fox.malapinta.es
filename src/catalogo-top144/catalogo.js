import {emptyWorkspace,putCatalog,listRecords,filterRecords} from '../revision/review-core.js';
const $=id=>document.getElementById(id);
const labels={datos:'Datos',sistemas:'Sistemas',monitorizacion:'Monitorización',analisis_riesgos:'Análisis de riesgos'};
const make=(tag,t,cls)=>{const e=document.createElement(tag);if(t!==undefined)e.textContent=t;if(cls)e.className=cls;return e};
let rows=[];
function render(){
 const selected=filterRecords(rows,{q:$('q').value,kind:$('kind').value,branch:$('branch').value}),groups=new Map();
 for(const row of selected){if(!groups.has(row.group))groups.set(row.group,[]);groups.get(row.group).push(row)}
 $('count').textContent=groups.size+' familias · '+selected.length+' códigos';$('catalogue').replaceChildren();
 for(const r of groups.values()){
  const f=r[0],d=make('details');const title=make('summary',f.title+' · '+r.length+' código(s)');d.append(title);
  d.append(make('p',(f.kind==='alertas'?'Alerta · ':'Mantenimiento · ')+labels[f.original.disciplina]+(f.kind==='alertas'?' · Prioridad propuesta: '+[...new Set(r.map(x=>x.original.prioridadEditorial))].join(', '):' · Concepto de inventario'),'case-meta'));
  const codes=make('div',undefined,'catalogo-codes');for(const x of r){const item=make('span',x.original.codigo,'badge');codes.append(item)}d.append(codes);if($('q').value.trim())d.open=true;
  $('catalogue').append(d);
 }
 if(!selected.length)$('catalogue').append(make('p','No hay conceptos que coincidan con los filtros.','notice'));
}
for(const [id,event] of [['q','input'],['kind','change'],['branch','change']])$(id).addEventListener(event,render);
try{
 let w=emptyWorkspace();
 for(const path of ['top144-alertas.json','top144-mantenimiento.json']){
  const r=await fetch('./'+path,{cache:'no-cache'});if(!r.ok)throw Error('No se ha podido cargar '+path);w=putCatalog(w,await r.json());
 }
 rows=listRecords(w);const a=rows.filter(r=>r.kind==='alertas'),m=rows.filter(r=>r.kind==='mantenimiento');
 $('n-alerts').textContent=a.length;$('n-maint').textContent=m.length;$('g-alerts').textContent=new Set(a.map(x=>x.group)).size;$('g-maint').textContent=new Set(m.map(x=>x.group)).size;render();
}catch(e){$('count').textContent='Catálogo no disponible';$('catalogue').append(make('p',e.message,'error'))}
