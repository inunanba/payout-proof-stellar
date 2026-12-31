# One minute: before anyone resends a prize

[Watch](payout-proof.mp4) · [Captions](captions.vtt) · [Exact CLI stdout/stderr](cli-transcript.txt)

00:00 — The archived observation window ends before the third prize. Move the cutoff: the original receipt is visible.
00:11 — The fixed browser test attempts a current read; the recorded cloud browser truthfully returns UNVERIFIED.
00:15 — The separate native Python command succeeded. On screen: verbatim lines from its recorded output, presented as a transcript. Same three team Testnet operations; not new transfers or bank credit.
00:27 — A fictional batch totals 60/60. Changing a reference and typed memo in the simulation moves it from 10/12 to 12/12 with the same total.
00:39 — Four evidence views; what happens when a page goes missing?
00:47 — Change a disposable amount by one stroop. Export the discrepancy, not another payment.

The browser footage is from actual interaction with this edition. The separate 12-second insert displays selected lines from the live CLI run, not a filmed browser result. Timings are edited for viewing, not a performance benchmark. Captured browser actions and original UI source pins: [browser capture provenance](ui-capture.json). That file's video hash identifies the 48-second source cut **before** the CLI insert; [final media record](record.json) identifies the delivered 60-second film.

## Why the browser and the CLI can disagree on availability

Two direct HTTPS requests in sandboxed Chromium 159.0.8154.112 ended with ERR_EMPTY_RESPONSE. With this workspace's configured proxy they ended with ERR_CERT_AUTHORITY_INVALID, before a usable response body. A separately verified system-TLS GET to ledger 6383543 returned HTTP 200 and reflected the supplied loopback Origin in Access-Control-Allow-Origin. The tests locate the failure in this browser's outbound route/trust; they do not establish a universal CORS failure, imply Horizon is down, or identify a certificate missing on every machine.

The CLI's independent read of six closed ledgers and 362 operations passed at both cutoffs. It is a broader coverage check, not a substitute browser badge. If a browser shows UNVERIFIED, leave it that way, run the one-command native check, and compare the records. Never bypass certificate validation, add a permissive proxy or resend based on a failed read.

The source trial uses a fixed Testnet archive, not real assets. No private key, wallet, upload, account creation, or transaction was used during this recording.
