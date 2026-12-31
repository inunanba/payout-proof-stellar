# Payout Proof — Was every prize paid?

**For prize organizers whose batch total looks right but who need to know which individual prize, if any, needs investigation.** [Open the judge desk](index.html) from a downloaded folder containing the four HTML pages. No wallet, login, installation, API key, signature or new test payment. A GitHub source preview is not an interactive application.

![The real testnet desk on desktop, showing two of three bound payments before the cutoff](screenshots/1280-entry.webp)

## Try it in 30 seconds

1. **Read the three real receipts.** At A (ledger 6,383,541), two of three team testnet operations are in the recorded window. Click **B** (6,383,543): all three are visible. DEMO-01 and DEMO-02 both sent 5 XLM to the same account, but their transaction memos have different types. DEMO-03 has no memo. Each row links directly to its public transaction. This as-executed historical list was not a before-payment approval. Test XLM has no cash value.
2. **[Find the missing prize](puzzle.html).** This separate, disconnected editor is entirely fictional. The same 60 XLM was planned and observed, but only **10/12** exact prize references match. Change the last observed reference to **7012** and its memo to **AWARD/12**. Apply: **12/12**, still 60. Uncheck “All evidence pages present”: no verdict. Do not rerun the batch.
3. **[Compare four lenses](lenses.html).** Choose partial pages, text vs. numeric ID, same receiver/amount with no memo, a failed parent, or the equal-total puzzle. See which facts an amount, success list, memo string and operation-bound check each preserve or lose. These five counterexamples are teaching fixtures, not additional on-chain payments.
4. **[Try your own CSV](csv.html).** The sample matches all three references at B. Change DEMO-01’s amount or memo, compare, inspect the expected/archived differences and export the exception report. Bring an unfamiliar line ID to see a withheld verdict instead of a guessed match. The CSV page cannot connect to any network, even when you previously used the live button on the real page.

[Phone view](screenshots/390-entry.webp) · [Editable puzzle](screenshots/1280-puzzle.webp) · [Phone CSV](screenshots/390-csv.webp) · [Lens comparison](screenshots/1280-lenses.webp)

## Opening or reproducing

Open `judge-v4/index.html` directly. If the browser cannot open local HTML or Web Crypto is unavailable, serve the local project from the **stellar-full-orbit** directory, using only the loopback interface:

```sh
python3 -m http.server 8000 --bind 127.0.0.1
```

Then visit **http://127.0.0.1:8000/judge-v4/**. This is just local file delivery; it does not forward requests, repair an inaccessible Horizon server or relax browser protections. In cloud/remote environments the URL refers to that computer, not the phone. To deterministically rebuild all four judge pages from their source, with older versions preserved:

```sh
python3 -B judge-v4/build_v4.py
```

### Live is an explicit, bounded action

**Recheck with Horizon** on the first page reads only fixed URLs at `https://horizon-testnet.stellar.org`, with read-only GETs, credentials omitted, no redirects, no form submission and no CSV data. It checks network identity; six pinned ledger identities, including a second read of the upper anchor; three parent transaction hashes/statuses/memos; and three direct native-XLM payment operations, their sender/recipient/amount and parent linkage. Fourteen reads on full success. It does **not** prove that there were no other operations or repeat a network census. The archived account-history view preserves the historical team's selected sender and bounded cutoffs. The older optional CLI `python3 -B review.py` separately reads the broader evidence; inspect its declared scope before interpreting a negative result.

A missing field, altered value, unsupported shape, timeout, rate limit, browser/network failure, retention loss or testnet reset yields **UNVERIFIED** with no current verdicts. The archived result remains explicitly archived and cannot silently substitute for the live result. A missing observation is not authorization to resend money.

### CSV input and portable records

