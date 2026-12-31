#!/usr/bin/env python3
"""Read-only Stellar Testnet payment audit. No signing, accounts or payments created."""
import argparse
import base64
import binascii
import csv
import hashlib
import io
import json
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "payout-proof-offline-v1"))
import payout_proof as old  # Canonical amount, address, asset, typed memo and locator validators.

ISSUER = "GBBD47IF6LWK7P7MDEVSCWR7DPUWV3NY3DTQEVFL4NAT4AQH3ZLLFLA5"
HOST = "https://horizon-testnet.stellar.org"
MAX_BYTES = 8_000_000
SDP = ("ID Amount StellarTransactionID Status Type Disbursement.ID Asset.Code Asset.Issuer Wallet.Name "
       "Receiver.ID Receiver.PhoneNumber Receiver.Email Receiver.ExternalID ReceiverWallet.Address "
       "ReceiverWallet.Status CreatedAt UpdatedAt ExternalPaymentID CircleTransactionID CircleTransactionType").split()
EXT = ["transaction_hash", "operation_id"]
need = old.require
Invalid = old.Invalid

def account(s):
    """Public G or M: return underlying G and optional unsigned mux ID, never a secret."""
    old.address(s)
    if s.startswith("G"):
        return s, None
    raw = base64.b32decode(s + "===")[1:-2]
    g = bytes([48]) + raw[:32]
    g += binascii.crc_hqx(g, 0).to_bytes(2, "little")
    return base64.b32encode(g).decode(), str(int.from_bytes(raw[32:], "big"))

def identity(r, key):
    a = old.address(r[key], muxed=False)
    m, i = r.get(key + "_muxed"), r.get(key + "_muxed_id")
    if m is None and i is None:
        return a
    need(type(m) is str and type(i) is str and account(m) == (a, i), "INCONSISTENT_MUX_ID")
    return m

def test_asset_pairs(specs=()):
    """Explicit test-only opt-in; a second issuer can never override USDC or native XLM."""
    need(isinstance(specs,(tuple,list)) and len(specs)<=20, "TEST_ASSET_LIST")
    assets=set()
    for spec in specs:
        need(type(spec) is str and spec.count(":")==1, "TEST_ASSET_FORMAT")
        code,issuer=spec.split(":")
        need(code.upper() not in ("USDC","XLM"), "RESERVED_ASSET_CODE")
        old.asset_kind(code,issuer);need((code,issuer) not in assets,"DUPLICATE_TEST_ASSET")
        assets.add((code,issuer))
    return frozenset(assets)

def parse(text,test_assets=()):
    allowlist=frozenset({("XLM",""),("USDC",ISSUER)}) | test_asset_pairs(test_assets)
    need(isinstance(text, str) and len(text.encode()) <= MAX_BYTES, "CSV_SIZE")
    reader = csv.reader(io.StringIO(text.removeprefix("\ufeff"), newline=""), strict=True)
    headers = next(reader, [])
    need(len(headers)==len(set(headers)), "DUPLICATE_HEADERS")
    is_sdp = set(headers)==set(SDP)
    need(is_sdp or (set(old.HEADER)<=set(headers)<=set(old.HEADER+EXT)), "UNSUPPORTED_COLUMNS")
    out, seen = [], set()
    for idx, vals in enumerate(reader, 1):
        need(idx <= 5000 and len(vals)==len(headers), "ROW_COUNT_OR_COLUMNS")
        d = dict(zip(headers, vals))
        if is_sdp:
            # Discard contacts, disbursement labels and all other non-audit data immediately.
            lid, dest, code, issuer = d["ID"], d["ReceiverWallet.Address"], d["Asset.Code"], d["Asset.Issuer"]
            amount, tx, op, kind, val, needed = d["Amount"], d["StellarTransactionID"], "", "", "", None
        else:
            lid, dest, code, issuer, amount, needed, kind, val = [d[k] for k in old.HEADER]
            tx, op = [d.get(k, "") for k in EXT]
        need(old.matches(lid, old.TOKEN) and lid not in seen, f"ROW_{idx}_INVALID_OR_DUPLICATE_ID")
        seen.add(lid)
        row = dict(line=lid, n=idx, dest=dest, tx=tx, op=op, kind=kind, memo=val, problem="")
        try:
            if type(dest) is str and dest.startswith("W"):
                import cap84
                cap84.decode_w(dest)
                raise Invalid("CAP84_REQUIRES_CONTRACT_EFFECT_PROOF_NOT_CLASSIC_PAYMENT")
            old.address(dest)
            old.asset_kind(code, issuer)
            need((code,issuer) in allowlist, "UNSUPPORTED_ASSET_OR_ISSUER")
            row.update(code=code,issuer=issuer,units=old.amount_units(amount))
            need(not tx or old.matches(tx, old.HASH), "INVALID_TX_HASH")
            need(not op or (old.matches(op, r"[1-9][0-9]{0,18}") and int(op)<2**63), "INVALID_OP_ID")
            if not is_sdp:
                need(needed in ("yes","no") and (needed!="yes" or kind!="none"), "INVALID_MEMO_POLICY")
                old.memo(kind,val)
            need(tx or op or kind in ("text","id"), "NO_PAYMENT_REFERENCE")
        except (ValueError,TypeError,KeyError) as e:
            row["problem"]=str(e) if isinstance(e, Invalid) else "INVALID_ROW"
        out.append(row)
    need(out, "EMPTY_CSV")
    return ("SDP_PAYMENT_EXPORT" if is_sdp else "PAYOUT_PROOF"),out

