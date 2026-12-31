#!/usr/bin/env node
/* Replay only the provided local regular files. No connectivity, package imports or account. */
'use strict';
const fs=require('node:fs'), engine=require('./obs_engine.js');
function read(name,max){let fd=fs.openSync(name,fs.constants.O_RDONLY|fs.constants.O_NONBLOCK);try{const info=fs.fstatSync(fd);if(!info.isFile()||info.size>max)throw Error('Expected a bounded local regular file.');const b=Buffer.alloc(max+1);let p=0;while(p<b.length){const n=fs.readSync(fd,b,p,b.length-p,null);if(!n)break;p+=n}if(p>max)throw Error('Input too large.');return new TextDecoder('utf-8',{fatal:true,ignoreBOM:true}).decode(b.subarray(0,p))}finally{fs.closeSync(fd)}}
(async()=>{const args=process.argv.slice(2), make=args[0]==='--make';if((make&&args.length!==3)||(!make&&args.length!==3))throw Error('Usage: node verify_report.cjs PLAN.csv OBS.json REPORT.json | --make PLAN.csv OBS.json');const [p,o,r]=make?args.slice(1):args,csv=read(p,65536),obs=read(o,1048576);if(make){console.log(JSON.stringify(await engine.exportReport(csv,obs),null,2));return}
 if(!await engine.verifyReport(csv,obs,read(r,2097152)))throw Error('REPORT_MISMATCH');console.log('PASS: replayed both local input files; compared all report fields and digest. No chain authenticity or payment claim.');
})().catch(e=>{console.error('NOT VERIFIED:',e.message);process.exitCode=1});
