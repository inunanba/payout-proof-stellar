'use strict';
const assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto'),eng=require('./obs_engine.js');
const fixture=n=>fs.readFileSync(path.join(__dirname,'fixtures',n),'utf8'),csv=fixture('fictional-plan.csv'),obs=fixture('fictional-observations.json'),bundle=fixture('fictional-report.json');
const parsed=()=>JSON.parse(obs), hash=s=>crypto.createHash('sha256').update(s).digest('hex');
let count=0;const check=async(n,f)=>{try{await f();count++}catch(e){e.message=n+': '+e.message;throw e}};
const scoped=(d)=>JSON.stringify(d), run=async(edit,transform=s=>s)=>{const d=parsed(),p=transform(csv);d.journal.plan_sha256=hash(p);edit(d);return eng.evaluate(p,scoped(d))};
const noop=()=>{}, allU=r=>r.rows.every(x=>x.status==='UNVERIFIED');
(async()=>{
 await check('fixture byte-identical to browser defaults',()=>{assert.equal(eng.exampleCsv,csv);assert.equal(eng.exampleObservations,obs)});
 await check('fixture digest and all row details',async()=>{assert(await eng.verifyReport(csv,obs,bundle));const r=(await eng.exportReport(csv,obs)).report;assert.deepEqual(r.summary,{MATCHED:1,MISMATCH:1,NOT_OBSERVED:1,UNVERIFIED:1});assert.deepEqual(r.rows[1].differences,[{field:'amount',planned:'2.5000000',observed:'2.0000000'}]);assert.equal(r.rows[3].reason,'NO_PRIOR_LOCATOR');assert.equal(r.unassigned_successes,1)});
 const edits=[
 ['duplicate op',d=>d.transactions[0].payments.push(d.transactions[0].payments[0])],
 ['repeated transaction',d=>d.transactions.push(d.transactions[0])],
 ['duplicate link',d=>d.journal.links[1].operation_id=d.journal.links[0].operation_id],
 ['unknown plan id',d=>d.journal.links[0].line_id='UNLISTED'],
 ['false export account',d=>d.transactions[0].payments[0].source=d.transactions[0].payments[0].destination],
 ['bad address checksum',d=>d.source=d.source.slice(0,-1)+(d.source.endsWith('A')?'B':'A')],
 ['issuer credit unsupported',d=>d.transactions[0].payments[0].asset='USD'],
 ['unsupported op',d=>d.transactions[0].payments[0].type='path_payment_strict_send'],
 ['failed field not boolean',d=>d.transactions[0].successful=1],
 ['memo overflow',d=>d.transactions[0].memo='18446744073709551616'],
 ['empty text memo',d=>d.transactions[1].memo=' '],
 ['illegal unicode memo',d=>d.transactions[1].memo='\u202e'],
 ['NaN/invalid numeric category',d=>d.through_ledger='710'],
 ['outdated ledger',d=>d.transactions[0].ledger=d.after_ledger],
 ['future ledger',d=>d.transactions[0].ledger=d.through_ledger+1],
 ['impossible link ledger',d=>d.journal.links[1].ledger+=1],
 ['wrong parent same op id',d=>d.transactions[0].hash='3'.repeat(64)],
 ['empty tx payload',d=>d.transactions[0].payments=[]],
 ['extra foreign field',d=>d.wallet_info={} ],
 ['network conflation',d=>d.network='Public Global Stellar Network ; September 2015'],
 ['coverage count disagreement',d=>d.coverage.payment_count--],
 ['integer width',d=>d.through_ledger=2147483648],
 ['agreement on mutable manifest alone fails',d=>d.journal.plan_sha256='1'.repeat(64)],
 ['operation ID leading zero',d=>d.transactions[0].payments[0].id='0'+d.transactions[0].payments[0].id],
 ['native amount overflow',d=>d.transactions[0].payments[0].amount='922337203685.4775808'],
 ['zero amount',d=>d.transactions[0].payments[0].amount='0'],
 ['excessive precision',d=>d.transactions[0].payments[0].amount='0.12345678'],
 ['no implicit number operation id',d=>d.transactions[0].payments[0].id=Number(d.transactions[0].payments[0].id)]
 ];for(const [n,e]of edits)await check(n,()=>assert.rejects(()=>run(e)));
 for(const [n,x] of [['clipped JSON',obs.slice(0,-3)],['duplicate alias',obs.replace('"complete": true','"complete": true,"\\u0063omplete":false')],['fractional counter',obs.replace('"transaction_count": 3','"transaction_count": 3.00000000000000001')],['lone surrogate',obs.replace('Art, winter','\\ud800')],['oversize',' '.repeat(1048577)],['trailing text',obs+'tail']])await check(n,()=>assert.rejects(()=>eng.evaluate(csv,x)));
 for(const [n,e]of [['complete flag false',d=>d.coverage.complete=false],['no terminal empty page',d=>d.coverage.terminal_page_empty=false]])await check(n,async()=>assert(allU(await run(e))));
 await check('failed parent is not a paid operation',async()=>assert.equal((await run(d=>d.transactions[0].successful=false)).rows[0].reason,'PARENT_TRANSACTION_FAILED'));
 await check('same numeric text does not match id',async()=>assert.deepEqual((await run(d=>d.transactions[0].memo_type='text')).rows[0].fields,['memo_type']));
 await check('same account amount cannot fake binding',async()=>assert.equal((await run(d=>d.journal.links.shift())).rows[0].status,'UNVERIFIED'));
 await check('late journal locator never absence',async()=>{let r=await run(d=>{const b=d.journal.links[2];b.ledger=730;b.operation_id=String((730n<<32n)+4097n)});assert.equal(r.rows[2].reason,'LOCATOR_OUTSIDE_WINDOW')});
 await check('duplicate economic terms not green',async()=>{let r=await run(d=>{const extra=structuredClone(d.transactions[0]);extra.hash='c'.repeat(64);extra.payments[0].id=String(BigInt(extra.payments[0].id)+1n);d.transactions.push(extra);d.coverage.payment_count++;d.coverage.transaction_count++});assert.equal(r.rows[0].reason,'POSSIBLE_DUPLICATE')});
 await check('equivalent positive seven decimals',async()=>assert.equal((await run(d=>d.transactions[0].payments[0].amount='5.0000000')).rows[0].status,'MATCHED'));
 await check('scope is per plan sender',async()=>{let r=await run(noop,s=>{const b=parsed();const dest=b.transactions[0].payments[0].destination;return s.replace(b.source,dest)});assert.equal(r.rows[0].reason,'PLAN_SOURCE_OUT_OF_SCOPE')});
 await check('source-only observation format never parses CSV as input',()=>assert.rejects(()=>eng.evaluate(csv,csv)));
 for(const [n,change]of [['raw newline drift',s=>s.replaceAll('\n','\r\n')],['BOM drift',s=>'\ufeff'+s],['tampered expected amount',s=>s.replace(',5,id,',',8,id,')]])await check(n,()=>assert.rejects(()=>eng.evaluate(change(csv),obs)));
 await check('intentionally re-pinned BOM and CRLF work, distinct raw digest',async()=>{const p='\uFEFF'+csv.replaceAll('\n','\r\n'),d=parsed();d.journal.plan_sha256=hash(p);const r=await eng.evaluate(p,JSON.stringify(d));assert.equal(r.summary.MATCHED,1);assert.equal(r.inputs.plan_sha256,hash(p));assert.notEqual(r.inputs.plan_sha256,hash(csv))});
 await check('mutated whitespace in observations fails old receipt',async()=>assert.equal(await eng.verifyReport(csv,obs+' ',bundle),false));
 await check('re-digested false report also fails replay',async()=>{const f=JSON.parse(bundle);f.report.rows[0].status='UNVERIFIED';function canonical(o){if(o===null||typeof o!=='object')return JSON.stringify(o);if(Array.isArray(o))return '['+o.map(canonical).join(',')+']';return '{'+Object.keys(o).sort().map(k=>JSON.stringify(k)+':'+canonical(o[k])).join(',')+'}'}f.sha256=hash(canonical(f.report));assert.equal(await eng.verifyReport(csv,obs,f),false)});
 await check('unknown key appended to report fails',async()=>{const f=JSON.parse(bundle);f.payout_verified=true;assert.equal(await eng.verifyReport(csv,obs,f),false)});
 await check('list order matters for exported report',async()=>{const f=JSON.parse(bundle);f.report.rows.reverse();assert.equal(await eng.verifyReport(csv,obs,f),false)});
 await check('same ledger contradictory journal parents fail',()=>assert.rejects(()=>run(d=>d.journal.links[2].transaction_hash=d.journal.links[0].transaction_hash)));
 console.log('PASS '+count+' independent-input boundary and replay checks');
})().catch(e=>{console.error(e);process.exitCode=1});