def parent_reason(tx):
    # Read only the public top-level result union discriminant. Never infer an op failure.
    labels={-1:"txFAILED", -2:"txTOO_EARLY", -3:"txTOO_LATE", -5:"txBAD_SEQ", -7:"txINSUFFICIENT_BALANCE", -13:"txFEE_BUMP_INNER_FAILED"}
    try:
        x=tx.get("result_xdr")
        if not isinstance(x,str) or len(x)>262144:return None
        raw=base64.b64decode(x,validate=True)
        if len(raw)<16 or len(raw)%4:return None
        return labels.get(int.from_bytes(raw[8:12],"big",signed=True))
    except ValueError:return None

def normalize(r):
    if r.get("type")!="payment": return None
    o, h, tx = r["id"], r["transaction_hash"], r["transaction"]
    need(old.matches(o,r"[1-9][0-9]{0,18}") and old.matches(h,old.HASH), "BAD_LOCATOR")
    need(tx["hash"]==h and isinstance(r["transaction_successful"],bool)
         and tx["successful"] is r["transaction_successful"], "PARENT_CONFLICT")
    l=tx["ledger"]
    need(type(l) is int and l>0 and int(o)>>32==l, "LEDGER_CONFLICT")
    typ=r["asset_type"]
    if typ=="native":
        need(not r.get("asset_code") and not r.get("asset_issuer"), "INCONSISTENT_NATIVE")
        code,issuer="XLM",""
    else:
        code,issuer=r["asset_code"],r["asset_issuer"]
        need(typ in ("credit_alphanum4","credit_alphanum12") and old.asset_kind(code,issuer)==typ, "ASSET_TYPE")
    m=tx["memo_type"]
    need(type(m) is str, "BAD_MEMO")
    memo = tx.get("memo","") if m=="none" else tx["memo"]
    need(isinstance(memo,str) and (m!="none" or not memo), "BAD_MEMO")
    dest,src=identity(r,"to"),identity(r,"from")
    return dict(op=o,tx=h,ledger=l,ok=tx["successful"],src=src,dest=dest,code=code,issuer=issuer,
                units=old.amount_units(r["amount"]),kind=m,memo=memo,
                tx_ops=tx.get("operation_count"),tx_result=None if tx["successful"] else parent_reason(tx))

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise Invalid("UNEXPECTED_REDIRECT")

def get_json(path):
    # Path assembled internally from checked G-address and decimal token. Never follow supplied links.
    opener=urllib.request.build_opener(NoRedirect())
    req=urllib.request.Request(HOST+path,headers={"Accept":"application/json","User-Agent":"PayoutProof-AccountAudit/1"})
    with opener.open(req,timeout=9) as resp:
        need(resp.status==200 and resp.geturl()==HOST+path,"HTTP_RESPONSE")
        body=resp.read(MAX_BYTES+1)
        need(len(body)<=MAX_BYTES,"PAGE_SIZE")
        return json.loads(body,object_pairs_hook=old.unique_object)

