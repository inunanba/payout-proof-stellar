# Check a payout spreadsheet

After an organization sends prizes, grants or salaries, a reviewer can use this application to compare the organization's CSV spreadsheet with Stellar's public payment records. CSV is a file format that stores spreadsheet rows as comma-separated text. The reviewer provides one CSV and the sender's public account address on Stellar Testnet, the network used for payments with no monetary value. The application reads the payment history itself.

**Run from the repository's top folder:**

```sh
python3 -B account-audit/serve_audit.py
```

Open **http://127.0.0.1:8789/** in a browser. Select **Load example**, select **Check Testnet**, and then select **Save full evidence JSON**. Press Ctrl-C in the terminal to stop the application. If another program already uses port 8789, start the application with `python3 -B account-audit/serve_audit.py --port 8788` and open http://127.0.0.1:8788/.

The example refers to three Testnet payments that we sent before creating the spreadsheet. The example does not prove that anyone approved those payments in advance. The test currency has no monetary value.

**Terminal:** Run the following command from the repository's top folder:

```sh
python3 -B account-audit/account_audit.py account-audit/example-testnet.csv GDK7JIV4U2XADKSYT6JTMIXGT5VOI4CQ3B3ABL7EKVWXS6DOJJHXTZ4T --pages 3 --page-size 3
```

The command prints a JSON report. JSON is a text format that programs can read. The command returns exit code **0** if every row matches, **1** if at least one row needs review, and **2** if the input is invalid or the application cannot read any history page. The reviewer should still read the report's `coverage` section when the command returns 0. The application may have read only part of the account's history.

### Additional public Testnet records

Open [the evidence desk](evidence.html) to see already-existing Testnet transactions created by other participants. The examples distinguish genuine Testnet USDC from another issuer using the same token code, a failed attempt, a muxed recipient, and a separately identified test token. [Download the CSV examples](public-witness-csv/README.md) to inspect the input rows.

Run from the repository's top folder:

    python3 -B account-audit/live_witnesses.py

The command reads the exact operation references and transaction hashes over the public Testnet API. To replay a minimal dated projection without network access, add the flag `--recorded`. None of the additional payments was created by our team. See the [witness guide](PUBLIC_WITNESSES.md) for the scope and precise outcome of each case.

The terminal spreadsheet checker also accepts an explicitly permitted non-USDC, non-XLM test asset using `--test-asset CODE:G_ISSUER`. The reviewer must provide the code and exact public issuer; this flag does not allow overriding official USDC or treating native XLM as issued currency. The browser's ordinary CSV desk retains its default XLM and USDC policy.

Stellar's [November 2026 Bell upgrade](https://stellar.org/blog/developers/introducing-bell-protocol-30-on-stellar) introduced W addresses, a contract address with an extra 64-bit recipient ID (CAP-84). A separate verifier checks a specific recorded contract-credit effect, including its W identity, matching debit effect, amount and issuer. This does not verify the contract's internal account balances or a full payout. The classic payment CSV checker does not try to interpret W addresses as ordinary G or M accounts.

### One portable exception receipt

The reviewer can send a colleague the downloaded JSON report. The report contains a SHA-256 hash, a digital fingerprint of the input file, along with each row's result, its transaction and operation references, available failure details, and the boundaries of the history that the application read. An operation is an individual action within a Stellar transaction.

The application does not copy recipient contact columns or memo text into the report. Public account addresses, operation references and spreadsheet row identifiers can still be sensitive. The reviewer should check the report before sharing it.

