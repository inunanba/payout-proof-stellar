'use strict';
const assert=require('node:assert/strict'), test=require('node:test'), fs=require('node:fs');
const a=require('./tamper.js'), s=a.source, r=s.rows[1],l=s.journal.lines[1],B=s.journal.B[0], snap=JSON.stringify(s);
const fresh=()=>[structuredClone(s.archive.operations),structuredClone(s.archive.transactions)];
function model(f,cut=B){const [ops,p]=fresh();f(ops[1],p[l.hash],ops,p);return a.lineResult(r,l,ops,p,cut).verdict}
test('frozen base + independent return refs; original resets after every variant',()=>{
 for(const [m,[label,ids]] of Object.entries(a.modes))for(const id of ids||a.ids){
  const v=a.evaluate(m,id);assert.equal(v.id,id);assert.ok(v.lenses.every(x=>typeof x==='string'&&x.length>20));v.ref.hash='local scratch';
  assert.equal(a.evaluate('original',id).verdict,'MATCH');assert.equal(JSON.stringify(s),snap)
 }
 assert.throws(()=>s.archive.operations[1].amount='9.0000000',TypeError);
 assert.throws(()=>a.evaluate('constructor'),RangeError);assert.throws(()=>a.evaluate('memo','DEMO-01'),RangeError)
});
test('typed ID, stroop, wrong account/parent, missing parent and A-cutoff distinct',()=>{
 assert.equal(a.evaluate('memo').after,'text');assert.equal(a.evaluate('memo').verdict,'EXCEPTION');
 assert.match(a.evaluate('memo').lenses[0],/Totals agree/);assert.match(a.evaluate('memo').lenses[2],/1 visible.*Discarding the type/);
 assert.equal(a.evaluate('amount','DEMO-03').after,'1.0000001');assert.match(a.evaluate('amount','DEMO-03').lenses[0],/11.0000001/);
 assert.equal(a.evaluate('recipient').verdict,'EXCEPTION');assert.equal(a.evaluate('parent').verdict,'EXCEPTION');
 assert.equal(a.evaluate('missing').verdict,'UNVERIFIED');assert.equal(a.evaluate('cutoff').verdict,'NOT YET OBSERVED')
});
test('malformed/contradictory data and unknown checkpoint fail closed, never MATCH',()=>{
 for(const update of [
  (o,t)=>t.successful='true',(o,t)=>t.id='invalid',(o,t)=>t.hash='invalid',(o,t)=>t.ledger+=1,(o,t)=>o.paging_token='12',(o,t)=>o.amount='5e0',
  (o,t)=>delete t.memo_type,(o,t)=>delete t.memo,(o,t)=>delete t.operation_count,(o,t,ops)=>ops.push(ops[1]),(o,t,ops)=>ops.splice(1,1),
  (o,t)=>o.transaction_successful=false,(o,t)=>t.source_account='bad'
 ])assert.equal(model(update),'UNVERIFIED');
 assert.equal(model(()=>{},B-1),'UNVERIFIED');assert.equal(model((o,t)=>{o.transaction_successful=false;t.successful=false}),'EXCEPTION')
});
test('archive lab cannot initiate network or sign/pay; UI receives text only',()=>{
 const src=fs.readFileSync(require.resolve('./tamper.js'),'utf8');
 assert.doesNotMatch(src,/\b(fetch|XMLHttpRequest|WebSocket|EventSource|sendBeacon|localStorage|sessionStorage|signTransaction|innerHTML)\b/)
});
