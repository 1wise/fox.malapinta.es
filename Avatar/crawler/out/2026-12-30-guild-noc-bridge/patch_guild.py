"""Patch the exact live Guild G1.14 presentation; verify and renew manifest."""
import hashlib,json,re,sys
from pathlib import Path
APP_SHA='111f682e915ea9f934618b0cd64bd2123a374e3375cfcc5417629a751ebd97d0'
INDEX_SHA='70d1de969f9243a9b91465983e93d223add478618befd777c56b6893d2888d05'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def patch(root):
    root=Path(root).resolve()
    manifest=root/'manifiesto.json'
    m=json.loads(manifest.read_text());a=m['archivos']
    assert m['edicion']=='G1.14-camelot-top144' and sha(root/'app.js')==APP_SHA and sha(root/'index.html')==INDEX_SHA,'No es la edición G1.14 comprobada'
    for f,h in a.items():
        p=root/f
        assert p.resolve().is_relative_to(root) and p.is_file() and sha(p)==h,'Hash anterior diferente: '+f
    p=root/'app.js';s=p.read_text()
    marker="const revisionLink=()=>"
    extra="""const nocText={es:['Observatorio documental','Referencias reales publicadas por FOX Ask-Jeeves; no son casos del Atlas.','Ver referencias','No disponible','referencias distintas','fichas enriquecidas'],ca:['Observatori documental','Referències publicades per FOX Ask-Jeeves; no són casos de l’Atlas.','Veure referències','No disponible','referències diferents','fitxes enriquides'],fr:['Observatoire documentaire','Références publiées par FOX Ask-Jeeves ; ce ne sont pas des cas fictifs de l’Atlas.','Voir les références','Indisponible','références distinctes','fiches enrichies'],en:['Documentary observatory','References published by FOX Ask-Jeeves, not fictional Atlas cases.','View references','Unavailable','distinct references','enriched records']};
const nocHref=()=> (archivo?'https://fox.malapinta.es':'')+'/noc-observatorio.html?lang='+lang;
const nocLink=()=> '<a href="'+nocHref()+'">'+nocText[lang][0]+'</a>';
function nocSummary(){
  if(archivo||!['home','board','lib','alerts','maintenance'].includes(pag))return;
  const main=$('#main');if(!main)return;
  const l=nocText[lang],section=document.createElement('section');section.className='box '+(pag==='home'?'wrap':'');section.setAttribute('aria-label',l[0]);
  const h=document.createElement('h2');h.textContent=l[0];section.append(h);
  const desc=document.createElement('p');desc.textContent=l[1];section.append(desc);
  const status=document.createElement('p');status.setAttribute('role','status');status.textContent='…';section.append(status);
  const more=document.createElement('a');more.className='btn';more.href=nocHref();more.textContent=l[2];section.append(more);
  let after=main.querySelector(pag==='home'?'.portada':'.intro');if(after)after.after(section);else main.prepend(section);
  fetch('/noc-observatorio.json?page=1',{credentials:'omit',cache:'no-store'}).then(r=>{if(!r.ok)throw Error('indisponible');return r.json()}).then(d=>{
    if(!section.isConnected)return;
    if(!Number.isInteger(d.totalDistinct)||!Number.isInteger(d.enrichedCount)||!Array.isArray(d.entries)||typeof d.generatedAt!=='string')throw Error('invalid snapshot');
    status.textContent=d.totalDistinct+' '+l[4]+' · '+d.enrichedCount+' '+l[5]+' · '+d.generatedAt;
    const ul=document.createElement('ul');
    for(const item of d.entries.slice(0,5)){
      if(!item||typeof item.title!=='string'||!(/^[a-f0-9]{64}$/).test(item.id)||typeof item.publisher!=='string')continue;
      const li=document.createElement('li'),a=document.createElement('a');
      a.href='/noc-observatorio.html?lang='+lang+'&ficha='+item.id;
      a.textContent=item.title.slice(0,240);li.append(a,document.createTextNode(' · '+item.publisher.slice(0,100)));ul.append(li);
    }
    section.insertBefore(ul,more);
  }).catch(()=>{if(section.isConnected)status.textContent=l[3]});
}
"""
    assert s.count(marker)==1;s=s.replace(marker,extra+marker)
    assert s.count('${revisionLink()}</div></details>')==2
    s=s.replace('${revisionLink()}</div></details>','${revisionLink()}${nocLink()}</div></details>')
    s=s.replace("${externo('https://fox.t42.pro/',t.saga)}</div>","${externo('https://fox.t42.pro/',t.saga)}${nocLink()}</div>",1)
    marker='  raiz.innerHTML=cabecera()+'
    lines=s.splitlines(keepends=True)
    matches=[i for i,z in enumerate(lines) if z.startswith(marker)]
    assert len(matches)==1
    lines.insert(matches[0]+1,'  nocSummary();\n')
    s=''.join(lines);p.write_text(s)
    for f in list(a):
        p=root/f
        if not f.endswith('index.html'):continue
        z=p.read_text(encoding='utf-8')
        if '<div id="site"></div>' not in z or 'app.js?v=g114' not in z:continue
        z=z.replace('app.js?v=g114','app.js?v=g114-noc1')
        link='<p><a href="/noc-observatorio.html">Observatorio documental en vivo / Live observatory</a></p>'
        assert '</noscript>' in z
        z=z.replace('</noscript>',link+'</noscript>',1)
        p.write_text(z)
    for f in a:a[f]=sha(root/f)
    m['edicion']='G1.14-camelot-top144-noc1';m['fecha']='2026-12-30'
    manifest.write_text(json.dumps(m,ensure_ascii=False,indent=2,sort_keys=True)+'\n')
    print('Guild integrado, manifiesto actualizado:',len(a),'archivos')
if __name__=='__main__':patch(sys.argv[1])
