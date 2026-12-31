/* Payout Proof v5: independent normalized, read-only TESTNET evidence. No network or wallet. */
'use strict';
(function(root){
const HEADERS=["line_id","source","destination","asset","amount","memo_type","memo"];
const encoder=new TextEncoder(), MAX_BYTES=65536, MAX_ROWS=256, MAX_CELL=2048;
const fail=(s)=>{throw new Error(s)}, need=(v,s)=>{if(!v)fail(s)};
const RE={account:/^G[A-Z2-7]{55}$/u,amount:/^(?:0|[1-9]\d{0,11})(?:\.\d{1,7})?$/u};
function exactUnicode(s){for(let i=0;i<s.length;i++){let n=s.charCodeAt(i);if(n>=0xd800&&n<=0xdbff){let l=s.charCodeAt(++i);if(!(l>=0xdc00&&l<=0xdfff))return false}else if(n>=0xdc00&&n<=0xdfff)return false}return true}
function parse(text){
  if(typeof text!=='string'||text.length>MAX_BYTES||encoder.encode(text).length>MAX_BYTES)fail('CSV must be UTF-8 text of at most 64 KiB.');
  if(!exactUnicode(text)||text.includes('\x00'))fail('CSV contains invalid Unicode or a NUL byte.');
  const s=text.startsWith('\uFEFF')?text.slice(1):text;
  const out=[];let row=[],cell='',i=0,quoted=false,afterQuote=false,started=false;
  function pushCell(){if(row.length>=HEADERS.length)fail('Too many CSV columns at record '+(out.length+1)+'.');row.push(cell);cell='';quoted=false;afterQuote=false;started=false}
  function pushRow(){pushCell();if(row.length!==HEADERS.length)fail('Expected 7 columns at record '+(out.length+1)+'.');out.push(row);row=[];if(out.length>MAX_ROWS+1)fail('CSV exceeds the 256-row limit.')}
  while(i<s.length){const c=s[i++];
    if(quoted){if(c==='"'){if(s[i]==='"'){cell+='"';i++}else{quoted=false;afterQuote=true}}else cell+=c}
    else if(c===',')pushCell();
    else if(c==='\n'||c==='\r'){if(c==='\r'&&s[i++]!=='\n')fail('Use LF or CRLF line endings.');pushRow()}
    else if(afterQuote)fail('Unexpected text after a closing quote at record '+(out.length+1)+'.');
    else if(c==='"'){if(started)fail('Unexpected quote at record '+(out.length+1)+'.');quoted=true;started=true}
    else{cell+=c;started=true}
    if(cell.length>MAX_CELL)fail('CSV field exceeds the 2048-character limit.');
  }
  if(quoted)fail('Unclosed quoted field at record '+(out.length+1)+'.');
  if(row.length||started||afterQuote||cell.length)pushRow();
  if(!out.length||HEADERS.some((h,k)=>h!==out[0][k]))fail('Unexpected header. Use line_id,source,destination,asset,amount,memo_type,memo in that order.');
  if(out.length===1)fail('Add at least one data row.');
  return out.slice(1).map(c=>Object.fromEntries(HEADERS.map((h,k)=>[h,c[k]])));
}
function validAccount(s){
  if(!RE.account.test(s)||s.length!==56)return false;
  // Only public ed25519 account StrKeys. XMODEM CRC is a format checksum, not authentication.
  const abc='ABCDEFGHIJKLMNOPQRSTUVWXYZ234567';let acc=0,n=0;const bytes=[];
  for(const c of s){acc=(acc<<5)|abc.indexOf(c);n+=5;if(n>=8){n-=8;bytes.push((acc>>n)&255);acc&=(1<<n)-1}}
  if(n||bytes.length!==35||bytes[0]!==48)return false;
  let crc=0;for(const b of bytes.slice(0,33)){crc^=b<<8;for(let i=0;i<8;i++)crc=((crc<<1)^((crc&0x8000)?0x1021:0))&65535}
  return bytes[33]===(crc&255)&&bytes[34]===(crc>>8);
}
function amount(x){if(!RE.amount.test(x))return null;let [w,f='']=x.split('.');const stroops=BigInt(w)*10000000n+BigInt(f.padEnd(7,'0'));return stroops>0n&&stroops<=9223372036854775807n?w+'.'+f.padEnd(7,'0'):null}
function stable(x){if(x===null||typeof x!=='object')return JSON.stringify(x);if(Array.isArray(x))return '['+x.map(stable).join(',')+']';return '{'+Object.keys(x).sort().map(k=>JSON.stringify(k)+':'+stable(x[k])).join(',')+'}'}
const MAX_OBS_BYTES=1024*1024, NS='Test SDF Network ; September 2015', FORMAT='stellar-local-payout-report/v5';
const STATUSES=['MATCHED','MISMATCH','NOT_OBSERVED','UNVERIFIED'];
const caveat='Local replay compares supplied TESTNET records only. Coverage and journal attribution are supplied, not independently authenticated. Absence in this window is not an unpaid verdict or a reason to resend.';
function textOK(s,max){return typeof s==='string' && s.length<=max && exactUnicode(s) && encoder.encode(s).length<=max}
async function sha(s){
 const subtle=root.crypto?.subtle || (typeof require==='function'?require('node:crypto').webcrypto.subtle:null);
 need(subtle,'SHA256_UNAVAILABLE');return Array.from(new Uint8Array(await subtle.digest('SHA-256',encoder.encode(s))),x=>x.toString(16).padStart(2,'0')).join('');
}
// JSON.parse normally loses duplicate keys. The bounded scanner rejects them (including escaped spellings) before parsing.
function strictJSON(s,max=MAX_OBS_BYTES){
 need(textOK(s,max),'JSON_SIZE_OR_ENCODING'); let i=0;
 const ws=()=>{while(i<s.length && /[\x20\n\t\r]/.test(s[i]))i++};
 function str(){need(s[i++]==='"','JSON_STRING');const start=i-1;while(i<s.length){const c=s[i++];if(c==='\\'){need(i<s.length,'JSON_ESCAPE');i++;}else if(c==='"'){let x=JSON.parse(s.slice(start,i));need(exactUnicode(x),'JSON_UNICODE');return x;}}fail('JSON_STRING')}
 function val(d){ws();need(d<=20 && i<s.length,'JSON_DEPTH_OR_END'); if(s[i]==='"'){str();return} if(s[i]==='{'||s[i]==='['){const obj=s[i++]==='{',end=obj?'}':']',keys=new Set();ws();if(s[i]===end){i++;return}for(;;){if(obj){ws();const k=str();need(!keys.has(k),'DUPLICATE_JSON_KEY');keys.add(k);ws();need(s[i++]===':','JSON_COLON')}val(d+1);ws();if(s[i]===end){i++;return}need(s[i++]===',','JSON_COMMA')}}else{const m=/^(?:true|false|null|-?(?:0|[1-9]\d*)(?:\.\d+)?(?:[eE][+-]?\d+)?)/.exec(s.slice(i,i+48));need(m,'JSON_VALUE');if(!['true','false','null'].includes(m[0]))need(/^(?:0|[1-9]\d*)$/.test(m[0])&&Number.isSafeInteger(Number(m[0])),'JSON_NONCANONICAL_INTEGER');i+=m[0].length}}
 val(0);ws();need(i===s.length,'JSON_TAIL');return JSON.parse(s);
}
const obj=o=>o!==null&&typeof o==='object'&&!Array.isArray(o);
function keys(o,k,msg){need(obj(o)&&Object.keys(o).length===k.length&&k.every(x=>Object.hasOwn(o,x)),msg)}
const clean=s=>typeof s==='string'&&exactUnicode(s)&&!/[\p{Cc}\p{Cf}\p{Cs}\p{Zl}\p{Zp}]/u.test(s);
const hash=s=>typeof s==='string'&&s.length===64&&/^[a-f0-9]+$/.test(s);
const token=s=>typeof s==='string'&&s.length>=1&&s.length<=48&&clean(s)&&/^[A-Za-z0-9][A-Za-z0-9_.-]*$/.test(s);
const integer=(x,max=2147483647)=>Number.isSafeInteger(x)&&x>=1&&x<=max;
function memo(t,s){need(clean(s)&&['id','none','text'].includes(t),'UNSUPPORTED_MEMO');if(t==='id'){need(/^(?:0|[1-9]\d{0,19})$/.test(s)&&BigInt(s)<=18446744073709551615n,'MEMO_ID')}else if(t==='none')need(s==='','MEMO_NONE');else need(s.trim().length>0&&encoder.encode(s).length<=28,'MEMO_TEXT')}
function opId(s,l){need(typeof s==='string'&&clean(s)&&/^[1-9]\d{0,18}$/.test(s)&&BigInt(s)<=9223372036854775807n,'OP_ID');const n=BigInt(s);need(Number(n>>32n)===l&&(n&4095n)>0n&&((n>>12n)&1048575n)>0n,'OP_LEDGER_OR_INDEX')}
function terms(s,d,a,m,mt,mv){need(typeof s==='string'&&validAccount(s)&&typeof d==='string'&&validAccount(d),'ACCOUNT_CHECKSUM_OR_UNSUPPORTED');need(a==='XLM','ONLY_NATIVE_XLM');need(typeof m==='string'&&clean(m)&&RE.amount.test(m),'AMOUNT_FORMAT');let x=amount(m);need(x,'AMOUNT_RANGE');memo(mt,mv);return {source:s,destination:d,asset:a,amount:x,memo_type:mt,memo:mv}}
function lst(a,n,tag){need(Array.isArray(a)&&a.length<=n,tag);return a}
const counts=(a,x)=>a.set(x,(a.get(x)||0)+1);
async function evaluate(csvText,obsText){
 const lines=parse(csvText),record=strictJSON(obsText);
 keys(record,['format','provenance','network','source','after_ledger','through_ledger','coverage','journal','transactions'],'FIELD_SET');
 const {source,after_ledger:lo,through_ledger:hi,coverage:cov,journal:j,transactions:txs}=record;
 need(record.format==='stellar-normalized-observation/v1' && ['FICTIONAL','LOCAL_EXPORT'].includes(record.provenance)&&record.network===NS,'FORMAT_OR_NETWORK');
 need(typeof source==='string'&&validAccount(source)&&integer(lo)&&integer(hi)&&hi>lo,'SCOPE_INVALID');
 keys(cov,['complete','terminal_page_empty','transaction_count','payment_count'],'COVERAGE_FIELDS');
 need(typeof cov.complete==='boolean'&&typeof cov.terminal_page_empty==='boolean'&&[cov.transaction_count,cov.payment_count].every(n=>Number.isSafeInteger(n)&&n>=0&&n<=2048),'COVERAGE_INVALID');
 const csvSHA=await sha(csvText),obsSHA=await sha(obsText);
 keys(j,['plan_sha256','links'],'JOURNAL_FIELDS');need(hash(j.plan_sha256)&&j.plan_sha256===csvSHA,'PLAN_BYTES_DO_NOT_MATCH_JOURNAL');
 const plan=new Map(),plansigs=new Map();for(const l of lines){need(token(l.line_id)&&!plan.has(l.line_id),'INVALID_OR_REPEATED_PLAN_ID');const t=terms(l.source,l.destination,l.asset,l.amount,l.memo_type,l.memo);plan.set(l.line_id,t);counts(plansigs,stable(t))}
 const links=new Map(),linkOps=new Map(),linkLedgers=new Map();
 for(const b of lst(j.links,plan.size,'LINKS')){keys(b,['line_id','transaction_hash','operation_id','ledger'],'LINK_FIELDS');need(plan.has(b.line_id)&&!links.has(b.line_id)&&!linkOps.has(b.operation_id),'JOURNAL_DUPLICATE_OR_UNKNOWN');need(hash(b.transaction_hash)&&integer(b.ledger),'LINK_LOCATOR');opId(b.operation_id,b.ledger);need(!linkLedgers.has(b.transaction_hash)||linkLedgers.get(b.transaction_hash)===b.ledger,'JOURNAL_PARENT_LEDGER_CONFLICT');linkLedgers.set(b.transaction_hash,b.ledger);links.set(b.line_id,b);linkOps.set(b.operation_id,b.transaction_hash)}
 const obs=new Map(),txids=new Set(),unbound=new Map(),unboundPlan=new Map();let extra=0;for(const [id,t] of plan)if(!links.has(id))counts(unboundPlan,stable(t));
 for(const tx of lst(txs,512,'TRANSACTION_LIMIT')){keys(tx,['hash','ledger','successful','memo_type','memo','payments'],'TX_FIELDS');need(hash(tx.hash)&&!txids.has(tx.hash),'INVALID_OR_DUPLICATE_TX');txids.add(tx.hash);need(!linkLedgers.has(tx.hash)||linkLedgers.get(tx.hash)===tx.ledger,'PARENT_LEDGER_CONFLICT');need(integer(tx.ledger)&&tx.ledger>lo&&tx.ledger<=hi,'STALE_OR_FUTURE_TX');need(typeof tx.successful==='boolean','TX_SUCCESS_FLAG');memo(tx.memo_type,tx.memo);need(lst(tx.payments,100,'OP_LIMIT').length>0,'EMPTY_TX');
  for(const op of tx.payments){keys(op,['id','type','source','destination','asset','amount'],'OP_FIELDS');need(op.type==='payment','UNSUPPORTED_OPERATION');opId(op.id,tx.ledger);need(obs.size<2048&&!obs.has(op.id),'REPEATED_OR_EXCESS_OPERATIONS');const t=terms(op.source,op.destination,op.asset,op.amount,tx.memo_type,tx.memo);need(op.source===source,'OBSERVED_SOURCE_OUT_OF_SCOPE');const binding=linkOps.get(op.id);need(binding===undefined||binding===tx.hash,'CONFLICTING_PARENT_HASH');obs.set(op.id,{hash:tx.hash,ledger:tx.ledger,ok:tx.successful,t});if(!binding&&tx.successful){extra++;counts(unbound,stable(t))}}
 }
 need(txs.length===cov.transaction_count&&obs.size===cov.payment_count,'DECLARED_COUNTS_DISAGREE');
 const bounded=cov.complete&&cov.terminal_page_empty,summary=Object.fromEntries(STATUSES.map(x=>[x,0])),rows=[];
 for(const [line_id,t] of plan){const b=links.get(line_id),o=b&&obs.get(b.operation_id),sig=stable(t);let status='UNVERIFIED',reason='',fields=[];
  if(t.source!==source)reason='PLAN_SOURCE_OUT_OF_SCOPE';
  else if(!bounded)reason='WINDOW_NOT_DECLARED_COMPLETE';
  else if(!b)reason=(unbound.get(sig)>1||(unbound.get(sig)&&plansigs.get(sig)>1))?'AMBIGUOUS':'NO_PRIOR_LOCATOR';
  else if(b.ledger<=lo||b.ledger>hi)reason='LOCATOR_OUTSIDE_WINDOW';
  else if(!o){if(txids.has(b.transaction_hash))reason='PARENT_PRESENT_LOCATOR_ABSENT';else{status='NOT_OBSERVED';reason='BOUND_LOCATOR_NOT_IN_SUPPLIED_WINDOW'}}
  else if(!o.ok)reason='PARENT_TRANSACTION_FAILED';
  else{fields=Object.keys(t).filter(k=>t[k]!==o.t[k]);if(fields.length){status='MISMATCH';reason='BOUND_TERMS_DIFFER'}else if((unbound.get(sig)||0)>(unboundPlan.get(sig)||0))reason='POSSIBLE_DUPLICATE';else{status='MATCHED';reason='BOUND_TERMS_AGREE'}}
  summary[status]++;rows.push({line_id,status,reason,operation_id:b?.operation_id||null,transaction_hash:b?.transaction_hash||null,ledger:b?.ledger||null,fields,...(o&&bounded&&t.source===source?{observed_ledger:o.ledger,differences:fields.map(k=>({field:k,planned:t[k],observed:o.t[k]}))}:{})});
 }
 return {format:FORMAT,provenance:record.provenance,scope:{source,network:NS,after_ledger:lo,through_ledger:hi,declaration:bounded?'DECLARED_COMPLETE_NOT_AUTHENTICATED':'INCOMPLETE',...cov},inputs:{plan_sha256:csvSHA,observations_sha256:obsSHA},summary,rows,unassigned_successes:extra,limitation:caveat};
}
async function exportReport(csvText,obsText){const report=await evaluate(csvText,obsText);return {report,sha256:await sha(stable(report))}}
async function verifyReport(csvText,obsText,bundle){if(typeof bundle==='string')bundle=strictJSON(bundle,2*MAX_OBS_BYTES); const ref=await exportReport(csvText,obsText);return obj(bundle)&&stable(bundle)===stable(ref)}
const exampleCsv="line_id,source,destination,asset,amount,memo_type,memo\nPOSTER,GACROI2E55SAZ3DMACJZLQRTTS4ORJJSN26G2OS4ITB5EP7ZBECYCJGC,GASYQ56W6PVJQU4RSU56A3QXCJRRGUTHYRKVC3NRJLGKA54SUBMNJMB4,XLM,5,id,18446744073709551615\nFLYER,GACROI2E55SAZ3DMACJZLQRTTS4ORJJSN26G2OS4ITB5EP7ZBECYCJGC,GASYQ56W6PVJQU4RSU56A3QXCJRRGUTHYRKVC3NRJLGKA54SUBMNJMB4,XLM,2.5,text,\"Art, winter\"\nBANNER,GACROI2E55SAZ3DMACJZLQRTTS4ORJJSN26G2OS4ITB5EP7ZBECYCJGC,GASYQ56W6PVJQU4RSU56A3QXCJRRGUTHYRKVC3NRJLGKA54SUBMNJMB4,XLM,3,none,\nBADGE,GACROI2E55SAZ3DMACJZLQRTTS4ORJJSN26G2OS4ITB5EP7ZBECYCJGC,GASYQ56W6PVJQU4RSU56A3QXCJRRGUTHYRKVC3NRJLGKA54SUBMNJMB4,XLM,0.75,text,Badge\n";
const exampleObservations="{\n  \"format\": \"stellar-normalized-observation/v1\",\n  \"provenance\": \"FICTIONAL\",\n  \"network\": \"Test SDF Network ; September 2015\",\n  \"source\": \"GACROI2E55SAZ3DMACJZLQRTTS4ORJJSN26G2OS4ITB5EP7ZBECYCJGC\",\n  \"after_ledger\": 700,\n  \"through_ledger\": 710,\n  \"coverage\": {\n    \"complete\": true,\n    \"terminal_page_empty\": true,\n    \"transaction_count\": 3,\n    \"payment_count\": 3\n  },\n  \"journal\": {\n    \"plan_sha256\": \"b8fb3c1e884108b5c234a1f885dd8e2a9b80962bdb1c33fe0fcba237515a5b52\",\n    \"links\": [\n      {\n        \"line_id\": \"POSTER\",\n        \"transaction_hash\": \"005a7a492c7c8ef370d2ba3bb85935159e2625e0fe9c12f4dfbb4e1ef9ab40ac\",\n        \"operation_id\": \"3010772078593\",\n        \"ledger\": 701\n      },\n      {\n        \"line_id\": \"FLYER\",\n        \"transaction_hash\": \"545187d911061e8839ea4b6316a6bef135909d53f06ac9de1b9025310781261d\",\n        \"operation_id\": \"3015067045889\",\n        \"ledger\": 702\n      },\n      {\n        \"line_id\": \"BANNER\",\n        \"transaction_hash\": \"fe8d44e4f6969d9d90a4452a95177a9aec7c14cb71ef96b2a57051be99969886\",\n        \"operation_id\": \"3019362013185\",\n        \"ledger\": 703\n      }\n    ]\n  },\n  \"transactions\": [\n    {\n      \"hash\": \"005a7a492c7c8ef370d2ba3bb85935159e2625e0fe9c12f4dfbb4e1ef9ab40ac\",\n      \"ledger\": 701,\n      \"successful\": true,\n      \"memo_type\": \"id\",\n      \"memo\": \"18446744073709551615\",\n      \"payments\": [\n        {\n          \"id\": \"3010772078593\",\n          \"type\": \"payment\",\n          \"source\": \"GACROI2E55SAZ3DMACJZLQRTTS4ORJJSN26G2OS4ITB5EP7ZBECYCJGC\",\n          \"destination\": \"GASYQ56W6PVJQU4RSU56A3QXCJRRGUTHYRKVC3NRJLGKA54SUBMNJMB4\",\n          \"asset\": \"XLM\",\n          \"amount\": \"5\"\n        }\n      ]\n    },\n    {\n      \"hash\": \"545187d911061e8839ea4b6316a6bef135909d53f06ac9de1b9025310781261d\",\n      \"ledger\": 702,\n      \"successful\": true,\n      \"memo_type\": \"text\",\n      \"memo\": \"Art, winter\",\n      \"payments\": [\n        {\n          \"id\": \"3015067045889\",\n          \"type\": \"payment\",\n          \"source\": \"GACROI2E55SAZ3DMACJZLQRTTS4ORJJSN26G2OS4ITB5EP7ZBECYCJGC\",\n          \"destination\": \"GASYQ56W6PVJQU4RSU56A3QXCJRRGUTHYRKVC3NRJLGKA54SUBMNJMB4\",\n          \"asset\": \"XLM\",\n          \"amount\": \"2.0\"\n        }\n      ]\n    },\n    {\n      \"hash\": \"91c3a3851f4e637ce92e562e6cccc5fd6a8978422f935fe984c7a7b2fc9128f0\",\n      \"ledger\": 704,\n      \"successful\": true,\n      \"memo_type\": \"text\",\n      \"memo\": \"Badge\",\n      \"payments\": [\n        {\n          \"id\": \"3023656980481\",\n          \"type\": \"payment\",\n          \"source\": \"GACROI2E55SAZ3DMACJZLQRTTS4ORJJSN26G2OS4ITB5EP7ZBECYCJGC\",\n          \"destination\": \"GASYQ56W6PVJQU4RSU56A3QXCJRRGUTHYRKVC3NRJLGKA54SUBMNJMB4\",\n          \"asset\": \"XLM\",\n          \"amount\": \"0.75\"\n        }\n      ]\n    }\n  ]\n}\n";
const api=Object.freeze({evaluate,exportReport,verifyReport,exampleCsv,exampleObservations});if(typeof module!=='undefined'&&module.exports)module.exports=api;root.StellarObserved=api;
})(globalThis);
