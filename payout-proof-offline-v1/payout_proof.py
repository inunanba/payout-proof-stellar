"""Payout Proof / read-only, offline, synthetic Stellar reconciliation. No signing."""
import argparse
import base64
import binascii
import csv
import hashlib
import io
import json
import re
import sys
from collections import Counter
from pathlib import Path

NETWORK = "Test SDF Network ; September 2015"
FORMAT = "payout-proof/v1"
HEADER = "line_id,destination,asset,issuer,amount,memo_required,memo_type,memo".split(",")
HASH = r"[0-9a-f]{64}"
TOKEN = r"[A-Za-z0-9][A-Za-z0-9._-]{0,47}"
ROOT = Path(__file__).resolve().parent / "fixtures"


class Invalid(ValueError):
    """Machine-readable failure; never include raw inputs in diagnostic output."""


def require(ok, reason):
    if not ok:
        raise Invalid(reason)


def fields(obj, names, reason):
    require(type(obj) is dict and obj.keys() == set(names.split()), reason)


def integer(n, maximum=2**32 - 1):
    return type(n) is int and 1 <= n <= maximum


def matches(value, pattern):
    return type(value) is str and re.fullmatch(pattern, value) is not None


def unique_object(items):
    obj = {}
    for k, v in items:
        require(k not in obj, "DUPLICATE_JSON_KEY")
        obj[k] = v
    return obj


def read_text(path):
    with Path(path).open("rb") as inp:
        raw = inp.read(2_000_001)
    require(len(raw) <= 2_000_000, "INPUT_TOO_LARGE")
    return raw.decode("utf-8-sig")


def read_json(path):
    return json.loads(read_text(path), object_pairs_hook=unique_object)


def address(value, *, muxed=True):
    """SEP-23: canonical unpadded Base32, version, size and CRC. No key material."""
    require(matches(value, r"(?:G[A-Z2-7]{55}|M[A-Z2-7]{68})"), "ACCOUNT_FORMAT")
    is_m = value.startswith("M")
    require(muxed or not is_m, "EXPECT_G_ACCOUNT")
    raw = base64.b32decode(value + ("===" if is_m else ""))
    require(raw[0] == (96 if is_m else 48) and
            base64.b32encode(raw).decode().rstrip("=") == value and
            binascii.crc_hqx(raw[:-2], 0) == int.from_bytes(raw[-2:], "little"),
            "ACCOUNT_CHECKSUM")
    return value


def amount_units(value):
    """Positive 7-decimal Stellar amounts in exact int64 units, serialized as strings."""
    require(matches(value, r"(?:0|[1-9][0-9]{0,11})(?:\.[0-9]{1,7})?"), "AMOUNT_FORMAT")
    whole, _, frac = value.partition(".")
    units = int(whole) * 10_000_000 + int(frac.ljust(7, "0"))
    require(integer(units, 2**63 - 1), "AMOUNT_RANGE")
    return str(units)


def asset_kind(code, issuer):
    if code == "XLM" and issuer == "":
        return "native"
    require(code != "XLM" and matches(code, r"[A-Za-z0-9]{1,12}"), "ASSET_FORMAT")
    address(issuer, muxed=False)
    return "credit_alphanum4" if len(code) <= 4 else "credit_alphanum12"


def memo(kind, value):
    if kind == "none":
        require(value == "", "UNEXPECTED_MEMO")
    elif kind == "id":
        require(matches(value, r"(?:0|[1-9][0-9]{0,19})") and int(value) < 2**64, "MEMO_ID")
    elif kind == "text":
        require(type(value) is str and value.strip() and value.isprintable()
                and len(value.encode("utf-8")) <= 28, "MEMO_TEXT")
    else:
        raise Invalid("UNSUPPORTED_MEMO_TYPE")


