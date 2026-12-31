"""All fixtures are synthetic except a static recorded public Testnet projection, never financial data."""
import unittest,base64,binascii,copy,csv,json
from pathlib import Path
import account_audit as a
import cap84
import live_witnesses as w
from test_account_audit import S,D,key,operation,plan,cplan,audit,fetcher

ROOT=Path(__file__).resolve().parent
F=json.loads((ROOT/"public-testnet-witnesses.json").read_text())
def make_w(tag,i):
    r=bytes([176])+bytes([tag])*32+i.to_bytes(8,"big")
    return base64.b32encode(r+binascii.crc_hqx(r,0).to_bytes(2,"little")).decode().rstrip("=")
def synthetic():
    x=F["cap84"];k=x["operation_id"];h=x["transaction_hash"]
    op=dict(id=k,transaction_hash=h,transaction_successful=True,type="invoke_host_function")
    t=dict(hash=h,successful=True,ledger=int(k)>>32)
    c,i=cap84.decode_w(x["recipient_w"])
    ds=[] 
    for j,ty in enumerate(["contract_debited","contract_credited"],1):
        e=dict(id=f"{int(k):019d}-{j:010d}",paging_token=k+"-"+str(j),type=ty,asset_type="credit_alphanum4",
               asset_code="USDC",asset_issuer=a.ISSUER,amount=x["amount"],
               contract=x["debit_contract"] if j==1 else c)
        if j==2:e.update(contract_muxed=x["recipient_w"],contract_muxed_id=i)
        ds.append(e)
    return op,t,ds,copy.deepcopy(x)
def check(ops=None,co=True,delta=None):
    o,t,ef,e=ops or synthetic()
    if delta:e.update(delta)
    return cap84.check_credit(o,t,ef,co,e)
class Upgrade(unittest.TestCase):
    def test_code_allowlist_default(self):
        p=cplan(plan(operation()['id'],code="TEST",issuer=key(7)))
        self.assertEqual(a.parse(p)[1][0]["problem"],"UNSUPPORTED_ASSET_OR_ISSUER")
        self.assertEqual(a.parse(p,["TEST:"+key(7)])[1][0]["problem"],"")
    def test_not_usdc_override(self):
        for name in ("USDC","usdc","XLM","xlm"):
            with self.assertRaises(a.Invalid):a.test_asset_pairs([name+":"+S])
    def test_bad_issuer(self):
        for v in ("TEST:notaddress","TEST:"+key(1,2),"TEST:","TEST"):
            with self.assertRaises(a.Invalid):a.test_asset_pairs([v])
    def test_allowlist_other_issuer_is_not_same_asset(self):
        o=operation(asset_type="credit_alphanum4",asset_code="TEST",asset_issuer=key(7))
        p=cplan(plan(o["id"],code="TEST",issuer=key(8)))
        r=a.run(p,S,get=fetcher([[o],[]]),test_assets=["TEST:"+key(8)])
        self.assertEqual(r["summary"],{"MISMATCH":1})
        self.assertEqual(r["lines"][0]["differing_fields"],["issuer"])
    def test_w_roundtrip_and_boundary(self):
        for i in (0,1,2**53+3,2**64-1):
            self.assertEqual(cap84.decode_w(make_w(5,i))[1],str(i))
    def test_w_rejected_as_classic(self):
        p=cplan(plan(operation()['id'],dest=make_w(1,2)))
        self.assertIn("CAP84_REQUIRES",a.parse(p)[1][0]["problem"])
    def test_w_corrupt_and_family(self):
        w0=make_w(4,3)
        for bad in (w0.lower(),w0[:-1]+"A" if w0[-1]!="A" else w0[:-1]+"B",key(4,3)):
            with self.assertRaises(a.Invalid):cap84.decode_w(bad)
    def test_exact_proof(self):self.assertEqual(check()["state"],"CONTRACT_CREDIT_MATCH")
    def test_different_w(self):
        self.assertEqual(check(delta={"recipient_w":F["cap84"]["wrong_w"]})["differences"],["recipient_w"])
    def test_wrong_amount(self):self.assertEqual(check(delta={"amount":"240.0000001"})["differences"],["amount"])
    def test_failed_parent(self):
        o,t,ef,e=synthetic();t["successful"]=False
        self.assertEqual(check((o,t,ef,e))["state"],"UNVERIFIED")
    def test_wrong_issuer_not_silent_relabel(self):
        o,t,ef,e=synthetic()
        for z in ef:z["asset_issuer"]=key(4)
        self.assertEqual(check((o,t,ef,e))["state"],"CONTRACT_CREDIT_MISMATCH")
    def test_shared_source_not_tx_source(self):
        o,t,ef,e=synthetic();o["source_account"]=S
        self.assertEqual(check((o,t,ef,e),delta={"debit_contract":ef[1]["contract"]})["differences"],["debit_contract"])
    def test_missing_partial_duplicate_effect(self):
        self.assertEqual(check(co=False)["state"],"UNVERIFIED")
        for fn in (lambda x:x[:1],lambda x:[x[0],x[0]],lambda x:x+[x[0]]):
            o,t,ef,e=synthetic()
            self.assertEqual(check((o,t,fn(ef),e))["state"],"UNVERIFIED")
    def test_bad_contract_route_evidence(self):
        for k,v in (("contract_muxed_id","00069622"),("contract_muxed_id",69622),("contract_muxed_id","69623"),("contract","C"+"A"*55)):
            o,t,ef,e=synthetic();ef[1][k]=v
            self.assertEqual(check((o,t,ef,e))["state"],"UNVERIFIED")
    def test_debit_address_checksum(self):
        o,t,ef,e=synthetic();ef[0]["contract"]="C"+"A"*55
        self.assertEqual(check((o,t,ef,e))["state"],"UNVERIFIED")
    def test_native_asset_cannot_carry_usdc_fields(self):
        o,t,ef,e=synthetic();ef[0]["asset_type"]="native";ef[1]["asset_type"]="native"
        self.assertEqual(check((o,t,ef,e))["state"],"UNVERIFIED")
    def test_wrong_effect_parent(self):
        o,t,ef,e=synthetic();ef[0]["paging_token"]="999-1"
        self.assertEqual(check((o,t,ef,e))["state"],"UNVERIFIED")
    def test_paginated_effect_read(self):
        o,t,ef,e=synthetic();paths=[]
        def get(p):
            paths.append(p)
            if p.startswith('/operations/') and '/effects?' not in p:return o
            if p.startswith('/transactions/'):return t
            return {'_embedded':{'records':[] if 'cursor=' in p else ef}}
        r=w.contract_effects(e,get)
        self.assertEqual(r['exact']['state'],"CONTRACT_CREDIT_MATCH");self.assertTrue(r["coverage"]["complete"])
        self.assertIn('cursor=',paths[-1])
        self.assertEqual(r["different_route"]["state"],"CONTRACT_CREDIT_MISMATCH")
    def test_partial_paginated_effect_read_does_not_claim(self):
        o,t,ef,e=synthetic()
        def get(p):
            if p.startswith('/operations/') and '/effects?' not in p:return o
            if p.startswith('/transactions/'):return t
            if 'cursor=' in p:raise OSError()
            return {'_embedded':{'records':ef}}
        self.assertEqual(w.contract_effects(e,get)["exact"]["state"],"UNVERIFIED")
    def test_bad_pins_do_not_load_anything(self):
        o,t,ef,e=synthetic();e["operation_id"]="../payments"
        with self.assertRaises(a.Invalid):w.contract_effects(e, lambda p:self.fail("Network attempted"))
if __name__=="__main__":unittest.main()
