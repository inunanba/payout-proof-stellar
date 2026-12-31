"""Offline judge replay. Run from the repository root: python3 -B review_stellar.py"""
import hashlib, json, os, subprocess, sys
from pathlib import Path
DIR = Path(__file__).resolve().parent
FILES = {
  "README.md": "39afd3da1321748960e6ffda0614a1a0f3425a1ece56520103809ef876975822",
  "VALIDATION.md": "8c03f262d96ce9f76388296c3c7c5aa1f54c3ba1b625b646be470f2e69a21de1",
  "fixtures/as-of-4102.json": "1d41d888894183530cf867bbde439185e173212625569ea9b6b109abe8018ac1",
  "fixtures/as-of-4103.json": "f8dbcc904d43552166424480e4f38b5bf9bdf9509fcc2147122a51ca10049e63",
  "fixtures/batch.json": "2faa5cb0b536de881f434fbc90fa67388ee0f0adcbf5d77c08692c09614a7949",
  "fixtures/journal.json": "374699176f0d10757da92c572fc1e810ed3dde2ca52edb03d0cf185a4f684337",
  "fixtures/prizes.csv": "6cb9aaa44160d5aecdfbf6ee98e24d0e62a76d23ce5865f916a55ad546249abb",
  "payout_proof.py": "09caede70c531dc1373439848d55bcf6e3ae1ff7611e91b6153663a5a9382943",
  "test_payout_proof.py": "8bc264226f1f3ec7638ec6043947a4700eafa2ff20b709c3ad0931f40d6f063b"
}
ARCHIVE = "8339af04930f2840f9fef3a8adb7899c984c4c9d3a3a328c59afc3dc2ba6efde"
def need(cond, message):
    if not cond: raise ValueError(message)
def review(base, raw, *, run=subprocess.run):
    need(hashlib.sha256(raw).hexdigest() == ARCHIVE, "archive is not the frozen evidence")
    archive = json.loads(raw)
    for rel, digest in FILES.items():
        need(hashlib.sha256((base / rel).read_bytes()).hexdigest() == digest, "changed or missing: " + rel)
    need(archive["status"] == "COMPLETE_FOR_THIS_LEDGER" and all(x is True for x in archive["checks"].values()), "incomplete recorded checks")
    need(archive["ledger"] == 6271699 and archive["operations_asc"] == archive["operations_desc"] == 30 and archive["transactions"] == 29, "unexpected scope")
    for label, count in (("asc_pages",30),("desc_pages",30),("transaction_pages",29)):
        pages=archive[label]
        need(pages and pages[-1]["count"] == 0 and all(p["count"] > 0 for p in pages[:-1]) and sum(p["count"] for p in pages) == count, "incomplete archived page sequence: "+label)
    env={**os.environ, "PYTHONDONTWRITEBYTECODE":"1"}
    run([sys.executable,"-B","-m","unittest","-q","test_payout_proof"],cwd=base,check=True,env=env,timeout=45)
    run([sys.executable,"-B","payout_proof.py","demo"],cwd=base,check=True,env=env,timeout=45)
    print("ARCHIVED TESTNET EXAMPLE ONLY: ledger 6271699; 30 operations; 29 transactions (27 successful, 2 failed).")
    print("No fresh Horizon read, team-owned transfer, real award, or bank credit was verified by this replay.")
def main():
    try:
        if len(sys.argv)==1:
            base=DIR/"payout-proof-offline-v1"
            raw=(DIR/"ledger-6271699-readonly"/"RESULT.json").read_bytes()
        elif len(sys.argv)==3 and sys.argv[2]=="-":
            base=Path(sys.argv[1]); raw=sys.stdin.buffer.read(100001)
        else: raise ValueError("usage: python3 -B review_stellar.py [offline-directory -]")
        review(base,raw)
    except (OSError, ValueError, KeyError, subprocess.SubprocessError) as exc:
        print("REVIEW NOT VERIFIED:",str(exc),file=sys.stderr);return 2
    return 0
if __name__=="__main__":sys.exit(main())