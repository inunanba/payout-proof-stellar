"""Build the standalone synthetic evidence editor from the existing v2 fixture and Python verifier."""
import argparse, csv, hashlib, importlib.util, io, json, sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
def base(root=None):
    return Path(root) if root else (HERE.parent if (HERE.parent/'judge-v2').exists() else HERE.parent/'baseline')
def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path); m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m); return m
def inputs(root):
    v=load('v2build',root/'judge-v2/build_demo.py')
    c=load('payout',root/'payout-proof-offline-v1/payout_proof.py')
    b,manifest,pin,j,s=v.fixture(c)
    return c,b,manifest,pin,j,s
def fixture(root):
    c,b,manifest,pin,j,s=inputs(root)
    assert pin=='35c47f6cdc7567af8d49edc53e572ab4178de4a0dd3df4d6e48adab6f1cedc0d'
    expected=list(csv.DictReader(io.StringIO(manifest))); d=json.loads((root/'payout-proof-offline-v1/fixtures/batch.json').read_text())
    alt=list(csv.DictReader(io.StringIO(c.read_text(c.ROOT/'prizes.csv'))))[1]['destination']
    obs=[dict(ref=t['payments'][0]['id'],amount=t['payments'][0]['amount'],to=t['payments'][0]['destination'],memo=t['memo']) for t in reversed(s['transactions'])]
    refs={str(7000+n):hashlib.sha256(('fictional-payout-'+str(n)).encode()).hexdigest() for n in range(1,101)}
    lines=[dict(line=x['line_id'],ref=y['operation_id'],amount=x['amount'],to=x['destination'],memo=x['memo']) for x,y in zip(expected,j['links'],strict=True)]
    assert all(refs[y['operation_id']]==y['tx_hash'] for y in j['links'])
    assert all(refs[t['payments'][0]['id']]==t['hash'] for t in s['transactions'])
    return dict(lines=lines,initial=obs,refs=refs,receivers=[expected[0]['destination'],alt],pin=pin,manifest=manifest,rawSha=hashlib.sha256(manifest.encode()).hexdigest())
def html(root):
    src=(HERE/'screen.html.in').read_text()
    return src.replace('/*ENGINE*/',(HERE/'engine.js').read_text()).replace('/*FIXTURE*/null',json.dumps(fixture(root),separators=(',',':')).replace('<','\\u003c'))
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('root',nargs='?'); a=p.parse_args()
    (HERE/'index.html').write_text(html(base(a.root)),encoding='utf-8')
