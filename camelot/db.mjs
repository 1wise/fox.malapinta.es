// G1.11-camelot-rc1 | https://www.alawise.es/1-s
import {DatabaseSync, backup} from 'node:sqlite';
import {readFileSync, readdirSync, chmodSync, mkdtempSync, rmSync, linkSync} from 'node:fs';
import {fileURLToPath} from 'node:url';
import {resolve,dirname,join} from 'node:path';
const migrations=fileURLToPath(new URL('../drizzle/',import.meta.url));
export function abrir(path){
  process.umask(0o077);
  const db=new DatabaseSync(resolve(path));
  chmodSync(resolve(path),0o600);
  db.exec('PRAGMA foreign_keys=ON; PRAGMA journal_mode=WAL; PRAGMA busy_timeout=5000;');
  db.exec('BEGIN IMMEDIATE');
  try{
    for(const f of readdirSync(migrations).filter(f=>/^000[1-4]_.*\.sql$/.test(f)).sort()){
      db.exec(readFileSync(resolve(migrations,f),'utf8'));
    }
    db.exec(`
      CREATE TABLE IF NOT EXISTS local_identity(
        sid TEXT PRIMARY KEY, login TEXT NOT NULL UNIQUE,
        salt TEXT NOT NULL, verifier TEXT NOT NULL,
        owner INTEGER NOT NULL DEFAULT 0 CHECK(owner IN(0,1))
      );
      CREATE UNIQUE INDEX IF NOT EXISTS local_only_owner ON local_identity(owner) WHERE owner=1;
      CREATE TABLE IF NOT EXISTS local_session(
        digest TEXT PRIMARY KEY, sid TEXT NOT NULL REFERENCES local_identity(sid) ON DELETE CASCADE,
        expires INTEGER NOT NULL
      );
      CREATE INDEX IF NOT EXISTS local_session_expiry ON local_session(expires);
    `);
    db.exec('COMMIT');
  } catch(e){db.exec('ROLLBACK');db.close();throw e}
  // D1 compatibility, same statement and transaction semantics as repository tests.
  const DB={
    prepare(s,params=[]){
      const q=db.prepare(s);
      return {
        bind(...a){return DB.prepare(s,a)},
        first(){return q.get(...params)||null},
        all(){return {results:q.all(...params)}},
        run(){return q.columns().length?this.all():{meta:q.run(...params)}}
      };
    },
    batch(ops){
      db.exec('BEGIN IMMEDIATE');
      try{const r=ops.map(o=>o.run());db.exec('COMMIT');return r}
      catch(e){db.exec('ROLLBACK');throw e}
    }
  };
  return {db,DB};
}
export async function copia(db,path){
  // Complete and sanitize a private snapshot before publishing its filename.
  // Do not change the live sessions. A disaster restore must require sign-in.
  const target=resolve(path), tmp=mkdtempSync(join(dirname(target),'.fox-backup-'));
  const staging=join(tmp,'snapshot.sqlite');
  try {
    await backup(db,staging);
    chmodSync(staging,0o600);
    const archived=new DatabaseSync(staging);
    try {
      archived.exec('PRAGMA journal_mode=DELETE; PRAGMA secure_delete=ON; DELETE FROM local_session; VACUUM;');
      if(archived.prepare('PRAGMA integrity_check').get().integrity_check!=='ok'||archived.prepare('PRAGMA foreign_key_check').all().length)
        throw Error('Invalid snapshot');
    } finally {archived.close()}
    linkSync(staging,target); // refuses to overwrite any existing backup
  } finally {rmSync(tmp,{recursive:true,force:true})}
}
