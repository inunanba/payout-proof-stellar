/* Payout Proof · v4 / local CSV desk. No network, wallets, storage, dependencies, or writes.
 * Static, testnet-only evidence projection. The parity harness reconstructs and checks
 * this exact projection against the adjacent original journal and archived operation/parents.
 * Operation IDs, uint64 memos and seven-decimal amounts never pass through a JS Number.
 */
'use strict';
(function(root){
const EVIDENCE=[{"line_id":"DEMO-01","source":"GDK7JIV4U2XADKSYT6JTMIXGT5VOI4CQ3B3ABL7EKVWXS6DOJJHXTZ4T","destination":"GD23SLTYZMH7KEYZXDJK4ITJYIFRJEIHNZZXH3KZQWP6RFNB43NYLGME","asset":"XLM","amount":"5.0000000","memo_type":"text","memo":"ORBIT-01","operation_id":"27417091237756929","transaction_hash":"610c61794bb53d6a565d5eb6f206f1985b92c25b986b02f7d63ed5dc8af4f1c6","ledger":6383539},{"line_id":"DEMO-02","source":"GDK7JIV4U2XADKSYT6JTMIXGT5VOI4CQ3B3ABL7EKVWXS6DOJJHXTZ4T","destination":"GD23SLTYZMH7KEYZXDJK4ITJYIFRJEIHNZZXH3KZQWP6RFNB43NYLGME","asset":"XLM","amount":"5.0000000","memo_type":"id","memo":"2026122201","operation_id":"27417095532744705","transaction_hash":"a2bca734e065433aeae9228007389c54cb784d959b032ac02252ebcee03ef93a","ledger":6383540},{"line_id":"DEMO-03","source":"GDK7JIV4U2XADKSYT6JTMIXGT5VOI4CQ3B3ABL7EKVWXS6DOJJHXTZ4T","destination":"GCHDDZSYIS32OUPNBMW6JJGJFSPNBNOXSIJQYWTLND6YB2JNTSP5A3WF","asset":"XLM","amount":"1.0000000","memo_type":"none","memo":"","operation_id":"27417104122699777","transaction_hash":"75e3cbaabb3a153fe8cb7870a70d02d8ac1f910ad9f8d25a522f26ab97caab1c","ledger":6383542}];
const HEADERS=["line_id","source","destination","asset","amount","memo_type","memo"];
const CUTS={"A":[6383541,"a71be672e4d4835614b3be69389093ff675b1d40d278de0a749f7e6b23987467"],"B":[6383543,"58494b65b624b2caec44a87db09ca3631da5ea9bb6dcb14db0daba498c1197eb"]};
const LOWER=[6383537,"a3c6dadb3d200e9f76760b3d4467da9346266441f1025f7ffc327ebcd26165a8"];
const PINS={"revision":"9be329778751e49255b5df0c7de98c6e33cfc1d3","journalSha256":"43e66ca28a3b5c000b230c507a3257cbfd2e05330f72b7f5ea8e2b2f8d57dac9","archiveSha256":"b851692e43454e0d33d7689353e4a8a8c0f8fea1c61ea0324d3a3f6363bbf1ba","exampleCsvSha256":"ac06ed19f6267fdc68a121a64c9d9201b71b0bc384f0beb034f07c3269a5c670"};
const EXAMPLE="line_id,source,destination,asset,amount,memo_type,memo\nDEMO-01,GDK7JIV4U2XADKSYT6JTMIXGT5VOI4CQ3B3ABL7EKVWXS6DOJJHXTZ4T,GD23SLTYZMH7KEYZXDJK4ITJYIFRJEIHNZZXH3KZQWP6RFNB43NYLGME,XLM,5.0000000,text,ORBIT-01\nDEMO-02,GDK7JIV4U2XADKSYT6JTMIXGT5VOI4CQ3B3ABL7EKVWXS6DOJJHXTZ4T,GD23SLTYZMH7KEYZXDJK4ITJYIFRJEIHNZZXH3KZQWP6RFNB43NYLGME,XLM,5.0000000,id,2026122201\nDEMO-03,GDK7JIV4U2XADKSYT6JTMIXGT5VOI4CQ3B3ABL7EKVWXS6DOJJHXTZ4T,GCHDDZSYIS32OUPNBMW6JJGJFSPNBNOXSIJQYWTLND6YB2JNTSP5A3WF,XLM,1.0000000,none,\n";
const encoder=new TextEncoder(), MAX_BYTES=65536, MAX_ROWS=256, MAX_CELL=2048;
const STATUSES=['MATCHED','MISMATCH','NOT_OBSERVED','UNVERIFIED'];
const RE=Object.freeze({
  amount:/^(?:0|[1-9]\d{0,11})(?:\.\d{1,7})?$/u, uint:/^(?:0|[1-9]\d{0,19})$/u,
  account:/^G[A-Z2-7]{55}$/u, hex:/^[0-9a-f]{64}$/u, controls:/[\u0000-\u001f\u007f-\u009f\u061c\u200e\u200f\u202a-\u202e\u2066-\u2069]/u
});
const receipts=new WeakSet();
function freeze(x){ if(x && typeof x==='object'&&!Object.isFrozen(x)){Object.values(x).forEach(freeze);Object.freeze(x)}return x}
freeze(EVIDENCE);freeze(PINS);freeze(CUTS);freeze(LOWER);
const known=new Map(EVIDENCE.map(o=>[o.line_id,o])), source=EVIDENCE[0].source;
const scope='Recorded Stellar TESTNET only. Compare planned rows to three named single-operation native XLM payments in this sender’s archive; (6383537, cutoff] only. Labels refer to this journal, not proof of authorship or prior approval. Not a full ledger census, unpaid verdict, or instruction to resend.';
function fail(s){throw new Error(s)}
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
function idOK(s){return typeof s==='string'&&s.length>0&&encoder.encode(s).length<=128&&s===s.trim()&&!RE.controls.test(s)}
function unsupported(r){
  if(HEADERS.some(k=>RE.controls.test(r[k])))return 'Control, line-break or directional-format characters in a field are outside this desk’s scope.';
  if(!idOK(r.line_id))return 'A nonempty line ID of at most 128 UTF-8 bytes without leading/trailing spaces is required.';
  if(!validAccount(r.source)||!validAccount(r.destination))return 'Only checksummed G-account addresses are supported; muxed or invalid addresses are not evaluated.';
  if(r.asset!=='XLM')return 'Only single-operation native XLM payments are supported, not trustline assets or path payments.';
  if(!amount(r.amount))return 'Use a positive exact XLM amount (up to seven decimals and signed int64 stroops).';
  if(!['none','id','text'].includes(r.memo_type))return 'Only typed none, id and text memos are supported.';
  if(r.memo_type==='none'&&r.memo!=='')return 'A none memo must have an empty value.';
  if(r.memo_type==='id'&&(!RE.uint.test(r.memo)||BigInt(r.memo)>18446744073709551615n))return 'An id memo must be a canonical unsigned 64-bit integer.';
  if(r.memo_type==='text'&&encoder.encode(r.memo).length>28)return 'A text memo may contain at most 28 UTF-8 bytes.';
  if(r.source!==source)return 'This archive does not cover the supplied source account.';
  return '';
}
function stable(x){if(x===null||typeof x!=='object')return JSON.stringify(x);if(Array.isArray(x))return '['+x.map(stable).join(',')+']';return '{'+Object.keys(x).sort().map(k=>JSON.stringify(k)+':'+stable(x[k])).join(',')+'}'}
async function sha(text){const subtle=root.crypto&&root.crypto.subtle;if(!subtle)fail('SHA-256 is unavailable here. Open in a secure local browser context; no result was certified.');const out=await subtle.digest('SHA-256',encoder.encode(text));return Array.from(new Uint8Array(out),b=>b.toString(16).padStart(2,'0')).join('')}
function compare(r,o){return ['source','destination','asset','amount','memo_type','memo'].filter(k=>(k==='amount'?amount(r.amount):r[k])!==o[k])}
async function evaluate(csvText,cut='B'){
  if(cut!=='A'&&cut!=='B')fail('Select recorded checkpoint A or B.');
  const planned=parse(csvText), cutoff=CUTS[cut][0], counts=new Map();
  for(const r of planned)counts.set(r.line_id,(counts.get(r.line_id)||0)+1);
  const rows=planned.map((r,i)=>{
    const id=idOK(r.line_id)?r.line_id:'[invalid ID at row '+(i+1)+']';
    const row={row:i+1,line_id:id,status:'UNVERIFIED',reason:'',operation_id:null,transaction_hash:null,fields:[],differences:[],candidate_operation_ids:[]};
    const stop=msg=>{row.reason=msg;return row};
    if(counts.get(r.line_id)>1)return stop('Duplicate line ID in this CSV. None of its occurrences can claim a receipt.');
    const bad=unsupported(r);if(bad)return stop(bad);
    const o=known.get(r.line_id);
    if(!o){
      row.candidate_operation_ids=EVIDENCE.filter(v=>v.ledger<=cutoff&&compare(r,v).length===0).map(v=>v.operation_id);
      return stop(row.candidate_operation_ids.length?'Matching terms found, but this line ID has no journal binding. A candidate is not an assigned receipt.':'No trusted journal binding for this line ID within the supplied archive.');
    }
    row.operation_id=o.operation_id;row.transaction_hash=o.transaction_hash;
    if(o.ledger>cutoff){row.status='NOT_OBSERVED';return stop('Journal locator falls after checkpoint '+cut+'. Not seen by this cutoff; not a finding of nonpayment.')}
    row.fields=compare(r,o);row.differences=row.fields.map(field=>({field,planned:r[field],observed:o[field]}));
    if(row.fields.length){row.status='MISMATCH';return stop('Bound operation differs in: '+row.fields.join(', ')+'. Investigate; do not resend.')}
    row.status='MATCHED';return stop('All supported fields, including the typed parent memo, match this line’s recorded operation at this cutoff.');
  });
  const summary=Object.fromEntries(STATUSES.map(s=>[s,0]));for(const r of rows)summary[r.status]++;
  const report=freeze({format:'stellar-local-csv/1',cut,cutoff,sourceFileSha256:await sha(csvText),scope,summary,rows});
  receipts.add(report);return report;
}
async function exceptionReport(r){
  if(!receipts.has(r))fail('Use a local CSV evaluation before exporting its exceptions.');
  const report=freeze({format:'stellar-csv-exceptions/1',cut:r.cut,cutoff:r.cutoff,cutoffHash:CUTS[r.cut][1],sourceFileSha256:r.sourceFileSha256,scope,sourcePins:PINS,summary:r.summary,exceptions:r.rows.filter(x=>x.status!=='MATCHED')});
  return freeze({report,sha256:await sha(stable(report))});
}
function keys(x,ks){return x!==null&&typeof x==='object'&&!Array.isArray(x)&&Object.keys(x).length===ks.length&&ks.every(k=>Object.hasOwn(x,k))}
function exact(a,b){return stable(a)===stable(b)}
async function verifyExceptionReport(bundle, current){
  // A valid digest alone is not a signature or proof of origin. To reproduce contents,
  // provide the current locally evaluated CSV + cutoff and compare the complete report.
  try{
    if(!keys(bundle,['report','sha256'])||typeof bundle.sha256!=='string'||!RE.hex.test(bundle.sha256))return false;
    const r=bundle.report;if(!keys(r,['format','cut','cutoff','cutoffHash','sourceFileSha256','scope','sourcePins','summary','exceptions']))return false;
    if(r.format!=='stellar-csv-exceptions/1'||!['A','B'].includes(r.cut)||r.cutoff!==CUTS[r.cut][0]||r.cutoffHash!==CUTS[r.cut][1]||r.scope!==scope||!keys(r.sourcePins,Object.keys(PINS))||Object.keys(PINS).some(k=>r.sourcePins[k]!==PINS[k]))return false;
    if(typeof r.sourceFileSha256!=='string'||r.sourceFileSha256.length!==64||!RE.hex.test(r.sourceFileSha256)||!keys(r.summary,STATUSES)||!Array.isArray(r.exceptions)||r.exceptions.length>MAX_ROWS)return false;
    const total=STATUSES.reduce((a,k)=>a+(Number.isSafeInteger(r.summary[k])&&r.summary[k]>=0?r.summary[k]:NaN),0);
    if(!Number.isSafeInteger(total)||total<1||total>MAX_ROWS||r.exceptions.length!==total-r.summary.MATCHED)return false;
    let prev=0;const seen={MISMATCH:0,NOT_OBSERVED:0,UNVERIFIED:0};
    for(const x of r.exceptions){
      if(!keys(x,['row','line_id','status','reason','operation_id','transaction_hash','fields','differences','candidate_operation_ids'])||!Number.isInteger(x.row)||x.row<=prev||x.row>total||(typeof x.status!=='string'||!Object.hasOwn(seen,x.status))||!idOK(x.line_id)||typeof x.reason!=='string'||!x.reason.length||x.reason.length>300||RE.controls.test(x.reason))return false;
      if(!Array.isArray(x.fields)||x.fields.length>6||new Set(x.fields).size!==x.fields.length||x.fields.some(f=>!HEADERS.slice(1).includes(f)))return false;
      if(!Array.isArray(x.differences)||x.differences.length!==x.fields.length||x.differences.some((d,i)=>!keys(d,['field','planned','observed'])||d.field!==x.fields[i]||typeof d.planned!=='string'||!d.planned.length&&d.field!=='memo'||d.planned.length>MAX_CELL||RE.controls.test(d.planned)||typeof d.observed!=='string'||d.observed!==known.get(x.line_id)?.[d.field]||(d.field==='amount'?amount(d.planned):d.planned)===d.observed))return false;
      if(!Array.isArray(x.candidate_operation_ids)||x.candidate_operation_ids.length>3||new Set(x.candidate_operation_ids).size!==x.candidate_operation_ids.length||x.candidate_operation_ids.some(id=>!EVIDENCE.some(o=>o.ledger<=r.cutoff&&o.operation_id===id)))return false;
      if(x.status==='UNVERIFIED'){if(x.operation_id!==null||x.transaction_hash!==null||x.fields.length)return false}
      else {const o=known.get(x.line_id);if(!o||o.operation_id!==x.operation_id||o.transaction_hash!==x.transaction_hash||x.candidate_operation_ids.length)return false;
        if(x.status==='NOT_OBSERVED'?(o.ledger<=r.cutoff||x.fields.length):(o.ledger>r.cutoff||!x.fields.length))return false;
        if(x.status==='MISMATCH'){const reconstructed={...o,...Object.fromEntries(x.differences.map(d=>[d.field,d.planned]))};if(unsupported(reconstructed)||!exact(compare(reconstructed,o),x.fields))return false;}
      }
      prev=x.row;seen[x.status]++;
    }
    if(Object.keys(seen).some(s=>seen[s]!==r.summary[s])||await sha(stable(r))!==bundle.sha256)return false;
    return current===undefined||receipts.has(current)&&exact((await exceptionReport(current)).report,r);
  }catch{return false}
}
const api=Object.freeze({evaluate,exceptionReport,verifyExceptionReport,exampleCsv:EXAMPLE,scope,sourcePins:PINS,limits:Object.freeze({bytes:MAX_BYTES,rows:MAX_ROWS})});
if(typeof module==='object'&&module.exports)module.exports=api;else Object.defineProperty(root,'StellarCsv',{value:api,enumerable:true});
})(globalThis);
