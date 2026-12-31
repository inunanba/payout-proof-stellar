// Restricted interactive lens for the EXHIBIT-12 fixture only. Python is the independent reference.
// Every ref identifies a specific (transaction hash, operation ID) pair. In this fixture all
// operations are successful, in the same complete synthetic window and have fixed source/native asset.
const Lab = (() => {
const units=v=>{if(typeof v!=='string'||!/^(?:0|[1-9][0-9]{0,11})(?:\.[0-9]{1,7})?$/.test(v))throw Error('Invalid amount: enter a positive decimal with at most 7 places.');const [i,f='']=v.split('.');const n=BigInt(i)*10000000n+BigInt(f.padEnd(7,'0'));if(n<=0n||n>9223372036854775807n)throw Error('Amount is outside the Stellar int64 range.');return n;};
const fmt=n=>{const f=String(n%10000000n).padStart(7,'0').replace(/0+$/,'');return String(n/10000000n)+(f?'.'+f:'');};
const sig=r=>JSON.stringify([r.to,units(r.amount).toString(),r.memo]);
function check(f,rows,complete){
 try{
 if(!complete)throw Error('INCOMPLETE_EVIDENCE');
 if(!Array.isArray(rows)||rows.length>100)throw Error('Observation limit is 100.');
 const by=new Map(),planKeys=new Set(f.lines.map(l=>l.ref));
 for(const o of rows){if(!Object.hasOwn(f.refs,o.ref))throw Error('Unknown reference. Use a fictional operation from 7001 to 7100.');if(by.has(o.ref))throw Error('TX_HASH_INVALID_OR_REUSED');units(o.amount);if(!f.receivers.includes(o.to))throw Error('Unknown demo destination.');if(typeof o.memo!=='string'||!o.memo.trim()||!/^[ -~]{1,28}$/.test(o.memo))throw Error('Use 1–28 printable ASCII characters for this demo memo.');by.set(o.ref,o);}
 const extras=rows.filter(r=>!planKeys.has(r.ref));
 const lines=f.lines.map(l=>{const o=by.get(l.ref);const extra=extras.filter(r=>sig(l)===sig(r));const diff=!o?[]:[...(units(o.amount)!==units(l.amount)?['amount_units']:[]),...(o.to!==l.to?['destination']:[]),...(o.memo!==l.memo?['memo']:[])];
 return {line:l.line,state:!o?'NOT_OBSERVED':diff.length?'MISMATCH':extra.length?'POSSIBLE_DUPLICATE':'MATCHED',diff,expected:l,observed:o||null,extra:extra.map(r=>r.ref)};});
 const matched=lines.filter(r=>r.state==='MATCHED').length;
 return {status:matched===lines.length&&!extras.length?'RECONCILED':'REVIEW',matched,lines,extras:extras.map(r=>r.ref),total:fmt(rows.reduce((s,r)=>s+units(r.amount),0n)),resubmit:false};
 }catch(e){return {status:'UNVERIFIED',reason:e.message,resubmit:false};}
}
return {units,fmt,check};
})();
if(typeof module!=='undefined'&&module.exports)module.exports=Lab;
