'use strict';
const assert = require('node:assert/strict'),fs=require('node:fs'),path=require('node:path'),vm=require('node:vm');
const test=require('node:test');
const here=__dirname, code=fs.readFileSync(path.join(here,'live.js'),'utf8');
const parent=fs.existsSync(path.join(here,'../team-proof-v1/journal.json'))?'../team-proof-v1':'../baseline/team-proof-v1';
const readJSON=f=>JSON.parse(fs.readFileSync(path.join(here,parent,f),'utf8'));
const journal=readJSON('journal.json'),archive=readJSON('archived-team.json'),host='https://horizon-testnet.stellar.org';
const hd=new Map();
for(const l of journal.lines)hd.set(l.ledger,{sequence:l.ledger,hash:l.ledger_hash,closed_at:archive.transactions[l.hash].created_at});
for(const h of Object.values(archive.boundary_headers))hd.set(h.sequence,{...h});
hd.set(journal.lower[0],{sequence:journal.lower[0],hash:journal.lower[1]});
for(const [n,h] of hd)if(hd.has(n-1))h.prev_hash=hd.get(n-1).hash;
const db=new Map([['/',{network_passphrase:journal.network}],...[...hd].map(([n,h])=>['/ledgers/'+n,h]),
 ...Object.entries(archive.transactions).map(([h,t])=>['/transactions/'+h,t]),...archive.operations.map(o=>['/operations/'+o.id,o])]);
const txOpp='/transactions/'+journal.lines[0].hash, opPath='/operations/'+journal.lines[0].op;
const nonePath='/transactions/'+journal.lines[2].hash, idPath='/transactions/'+journal.lines[1].hash;
const bound='/ledgers/'+journal.B[0];
function load(hook) {
 let count=0;const calls=[];
 const fetch=async(url,options)=>{
   const parsed=new URL(url);assert.equal(parsed.origin,host);assert.equal(parsed.search,'');assert(!parsed.hash);
   const k=parsed.pathname;assert(db.has(k),k);assert.equal(options.method,'GET');assert.equal(options.mode,'cors');
   assert.equal(options.credentials,'omit');assert.equal(options.cache,'no-store');assert.equal(options.redirect,'error');
   assert.equal(options.referrerPolicy,'no-referrer');assert(!options.body);assert(!options.headers);assert(options.signal);
   const occurrence=calls.filter(v=>v===k).length+1;calls.push(k);count++;
   const obj=structuredClone(db.get(k));const r=await hook?.(obj,k,occurrence,options);
   const res=new Response(typeof r?.body==='string'?r.body:JSON.stringify(obj),
     {status:r?.status||200,headers:{'content-type':'application/hal+json; charset=utf-8',...r?.headers}});
   Object.defineProperty(res,'url',{value:r?.url||url});if(r?.redirected)Object.defineProperty(res,'redirected',{value:true});return res;
 };
 const realm={fetch,AbortController,TextDecoder,setTimeout,clearTimeout};
 vm.runInNewContext(code,realm);return {api:realm.StellarV4Live,calls};
}
async function valid(hook){let {api,calls}=load(hook);const s=await api.recheck({url:'https://not-permitted.invalid',rows:['do not upload']});
 assert.equal(s.status,'matched',s.reason);assert.equal(s.source,'live');assert.deepEqual(JSON.parse(JSON.stringify(s.checks)),{network:true,ledgerIdentities:6,transactions:3,operations:3,boundaryRechecked:true,census:false});assert.equal(calls.length,14);return {s,calls};}
