"""Only synthetic test vectors. No external dependencies or output files."""
import copy
import json
import os
import socket
import subprocess
import sys
import unittest
from itertools import permutations
from pathlib import Path
from unittest.mock import patch

import payout_proof as p

PIN = "e6561bb377b76260397c22c2ed5dd3416513907275e2343dfd1cd3f888669cb4"
OTHER = "GCZ3FZODSG4XY5GSUHNVTYOL5XKX6JXLXZJFBTQX5QMQO344SWT6JTM6"
M_OTHER = "MAZG7USA5JH4SDC7N4YKL7OZ5RSBQ45T2OCWAMLKXGAVFMNNRH7KUAAAAAAAAAADPAK3G"
M_BASE = "GAZG7USA5JH4SDC7N4YKL7OZ5RSBQ45T2OCWAMLKXGAVFMNNRH7KVEZ7"


class Proof(unittest.TestCase):
    def setUp(self):
        self.batch = p.read_json(p.ROOT / "batch.json")
        self.csv = p.read_text(p.ROOT / "prizes.csv")
        self.journal = p.read_json(p.ROOT / "journal.json")
        self.end = p.read_json(p.ROOT / "as-of-4103.json")
        self.start = p.read_json(p.ROOT / "as-of-4102.json")
        self.tx3, self.tx2, self.tx1 = self.end["transactions"]
        self.op1, self.op2, self.op3 = [t["payments"][0] for t in (self.tx1, self.tx2, self.tx3)]

    def check(self, **updates):
        args = dict(batch=self.batch, text=self.csv, approved=PIN,
                    index=self.journal, snapshot=self.end)
        result = p.attempt(p.reconcile, **{**args, **updates})
        self.assertIs(result["resubmit"], False)
        return result

    def rejected(self, reason=None, **kwargs):
        report = self.check(**kwargs)
        self.assertEqual(report["status"], "UNVERIFIED")
        self.assertNotIn("matched", report)
        if reason:
            self.assertEqual(report["reason"], reason)

    def state(self, i, status, **kwargs):
        result = self.check(**kwargs)
        self.assertEqual(result["status"], "REVIEW")
        self.assertEqual(result["lines"][i]["state"], status)
        return result["lines"][i]

    def fresh(self, csv_text, transactions, links):
        # Standalone generated test case only; not how an existing batch is verified.
        digest, _ = p.review(self.batch, csv_text)
        return self.check(text=csv_text, approved=digest, index=dict(
            approved_digest=digest, links=links),
            snapshot={**self.end, "transactions": transactions})

    def test_one_correct_payment(self):
        subset = "\n".join(self.csv.splitlines()[:2])
        report = self.fresh(subset, [self.tx1], self.journal["links"][:1])
        self.assertEqual((report["status"], report["matched"]), ("RECONCILED", 1))
        self.assertEqual(report["lines"][0]["operation_id"], "1001")

    def test_missing_required_memo_at_review(self):
        for fragment in ("yes,none,", "yes,text,", "yes,text,  "):
            self.rejected("AWARD-01:MISSING_MEMO",
                          text=self.csv.replace("yes,text,TEAM-01", fragment))

    def test_missing_memo_at_observation(self):
        self.tx1.update(memo_type="none", memo="")
        self.assertEqual(self.state(0, "MISMATCH")["differences"], ["memo_type", "memo"])

    def test_edited_amount_rejected_before_matching_even_if_evidence_also_altered(self):
        self.op2["amount"] = "50.00"
        self.rejected("APPROVAL_MISMATCH", text=self.csv.replace("5.00,yes,id", "50.00,yes,id"))

    def test_unknown_then_reread_without_resending(self):
        first = self.check(snapshot=self.start)
        self.assertEqual(first["status"], "REVIEW")
        self.assertEqual(first["matched"], 2)
        self.assertEqual(first["lines"][2]["state"], "NOT_OBSERVED")
        self.assertEqual(first, self.check(snapshot=self.start))
        self.assertEqual(self.check()["matched"], 3)
        self.assertEqual(first["lines"][:2], self.check()["lines"][:2])

    def test_identical_claims_without_ids_never_guessed_even_with_two_operations(self):
        header, first, *_ = self.csv.splitlines()
        text = "\n".join((header, first, first.replace("AWARD-01", "AWARD-02")))
        for count in (1, 2):
            self.tx1["payments"] = [dict(self.op1, id=str(1001+i)) for i in range(count)]
            r = self.fresh(text, [self.tx1], [])
            self.assertEqual(r["matched"], 0)
            self.assertEqual([row["state"] for row in r["lines"]], ["AMBIGUOUS"] * 2)

    def test_connection_outage_never_success(self):
        for exc in (TimeoutError, ConnectionError, FileNotFoundError):
            with patch.object(p, "read_json", side_effect=[self.batch, self.journal, exc()]):
                r = p.attempt(p.verify_files, "batch", p.ROOT/"prizes.csv", PIN, "index", "snapshot")
            self.assertEqual(r["status"], "UNVERIFIED")
            self.assertEqual(r["reason"], "SOURCE_UNAVAILABLE")
            self.assertNotIn("lines", r)

    def test_canonicalization_fixed_digest(self):
        digest, doc = p.review(self.batch, self.csv)
        self.assertEqual(digest, PIN)
        self.assertEqual([r["amount_units"] for r in doc["lines"]], ["50000000", "50000000", "1"])
        equiv = "\ufeff" + self.csv.replace("\n", "\r\n").replace("5.00", '"5.0000000"')
        self.assertEqual(p.review(self.batch, equiv)[0], PIN)

    def test_duplicate_keys(self):
        with patch.object(p, "read_text", return_value='{"successful":false,"successful":true}'):
            with self.assertRaisesRegex(p.Invalid, "DUPLICATE_JSON_KEY"):
                p.read_json("synthetic")

    def test_csv_shape_controls(self):
        hdr, first, *_ = self.csv.splitlines()
        for bad in ("", hdr, self.csv+"\n", self.csv + first, self.csv.replace(first, first+",x"),
                    self.csv.replace("line_id", "memo"), hdr+'\n"oops',
                    self.csv.replace("TEAM-01", "A\x00B"), self.csv.replace("yes", "unknown")):
            with self.subTest(bad=bad[:18]):
                self.rejected(text=bad)

    def test_approval_binds_every_semantic_field(self):
        for old, new in (("AWARD-01", "AWARD-99"), (self.op1["destination"], OTHER),
                         ("DEMOUSD", "DEMOEUR"), (self.op2["issuer"], OTHER),
                         ("5.00", "5.010"), ("yes", "no"), ("id,42", "text,42"),
                         ("TEAM-01", "TEAM-02"), ("TEAM-01", "TEAM-01 ")):
            self.rejected("APPROVAL_MISMATCH", text=self.csv.replace(old, new, 1))
        header, a, b, c = self.csv.splitlines()
        for rows in ((header,a,b), (header,b,a,c), (header,a,b,c,a.replace("AWARD-01","AWARD-04"))):
            self.rejected("APPROVAL_MISMATCH", text="\n".join(rows))

    def test_approval_binds_context(self):
        for field, value in (("revision", 2), ("after_ledger", 4000),
                             ("batch_id", "OTHER"), ("source", OTHER)):
            self.rejected("APPROVAL_MISMATCH", batch={**self.batch, field: value})
        self.rejected("NETWORK_NOT_TESTNET", batch={**self.batch, "network": "wrong"})
        self.rejected(approved=None)
        self.rejected(approved=PIN.upper())

    def test_numeric_boundaries(self):
        self.assertEqual(p.amount_units("922337203685.4775807"), "9223372036854775807")
        self.assertEqual(p.amount_units("0.0000001"), "1")
        for bad in ("922337203685.4775808","-1","+1","0","0.0000000","1.00000001","1.0 ",
                    " 1","0e0","1e5","01","1.","NaN","inf","５","1,000",0.1,1,True,None):
            with self.assertRaises(p.Invalid):
                p.amount_units(bad)

    def test_text_bytes_and_id_limits(self):
        p.memo("text", "日"*9+"A")
        p.memo("id", "18446744073709551615")
        p.memo("id", "0")
        for kind,value in (("text","日"*10), ("id","18446744073709551616"), ("id","00042"),
                           ("id",42), ("none","x"), ("hash","deadbeef")):
            with self.assertRaises(p.Invalid):
                p.memo(kind,value)

    def test_account_canonicality(self):
        for account in (self.op1["destination"], self.op3["destination"]):
            self.assertEqual(p.address(account), account)
            for x in (account[:13]+"A"+account[14:] if account[13] != "A" else
                      account[:13]+"B"+account[14:], account.lower(), account+'=', 'S'+account[1:]):
                with self.assertRaises(p.Invalid):
                    p.address(x)

    def test_asset_identity(self):
        self.op2["issuer"] = OTHER
        self.assertEqual(self.state(1, "MISMATCH")["differences"], ["issuer"])
        self.op2["asset_type"] = "credit_alphanum4"
        self.rejected("ASSET_TYPE")
        self.op1["issuer"] = OTHER
        with self.assertRaises(p.Invalid):
            p.asset_kind("XLM", OTHER)

    def test_wrong_amount_source_and_muxed_subaccount(self):
        for target in (M_OTHER, M_BASE):
            self.op3.update(destination=target, source=OTHER, amount="0.0000002")
            self.assertEqual(set(self.state(2, "MISMATCH")["differences"]),
                             {"destination", "source", "amount_units"})

    def test_memo_id_is_not_memo_text(self):
        self.tx2.update(memo_type="text")
        self.assertEqual(self.state(1, "MISMATCH")["differences"], ["memo_type"])

    def test_no_binding_even_on_unique_exact_terms(self):
        self.journal["links"].pop()
        self.state(2, "NO_BINDING")

    def test_tx_success_required(self):
        self.tx3["successful"] = False
        self.state(2, "FAILED_TX")
        for value in (None, 1, "true"):
            self.tx3["successful"] = value
            self.rejected("TX_STATUS")

    def test_operations_are_not_interchangeable(self):
        self.journal["links"][0]["tx_hash"] = self.tx2["hash"]
        self.state(0, "NOT_OBSERVED")
        self.journal["links"][0]["operation_id"] = self.op2["id"]
        self.rejected("OPERATION_REUSED")

    def test_shared_tx_distinct_operation_ids(self):
        hdr, first, *_ = self.csv.splitlines()
        rows = "\n".join((hdr, first, first.replace("AWARD-01","AWARD-02")))
        self.tx1["payments"].append(dict(self.op1, id="1002"))
        links = self.journal["links"][:2]
        links[1]["tx_hash"] = links[0]["tx_hash"]
        self.assertEqual(self.fresh(rows, [self.tx1], links)["matched"], 2)

    def test_operation_reuse_in_snapshot(self):
        self.op3["id"] = self.op2["id"]
        self.rejected("DUPLICATE_OPERATION")

    def test_duplicate_tx_is_not_credited(self):
        self.end["transactions"].append(copy.deepcopy(self.tx3))
        self.rejected("TX_HASH_INVALID_OR_REUSED")

    def test_new_unassigned_transfer_blocks_full_reconciliation(self):
        self.tx3["payments"].append(dict(self.op3, id="1004"))
        self.state(2, "POSSIBLE_DUPLICATE")
        self.tx3["payments"][1]["destination"] = OTHER
        r = self.check()
        self.assertEqual((r["matched"], r["unassigned_successes"], r["status"]), (3,1,"REVIEW"))

    def test_snapshot_never_reused_for_another_network_or_cutoff(self):
        for field,value in (("network","other"), ("after_ledger",4101), ("through_ledger",4102),
                            ("kind","live"), ("complete",False), ("complete",1)):
            self.rejected(snapshot={**self.end, field:value})
        self.tx1["ledger"]=4100
        self.rejected("STALE_OR_FUTURE_TX")

    def test_other_journal_is_rejected(self):
        self.journal["approved_digest"] = "0"*64
        self.rejected("OTHER_BATCH")

    def test_extra_fields_and_operations_fail_closed(self):
        self.op1["type"]="path_payment_strict_send"
        self.rejected("UNSUPPORTED_OPERATION")
        self.op1.update(type="payment", destination_muxed=M_OTHER)
        self.rejected("PAYMENT_FIELDS")

    def test_permutation_invariance_and_retry_safety(self):
        stable = self.check()
        for order in permutations(self.end["transactions"]):
            for links in permutations(self.journal["links"]):
                self.assertEqual(stable,self.check(snapshot={**self.end, "transactions":list(order)},
                                                  index={**self.journal, "links":list(links)}))

    def test_demo_is_read_only_and_offline(self):
        original = Path.open
        def guarded(path, mode="r", *args, **kwargs):
            self.assertIn(mode, ("r","rb"))
            return original(path, mode, *args, **kwargs)
        with patch.object(Path, "open", guarded), patch.object(socket, "socket", side_effect=AssertionError), \
                patch.object(os, "system", side_effect=AssertionError):
            self.assertEqual([x[1]["status"] for x in p.scenarios()],
                             ["REVIEW","UNVERIFIED","UNVERIFIED","RECONCILED"])

    def test_actual_command_contract_without_current_directory_assumptions(self):
        def command(*args):
            return subprocess.run([sys.executable, "-B", str(Path(p.__file__).resolve()), *args],
                                  cwd=p.ROOT, capture_output=True, text=True, timeout=10)
        demo = command()
        self.assertEqual((demo.returncode,demo.stderr),(0,""))
        self.assertIn("NOT_OBSERVED",demo.stdout)
        self.assertEqual(json.loads(command("review").stdout)["candidate_digest"], PIN)
        for name,code,status in (("as-of-4102.json",1,"REVIEW"),("as-of-4103.json",0,"RECONCILED"),
                                 ("nonexistent.json",2,"UNVERIFIED")):
            run = command("verify","--approved-digest", PIN, "--snapshot",name)
            self.assertEqual((run.returncode,json.loads(run.stdout)["status"]), (code,status))


if __name__ == "__main__":
    unittest.main()