def observe(source,get=get_json,pages=3,size=50):
    g,_=account(source)
    need(type(pages) is int and 1<=pages<=20 and type(size) is int and 1<=size<=100, "PAGE_BOUNDS")
    cov=dict(pages_read=0,records_scanned=0,unreadable_payments=0,head=None,tail=None,
             retained_history_end=False,stop="PAGE_CAP",scope="Retained account operations only; direct payments only.")
    rows, seen, cursor = [],set(),None
    for _ in range(pages):
        q={"order":"desc","limit":size,"include_failed":"true","join":"transactions"}
        if cursor: q["cursor"]=cursor
        try:
            recs=get("/accounts/"+g+"/operations?"+urllib.parse.urlencode(q))["_embedded"]["records"]
            need(isinstance(recs,list) and len(recs)<=size,"BAD_PAGE")
            temp=[]; ids=[]; last=cursor; bad=0
            for r in recs:
                k=r["paging_token"]
                need(old.matches(k,r"[1-9][0-9]{0,18}") and r["id"]==k and (not last or int(k)<int(last))
                     and k not in seen,"NON_MONOTONIC_PAGE")
                last=k;ids.append(k)
                try:
                    item=normalize(r)
                    if item: temp.append(item)
                except (KeyError,TypeError,Invalid,ValueError):
                    bad+=1
            rows.extend(temp);seen.update(ids);cov["unreadable_payments"]+=bad
            cov["pages_read"]+=1;cov["records_scanned"]+=len(recs)
            if not recs:
                cov.update(retained_history_end=True,stop="EMPTY_PAGE");break
            if cov["head"] is None:cov["head"]=ids[0]
            cursor=ids[-1];cov["tail"]=cursor
        except urllib.error.HTTPError as e:
            cov["stop"]="HTTP_"+str(e.code);break
        except (OSError,ValueError,TypeError,KeyError) as e:
            cov["stop"]=str(e) if isinstance(e,Invalid) else "UNVERIFIED_READ";break
    return rows,cov

