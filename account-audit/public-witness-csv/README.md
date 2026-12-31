# Public Testnet CSV examples

These are prepared spreadsheet rows drawn from the public records of other participants. They are not our payments, original approval records or cash. Each case is separate; do not combine variants of the same operation into one list.

The pinned reproduction reads the specified operation and its parent transaction, and runs the same payment comparison engine. It is the most convenient way to recheck all cases:

    python3 -B account-audit/live_witnesses.py

To try an individual CSV using the ordinary local audit page, open the file from this directory, enter its sender account below, and choose Check Testnet. The ordinary account-history scan is bounded; if the exact operation is outside the history it reads, it correctly leaves the row unverified.

The expected test token in TOKEN-01 can be allowed only in the terminal with an explicit code and issuer. The classic CSV editor is not the CAP-84 contract-credit tool; use the additional evidence page or pinned reproduction for that case.

| Case | Public sender | Expected verdict from pinned read |
|---|---|---|
| [USDC-01](USDC-01.csv) | `GCNY72J2XWJKNS2U776BXK2MYRO5Z6FCTGVPYXCBHFJCHAPRBAYPGAAL` | MATCHED |
| [FAIL-01](FAIL-01.csv) | `GAYF33NNNMI2Z6VNRFXQ64D4E4SF77PM46NW3ZUZEEU5X7FCHAZCMHKU` | FAILED_TX |
| [MUX-01](MUX-01.csv) | `GBBWXIK6RYUFQ4RBPUK2R3EOJILWD3TXABFDUPGMOSU27TLKC2EFH6I4` | MISMATCH |
| [MUX-02](MUX-02.csv) | `GBBWXIK6RYUFQ4RBPUK2R3EOJILWD3TXABFDUPGMOSU27TLKC2EFH6I4` | MISMATCH |
| [TOKEN-01](TOKEN-01.csv) | `GAMWABVYUTLPP4YUWBYYX6DDQRQU72SHCWCARQP2MCP2A5D4HME3GUHJ` | MATCHED |
| [TOKEN-02](TOKEN-02.csv) | `GAMWABVYUTLPP4YUWBYYX6DDQRQU72SHCWCARQP2MCP2A5D4HME3GUHJ` | UNVERIFIED |

[Additional evidence desk](../evidence.html) | [Full input manifest](../public-testnet-witnesses.json) | [Observed readback](../public-testnet-readback.json)
