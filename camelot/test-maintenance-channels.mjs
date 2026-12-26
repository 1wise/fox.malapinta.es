import {test} from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import vm from 'node:vm';
const read=p=>readFileSync(new URL('../'+p,import.meta.url),'utf8');
const json=p=>JSON.parse(read(p));
test('Canales oficiales: esquema independiente, URL de alta opcional y correspondencia exacta',()=>{
 const data=json('src/datos/canales-mantenimiento.json');
 assert.equal(data.formato,'fox-guild.mantenimiento-canales.v1');
 assert.equal(data.proyectos.length,17);
 const ids=new Set();
 for(const p of data.proyectos){
   assert(!ids.has(p.id));ids.add(p.id);
   assert.equal(p.estado,p.canales.length?'verificado':'sin_canal_verificado');
   for(const c of p.canales){
     for(const key of ['urlCanal','urlFuente','urlSuscripcion']){
       if(key==='urlSuscripcion'&&c[key]===null)continue;
       const u=new URL(c[key]);assert.equal(u.protocol,'https:');
       assert(!u.username&&!u.password&&!u.port&&!u.search);
     }
     assert.equal(c.urlSuscripcion===null,c.metodoSuscripcion==='no_verificado');
     assert.match(c.verificadoEl,/^20\d\d-\d\d-\d\d$/);
   }
 }
 const top=json('src/catalogo-top144/top144-mantenimiento.json').piezas;
 assert.equal(top.length,144);assert.equal(new Set(top.map(x=>x.codigo)).size,144);
 const known=new Set(data.proyectos.flatMap(p=>p.coincidenciasExactas));
 assert.equal(top.filter(p=>known.has(p.nombre)).length,124);
 const linked=new Set(data.proyectos.filter(p=>p.canales.length).flatMap(p=>p.coincidenciasExactas));
 assert.equal(top.filter(p=>linked.has(p.nombre)).length,80);
 assert.equal(data.proyectos.reduce((n,p)=>n+p.canales.length,0),15);
 assert(!known.has('base de datos de inventario (datos)'));assert(!known.has('cron timers (monitorizacion)'));
 assert.deepEqual(json('src/datos/canales-mantenimiento.json'),json('public-native/datos/canales-mantenimiento.json'));
 const ctx=vm.createContext({URL,localStorage:{getItem:()=>null,setItem(){}}});
 vm.runInContext(read('public-native/datos.js')+'\n'+read('public-native/colecciones.js')+'\nthis.C=Colecciones;this.D=GUILD;',ctx);
 const opts={t:ctx.D.ui.es,icon:()=>'',link:(k,label)=>'<a>'+label+'</a>',esc:s=>String(s).replace(/[<>&"]/g,''),recurso:(x,n)=>'<a href="'+x+'">'+n+'</a>',lang:'es',ruta:k=>'/'+k+'/',cambiar:()=>{}};
 const p=ctx.C.modelo({...opts,k:'maintenance'}).pagina();
 assert(p.includes('Canales oficiales de mantenimiento'));assert(p.includes('https://lists.postgresql.org/'));assert(p.includes('datos/canales-mantenimiento.json'));
 assert(!ctx.C.modelo({...opts,k:'alerts'}).pagina().includes('Canales oficiales de mantenimiento'));
});
