/** Mechanical Intelligence: pure, auditable navigation; NO model, I/O or evidence adjudication. */
export type Discipline = 'datos'|'sistemas'|'monitorizacion'|'analisis_riesgos';
export type Layer = 'fundamentos'|'hardware';
export type Branch = {discipline:Discipline;label:string;layer:Layer;anchor:string|null;primaryTags:string[];relatedTags:string[];originalFocusTag:string|null;originalStudyTags:string[]};
export type MechanicalMap = {
 schema:'fox.catedra-mechanical-map.v1';status:'proposal_not_active'|'active_contextual';version:string;mapSha256:string;taxonomyConfigurationSha256:string;
 labels:Record<string,string>;candidateTags:Record<string,{label:string;state:'candidate_not_active';aliases:string[];activationGate:string}>;
 groups:Record<string,string[]>;facetOnly:string[];requiresContextTags:string[];branches:Record<string,Branch>;
 connections:{from:string;to:string;kind:string}[];tagToBranches:Record<string,{primary:string[];related:string[]}>;
};
export type TagEvidence = Record<string,string[]>;
export type RecordInput = {recordId:string;rowSha256:string;inputCommit:string;tags:string[];tagEvidence?:TagEvidence};
export type StudyCandidate = {
 branchId:string;discipline:Discipline;layer:Layer;anchor:string|null;relation:'direct_semantic_candidate'|'requires_review';
 matchedActivePrimary:string[];matchedRelated:string[];qualifiedReasons:Record<string,string[]>;navigationOnlyTags:string[];
 relatedBranches:string[];
};
const hex=(x:unknown,n:number):x is string=>typeof x==='string'&&new RegExp('^[a-f0-9]{'+n+'}$').test(x);
const ordered=(ids:Iterable<string>)=>[...new Set(ids)].sort((a,b)=>a<b?-1:a>b?1:0);
export function validateMechanicalMap(m:MechanicalMap):void{
 if(m.schema!=='fox.catedra-mechanical-map.v1'||!['proposal_not_active','active_contextual'].includes(m.status)||!hex(m.mapSha256,64)||!hex(m.taxonomyConfigurationSha256,64))throw Error('Map contract mismatch');
 const active=Object.keys(m.labels),pending=Object.keys(m.candidateTags),all=new Set([...active,...pending]);
 if(active.length!==(m.status==='active_contextual'?180:140)||all.size!==active.length+pending.length||Object.keys(m.branches).length!==48)throw Error('Bad mapping coverage');
 const grouped=Object.values(m.groups).flat();
 if(grouped.length!==all.size||new Set(grouped).size!==all.size||grouped.some(k=>!all.has(k)))throw Error('Groups incomplete or duplicate');
 if(m.facetOnly.some(t=>!all.has(t))||m.requiresContextTags.some(t=>!all.has(t)))throw Error('Unknown facet or context tag');
 const bl=new Set(Object.keys(m.branches)),facet=new Set(m.facetOnly);
 for(const [id,b] of Object.entries(m.branches)){
  if(b.layer==='hardware'&&(!b.anchor||!bl.has(b.anchor)||m.branches[b.anchor].layer!=='fundamentos'||m.branches[b.anchor].discipline!==b.discipline))throw Error('Invalid hardware anchor: '+id);
  if(!b.primaryTags.length||b.primaryTags.some(k=>!all.has(k)||facet.has(k))||b.relatedTags.some(k=>!all.has(k))||b.relatedTags.some(k=>b.primaryTags.includes(k)))throw Error('Invalid branch tags: '+id);
  if(b.originalStudyTags.some(t=>!b.primaryTags.includes(t)&&!b.relatedTags.includes(t)))throw Error('Lost study tag: '+id);
 }
 if(m.connections.length!==67||m.connections.some(e=>!bl.has(e.from)||!bl.has(e.to)||e.from===e.to))throw Error('Invalid links');
 for(const t of all){
  const v=m.tagToBranches[t];if(!v)throw Error('Missing inverse mapping');
  for(const [kind,field] of [['primary','primaryTags'],['related','relatedTags']] as const){
   const expected=ordered(Object.keys(m.branches).filter(b=>m.branches[b][field].includes(t)));
   if(JSON.stringify(ordered(v[kind]))!==JSON.stringify(expected))throw Error('Invalid inverse map '+t);
  }
 }
}
// Current tag_engine emits lexical:field:match, editor-or-source, related:tag, documentary-metadata, source-registry:ID.
// A lexical match is a demonstrated term occurrence, NOT a proven fact or an exploitation claim.
// Structured/approved reasons can be emitted by a future audited projector, not generated arbitrarily by the LLM.
const qualifies=(reason:string)=>/^lexical:(title|summary|affected|risks|note):[^\s].{0,500}$/u.test(reason)
 || /^structured:[A-Za-z0-9_.:-]{1,100}:[^\s].{0,500}$/u.test(reason)
 || /^human-reviewed:[A-Za-z0-9_.:-]{1,100}$/u.test(reason);
