// Timestamp: 2026-12-25 | Version: G1.4 | Author & Credits: https://www.alawise.es/1-s
import assert from 'node:assert/strict';
import {readFileSync, existsSync} from 'node:fs';
import {createHash} from 'node:crypto';
import {createRequire} from 'node:module';
import {runInNewContext} from 'node:vm';
import {fileURLToPath} from 'node:url';
process.chdir(fileURLToPath(new URL('.',import.meta.url)));
const control=createRequire(import.meta.url)('./src/control.js');
const dir='public/';
const text=p=>readFileSync(dir+p,'utf8'), data=p=>JSON.parse(text(p+'.json'));
const cat=data('datos/catalogo'),esq=data('esquemas/catalogo'),casos=cat.avisos;
const parse=s=>control.leer(s,cat,esq),leer=o=>parse(JSON.stringify(o));
assert.deepEqual(leer(cat).cat,cat);
assert.deepEqual(leer({...cat,avisos:[casos[0]]}).cat.avisos,[casos[0]]);
for(const f of casos)assert.deepEqual(leer(f).cat,cat);
const antes=JSON.stringify(cat);
for(const mal of ['{','null','['+' '.repeat(128001)+']',JSON.stringify({...cat,avisos:[]}),
  JSON.stringify({...cat,avisos:[casos[1],casos[1]]}),
  JSON.stringify({...casos[1],revision:0}),JSON.stringify({...casos[0],titulo:'<b>test</b>'}),
  JSON.stringify({...casos[0],titulo:'   '}),JSON.stringify({...casos[2],procedencia:[]}),
  JSON.stringify({...casos[1],id:'fake'}),JSON.stringify({...casos[1],extra:true})]){
  assert.throws(()=>parse(mal));
  assert.equal(JSON.stringify(cat),antes);
}
let nota={formato:'fox-guild.note.g1',id:casos[2].id,revision:1,fecha:'2026-12-25T12:00:00.000Z',conclusion:'La prueba solo cubre la sala norte.',laboratorio:true};
assert.deepEqual(leer(nota).nota,nota);assert.throws(()=>leer({...nota,revision:2}));
assert.deepEqual(control.filtrar(casos,{q:'ECHO',categoria:'mensajes',prioridadEditorial:'baja',estado:'cotejo'}),[casos[2]]);
assert.equal(control.filtrar(casos,{q:'actualizacion'}).length,1);
assert.equal(control.filtrar(casos,{q:'reloj',estado:'abierto'}).length,0);
assert.equal(control.filtrar(casos,{q:''}).length,3);
for(const lab of [false,true]){
  const g=control.grafo(casos[2],lab);assert.equal(g.menciones,2);assert.equal(g.raices,1+Number(lab));
}
for(const l of ['ca','fr','en']){
  assert.deepEqual(Object.keys(data('i18n/'+l)),Object.keys(data('i18n/es')));
  const dic=data('datos/'+l);
  for(const f of casos){
    assert.equal(dic[f.codigo].original,f.id);
    assert.equal(dic[f.codigo].revisionOrigen,f.revision);
    assert.equal(dic[f.codigo].asistida,true);
    assert.deepEqual(Object.keys(dic[f.codigo]),Object.keys(data('datos/ca')[f.codigo]));
  }
}
const sha=(v,enc='hex')=>createHash('sha256').update(v).digest(enc);
for(const [p,h] of Object.entries(data('manifiesto').archivos))assert.equal(sha(readFileSync(dir+p)),h,p);
const file=text('guild-offline.html');
assert.ok(!/<script[^>]*\bsrc=|url\((?!data:)|<link[^>]*href="(?!data:)/i.test(file.split('<script>')[0]));
assert.ok(file.includes("connect-src 'none'"));
const code=file.split('<script>')[1].split('</script>')[0];
assert.ok(file.includes("'sha256-"+sha(code,'base64')+"'"));
// Reopen the exact inlined code without a network, a storage API or an origin.
for(const lang of ['es','ca','fr','en']){
  for(const route of ['','tablon','analista','academia','carta','comunidad','biblioteca','federacion','descargas']){
    const path=(route?route+'/':'')+'index.html';
    assert.ok(existsSync(dir+path));
    const root={addEventListener(){}};
    const ctx={location:{hash:'#/'+(route?route+'/':'')},window:{addEventListener(){}},
      document:{documentElement:{},querySelector:()=>root,addEventListener(){}},
      localStorage:{getItem:()=>JSON.stringify({lang})},URL,Intl,TextEncoder};
    runInNewContext(code,ctx,{timeout:1500});
    assert.ok(root.innerHTML.includes('<h1>')&&!root.innerHTML.includes('undefined'),path);
    assert.equal(ctx.document.documentElement.lang,lang);
    assert.equal(root.innerHTML.includes('membershipP'),false);
    const pie=root.innerHTML.split('<footer>')[1];
    const trad=data('i18n/'+lang);
    for(const k of ['downloads','training','repository','course'])assert.ok(pie.includes(trad[k]),k);
    for(const href of ['#/descargas/','#/academia/','https://github.com/1wise/fox.malapinta.es',
        'https://fox.t42.pro/descargas.html','https://www.alawise.es/1-s'])
      assert.ok(pie.includes('href="'+href+'"'),href);
    if(route==='descargas'){
      assert.ok(root.innerHTML.includes('git clone https://github.com/1wise/fox.malapinta.es.git'));
      assert.ok(root.innerHTML.includes('data-res="datos/catalogo.json"'));
      assert.ok(!root.innerHTML.includes('data-res="guild-offline.html"'));
    }
    if(route==='tablon')for(const c of casos)assert.ok(root.innerHTML.includes(c.codigo));
    if(route==='comunidad')assert.ok(root.innerHTML.includes(data('i18n/'+lang).membershipP));
    if(route==='biblioteca'){
      const france=data('datos/fuentes').france;
      assert.deepEqual(france.map(f=>f.id),['FR-CERT','FR-DGSE']);
      assert.equal(france[1].bulletins,undefined);
      assert.deepEqual(france[0].bulletins.map(b=>new URL(b[2]).pathname),['/alerte/','/avis/']);
      assert.ok(root.innerHTML.includes(data('i18n/'+lang).frNote));
      assert.ok(root.innerHTML.includes(data('i18n/'+lang).caNote));
      for(const f of france){
        assert.ok(root.innerHTML.includes('data-origin="'+f.id+'"'));
        assert.ok(root.innerHTML.includes(data('i18n/'+lang)[f.desc]));
        for(const [l,n,url] of [...f.links,...(f.bulletins||[])]){
          assert.equal(l,'fr');
          assert.ok(new URL(url).hostname.endsWith('.gouv.fr'));
          assert.ok(root.innerHTML.includes('hreflang="fr" href="'+url+'"'));
        }
      }
      if(lang==='fr'){
        assert.ok(root.innerHTML.indexOf('Groupe des services numériques (GSN)')<root.innerHTML.indexOf('Digital Services Group (DSG)'));
        assert.ok(root.innerHTML.includes('Bibliothèque'));
      }
      const ca=data('datos/fuentes').canada;
      assert.equal(ca.length,2);
      assert.equal(new Set(ca.map(f=>f.id)).size,2);
      assert.equal(ca.filter(f=>f.bulletins).length,1);
      for(const f of ca){
        assert.ok(root.innerHTML.includes('data-origin="'+f.id+'"'));
        assert.ok(root.innerHTML.includes(data('i18n/'+lang)[f.desc]));
        assert.deepEqual(f.links.map(x=>x[0]),['en','fr']);
        for(const [l,n,url] of [...f.links,...(f.bulletins||[])]){
          assert.ok(['www.cyber.gc.ca','www.canada.ca'].includes(new URL(url).hostname));
          assert.ok(root.innerHTML.includes('hreflang="'+l+'" href="'+url+'"'));
        }
      }
    }
    if(route==='analista')assert.ok(root.innerHTML.includes('PUB-C'));
  }
}
// Exercise the deployed routing mode without real identities or network requests.
const online=['datos','control','app'].map(k=>text(k+'.js')).join('\n');
for(const lang of ['es','ca','fr','en']){
  for(const path of ['','tablon','analista','academia','carta','comunidad','biblioteca','federacion','cuenta','descargas']){
    const root={addEventListener(){}}, url='/'+(path?path+'/':'');
    const ctx={location:{pathname:url},window:{addEventListener(){}},iniciarCuenta(){},
      document:{documentElement:{},currentScript:{src:'https://example.invalid/app.js'},querySelector:()=>root,addEventListener(){}},
      localStorage:{getItem:()=>JSON.stringify({lang})},URL,Intl,TextEncoder};
    runInNewContext(online,ctx,{timeout:1500});
    const pie=root.innerHTML.split('<footer>')[1];
    for(const href of ['/descargas/','/academia/','https://github.com/1wise/fox.malapinta.es','https://github.com/1wise/fox.malapinta.es/archive/refs/heads/main.zip'])
      assert.ok(pie.includes('href="'+href+'"'),href);
    assert.ok(!pie.includes('undefined'));
    if(path==='descargas')assert.ok(root.innerHTML.includes('data-res="guild-offline.html"'));
  }
}
console.log('G1 OK · JSON, filters, provenance, notes, hashes, 36 offline views, 40 online views and footer links');
