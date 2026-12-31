"""Optional crosscheck: normalize the unchanged team's historical testnet archive, no network.
Only tests local replay and format compatibility; never an inference of independent prior approval.
"""
import json, sys, tempfile, subprocess, hashlib, importlib.util
from pathlib import Path
H=Path(__file__).resolve().parent
roots=[Path(sys.argv[1])] if len(sys.argv)>1 else [H.parent,H.parent/'baseline']
td=next((r/'team-proof-v1' for r in roots if (r/'team-proof-v1/team_proof.py').is_file()),None)
if not td:raise SystemExit('Pass a baseline with team-proof-v1.')
spec=importlib.util.spec_from_file_location('original_team',td/'team_proof.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
p=td/'as-executed-v1.csv';raw=(td/'archived-team.json').read_bytes();jb=(td/'journal.json').read_bytes();j=json.loads(jb);a=json.loads(raw)
rows,archivej=m.read_inputs(p.read_bytes(),jb)
reference=m.archived(rows,archivej,raw)
with tempfile.TemporaryDirectory() as t:
 for k in ('A','B'):
    hi=j[k][0];lo=j['lower'][0]
    obs=[]
    for op in a['operations']:
        tx=a['transactions'][op['transaction_hash']]
        if not lo<tx['ledger']<=hi:continue
        assert op['type']=='payment' and op['asset_type']=='native' and tx['successful'] and tx['operation_count']==1
        obs.append({'hash':tx['hash'],'ledger':tx['ledger'],'successful':tx['successful'],'memo_type':tx['memo_type'],'memo':tx.get('memo',''),'payments':[{'id':op['id'],'type':op['type'],'source':op['source_account'],'destination':op['to'],'asset':'XLM','amount':op['amount']}]})
    assert a['account_pages']['asc'][-1]==a['account_pages']['desc'][-1]==[]
    d={'format':'stellar-normalized-observation/v1','provenance':'LOCAL_EXPORT','network':j['network'],'source':j['source'],'after_ledger':lo,'through_ledger':hi,'coverage':{'complete':True,'terminal_page_empty':True,'payment_count':len(obs),'transaction_count':len(obs)},'journal':{'plan_sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'links':[{'line_id':l['line'],'operation_id':l['op'],'transaction_hash':l['hash'],'ledger':l['ledger']} for l in j['lines']]},'transactions':obs}
    q=Path(t)/'normalized.json';q.write_text(json.dumps(d));r=json.loads(subprocess.check_output(['node',str(H/'verify_report.cjs'),'--make',str(p),str(q)],text=True))['report']
    assert [row['line_id'] for row in r['rows'] if row['status']=='MATCHED']==[lid for lid,state in reference[k] if state=='MATCH']
    assert r['summary']['MATCHED']==len(obs)==(2 if k=='A' else 3),(k,reference,r)
    assert r['summary']['UNVERIFIED']==3-len(obs) and r['summary']['NOT_OBSERVED']==0,(k,r)
    if k=='A':assert r['rows'][2]['reason']=='LOCATOR_OUTSIDE_WINDOW'
print('PASS historical testnet archive adapter: 2/3 at A (future locator unverified); 3/3 at B. Local records only.')
