// G1.11-camelot-rc1 | local identities, provisioned from the console.
import {randomBytes, randomUUID, scrypt, timingSafeEqual, createHash} from 'node:crypto';
import {promisify} from 'node:util';
const derive=promisify(scrypt), opts={N:131072,r:8,p:1,maxmem:180*1024*1024};
const digest=s=>createHash('sha256').update(s).digest('hex');
const cookie='__Host-fox_session', lifetime=8*60*60;
export const valido=s=>typeof s==='string'&&/^[a-z0-9][a-z0-9_-]{2,31}$/.test(s);
const random=()=>randomBytes(32).toString('base64url');
async function hashed(password,salt){return Buffer.from(await derive(password,salt,32,opts)).toString('hex')}
export async function provision(db,login,owner=false,rotate=false){
  if(!valido(login))throw Error('login: 3–32 lowercase letters, digits, _ or -');
  const existing=db.prepare('SELECT sid,owner FROM local_identity WHERE login=?').get(login);
  if(rotate?!existing:!!existing)throw Error('identity exists or is missing');
  const password=random(),salt=randomBytes(32).toString('hex'), verifier=await hashed(password,salt);
  db.exec('BEGIN IMMEDIATE');
  try{
    if(rotate){
      db.prepare('UPDATE local_identity SET salt=?,verifier=? WHERE sid=?').run(salt,verifier,existing.sid);
      db.prepare('DELETE FROM local_session WHERE sid=?').run(existing.sid);
    }else db.prepare('INSERT INTO local_identity(sid,login,salt,verifier,owner) VALUES(?,?,?,?,?)')
      .run('local-'+randomUUID(),login,salt,verifier,Number(owner));
    db.exec('COMMIT');
  }catch(e){db.exec('ROLLBACK');throw e}
  return password;
}
let pending=0;
export async function authenticate(db,login,password){
  if(!valido(login)||typeof password!=='string'||password.length<16||password.length>128)return null;
  if(pending>=2)return null;
  pending++;
  try{
    const row=db.prepare('SELECT sid,salt,verifier FROM local_identity WHERE login=?').get(login);
    const hash=await hashed(password,row?.salt||'0'.repeat(64));
    if(!row||!timingSafeEqual(Buffer.from(hash,'hex'),Buffer.from(row.verifier,'hex')))return null;
    // Rotation during scrypt must not issue a fresh session for old credentials.
    const token=random(), now=Math.floor(Date.now()/1000);
    db.exec('BEGIN IMMEDIATE');
    try{
      if(!db.prepare('SELECT 1 FROM local_identity WHERE sid=? AND verifier=?').get(row.sid,row.verifier)){db.exec('ROLLBACK');return null}
      db.prepare('DELETE FROM local_session WHERE expires<=?').run(now);
      db.prepare('DELETE FROM local_session WHERE sid=?').run(row.sid);
      db.prepare('INSERT INTO local_session VALUES(?,?,?)').run(digest(token),row.sid,now+lifetime);
      db.exec('COMMIT');
    }catch(e){db.exec('ROLLBACK');throw e}
    return token;
  }finally{pending--}
}
function token(header){
  const m=(header||'').split(';').map(v=>v.trim()).filter(v=>v.startsWith(cookie+'='));
  if(m.length!==1)return null;
  const v=m[0].slice(cookie.length+1);
  return /^[A-Za-z0-9_-]{43}$/.test(v)?v:null;
}
export function identity(db,header){
  const v=token(header);
  return v?db.prepare('SELECT i.sid,i.owner FROM local_session s JOIN local_identity i ON i.sid=s.sid WHERE s.digest=? AND s.expires>?')
    .get(digest(v),Math.floor(Date.now()/1000))||null:null;
}
export function logout(db,header){
  const v=token(header);if(v)db.prepare('DELETE FROM local_session WHERE digest=?').run(digest(v));
}
export const setCookie=t=>cookie+'='+t+'; Path=/; Secure; HttpOnly; SameSite=Strict; Max-Age='+lifetime;
export const clearCookie=cookie+'=; Path=/; Secure; HttpOnly; SameSite=Strict; Max-Age=0';
