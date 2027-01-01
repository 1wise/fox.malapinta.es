/** Manifest-driven runner, Maria · 2027-01-01. Reuses Ei's accepted pure classifier unchanged. */
import { createHash } from 'node:crypto';
import { readFileSync, writeFileSync, mkdirSync, existsSync, renameSync, mkdtempSync, readdirSync } from 'node:fs';
import { join, resolve, dirname } from 'node:path';
import { compileMechanical } from '../../../../work/contract/mechanical/mechanical-intelligence.ts';
import { eje_pas_nvd, cmp_reg_etq, sys_pin_nvd } from './engine/nvd_mechanical_engine.ts';

const sha=(v: string|Buffer)=>createHash('sha256').update(v).digest('hex');
const CUT='4faa9fe030c6d92729d692ab149356c6245863a9';
const ARCH='feeds/fox-archivo/current';
const MAN='8ed4f119055e9a24575d407a88b812c2b6034da46265407ed9d14f09b6bafc9e';
const CONTRACT='d82aa695783cdb81fcb157e82bd316b5d5de483f';
const ENGINE='f1a8688c2a824b463b7da5f24e929b14678aa0cd';
const ENGINE_FILE='Ei/out/2027-01-01-auditoria-nvd/engine/nvd_mechanical_engine.ts';
const SHA_ENGINE='6c51baac5e1174a2af616a28ce700971ab231333cce2cbb9d26d25b7f96c3a75';
const hex=(x:unknown,n=64)=>typeof x==='string'&&new RegExp('^[a-f0-9]{'+n+'}$').test(x);
type Entry={file:string,count:number,sha256:string};
const read=(p:string)=>readFileSync(p);
const json=(p:string)=>JSON.parse(read(p).toString('utf8'));
const write=(p:string,v:unknown)=>writeFileSync(p,JSON.stringify(v,null,2)+'\n');
const lines=(b:Buffer)=>b.toString('utf8').split(/\r?\n/).filter(Boolean);
const stream=(a:string[])=>a.length?a.join('\n')+'\n':'';
const assert=(c:unknown,m:string)=>{if(!c)throw Error(m)};
const shardId=(e:Entry)=>e.file.match(/^records\/nvd\/(\d{4}\/\d{6})\.jsonl$/)![1];
function partStream(dir:string,prefix:string,rows:string[],step:number){
 mkdirSync(dir,{recursive:true});const parts=[];const n=Math.max(1,Math.ceil(rows.length/step));
 for(let i=0;i<n;i++){const r=rows.slice(i*step,(i+1)*step),b=stream(r),file=prefix+'.part-'+String(i+1).padStart(3,'0')+'.jsonl';
 writeFileSync(join(dir,file),b);parts.push({file,lines:r.length,bytes:Buffer.byteLength(b),sha256:sha(b),order:i+1});}
 return {totalLines:rows.length,globalSha256:sha(stream(rows)),parts};
}
function verifiedInput(work:string,e:Entry){
 const p=join(work,ARCH,e.file),buf=read(p);
 assert(sha(buf)===e.sha256,'Input SHA mismatch: '+e.file);
 const ls=lines(buf);assert(ls.length===e.count,'Input count mismatch: '+e.file);
 const seen=new Set<string>();
 for(const line of ls){const r=JSON.parse(line);
 assert(r.source==='nvd'&&r.public===true&&typeof r.id==='string'&&/^CVE-\d{4}-\d{4,}$/.test(r.id)&&hex(r.rowSha256)&&!seen.has(r.id),'Source/rights/identity mismatch '+r.id);
 assert(String(r.partition)===shardId(e).split('/')[0],'Partition mismatch '+r.id);seen.add(r.id);}
 return ls;
}
function filesUnder(dir:string,prefix=''):string[]{return readdirSync(dir,{withFileTypes:true}).flatMap(e=>e.isDirectory()?filesUnder(join(dir,e.name),prefix+e.name+'/'):[prefix+e.name]).sort()}
function verifyResult(dir:string,e:Entry){
 const idx=json(join(dir,'PARTS.json')),m=json(join(dir,'manifest.json')),c=json(join(dir,'checkpoint.json')),st=json(join(dir,'estadisticas-ramas-disciplinas.json'));
 assert(idx.shard===shardId(e)&&m.shard===idx.shard&&c.shard===idx.shard&&st.shard===idx.shard,'Output shard mismatch');
 assert(m.pins.inputCommit===CUT&&m.pins.inputShardSha256===e.sha256&&m.pins.archiveManifestSha256===MAN&&m.pins.derivationManifestSha256===sys_pin_nvd.drv_sha&&m.pins.engineSha256===SHA_ENGINE&&c.recordsProcessed===e.count,'Output pin mismatch');
 const names=new Set<string>();
 for(const [k,s] of Object.entries(idx.streams) as [string,any][]){
 const chunks:Buffer[]=[];let n=0;
 for(let i=0;i<s.parts.length;i++){const part=s.parts[i];assert(part.order===i+1&&new RegExp('^'+k+'-nvd-'+idx.shard.replace('/','-')+'\\.part-\\d{3}\\.jsonl$').test(part.file),'Bad part identity');const f=join(s.directory,part.file);assert(s.directory==='parts/'+k&&!names.has(f),'Invalid part path');names.add(f);const bytes=read(join(dir,f));assert(bytes.length===part.bytes&&sha(bytes)===part.sha256&&lines(bytes).length===part.lines,'Part mismatch '+f);chunks.push(bytes);n+=part.lines;}
 assert(n===s.totalLines&&sha(Buffer.concat(chunks))===s.globalSha256,'Global stream mismatch '+k);
 }
 assert(idx.streams.associations.totalLines===e.count&&idx.streams.proposals.totalLines+idx.streams.pending.totalLines===e.count,'Accounting mismatch');
 const manifests=read(join(dir,'MANIFEST.sha256')).toString('utf8').trim().split('\n');for(const l of manifests){const mat=l.match(/^([a-f0-9]{64})  (.+)$/);assert(mat&& !mat[2].includes('..')&&!mat[2].startsWith('/'),'Invalid output manifest');assert(sha(read(join(dir,mat![2])))===mat![1],'Output manifest mismatch '+l)}
 assert(manifests.length===filesUnder(dir).filter(p=>p!=='MANIFEST.sha256').length,'Output manifest lacks files');
 return {shard:idx.shard,rows:e.count,proposals:idx.streams.proposals.totalLines,pending:idx.streams.pending.totalLines,manifestSha256:sha(read(join(dir,'MANIFEST.sha256')))};
}
function main(){
 const [w,o,...ids]=process.argv.slice(2);assert(w&&o,'Usage: node run_nvd_batch.ts WORK OUTPUT [YYYY/NNNNNN ...]');
 const work=resolve(w),out=resolve(o);const mb=read(join(work,ARCH,'manifest.json'));assert(sha(mb)===MAN,'Archive manifest SHA mismatch');
 const m=JSON.parse(mb.toString('utf8'));const entries:Entry[]=m.shards.filter((e:Entry)=>/^records\/nvd\//.test(e.file));assert(entries.length===57&&entries.reduce((s,e)=>s+e.count,0)===456182&&m.sourceCounts.nvd===456182&&new Set(entries.map(e=>e.file)).size===57,'Archive coverage mismatch');
 for(const e of entries)assert(/^records\/nvd\/\d{4}\/\d{6}\.jsonl$/.test(e.file)&&Number.isSafeInteger(e.count)&&e.count>0&&hex(e.sha256),'Invalid entry');
 const select=ids.length?entries.filter(e=>ids.includes(shardId(e))):entries.filter(e=>shardId(e)!=='2002/000001');
 assert(!ids.length||select.length===new Set(ids).size,'Unknown shard');
 const ctr=join(work,'contract'),drv=read(join(ctr,'mechanical/derivation.json'));assert(sha(drv)===sys_pin_nvd.drv_sha,'Derivation manifest mismatch');const d=JSON.parse(drv.toString('utf8'));for(const [f,h] of Object.entries(d.fileSha256))assert(sha(read(join(ctr,f)))===h,'Contract file mismatch '+f);
 assert(sha(read(join(dirname(resolve(process.argv[1])),'engine/nvd_mechanical_engine.ts')))===SHA_ENGINE,'Ei engine drift');
 const map=json(join(ctr,'data/fox-mechanical-map-v1.6.json'));assert(map.mapSha256===sys_pin_nvd.map_sha&&map.taxonomyConfigurationSha256===sys_pin_nvd.tax_sha,'Map/taxonomy pin mismatch');
 const interp=compileMechanical(map),rules=cmp_reg_etq(join(ctr,'data/tag-rules.json'));
 mkdirSync(out,{recursive:true});const report=[];
 for(const e of select){const id=shardId(e),dst=join(out,id);const input=verifiedInput(work,e);
 if(existsSync(dst)){const r=verifyResult(dst,e);console.log(JSON.stringify({...r,result:'resumed_verified'}));report.push(r);continue;}
 const a=eje_pas_nvd(input,interp,rules,map,sys_pin_nvd.drv_sha,CUT,id),b=eje_pas_nvd(input,interp,rules,map,sys_pin_nvd.drv_sha,CUT,id);
 assert(a.totalRecords===e.count&&a.lin_aso.length===e.count&&a.lin_prp.length+a.lin_pnd.length===e.count,'Accounting mismatch '+id);
 for(const key of ['lin_prp','lin_aso','lin_pnd'] as const)assert(sha(stream(a[key]))===sha(stream(b[key])),'Determinism failure '+id+' '+key);
 const parent=dirname(dst);mkdirSync(parent,{recursive:true});const staging=mkdtempSync(join(parent,'.stage-'));const streams:any={};
 for(const [k,rows,size] of [['proposals',a.lin_prp,1000],['associations',a.lin_aso,500],['pending',a.lin_pnd,1000]] as [string,string[],number][]){const dir='parts/'+k;streams[k]={directory:dir,...partStream(join(staging,dir),k+'-nvd-'+id.replace('/','-'),rows,size)};}
 write(join(staging,'PARTS.json'),{schema:'fox.ei.parts-index.v1',inputCommit:CUT,source:'nvd',shard:id,concatenationRule:'Concatenate parts in ascending numeric order (part-001, part-002, ...) to reproduce globalSha256.',streams});
 write(join(staging,'estadisticas-ramas-disciplinas.json'),{schema:'fox.ei.nvd-stats.v1',inputCommit:CUT,source:'nvd',shard:id,totalRecords:e.count,proposalsEmitted:a.lin_prp.length,pendingUnclassifiable:a.lin_pnd.length,byEditorialDiscipline:a.cnt_dsc,byBranch:Object.entries(a.cnt_ram).map(([branchId,v])=>({branchId,...v})).sort((x,y)=>y.direct-x.direct||y.total-x.total||(x.branchId<y.branchId?-1:1))});
 write(join(staging,'checkpoint.json'),{schema:'fox.ei.checkpoint.v1',inputCommit:CUT,source:'nvd',shard:id,inputFile:ARCH+'/'+e.file,inputSha256:e.sha256,derivationManifestSha256:sys_pin_nvd.drv_sha,recordsProcessed:e.count,proposalsEmitted:a.lin_prp.length,pendingUnclassifiable:a.lin_pnd.length,lastOriginalId:a.ult_id,lastRecordId:a.ult_rec,status:'verified_local_pending_publish'});
 write(join(staging,'manifest.json'),{schema:'fox.ei.nvd-audit-batch.v1',status:'pending_human_review',countsAsGameplayEvidence:false,source:'nvd',shard:id,pins:{inputCommit:CUT,inputShardPath:ARCH+'/'+e.file,inputShardSha256:e.sha256,archiveManifestSha256:MAN,contractCommit:CONTRACT,derivationManifestSha256:sys_pin_nvd.drv_sha,derivationFilesSha256:d.fileSha256,mapSha256:sys_pin_nvd.map_sha,taxonomyConfigurationSha256:sys_pin_nvd.tax_sha,engineCommit:ENGINE,enginePath:ENGINE_FILE,engineSha256:SHA_ENGINE},counts:{totalRecords:e.count,proposalsEmitted:a.lin_prp.length,pendingUnclassifiable:a.lin_pnd.length,associationsEmitted:a.lin_aso.length,byEditorialDiscipline:a.cnt_dsc},determinismCheck:{runsExecuted:2,identicalByteForByte:true},partsIndexFile:'PARTS.json'});
 writeFileSync(join(staging,'MANIFEST.sha256'),filesUnder(staging).map(p=>sha(read(join(staging,p)))+'  '+p).join('\n')+'\n');
 const r=verifyResult(staging,e);renameSync(staging,dst);report.push(r);console.log(JSON.stringify({...r,result:'verified_local_pending_publish'}));
 }
 console.log(JSON.stringify({selected:select.length,rows:report.reduce((s,e)=>s+e.rows,0),proposals:report.reduce((s,e)=>s+e.proposals,0),pending:report.reduce((s,e)=>s+e.pending,0),publication:'not_published',status:'pending_human_review'}));
}
main();
