# Payout Proof

**Check that every row in a payout spreadsheet has its own payment on Stellar.**

Payout Proof reads a CSV spreadsheet (a file that spreadsheet programs save as comma-separated text) and compares each row with the public payment history of [Stellar](https://stellar.org), a network for sending payments. To test Payout Proof, we sent three awards on Stellar Testnet, the test network where payments have no monetary value. We sent two awards of 5 XLM to the same account. XLM is Stellar's own currency. Payout Proof found a separate payment for each award. A reviewer can run Payout Proof without a wallet or additional Python packages. We also inspect existing public Testnet records from other senders to check how the tool deals with issued assets, recipient identifiers and failed transactions.

[**Check a spreadsheet**](#how-to-run) · [**Watch the narrated demonstration**](docs/demo/payout-proof-final.mp4) · [**See a discrepancy**](#see-a-discrepancy-for-yourself) · [Testnet evidence](#check-the-evidence) · [Inspect more Testnet evidence](account-audit/evidence.html) · [For judges](#for-judges) · [Captions](docs/demo/payout-proof-final.vtt)

**Run locally:** In the extracted repository, use `python3 -B account-audit/serve_audit.py`. Open http://127.0.0.1:8789/, select **Load example**, then **Check Testnet**.

![Saved demonstration at ledger A, showing two observed awards and a third award outside the selected range](docs/judge-desk-full.png)

## Why we built Payout Proof

After sending prizes, grants or salaries, a finance reviewer checks the payment history against the list of payments that the organization intended to make. Two rows can name the same recipient and the same amount. If the reviewer only compares totals, the reviewer cannot tell whether each row has its own payment.

A [Reddit user reconciling work payment records](https://www.reddit.com/r/googlesheets/comments/1qwv6dw/reconciling_multiple_sets_of_transactions/) described this problem in a bank spreadsheet. The user's spreadsheet lookup returned the same transaction for two payments of the same amount. On Stellar, a [sender who used the wrong memo](https://www.reddit.com/r/Stellar/comments/b8tddt/incorrect_memo_tag_from_stellar_wallet_coinbase/) found that Coinbase received the XLM but did not credit the sender's exchange account. A memo is a short note that the sender can attach to a Stellar transaction. The Coinbase case shows why a reviewer needs to check the memo as well as the amount.

## How to run

1. On GitHub, select **Code**, then **Download ZIP**. Alternatively, clone the repository with Git. Extract the ZIP if you downloaded one.
2. Install [Python](https://www.python.org/downloads/) 3.9 or later if your computer does not have it. Python's standard library includes everything Payout Proof needs. You do not need to install packages, set environment variables or create an account.
3. Open a terminal in the repository's top folder, which contains this README, and run:

       python3 -B account-audit/serve_audit.py

4. Open http://127.0.0.1:8789/ in a browser on the same computer. Select **Load example**. Payout Proof fills in the sender's public Testnet account address and loads a spreadsheet of three previously sent test payments.
5. Select **Check Testnet**. The computer needs an internet connection for this step. Payout Proof reads the sender's account history from Horizon, Stellar's public service for reading network records. Payout Proof then displays a result for each spreadsheet row. On 30 December 2026, all three rows matched.
6. Select **Save full evidence JSON** to download the report. JSON is a text format that other programs can read. The report lists each payment reference and the part of the account history that Payout Proof checked. See the [example report](docs/witness/receipt.json).
7. Return to the terminal and press Ctrl-C to stop the application.

### Use a Stellar Disbursement Platform export

Organizations use the Stellar Disbursement Platform (SDP) to send payments to many recipients. After loading the example, save [our example SDP-format CSV](account-audit/example-sdp-shape.csv) to your computer. In the application's file selector, choose that file and select **Check Testnet**. We created this example with the official payment-export column names and our three public Testnet records. The example contains no customer data.

To check your own Testnet payments, enter the sender's public account address and select your CSV. Follow the [CSV format guide](account-audit/README.md#supported-csv) to prepare the file.

Your CSV stays on the computer that runs Payout Proof. Payout Proof sends Horizon only the sender's public account address and the information needed to request successive pages of that account's history.

[![Payout Proof showing the sender's account, CSV selection and three successful matches](account-audit/desk-desktop.png)](account-audit/desk-desktop.png)

## See a discrepancy for yourself

Payout Proof saves a copy of the original Testnet history in this repository. To try the demonstrations without an internet connection, open the downloaded folder on your computer and open `judge-v5/index.html` in your browser. GitHub displays the source of an [HTML file](judge-v5/index.html) instead of running the page.

Stellar groups transactions into ledgers. Each ledger records the network's state at one point in time.

1. On the first demonstration page, select **A · 6,383,541**. Payout Proof counts only payments up to ledger 6,383,541 and shows two of the three awards. Select **B · 6,383,543**. Payout Proof now shows all three awards, because the third payment occurred between those two ledgers. The organizer does not need to send the third award again.
2. Open `judge-v5/puzzle.html` from the downloaded folder ([source of the twelve-award example](judge-v5/puzzle.html)). We invented the twelve awards in this example. The planned and recorded payments both total 60 XLM, but only ten awards have matching references. Under **Observation to edit**, choose **12 · #7013 · AWARD/04**. Enter **7012** in **Operation reference**, enter **AWARD/12** in **Text memo**, and select **Apply & compare**. Payout Proof now matches all twelve awards, and the recorded total remains 60 XLM.
3. Open `judge-v5/tamper.html` from the downloaded folder ([source of the tamper demonstration](judge-v5/tamper.html)). Under **Prize line**, choose **DEMO-01**. Under **Change**, choose **Add one stroop**. A stroop is the smallest unit of XLM, equal to 0.0000001 XLM. Payout Proof changes its temporary copy of the data and shows a mismatch. Select **Reset to original** to restore the copy.

The [new narrated walkthrough](docs/demo/payout-proof-final.mp4) shows the current demonstrations. [English captions](docs/demo/payout-proof-final.vtt) are available separately. The earlier [60-second archive walkthrough](docs/demo/payout-proof-judge.mp4) is retained as a historical recording.

You can also make a discrepancy in the live spreadsheet check. Copy [the example CSV](account-audit/example-testnet.csv), change the amount of DEMO-01 from `5.0000000` to `5.0000001`, and save the copy. Start the local application, select **Load example**, choose your edited file and select **Check Testnet**. Payout Proof reports **MISMATCH** for DEMO-01 and **MATCHED** for the other two rows.

## Check the evidence

A Stellar transaction contains one or more operations. Each operation is an individual action, such as sending money to one recipient, and Stellar gives each operation its own ID. The following three transactions are our actual Testnet payments.

| Award line | Amount | Transaction memo | Ledger A: 6,383,541 | Ledger B: 6,383,543 |
|---|---:|---|---|---|
| DEMO-01 | 5 XLM | Text: ORBIT-01 | [Matched](https://horizon-testnet.stellar.org/transactions/610c61794bb53d6a565d5eb6f206f1985b92c25b986b02f7d63ed5dc8af4f1c6) | Matched |
| DEMO-02 | 5 XLM | ID: 2026122201 | [Matched](https://horizon-testnet.stellar.org/transactions/a2bca734e065433aeae9228007389c54cb784d959b032ac02252ebcee03ef93a) | Matched |
| DEMO-03 | 1 XLM | None | After ledger A | [Matched](https://horizon-testnet.stellar.org/transactions/75e3cbaabb3a153fe8cb7870a70d02d8ac1f910ad9f8d25a522f26ab97caab1c) |

To check these fixed ledgers from the terminal, run the following command from the repository's top folder:

    python3 -B review.py

The command first runs tests on saved examples. The command then reads every page of six specific Testnet ledgers in both forward and reverse order. On 30 December 2026 at 07:42 JST (29 December, 22:42 UTC), the command read 362 operations in each direction. The command confirmed two matches at ledger A and three matches at ledger B. The command took about 33 seconds on our computer. The [earlier command output](docs/demo/cli-transcript.txt) records the run from 29 December. The [saved demonstration data](team-proof-v1/archived-team.json) preserves the original records.

You can also select **Recheck with Horizon** on the saved demonstration page. Your browser then queries Horizon directly for the three payments. On 30 December 2026, our browser check found all three payments. A prior recording documented a cloud browser that could not connect to Horizon. That earlier outcome remains in the historical recording; the current video demonstrates the successful checks separately. If your browser reports **UNVERIFIED**, run `python3 -B review.py` and compare the results. The [recording notes](docs/demo/README.md) explain the earlier connection problem.

## Additional public Testnet evidence

[Open the evidence desk](account-audit/evidence.html). We kept our original three payments and added read-only examples from public Testnet records created by other people. We made the example CSV rows after finding the records so the reviewer can reproduce each check. These are not our payments, prior approvals or real funds. The records were re-read on 30 December 2026 at 07:58 JST.

| Record | What the reviewer can check |
|---|---|
| [Official Testnet USDC payment](https://horizon-testnet.stellar.org/transactions/041303a50279e4b82ab2882c6f35486c9537eaf5042128a009e2291c7a40c361) | 1.9999999 USDC: MATCHED. The exact issuer, amount, recipient and operation reference identify a successful payment. |
| [Failed Testnet USDC transaction](https://horizon-testnet.stellar.org/transactions/8cd17012b7661959f4f463d3655da2dab15c8511c6cf53e88ace3ded6a48632a) | 20 USDC attempted: FAILED_TX. Its row needs review rather than a payment confirmation. |
| [Payment to a muxed recipient](https://horizon-testnet.stellar.org/transactions/ca4573c6571e6c444a43f5832540f5bda931e2cb51ac861b5a13c3b0e1b8fa49) | MISMATCH: the token uses the same code, USDC, with a different issuer. A second variant also changes the expected recipient ID. |
| [Custom Testnet TOKEN payment](https://horizon-testnet.stellar.org/transactions/eef8a87b8b69e6758e478f6b37767d3202504e11b1d16dd572c96219bee4a9eb) | 100 TOKEN: MATCHED with its explicit code and issuer; UNVERIFIED using the default allowlist. It remains a separate test asset. |
| [CAP-84 contract credit](https://horizon-testnet.stellar.org/transactions/5eafe973048d1d467faa00eabb6fe77b2fe608c284b07a3c3a6140f745f152eb) | 240 Testnet USDC to W identifier 69622: CONTRACT_CREDIT_MATCH. Changing the identifier or expected asset yields CONTRACT_CREDIT_MISMATCH. |

### Why the November 2026 upgrade matters

Stellar's [Bell upgrade, Protocol 30 (CAP-84)](https://stellar.org/blog/developers/introducing-bell-protocol-30-on-stellar), introduced multiplexed smart-contract addresses in November 2026. A W address contains both a contract address and a numerical identifier. When several customers receive tokens through the same contract, matching only the contract address can identify the wrong customer. Our separate CAP-84 check examines a public Testnet contract-credit effect and verifies the full W address, including its numerical ID, alongside its amount and token issuer. Change the expected W identifier to see the route discrepancy. This verifies the recorded contract-credit route, not the contract's internal accounting or whether a customer's whole obligation was paid.

The evidence desk uses dated observations, while the read-only terminal witness command requests the records again. [Download the individual sample CSVs](account-audit/public-witness-csv/README.md) to inspect or try the records. The pinned command checks exact operation references; the normal account-history search may see only part of the history. See the desk for the exact command, observed outcomes and scope. We did not issue a token, create a new account or submit a payment to obtain these examples.

## Who would use this?

We built Payout Proof for prize and grant organizers and for finance teams that review salaries or other bulk payments. An operator sends the payments with the organization's existing payment application. A second person can then review the results without access to the secret keys that authorize payments.

| Current tool | What the reviewer can do | How Payout Proof helps |
|---|---|---|
| [Stellar Disbursement Platform payment exports](https://developers.stellar.org/docs/platforms/stellar-disbursement-platform/api-reference/export-payments-csv) | The reviewer downloads the organization's payment records. | Payout Proof reads the payment export and independently checks each referenced payment against Stellar. |
| A blockchain explorer such as StellarExpert | The reviewer searches for transactions and inspects individual payments. | Payout Proof checks every spreadsheet row in one run and identifies the rows that the reviewer needs to investigate. |
| A spreadsheet total | The reviewer compares the total amount sent with the planned total. | Payout Proof checks individual payments and prevents two rows from using the same payment as confirmation. |

We release Payout Proof as free, open-source software. A reviewer runs Payout Proof on an existing computer and reads the public Horizon service without a paid account. We have not measured customer adoption, time savings or performance with a real payroll.

## What the tool checks

Payout Proof checks the payment reference, the sender, the recipient, the currency and the exact amount. If the spreadsheet specifies a memo, Payout Proof also checks the memo's type and value. Stellar distinguishes a numeric ID memo from a text memo even when the sender writes the same digits in both.

For a confirmed match, the reviewer puts an operation ID or a transaction hash in the spreadsheet. A transaction hash is the identifier of the whole transaction. When the reviewer supplies only a transaction hash, Payout Proof needs to read all operations in that transaction and find exactly one matching payment.

| Result | Meaning for the reviewer |
|---|---|
| **MATCHED** | Payout Proof found a successful payment that matches the row. |
| **MISMATCH** | Payout Proof found the referenced operation, but at least one payment detail differs from the row. |
| **CANDIDATE** | Payout Proof found a possible payment using the memo. The reviewer needs to confirm the payment reference in the organization's records. |
| **AMBIGUOUS** | Payout Proof found multiple possible payments, or multiple rows refer to the same payment. Payout Proof does not confirm those rows. |
| **FAILED_TX** | Stellar recorded the referenced transaction as failed. The reviewer should check whether another attempt succeeded. |
| **UNVERIFIED** | Payout Proof lacks enough evidence to confirm the row. The reviewer should obtain the missing records before deciding whether the recipient received the payment. |

Payout Proof supports XLM and Testnet USDC, the test version of a token representing US dollars. For USDC, Payout Proof checks the issuer against the documented Testnet account. Reviewers can also allow an explicitly identified non-USDC test asset in the terminal checker; the issuer and code must both match. A muxed account combines a shared Stellar account with an extra numerical ID, and the classic payment checker checks that ID. The additional CAP-84 tool checks the full W address in a recorded contract credit separately from classic payments. Our three original test awards use XLM; the new public Testnet witnesses are from third parties.

## For judges

The table lists what a judge can try for each scoring criterion and where a judge can inspect the corresponding code.

| Criterion | What you can try | Where to verify the implementation |
|---|---|---|
| Working product (30) | Check our example CSV against live Testnet, download the report, and inspect the independent public evidence. | [Audit program](account-audit/account_audit.py), [live command](#check-the-evidence) |
| Innovation (25) | Compare ledgers A and B, then inspect issuer and recipient identity and change a reference in a copy of the records. | [Saved demonstration](judge-v5/README.md), [audit tests](account-audit/test_account_audit.py) |
| Market fit (25) | Upload the SDP-format example and download a report for another reviewer. | [Supported CSV formats](account-audit/README.md#supported-csv), [example report](docs/witness/receipt.json) |
| Code quality (20) | Run the offline tests with Python 3.9+ and Node.js 18+. | [Offline test command](ci/offline_checks.py), [GitHub Actions workflow](.github/workflows/offline.yml) |

## Tests and reproducibility

Install Node.js 18 or later, then run the following command from the repository's top folder. Node.js runs the JavaScript tests. The tests do not need an internet connection.

    python3 -B ci/offline_checks.py

The command runs 14 groups of checks on CSV parsing, exact amounts, memo types, payment references, history limits, duplicate references, failed transactions and exported reports. The final line should read `PASS: 14 offline commands` followed by the number of local links checked in this README. The included GitHub Actions workflow is configured to run the same checks when developers push or open pull requests. This private release has only been tested locally; its workflow has not been run on GitHub.

To automate a review of your own CSV, run the terminal version described in the [audit guide](account-audit/README.md). The terminal version returns exit code 0 when every row matches, exit code 1 when at least one row needs review, and exit code 2 when Payout Proof cannot read the input or any history page.

In our benchmark, Payout Proof parsed and checked invented spreadsheets of 1,000 and 5,000 rows. The [benchmark program](account-audit/benchmark.py) repeated each check five times and compared every result with the expected result. In the [recorded benchmark](account-audit/benchmark-synthetic.json), the median times were 37.38 milliseconds and 190.07 milliseconds. The benchmark does not include the time needed to request data over the network.

The [current narrated demo record](docs/demo/VIDEO_QA.json), [29-second recording metadata](docs/witness/capture.json), [presentation edit record](docs/judge-media-polish.json), [60-second recording metadata](docs/demo/record.json) and [live browser checks](account-audit/browser-live-evidence.json) document earlier tests. The [screenshot record](docs/judge-desk-full.json) documents the screenshot at the top of this page.

## Project files and limits

- [account-audit](account-audit/README.md) contains the main spreadsheet checker, local web server, example files and tests.
- [judge-v5](judge-v5/README.md) contains the saved demonstration, invented test cases, report checker and earlier recordings.
- The earlier directories contain original files that the current version and its tests still use. Keep the entire download together.
- [Original verification record](release-verification.json) records the file hashes of an older release.

Payout Proof checks direct payments on Testnet and limits how much account history it reads. Payout Proof does not support real-money transactions, payments that convert between currencies, or general Soroban smart contract event reconciliation. The separate CAP-84 route check covers a particular supported contract-credit effect and does not establish a complete payout. Payout Proof cannot send or retry a payment. If Horizon returns no matching record, Payout Proof leaves the row unverified.

We recorded our demonstration list after sending the test payments. The list therefore does not prove that anyone approved the payments in advance. Before sharing a report, check whether the report reveals account addresses or other identifiers that your organization considers private.

[MIT License](LICENSE). Copyright (c) 2026 Inunanba One.
