"""Replay public Testnet operation evidence using the existing exact CSV reconciliation engine.
Every operation and parent are read directly by a pinned locator, not by searching amounts.
The fixture is as observed, not an original plan; it is third-party and carries no monetary value.
"""
import argparse,datetime,hashlib,json,sys,urllib.error
from pathlib import Path
import account_audit as a
import cap84
import urllib.parse

F=Path(__file__).with_name("public-testnet-witnesses.json")
def contract_effects(d,get=a.get_json):
    k,h=d["operation_id"],d["transaction_hash"]
    a.need(a.old.matches(k,r"[1-9][0-9]{0,18}") and a.old.matches(h,a.old.HASH),"BAD_CONTRACT_PIN")
    cov={"scope":"Exact operation and parent; up to 3×50 operation effects","pages":0,"complete":False}
    try:
        op=get("/operations/"+k);tx=get("/transactions/"+h)
        effects=[];cursor=None;last=0
        for _ in range(3):
            q={"order":"asc","limit":50}
            if cursor:q["cursor"]=cursor
            recs=get("/operations/"+k+"/effects?"+urllib.parse.urlencode(q))["_embedded"]["records"]
            a.need(type(recs) is list and len(recs)<=50,"BAD_EFFECT_PAGE");cov["pages"]+=1
            if not recs:cov["complete"]=True;break
            for rec in recs:
                s=rec["paging_token"];n=s.removeprefix(k+"-")
                a.need(s.startswith(k+"-") and a.old.matches(n,r"[1-9][0-9]{0,9}") and int(n)>last,"INVALID_EFFECT_CURSOR")
                last=int(n);effects.append(rec);cursor=s
        r=cap84.check_credit(op,tx,effects,cov["complete"],d)
        # Alter the requested route by one u64 bit without changing its base contract.
        fail=dict(d);fail["recipient_w"]=d["wrong_w"]
        wrong=cap84.check_credit(op,tx,effects,cov["complete"],fail)
        wrong_asset=dict(d);wrong_asset.update(asset="XLM",issuer="")
        wrong_issuer=cap84.check_credit(op,tx,effects,cov["complete"],wrong_asset)
        return {"title":"Protocol 30 Bell · contract credit","provenance":"EXISTING_PUBLIC_TESTNET_NOT_TEAM_ISSUED",
                "coverage":cov,"exact":r,"different_route":wrong,"different_asset":wrong_issuer}
    except (ValueError,KeyError,TypeError,OSError) as exc:
        return {"title":"Protocol 30 Bell · contract credit","coverage":cov,"exact":{"state":"UNVERIFIED"},"different_route":{"state":"UNVERIFIED"},"different_asset":{"state":"UNVERIFIED"}}

def replay(group,get=a.get_json):
    from functools import lru_cache
    get=lru_cache(maxsize=48)(get)
    cases=[]
    for d in group["cases"]:
        cov=dict(pages_read=0,records_scanned=0,unreadable_payments=0,head=None,tail=None,retained_history_end=False,stop="PINNED_LOCATOR_READ",scope="Exact operation and parent only; no history census.")
        observed=[]; detail={}
        try:
            k,h=d["operation_id"],d["transaction_hash"]
            a.need(a.old.matches(k,r"[1-9][0-9]{0,18}") and a.old.matches(h,a.old.HASH),"INVALID_PIN")
            op=get("/operations/"+k); cov["pages_read"]+=1
            tx=get("/transactions/"+h);cov["pages_read"]+=1
            a.need(op["id"]==k and op["transaction_hash"]==h and tx["hash"]==h,"PIN_ID_MISMATCH")
            op["transaction"]=tx
            record=a.normalize(op);a.need(record is not None,"NOT_DIRECT_PAYMENT")
            observed=[record];cov["records_scanned"]=1;cov["head"]=k;cov["tail"]=k
            detail={v:record[v] for v in ("code","issuer","units","dest","ledger","ok","src","op","tx","tx_result")}
        except (ValueError,KeyError,TypeError,OSError) as e:
            cov["stop"]=str(e) if isinstance(e,a.Invalid) else "UNVERIFIED_READ";cov["unreadable_payments"]=1
        # Do not copy the public transaction memo into presentation or report.
        parsed=a.parse(d["csv"],[v["code"]+":"+v["issuer"] for v in d.get("test_assets",[])])
        # Fixture uses canonical CSV with a known typed memo. All proofs here bind operation IDs.
        r=a.audit(parsed,d["source"],observed,cov)
        cases.append({"id":d["id"],"title":d["title"],"intended":d["intended"],"provenance":"EXISTING_PUBLIC_TESTNET_NOT_TEAM_ISSUED",
                      "declared":d["declared"],"coverage":cov,"results":r["lines"],"observed":detail})
    return {"network":"STELLAR_TESTNET","mode":"LIVE_PINNED_READ_ONLY_PUBLIC_WITNESSES",
            "checked_at":datetime.datetime.now(datetime.timezone.utc).isoformat(),"cases":cases,
            "cap84":contract_effects(group["cap84"],get),
            "limits":"As-observed evidence; not a prior-approved plan or a record of team cash. No issuance, send, signing or resend. Missing evidence never means unpaid."}
def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--recorded",action="store_true",help="Replay a minimal recorded public Testnet projection with no network.")
    arg=ap.parse_args()
    if arg.recorded:
        archived=a.old.read_json(F.with_name("public-testnet-projection.json"))
        def get(path):
            return archived["responses"][path]
        result=replay(a.old.read_json(F),get)
        result["mode"]="OFFLINE_ARCHIVED_PUBLIC_TESTNET_PROJECTION"
        result["replayed_at"]=result.pop("checked_at")
    else:
        result=replay(a.old.read_json(F))
    print(json.dumps(result,indent=2))
    return int(any([x.get("state") for x in group["results"]]!=group["declared"] for group in result["cases"]) or [result["cap84"][k]["state"] for k in ("exact","different_route","different_asset")] != ["CONTRACT_CREDIT_MATCH","CONTRACT_CREDIT_MISMATCH","CONTRACT_CREDIT_MISMATCH"])
if __name__=="__main__":sys.exit(main())
