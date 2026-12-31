"""Deterministic synthetic input; measure complete CSV parse, normalization and indexed reconciliation (not network)."""
import csv,hashlib,io,json,platform,statistics,time
from pathlib import Path
import account_audit as a
from test_account_audit import S,D,csvtext

def case(n):
    plans=[];ops=[]
    for i in range(n):
        seq=700+(i//80); op=str((seq<<32)+1+i%80)
        h=hashlib.sha256(f'synthetic-transaction-{i}'.encode()).hexdigest()
        amt=f'{1+i%8}.0000000'
        plans.append([f'SYN-{i+1}',D,'XLM','',amt,'yes','id',str(i),h,op])
        row={'type':'payment','id':op,'paging_token':op,'from':S,'to':D,'asset_type':'native','amount':amt,
             'transaction_hash':h,'transaction_successful':True,
             'transaction':{'hash':h,'ledger':seq,'successful':True,'operation_count':1,'memo_type':'id','memo':str(i)}}
        # Know ground truth, rather than only comparing elapsed time.
        if i%100==99:continue
        if i%100==98:row['amount']='7.0000001'
        if i%100==97:row['transaction_successful']=False;row['transaction']['successful']=False
        ops.append(row)
    return csvtext(a.old.HEADER+a.EXT,plans),ops

def measure(n):
    text,raw=case(n);times=[]
    for _ in range(5):
        start=time.perf_counter();r=a.audit(a.parse(text),S,[a.normalize(o) for o in raw],{'synthetic':True})
        times.append(1000*(time.perf_counter()-start))
    want={'MATCHED':n*97//100,'UNVERIFIED':n//100,'MISMATCH':n//100,'FAILED_TX':n//100}
    assert r['summary']==want,(r['summary'],want)
    return {'csv_rows':n,'observations':len(raw),'expected_and_observed':want,'samples_ms':[round(x,2) for x in times],
            'median_ms':round(statistics.median(times),2),'input_sha256':hashlib.sha256(text.encode()).hexdigest()}
if __name__=='__main__':print(json.dumps({'kind':'SYNTHETIC, local CPU only; no RPC, real customers, or transfers','python':platform.python_version(),'sizes':[measure(1000),measure(5000)]},indent=2))
