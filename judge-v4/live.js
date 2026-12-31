// Frozen public testnet projections: team-proof-v1/{archived-team,journal}.json.
// The current reader takes no input. A partial, blocked, or changed read never counts as a match.
(function (root) {
'use strict';
const origin='https://horizon-testnet.stellar.org';
const network='Test SDF Network ; September 2015';
function deepFreeze(value){if(value && typeof value==='object' && !Object.isFrozen(value)){Object.values(value).forEach(deepFreeze);Object.freeze(value);}return value;}
const pins=deepFreeze([
  {
    "id": "DEMO-01",
    "txHash": "610c61794bb53d6a565d5eb6f206f1985b92c25b986b02f7d63ed5dc8af4f1c6",
    "ledger": 6383539,
    "ledgerHash": "12ecad0426bc372f28ade53e55e77796719dfc859e3311396d7bd100996d87d3",
    "amount": "5.0000000",
    "asset": "XLM",
    "memoType": "text",
    "memo": "ORBIT-01",
    "operationId": "27417091237756929",
    "payer": "GDK7JIV4U2XADKSYT6JTMIXGT5VOI4CQ3B3ABL7EKVWXS6DOJJHXTZ4T",
    "recipient": "GD23SLTYZMH7KEYZXDJK4ITJYIFRJEIHNZZXH3KZQWP6RFNB43NYLGME",
    "closedAt": "2026-12-22T12:09:12Z"
  },
  {
    "id": "DEMO-02",
    "txHash": "a2bca734e065433aeae9228007389c54cb784d959b032ac02252ebcee03ef93a",
    "ledger": 6383540,
    "ledgerHash": "8ada88404baf19fa550dfa4d5729d635ad25736c42ffe3b4e534502f5f6a6f5a",
    "amount": "5.0000000",
    "asset": "XLM",
    "memoType": "id",
    "memo": "2026122201",
    "operationId": "27417095532744705",
    "payer": "GDK7JIV4U2XADKSYT6JTMIXGT5VOI4CQ3B3ABL7EKVWXS6DOJJHXTZ4T",
    "recipient": "GD23SLTYZMH7KEYZXDJK4ITJYIFRJEIHNZZXH3KZQWP6RFNB43NYLGME",
    "closedAt": "2026-12-22T12:09:17Z"
  },
  {
    "id": "DEMO-03",
    "txHash": "75e3cbaabb3a153fe8cb7870a70d02d8ac1f910ad9f8d25a522f26ab97caab1c",
    "ledger": 6383542,
    "ledgerHash": "8d69850acbaac8d2d0af31749ca62d685ff32330eb5e100849adaed17ec5f354",
    "amount": "1.0000000",
    "asset": "XLM",
    "memoType": "none",
    "memo": "",
    "operationId": "27417104122699777",
    "payer": "GDK7JIV4U2XADKSYT6JTMIXGT5VOI4CQ3B3ABL7EKVWXS6DOJJHXTZ4T",
    "recipient": "GCHDDZSYIS32OUPNBMW6JJGJFSPNBNOXSIJQYWTLND6YB2JNTSP5A3WF",
    "closedAt": "2026-12-22T12:09:27Z"
  }
]);
const heads=deepFreeze([
  {
    "ledger": 6383537,
    "hash": "a3c6dadb3d200e9f76760b3d4467da9346266441f1025f7ffc327ebcd26165a8"
  },
  {
    "ledger": 6383539,
    "hash": "12ecad0426bc372f28ade53e55e77796719dfc859e3311396d7bd100996d87d3",
    "closedAt": "2026-12-22T12:09:12Z"
  },
  {
    "ledger": 6383540,
    "hash": "8ada88404baf19fa550dfa4d5729d635ad25736c42ffe3b4e534502f5f6a6f5a",
    "closedAt": "2026-12-22T12:09:17Z"
  },
  {
    "ledger": 6383541,
    "hash": "a71be672e4d4835614b3be69389093ff675b1d40d278de0a749f7e6b23987467",
    "closedAt": "2026-12-22T12:09:22Z"
  },
  {
    "ledger": 6383542,
    "hash": "8d69850acbaac8d2d0af31749ca62d685ff32330eb5e100849adaed17ec5f354",
    "closedAt": "2026-12-22T12:09:27Z"
  },
  {
    "ledger": 6383543,
    "hash": "58494b65b624b2caec44a87db09ca3631da5ea9bb6dcb14db0daba498c1197eb",
    "closedAt": "2026-12-22T12:09:32Z"
  }
]);
const boundaries=Object.freeze({A:6383541,B:6383543});
const headPath=h=>'/ledgers/'+h.ledger;
const paths=new Set(['/',...heads.map(headPath),...pins.flatMap(p=>['/transactions/'+p.txHash,'/operations/'+p.operationId])]);
const empty=Object.freeze([]);
const archived=deepFreeze({status:'archived',source:'archive',records:pins,boundaries,checks:{census:false}});
const has=(obj,key)=>Object.prototype.hasOwnProperty.call(obj,key);
class ReadProblem extends Error {}
function need(value,msg){if(!value)throw new ReadProblem(msg);}
function same(obj,key,target,label){need(has(obj,key) && obj[key]===target,label+': '+key+' missing or different.');}
function noMuxed(obj,keys,label){need(!keys.some(k=>has(obj,k)),label+': unexpected multiplexed account.');}
async function read(path,signal){
  need(paths.has(path),'Request not on fixed allowlist.');
  const url=origin+path;
  const res=await fetch(url,{method:'GET',mode:'cors',credentials:'omit',cache:'no-store',
    redirect:'error',referrerPolicy:'no-referrer',signal});
  need(res.status===200 && res.ok,'Horizon returned HTTP '+(Number(res.status)||0)+'. Historical data may be unavailable.');
  need(!res.redirected && res.url===url,'Unexpected response URL.');
  const mime=(res.headers.get('content-type')||'').split(';')[0].trim().toLowerCase();
  need(['application/json','application/hal+json'].includes(mime),'Unexpected response format.');
  const limit=262144;
  need(Number(res.headers.get('content-length')||0)<=limit,'Response too large.');
  need(res.body && typeof res.body.getReader==='function','Response stream unavailable.');
  const reader=res.body.getReader(), decoder=new TextDecoder('utf-8',{fatal:true});
  let text='',size=0;
  for(;;){const {value,done}=await reader.read(); if(done)break;size+=value.byteLength;need(size<=limit,'Response too large.');text+=decoder.decode(value,{stream:true});}
  text+=decoder.decode();
  let obj;
  try{obj=JSON.parse(text);}catch{throw new ReadProblem('Invalid JSON response.');}
  need(obj && typeof obj==='object' && !Array.isArray(obj),'Malformed record.');
  return obj;
}
function verifyHead(h,obj){
  const label='Ledger '+h.ledger;
  same(obj,'sequence',h.ledger,label);same(obj,'hash',h.hash,label);
  if(h.closedAt)same(obj,'closed_at',h.closedAt,label);
  const prev=heads.find(p=>p.ledger===h.ledger-1);
  if(prev)same(obj,'prev_hash',prev.hash,label);
}
function verifyPayment(p,tx,op){
  const label=p.id+' transaction';
  for(const [key,value] of Object.entries({id:p.txHash,hash:p.txHash,ledger:p.ledger,successful:true,
    created_at:p.closedAt,source_account:p.payer,operation_count:1,memo_type:p.memoType}))same(tx,key,value,label);
  if(p.memoType==='none')need(!has(tx,'memo')||tx.memo===null,label+': expected no memo.');
  else same(tx,'memo',p.memo,label);
  noMuxed(tx,['source_account_muxed','source_account_muxed_id'],label);
  for(const [key,value] of Object.entries({id:p.operationId,paging_token:p.operationId,transaction_hash:p.txHash,
    transaction_successful:true,type:'payment',source_account:p.payer,from:p.payer,to:p.recipient,
    asset_type:'native',amount:p.amount}))same(op,key,value,p.id+' operation');
  noMuxed(op,['from_muxed','to_muxed','source_account_muxed','from_muxed_id','to_muxed_id','source_account_muxed_id'],p.id+' operation');
  need(BigInt(op.id)>>32n===BigInt(p.ledger),p.id+': operation belongs to a different ledger.');
}
async function recheck(){
  const controller=new AbortController();
  let timedOut=false;
  const timer=setTimeout(()=>{timedOut=true;controller.abort();},25000);
  const get=path=>read(path,controller.signal);
  const tip=heads.find(h=>h.ledger===boundaries.B);
  try{
    const [meta,anchor]=await Promise.all([get('/'),get(headPath(tip))]);
    same(meta,'network_passphrase',network,'Network');
    verifyHead(tip,anchor);
    const others=heads.filter(h=>h!==tip);
    for(let i=0;i<others.length;i+=3)
      await Promise.all(others.slice(i,i+3).map(async h=>verifyHead(h,await get(headPath(h)))));
    for(const p of pins){
      const [tx,op]=await Promise.all([get('/transactions/'+p.txHash),get('/operations/'+p.operationId)]);
      verifyPayment(p,tx,op);
    }
    verifyHead(tip,await get(headPath(tip)));
    return deepFreeze({status:'matched',source:'live',asOfUTC:new Date().toISOString(),records:pins,boundaries,
      checks:{network:true,ledgerIdentities:heads.length,transactions:pins.length,operations:pins.length,boundaryRechecked:true,census:false}});
  }catch(e){
    const reason=timedOut?'Read timed out.':e instanceof ReadProblem?e.message:'Could not read Horizon (network, browser access, or unreadable response).';
    return deepFreeze({status:'unverified',source:'live',asOfUTC:new Date().toISOString(),records:empty,boundaries,
      checks:{census:false},reason});
  }finally{clearTimeout(timer);controller.abort();}
}
const api=Object.freeze({archive:()=>archived,recheck});
Object.defineProperty(root,'StellarV4Live',{value:api});
if(typeof module!=='undefined' && module.exports)module.exports=api;
})(globalThis);
