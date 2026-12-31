"""Check the built UI's positive/negative paths with named archived fixtures; optionally real public HTTPS from a loopback UI."""
import argparse, contextlib, functools, http.server, json, threading
from pathlib import Path
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright, expect
D=Path(__file__).resolve().parent
B=(D.parent if (D.parent/'team-proof-v1').is_dir() else D.parent/'baseline')/'team-proof-v1'
j=json.loads((B/'journal.json').read_text());a=json.loads((B/'archived-team.json').read_text())
H={n:{'sequence':n,'hash':h} for n,h in [j['lower'],j['A'],j['B']]}
for l in j['lines']:H[l['ledger']]={'sequence':l['ledger'],'hash':l['ledger_hash'],'closed_at':a['transactions'][l['hash']]['created_at']}
for h in a['boundary_headers'].values():H[h['sequence']].update(h)
for n,h in H.items():
    if n-1 in H:h['prev_hash']=H[n-1]['hash']
db={'/':{'network_passphrase':j['network']},**{'/ledgers/'+str(n):h for n,h in H.items()},**{'/transactions/'+k:x for k,x in a['transactions'].items()},**{'/operations/'+o['id']:o for o in a['operations']}}
class Silent(http.server.SimpleHTTPRequestHandler):
    def log_message(self,*a):pass
ap=argparse.ArgumentParser();ap.add_argument('--chromium',required=True);ap.add_argument('--live',action='store_true');args=ap.parse_args()
with contextlib.ExitStack() as stack:
    srv=stack.enter_context(http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(Silent,directory=str(D))))
    threading.Thread(target=srv.serve_forever,daemon=True).start();stack.callback(srv.shutdown)
    local='http://127.0.0.1:'+str(srv.server_address[1]);pw=stack.enter_context(sync_playwright());br=pw.chromium.launch(executable_path=args.chromium,headless=True,chromium_sandbox=True);stack.callback(br.close)
    for w,h in [(1280,900),(390,844)]:
        for label in ['controlled-success','controlled-mismatch']+(['real-loopback-origin'] if args.live else []):
            ctx=br.new_context(viewport={'width':w,'height':h},is_mobile=w<500,has_touch=w<500);pg=ctx.new_page();errors=[];reqs=[];fail=[];bad=[]
            def rec(r):
                q=urlsplit(r.url)
                if r.url.startswith(local+'/'):return
                reqs.append(q.path)
                if q.netloc!='horizon-testnet.stellar.org' or q.scheme!='https' or q.path not in db or q.query or r.method!='GET' or r.post_data:bad.append(r.url)
            pg.on('request',rec);pg.on('pageerror',lambda e:errors.append(str(e)));pg.on('requestfailed',lambda r:fail.append(r.failure))
            if label.startswith('controlled'):
                def reply(route):
                    path=urlsplit(route.request.url).path;o=dict(db[path]);
                    if label=='controlled-mismatch' and path=='/transactions/'+j['lines'][1]['hash']:o['memo_type']='text'
                    route.fulfill(status=200,headers={'Content-Type':'application/hal+json','Access-Control-Allow-Origin':'*'},body=json.dumps(o))
                pg.route('https://horizon-testnet.stellar.org/**',reply)
            pg.goto(local+'/index.html');assert not reqs;pg.click('#live');expect(pg.locator('#live')).to_be_enabled(timeout=40000);msg=pg.locator('#liveState').inner_text()
            assert not errors and not bad and pg.evaluate('document.documentElement.scrollWidth<=innerWidth')
            if label=='controlled-success' or msg.startswith('MATCHED'):
                assert msg.startswith('MATCHED') and len(reqs)==14 and pg.locator('#liveDetails .detaillist>li').count()==4,(msg,len(reqs));assert '2026122201' in pg.locator('#liveDetails').inner_text()
            else:assert msg.startswith('UNVERIFIED') and not pg.locator('#liveDetails .detaillist>li').count(),msg
            if label=='controlled-mismatch':assert 'memo_type' in msg and 'UNVERIFIED' in msg
            print(json.dumps({'viewport':w,'kind':label,'message':msg,'requests':len(reqs),'errors':errors,'unexpected':bad,'failures':fail}),flush=True);ctx.close()
