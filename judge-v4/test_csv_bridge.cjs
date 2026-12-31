'use strict';
const api=require('./csv_engine.js'), fs=require('node:fs');
(async()=>{
 const jobs=JSON.parse(fs.readFileSync(0,'utf8')),data=[];
 for(const {csv,cut} of jobs){
    try{const r=await api.evaluate(csv,cut);data.push({sha:r.sourceFileSha256,summary:r.summary,rows:r.rows.map(x=>[x.line_id,x.status,x.fields,x.operation_id,x.transaction_hash])})}
    catch(e){data.push({error:String(e.message)})}
 }
 process.stdout.write(JSON.stringify(data));
})().catch(e=>{console.error(e);process.exitCode=1});
