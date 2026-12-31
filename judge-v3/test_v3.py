"""Differential test of the standalone editor against the unchanged payout_proof.py engine."""
import argparse,copy,hashlib,json,re,subprocess,unittest,sys
from pathlib import Path
import build
p=argparse.ArgumentParser();p.add_argument('root',nargs='?'); ROOT=build.base(p.parse_args().root);HERE=build.HERE
c,b,manifest,pin,journal,snap=build.inputs(ROOT);F=build.fixture(ROOT)
def oracle(rows,complete):
    s=copy.deepcopy(snap); s['complete']=complete;s['transactions']=[]
    for i,r in enumerate(rows):
        t=copy.deepcopy(snap['transactions'][0]);t['hash']=F['refs'][r['ref']];t['memo']=r['memo'];t['ledger']=4113
        t['payments'][0].update(destination=r['to'],amount=r['amount'],id=r['ref']);s['transactions'].append(t)
    return c.attempt(c.reconcile,b,manifest,pin,journal,s)
def mk():
    cases={}
    def add(k,fn=None,complete=True):
        elems=copy.deepcopy(F['initial'])
        if fn:fn(elems)
        cases[k]=(elems,complete)
    add('base');add('clean',lambda rs:rs[-1].update(ref='7012',memo='AWARD/12'))
    add('amount_mismatch',lambda rs:rs[1].update(amount='5.0000001'))
    add('destination_mismatch',lambda rs:rs[2].update(to=F['receivers'][1]))
    add('memo_mismatch',lambda rs:rs[3].update(memo='OTHER'))
    add('three_field_mismatch',lambda rs:rs[3].update(memo='OTHER',to=F['receivers'][1],amount='17'))
    add('change_locator',lambda rs:rs[2].update(ref='7014'))
    add('duplicate_locator',lambda rs:rs[0].update(ref='7002'))
    add('partial',complete=False);add('partial_with_bad_ref',lambda rs:rs[0].update(ref='7002'),False)
    add('delete_linked',lambda rs:rs.pop(0));add('delete_unassigned',lambda rs:rs.pop());add('all_deleted',lambda rs:rs.clear())
    add('add_clean_missing',lambda rs:rs.append(dict(rs[-1],ref='7012',memo='AWARD/12')))
    add('add_unexpected',lambda rs:rs.append(dict(rs[0],ref='7014',memo='UNPLANNED')))
    add('extra_matching',lambda rs:rs.append(dict(rs[0],ref='7014')))
    add('change_extra_terms',lambda rs:rs[-1].update(to=F['receivers'][1]))
    add('reorder',lambda rs:rs.reverse())
    for v in ['5','0.0000001','922337203685.4775807','0','-1','0.00000001','1e2','05','NaN','922337203685.4775808']:
        add('amount_'+v,lambda rs,v=v:rs[0].update(amount=v))
    add('empty_memo',lambda rs:rs[0].update(memo=''))
    add('space_memo',lambda rs:rs[0].update(memo='   '))
    # Deterministic independent edits across every planned line.
    for k in range(12):
        add(f'spread_{k}',lambda rs,k=k:rs[k].update(amount=f'{k+1}.0000007',memo=f'REV/{k:02d}'))
    return cases
cases=mk();node="""const fs=require('fs'),lab=require(process.argv[1]);const {f,cases}=JSON.parse(fs.readFileSync(0,'utf8'));const out={};for(const [k,[rows,complete]] of Object.entries(cases))out[k]=lab.check(f,rows,complete);process.stdout.write(JSON.stringify(out));"""
raw=subprocess.check_output(['node','-e',node,str(HERE/'engine.js')],input=json.dumps(dict(f=F,cases=cases)).encode())
results=json.loads(raw)
class Test(unittest.TestCase):
    def test_build_exactly_reproducible(self): self.assertEqual(build.html(ROOT).encode(),(HERE/'index.html').read_bytes())
    def test_v2_pin_unchanged(self):self.assertEqual(hashlib.sha256((ROOT/'judge-v2/index.html').read_bytes()).hexdigest(),'d3bda285b2112870ee19ae02feb55fadd71b7be187d88353827df32c88b8b93e')
    def test_fixture_pin(self):self.assertEqual(c.review(b,manifest)[0],F['pin'])
    def test_no_network_surface(self):
        page=(HERE/'index.html').read_text();self.assertIn("connect-src 'none'",page);self.assertNotRegex(page,r'<script[^>]*\bsrc=|\bfetch\(|XMLHttpRequest|WebSocket\(')
    def test_manifest_altered_rejected_by_original(self):
        x=c.attempt(c.reconcile,b,manifest.replace('5.0000000','6.0000000',1),pin,journal,snap)
        self.assertEqual((x['status'],x['reason']),('UNVERIFIED','APPROVAL_MISMATCH'));self.assertNotIn('lines',x)
    def test_distinct_raw_and_canonical_ids(self):
        self.assertEqual(hashlib.sha256(manifest.encode()).hexdigest(),F['rawSha']);self.assertNotEqual(F['pin'],F['rawSha'])
def test_case(name):
    def run(self):
        local=results[name]; rows,complete=cases[name]; ref=oracle(rows,complete);self.assertEqual(local['status'],ref['status']);self.assertIs(local['resubmit'],False)
        if local['status']=='UNVERIFIED':
            self.assertNotIn('lines',local);self.assertNotIn('matched',local);self.assertNotIn('lines',ref);return
        self.assertEqual(local['matched'],ref['matched']);self.assertEqual(len(local['extras']),ref['unassigned_successes'])
        self.assertEqual([(r['line'],r['state'],sorted(r['diff'])) for r in local['lines']],[(r['line_id'],r['state'],sorted(r.get('differences',[]))) for r in ref['lines']])
    return run
for i,name in enumerate(cases):setattr(Test,f'test_{i:02}_{name.replace(".","_")}',test_case(name))
if __name__=='__main__':unittest.main(argv=[sys.argv[0]],verbosity=1)