async function invalid(hook){let {api}=load(hook);const s=await api.recheck();assert.equal(s.status,'unverified');assert.equal(s.records.length,0);assert.equal(s.checks.census,false);assert(s.reason.length);assert.equal(api.archive().records.length,3);}
test('archive independently agrees with three retained projections and boundaries; immutable, zero IO',()=>{
 const {api,calls}=load();const a=api.archive();assert.equal(a.status,'archived');assert.equal(a.source,'archive');assert.equal(a.records.length,3);
 const equivalent=a.records.map(p=>{let j=journal.lines.find(x=>x.line===p.id), tx=archive.transactions[j.hash], op=archive.operations.find(x=>x.id===j.op);
 return p.txHash===tx.hash && p.ledger===tx.ledger && p.amount===op.amount && p.operationId===op.id && p.memoType===tx.memo_type && p.memo===(tx.memo??'') && p.payer===op.from && p.recipient===op.to && j.ledger_hash===p.ledgerHash;});
 assert(equivalent.every(Boolean));assert.equal(a.records.filter(r=>r.ledger<=a.boundaries.A).length,2);assert.equal(a.records.filter(r=>r.ledger<=a.boundaries.B).length,3);
 assert(Object.isFrozen(a.records[0]));assert.deepEqual(calls,[]);
});
test('all pinned records: 14 fixed credentialless reads; fragment/CSV cannot change requests',()=>valid());
test('explicit null is also a legitimate API representation of no memo',()=>valid((o,k)=>{if(k===nonePath)o.memo=null;}));
const bad=[
 ['other network','/',o=>o.network_passphrase='main network'],
 ['A identity','/ledgers/'+journal.A[0],o=>o.hash='unknown'],['upper identity',bound,o=>o.hash='replacement'],
 ['lower identity','/ledgers/'+journal.lower[0],o=>o.hash='replacement'],
 ['ledger identity at parent','/ledgers/'+journal.lines[0].ledger,o=>o.hash='replacement'],
 ['neighboring retained ledger chain',bound,o=>o.prev_hash='wrong'],
 ['boundary wrong sequence',bound,o=>o.sequence+=''],['changed close time',bound,o=>o.closed_at='different'],
 ['failed parent',txOpp,o=>o.successful=false],['failed op',opPath,o=>o.transaction_successful=false],['parent ID',txOpp,o=>o.id='other'],
 ['parent hash',txOpp,o=>o.hash='other'],['op parent',opPath,o=>o.transaction_hash='other'],['ledger identity linkage',txOpp,o=>++o.ledger],
 ['ambiguous second op',txOpp,o=>++o.operation_count],['parent source',txOpp,o=>o.source_account='other'],
 ['op id',opPath,o=>o.id='other'],['paging token',opPath,o=>o.paging_token='other'],
 ['op type',opPath,o=>o.type='create_account'],['typed ID looks like text',idPath,o=>o.memo_type='text'],
 ['ID number instead of string',idPath,o=>o.memo=Number(o.memo)],['ID different',idPath,o=>o.memo='2026122202'],
 ['text changed',txOpp,o=>o.memo='ORBIT-02'],['missing memo',txOpp,o=>delete o.memo],
 ['none has empty-string value',nonePath,o=>o.memo=''],['none has actual value',nonePath,o=>o.memo='0'],
 ['amount integer instead of exact decimal',opPath,o=>o.amount=5],['amount differs by a stroop',opPath,o=>o.amount='5.0000001'],
 ['destination changed',opPath,o=>o.to='another'],['sender changed',opPath,o=>o.from='another'],['source changed',opPath,o=>o.source_account='another'],
 ['asset issued not native',opPath,o=>o.asset_type='credit_alphanum4'],['muxed routing',opPath,o=>o.to_muxed_id='4'],
 ['parent source muxed',txOpp,o=>o.source_account_muxed='x'],['HTTP 404',opPath,()=>({status:404})],
 ['HTTP rate limit',txOpp,()=>({status:429})],['invalid body',txOpp,()=>({body:'garbage'})],['no JSON content type',bound,()=>({headers:{'content-type':'text/html'}})],
 ['response too large',bound,()=>({body:'x'.repeat(262145)})],['declared response too large',bound,()=>({headers:{'content-length':'300000'}})],
 ['redirected',bound,()=>({redirected:true})],['wrong final URL',bound,()=>({url:'https://else.invalid/'})],
 ['browser/CORS denied',bound,()=>{throw Error('CORS');}]];
for(const [name,target,modify] of bad)test('fail closed: '+name,()=>invalid((o,k)=>k===target?modify(o):undefined));
test('anchor changed between first and last read',()=>invalid((o,k,n)=>{if(k===bound && n===2)o.hash='new';}));
test('correct read followed by reset does not reuse previous match',async()=>{
 let broken=false;const {api}=load((o,k)=>{if(broken && k===nonePath)delete o.ledger;});
 assert.equal((await api.recheck()).status,'matched');broken=true;assert.equal((await api.recheck()).status,'unverified');
});
test('timeout returns UNVERIFIED without poisoning archived records',async()=>{
 const realm={AbortController,TextDecoder,clearTimeout,setTimeout:(f)=>setTimeout(f,3),fetch:async(u,o)=>new Promise((_,reject)=>o.signal.addEventListener('abort',()=>reject(Error('abort'))))};
 vm.runInNewContext(code,realm);const s=await realm.StellarV4Live.recheck();
 assert.equal(s.status,'unverified');assert.equal(s.records.length,0);assert(s.reason.includes('timed out'));
});