def audit(parsed,source,rows,cov):
    fmt,plans=parsed
    account(source)
    oi,ti,mi,si={ },defaultdict(list),defaultdict(list),defaultdict(list)
    for r in rows:
        need(r["op"] not in oi,"CONFLICTING_OP_ID");oi[r["op"]]=r
        # Explicit op IDs and tx hashes may reveal wrong sources or substituted destinations.
        ti[r["tx"]].append(r)
        if r["src"]==source and r["kind"] in ("id","text"):
            mi[r["kind"],r["memo"]].append(r)
        if r["ok"]:
            si[r["src"],r["dest"],r["code"],r["issuer"],r["units"]].append(r)
    out=[];used=defaultdict(list)
    for p in plans:
        e={"line":p["line"],"csv_row":p["n"],"state":"UNVERIFIED","reason":""};out.append(e)
        if p["problem"]:
            e["reason"]=p["problem"];continue
        if p["op"]: vv=[oi[p["op"]]] if p["op"] in oi else []
        elif p["tx"]: vv=ti.get(p["tx"],[])
        else: vv=mi.get((p["kind"],p["memo"]),[])
        if not vv:
            e["reason"]="REFERENCE_NOT_OBSERVED_IN_THIS_WINDOW";continue
        expected={"src":source,**{k:p[k] for k in ("dest","code","issuer","units")}}
        if p["kind"]: expected.update(kind=p["kind"],memo=p["memo"])
        if p["tx"]: expected["tx"]=p["tx"]
        matched=[v for v in vv if all(v[k]==x for k,x in expected.items())]
        if not matched:
            e["state"]="MISMATCH" if p["op"] else "UNVERIFIED"
            e["reason"]="REFERENCE_FOUND_BUT_TERMS_DIVERGE"
            if len(vv)==1:
                e["differing_fields"]=[k for k,x in expected.items() if vv[0][k]!=x]
                e.update(operation_id=vv[0]["op"],transaction_hash=vv[0]["tx"])
            continue
        if len(matched)!=1:
            e.update(state="AMBIGUOUS",reason="MULTIPLE_MATCHING_OPERATIONS",candidate_count=len(matched));continue
        v=matched[0]
        if p["tx"] and not p["op"]:
            # A transaction hash is not an operation ID. A cutoff mid-transaction
            # could hide a second identical payment. Require proof of full direct-op coverage.
            count=v.get("tx_ops")
            if type(count) is not int or count<1 or len(vv)!=count or any(x.get("tx_ops")!=count for x in vv):
                e.update(reason="TX_HASH_ONLY_INCOMPLETE_OPERATION_COVERAGE",transaction_hash=p["tx"])
                continue
        used[v["op"]].append(e)
        e.update(operation_id=v["op"],transaction_hash=v["tx"],ledger=v["ledger"])
        if not v["ok"] and not (p["op"] or p["tx"]):
            e.update(state="CANDIDATE",reason="FAILED_TRANSACTION_AT_TYPED_MEMO_NOT_AN_IMMUTABLE_LOCATOR",
                     next_check="Look up an independent operation ID before attributing this failed attempt to this line.")
        elif not v["ok"]:
            e.update(state="FAILED_TX",reason="FAILED_PARENT_NO_OPERATIONS_APPLIED",
                     next_check="Read the failed transaction result; no operation-level cause was proven. Check corrected intent; do not automatically resend.")
            if v.get("tx_result"):
                e["observed_parent_result"]=v["tx_result"]
                explanations={"txFAILED":"One or more operations failed atomically; the failing operation is not identified here.",
                    "txTOO_EARLY":"The ledger close time was before the transaction’s allowed time window.",
                    "txTOO_LATE":"The ledger close time was after the transaction’s allowed time window.",
                    "txBAD_SEQ":"The transaction sequence did not fit this source account.",
                    "txINSUFFICIENT_BALANCE":"The transaction fee would have put the source below its reserve.",
                    "txFEE_BUMP_INNER_FAILED":"The inner transaction failed; do not infer an individual payment error."}
                e["parent_explanation"]=explanations.get(v["tx_result"],"Read the recorded transaction result.")
        elif not (p["op"] or p["tx"]):
            e.update(state="CANDIDATE",reason="TYPED_MEMO_MATCH_IN_READ_WINDOW_NOT_AN_IMMUTABLE_LOCATOR",
                     next_check="Confirm the transaction hash or operation ID in your independent payment record.")
        else:
            e.update(state="MATCHED",reason="EXACT_LOCATOR_AND_TERMS")
        if v["ok"]:
            siblings=si[source,p["dest"],p["code"],p["issuer"],p["units"]]
            if len(siblings)>1: e["same_terms_observed_count"]=len(siblings) # attention, NOT an assertion of duplicate payment
    for shared in used.values():
        if len(shared)>1:
            for e in shared:e.update(state="AMBIGUOUS",reason="MULTIPLE_CSV_LINES_CLAIM_ONE_OPERATION")
    return dict(network="STELLAR_TESTNET",source=source,format=fmt,mode="READ_ONLY_POST_PAYMENT",
                coverage=cov,summary=dict(Counter(e["state"] for e in out)),lines=out,
                limitations="An observed locator is positive evidence only. Missing is never unpaid. Not an approval receipt or guarantee against duplicates. No send or resend.")

def run(text,source,pages=3,size=50,get=get_json,test_assets=()):
    parsed=parse(text,test_assets); rows,cov=observe(source,get,pages,size)
    result=audit(parsed,source,rows,cov)
    result["csv_sha256"]=hashlib.sha256(text.encode()).hexdigest()
    result["explicit_test_assets"]=[{"asset_code":c,"issuer":i,"label":"TESTNET_ONLY; NO VALUE OR PEG CLAIM"} for c,i in sorted(test_asset_pairs(test_assets))]
    return result

def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument("csv");ap.add_argument("public_distributor")
    ap.add_argument("--pages",type=int,default=3);ap.add_argument("--page-size",type=int,default=50)
    ap.add_argument("--test-asset",action="append",default=[],metavar="CODE:G_ISSUER",help="Allow this test-only non-USDC/XLM code + issuer. Repeat up to 20 times.")
    a=ap.parse_args()
    try:
        with open(a.csv,"rb") as f: raw=f.read(MAX_BYTES+1)
        need(len(raw)<=MAX_BYTES,"CSV_SIZE");r=run(raw.decode("utf8"),a.public_distributor,a.pages,a.page_size,test_assets=a.test_asset)
    except (ValueError,OSError,csv.Error) as e:
        print(str(e) if isinstance(e,Invalid) else "INVALID_INPUT",file=sys.stderr);return 2
    print(json.dumps(r,indent=2));return int(any(k!="MATCHED" for k in r["summary"])) if r["coverage"]["pages_read"] else 2

if __name__=="__main__":sys.exit(main())
