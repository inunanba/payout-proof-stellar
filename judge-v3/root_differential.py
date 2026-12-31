"""Independent seeded multi-edit exercise (synthetic only, no external I/O)."""
import copy, hashlib, importlib.util, json, random, subprocess, sys
from pathlib import Path
here=Path(__file__).resolve().parent; root=here.parent
spec=importlib.util.spec_from_file_location('v3build',here/'build.py');build=importlib.util.module_from_spec(spec);spec.loader.exec_module(build)
c,b,manifest,pin,j,snap=build.inputs(root);f=build.fixture(root)
rng=random.Random(20261223)
cases={}
for i in range(256):
 rows=copy.deepcopy(f['initial']); complete=i%17!=0
 for k in range(rng.randint(1,6)):
  action=rng.choice(['drop','add','amount','memo','dest','ref','reorder'])
  if action=='add' or not rows:
   rows.append(dict(ref=str(rng.randint(7001,7030)),to=rng.choice(f['receivers']),amount=rng.choice(['5','3.01','0.0000001','922337203685.4775807']),memo=rng.choice(['AWARD/04','AWARD/12','NEW/ROW'])))
  elif action=='reorder':rng.shuffle(rows)
  else:
   t=rng.randrange(len(rows))
   if action=='drop':rows.pop(t)
   elif action=='amount':rows[t]['amount']=rng.choice(['5','0.00000001','0','3.001','922337203685.4775808','7.0'])
   elif action=='memo':rows[t]['memo']=rng.choice(['AWARD/04','AWARD/12','BAD',' ','<not HTML>'])
   elif action=='dest':rows[t]['to']=rng.choice(f['receivers'])
   elif action=='ref':rows[t]['ref']=str(rng.randint(7001,7030))
 cases[str(i)]=[rows,complete]
node="const fs=require('fs'),lab=require(process.argv[1]);const {f,cases}=JSON.parse(fs.readFileSync(0,'utf8'));const out={};for(const [k,[rows,complete]] of Object.entries(cases))out[k]=lab.check(f,rows,complete);console.log(JSON.stringify(out));"
out=json.loads(subprocess.check_output(['node','-e',node,str(here/'engine.js')],input=json.dumps(dict(f=f,cases=cases)).encode()))
counts={}
for key,(rows,complete) in cases.items():
 s=copy.deepcopy(snap);s.update(complete=complete,transactions=[])
 for r in rows:
  t=copy.deepcopy(snap['transactions'][0]);t.update(hash=f['refs'][r['ref']],memo=r['memo'],ledger=4113)
  t['payments'][0].update(id=r['ref'],destination=r['to'],amount=r['amount']);s['transactions'].append(t)
 ref=c.attempt(c.reconcile,b,manifest,pin,j,s);local=out[key]
 assert ref['status']==local['status'],(key,ref,local)
 assert local['resubmit'] is False
 counts[ref['status']]=counts.get(ref['status'],0)+1
 if ref['status']=='UNVERIFIED':
  assert 'lines' not in local and 'matched' not in local
 else:
  assert local['matched']==ref['matched'] and len(local['extras'])==ref['unassigned_successes'],key
  assert [(x['line'],x['state'],sorted(x['diff'])) for x in local['lines']]==[(x['line_id'],x['state'],sorted(x.get('differences',[]))) for x in ref['lines']],key
print(json.dumps({'cases':len(cases),'results':counts,'mismatches':0,'seed':20261223,'engine_sha256':hashlib.sha256((here/'engine.js').read_bytes()).hexdigest()},indent=2))
