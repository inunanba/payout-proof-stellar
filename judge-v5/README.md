# Payout Proof — Was every prize paid?

**For a prize organizer about to send the batch again because one winner seems to be missing.** Start with the promised line, its original receipt binding and the evidence window. A balanced total is not enough. A missing observation is not an instruction to resend.

**[Open the judge desk](index.html) · [Watch the 48-second demo](demo/payout-proof-demo.mp4) · [English captions](demo/captions.vtt) · [Eight-frame storyboard](demo/storyboard.webp) · [Desktop](screenshots/1280-entry.webp) · [Phone layout](screenshots/390-entry.webp)**

### 30 seconds: move the cutoff, then try to fool the desk

1. **[Real team archive](index.html#trailTitle).** A shows two of three recorded testnet payments. Switch to B: the third enters the window. The first two each sent 5 test XLM to the same account, but have different typed transaction memos. Nothing was sent a second time.
2. **[Tamper lab](tamper.html).** Change a memo type on an isolated copy of one recorded payment. Does the amount-only lens notice? Compare what each of the four lenses can actually support. The original public record is untouched.
3. **[Fictional puzzle](puzzle.html).** 60 XLM promised and 60 observed, but only 10/12 prize references match. Investigate the specific exceptions, not the entire batch.

### 3 minutes: make and independently replay a report

| Step | Do this | What you should see |
|---|---|---|
| 1. [Real receipts](index.html#trailTitle) | Toggle A/B and inspect a linked operation. Optionally press **Recheck with Horizon**. | The *archive* count changes from 2/3 to 3/3. The separate live badge stays unchecked until clicked, then shows only what the new read established. |
| 2. [Changed copy](tamper.html) | Try a memo type, one stroop, swapped destination, parent binding, or earlier cutoff; restore original. | A per-line verdict and reason plus four lens interpretations. No chain or archive writes. |
| 3. [Repair a fictional prize](puzzle.html#counterfactual) | Change the last observed reference to **7012**, memo **AWARD/12**, then **Apply**. Uncheck complete coverage. | 10/12 → 12/12 while 60/60 stays unchanged; incomplete evidence withholds the batch verdict. |
| 4. [Four lenses](lenses.html) | Pick the incomplete-page or typed-memo fixture. | A batch total, success list, memo string and operation-bound verification lose different information. These are teaching scenarios, not more real payments. |
| 5. [Your CSV × archive](csv.html) | At B, add one stroop to DEMO-01, compare, inspect the planned/observed values, then export. | The actual linked operation differs by 0.0000001 XLM. This page only knows the three team bindings. An unfamiliar ID is not guessed. |
| 6. [Your inputs](observations.html) | Load the separate four-line fictional fixture; compare a plan **and** normalized observations. Save the two inputs and checked report; reload/open the report and verify it. | One each of MATCHED, MISMATCH, NOT_OBSERVED and UNVERIFIED. A second reviewer can recompute all rows and compare all fields and the digest locally using the command below. |

Open the downloaded `index.html` in a modern browser. Keep the six HTML files together. GitHub source preview is not a running application. No installation, account, wallet, external font, analytics or customer data is needed. If a browser doesn't support local HTML/Web Crypto, serve the folder locally (from its parent): `python3 -m http.server 8000 --bind 127.0.0.1`, then open `http://127.0.0.1:8000/judge-v5/`. Loopback means **this computer**, not a public site.

## Exactly what the evidence means

- **Three recorded team Testnet payments:** a post-execution manifest, journal and retained bounded account-history evidence. Not before-payment approval; test XLM has no cash value. A ends at ledger 6,383,541; B at 6,383,543. Both start *after* 6,383,537.
- **Fresh point check, never silent:** Only the explicitly pressed button on the real desk sends GETs to fixed public Stellar Testnet Horizon addresses. A successful run checks network, six ledger identities, three parent transactions and three linked payment operations; the upper anchor is reread (14 fixed reads total). It does not repeat a paginated account census, establish nonpayment, or verify unrelated transfers. Failures, altered fields, timeouts and retention/reset are **UNVERIFIED**. The top live badge and detail panel reset when a new check starts or when the page reloads; archive counts remain explicitly historical. UTC and scope remain inspectable on success. No credentials, queries derived from user input, new transaction, signature or submission.
- **Teaching lanes:** The tamper lab uses only a disposable copy; the 12-prize editor and the lens scenarios are fictional. Only the first page has network permission. All six pages use hash-pinned scripts/styles, forbid framing resources and forms, and avoid code evaluation.
- **Locally supplied plan + observations:** raw UTF-8 retained for unchanged file imports, including CRLF/BOM. Only ordinary Testnet native-XLM payments, supported memo types, one declared account and a bounded window are accepted. No ledger scan. Reconciliation is relative to the supplied journal/coverage and cannot authenticate the inputs or guarantee the provider really returned all the data. **NOT_OBSERVED** means “not found in these supplied bounds,” not “unpaid.” Reports and records can contain raw addresses/memos: review before sharing.

### Independent replay, without this UI

Node 18+ (built-in modules, no package install). These commands read files locally:

```sh
# Recompute and check the bundled fixture; altered or malformed reports fail.
node verify_report.cjs fixtures/fictional-plan.csv fixtures/fictional-observations.json fixtures/fictional-report.json

# For the three files saved from the “Your inputs” page:
node verify_report.cjs expected.csv observations.json exception-report.json
```

The command is independent of the browser and the exported report, **not a second implementation of the evaluator**. Python differential tests separately check shared semantics. See [local observation format, shape and supported scope](fixtures/OBSERVATION_FORMAT.md) and [fictional observations](fixtures/fictional-observations.json). Each plan line needs an independently retained prior locator; do not fabricate one from a matching amount. A report digest can expose changed bytes but cannot authenticate an author. The “Team CSV” page retains the older archive-specific exception export and fictional approval receipt; those are separate formats from the dual-input CLI report.

## Scope, quality and what remains unproven

| Judging lens | Demonstrable improvement over v4 | Not established |
|---|---|---|
| Working product | An organizer can compare a different, locally supplied plan **and** observation window, inspect the exceptions, export and independently rerun a saved report; v4’s CSV used only the team’s three bindings. | No hosted deployment, production custody integration or mainnet compatibility. |
| Innovation | Five controlled changes to original receipt copies illustrate when the same total or memo text is misleading. Reset the copy and verify the originals remain unchanged. | No claim to invent reconciliation or outperform every explorer/SDP. |
| Market fit | A prize organizer gets one next action per discrepancy: inspect an individual journaled receipt instead of resending a full batch. | No measured adoption, time saved, loss avoided or organizer endorsement. |
| Code quality | Pinned single-file pages, strict local parsing, bounded explicit GETs, deterministic reports and tests distinguish network, archive, fiction and user declarations. | Passing fixtures cannot establish human usability, whole-network coverage, or unexplored browser compatibility. |

See [exact-version UI checks and status](ui-validation.json). Device-size checks are Chromium viewport checks, **not an iPhone/Safari test**. The desktop and phone layouts are captured from the pages, not mockups. The film and its public-read outcome are documented in [capture evidence](demo/capture-evidence.json). There is no guaranteed live verdict: browser/proxy policy, server availability, reset and retention may change the result. A different environment's earlier success is not evidence of a current match here.

### Rebuild and regression checks

Keep v5 next to the unchanged v4 and team-evidence directories (or pass their parent as `--baseline`). v4 page inputs are content-pinned; v1–4 are not overwritten.

```sh
python3 -B build_v5.py
node test_obs_engine.cjs
node test_tamper.cjs
python3 -B test_obs_parity.py /path/to/stellar-full-orbit
python3 -B test_obs_archive.py /path/to/stellar-full-orbit
python3 -B test_tamper_parity.py
# Optional Playwright + sandboxed Chromium already installed:
python3 -B test_v5_browser.py --chromium /path/to/chromium --screens screenshots --evidence ui-validation.json
# Append --live to deliberately make the fixed public Testnet point check.
```

No public deploy, prize submission, economic transaction or sponsor score is implied by this build.

### Root repeat and final package
The root independently ran all historic suites (133 old tests, 256 prior seeded cases, v4 live 49 tests, CSV 16 scenario groups and 260 cases/780 row results), plus v5 55 observation checks, 14 original-Python differential cases, two archive checkpoints, 17 selectable tamper combinations and re-verification of the exported fixture via CLI. The six fixed pages were rebuilt, then tested through file and loopback origins at 1280 and 390 widths: 28 groups per origin/width, 112 in all. Controlled browser replay confirmed the new sticky badge invalidates during a second check and after reload; actual button remained UNVERIFIED on this cloud browser. [Independent repeat log](root-ui-validation.json). No Firefox, WebKit or Edge installation was available; no iOS/Safari evidence. The eight captioned storyboards and 48-second MP4 are from edited actual browser interactions on the frozen page hashes; [video verification](demo/decoded-qa.json). The source and video never imply a fresh browser match when the fixed GET failed. Lossless WebP screenshot files in this directory derive from the exact-version root run.

### Distribution note
The earlier screenshots, video and UI logs retain the page hashes of their recorded sessions. The release only neutralizes timing attribution on the fictional puzzle; all executable script bodies and five other pages remain unchanged. See [release verification](../release-verification.json) for the current source rebuild and fresh checks.
