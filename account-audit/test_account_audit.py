import base64,binascii,csv,io,json,threading,unittest,urllib.request,urllib.error
from pathlib import Path
import account_audit as a
import serve_audit as web

def key(tag,sub=None):
    b=bytes([48 if sub is None else 96])+bytes([tag])*32+(b'' if sub is None else sub.to_bytes(8,'big'))
    return base64.b32encode(b+binascii.crc_hqx(b,0).to_bytes(2,'little')).decode().rstrip('=')

S=key(1);D=key(2);HASH='ab'*32
def csvtext(head, rows):
    o=io.StringIO(newline='');w=csv.writer(o);w.writerow(head);w.writerows(rows);return o.getvalue()
def operation(i=1,**delta):
    k=str((33<<32)+i)
    r=dict(type='payment',id=k,paging_token=k,transaction_hash=HASH,transaction_successful=True,
           transaction={'hash':HASH,'successful':True,'ledger':33,'memo_type':'text','memo':'A','operation_count':1},
           asset_type='native',amount='1.0000000',to=D,**{'from':S})
    r.update(delta);return r
def plan(k=None,h=HASH,kind='text',memo='A',label='line',dest=D,code='XLM',issuer=''):
    return [label,dest,code,issuer,'1','no' if kind=='none' else 'yes',kind,memo,h,k or '']
def cplan(*rows):return csvtext(a.old.HEADER+a.EXT,rows)
def sdpcsv(*rows):
    maps=[]
    for r in rows:
        d={'ID':'sd1','StellarTransactionID':HASH,'Asset.Code':'XLM','Amount':'1','Status':'SUCCESS','ReceiverWallet.Address':D,'Receiver.Email':'never-export@example.invalid'}
        d.update(r);maps.append([d.get(k,'') for k in a.SDP])
    return csvtext(a.SDP,maps)
def fetcher(pages,obs=None):
    it=iter(pages)
    def f(path):
        if obs is not None:obs.append(path)
        item=next(it)
        if isinstance(item,Exception):raise item
        return {'_embedded':{'records':item}}
    return f
def audit(text=None,recs=None,source=S):
    return a.run(text or cplan(plan(operation()['id'])),source,get=fetcher([recs if recs is not None else [operation()],[]]))
