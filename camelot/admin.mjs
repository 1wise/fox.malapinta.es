// Use a private console, never send the generated credential in a chat or log.
import {abrir,copia} from './db.mjs';
import {provision} from './auth.mjs';
import {existsSync} from 'node:fs';
const path=process.env.GUILD_DB;
if(!path)throw Error('GUILD_DB required');
const [action,arg,flag]=process.argv.slice(2);
if(!['init','create','rotate','backup','check'].includes(action))throw Error('init | create LOGIN [--owner] | rotate LOGIN | backup FILE | check');
const {db}=abrir(path);
try{
  if(action==='create'||action==='rotate'){
    if(flag&&flag!=='--owner'||action==='rotate'&&flag)throw Error('Invalid flag');
    const secret=await provision(db,arg,flag==='--owner',action==='rotate');
    console.log('Login:',arg,'\nGenerated access secret (store privately):',secret);
  }else if(action==='backup'){
    if(!arg||existsSync(arg))throw Error('Provide a fresh backup path');
    await copia(db,arg);
    console.log('Backup complete');
  }else if(action==='check'){
    const ok=db.prepare('PRAGMA integrity_check').get().integrity_check;
    if(ok!=='ok'||db.prepare('PRAGMA foreign_key_check').all().length)throw Error('Database integrity check failed');
    console.log('SQLite integrity: OK');
  }else console.log('Initialized');
}finally{db.close()}
