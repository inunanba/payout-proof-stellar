"""Differential: independent JS v5 vs unchanged adjacent original Python on shared subset.
Optional: python -B test_obs_parity.py /path/to/stellar-full-orbit or /path/to/baseline.
No internet or packages. Additional conservative v5 failure rules are tested in test_obs_engine.cjs.
"""
from pathlib import Path
from tempfile import TemporaryDirectory
import csv, io, json, hashlib, subprocess, sys, importlib.util
H=Path(__file__).resolve().parent
def oracle():
    roots=[Path(sys.argv[1])] if len(sys.argv)>1 else [H.parent,H.parent/'baseline']
    p=next((r/'payout-proof-offline-v1/payout_proof.py' for r in roots if (r/'payout-proof-offline-v1/payout_proof.py').is_file()),None)
    if not p:raise SystemExit('Original payout-proof-offline-v1/payout_proof.py required; pass repository root or baseline directory.')
    spec=importlib.util.spec_from_file_location('stellar_original_oracle',p);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
core=oracle()
plan=(H/'fixtures/fictional-plan.csv').read_bytes()
def validate(case,mutate,folder):
    d=json.loads((H/'fixtures/fictional-observations.json').read_bytes()); mutate(d)
    text=io.StringIO(); w=csv.DictWriter(text,fieldnames=core.HEADER,lineterminator='\n');w.writeheader()
    for line in csv.DictReader(io.StringIO(plan.decode())):
        assert line.pop('source')==d['source']
        w.writerow(dict(line,issuer='',memo_required='no' if line['memo_type']=='none' else 'yes'))
    batch=dict(batch_id='DIFFERENTIAL',revision=1,network=d['network'],source=d['source'],after_ledger=d['after_ledger'])
    manifest=text.getvalue();pin,_=core.review(batch,manifest)
    links=[{'line_id':l['line_id'],'tx_hash':l['transaction_hash'],'operation_id':l['operation_id']} for l in d['journal']['links']]
    txs=[]
    for tx in d['transactions']:
        ops=[dict(op,asset_type='native',issuer='') for op in tx['payments']]
        txs.append(dict(tx,payments=ops))
    evidence=dict(kind='synthetic-v1',network=d['network'],after_ledger=d['after_ledger'],through_ledger=d['through_ledger'],complete=d['coverage']['complete'] and d['coverage']['terminal_page_empty'],transactions=txs)
    a=core.attempt(core.reconcile,batch,manifest,pin,dict(approved_digest=pin,links=links),evidence)
    obs=folder/'observations.json';obs.write_text(json.dumps(d));cmd=['node',str(H/'verify_report.cjs'),'--make',str(H/'fixtures/fictional-plan.csv'),str(obs)]
    proc=subprocess.run(cmd,capture_output=True,text=True)
    if case in ('duplicate operation','repeated link','unsupported op','future transaction'):
        assert a['status']=='UNVERIFIED' and proc.returncode!=0,(case,a,proc);return
    if case=='incomplete':
        assert a['status']=='UNVERIFIED' and proc.returncode==0
        assert all(x['status']=='UNVERIFIED' for x in json.loads(proc.stdout)['report']['rows']);return
    assert proc.returncode==0 and a['status']!='UNVERIFIED',(case,a,proc.stderr)
    b=json.loads(proc.stdout)['report']
    states={'NO_BINDING':'UNVERIFIED','AMBIGUOUS':'UNVERIFIED','FAILED_TX':'UNVERIFIED','POSSIBLE_DUPLICATE':'UNVERIFIED'}
    expect=[(x['line_id'],states.get(x['state'],x['state'])) for x in a['lines']]
    assert [(x['line_id'],x['status']) for x in b['rows']]==expect,(case,expect,b)
    assert a['unassigned_successes']==b['unassigned_successes']
    for u,v in zip(a['lines'],b['rows']):
        assert set(v['fields'])=={('amount' if k=='amount_units' else k) for k in u.get('differences',[])},(case,u,v)
def drop(d):d['journal']['links'].pop(0)
def extra(d):
    import copy
    t=copy.deepcopy(d['transactions'][0]);t['hash']='a'*64;t['payments'][0]['id']=str(int(t['payments'][0]['id'])+1)
    d['transactions'].append(t);d['coverage']['payment_count']+=1;d['coverage']['transaction_count']+=1
cases=[('four distinct results',lambda d:None),('no binding',drop),('failed parent',lambda d:d['transactions'][0].update(successful=False)),('same id as text',lambda d:d['transactions'][0].update(memo_type='text')),('duplicate payment terms',extra),('exact decimal',lambda d:d['transactions'][0]['payments'][0].update(amount='5.0000000')),('different destination',lambda d:d['transactions'][0]['payments'][0].update(destination=d['source'])),('incomplete',lambda d:d['coverage'].update(complete=False)),('duplicate operation',lambda d:d['transactions'][0]['payments'].append(d['transactions'][0]['payments'][0])),('repeated link',lambda d:d['journal']['links'].append(d['journal']['links'][0])),('unsupported op',lambda d:d['transactions'][0]['payments'][0].update(type='create_account')),('future transaction',lambda d:d['transactions'][0].update(ledger=999)),('empty window inventory',lambda d:(d.update(transactions=[]),d['coverage'].update(payment_count=0,transaction_count=0))),('reverse source record order',lambda d:d['transactions'].reverse())]
with TemporaryDirectory() as td:
    for case,change in cases:validate(case,change,Path(td))
print(f'PASS {len(cases)} original-Python differential scenarios on their shared fictional subset.')