- Header: `line_id,source,destination,asset,amount,memo_type,memo`. UTF-8, LF/CRLF, up to 64 KiB and 256 data rows. File selection preserves original bytes (including BOM/CRLF) until edited; pasting/editing uses the browser text field’s normalized line endings. The source fingerprint is for those actual bytes, not an economically normalized total.
- Only the three named receipt bindings in the team archive are available. **MATCHED** means a linked operation agrees with supported fields; **MISMATCH** discloses which differ. **NOT_OBSERVED** means a known journal reference falls after the selected cutoff; the reference may already be visible at B. **UNVERIFIED** includes no binding, repeated IDs, invalid fields, a different source, unsupported account/asset/memo, etc. A matching amount, address or memo cannot invent a missing journal binding. Structurally malformed files produce no row verdicts. The fictional editor’s **POSSIBLE_DUPLICATE** is not proof of a double payment.
- The downloadable exception JSON contains the source-file digest, cutoff and identity, independent record pins, summary, exceptions, and its own SHA-256 digest of canonical report content. It can contain supplied memo/address data. **Review the file before sharing it.** It neither authenticates an author nor proves the original CSV was approved or the archive complete outside its scope.
- Freeze a working CSV and export its demo receipt. On a fresh page, import the receipt, load the later CSV and compare its bytes. Different bytes → **CHANGED**, even when amounts look economically equivalent. Tampering without updating the internal checksum is rejected; anyone can manufacture a new self-consistent demo receipt. Its fictional reviewer identity and device timestamp are not authenticated. A real operation should retain reviewer authorization and trusted time independently *before* sending, and retain the eventual transaction plus operation for each line. The sample team's historical manifest cannot supply retroactive approval.

### Position and limits

An explorer helps inspect a particular transaction; an SDP export describes a disbursement workflow. This prototype adds a question to those tools: **does this exact journaled operation settle this exact expected line, within these bounds?** Incomplete evidence is not treated as nonpayment. No claim of superior market performance, originality of reconciliation as a whole, adoption, saved money/time, organizer evaluation or award score.

Transfer creation, signing, mainnet, identity, advance approval, arbitrary-account or arbitrary-ledger indexing, issued assets, muxed-account routing, path payments, claimable balances, and conversion or real funds are **out of scope**. Three known receipts are not a production payout system. The case selector uses invented narratives; the editable 12-row puzzle and independent rechecks cover the specific invariants described, not arbitrary payment engines. Native iOS Safari, human judge comprehension, organizer acceptance and field adoption have not been established.

