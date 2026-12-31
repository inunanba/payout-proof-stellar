"""Offline controlled faults. These are not actual failed network transfers."""
import copy
import csv
import io
import json
import unittest
from urllib.parse import parse_qs, urlsplit
import team_proof as p

CSV=(p.BASE/'as-executed-v1.csv').read_bytes()
JOURNAL=(p.BASE/'journal.json').read_bytes()


class Fixture:
    def __init__(self):
        self.rows,self.j=p.read_inputs(CSV,JOURNAL)
        self.lo,self.a,self.b=(self.j[k][0] for k in ('lower','A','B'))
        heads={k:v for k,v in (self.j[x] for x in ('lower','A','B'))}
        heads.update({l['ledger']:l['ledger_hash'] for l in self.j['lines']})
        self.heads={};self.by={n:[] for n in range(self.lo+1,self.b+1)};self.tx={}
        for i,(l,r) in enumerate(zip(self.j['lines'],self.rows)):
            h,n,oid=l['hash'],l['ledger'],l['op']
            src=self.j['source']; dest=r['destination']
            self.by[n].append(dict(id=oid,paging_token=oid,transaction_hash=h,transaction_successful=True,
                                   source_account=src,type='payment',asset_type='native',amount=['5.0000000','5.0000000','1.0000000'][i],
                                   **{'from':src,'to':dest}))
            self.tx[h]=dict(id=h,hash=h,ledger=n,operation_count=1,successful=True,source_account=src,memo_type=['text','id','none'][i])
            if i<2:self.tx[h]['memo']=['ORBIT-01','2026122201'][i]
        prev='0'*64
        for n in range(self.lo,self.b+1):
            h=heads.get(n,format(n,'064x'));records=self.by.get(n,[])
            self.heads[n]=dict(sequence=n,hash=h,prev_hash=prev,tx_set_operation_count=len(records),
                               operation_count=len(records),successful_transaction_count=len(records),failed_transaction_count=0)
            prev=h
        self.filter=lambda path,value:value
    def get(self,path):
        url=urlsplit(path);parts=url.path.split('/')
        if path=='/':value={'network_passphrase':p.NETWORK}
        elif parts[1]=='transactions':value=self.tx[parts[2]]
        elif len(parts)==3:value=self.heads[int(parts[2])]
        else:
            q=parse_qs(url.query); rev=q['order']==['desc']; records=sorted(self.by[int(parts[2])],key=lambda op:int(op['id']),reverse=rev)
            cur=int(q['cursor'][0]) if 'cursor' in q else None
            recs=[op for op in records if cur is None or (int(op['id'])<cur if rev else int(op['id'])>cur)]
            value={'_embedded':{'records':recs[:int(q['limit'][0])]}}
        return self.filter(path,copy.deepcopy(value))


