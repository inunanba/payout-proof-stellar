# A prize that looks unpaid · 48-second judge walkthrough

**Play [the captioned screen recording](payout-proof-demo.mp4)** · [Eight-frame storyboard](storyboard.webp) · [English captions](captions.vtt) · [Actual exported demo exception](sample-exception.json) · [Capture evidence](capture-evidence.json) · [Decoded-video verification](decoded-qa.json)

An organizer is deciding whether to resend a prize. This walkthrough follows one real archived **Stellar testnet** batch, then a separate fictional puzzle, then a changed local CSV. No real prize payment, signing, public upload, or re-sending is shown. There is no narration.

| Time | Try this in the judge pages | Why it matters |
|---|---|---|
| 00:00–00:08 | Real archive, cutoff A: only two of three bound operations are inside the window. | A missing observation is not evidence that someone is owed another payment. |
| 00:08–00:15 | Choose B: 3/3. Click the optional Horizon recheck and read the actual live status. | Moving the cutoff reveals the original third operation. An unavailable live read is **UNVERIFIED**; the archive is still available, not silently used as a live result. |
| 00:15–00:27 | In the **fictional** puzzle, edit observation 7013 → 7012 and its text memo to AWARD/12. Apply the edit. | The total stays 60/60 XLM, but exact agreement changes from 10/12 to 12/12. This is a counterfactual edit, not an edit to the ledger. |
| 00:27–00:35 | Switch from **Same total** to **Partial page** in Four lenses. | Total, success list, and memo alone do not prove the link between every promise and a transaction. An incomplete read warrants no payment decision. |
| 00:35–00:48 | In the team CSV example on cutoff B, change DEMO-01 by one stroop, compare, inspect differing fields, and export the exception. | The original observation was 5.0000000, not the edited 5.0000001. Export contains one exception, not three payouts. Investigate; **do not rerun the batch**. |

**How it was made:** the actual locally hosted judge pages were operated in Chromium; mouse and keyboard actions, scrolling, results and a genuine JSON file download were captured. The cursor, captions and timing of reading holds are editorial. No live responses were substituted. The recorded UI version, attempted fixed GET paths, returned display text, local export filename/hash and action timeline are in the capture evidence. Runtime behavior and network reachability can differ on replay.

**Reproduce** from the judge-v5 directory, using an installed sandbox-capable Chromium, Python Playwright + Pillow + DejaVu Sans fonts and FFmpeg/FFprobe with libx264. A live request to the public Stellar testnet can be made only during the explicit on-camera recheck. Reproduction never needs credentials, a wallet, or a write API.

```sh
python3 demo/record_demo.py --chromium /path/to/chromium
python3 demo/verify_demo.py
```

Verification decodes every frame, checks the archived source pins, inspects nonblank frames and verifies the action/export record. The storyboard stills were decoded from the final MP4, not drawn separately. All materials are for review; no external submission has been made by this recording.
