# Payout Proof · The reconciliation desk

**Open `judge-v3/index.html` in a current browser.** No server, login, wallet or keys. The 12-prize editor is entirely fictional. Opening the file never contacts Stellar. The historical replay is a neighboring local file; keep the original folder layout to follow its link.

## A 45-second judge walkthrough

1. The demonstration starts with 60 XLM planned and 60 observed, but only **10 of 12** exact matches. PRIZE-04 has a bound operation plus a distinct, unassigned operation with the same terms; PRIZE-12 has no operation at its expected reference. This is not a verdict that a person was never paid. **Do not resend the batch.**
2. With the last observation (#7013) selected, change its reference to **7012** and memo to **AWARD/12**. Press **Apply & compare**. Total remains 60, exact matches become 12. Change its receiver to B, or amount to 5.0000001, and the row explains the exact mismatch. Add, remove or edit any observation; changing the same total cannot hide the row evidence. An added observation receives an unused fictional reference. The reference chooses a synthetic transaction-hash / operation-ID pair; expanding **Selected evidence identity** shows both the hash and destination.
3. Uncheck **All evidence pages present**: even apparently exact rows lose their verdict. Reset at any time. No edits leave the tab.
4. **Freeze a plan:** freeze the original CSV, then compare the later copy. Change the first amount to 6.0000000 and compare again. The original fingerprint stays unchanged; the edited copy fails. Restoring the exact original bytes restores the byte match. The local clock and retained receipt teach sequence only, not authenticated approval, identity or trustworthy time. In a real process, record reviewer authorization and timestamp independently before payment; never validate a later edit by computing a replacement “approved” hash from the edit.
5. **Recorded evidence** explains the separate three-transfer team archive (A: 2/3; B: 3/3); the v2 local link opens the unchanged replay. The historical manifest is **as executed**, not a before-payment approval. Test XLM is not real payout revenue. The optional original read-only live path is `python3 -B review.py`, previously 9 seconds and 156 seconds in two environments. No timing guarantee; outage is unverified. v3 introduces no additional live reads, payments or accounts.

## Where the calculations come from

`build.py` imports the original v2 `fixture()` and unchanged Python `payout_proof.py`. Fixed input pin: `35c47f6cdc7567af8d49edc53e572ab4178de4a0dd3df4d6e48adab6f1cedc0d` (normalized plan + batch). The local approval lab separately uses browser Web Crypto SHA-256 **over CSV bytes**. These two kinds of digests are not interchangeable.

The standalone page does not ship a Python runtime or pretend to call it on each click. Its small JS evaluator implements the matching rules for **this restricted fixture**. Source, asset (native XLM), operation type, successful status, typed text memo, approved plan and receipt journal are fixed. The editor permits native amounts with up to 7 decimal places (exact BigInt arithmetic), two valid destination accounts, 100 fictional reference pairs, printable ASCII memo text up to 28 bytes, bounded complete/incomplete snapshots. Editing a reference switches the observation to the chosen fictional hash+operation; the mapping is deterministic and not an assertion about any real ledger. All row decisions refer only to the selected synthetic window. Scope is not arbitrary Horizon JSON, mainnet, bank receipt, real adoption or measured organizational savings. Browser lacking Web Crypto withholds approval-lab matches.

The differential test reconstructs the edited snapshots for the original Python verifier and compares the browser engine's batch status, every row verdict and mismatch field, number matched and unassigned successes across 42 input cases. It also checks absence of verdicts after malformed inputs or incomplete reads. Separate checks cover deterministic build, unchanged v2 fingerprint, file format pin, raw/canonical distinction, network surface, and genuine Python refusal of a post-approval edit. These are controlled examples, not a general equivalence proof.

## Reproduce (from stellar-full-orbit)

```sh
python3 -B judge-v3/build.py
python3 -B judge-v3/test_v3.py
python3 -B judge-v2/test_demo.py
(cd payout-proof-offline-v1 && python3 -B -m unittest -q test_payout_proof)
(cd team-proof-v1 && python3 -B -m unittest -q test_team_proof && node verify-replay.cjs Payout-Proof-Replay.html)
```

Use a current Node for offline differential tests. If Playwright and a compatible Chromium are **already installed**, optional:
```sh
python3 -B judge-v3/verify_browser.py --chromium /absolute/path/to/chromium --screens /tmp/payout-proof-screens
```
The optional script opens the actual file in sandboxed Chromium at 1280×900 and 390×844, exercises 21 scenarios at each width and checks errors, horizontal overflow, and absence of remote requests. No browser download or dependency installation is needed to simply open the workbench. These are not an iPhone/Safari, assistive-technology or first-time human field test. Existing v2, original verifier and historical artifacts remain unchanged; reverting the new directory removes this experiment alone.
