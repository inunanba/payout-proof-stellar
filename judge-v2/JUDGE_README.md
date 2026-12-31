# Payout Proof · Check the payment, not just the total

**A contest organizer must be able to answer one question:** “Which prize payment was mine?” Even a balanced total cannot prove that every distinct prize was paid. Payout Proof checks each intended row against an observed operation and its typed memo. It also distinguishes a genuinely missing record from an incomplete read. That changes the operator's next action: investigate a discrepancy or re-read evidence, not pay again automatically.

## Start here: three separate forms of evidence

1. **Instant offline comparison (v2).** Open `index.html` locally. The larger exercise uses explicitly fictional prize rows. Its matching totals are intentionally misleading. Inspect the row-level comparison, then change the evidence condition to distinguish a reused operation, an absent operation and a partial read. No Stellar request is made and none of these fictional rows was paid.
2. **Recorded testnet replay (v1).** Open `../team-proof-v1/Payout-Proof-Replay.html`. These three recorded team testnet transactions are separate from the simulated exercise: at observation A only two match, and at B all three match. The historical display is not a new network read.
3. **Actual live recheck (v1, unchanged).** From the parent `stellar-full-orbit` directory run `python3 -B review.py`. It verifies archived and regression evidence first, then performs a new fixed-host public GET-only Testnet census. No credentials or transactions. The December 22, 2026 team observed roughly **156 seconds on a cloud workstation** and **9 seconds on a second workstation** for complete runs of the same candidate; these are observations, not a speed guarantee. Allow the existing 180-second read budget plus offline checks. A timeout or incomplete result produces UNVERIFIED; neither cache nor the quick visual replay is substituted for the live coverage.

The original live code retains both directions of pagination through an empty tail, linked contiguous ledgers, operation/transaction totals, parent transaction checks, and typed memo/operation lineage. If the network resets or historical coverage cannot be reproduced, the archived replay remains available only as historical evidence; a new live conclusion must remain unverified.

## How a real organizer establishes intent *before* a payout

The organizer prepares an exact CSV of prize IDs, destination, asset, integer base-unit amount (or exact seven-decimal native XLM amount in this demo), and explicitly typed memo. They review and freeze the **actual bytes** before broadcast; e.g. run `sha256sum manifest.csv` locally. This is a raw-file integrity digest. The separate v1 offline core also computes a versioned canonical batch digest via `python3 -B payout_proof.py review` (the command outputs a candidate, **not** an approval). The team testnet adapter pins the raw as-executed CSV. These pins serve different purposes and are not interchangeable. Keep the relevant digest, batch ID, authorized approver and time in an independent approval record the payout operator cannot silently overwrite; retain the frozen bytes and any approved revision. The approval record should be separately authenticated by the organizer's existing access controls. A hash is a change detector, not proof of identity, authorization or timestamp by itself.

After the operator pays, keep its transaction/operation journal separately. Fetch the closed ledger window, verify coverage, and reconcile the approved manifest against observed operations. A missing row in a complete window is not permission to pay: double-check the intended recipient, other authorized payment windows and organizer records. A missing page or unavailable source means the check is incomplete, not that anyone was unpaid. Re-read and resolve discrepancies before any independent authorized payment decision.

**What this submission actually proves:** the three-team-record demonstration uses an *as-executed* manifest, not independently timestamped pre-transfer approval. v2 is a controlled simulated exercise with no transfer side effect. We do not claim the demonstration establishes prior approval, off-chain balance credit, legal ownership, real-world time savings, adoption, or improved production security over competitors. No real money is moved by either viewer or verifier.

## Why a judge should care

A CSV export or payment explorer remains useful; this is a narrower second check. The compelling difference isn't another payment dashboard. It's being able to show why totals alone cannot identify a missing prize, and why a failed read must not trigger a second payout. Traceable row-level provenance and explicit uncertainty make the next step intelligible. The project is read-only and intentionally never initiates or recommends an automatic transfer.

To reproduce the offline viewer from its template and both unchanged v1 verifiers, run `python3 -B judge-v2/build_demo.py` from the parent directory, then `python3 -B judge-v2/test_demo.py`. These commands do not contact Testnet.

For reproducibility and exact prior testnet records, see `../README.md`. The three existing public testnet references are unchanged, and the v2 simulated example must never be counted as a fourth recorded payment.
