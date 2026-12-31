"""Independent actual Chromium browser UI test with INTERCEPTED historical projections.
No real Horizon access; never claim these are fresh network results.
"""
import argparse, json
from pathlib import Path
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright, expect
p=argparse.ArgumentParser();p.add_argument('--chromium',required=True);a=p.parse_args()
D=Path(__file__).resolve().parent;B=D.parent/'team-proof-v1'
j=json.loads((B/'journal.json').read_text());ar=json.loads((B/'archived-team.json').read_text())
heads={l['ledger']:{'sequence':l['ledger'],'hash':l['ledger_hash'],'closed_at':ar['transactions'][l['hash']]['created_at']} for l in j['lines']}
heads.update({h['sequence']:dict(h) for h in ar['boundary_headers'].values()})
heads[j['lower'][0]]={'sequence':j['lower'][0],'hash':j['lower'][1]}
for n,h in heads.items():
 if n-1 in heads:h['prev_hash']=heads[n-1]['hash']
db={'/':{'network_passphrase':j['network']},**{'/ledgers/'+str(n):h for n,h in heads.items()},**{'/transactions/'+k:v for k,v in ar['transactions'].items()},**{'/operations/'+v['id']:v for v in ar['operations']}}
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path=a.chromium,chromium_sandbox=True)
 for w,h in [(1280,900),(390,844)]:
  ctx=b.new_context(viewport={'width':w,'height':h},has_touch=w<500,is_mobile=w<500)
  pg=ctx.new_page();calls=[];bad=[];errors=[];corrupt=False
  pg.on('pageerror',lambda e:errors.append(str(e)))
  def route(r):
   u=urlsplit(r.request.url)
   if u.scheme!='https' or u.hostname!='horizon-testnet.stellar.org' or u.path not in db or u.query or r.request.method!='GET' or r.request.post_data:
    bad.append(r.request.url);r.abort();return
   calls.append(u.path);data=dict(db[u.path])
   if corrupt and u.path=='/ledgers/'+str(j['B'][0]):data['hash']='reset'
   r.fulfill(status=200,headers={'content-type':'application/hal+json','access-control-allow-origin':'null'},body=json.dumps(data))
  pg.route('http*://**/*',route)
  pg.goto((D/'index.html').as_uri());assert not calls;pg.locator('#live').click()
  expect(pg.locator('#liveState')).to_contain_text('MATCHED',timeout=40000)
  assert len(calls)==14 and pg.locator('#liveDetails .detaillist>li').count()==4
  assert pg.locator('#liveBadge').get_attribute('data-state')=='matched'
  assert 'Point checks only, not a census' in pg.locator('#liveState').inner_text()
  corrupt=True;pg.locator('#live').click();expect(pg.locator('#liveState')).to_contain_text('UNVERIFIED',timeout=40000)
  assert pg.locator('#liveDetails').inner_text()=='' and pg.locator('#count').inner_text()=='2 / 3'
  assert pg.locator('#liveBadge').get_attribute('data-state')=='unverified'
  pg.reload();assert pg.locator('#liveBadge').get_attribute('data-state')=='idle'
  assert not bad and not errors and pg.evaluate('document.documentElement.scrollWidth<=innerWidth')
  print(json.dumps({'width':w,'mock_success_calls':14,'mock_reset_failed_closed':True,'archive_retained':True,'outside_requests':bad,'errors':errors,'scope':'intercepted mock, not live'}))
  ctx.close()
 b.close()
