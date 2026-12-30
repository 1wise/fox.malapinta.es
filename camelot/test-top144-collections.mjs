import {test} from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import vm from 'node:vm';
const read=p=>readFileSync(new URL('../'+p,import.meta.url),'utf8');
test('El tablón y las dos rutas nativas muestran 144 sin alterar Top20',()=>{
 const context=vm.createContext({URL,localStorage:{getItem:()=>null,setItem(){}}});
 vm.runInContext(read('public-native/datos.js')+'\n'+read('public-native/colecciones.js')+'\nthis.C=Colecciones;this.D=GUILD;',context);
 const t=context.D.ui.es;
 const opts={t,icon:()=>'',link:(k,label)=>'<a>'+label+'</a>',esc:s=>String(s).replace(/[<>&"]/g,''),recurso:()=>'',lang:'es',ruta:k=>k==='alerts'?'/alertas/':'/'+k+'/',cambiar:()=>{}};
 const bar=context.C.barra(opts);assert.equal((bar.match(/<b>144<\/b>/g)||[]).length,2);
 for(const [k,last] of [['alerts','CRIT-144'],['maintenance','LINUX-144']]){
  const p=context.C.modelo({...opts,k}).pagina();
  assert.equal((p.match(/data-atlas-ref=/g)||[]).length,144);assert(p.includes(last));
  assert(p.includes('Ver las 20 fichas anteriores'));
 }
 const pm=context.C.modelo({...opts,k:'maintenance'}).pagina();
 assert(pm.includes('Canales oficiales de mantenimiento'));
 assert(pm.includes('https://lists.postgresql.org/'));
 assert.equal(context.D.maintenanceChannels.proyectos.length,17);
 assert.equal(context.D.alertas.avisos.length,20);assert.equal(context.D.mantenimiento.piezas.length,20);
 assert.match(read('public-native/alertas/index.html'),/colecciones\.js\?v=g116/);
});
