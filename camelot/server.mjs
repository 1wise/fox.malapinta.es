// G1.11-camelot-rc1 | staging server. No Sites header is trusted.
import {createServer} from 'node:http';
import {readFileSync,statSync} from 'node:fs';
import {resolve,extname} from 'node:path';
import {fileURLToPath} from 'node:url';
import {abrir} from './db.mjs';
import {authenticate,identity,logout,setCookie,clearCookie} from './auth.mjs';
import {gestionar} from '../worker/guild.mjs';
import {canal} from '../worker/avatar.mjs';
const secure={'Cache-Control':'no-store','X-Content-Type-Options':'nosniff',
  'Referrer-Policy':'same-origin','X-Frame-Options':'DENY','Cross-Origin-Resource-Policy':'same-origin'};
const pages=new Set(['/','/cuenta/','/libros/','/trayectoria/','/avatar/']);
const dest=s=>pages.has(s)?s:'/cuenta/';
const html=(title,body,status=200)=>new Response(
  '<!doctype html><html lang="es"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>'+title+' · Fox Malapinta</title><link rel="stylesheet" href="/style.css"><main class="wrap" style="max-width:36rem;padding:3rem 1rem"><h1>'+title+'</h1>'+body+'<p><a href="/">Biblioteca pública / Inicio</a></p></main></html>',
  {status,headers:{...secure,'Content-Type':'text/html; charset=utf-8','Content-Security-Policy':"default-src 'none'; style-src 'self' 'unsafe-inline'; font-src 'self'; form-action 'self'; base-uri 'none'; frame-ancestors 'none'"}});
const loginForm=(to,failed=false)=>html('Acceso local · Camelot',
  '<p>Acceso con credencial facilitada por el operador del Guild. Esta sede no usa la cuenta de ChatGPT.</p>'+
  (failed?'<p role="alert">No se ha podido iniciar sesión. Verifica tu credencial o solicita ayuda al operador.</p>':'')+
  '<form method="post" action="/auth/login"><input type="hidden" name="return_to" value="'+to+'"><label>Usuario<input name="login" autocomplete="username" required maxlength="32" autocapitalize="none"></label><label>Credencial<input type="password" name="password" autocomplete="current-password" required maxlength="128"></label><button class="btn red" type="submit">Entrar</button></form>',failed?401:200);