- **MATCHED**: The application found a successful payment with the expected sender, recipient, currency and exact amount. The application compares amounts down to one stroop, the smallest unit, equal to 0.0000001 XLM. If the reviewer specifies a memo, the application checks the memo's type and value. A memo is a short note attached to a transaction.
- **MISMATCH**: The application found the referenced operation, and at least one payment detail differs from the spreadsheet.
- **CANDIDATE**: The spreadsheet has no operation ID or transaction hash. The application found a possible payment using the memo and payment details. The reviewer needs to confirm that payment against the organization's own records.
- **AMBIGUOUS**: Several operations could match one row, or several rows refer to one operation. The application does not assign one operation to two rows.
- **FAILED_TX**: The referenced transaction failed, so Stellar did not apply its operations. The application explains recognized transaction-level failure codes from the [Stellar transaction result definitions](https://github.com/stellar/stellar-xdr/blob/4f524bbac80c781c06e4fb5fc93a2d0d331d6705/Stellar-transaction.x). The application does not identify the individual operation that caused the failure. The reviewer should check whether another attempt succeeded.
- **UNVERIFIED**: The application cannot confirm the row because, for example, the history is incomplete, the reference is missing, or the application does not support the currency. An unverified row may still correspond to a payment.

If the reviewer supplies a transaction hash without an operation ID, the application must read every operation in that transaction. The application confirms the row only when all operations use a supported format and exactly one operation matches the row. The report also counts payments with identical terms. Such payments can be legitimate separate awards.

### Supported CSV

1. **Payout Proof format.** Use the columns `line_id,destination,asset,issuer,amount,memo_required,memo_type,memo`. Add `transaction_hash`, `operation_id`, or both columns to identify each payment. For the memo type, use `none`, `text` or `id`. See [the example CSV](example-testnet.csv).
2. **Stellar Disbursement Platform format.** Organizations use the Stellar Disbursement Platform (SDP) to send bulk payments. Export the **payments** list. The application does not accept the receiver export, disbursement export or payment instruction import. We checked the 20 column names against [SDP's export test at commit 65ea884](https://github.com/stellar/stellar-disbursement-platform-backend/blob/65ea8847cbfaefa7284e7fb49704196aa44ca0d1/internal/serve/httphandler/export_handler_test.go) and the [official export documentation](https://developers.stellar.org/docs/platforms/stellar-disbursement-platform/api-reference/export-payments-csv). The reviewer can reorder columns, but the application rejects missing or unknown columns.

   The application reads `ID`, `Amount`, `StellarTransactionID`, `Asset.Code`, `Asset.Issuer` and `ReceiverWallet.Address` from the SDP export. The application does not use contact fields or exported status fields as proof of payment. If an SDP row has no Stellar transaction ID, the application leaves that row unverified. Each SDP ID must uniquely identify its row. [Our SDP-format example](example-sdp-shape.csv) uses those column names and our three public test payments. We constructed the example ourselves.

   For XLM, Stellar's own currency, set the asset to `XLM` and leave the issuer blank. For USDC, a token representing US dollars, use the [documented Testnet issuer](https://developers.stellar.org/docs/build/guides/transactions/path-payments). The issuer is the account that created the token.

3. **Limits and addresses.** The application accepts up to 5,000 rows and 8 MB per file. Standard Stellar account addresses begin with `G`. Muxed account addresses begin with `M`. A muxed address adds a numerical identifier to a shared account, for example to identify one recipient. The application validates both types of address. When the reviewer enters an M address, the application reads the history of the underlying G account and checks the extra identifier on each payment.

### Coverage and limitations

The application reads the newest records first through [Horizon's account operations API](https://developers.stellar.org/docs/data/apis/horizon/api-reference/get-operations-by-account-id). Horizon is Stellar's public service for reading network records. The application sends Horizon the public account address and pagination parameters, and keeps the CSV on the local computer.

The terminal command accepts 1–20 pages and 1–100 operations per page. The browser lets the reviewer choose up to 3, 10 or 20 pages of 50 operations. The application does not follow pagination links or redirects supplied by the server. When Horizon returns an empty page, the application has reached the end of the history that Horizon retains. Horizon may have removed older records, and a Testnet reset can erase the demonstration transactions. If the application stops before finishing, the application keeps the payments that it already confirmed and marks the other rows unresolved.

The application supports direct payments of the types described above. The application does not support payments that convert between currencies, Soroban smart contract events, unlisted issued currencies or Stellar mainnet payments with real money. The separate witness tool supports the narrow CAP-84 contract-credit check described above; the ordinary spreadsheet checker does not establish contract-event settlement. We have not measured use by customers or checked a real payroll.

### Tests

Open a terminal in the `account-audit` folder and run:

```sh
python3 -B -m unittest discover -p 'test_*.py'
```

Return to the repository's top folder and run the benchmark:

```sh
python3 -B account-audit/benchmark.py
```

The benchmark uses invented spreadsheets of 1,000 and 5,000 rows. The benchmark processes each spreadsheet five times, including reading the CSV and checking the payments. The [recorded benchmark](benchmark-synthetic.json) excludes network delays. The [saved live report](example-live-receipt.json) records an earlier three-page check. The application never substitutes that saved report when a new live check fails. The application uses only Python's standard library and the validation code included in this repository.
