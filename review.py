#!/usr/bin/env python3
"""Read-only judge replay: standalone source tree."""
import datetime
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parent
ADAPTER = ROOT/'team-proof-v1'
sys.path.insert(0,str(ADAPTER))
import team_proof
import review_stellar


def main():
    if len(sys.argv)!=1:
        print('Usage: python3 -B review.py');return 2
    try:
        # Classify a changed as-executed manifest even when the regression suite uses that fixture.
        rows, journal = team_proof.read_inputs((ADAPTER/'as-executed-v1.csv').read_bytes(),(ADAPTER/'journal.json').read_bytes())
        print('STAGE A | offline examples and regression suite; not live team evidence',flush=True)
        review_stellar.review(ROOT/'payout-proof-offline-v1',
                              (ROOT/'ledger-6271699-readonly'/'RESULT.json').read_bytes())
        subprocess.run([sys.executable,'-B','-m','unittest','-q','test_team_proof'],
                       cwd=ADAPTER,env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1'},check=True,timeout=45)
        old = team_proof.archived(rows, journal, (ADAPTER/'archived-team.json').read_bytes())
        print('ARCHIVED TEAM TESTNET (NOT LIVE): '+', '.join(f"{k}: {sum(s=='MATCH' for _,s in v)}/3" for k,v in old.items()))
        print('STAGE B | NEW live GET-only team TESTNET recheck | '+
              datetime.datetime.now(datetime.timezone.utc).isoformat(timespec='seconds'),flush=True)
        team_proof.run()
    except team_proof.ExceptionFound as exc:
        print('EXCEPTION:',exc,'| Compare frozen records; never send automatically.',file=sys.stderr);return 1
    except (team_proof.Unverified,OSError,ValueError,KeyError,TypeError,AttributeError,IndexError,subprocess.SubprocessError) as exc:
        print('UNVERIFIED:',exc,'| Keep status open. Retry read; do not mark unpaid or resend.',file=sys.stderr);return 2
    return 0


if __name__=='__main__':
    sys.exit(main())