def parse_csv(text):
    reader = csv.reader(io.StringIO(text.removeprefix("\ufeff"), newline=""), strict=True)
    require(next(reader, None) == HEADER, "CSV_HEADER")
    lines = []
    ids = set()
    for values in reader:
        require(len(values) == len(HEADER), "CSV_COLUMNS")
        require(len(lines) < 1000, "TOO_MANY_LINES")
        lid, dest, code, issuer, amount, needed, kind, value = values
        require(matches(lid, TOKEN) and lid not in ids, "LINE_ID_INVALID_OR_REUSED")
        ids.add(lid)
        try:
            require(needed in ("yes", "no"), "MEMO_POLICY_UNSET")
            require(needed != "yes" or (kind != "none" and value.strip()), "MISSING_MEMO")
            memo(kind, value)
            lines.append(dict(line_id=lid, destination=address(dest),
                              asset=code, issuer=issuer, asset_type=asset_kind(code, issuer),
                              amount_units=amount_units(amount), memo_required=needed,
                              memo_type=kind, memo=value))
        except Invalid as exc:
            raise Invalid(f"{lid}:{exc}") from exc
    require(lines, "EMPTY_BATCH")
    return lines


def review(batch, text):
    fields(batch, "batch_id revision network source after_ledger", "BATCH_FIELDS")
    require(batch["network"] == NETWORK, "NETWORK_NOT_TESTNET")
    require(matches(batch["batch_id"], TOKEN) and integer(batch["revision"])
            and integer(batch["after_ledger"]), "BATCH_CONTEXT")
    address(batch["source"], muxed=False)
    doc = dict(format=FORMAT, batch=dict(batch), lines=parse_csv(text))
    encoded = json.dumps(doc, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(encoded.encode("utf-8")).hexdigest(), doc


def pin_batch(batch, text, approved):
    require(matches(approved, HASH), "REVIEW_PIN_REQUIRED")
    digest, doc = review(batch, text)
    require(digest == approved, "APPROVAL_MISMATCH")
    return doc


def locator(txhash, op_id):
    require(matches(txhash, HASH) and matches(op_id, r"[1-9][0-9]{0,18}")
            and int(op_id) < 2**63, "INVALID_LOCATOR")
    return (txhash, op_id)


def bindings(index, approved, ids):
    """Operator's independent receipt journal, never inferred from amount/order."""
    fields(index, "approved_digest links", "INDEX_FIELDS")
    require(index["approved_digest"] == approved, "OTHER_BATCH")
    require(type(index["links"]) is list and len(index["links"]) <= len(ids), "INDEX_SIZE")
    links, op_ids = {}, set()
    for item in index["links"]:
        fields(item, "line_id tx_hash operation_id", "LINK_FIELDS")
        lid = item["line_id"]
        key = locator(item["tx_hash"], item["operation_id"])
        require(matches(lid, TOKEN) and lid in ids and lid not in links, "INVALID_LINE_LINK")
        require(key[1] not in op_ids, "OPERATION_REUSED")
        op_ids.add(key[1])
        links[lid] = key
    return links


def observations(snapshot, batch):
    """A small synthetic export, not raw Horizon JSON or proof of chain inclusion."""
    fields(snapshot, "kind network after_ledger through_ledger complete transactions",
           "EVIDENCE_FIELDS")
    require(snapshot["kind"] == "synthetic-v1" and snapshot["network"] == NETWORK,
            "EVIDENCE_SCOPE")
    require(snapshot["complete"] is True, "INCOMPLETE_EVIDENCE")
    first, last = snapshot["after_ledger"], snapshot["through_ledger"]
    require(integer(first) and integer(last) and first == batch["after_ledger"]
            and last > first, "WRONG_LEDGER_WINDOW")
    txs = snapshot["transactions"]
    require(type(txs) is list and len(txs) <= 2000, "TRANSACTIONS")
    results, hashes, op_ids = {}, set(), set()
    for tx in txs:
        fields(tx, "hash ledger successful memo_type memo payments", "TX_FIELDS")
        th = tx["hash"]
        require(matches(th, HASH) and th not in hashes, "TX_HASH_INVALID_OR_REUSED")
        hashes.add(th)
        require(integer(tx["ledger"]) and first < tx["ledger"] <= last, "STALE_OR_FUTURE_TX")
        require(type(tx["successful"]) is bool, "TX_STATUS")
        memo(tx["memo_type"], tx["memo"])
        ops = tx["payments"]
        require(type(ops) is list and 1 <= len(ops) <= 100, "PAYMENTS")
        for op in ops:
            fields(op, "id type source destination asset_type asset issuer amount", "PAYMENT_FIELDS")
            key = locator(th, op["id"])
            require(key[1] not in op_ids, "DUPLICATE_OPERATION")
            op_ids.add(key[1])
            require(op["type"] == "payment", "UNSUPPORTED_OPERATION")
            require(op["asset_type"] == asset_kind(op["asset"], op["issuer"]), "ASSET_TYPE")
            terms = dict(source=address(op["source"]), destination=address(op["destination"]),
                         asset_type=op["asset_type"], asset=op["asset"], issuer=op["issuer"],
                         amount_units=amount_units(op["amount"]), memo_type=tx["memo_type"],
                         memo=tx["memo"])
            results[key] = (tx["successful"], terms, tx["ledger"])
    return results


def terms_for(row, source):
    return dict(source=source, **{k: v for k, v in row.items()
                                 if k not in ("line_id", "memo_required")})


def signature(terms):
    return tuple(sorted(terms.items()))


def reconcile(batch, text, approved, index, snapshot):
    """No write/retry path. Any read failure invalidates the snapshot, not the payout."""
    doc = pin_batch(batch, text, approved)
    claims = {r["line_id"]: terms_for(r, batch["source"]) for r in doc["lines"]}
    links = bindings(index, approved, claims)
    results = observations(snapshot, batch)
    patterns = Counter(signature(v) for v in claims.values())
    linked = set(links.values())
    unbound = {k: v for k, (ok, v, _) in results.items() if ok and k not in linked}
    unlinked = Counter(signature(v) for k, v in claims.items() if k not in links)
    extras = Counter(signature(v) for v in unbound.values())
    lines = []
    for lid, expected in claims.items():
        key = links.get(lid)
        item = {"line_id": lid}
        pattern = signature(expected)
        if key is None:
            ambiguous = extras[pattern] > 1 or (extras[pattern] and patterns[pattern] > 1)
            item["state"] = "AMBIGUOUS" if ambiguous else "NO_BINDING"
        elif key not in results:
            item["state"] = "NOT_OBSERVED"
        else:
            ok, actual, ledger = results[key]
            item.update(tx_hash=key[0], operation_id=key[1], ledger=ledger)
            diff = [k for k in expected if expected[k] != actual[k]]
            if not ok:
                item["state"] = "FAILED_TX"
            elif diff:
                item.update(state="MISMATCH", differences=diff)
            elif extras[pattern] > unlinked[pattern]:
                item["state"] = "POSSIBLE_DUPLICATE"
            else:
                item["state"] = "MATCHED"
        lines.append(item)
    matched = sum(r["state"] == "MATCHED" for r in lines)
    return dict(mode="SYNTHETIC_ONLY", approved_digest=approved, batch_id=batch["batch_id"],
                through_ledger=snapshot["through_ledger"], matched=matched, total=len(lines),
                status="RECONCILED" if matched == len(lines) and not unbound else "REVIEW",
                lines=lines, unassigned_successes=len(unbound), resubmit=False)


def verify_files(batch_path, csv_path, approved, journal_path, snapshot_path):
    # Validate the reviewed version before looking at any observation or journal.
    batch = read_json(batch_path)
    text = read_text(csv_path)
    pin_batch(batch, text, approved)
    index = read_json(journal_path)
    snapshot = read_json(snapshot_path)
    return reconcile(batch, text, approved, index, snapshot)


def attempt(check, *args, **kwargs):
    """A missing or unreadable response must never be presented as success."""
    try:
        return check(*args, **kwargs)
    except Invalid as exc:
        reason = str(exc)
    except (OSError, TimeoutError):
        reason = "SOURCE_UNAVAILABLE"
    except (ValueError, csv.Error, RecursionError):
        reason = "CORRUPT_INPUT"
    return dict(mode="SYNTHETIC_ONLY", status="UNVERIFIED", reason=reason, resubmit=False)


def scenarios():
    batch = read_json(ROOT / "batch.json")
    csv_text = read_text(ROOT / "prizes.csv")
    journal = read_json(ROOT / "journal.json")
    # Independently retained demo approval: never calculate a new pin to validate edits.
    pin = "e6561bb377b76260397c22c2ed5dd3416513907275e2343dfd1cd3f888669cb4"
    early = read_json(ROOT / "as-of-4102.json")
    late = read_json(ROOT / "as-of-4103.json")
    yield "01  As of ledger 4102", reconcile(batch, csv_text, pin, journal, early)
    edited = csv_text.replace("5.00,yes,id", "50.00,yes,id", 1)
    yield "02  One extra zero", attempt(reconcile, batch, edited, pin, journal, late)
    yield "03  Read outage", attempt(unavailable)
    yield "04  Original list, fresh read at ledger 4103", reconcile(batch, csv_text, pin, journal, late)


def unavailable():
    raise ConnectionError("Simulated evidence read failure")


def main(argv=None):
    cli = argparse.ArgumentParser(description=__doc__)
    sub = cli.add_subparsers(dest="action")
    sub.add_parser("demo", help="four synthetic checkpoints")
    inspect = sub.add_parser("review", help="inspect canonical terms, not an approval")
    check = sub.add_parser("verify", help="compare approved manifest and scoped snapshot")
    for parser in (inspect, check):
        parser.add_argument("--batch", type=Path, default=ROOT / "batch.json")
        parser.add_argument("--csv", type=Path, default=ROOT / "prizes.csv")
    check.add_argument("--approved-digest", required=True)
    check.add_argument("--journal", type=Path, default=ROOT / "journal.json")
    check.add_argument("--snapshot", type=Path, default=ROOT / "as-of-4103.json")
    args = cli.parse_args(argv)
    if args.action in (None, "demo"):
        print("PAYOUT PROOF   /   FICTIONAL DATA   /   NO CONNECTION OR TRANSFERS")
        def demo():
            states = []
            for label, result in scenarios():
                print("\n" + label)
                print("    " + result["status"], result.get("reason", ""))
                states.append((result["status"], result.get("reason"), result.get("matched")))
                for item in result.get("lines", []):
                    print("    %s   %s" % (item["line_id"], item["state"]))
            require(states == [("REVIEW", None, 2), ("UNVERIFIED", "APPROVAL_MISMATCH", None),
                               ("UNVERIFIED", "SOURCE_UNAVAILABLE", None),
                               ("RECONCILED", None, 3)], "UNEXPECTED_DEMO_STATE")
            return {"status": "DEMO_COMPLETE"}
        result = attempt(demo)
        if result["status"] == "DEMO_COMPLETE":
            print("\nRe-read the evidence, never resend. Matches are not proof of bank credit.")
            return 0
    elif args.action == "review":
        def preview():
            digest, doc = review(read_json(args.batch), read_text(args.csv))
            return dict(mode="SYNTHETIC_ONLY", status="PREVIEW_NOT_APPROVED",
                        candidate_digest=digest, canonical=doc)
        result = attempt(preview)
    else:
        result = attempt(verify_files, args.batch, args.csv, args.approved_digest,
                         args.journal, args.snapshot)
    print(json.dumps(result, indent=2))
    return {"RECONCILED": 0, "PREVIEW_NOT_APPROVED": 0, "REVIEW": 1}.get(result["status"], 2)


if __name__ == "__main__":
    sys.exit(main())