def row(*args,**kwargs):return audit(*args,**kwargs)['lines'][0]
class Evidence(unittest.TestCase):
    def test_exact(self):self.assertEqual(row()['state'],'MATCHED')
    def test_sdp(self):
        r=audit(sdpcsv({}));self.assertEqual(r['summary'],{'MATCHED':1});self.assertNotIn('never-export',json.dumps(r))
    def test_zero_hash_sdp(self):self.assertEqual(row(sdpcsv({'StellarTransactionID':''}))['reason'],'NO_PAYMENT_REFERENCE')
    def test_amount_only(self):self.assertNotEqual(row(cplan(plan(None,'','none','')))['state'],'MATCHED')
    def test_wrong_tx_type(self):self.assertEqual(row(cplan(plan(None,'bad')))['reason'],'INVALID_TX_HASH')
    def test_duplicate_rows(self):
        r=audit(cplan(plan(),plan(label='two')));self.assertEqual(r['summary'],{'AMBIGUOUS':2})
    def test_exact_op_in_batch(self):
        newer=operation(2);r=audit(cplan(plan(operation()['id'])),[newer,operation()]);self.assertEqual(r['lines'][0]['state'],'MATCHED');self.assertEqual(r['lines'][0]['same_terms_observed_count'],2)
    def test_same_tx_multiple(self):self.assertEqual(row(sdpcsv({}),[operation(2),operation()])['state'],'AMBIGUOUS')
    def test_partial_group(self):
        op=operation();op['transaction']['operation_count']=2;self.assertEqual(row(sdpcsv({}),[op])['reason'],'TX_HASH_ONLY_INCOMPLETE_OPERATION_COVERAGE')
    def test_complete_group(self):
        ops=[operation(2,to=key(3)),operation()];[x['transaction'].update(operation_count=2) for x in ops]
        self.assertEqual(row(sdpcsv({}),ops)['state'],'MATCHED')
    def test_hash_boundary_partial_page_does_not_assign(self):
        upper=operation(2);upper['transaction']['operation_count']=2
        partial=a.run(sdpcsv({}),S,1,1,fetcher([[upper]]))
        self.assertEqual(partial['coverage']['stop'],'PAGE_CAP')
        self.assertEqual(partial['lines'][0]['reason'],'TX_HASH_ONLY_INCOMPLETE_OPERATION_COVERAGE')
        lower=operation(1);lower['transaction']['operation_count']=2
        complete=a.run(sdpcsv({}),S,3,1,fetcher([[upper],[lower],[]]))
        self.assertEqual(complete['lines'][0]['state'],'AMBIGUOUS')
    def test_failed_only_memo_doesnt_prove_the_plan_failed(self):
        o=operation(transaction_successful=False);o['transaction']['successful']=False
        self.assertEqual(row(cplan(plan(None,'')),[o])['state'],'CANDIDATE')
    def test_unknown_ops_not_a_duplicate_proof(self):
        o=operation();o['transaction']['operation_count']=2
        unsupported=operation(2,type='path_payment_strict_send')
        self.assertEqual(row(sdpcsv({}),[unsupported,o])['state'],'UNVERIFIED')
    def test_real_reference_missing(self):self.assertEqual(row(recs=[])['state'],'UNVERIFIED')
    def test_memo_type(self):
        o=operation();o['transaction'].update(memo_type='id',memo='1')
        self.assertNotEqual(row(cplan(plan(o['id'],kind='text',memo='1')),[o])['state'],'MATCHED')
    def test_memo_candidate(self):self.assertEqual(row(cplan(plan(None,'')))['state'],'CANDIDATE')
    def test_failed(self):
        o=operation(transaction_successful=False);o['transaction'].update(successful=False);r=row(recs=[o]);self.assertEqual(r['state'],'FAILED_TX');self.assertNotIn('observed_parent_result',r)
    def test_recorded_parent_code(self):
        o=operation(transaction_successful=False);o['transaction'].update(successful=False,result_xdr=base64.b64encode(bytes(8)+(-5).to_bytes(4,'big',signed=True)+bytes(4)).decode())
        self.assertEqual(row(recs=[o])['observed_parent_result'],'txBAD_SEQ')
    def test_invalid_xdr(self):
        for x in ('!','AA==',None):self.assertIsNone(a.parent_reason({'result_xdr':x}))
    def test_failed_flag_disagrees(self):
        r=audit(recs=[operation(transaction_successful=False)]);self.assertEqual(r['coverage']['unreadable_payments'],1);self.assertEqual(r['summary'],{'UNVERIFIED':1})
    def test_ledger_disagrees(self):
        o=operation();o['transaction']['ledger']=32;self.assertEqual(row(recs=[o])['state'],'UNVERIFIED')
    def test_usdc(self):
        o=operation(asset_type='credit_alphanum4',asset_code='USDC',asset_issuer=a.ISSUER)
        self.assertEqual(row(cplan(plan(o['id'],code='USDC',issuer=a.ISSUER)),[o])['state'],'MATCHED')
    def test_wrong_usdc_observed(self):
        o=operation(asset_type='credit_alphanum4',asset_code='USDC',asset_issuer=key(9))
        self.assertEqual(row(cplan(plan(o['id'],code='USDC',issuer=a.ISSUER)),[o])['state'],'MISMATCH')
    def test_wrong_usdc_csv(self):self.assertEqual(row(cplan(plan(code='USDC',issuer=key(9))))['reason'],'UNSUPPORTED_ASSET_OR_ISSUER')
    def test_stroop(self):self.assertEqual(row(recs=[operation(amount='0.9999999')])['differing_fields'],['units'])
    def test_incoming(self):self.assertEqual(row(recs=[operation(**{'from':D,'to':S})])['state'],'MISMATCH')
    def test_muxed_destination(self):
        o=operation(to_muxed=key(2,17),to_muxed_id='17');self.assertEqual(row(cplan(plan(o['id'],dest=key(2,17))),[o])['state'],'MATCHED')
        self.assertEqual(row(cplan(plan(o['id'],dest=key(2,18))),[o])['state'],'MISMATCH')
        self.assertEqual(row(cplan(plan(o['id'])),[o])['state'],'MISMATCH')
    def test_muxed_source(self):
        o=operation(from_muxed=key(1,99),from_muxed_id='99')
        self.assertEqual(row(recs=[o],source=key(1,99))['state'],'MATCHED')
        self.assertEqual(row(recs=[o],source=S)['state'],'MISMATCH')
    def test_inconsistent_muxed(self):self.assertEqual(row(recs=[operation(to_muxed=key(2,5),to_muxed_id='7')])['state'],'UNVERIFIED')
    def test_sdp_schema(self):
        with self.assertRaises(a.Invalid):a.parse(sdpcsv({}).replace('ReceiverWallet.Address','WalletAddress',1))
    def test_sdp_empty_destination(self):self.assertEqual(row(sdpcsv({'ReceiverWallet.Address':''}))['state'],'UNVERIFIED')
    def test_partial_pagination_and_no_url_follow(self):
        paths=[];r=a.run(cplan(plan(operation()['id'])),S,1,1,fetcher([[operation(2)]],paths));self.assertEqual(r['coverage']['stop'],'PAGE_CAP');self.assertEqual(r['summary'],{'UNVERIFIED':1})
        r=a.run(cplan(plan(operation()['id'])),S,3,1,fetcher([[operation(2)],[operation()],[]],paths));self.assertTrue(r['coverage']['retained_history_end']);self.assertIn('cursor=',paths[-1]);self.assertIn('join=transactions',paths[0])
    def test_doubled_page(self):
        r=a.run(cplan(plan()),S,2,2,fetcher([[operation()],[operation()]]));self.assertEqual(r['coverage']['stop'],'NON_MONOTONIC_PAGE')
    def test_read_fails(self):
        r=a.run(cplan(plan()),S,1,1,fetcher([OSError()]));self.assertEqual(r['summary'],{'UNVERIFIED':1});self.assertEqual(r['coverage']['pages_read'],0)
    def test_invalid_headers(self):
        with self.assertRaises(a.Invalid):a.parse('foo,foo\n1,1')
    def test_no_network_on_bad_csv(self):
        with self.assertRaises(a.Invalid):a.run('bad',S,get=lambda p:self.fail('invalid input triggered HTTP'))
    def test_no_network_on_bad_account(self):
        with self.assertRaises(a.Invalid):a.run(cplan(plan()),'not-a-public-account',get=lambda p:self.fail('invalid account triggered HTTP'))
    def test_one_reference_does_not_satisfy_two(self):
        r=audit(cplan(plan(operation()['id']),plan(None,'',label='B')));self.assertEqual(r['summary'],{'AMBIGUOUS':2})
    def test_amount_overprecision(self):self.assertEqual(row(cplan(plan()).replace(',1,yes',',1.00000001,yes'))['reason'],'AMOUNT_FORMAT')
    def test_ui_rejects_untrusted_post_and_host(self):
        with web.make_server(0) as s:
            t=threading.Thread(target=s.serve_forever,daemon=True);t.start()
            try:
                base=f'http://127.0.0.1:{s.server_port}'
                self.assertIn('Witness desk',urllib.request.urlopen(base).read().decode())
                with self.assertRaises(urllib.error.HTTPError) as e:urllib.request.urlopen(urllib.request.Request(base+'/audit',data=b'{}'))
                self.assertEqual(e.exception.code,403)
                with self.assertRaises(urllib.error.HTTPError) as e:urllib.request.urlopen(urllib.request.Request(base,headers={'Host':'elsewhere.invalid'}))
                self.assertEqual(e.exception.code,403)
            finally:s.shutdown();t.join()
if __name__=='__main__':unittest.main()