const error=(status,code)=>Response.json({error:code},{status,headers:secure});
const redirect=(to,c)=>new Response(null,{status:303,headers:{...secure,Location:to,...(c?{'Set-Cookie':c}:{})}});
const types={'.html':'text/html; charset=utf-8','.js':'text/javascript; charset=utf-8','.css':'text/css; charset=utf-8','.json':'application/json','.svg':'image/svg+xml','.webp':'image/webp','.woff':'font/woff','.zip':'application/zip','.txt':'text/plain; charset=utf-8'};
export function crear({dbPath,origin,root=fileURLToPath(new URL('../public-native/',import.meta.url)),avatar=false}){
  const parsed=new URL(origin);
  if(parsed.origin!==origin||!(parsed.protocol==='https:'||['http://127.0.0.1','http://localhost'].some(s=>origin.startsWith(s+':'))))throw Error('Invalid GUILD_ORIGIN');
  const {db,DB}=abrir(dbPath);
  const manifest=JSON.parse(readFileSync(resolve(root,'manifiesto.json'),'utf8'));
  if(!['G1.11-camelot-rc1','G1.12-camelot-review','G1.13-camelot-catalogo','G1.14-camelot-top144','G1.15-camelot-canales-mantenimiento','G1.16-camelot-canales-mantenimiento'].includes(manifest.edicion))throw Error('Run camelot/build-native.py first');
  const files=new Set([...Object.keys(manifest.archivos),'manifiesto.json']);
  let windowStart=0,attempts=0;
  const throttle=()=>{
    if(Date.now()-windowStart>60000){windowStart=Date.now();attempts=0}
    return ++attempts>18;
  };
  async function route(req){
    const url=new URL(req.url),path=url.pathname,method=req.method;
    if(path==='/auth/login'){
      if(method==='GET')return loginForm(dest(url.searchParams.get('return_to')));
      if(method!=='POST'||req.headers.get('origin')!==origin||req.headers.get('content-type')?.split(';')[0]!=='application/x-www-form-urlencoded')return error(403,'denied');
      if(throttle())return html('Espera un minuto','<p>Demasiados intentos. Vuelve a intentarlo más tarde.</p>',429);
      const f=new URLSearchParams(await req.text()),to=dest(f.get('return_to'));
      const t=await authenticate(db,f.get('login'),f.get('password'));
      if(!t)return loginForm(to,true);
      return redirect(to,setCookie(t));
    }
    if(path==='/auth/logout'){
      if(method==='GET')return html('Cerrar sesión','<form action="/auth/logout" method="post"><button type="submit" class="btn">Cerrar sesión</button></form>');
      if(method!=='POST'||req.headers.get('origin')!==origin)return error(403,'denied');
      logout(db,req.headers.get('cookie'));return redirect('/',clearCookie);
    }
    if(path==='/api/guild'||path==='/api/guild/'){
      // These headers are created only after server-side session validation.
      // Discard all headers supplied by a browser identifying itself as Sites.
      const headers=new Headers(req.headers);
      headers.delete('oai-authenticated-user-id');headers.delete('oai-authenticated-user-email');
      const who=identity(db,headers.get('cookie'));
      if(who){headers.set('oai-authenticated-user-id',who.sid);
        headers.set('oai-authenticated-user-email',who.owner?'owner@camelot.invalid':'member@camelot.invalid')}
      const trusted=new Request(req.url,{method,headers,body:method==='POST'?await req.arrayBuffer():undefined});
      return gestionar(trusted,{DB,GUILD_OWNER_EMAIL:'owner@camelot.invalid'});
    }
    if(path==='/api/avatar'||path==='/api/avatar/'){
      if(method==='GET'||avatar)return canal(req,{DB});
      return error(503,'local-intake-disabled');
    }
    if(path.startsWith('/api/')||path.startsWith('/auth/'))return error(404,'missing');
    if(method!=='GET'&&method!=='HEAD')return error(405,'method');
    let f=path.slice(1);
    if(!f||f.endsWith('/'))f+='index.html';
    if(!files.has(f)){
      if(files.has(f+'/index.html'))return redirect(path+'/');
      return error(404,'missing');
    }
    // Only files in the build manifest, never the checkout or database.
    const p=resolve(root,f),size=statSync(p).size;
    return new Response(method==='HEAD'?null:readFileSync(p),{headers:{...secure,
      'Content-Type':types[extname(f)]||'application/octet-stream','Content-Length':String(size),
      'Cache-Control':'public, no-cache'}});
  }
  const server=createServer({requestTimeout:15000,headersTimeout:10000},async (inc,out)=>{
    try{
      if(inc.headers.host!==parsed.host||!inc.url?.startsWith('/')||inc.url.startsWith('//')){out.writeHead(400).end();return}
      const url=new URL(inc.url,origin);
      if(url.origin!==origin){out.writeHead(400).end();return}
      const cap=url.pathname.startsWith('/auth/')?4096:430000;
      if(Number(inc.headers['content-length'])>cap){out.writeHead(413).end();return}
      let total=0;const chunks=[];
      for await(const chunk of inc){total+=chunk.length;if(total>cap){out.writeHead(413).end();return}chunks.push(chunk)}
      const method=inc.method;
      if(!['GET','HEAD','POST'].includes(method)){out.writeHead(405).end();return}
      const req=new Request(url,{method,headers:inc.headers,body:method==='POST'?Buffer.concat(chunks):undefined});
      const res=await route(req);
      out.writeHead(res.status,Object.fromEntries(res.headers));
      out.end(method==='HEAD'?undefined:Buffer.from(await res.arrayBuffer()));
    }catch{if(!out.headersSent)out.writeHead(503,{'Content-Type':'application/json',...secure});out.end('{"error":"unavailable"}')}
  });
  return {server,db};
}
if(process.argv[1]&&resolve(process.argv[1])===fileURLToPath(import.meta.url)){
  const {GUILD_DB,GUILD_ORIGIN,GUILD_PORT='8046',GUILD_PUBLIC,GUILD_AVATAR_LOCAL}=process.env;
  if(!GUILD_DB||!GUILD_ORIGIN)throw Error('GUILD_DB and GUILD_ORIGIN required');
  const {server,db}=crear({dbPath:GUILD_DB,origin:GUILD_ORIGIN,root:GUILD_PUBLIC,avatar:GUILD_AVATAR_LOCAL==='1'});
  server.listen(Number(GUILD_PORT),'127.0.0.1',()=>console.log('Camelot Guild local listening on loopback'));
  const end=()=>server.close(()=>{db.close();process.exit(0)});
  process.on('SIGTERM',end);process.on('SIGINT',end);
}
