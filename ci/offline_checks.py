"""Run the local checks used by the included CI template. No installs, keys, or Horizon reads."""
import os, re, subprocess, sys
from pathlib import Path
root=Path(__file__).resolve().parent.parent
py=[sys.executable,'-B']
runs=[('.',py+['ci/check_judge_entry.py']),('.',py+['account-audit/live_witnesses.py','--recorded']),('account-audit',py+['-m','unittest','discover','-p','test_*.py']),('.', py+['review_stellar.py']),
 ('team-proof-v1', py+['-m','unittest','-q','test_team_proof']),
 ('team-proof-v1',['node','verify-replay.cjs','Payout-Proof-Replay.html']),
 ('judge-v4',['node','--test','test_live.cjs','test_csv.cjs']),
 ('judge-v4',py+['test_csv_parity.py','../team-proof-v1']),
 ('judge-v5',['node','test_obs_engine.cjs']),
 ('judge-v5',['node','test_tamper.cjs']),
 ('judge-v5',py+['test_obs_parity.py','..']),
 ('judge-v5',py+['test_obs_archive.py','..']),
 ('judge-v5',py+['test_tamper_parity.py']),
 ('judge-v5',['node','verify_report.cjs','fixtures/fictional-plan.csv','fixtures/fictional-observations.json','fixtures/fictional-report.json'])]
for cwd,cmd in runs:
 print(f'[{cwd}] '+ ' '.join(cmd),flush=True); subprocess.run(cmd,cwd=root/cwd,check=True,timeout=120,env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1'})
links=[x.split('#')[0] for x in re.findall(r'\]\(([^)]+)\)',(root/'README.md').read_text()) if '://' not in x]
def valid_link(x):
 raw_path, _, fragment = x.partition('#')
 target = root / raw_path if raw_path else root / 'README.md'
 if not target.is_file():
  return False
 if fragment and target.suffix == '.md':
  headings = []
  for line in target.read_text().splitlines():
   if line.startswith('#'):
    heading = line.lstrip('#').strip().lower()
    headings.append(re.sub(r'[^\w\- ]', '', heading).replace(' ', '-'))
  return fragment in headings
 return True

all_links=[x for x in re.findall(r'\]\(([^)]+)\)',(root/'README.md').read_text()) if '://' not in x]
broken=[x for x in all_links if not valid_link(x)]
assert links and not broken, 'broken relative README link: ' + ', '.join(broken)
print(f'PASS: {len(runs)} offline commands; {len(links)} local README links. No live result is asserted.')
