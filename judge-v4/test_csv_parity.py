"""Offline parity only for the historical three-line archive, not arbitrary Horizon/CSV.
Usage: python3 -B judge-v4/test_csv_parity.py [path/to/team-proof-v1]
Default: ../team-proof-v1 in published tree, ../baseline/team-proof-v1 in worktree.
"""
import collections, csv, hashlib, importlib.util, io, json, pathlib, random, re, subprocess, sys
D=pathlib.Path(__file__).resolve().parent
P=(pathlib.Path(sys.argv[1]) if len(sys.argv)>1 else next(p for p in [D.parent/'team-proof-v1',D.parent/'baseline/team-proof-v1'] if p.exists()))
s=importlib.util.spec_from_file_location('pinned_team_proof',P/'team_proof.py'); core=importlib.util.module_from_spec(s);s.loader.exec_module(core)
def sha(b):return hashlib.sha256(b).hexdigest()
def fixture(fn):return (P/fn).read_bytes()
original=fixture('as-executed-v1.csv'); journal=fixture('journal.json'); raw=fixture('archived-team.json')
rows,j=core.read_inputs(original,journal)
recorded=core.archived(rows,j,raw)
a=json.loads(raw)
assert sha(raw)=='b851692e43454e0d33d7689353e4a8a8c0f8fea1c61ea0324d3a3f6363bbf1ba'
# Check every projected field, pinned source and checkpoint, independent of JS display.
source_code=(D/'csv_engine.js').read_text()
def constant(name):return json.loads(re.search(r'^const '+name+r'=(.*);$',source_code,re.M)[1])
assert constant('PINS')==dict(revision='9be329778751e49255b5df0c7de98c6e33cfc1d3',journalSha256=sha(journal),archiveSha256=sha(raw),exampleCsvSha256=sha(original))
assert constant('CUTS')=={c:j[c] for c in ('A','B')} and constant('LOWER')==j['lower']
assert constant('HEADERS')==core.FIELDS and constant('EXAMPLE').encode()==original
projected=[]
for item in j['lines']:
 op=next(o for o in a['operations'] if o['id']==item['op']);tx=a['transactions'][item['hash']]
 assert op['type']=='payment' and op['asset_type']=='native' and tx['operation_count']==1
 assert tx['successful'] is op['transaction_successful'] is True
 assert tx['source_account']==op['source_account']==op['from']==j['source']
 assert tx['hash']==tx['id']==op['transaction_hash']==item['hash']
 assert tx['ledger']==item['ledger']==int(op['id'])>>32 and not any('muxed' in k for k in op)
 projected.append(dict(line_id=item['line'],source=op['from'],destination=op['to'],asset='XLM',amount=op['amount'],memo_type=tx['memo_type'],memo=tx.get('memo',''),operation_id=op['id'],transaction_hash=tx['hash'],ledger=tx['ledger']))
assert projected==constant('EVIDENCE')
def encode(rows,eol='\n'):
 f=io.StringIO(newline='');w=csv.DictWriter(f,fieldnames=core.FIELDS,lineterminator=eol);w.writeheader();w.writerows(rows);return f.getvalue()
def native(rows,cut):
 core.check_inputs(rows,j);k=j[cut][0];out=[]
 for r in rows:
  loc=next(l for l in j['lines'] if l['line']==r['line_id'])
  # Original evaluate is batch fail-fast; project input to this bound op to retrieve each row’s verdict.
  one=[o for o in a['operations'] if o['id']==loc['op']]
  try:st=dict(core.evaluate([r],j,one,a['transactions'],k))[r['line_id']]
  except core.ExceptionFound:st='MISMATCH'
  out.append([r['line_id'],{'MATCH':'MATCHED','NOT YET OBSERVED':'NOT_OBSERVED','MISMATCH':'MISMATCH'}[st],loc['op'],loc['hash']])
 return out
rng=random.Random(66023)
jobs=[];expect=[]
for cut in ('A','B'):
 for i in range(130):
  dataset=[dict(r) for r in rows]
  if i>0:
   rng.shuffle(dataset)
   for row in dataset:
    t=rng.randrange(7)
    if t==0:row['amount']=f'{rng.choice([1,4,7])}.{rng.randrange(10_000_000):07d}'
    elif t==1:row['destination']=rng.choice(rows)['destination']
    elif t==2:row.update(memo_type='text',memo='2026122201')
    elif t==3:row.update(memo_type='id',memo=str(rng.randrange(1<<52,1<<64)))
    elif t==4:row.update(memo_type='none',memo='')
    elif t==5:row.update(memo_type='text',memo=rng.choice(['one, comma','two ""quotes""','<script>x</script>','🍵','ORBIT-01']))
  text=encode(dataset,eol=rng.choice(['\n','\r\n']));jobs.append({'csv':text,'cut':cut});expect.append(native(dataset,cut))
output=json.loads(subprocess.run(['node',str(D/'test_csv_bridge.cjs')],input=json.dumps(jobs),capture_output=True,text=True,check=True).stdout)
assert len(output)==len(expect)
counter=collections.Counter()
for ix,(obs,wanted) in enumerate(zip(output,expect)):
 assert 'error' not in obs,(ix,obs)
 assert obs['sha']==sha(jobs[ix]['csv'].encode('utf-8')),(ix,'wrong raw byte SHA')
 got=[[row[0],row[1],row[3],row[4]] for row in obs['rows']]
 assert got==wanted,(ix,got,wanted);counter.update(row[1] for row in got)
for cut in ('A','B'):
 assert [x[1] for x in recorded[cut]]==(['MATCH','MATCH','NOT YET OBSERVED'] if cut=='A' else ['MATCH']*3)
# Original core intentionally treats duplicated manifest identities as an exception; UI conservatively marks every occurrence UNVERIFIED.
dups=[dict(r) for r in rows];dups[1]['line_id']=dups[0]['line_id']
try:core.check_inputs(dups,j)
except core.ExceptionFound:pass
else:raise AssertionError('original core accepted duplicate identities')
# No claim that edited bytes were preapproved.
try:core.read_inputs(original.replace(b'ORBIT-01',b'ORBIT-02'),journal)
except core.ExceptionFound:pass
else:raise AssertionError('original pinned core accepted changed approval bytes')
print(f'{len(jobs)} seeded canonical manifest/checkpoint cases; {sum(counter.values())} row verdicts and all operation locators matched original Python evaluation: {dict(counter)}. Original archive and journal pins verified; no live requests.')
