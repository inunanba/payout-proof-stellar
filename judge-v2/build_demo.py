"""Rebuild a standalone judge screen from the two existing, unchanged Python verifiers.
Usage: python3 -B judge-v2/build_demo.py [path/to/stellar-full-orbit]
No network, credentials, persistent dependencies or payment functions.
"""
import argparse,csv,copy,hashlib,importlib.util,io,json
from pathlib import Path
HERE=Path(__file__).resolve().parent

def module(name,path):
    loader=importlib.util.spec_from_file_location(name,path)
    obj=importlib.util.module_from_spec(loader);loader.loader.exec_module(obj);return obj

def fixture(core):
    # All identifiers below are fictional and intentionally not linked to the team record.
    base=core.read_json(core.ROOT/'batch.json');base.update(batch_id='EXHIBIT-12',revision=1)
    to=next(csv.DictReader(io.StringIO(core.read_text(core.ROOT/'prizes.csv'))))['destination']
    prizes=[];raw=[];links=[]
    def tx(n,op,memo):
        h=hashlib.sha256(('fictional-payout-'+str(n)).encode()).hexdigest()
        return {'hash':h,'ledger':4101+n,'successful':True,'memo_type':'text','memo':memo,
                'payments':[{'id':str(op),'type':'payment','source':base['source'],'destination':to,
                'asset_type':'native','asset':'XLM','issuer':'','amount':'5.0000000'}]}
    for n in range(1,13):
        label=f'PRIZE-{n:02d}';memo=f'AWARD/{n:02d}'
        prizes.append([label,to,'XLM','','5.0000000','yes','text',memo])
        t=tx(n,7000+n,memo)
        links.append({'line_id':label,'tx_hash':t['hash'],'operation_id':t['payments'][0]['id']})
        if n!=12: raw.append(t)
    # A distinct extra successful operation for PRIZE-04's economic terms.
    # PRIZE-12 is genuinely absent from this complete *synthetic window*, not proven unpaid forever.
    raw.append(tx(13,7013,'AWARD/04'))
    buffer=io.StringIO();w=csv.writer(buffer,lineterminator='\n');w.writerow(core.HEADER);w.writerows(prizes)
    manifest=buffer.getvalue();pin,doc=core.review(base,manifest)
    journal={'approved_digest':pin,'links':links}
    feed={'kind':'synthetic-v1','network':core.NETWORK,'after_ledger':4100,'through_ledger':4114,
          'complete':True,'transactions':list(reversed(raw))}
    return base,manifest,pin,journal,feed

def data(root):
    core=module('pp_offline',root/'payout-proof-offline-v1/payout_proof.py')
    team=module('pp_team',root/'team-proof-v1/team_proof.py')
    base,manifest,pin,jour,snap=fixture(core)
    # Separate retained fixture pin detects generator drift; never repin edited inputs.
    assert pin=='35c47f6cdc7567af8d49edc53e572ab4178de4a0dd3df4d6e48adab6f1cedc0d',pin
    verify=lambda text,j,s:core.attempt(core.reconcile,base,text,pin,j,s)
    def joint_reference():
        j=copy.deepcopy(jour)
        j['links'][11].update({k:j['links'][3][k] for k in ['tx_hash','operation_id']})
        return j
    partial=dict(snap,complete=False,transactions=snap['transactions'][:-2])
    cases={'complete':verify(manifest,jour,snap),'partial':verify(manifest,jour,partial),
           'reuse':verify(manifest,joint_reference(),snap),'edit':verify(manifest.replace('5.0000000','50.0000000',1),jour,snap)}
    evidence={};by_line={row['line_id']:row for row in csv.DictReader(io.StringIO(manifest))}
    for link in jour['links']:
        r=by_line[link['line_id']];evidence[link['line_id']]={'memo':r['memo'],'op':link['operation_id'],
          'observed':[t['payments'][0]['id'] for t in snap['transactions'] if t['memo']==r['memo']]}
    td=root/'team-proof-v1'
    teamrows,j=team.read_inputs((td/'as-executed-v1.csv').read_bytes(),(td/'journal.json').read_bytes())
    ar=team.archived(teamrows,j,(td/'archived-team.json').read_bytes())
    team_data=[]
    for row,link in zip(teamrows,j['lines'],strict=True):
        assert row['line_id']==link['line']
        team_data.append(dict(line=row['line_id'],to=row['destination'],amount=row['amount'],
                        memo_type=row['memo_type'],memo=row['memo'],op=link['op'],hash=link['hash'],ledger=link['ledger']))
    return {'cases':cases,'evidence':evidence,'pin':pin,'rows':len(by_line),
            'count':len(snap['transactions']),
            'sumPlan':sum(int(core.amount_units(x['amount'])) for x in by_line.values())//10_000_000,
            'sumSeen':sum(int(core.amount_units(t['payments'][0]['amount'])) for t in snap['transactions'])//10_000_000,
            'real':{'outcomes':ar,'rows':team_data,'boundaries':{k:j[k][0] for k in ['lower','A','B']}}}

def html(obj):
    return (HERE/'screen.template.html').read_text().replace('/*DATA*/null',json.dumps(obj,separators=(',',':'),ensure_ascii=True).replace('<','\\u003c'))

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('root',nargs='?',type=Path,default=HERE.parent)
    args=p.parse_args()
    (HERE/'index.html').write_text(html(data(args.root)),encoding='utf-8')
