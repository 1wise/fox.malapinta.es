// Timestamp: 2026-12-26 | Version: G1.9 | Author & Credits: https://www.alawise.es/1-s
// Run next to avatar.js. The destination is pinned so an unattended job
// cannot forward its credential to an address embedded in a submitted case.
import {createHash,randomBytes} from 'node:crypto';
import {existsSync,readFileSync,writeFileSync,statSync} from 'node:fs';
import {fileURLToPath} from 'node:url';
const {default:Avatar}=await import(existsSync(new URL('./avatar.js',import.meta.url))?'./avatar.js':'../avatar.js');
const destino='https://fox-malapinta-guild.workspace-441958.chatgpt.site/api/avatar';
function clave(p){
  if(!p||!statSync(p).isFile()||(statSync(p).mode&0o077))throw Error('Se requiere un archivo de clave privado con permisos 0600.');
  const s=readFileSync(p,'utf8').trim();
  if(!/^[a-f0-9]{64}$/.test(s))throw Error('Archivo de clave incorrecto.');
  return s;
}
export async function enviar([modo,ruta,fichero],solicitar=fetch){
  if(ruta&&(modo==='--init'||modo==='--fingerprint')){
    if(modo==='--init')writeFileSync(ruta,randomBytes(32).toString('hex')+'\n',{mode:0o600,flag:'wx'});
    const huella=createHash('sha256').update(clave(ruta)).digest('hex');
    console.log('sha256:'+huella);
    return;
  }
  if(!ruta||!['--check','--send'].includes(modo))throw Error('node enviar.mjs --check lote.json | --init archivo | --fingerprint archivo | --send lote.json archivo');
  if(!statSync(ruta).isFile()||statSync(ruta).size>Avatar.max)throw Error('128000 B');
  const datos=Avatar.leer(new TextDecoder('utf-8',{fatal:true}).decode(readFileSync(ruta)));
  if(modo==='--check'){console.log(datos.lote,datos.casos.length,'OK');return}
  const r=await solicitar(destino,{method:'POST',redirect:'error',signal:AbortSignal.timeout(25000),
    headers:{'Content-Type':'application/json','X-Avatar-Key':clave(fichero)},body:JSON.stringify(datos)});
  if(!r.ok)throw Error('HTTP '+r.status);
  const d=await r.json();
  if(d.lote!==datos.lote||!['pending','approved','rejected','withdrawn'].includes(d.estado))throw Error('Respuesta inesperada');
  console.log(d.lote,d.estado);
  if(['rejected','withdrawn'].includes(d.estado))process.exitCode=2;
}
if(fileURLToPath(import.meta.url)===process.argv[1])enviar(process.argv.slice(2)).catch(e=>{
  // Suppress remote bodies, exception stacks, paths and environment values.
  const s=e.message;
  console.error(/^(\$|JSON|128000|HTTP \d|node enviar|Archivo de clave|Se requiere|Respuesta inesperada)/.test(s)?s:'Fallo de archivo o de red. Revisar rutas, permisos y conexión.');
  process.exitCode=1;
});