/** Compile once per worker. An owned snapshot prevents post-validation mutation. */
export function compileMechanical(input:MechanicalMap){
 const m=structuredClone(input);
 validateMechanicalMap(m);
 const active=new Set(Object.keys(m.labels)),candidate=new Set(Object.keys(m.candidateTags)),facets=new Set(m.facetOnly),contextTags=new Set(m.requiresContextTags);
 const branchIds=Object.keys(m.branches),adjacent=new Map(branchIds.map(id=>[id,ordered(m.connections.flatMap(x=>x.from===id?[x.to]:x.to===id?[x.from]:[]))]));
 return function interpret(record:RecordInput){
 if(!hex(record.recordId,64)||!hex(record.rowSha256,64)||!hex(record.inputCommit,40)||!Array.isArray(record.tags)||record.tags.some(t=>typeof t!=='string'||t.length>64))throw Error('Record provenance invalid');
 const tags=new Set(record.tags);
 const observed=ordered([...tags].filter(t=>active.has(t)));
 const unresolved=ordered([...tags].filter(t=>!active.has(t)&&!candidate.has(t)));
 const inactive=ordered([...tags].filter(t=>candidate.has(t)));
 const ignoredFacets=ordered(observed.filter(t=>facets.has(t)));
 const qualified:Record<string,string[]>={};
 for(const t of observed){
  const list=record.tagEvidence&&Object.hasOwn(record.tagEvidence,t)?record.tagEvidence[t]:undefined;
  if(Array.isArray(list)){const reasons=ordered(list.filter(x=>typeof x==='string'&&qualifies(x)));if(reasons.length)qualified[t]=reasons;}
 }
 const candidates:StudyCandidate[]=[];
 const touched=ordered(observed.filter(t=>!facets.has(t)).flatMap(t=>[...m.tagToBranches[t].primary,...m.tagToBranches[t].related]));
 for(const branchId of touched){
  const b=m.branches[branchId];
  const matchedActivePrimary=ordered(b.primaryTags.filter(t=>tags.has(t)&&active.has(t)&&!facets.has(t)));
  const matchedRelated=ordered(b.relatedTags.filter(t=>tags.has(t)&&active.has(t)&&!facets.has(t)));
  if(!matchedActivePrimary.length&&!matchedRelated.length)continue;
  const supporting=ordered([...matchedActivePrimary,...matchedRelated].filter(t=>Object.hasOwn(qualified,t)));
  const directTags=matchedActivePrimary.filter(t=>Object.hasOwn(qualified,t)&&(!contextTags.has(t)||supporting.some(s=>s!==t&&!contextTags.has(s))));
  const qualifiedReasons=Object.fromEntries(directTags.map(t=>[t,qualified[t]]));
  const relatedBranches=[...adjacent.get(branchId)!];
  candidates.push({branchId,discipline:b.discipline,layer:b.layer,anchor:b.anchor,relation:directTags.length?'direct_semantic_candidate':'requires_review',matchedActivePrimary,matchedRelated,qualifiedReasons,navigationOnlyTags:ordered([...matchedActivePrimary,...matchedRelated].filter(t=>!directTags.includes(t))),relatedBranches});
 }
 // Stable order: direct route before context, then count of qualifying primary labels (never severity/person score), then ID.
 candidates.sort((a,b)=>Number(b.relation==='direct_semantic_candidate')-Number(a.relation==='direct_semantic_candidate')||Object.keys(b.qualifiedReasons).length-Object.keys(a.qualifiedReasons).length||(a.branchId<b.branchId?-1:a.branchId>b.branchId?1:0));
 return {schema:'fox.catedra-mechanical-result.v1',status:'pending_human_review',mapVersion:m.version,inputCommit:record.inputCommit,recordId:record.recordId,rowSha256:record.rowSha256,candidates,ignoredFacets,inactiveCandidateTags:inactive,unknownTags:unresolved,countsAsGameplayEvidence:false};
}
}
/** Compatibility entry point; use compileMechanical for batch work. */
export function interpretMechanical(m:MechanicalMap,record:RecordInput){
 return compileMechanical(m)(record);
}