class Tests(unittest.TestCase):
    def setUp(self):
        self.f=Fixture()
        self.ops,self.tx,self.cov=p.collect(self.f.get,self.f.j)
    def ev(self,cut=None):
        return p.evaluate(self.f.rows,self.f.j,self.ops,self.tx,cut or self.f.b)
    def test_archive_projection(self):
        old = p.archived(self.f.rows,self.f.j,(p.BASE/'archived-team.json').read_bytes())
        self.assertEqual(old['A'],self.ev(self.f.a))
        self.assertEqual(old['B'],self.ev(self.f.b))
    def test_archive_modified(self):
        with self.assertRaisesRegex(p.Unverified,'projection changed'):
            p.archived(self.f.rows,self.f.j,(p.BASE/'archived-team.json').read_bytes()+b' ')
    def test_truncated_amount_unknown(self):
        self.ops[0]['amount']=None
        with self.assertRaises(p.Unverified):self.ev()
    def test_a_not_yet_not_unpaid(self):
        self.assertEqual([v for _,v in self.ev(self.f.a)],['MATCH','MATCH','NOT YET OBSERVED'])
    def test_b_all_three(self):
        self.assertEqual(self.ev(),[(f'DEMO-0{i}','MATCH') for i in range(1,4)])
    def test_origin_scope(self):
        for bad in ('https://example.com','/friendbot','/accounts/secret','/transactions','/../../'):
            with self.subTest(bad=bad),self.assertRaises(p.Unverified):p.Horizon()(bad)
    def test_redirect_denied(self):
        with self.assertRaises(p.Unverified):p.NoRedirect().redirect_request(None,None,302,'',{},'https://example.com/')
    def test_changed_five_to_fifty(self):
        with self.assertRaises(p.ExceptionFound):p.read_inputs(CSV.replace(b',5.0000000,',b',50.0000000,',1),JOURNAL)
    def test_journal_tamper(self):
        with self.assertRaises(p.Unverified):p.read_inputs(CSV,JOURNAL+b' ')
    def test_duplicate_assignment(self):
        self.f.j['lines'][1]['op']=self.f.j['lines'][0]['op']
        with self.assertRaises(p.ExceptionFound):p.check_inputs(self.f.rows,self.f.j)
    def test_repeated_line(self):
        self.f.rows[1]['line_id']=self.f.rows[0]['line_id']
        with self.assertRaises(p.ExceptionFound):p.check_inputs(self.f.rows,self.f.j)
    def test_memo_kind_even_same_digits(self):
        self.tx[self.ops[1]['transaction_hash']]['memo_type']='text'
        with self.assertRaisesRegex(p.ExceptionFound,'typed memo'):self.ev()
    def test_memo_value(self):
        self.tx[self.ops[0]['transaction_hash']]['memo']='NOT-OURS'
        with self.assertRaises(p.ExceptionFound):self.ev()
    def test_incomplete_parent(self):
        del self.tx[self.ops[1]['transaction_hash']]['memo']
        with self.assertRaises(p.Unverified):self.ev()
    def test_wrong_source_asset_amount_destination_or_muxed(self):
        for field,value in [('from','OTHER'),('to','OTHER'),('asset_type','credit_alphanum4'),('amount','50.0000000'),('to_muxed','OTHER')]:
            with self.subTest(field=field):
                before=dict(self.ops[0]);self.ops[0][field]=value
                with self.assertRaises(p.ExceptionFound):self.ev()
                self.ops[0]=before
    def test_confirmed_failed_not_resubmitted(self):
        self.tx[self.ops[0]['transaction_hash']]['successful']=False;self.ops[0]['transaction_successful']=False
        with self.assertRaisesRegex(p.ExceptionFound,'do not resend'):self.ev()
    def test_parent_disagreement(self):
        self.tx[self.ops[0]['transaction_hash']]['successful']=False
        with self.assertRaises(p.Unverified):self.ev()
    def test_unexpected_extra(self):
        x=dict(self.ops[0]);x['id']=str(int(x['id'])+1);self.ops.append(x)
        with self.assertRaisesRegex(p.ExceptionFound,'unexpected outgoing'):self.ev()
    def test_missing_on_certified_census(self):
        self.ops.pop()
        with self.assertRaisesRegex(p.ExceptionFound,'absent from this complete'):self.ev()
    def test_no_failure_inference_from_unread_tail(self):
        def filt(path,x):
            if 'cursor=' in path:raise p.Unverified('HTTP 429')
            return x
        self.f.filter=filt
        with self.assertRaisesRegex(p.Unverified,'HTTP 429'):p.collect(self.f.get,self.f.j)
    def test_repeat_cursor(self):
        rec=self.ops[0]
        with self.assertRaisesRegex(p.Unverified,'non-monotonic'):p.walk(lambda _: {'_embedded':{'records':[rec]}},int(rec['id'])>>32,'asc')
    def test_directions_and_totals(self):
        self.f.filter=lambda path,x: {'_embedded':{'records':[]}} if 'order=desc' in path else x
        with self.assertRaisesRegex(p.Unverified,'directions'):p.collect(self.f.get,self.f.j)
        self.f.filter=lambda path,x:x
        self.f.heads[self.f.a]['tx_set_operation_count']=1
        with self.assertRaisesRegex(p.Unverified,'totals'):p.collect(self.f.get,self.f.j)
    def test_missing_sequence(self):
        self.f.heads[self.f.a]['prev_hash']='f'*64
        with self.assertRaisesRegex(p.Unverified,'contiguous'):p.collect(self.f.get,self.f.j)
    def test_network(self):
        self.f.filter=lambda path,x:{'network_passphrase':'mainnet'} if path=='/' else x
        with self.assertRaisesRegex(p.Unverified,'network'):p.collect(self.f.get,self.f.j)
    def test_recheck_changes(self):
        n=0
        def filt(path,x):
            nonlocal n
            if path==f'/ledgers/{self.f.a}':
                n+=1
                if n>=2:x['hash']='a'*64
            return x
        self.f.filter=filt
        with self.assertRaisesRegex(p.Unverified,'changed while'):p.collect(self.f.get,self.f.j)
    def test_ascending_descending_empty_tail(self):
        for c in self.cov.values():
            self.assertEqual(c['asc_pages'][-1],0)
            self.assertEqual(c['desc_pages'][-1],0)
    def test_duplicate_observation(self):
        self.ops.append(self.ops[0])
        with self.assertRaisesRegex(p.Unverified,'duplicate'):self.ev()


if __name__=='__main__':unittest.main()
