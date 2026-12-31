# Replay a payout exception report offline

The four sample awards (POSTER, FLYER, BANNER, BADGE), addresses, hashes and payments are **fictional**, deliberately not linked to a team's public Testnet payment. The existing exhibition's real recorded Testnet archive is a separate evidence lane. This format does not accept raw Horizon JSON. No credentials, calls to a network, assets, personal data or live database are needed.

From the v5 directory, using Node 18+ with BigInt and SHA-256:

    node verify_report.cjs fixtures/fictional-plan.csv fixtures/fictional-observations.json fixtures/fictional-report.json
    node verify_report.cjs --make fixtures/fictional-plan.csv fixtures/fictional-observations.json

The first command independently reloads both original files, recalculates each verdict and compares every report field, row order and digest. It returns nonzero on malformed input, changed observations or a different report. The second prints a newly computed report. It does not edit any file.

## Bring a different organizer's evidence

1. Supply a UTF-8 CSV in the displayed seven-column format. Each row has a unique identifier, intended source/destination, asset, exact decimal amount and typed transaction memo. Native XLM, ordinary G accounts and memo none/text/id only. Do not supply secret keys or private information.
2. Normalize your independently obtained TESTNET evidence in the shape of `fictional-observations.json`. Use `provenance: "LOCAL_EXPORT"` for your local export, not `FICTIONAL`. Declare one source account, a lower **exclusive** and upper **inclusive** ledger, actual counts and whether you exhausted your source (including its empty terminal page). If in doubt mark incomplete. Transactions contain parent hash, ledger, success flag, typed parent memo and only ordinary outgoing payments; operation IDs are decimal strings, never floating point.
3. The receipt journal is a separately maintained assignment of plan line to exact transaction hash, operation ID and ledger. Import the assignment, **not guesses based on amount, destination, index or memo**. Missing binding is allowed but cannot earn a match. The expected plan's immutable raw UTF-8 SHA-256 belongs to the journal at time of binding; avoid recomputing it just to make a changed plan pass (newline and BOM differences matter). For a new fictional exercise it can be obtained locally with `sha256sum path/to/planned.csv`.
4. Review the exception rows. Export the report with both original files for the next reviewer.

The schema has exact key sets and rejects unknown fields. Top-level `format` is `stellar-normalized-observation/v1`; `network` is the test-network passphrase. Rejects invalid account checksums, duplicate keys/IDs, conflicting parent/ledger/operation locators, noncanonical integer fields, unsafe amounts, unexpected operation types/assets/memos, invalid or out-of-window transaction records, and declared counts that disagree. A failed transaction or ambiguous candidate is not a positive. An unbound extra successful row can indicate another payment; it never silently supplies a missing locator.

**MATCHED** = bound locator and all specified terms agree in the supplied window. **MISMATCH** = bound successful payment exists but its terms differ. **NOT_OBSERVED** = bound locator is within a declared, internally consistent complete window, but absent in the input. **UNVERIFIED** = missing prior binding, incomplete coverage, unsupported scope, possible duplicate, failed parent or other inconclusive evidence. Malformed structural input rejects the whole report instead of inferring unpaid rows. A supplied transaction outside the declared window is malformed; a planned locator outside the declared window is an inconclusive row. Coverage counts and hashes do not authenticate the provider, prove journal independence, or prove completeness/on-chain absence. No verdict authorizes resending or identifies actual income.

## Tests & limits

    node test_obs_engine.cjs
    python3 -B test_obs_parity.py /path/to/stellar-full-orbit
    python3 -B test_obs_archive.py /path/to/stellar-full-orbit

The Python differential maps the fictional records to the original offline verifier's batch/receipt/snapshot vocabulary and compares row states/differences on their shared subset. It is not an independent network/indexer. The v5 engine additionally enforces the specified source account/window, TOID ledger encoding, declared counts and export-level byte pins. For incomplete observations v5 returns explicit unverified rows, where the Python core returns a batch-level unverified signal. Supported formats are deliberately stricter: no mainnet, muxed addresses, trustline assets, path payments, raw data fetching or chronology inferred from amount. CSV ≤64 KiB/256 rows. Evidence ≤1 MiB/512 transactions/2,048 payment operations. Report hash is SHA-256 of recursively key-sorted JSON (array order preserved); report includes separate SHA-256 values of the exact supplied plan and observation UTF-8 bytes. This is content comparison, not a signature.

The optional archive adapter test first runs the unchanged team verifier on its pinned historical testnet archive, then rebuilds two local inputs from it. Both engines match the same two planned payments at A and all three at B. The third locator lies in the future at A, so v5 marks it UNVERIFIED/outside the supplied window. This uses no new reads from the chain.
