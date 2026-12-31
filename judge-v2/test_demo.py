"""Regression checks for the 12-line fictional puzzle and unaltered historical replay.
Run: python3 -B judge-v2/test_demo.py [path/to/stellar-full-orbit]
"""
import copy,hashlib,json,re,sys,unittest
from pathlib import Path
from build_demo import HERE,data,fixture,html,module
ROOT=Path(sys.argv[1]) if len(sys.argv)>1 else HERE.parent
sys.argv=sys.argv[:1]

class Demo(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.c=module('base_offline',ROOT/'payout-proof-offline-v1/payout_proof.py')
        cls.o=data(ROOT)

    def setUp(self):
        self.batch,self.text,self.pin,self.j,self.s=fixture(self.c)
    def verify(self):
        return self.c.attempt(self.c.reconcile,self.batch,self.text,self.pin,self.j,self.s)
    def test_01_totals_identical_but_batch_not_reconciled(self):
        self.assertEqual([12,12,60,60],[self.o[k] for k in ('rows','count','sumPlan','sumSeen')])
        x=self.verify();self.assertEqual((x['status'],x['matched'],x['total'],x['unassigned_successes'],x['resubmit']),('REVIEW',10,12,1,False))
    def test_02_two_specific_exceptions_and_ten_exact(self):
        x=self.verify();self.assertEqual({r['line_id']:r['state'] for r in x['lines'] if r['state']!='MATCHED'},
          {'PRIZE-04':'POSSIBLE_DUPLICATE','PRIZE-12':'NOT_OBSERVED'})
        self.assertEqual(sorted(self.o['evidence']['PRIZE-04']['observed']),['7004','7013'])
        self.assertEqual(self.o['evidence']['PRIZE-12']['observed'],[])
    def test_03_incomplete_read_no_claims(self):
        x=self.o['cases']['partial'];self.assertEqual(x['reason'],'INCOMPLETE_EVIDENCE');self.assertNotIn('lines',x);self.assertFalse(x['resubmit'])
    def test_04_shared_ref_invalidates_journal_not_double_transfer(self):
        x=self.o['cases']['reuse'];self.assertEqual((x['reason'],x['status']),('OPERATION_REUSED','UNVERIFIED'));self.assertNotIn('lines',x)
    def test_05_edited_manifest_fails_closed(self):
        x=self.o['cases']['edit'];self.assertEqual(x['reason'],'APPROVAL_MISMATCH');self.assertFalse(x['resubmit'])
    def test_06_fix_fictional_refs_with_fresh_complete_snapshot(self):
        orig=self.c.read_json(self.c.ROOT/'as-of-4103.json');self.assertTrue(orig['complete'])
        t=self.s['transactions'][0];self.assertEqual(t['memo'],'AWARD/04');self.assertEqual(t['payments'][0]['id'],'7013')
        # Counterfactual clean fixture, NOT a reversal of a recorded transfer.
        t['hash']=self.j['links'][11]['tx_hash'];t['payments'][0]['id']=self.j['links'][11]['operation_id'];t['memo']='AWARD/12'
        x=self.verify();self.assertEqual((x['status'],x['matched'],x['unassigned_successes'],x['resubmit']),('RECONCILED',12,0,False))
    def test_07_reordered_observations_invariant(self):
        a=self.verify();self.s['transactions'].reverse();self.assertEqual(a,self.verify())
    def test_08_remove_extra_returns_missing_only(self):
        self.s['transactions'].pop(0);x=self.verify();self.assertEqual(x['matched'],11);self.assertEqual(x['unassigned_successes'],0);self.assertEqual(x['lines'][11]['state'],'NOT_OBSERVED')
    def test_09_partial_but_looks_sufficient_is_still_unknown(self):
        self.s['complete']=False;x=self.verify();self.assertEqual(x['status'],'UNVERIFIED');self.assertNotIn('matched',x)
    def test_10_wrong_typed_memo_not_a_match(self):
        t=self.s['transactions'][-1];t['memo_type']='id';t['memo']='1';x=self.verify()
        self.assertEqual(x['lines'][0]['state'],'MISMATCH');self.assertIn('memo_type',x['lines'][0]['differences'])
    def test_11_real_checkpoints_from_verified_archive(self):
        r=self.o['real'];self.assertEqual(r['boundaries'],{'lower':6383537,'A':6383541,'B':6383543})
        self.assertEqual([s for _,s in r['outcomes']['A']],['MATCH','MATCH','NOT YET OBSERVED'])
        self.assertEqual([s for _,s in r['outcomes']['B']],['MATCH']*3)
    def test_12_real_equal_amounts_and_receivers_distinct_ops_and_memos(self):
        a,b,c=self.o['real']['rows'];self.assertEqual((a['amount'],a['to']),(b['amount'],b['to']))
        self.assertNotEqual(a['op'],b['op']);self.assertNotEqual(a['memo_type'],b['memo_type']);self.assertTrue(self.o['real']['boundaries']['A']<c['ledger']<=self.o['real']['boundaries']['B'])
    def test_13_no_cross_contamination(self):
        self.assertEqual({z['line'] for z in self.o['real']['rows']},{'DEMO-01','DEMO-02','DEMO-03'})
        self.assertEqual(set(self.o['evidence']),{f'PRIZE-{n:02d}' for n in range(1,13)})
    def test_14_artifact_byte_reproducible(self):
        self.assertEqual(html(data(ROOT)).encode('utf-8'),(HERE/'index.html').read_bytes())
    def test_15_no_external_transport_or_wallet_surface(self):
        h=(HERE/'index.html').read_text();self.assertIn("connect-src 'none'",h);self.assertIn("form-action 'none'",h)
        self.assertFalse(re.search(r'<(?:form|iframe|input)\b|<script[^>]+src=|\bfetch\s*\(|XMLHttpRequest|WebSocket\s*\(',h,re.I))
    def test_16_prior_v1_replay_unaltered(self):
        p=ROOT/'team-proof-v1/Payout-Proof-Replay.html'
        self.assertEqual(hashlib.sha256(p.read_bytes()).hexdigest(),'ccc746b78a8706fe9a8e9fcd17c7a14bf9b718b8105ffdc9d2e299f3b2b6e9f4')
    def test_17_archived_reference_pins_retained(self):
        p=ROOT/'team-proof-v1/as-executed-v1.csv';self.assertEqual(hashlib.sha256(p.read_bytes()).hexdigest(),'ac06ed19f6267fdc68a121a64c9d9201b71b0bc384f0beb034f07c3269a5c670')
    def test_18_no_resubmit_in_any_condition(self):
        self.assertTrue(all(c['resubmit'] is False for c in self.o['cases'].values()))
    def test_19_duplicate_event_in_read_fails_closed(self):
        self.s['transactions'].append(copy.deepcopy(self.s['transactions'][0]));x=self.verify()
        self.assertEqual(x['status'],'UNVERIFIED');self.assertNotIn('lines',x)
    def test_20_wrong_lower_boundary_fails_closed(self):
        self.s['after_ledger']+=1;x=self.verify();self.assertEqual(x['reason'],'WRONG_LEDGER_WINDOW')

if __name__=='__main__': unittest.main(verbosity=2)
