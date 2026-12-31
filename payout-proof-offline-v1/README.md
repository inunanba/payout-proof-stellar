# Payout Proof · offline core

**One payout is missing from the report. Should the organizer rerun the entire batch? No.** Compare the exact list a reviewer approved with a separate set of observations. Investigate only the exceptions. This tool cannot send money.

**Fictional data only.** This prototype reads local files and prints to stdout. No wallet, keys, signing, submission, server, network access, database, persistent writes, or paid services. Testnet is the fixed *schema context*, not a network connection. All account identifiers and hashes in the fixtures are fabricated. None is evidence of a real transaction or a deployed contract.

## How to run

From this directory, using Python 3.10+ (tested on 3.12), no dependencies or environment variables:

```sh
python3 -B payout_proof.py
```

| Demo checkpoint | Expected result | What an organizer learns |
| --- | --- | --- |
| 4102 | REVIEW: 2 matched; AWARD-03 not observed | Look up that reference again. Its absence is not proof of failure. |
| One extra zero | UNVERIFIED: APPROVAL_MISMATCH | Changing 5 to 50 makes the old review unusable. |
| Simulated outage | UNVERIFIED: SOURCE_UNAVAILABLE | Do not trust the previous result as current. |
| 4103 | RECONCILED: 3 matched | The missing result became visible without resubmission. |

Run the regression suite: `python3 -B -m unittest -v`. The demo command returns 0 when the scripted scenarios behave as expected, **not** as a settlement signal.

## Try the reviewer and verifier separately

1. A reviewer inspects the batch and canonical rows, including the exact source, asset issuer, amount in units of 0.0000001 and memo. `review` only prints a candidate digest, not an approval.
2. The reviewer retains the approved digest **independently** of the editable spreadsheet. The fixture pin below stands in for this step. Never generate a fresh digest from untrusted edits and feed it directly to verification.
3. The operator supplies a separate receipt journal. A second person can check it against an independently obtained observation. Both are simulated here.

```sh
python3 -B payout_proof.py review
PIN=e6561bb377b76260397c22c2ed5dd3416513907275e2343dfd1cd3f888669cb4
python3 -B payout_proof.py verify --approved-digest "$PIN" --snapshot fixtures/as-of-4102.json
python3 -B payout_proof.py verify --approved-digest "$PIN" --snapshot fixtures/as-of-4103.json
```

The first verify command deliberately returns **1**, so run the commands individually, without shell fail-fast. Verification exits: **0** reconciled within this snapshot; **1** review specific exceptions; **2** unverifiable inputs, read failure, or bad invocation. JSON includes `resubmit: false` for all verification reports. For the tamper test, change a *copy* of the CSV and add `--csv path/to/copy.csv` to verify, keeping the same pin. Changing the memo ID to text “42” is not equivalent, even though the characters match.

## What is actually checked

- `batch.json` fixes the batch ID, positive revision, test network passphrase, G-address source, and exclusive starting ledger. `prizes.csv` has unique line IDs. Order is part of approval. CSV quoting, line endings, and trailing zeroes in decimal amounts do not alter the digest; memo contents are not trimmed. Unknown columns, missing required memos, duplicate IDs, malformed addresses and imprecise numbers fail closed.
- The pin is SHA-256 of the UTF-8 JSON of the `canonical` object returned by review: recursively sorted keys, no optional whitespace, non-ASCII preserved, no final newline. It includes the domain/version `payout-proof/v1`. Amounts become positive, bounded signed-64-bit units encoded as base-10 strings. No floats. The three demo amounts are 50000000, 50000000 and 1 units. They are **not** a single-currency total.
- `journal.json` pairs each line with a transaction hash **and** operation ID, tied to the reviewed digest. One operation cannot satisfy two rows. Matching amounts alone never prove identity. Multiple identical candidates without links stay ambiguous. Links for two distinct operations of one transaction are allowed.
- `as-of-*.json` is a small **normalized synthetic** observation, not raw Horizon JSON. Records are intentionally in reverse order. The window must be complete, on the pinned network, and match the starting ledger. Each payment must be after that ledger and at or before the stated upper bound. The transaction supplies the success flag and memo; the operation supplies source, exact destination including any multiplexed ID, asset type, code, issuer and amount. Successful unassigned operations prevent batch clearance. Failed, absent, ambiguous or mismatched records are never instructions to resend.
- Supported subset: simple classic payments, XLM (empty issuer) or an alphanumeric non-XLM issued asset and G issuer; G and M recipients; none, printable UTF-8 text up to 28 bytes, or canonical unsigned 64-bit decimal ID memos. No hash/return memos, path payments or contract transfers. The CSV memo requirement is provided by the reviewer, not discovered from a live account.

## Trust boundaries

A digest detects change, **not** who approved it. This build does not authenticate a reviewer, fetch or prove a transaction, bind an actual approval time to a ledger, detect cross-batch reuse across independent journals, or prove that an exchange credited a customer. Snapshot completeness and journal provenance are inputs, not independently proven facts. A compromised pin or fabricated journal and observations could mislead the verifier. An authentic independent reference, scoped readback and cross-batch identity controls would be needed outside this exercise. No external or testnet milestone is claimed.

Protocol references: [SEP-23 address encoding](https://github.com/stellar/stellar-protocol/blob/master/ecosystem/sep-0023.md), [memo conventions](https://github.com/stellar/stellar-protocol/blob/master/ecosystem/sep-0029.md), [Stellar transactions](https://developers.stellar.org/docs/learn/fundamentals/transactions/operations-and-transactions), [payment fields](https://developers.stellar.org/docs/data/apis/horizon/api-reference/resources/payments/object).

## 日本語での見どころ

賞金一覧の「5」が承認後に「50」へ変わると、旧承認では照合できません。結果が1件だけ見えなくても、全員分を払い直すのではなく、同じ一覧のまま記録を読み直します。受取人・金額が同じだけでは一致としません。実際の送金・承認者の本人確認・実網での実証は行っていません。
