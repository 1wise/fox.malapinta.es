// Timestamp: 2026-12-26 | Version: G1.10 | Author & Credits: https://www.alawise.es/1-s
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {runInNewContext} from 'node:vm';
import {fileURLToPath} from 'node:url';
import Avatar from './src/avatar.js';
import Control from './src/control.js';
process.chdir(fileURLToPath(new URL('.',import.meta.url)));
const texto=p=>readFileSync('public/'+p,'utf8');
const json=p=>JSON.parse(texto(p+'.json'));
const tipos=[
  ['alerts','alertas','criticas','avisos','CRIT-',{'alta':10,'media':5,'baja':5}],
  ['maintenance','mantenimiento','mantenimiento','piezas','LINUX-',{'ausente':3,'informal':10,'documentado':7}]
];
const offline=texto('guild-offline.html').split('<script>')[1].split('</script>')[0];
const codigo=texto('datos.js')+'\n'+texto('colecciones.js')+'\nthis.Col=Colecciones;this.db=GUILD';
const estado=new Map();
function sesion(){
  const ctx={localStorage:{getItem:k=>estado.get(k),setItem:(k,v)=>estado.set(k,v)},
    window:{matchMedia:()=>({matches:false})}};
  runInNewContext(codigo,ctx);
  return ctx;
}
function panel(k,lang){
  const {Col,db}=sesion(),campos={},llamadas={},archivos=[];
  const zona=s=>campos[s]??={innerHTML:'',scrollTop:0,querySelector:q=>q==='[data-cl=done]'?{focus(){}}:null,focus(){}};
  const el={nodeType:1,querySelector:zona,addEventListener:(k,f)=>llamadas[k]=f};
  const m=Col.modelo({k,lang,t:db.ui[lang],esc:String,icon:()=>'',link:()=>'',recurso:()=>'',ruta:()=>'/linux/'});
  const inicio=m.pagina();
  assert.ok(!inicio.includes('undefined'));
  assert.equal((inicio.match(/data-ref-cl=/g)||[]).length,20);
  m.iniciar(el,(...d)=>archivos.push(d));
  function pulsar(cl,refCl){llamadas.click({target:{closest:()=>({dataset:{cl,refCl}})}})}
  const buscar=value=>zona('#cl-q').oninput({target:{value}});
  const filtrar=value=>zona('#cl-nivel').onchange({target:{value}});
  const lista=()=>zona('#cl-lista').innerHTML;
  const detalle=()=>zona('#cl-detalle').innerHTML;
  return {inicio,archivos,pulsar,buscar,filtrar,lista,detalle};
}
const codigos=new Set();
for(const [k,n,fin,campo,pref,grupos] of tipos){
  const p='datos/top20-'+(k==='alerts'?'alertas-':'linux-')+fin;
  const doc=json(p),filas=doc[campo];
  assert.equal(texto(p+'.json'),readFileSync('src/'+p+'.json','utf8'));
  assert.ok(json('manifiesto').archivos[p+'.json']);
  assert.equal(filas.length,20);
  assert.equal(doc.demo,true);
  assert.throws(()=>Avatar.validar(doc));
  assert.throws(()=>Control.leer(JSON.stringify(doc),json('datos/catalogo'),json('esquemas/catalogo')));
  assert.ok(texto(n+'/index.html').includes('colecciones.js'));
  for(const [i,f] of filas.entries()){
    assert.ok(f.demo&&!codigos.has(f.codigo));
    assert.equal(f.codigo,pref+String(i+1).padStart(2,'0'));
    codigos.add(f.codigo);
    assert.ok(offline.includes(f.codigo));
    assert.doesNotMatch(JSON.stringify(f),/[<>]|https?:\/\/|@|-----BEGIN|[A-Fa-f0-9]{48}/);
    if(k==='alerts'){
      assert.equal(f.formato,'fox-guild.top20-alerta.v1');
      assert.equal(f.prioridadEditorial,i<10?'alta':i<15?'media':'baja');
      for(const nom of ['titulo','resumen','hecho','pendiente','medida'])assert.ok(f[nom].trim().length);
    }else{
      assert.equal(f.ambito,'laboratorio-simulado');
      assert.ok(f.riesgosPrincipales.length&&f.accionesEducativas.length);
      assert.ok(Number.isSafeInteger(f.factorSucesion.busFactor)&&f.factorSucesion.busFactor>0);
    }
  }
  for(const lang of ['es','ca','fr','en']){
    const v=panel(k,lang);
    assert.equal(v.inicio.includes('id="openweather"'),k==='maintenance');
    if(k==='maintenance'){
      assert.ok(v.inicio.includes('gnome-shell-extension-openweather'));
      assert.ok(v.inicio.includes('msg03498.html'));
      assert.ok(v.inicio.includes('extension/750/openweather/'));
      assert.ok(!JSON.stringify(doc).includes('openweather'));
    }
    for(const [g,num] of Object.entries(grupos)){
      v.filtrar(g);assert.equal((v.lista().match(/data-ref-cl=/g)||[]).length,num);
    }
    v.pulsar('reset');
    for(const f of filas){
      v.pulsar(null,f.codigo);
      assert.ok(v.detalle().includes(f.titulo||f.nombre));
      assert.ok(!v.detalle().includes('undefined'));
      v.pulsar('json');
      const [nombre,fich]=v.archivos.pop();
      assert.equal(nombre,f.codigo+'.json');
      assert.deepEqual(JSON.parse(JSON.stringify(fich)),f);
    }
    v.buscar('inexistente-00000');assert.ok(!v.lista().includes('data-ref-cl='));
    v.buscar(pref+'01');assert.ok(v.detalle().includes(pref+'01'));
    v.pulsar('reset');v.pulsar('next');assert.ok(v.detalle().includes(pref+'02'));
    v.pulsar('prev');v.pulsar('done');
    assert.ok(panel(k,lang).inicio.includes('data-cl="done" aria-pressed="true"'));
    v.pulsar('done');
    assert.ok(panel(k,lang).inicio.includes('data-cl="done" aria-pressed="false"'));
  }
}
assert.equal(codigos.size,40);
assert.equal(json('datos/catalogo').avisos.length,3);
assert.ok(![...codigos].some(k=>texto('avatar/ejemplo.json').includes(k)));
console.log('G1.10 OK · 40 unique exercises, four locales, filters, progress, export and separate intake.');
