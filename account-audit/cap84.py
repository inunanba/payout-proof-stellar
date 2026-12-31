"""Strict recipient identity preflight for Protocol 30 Bell (CAP-84). No payout verdict.
Classic G/M receipts are not contract events. A base C alone cannot identify a W recipient.
"""
import base64,binascii,re

def decode_w(s):
    from account_audit import need,Invalid
    need(type(s) is str and re.fullmatch(r"W[A-Z2-7]{68}",s),"CAP84_W_FORMAT")
    try:raw=base64.b32decode(s+"===")
    except (ValueError,binascii.Error):raise Invalid("CAP84_W_FORMAT")
    need(raw[0]==176 and len(raw)==43 and base64.b32encode(raw).decode().rstrip("=")==s
         and binascii.crc_hqx(raw[:-2],0)==int.from_bytes(raw[-2:],"little"),"CAP84_W_CHECKSUM")
    c=bytes([16])+raw[1:33];c+=binascii.crc_hqx(c,0).to_bytes(2,"little")
    return base64.b32encode(c).decode(),str(int.from_bytes(raw[33:41],"big"))

def decode_c(s):
    from account_audit import need,Invalid
    need(type(s) is str and re.fullmatch(r"C[A-Z2-7]{55}",s),"CAP84_C_FORMAT")
    try:raw=base64.b32decode(s)
    except (ValueError,binascii.Error):raise Invalid("CAP84_C_FORMAT")
    need(len(raw)==35 and raw[0]==16 and binascii.crc_hqx(raw[:-2],0)==int.from_bytes(raw[-2:],"little"),"CAP84_C_CHECKSUM")
    return s

def route_identity(expected,effect):
    """Checks a recorded effect's explicit W, contract and u64 jointly. Not proof of settlement."""
    from account_audit import need,Invalid
    c,i=decode_w(expected)
    if not isinstance(effect,dict) or effect.get("type")!="contract_credited":
        return {"state":"UNVERIFIED","why":"NO_CONTRACT_CREDIT_EFFECT"}
    try:
        w=effect["contract_muxed"];o,j=decode_w(w)
        need(decode_c(effect["contract"])==o and type(effect["contract_muxed_id"]) is str and effect["contract_muxed_id"]==j,"INCONSISTENT_CONTRACT_ROUTE")
    except (Invalid,KeyError,TypeError,ValueError):
        return {"state":"UNVERIFIED","why":"MISSING_OR_INCONSISTENT_W_EVIDENCE"}
    return {"state":"ROUTE_MATCH" if (c,i)==(o,j) else "ROUTE_MISMATCH","contract":o,"muxed_id":j,
            "why":"ADDRESS_AND_MUXED_ID_ONLY; NOT PAYMENT_SETTLEMENT"}

def check_credit(op,tx,effects,complete,expect):
    """Exact single contract debit/credit credit witness only, conservative on any ambiguity.
    Checks Horizon effects (not arbitrary contract logs). This does not attest a virtual balance.
    """
    from account_audit import need,Invalid,old,ISSUER
    import re
    try:
        need(complete and type(effects) is list and len(effects)==2,"INCOMPLETE_OR_MULTIPLE_EFFECTS")
        k=expect["operation_id"];h=expect["transaction_hash"]
        need(old.matches(k,r"[1-9][0-9]{0,18}") and old.matches(h,old.HASH)
             and op["id"]==k and op["transaction_hash"]==h and op["transaction_successful"] is True
             and op["type"]=="invoke_host_function" and tx["hash"]==h and tx["successful"] is True
             and type(tx["ledger"]) is int and tx["ledger"]==int(k)>>32,"PARENT_OR_OPERATION_UNVERIFIED")
        need(len({x["id"] for x in effects})==2,"DUPLICATE_EFFECT")
        debit,credit=effects
        need(debit["type"]=="contract_debited" and credit["type"]=="contract_credited" and credit["id"]==expect["effect_id"],"CREDIT_LOCATOR_UNVERIFIED")
        for x in effects:
            m=re.fullmatch(r"([0-9]{19})-([0-9]{10})",x["id"])
            need(m is not None and str(int(m.group(1)))==k and x["paging_token"]==k+"-"+str(int(m.group(2))),"EFFECT_OPERATION_UNVERIFIED")
            need(x["asset_type"] in ("native","credit_alphanum4") and old.amount_units(x["amount"]),"UNSUPPORTED_EFFECT_ASSET")
            decode_c(x["contract"])
            if x["asset_type"]=="native":
                need(not x.get("asset_code") and not x.get("asset_issuer"),"NATIVE_EFFECT_ASSET_CONFLICT")
            else:
                need(old.asset_kind(x["asset_code"],x["asset_issuer"])=="credit_alphanum4","INVALID_EFFECT_ASSET")
        need(debit["asset_type"]==credit["asset_type"] and debit.get("asset_code")==credit.get("asset_code")
             and debit.get("asset_issuer")==credit.get("asset_issuer") and old.amount_units(debit["amount"])==old.amount_units(credit["amount"]),"DEBIT_CREDIT_DIVERGE")
        result=route_identity(expect["recipient_w"],credit)
        if result["state"]=="UNVERIFIED":return result
        expected_code,expected_issuer=expect["asset"],expect["issuer"]
        need((expected_code,expected_issuer) in (("XLM",""),("USDC",ISSUER)),"UNSUPPORTED_EXPECTED_ASSET")
        observed_code,observed_issuer=("XLM","") if credit["asset_type"]=="native" else (credit["asset_code"],credit["asset_issuer"])
        differences=[]
        if result["state"]!="ROUTE_MATCH":differences.append("recipient_w")
        if debit["contract"]!=decode_c(expect["debit_contract"]):differences.append("debit_contract")
        if (observed_code,observed_issuer)!=(expected_code,expected_issuer):differences.append("asset_or_issuer")
        if old.amount_units(credit["amount"])!=old.amount_units(expect["amount"]):differences.append("amount")
        return {"state":"CONTRACT_CREDIT_MISMATCH" if differences else "CONTRACT_CREDIT_MATCH",
                "differences":differences,"recipient_w":credit["contract_muxed"],
                "muxed_id":credit["contract_muxed_id"],"recipient_contract":credit["contract"],"debit_contract":debit["contract"],
                "asset":observed_code,"issuer":observed_issuer,"amount":credit["amount"],"ledger":tx["ledger"],
                "operation_id":k,"transaction_hash":h,"effect_id":credit["id"],"debit_effect_id":debit["id"],
                "meaning":"Scope: observed contract debit and W-address credit effects. Does not establish a virtual account balance or application-level settlement."}
    except (Invalid,KeyError,TypeError,ValueError,AttributeError) as exc:
        return {"state":"UNVERIFIED","why":str(exc) if isinstance(exc,Invalid) else "MALFORMED_CONTRACT_EVIDENCE"}