[Stellar transaction structure and memo types](https://developers.stellar.org/docs/learn/fundamentals/transactions/operations-and-transactions) · [Horizon transaction object](https://developers.stellar.org/docs/data/apis/horizon/api-reference/resources/transactions/object).

## Construction and developer entry points

| Part | Responsibility |
|---|---|
| `index.html` / `real.in` / `live.js` | Saved team evidence, cutoffs, fixed public live point checks |
| `puzzle.html` | v3 fictional desk with scoped labels, refusal guidance, portable-receipt link; its evaluator does not access the network |
| `lenses.html` / `lenses.in` | Five fictional counterexamples, four named reading methods, resend hazard |
| `csv.html` / `csv.in` / `csv_engine.js` | Local browser CSV, reusable evaluator for this fixed archive, exception download, portable demo approval |
| `desk.css` / `build_v4.py` | Assemble portable pages; built page CSP hashes match actual scripts/styles. Only the real-evidence page permits programmatic communications to the fixed Testnet Horizon origin. |
| Original adjacent files | `team-proof-v1` supplies reference journal and archive; v1/v2/v3 and `review.py` stay unchanged. Removing this directory rolls back v4 alone. |

```js
// Node with Web Crypto (e.g. Node 22+).
const { evaluate, exampleCsv, exceptionReport, verifyExceptionReport } = require('./judge-v4/csv_engine.js');
(async () => {
  const assessment = await evaluate(exampleCsv, 'A');
  const artifact = await exceptionReport(assessment);
  console.log(assessment.summary, await verifyExceptionReport(artifact, assessment));
})();
```

CSV parsing and exact amount/typed-memo matching are shared with the new UI; no general-purpose chain parser is implied. The desktop and phone screens show the same evidence; the component works without third-party frontend libraries or external assets.

## Tests

From the **stellar-full-orbit** directory, re-run with an already-installed recent Node and Python:

```sh
node --test judge-v4/test_live.cjs judge-v4/test_csv.cjs
python3 -B judge-v4/test_csv_parity.py
python3 -B judge-v2/test_demo.py
python3 -B judge-v3/test_v3.py
python3 -B judge-v3/root_differential.py
(cd payout-proof-offline-v1 && python3 -B -m unittest -q test_payout_proof)
(cd team-proof-v1 && python3 -B -m unittest -q test_team_proof && node verify-replay.cjs Payout-Proof-Replay.html)
```

Optional, only with existing Python Playwright and sandbox-capable Chromium:

```sh
python3 -B judge-v4/test_ui.py --chromium /path/to/chromium --screens judge-v4/screenshots --live
python3 -B judge-v4/test_ui_origin.py --chromium /path/to/chromium --live
```

The first opens the actual distributed pages via `file://`, tests both viewport widths, downloads/imports actual JSONs and tries the live button only after an explicit click. The second starts a loopback-only HTTP server and distinguishes **controlled archive-backed fixtures** from **fresh public HTTPS**. A safe UNVERIFIED result is a successful fail-closed test, not a successful chain read. Use the validation record for actual outcomes. No mock is used to claim a live match.

## 48-second, caption-first demo plan

- **0–8 s:** “The treasurer sees two payments. Should she send the third again?” Show the real A window and typed memo labels.
- **8–15 s:** Switch to B. Expand DEMO-03’s exact operation and its transaction. “It was in the next ledger. No second payment.” The optional live button must be shown with its real status or labeled explicitly as archived.
- **15–27 s:** Enter the fictional puzzle; freeze frame on 60/60, 10/12, then repair #7013 and AWARD/12. The total does not move while the verdict changes.
- **27–35 s:** Choose “Partial page” or the two identical-looking memo values; compare the four lenses. “Unknown is not unpaid.”
- **35–48 s:** Import the sample team list, introduce a one-stroop discrepancy, export the exception; end on **Do not rerun the batch. Investigate the specific row.** Use captions, no face or recorded voice required. This is a storyboard, not a recorded demo.

## Validation snapshot, 23 December 2026 (JST)

- Rebuilt the four files, then tested the exact bytes recorded in [UI SHA-256 pins](ui-pins.sha256). Across 1280×900 and 390×844, sandboxed Chromium 158 completed **25 offline scenarios per width**, including real downloads, cross-page receipt import, a one-stroop mismatch, unfamiliar IDs, incomplete reads and changed byte detection. No page errors, page-level horizontal overflow or unexpected remote requests. [File-origin log](ui-file-validation.jsonl) · [Loopback-origin log](ui-origin-validation.jsonl). Mobile viewport emulation is not an iPhone test.
- On both widths and both `file://` and loopback origins, pressing the live button in this browser actually attempted the fixed Horizon HTTPS calls, but the network returned empty responses; it showed **UNVERIFIED** and left the archive intact. No browser TLS/CORS exception was granted. A separate configured-browser diagnostic also encountered a certificate trust error. A **positive fresh browser read was not verified here**. Separately, controlled browser responses exercised the complete 14-read success path and a wrong typed memo → UNVERIFIED. These positive fixtures are **not** fresh Horizon data.
- A **separate native Node check**, using standard TLS and the same exact reader, successfully re-read the 3 public testnet transactions and 3 operations (6 ledger identities, repeated upper boundary) at **06:34:26 JST**. [Scope, pins, runtime and reproduction](test_live_evidence.json). This proves neither browser reachability nor complete enumeration. Before public judging, repeat a live click from the exact intended judge URL on an independent normally configured browser and record its actual result. Do not disable certificate validation.
- [Regression exits](regressions.json): all zero. Original tests **31 + 27 + 7**; v2 **20**; v3 **48**; **256** independent seeded old-editor cases, zero differences. v4 live module **49** tests; new CSV module **16** scenario groups; **260** seeded manifest/cutoff variants yielded **780/780** matching row verdicts and operation references against the original Python verifier in its supported overlap. [CSV test methodology and deliberate differences](test_csv_notes.md). These are test measurements, not real payout/savings or a contest score.

### Independent root repeat
The four fixed HTML pins rebuilt byte-identically; the root repeated 49 live controls, 16 CSV groups, 260 parity cases and 25 real offline scenarios per viewport. The root's file-origin public clicks remained UNVERIFIED (empty response). The separate `test_browser_mock.py` exercises a fixture-backed 14-read success followed by a replaced upper ledger; both viewport widths withhold the new result and retain the archive. Those mock requests never reach Horizon. Lossless WebP screenshot copies in this bundle are from the root's exact-version run; image pixels are unchanged. 
