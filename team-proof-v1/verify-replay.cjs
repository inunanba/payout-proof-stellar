'use strict';
const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict'),crypto=require('node:crypto');
const html=fs.readFileSync(process.argv[2],'utf8'),js=html.match(/<script>([\s\S]*?)<\/script>/)[1];
const summary={},rows={},bs=['A','B','tampered','outage'].map(x=>({dataset:{mode:x},setAttribute(k,v){this[k]=v},addEventListener(k,f){this.click=f}}));
vm.runInNewContext(js,{document:{getElementById:i=>i==='summary'?summary:rows,querySelectorAll:()=>bs}});
let n=0;function ok(v,label){assert.ok(v,label);n++}
ok(summary.innerHTML.includes('2 / 3')&&rows.innerHTML.includes('NOT OBSERVED at A'),'A missing');
ok((rows.innerHTML.match(/MATCHED in recorded check/g)||[]).length===2,'A exact 2');
bs[1].click();ok(summary.innerHTML.includes('3 / 3')&&(rows.innerHTML.match(/MATCHED in recorded check/g)||[]).length===3,'B exact 3');
bs[2].click();ok(summary.innerHTML.includes('UNVERIFIED')&&rows.innerHTML.includes('50.0000000')&&!rows.innerHTML.includes('MATCHED in recorded check'),'tampered no verified');
bs[3].click();ok(summary.innerHTML.includes('UNVERIFIED')&&!rows.innerHTML.includes('MATCHED in recorded check'),'missing read no verified');
ok(bs[3]['aria-pressed']==='true'&&bs[0]['aria-pressed']==='false','active state');
ok(html.includes("connect-src 'none'")&&!/fetch\(|XMLHttpRequest|<input|<form/.test(html),'no transport/input');
console.log(JSON.stringify({checks:n,sha256:crypto.createHash('sha256').update(html).digest('hex'),browser:false,liveRead:false}));
