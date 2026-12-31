/* Offline projections: linked to independently pinned source files; see test_tamper_parity.py. */
(function(){'use strict';
const bundle={"rows":[{"line_id":"DEMO-01","source":"GDK7JIV4U2XADKSYT6JTMIXGT5VOI4CQ3B3ABL7EKVWXS6DOJJHXTZ4T","destination":"GD23SLTYZMH7KEYZXDJK4ITJYIFRJEIHNZZXH3KZQWP6RFNB43NYLGME","asset":"XLM","amount":"5.0000000","memo_type":"text","memo":"ORBIT-01"},{"line_id":"DEMO-02","source":"GDK7JIV4U2XADKSYT6JTMIXGT5VOI4CQ3B3ABL7EKVWXS6DOJJHXTZ4T","destination":"GD23SLTYZMH7KEYZXDJK4ITJYIFRJEIHNZZXH3KZQWP6RFNB43NYLGME","asset":"XLM","amount":"5.0000000","memo_type":"id","memo":"2026122201"},{"line_id":"DEMO-03","source":"GDK7JIV4U2XADKSYT6JTMIXGT5VOI4CQ3B3ABL7EKVWXS6DOJJHXTZ4T","destination":"GCHDDZSYIS32OUPNBMW6JJGJFSPNBNOXSIJQYWTLND6YB2JNTSP5A3WF","asset":"XLM","amount":"1.0000000","memo_type":"none","memo":""}],"journal":{"network":"Test SDF Network ; September 2015","source":"GDK7JIV4U2XADKSYT6JTMIXGT5VOI4CQ3B3ABL7EKVWXS6DOJJHXTZ4T","lower":[6383537,"a3c6dadb3d200e9f76760b3d4467da9346266441f1025f7ffc327ebcd26165a8"],"A":[6383541,"a71be672e4d4835614b3be69389093ff675b1d40d278de0a749f7e6b23987467"],"B":[6383543,"58494b65b624b2caec44a87db09ca3631da5ea9bb6dcb14db0daba498c1197eb"],"lines":[{"line":"DEMO-01","hash":"610c61794bb53d6a565d5eb6f206f1985b92c25b986b02f7d63ed5dc8af4f1c6","op":"27417091237756929","ledger":6383539,"ledger_hash":"12ecad0426bc372f28ade53e55e77796719dfc859e3311396d7bd100996d87d3"},{"line":"DEMO-02","hash":"a2bca734e065433aeae9228007389c54cb784d959b032ac02252ebcee03ef93a","op":"27417095532744705","ledger":6383540,"ledger_hash":"8ada88404baf19fa550dfa4d5729d635ad25736c42ffe3b4e534502f5f6a6f5a"},{"line":"DEMO-03","hash":"75e3cbaabb3a153fe8cb7870a70d02d8ac1f910ad9f8d25a522f26ab97caab1c","op":"27417104122699777","ledger":6383542,"ledger_hash":"8d69850acbaac8d2d0af31749ca62d685ff32330eb5e100849adaed17ec5f354"}]},"archive":{"account_pages":{"asc":[["27417074057887745","27417091237756929","27417095532744705","27417104122699777"],[]],"desc":[["27417104122699777","27417095532744705","27417091237756929","27417074057887745"],[]]},"boundary_headers":{"A":{"closed_at":"2026-12-22T12:09:22Z","hash":"a71be672e4d4835614b3be69389093ff675b1d40d278de0a749f7e6b23987467","sequence":6383541},"B":{"closed_at":"2026-12-22T12:09:32Z","hash":"58494b65b624b2caec44a87db09ca3631da5ea9bb6dcb14db0daba498c1197eb","sequence":6383543}},"description":"Projection of the operator-recorded Horizon GET responses; historical, testnet only. Source account payments pages (successes), not a live full-ledger census.","operations":[{"amount":"5.0000000","asset_type":"native","from":"GDK7JIV4U2XADKSYT6JTMIXGT5VOI4CQ3B3ABL7EKVWXS6DOJJHXTZ4T","id":"27417091237756929","paging_token":"27417091237756929","source_account":"GDK7JIV4U2XADKSYT6JTMIXGT5VOI4CQ3B3ABL7EKVWXS6DOJJHXTZ4T","to":"GD23SLTYZMH7KEYZXDJK4ITJYIFRJEIHNZZXH3KZQWP6RFNB43NYLGME","transaction_hash":"610c61794bb53d6a565d5eb6f206f1985b92c25b986b02f7d63ed5dc8af4f1c6","transaction_successful":true,"type":"payment"},{"amount":"5.0000000","asset_type":"native","from":"GDK7JIV4U2XADKSYT6JTMIXGT5VOI4CQ3B3ABL7EKVWXS6DOJJHXTZ4T","id":"27417095532744705","paging_token":"27417095532744705","source_account":"GDK7JIV4U2XADKSYT6JTMIXGT5VOI4CQ3B3ABL7EKVWXS6DOJJHXTZ4T","to":"GD23SLTYZMH7KEYZXDJK4ITJYIFRJEIHNZZXH3KZQWP6RFNB43NYLGME","transaction_hash":"a2bca734e065433aeae9228007389c54cb784d959b032ac02252ebcee03ef93a","transaction_successful":true,"type":"payment"},{"amount":"1.0000000","asset_type":"native","from":"GDK7JIV4U2XADKSYT6JTMIXGT5VOI4CQ3B3ABL7EKVWXS6DOJJHXTZ4T","id":"27417104122699777","paging_token":"27417104122699777","source_account":"GDK7JIV4U2XADKSYT6JTMIXGT5VOI4CQ3B3ABL7EKVWXS6DOJJHXTZ4T","to":"GCHDDZSYIS32OUPNBMW6JJGJFSPNBNOXSIJQYWTLND6YB2JNTSP5A3WF","transaction_hash":"75e3cbaabb3a153fe8cb7870a70d02d8ac1f910ad9f8d25a522f26ab97caab1c","transaction_successful":true,"type":"payment"}],"source_file_sha256":{"raw/DEMO-01-operations.json":"757144bc7d593c34c8a94f8037e2fe43fe3f05fd5cc62bdfcf881518af356118","raw/DEMO-01-transaction.json":"d9298401a3446725c7e08c0304b6cc9e79d77289a93a2ea23e4f4810980191dd","raw/DEMO-02-operations.json":"ea45b9e90f934506a2b5896dec18f14577d787d446e278e23d335aef85c45bf4","raw/DEMO-02-transaction.json":"29d80a621e94997d9aac5ab8b6c77e14fbc617b244a04c59d5481df5a91b9425","raw/DEMO-03-operations.json":"4fc9339982db04a590f62b5ce7554a62b2c2d0c20734baedbb0d90e487146487","raw/DEMO-03-transaction.json":"b796b2e8eefdc7cb09d6ee52fb9a62d83aec7755b34ad4257862662a090f9ead","raw/checkpoint-A-ledger.json":"cacdebf3733e6246d7f7d390f5a8fbbe713b45345d29855610f57646ba27e143","raw/checkpoint-B-ledger.json":"40e22c019088b730d3863ec73701fe812d2f833613e59f6492e01567c4ccf5ca","raw/distributor-payments-asc-next-page.json":"69f55317678b11bdb451ecfbe14da9013076593d39d4b987ddd7f7e980fa525f","raw/distributor-payments-asc.json":"ce974211c58ae745e3149c6781f11f04c4408ecce7d04c98dbf85a11fb5c9c07","raw/distributor-payments-desc-next-page.json":"c1cd87be3cd58b57c7ce74106bd3d3ea176e9c7d04471e9b4648eeb0c7e6fbfc","raw/distributor-payments-desc.json":"aa8a1ed6ace416c109e1a55e924f6256d50b8962a4090be04dd67b860407b363"},"transactions":{"610c61794bb53d6a565d5eb6f206f1985b92c25b986b02f7d63ed5dc8af4f1c6":{"created_at":"2026-12-22T12:09:12Z","hash":"610c61794bb53d6a565d5eb6f206f1985b92c25b986b02f7d63ed5dc8af4f1c6","id":"610c61794bb53d6a565d5eb6f206f1985b92c25b986b02f7d63ed5dc8af4f1c6","ledger":6383539,"memo":"ORBIT-01","memo_type":"text","operation_count":1,"source_account":"GDK7JIV4U2XADKSYT6JTMIXGT5VOI4CQ3B3ABL7EKVWXS6DOJJHXTZ4T","successful":true},"75e3cbaabb3a153fe8cb7870a70d02d8ac1f910ad9f8d25a522f26ab97caab1c":{"created_at":"2026-12-22T12:09:27Z","hash":"75e3cbaabb3a153fe8cb7870a70d02d8ac1f910ad9f8d25a522f26ab97caab1c","id":"75e3cbaabb3a153fe8cb7870a70d02d8ac1f910ad9f8d25a522f26ab97caab1c","ledger":6383542,"memo_type":"none","operation_count":1,"source_account":"GDK7JIV4U2XADKSYT6JTMIXGT5VOI4CQ3B3ABL7EKVWXS6DOJJHXTZ4T","successful":true},"a2bca734e065433aeae9228007389c54cb784d959b032ac02252ebcee03ef93a":{"created_at":"2026-12-22T12:09:17Z","hash":"a2bca734e065433aeae9228007389c54cb784d959b032ac02252ebcee03ef93a","id":"a2bca734e065433aeae9228007389c54cb784d959b032ac02252ebcee03ef93a","ledger":6383540,"memo":"2026122201","memo_type":"id","operation_count":1,"source_account":"GDK7JIV4U2XADKSYT6JTMIXGT5VOI4CQ3B3ABL7EKVWXS6DOJJHXTZ4T","successful":true}}},"pins":{"as-executed-v1.csv":"ac06ed19f6267fdc68a121a64c9d9201b71b0bc384f0beb034f07c3269a5c670","journal.json":"43e66ca28a3b5c000b230c507a3257cbfd2e05330f72b7f5ea8e2b2f8d57dac9","archived-team.json":"b851692e43454e0d33d7689353e4a8a8c0f8fea1c61ea0324d3a3f6363bbf1ba"}};
const deepFreeze=o=>{if(o&&typeof o==='object'&&!Object.isFrozen(o)){Object.values(o).forEach(deepFreeze);Object.freeze(o)}return o};
deepFreeze(bundle);
const copy=o=>JSON.parse(JSON.stringify(o));
const rows=bundle.rows, j=bundle.journal, ar=bundle.archive;
const modes=deepFreeze({
 original:['Original at B',null], memo:['Memo ID → text, same digits',['DEMO-02']],
 amount:['Add one stroop',null], recipient:['Swap recipient',null],
 parent:['Point to a different transaction',null], cutoff:['Use earlier checkpoint A',['DEMO-03']],
 missing:['Remove the parent record',null]});
const ids=rows.map(r=>r.line_id), fmt=n=>(n/10000000n).toString()+'.'+(n%10000000n).toString().padStart(7,'0');
const stroops=v=>typeof v==='string'&&/^(0|[1-9][0-9]{0,11})\.[0-9]{7}$/.test(v)?BigInt(v.replace('.','')):null;
function lineResult(r,l,ops,txs,cut){
 const ret=(v,s)=>({verdict:v,reason:s});
 if(![j.A[0],j.B[0]].includes(cut))return ret('UNVERIFIED','Unknown checkpoint; no comparison.');
 if(!l||l.line!==r.line_id)return ret('UNVERIFIED','The journal does not bind this prize line.');
 const sameId=ops.filter(o=>o.id===l.op);
 if(sameId.length!==1)return ret('UNVERIFIED','Missing or ambiguous operation in the archived projection; no complete ledger census.');
 const op=sameId[0];
 if(!/^\d+$/.test(op.id)||op.paging_token!==op.id||BigInt(op.id)>>32n!==BigInt(l.ledger))return ret('UNVERIFIED','Operation identity or ledger does not agree with the journal.');
 if(l.ledger>cut)return ret('NOT YET OBSERVED','The bound operation is at ledger '+l.ledger+', later than checkpoint '+cut+'. Not visible yet does not mean unpaid.');
 if(op.transaction_hash!==l.hash)return ret('EXCEPTION','The operation points to a different parent transaction than the journal. A success elsewhere is not this receipt.');
 const tx=Object.hasOwn(txs,l.hash)?txs[l.hash]:null;
 if(!tx||tx.hash!==l.hash||tx.id!==l.hash||tx.ledger!==l.ledger||typeof tx.successful!=='boolean'||tx.successful!==op.transaction_successful)return ret('UNVERIFIED','The parent transaction is missing or inconsistent. Its success and typed memo cannot be verified.');
 if(!Number.isSafeInteger(tx.operation_count)||tx.operation_count<1||![tx.source_account,op.source_account].every(v=>typeof v==='string'&&/^G[A-Z2-7]{55}$/.test(v))||typeof op.type!=='string')return ret('UNVERIFIED','Malformed transaction or operation; withhold a verdict.');
 if(!tx.successful)return ret('EXCEPTION','The linked transaction failed. Investigate; do not resend.');
 if(op.type!=='payment'||tx.operation_count!==1||op.asset_type!=='native'||op.from!==r.source||op.source_account!==r.source||tx.source_account!==r.source||['from_muxed','to_muxed','source_account_muxed'].some(k=>Object.hasOwn(op,k)))return ret('EXCEPTION','The linked operation does not satisfy the supported payment terms.');
 if(stroops(op.amount)===null||typeof op.to!=='string')return ret('UNVERIFIED','The payment amount or recipient is malformed.');
 if(op.amount!==r.amount)return ret('EXCEPTION','The expected '+r.amount+' XLM and the copied '+op.amount+' XLM differ. A single stroop is enough.');
 if(op.to!==r.destination)return ret('EXCEPTION','The linked payment names a different recipient from the expected prize line.');
 if(!['none','text','id','hash','return'].includes(tx.memo_type)||(tx.memo_type!=='none'&&typeof tx.memo!=='string'))return ret('UNVERIFIED','The parent has no usable typed memo.');
 if(tx.memo_type!==r.memo_type||(tx.memo_type==='none'?tx.memo!=null:tx.memo!==r.memo))return ret('EXCEPTION','The memo does not match both type and value. The digits may look identical; a text memo is not a numeric ID.');
 return ret('MATCH','The archived operation, parent transaction, amount, recipient and typed memo agree with this executed prize line at the chosen checkpoint.');
}
function evaluate(mode='original',id){
 if(!Object.hasOwn(modes,mode))throw new RangeError('Unknown scenario');
 const allowed=modes[mode][1]||ids; id=id===undefined?allowed[0]:id;
 if(!allowed.includes(id))throw new RangeError('Line unavailable for this single-field comparison');
 const r=rows.find(x=>x.line_id===id), l=j.lines.find(x=>x.line===id);
 const ops=copy(ar.operations), txs=copy(ar.transactions), op=ops.find(x=>x.id===l.op),tx=txs[l.hash];
 let cut=j.B[0], field='No change',before='Original',after='Original';
 const set=(o,k,v,path)=>{field=path;before=o[k];after=v;o[k]=v};
 if(mode==='memo') set(tx,'memo_type','text','Parent memo type');
 if(mode==='amount')set(op,'amount',fmt(stroops(op.amount)+1n),'Operation amount (XLM)');
 if(mode==='recipient')set(op,'to',rows.find(x=>x.destination!==op.to).destination,'Operation recipient');
 if(mode==='parent')set(op,'transaction_hash',j.lines.find(x=>x.hash!==l.hash).hash,'Operation → parent hash');
 if(mode==='missing'){field='Parent lookup';before='Record available';after='Record missing';delete txs[l.hash]}
 if(mode==='cutoff'){field='Read checkpoint';before='B · '+cut;cut=j.A[0];after='A · '+cut}
 const result=lineResult(r,l,ops,txs,cut);
 const vis=ops.filter(o=>(BigInt(o.id)>>32n)<=BigInt(cut)&&o.transaction_successful===true);
 const total=vis.reduce((sum,o)=>sum+stroops(o.amount),0n),expected=rows.reduce((sum,x)=>sum+stroops(x.amount),0n);
 const account=vis.filter(o=>o.to===r.destination);const display=vis.map(o=>txs[o.transaction_hash]).filter(Boolean).map(t=>t.memo??'');
 const sameMemo=display.filter(m=>m===r.memo).length;
 const lens1=fmt(total)+' XLM visible vs '+fmt(expected)+' planned. '+(total===expected?'Totals agree; that does not identify a prize.':mode==='cutoff'?'An earlier window is short of the final total, not proof of nonpayment.':'The total changes, but not which line changed.');
 const lens2=account.length+' successful payment'+(account.length===1?'':'s')+' visible to the expected recipient. '+(mode==='recipient'?'A recipient-aware reader can notice the changed distribution.':'Success and recipient alone do not bind a prize to its operation.');
 const lens3=sameMemo+' visible parent memo value'+(sameMemo===1?'':'s')+' matching '+(r.memo?JSON.stringify(r.memo):'(empty)')+'. '+(mode==='missing'?'Missing parent data cannot be read as an empty memo.':mode==='memo'?'Discarding the type hides this edit.':'A display string is not a receipt identity.');
 const lens4=result.verdict+'. '+result.reason;
 return {mode,id,field,before,after,cut,...result,lenses:[lens1,lens2,lens3,lens4],ref:copy(l)};
}
const api=Object.freeze({evaluate,lineResult,modes,ids:Object.freeze([...ids]),source:bundle});
if(typeof module!=='undefined'&&module.exports)module.exports=api;
if(typeof document==='undefined')return;
const el=id=>document.getElementById(id),sc=el('tamperScenario'),ln=el('tamperLine');
if(!sc||!ln)return;
const opt=(value,title)=>{const o=document.createElement('option');o.value=value;o.textContent=title;return o};
for(const [k,[title]] of Object.entries(modes))sc.append(opt(k,title));
function draw(){
 const o=evaluate(sc.value,ln.value);const diff=el('tamperDiff');diff.textContent=o.mode==='original'?'Original archive, checkpoint B. No fields have changed.':o.field+': '+o.before+' → '+o.after+'. Only a disposable copy was changed.';
 el('tamperVerdict').textContent=o.id+' · '+o.verdict;el('tamperReason').textContent=o.reason;
 const receipt=el('tamperReceipt');receipt.replaceChildren();for(const [k,v] of [['Operation ID',o.ref.op],['Journaled parent (unchanged)',o.ref.hash],['Ledger',o.ref.ledger],['Executed manifest SHA-256 (unchanged)',bundle.pins['as-executed-v1.csv']],['Original archive SHA-256 (unchanged)',bundle.pins['archived-team.json']]]){let a=document.createElement('dt'),b=document.createElement('dd');a.textContent=k;b.textContent=v;receipt.append(a,b)}
 const lenses=el('tamperLenses');lenses.replaceChildren();['Total only','Success list','Memo string','Payout Proof'].forEach((name,i)=>{const box=document.createElement('article'),h=document.createElement('h3'),p=document.createElement('p');box.className='card'+(i===3?' emph':'');h.textContent=name;p.textContent=o.lenses[i];box.append(h,p);lenses.append(box)});
}
function select(){const prev=ln.value,items=modes[sc.value][1]||ids;ln.replaceChildren(...items.map(i=>opt(i,i)));ln.value=items.includes(prev)?prev:items[0];draw()}
sc.onchange=select;ln.onchange=draw;el('tamperReset').onclick=()=>{sc.value='original';select()};sc.value='original';select();
})();
