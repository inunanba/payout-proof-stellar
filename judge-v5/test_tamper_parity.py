"""Offline cross-check of the JS comparison against the pinned Python archive evaluator."""
import csv, hashlib, json, os, pathlib, subprocess, sys, unittest
from copy import deepcopy
ROOT=pathlib.Path(__file__).resolve().parent
choices=[ROOT.parent/'baseline'/'team-proof-v1',ROOT.parent/'team-proof-v1']
BASE=next(p for p in choices if (p/'team_proof.py').exists())
sys.path.insert(0,str(BASE))
import team_proof as oracle

class TamperParity(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        js="""const a=require('./tamper.js');console.log(JSON.stringify({src:a.source,values:
        Object.entries(a.modes).flatMap(([m,[_,line]])=>(line||a.ids).map(id=>a.evaluate(m,id)))}))"""
        cls.data=json.loads(subprocess.check_output(['node','-e',js],cwd=ROOT))
        cls.r,cls.j=oracle.read_inputs((BASE/'as-executed-v1.csv').read_bytes(),(BASE/'journal.json').read_bytes())
        cls.ar=json.loads((BASE/'archived-team.json').read_text())
    def test_references_and_whole_archive(self):
        b=self.data['src']
        self.assertEqual(b['rows'],self.r);self.assertEqual(b['journal'],self.j);self.assertEqual(b['archive'],self.ar)
        self.assertEqual(b['pins'],{f:hashlib.sha256((BASE/f).read_bytes()).hexdigest() for f in b['pins']})
        checked=oracle.archived(self.r,self.j,(BASE/'archived-team.json').read_bytes())
        self.assertEqual([s for _,s in checked['B']],['MATCH']*3)
    def test_every_selectable_case(self):
        matrix=self.data['values']
        self.assertEqual(len(matrix),17) # 5 modes times 3 plus memo & cutoff
        for o in matrix:
            with self.subTest(mode=o['mode'],line=o['id']):
                ar=deepcopy(self.ar)
                l=next(l for l in self.j['lines'] if l['line']==o['id'])
                op=next(x for x in ar['operations'] if x['id']==l['op'])
                t=ar['transactions'][l['hash']]
                m=o['mode']; cutoff=self.j['A' if m=='cutoff' else 'B'][0]
                if m=='amount':
                    from decimal import Decimal as D
                    op['amount']=f"{D(op['amount'])+D('0.0000001'):.7f}"
                elif m=='recipient':op['to']=next(x['destination'] for x in self.r if x['destination']!=op['to'])
                elif m=='parent':op['transaction_hash']=next(x['hash'] for x in self.j['lines'] if x['hash']!=l['hash'])
                elif m=='memo':t['memo_type']='text'
                elif m=='missing':del ar['transactions'][l['hash']]
                try: verdict=dict(oracle.evaluate(self.r,self.j,ar['operations'],ar['transactions'],cutoff))[o['id']]
                except oracle.ExceptionFound:verdict='EXCEPTION'
                except (oracle.Unverified,KeyError):verdict='UNVERIFIED'
                self.assertEqual((o['verdict'],o['cut']),(verdict,cutoff))
                self.assertEqual(len(o['lenses']),4)
if __name__=='__main__':unittest.main()
