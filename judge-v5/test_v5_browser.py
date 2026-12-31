"""Validate exact judge-v5 offline HTML at file and loopback origins, then optional fixed-GET live button. No remote upload or lowered transport controls."""
from pathlib import Path
from urllib.parse import urlsplit
import argparse, contextlib, hashlib, json, mimetypes, os, re, subprocess, tempfile, threading
import http.server as http
from playwright.sync_api import sync_playwright, expect
D=Path(__file__).resolve().parent
p=argparse.ArgumentParser();p.add_argument('--chromium',required=True);p.add_argument('--screens',type=Path);p.add_argument('--evidence',type=Path);p.add_argument('--live',action='store_true');args=p.parse_args()
if args.screens:args.screens.mkdir(parents=True,exist_ok=True)
B=D.parent if (D.parent/'team-proof-v1').exists() else D.parent/'baseline'
j=json.loads((B/'team-proof-v1/journal.json').read_text());ar=json.loads((B/'team-proof-v1/archived-team.json').read_text())
heads={l['ledger']:{'sequence':l['ledger'],'hash':l['ledger_hash'],'closed_at':ar['transactions'][l['hash']]['created_at']} for l in j['lines']}
heads.update({h['sequence']:dict(h) for h in ar['boundary_headers'].values()})
heads[j['lower'][0]]={'sequence':j['lower'][0],'hash':j['lower'][1]}
for n,h in heads.items():
 if n-1 in heads:h['prev_hash']=heads[n-1]['hash']
db={'/':{'network_passphrase':j['network']},**{'/ledgers/'+str(n):h for n,h in heads.items()},**{'/transactions/'+k:v for k,v in ar['transactions'].items()},**{'/operations/'+v['id']:v for v in ar['operations']}}
class Local(http.BaseHTTPRequestHandler):
 def do_GET(self):
  requested=urlsplit(self.path).path
  if not re.fullmatch(r'/(index|tamper|puzzle|lenses|csv|observations)\.html',requested):self.send_error(404);return
  b=(D/requested[1:]).read_bytes();self.send_response(200);self.send_header('Content-Type','text/html; charset=utf-8');self.send_header('Content-Length',str(len(b)));self.end_headers();self.wfile.write(b)
 def log_message(self,*a):pass
httpd=http.ThreadingHTTPServer(('127.0.0.1',0),Local);thr=threading.Thread(target=httpd.serve_forever,daemon=True);thr.start()
base='http://127.0.0.1:'+str(httpd.server_port);files=['index','tamper','puzzle','lenses','csv','observations']
manifest={k:hashlib.sha256((D/(k+'.html')).read_bytes()).hexdigest() for k in files};results=[]
def dump(x):
 print(json.dumps(x,ensure_ascii=False),flush=True);results.append(x)
def state(p,id,text):expect(p.locator('#'+id)).to_contain_text(text,timeout=35000)
def screenshot(p,w,scene):
 if not args.screens:return
 p.screenshot(path=str(args.screens/f'{w}-{scene}.png'),full_page=False)
def checks(b,w,h,origin):
 ctx=b.new_context(viewport={'width':w,'height':h},is_mobile=w<500,has_touch=w<500,reduced_motion='reduce',accept_downloads=True)
 ctx.add_init_script("addEventListener('securitypolicyviolation',e=>(globalThis.cspViolations||=[]).push([e.effectiveDirective,e.blockedURI]));")
 pg=ctx.new_page();errs=[];outside=[];steps=[]
 pg.on('pageerror',lambda e:errs.append(str(e)))
 def watch(r):
  u=urlsplit(r.url)
  if u.scheme in ['blob','file','data']:return
  if u.scheme=='http' and u.netloc==urlsplit(base).netloc and r.method=='GET' and not u.query and r.post_data is None:return
  outside.append((r.method,r.url))
 pg.on('request',watch)
 def valid(s):
  assert not errs and not outside,(s,errs,outside)
  assert pg.evaluate('w=>document.documentElement.scrollWidth<=w && innerWidth<=w',w),(s,w,pg.evaluate('[document.documentElement.scrollWidth,innerWidth]'))
  # A mobile visual viewport may expand to hide an overflow in a scrollWidth-vs-innerWidth test.
  # Check actual glyph boxes as well as the configured viewport, excluding deliberately scrollable editors.
  bad_text=pg.evaluate('''w=>{let hit=[];const t=document.createTreeWalker(document.body,NodeFilter.SHOW_TEXT);while(t.nextNode()){let n=t.currentNode,p=n.parentElement;if(!p||p.closest('textarea,select,script,style,pre,[hidden],.sr')||!n.textContent.trim())continue;let r=document.createRange();r.selectNodeContents(n);if([...r.getClientRects()].some(q=>q.width>0&&(q.right>w+1||q.left< -1)))hit.push(n.textContent.slice(0,60))}return hit.slice(0,4)}''',w);assert not bad_text,(s,w,bad_text)
  assert not pg.evaluate('globalThis.cspViolations||[]'),(s,pg.evaluate('globalThis.cspViolations'))
  assert pg.locator('.v5mast').evaluate('x=>getComputedStyle(x).position')=='sticky'
  steps.append(s)
 def page(k):pg.goto(((D/(k+'.html')).as_uri() if origin=='file' else base+'/'+k+'.html'));pg.locator('.v5route a[aria-current=page]').wait_for();assert pg.locator('.v5route a').count()==6
 def screen(k):
  if origin=='loopback':screenshot(pg,w,k)
 page('index');state(pg,'count','2 / 3');state(pg,'liveBadge','not checked');assert pg.locator('#rows .tag.warn').count()==1;state(pg,'sourceChip','archive');screen('entry');valid('archive starts without network')
 pg.click('#cutB');state(pg,'count','3 / 3');valid('B includes third team binding');pg.click('#cutA');state(pg,'count','2 / 3');valid('A restored')
 assert pg.locator('#quick li').count()==3 and pg.locator('#deep li').count()==6;valid('numbered quick and deep tours')
 pg.locator('.v5route a[href="tamper.html"]').click();state(pg,'sourceChip','copy');cases=pg.locator('#tamperScenario option').evaluate_all('els=>els.map(x=>x.value)')
 for case in cases:
  pg.select_option('#tamperScenario',case);assert pg.locator('#tamperLenses h3').count()==4;assert pg.locator('#tamperReason').inner_text().strip();valid('tamper '+case)
 pg.click('#tamperReset');state(pg,'tamperVerdict','· MATCH');pg.select_option('#tamperScenario',index=1);pg.locator('#tamperScenario').scroll_into_view_if_needed();screen('tamper')
 page('puzzle');state(pg,'matched','10 / 12');state(pg,'totals','60 / 60');valid('fictional 10/12');pg.fill('#ref','7012');pg.fill('#memo','AWARD/12');pg.click('#apply');state(pg,'matched','12 / 12');state(pg,'totals','60 / 60');valid('fictional 12/12 same total');pg.click('#complete');state(pg,'matched','— / 12');valid('no verdict on incomplete puzzle')
 page('lenses')
 for n in range(5):
  pg.locator('[data-case]').nth(n).click();assert pg.locator('#lenses .card').count()==4;valid('four lenses case '+str(n))
 page('csv');pg.click('#run');state(pg,'csvState','3 matched');valid('team CSV baseline')
 s=pg.locator('#csvText').input_value();pg.fill('#csvText',s.replace('5.0000000,text','5.0000001,text',1));pg.click('#run');state(pg,'csvState','1 mismatch');valid('team CSV one stroop')
 with pg.expect_download() as e:pg.click('#downloadReport')
 assert len(json.loads(Path(e.value.path()).read_text())['report']['exceptions'])==1;valid('bounded exception export')
 page('observations');state(pg,'obsOrigin','Fictional');pg.click('#obsRun');state(pg,'obsState','1 matched · 1 mismatch · 1 not observed · 1 unverified');state(pg,'obsRows','2.5000000');state(pg,'obsScope','NOT_AUTHENTICATED');valid('local dual inputs four outcomes')
 pg.locator('#obsState').scroll_into_view_if_needed();screen('local')
 with pg.expect_download() as e:pg.click('#obsSave')
 bundle=Path(e.value.path()).read_bytes();assert json.loads(bundle)==json.loads((D/'fixtures/fictional-report.json').read_bytes())
 pg.set_input_files('#obsReportFile',dict(name='report.json',mimeType='application/json',buffer=bundle));pg.click('#obsVerify');state(pg,'obsVerification','VERIFIED REPLAY');valid('exported report recomputed from both local inputs')
 # Keep exact uploaded CRLF bytes independently of textarea normalization, reject changed one.
 raw=(D/'fixtures/fictional-plan.csv').read_bytes().replace(b'\n',b'\r\n');pg.set_input_files('#obsPlanFile',dict(name='crlf.csv',mimeType='text/csv',buffer=raw));state(pg,'obsState','File loaded');assert pg.locator('#obsSave').is_disabled();pg.click('#obsRun');state(pg,'obsState','UNVERIFIED');assert not pg.locator('#obsRows').inner_text() and pg.locator('#obsSave').is_disabled();pg.click('#obsVerify');state(pg,'obsVerification','NOT VERIFIED')
 with pg.expect_download() as e:pg.click('#obsGetPlan')
 assert Path(e.value.path()).read_bytes()==raw;valid('changed CRLF rejected, downloaded input retains exact bytes')
 pg.click('#obsExample');pg.fill('#obsJson','{');assert pg.locator('#obsSave').is_disabled();pg.click('#obsRun');state(pg,'obsState','UNVERIFIED');assert pg.locator('#obsRows').inner_text()=='';valid('broken observations reject with no rows')
 pg.click('#obsExample');rawj=json.loads(pg.input_value('#obsJson'));rawj['coverage']['complete']=False;pg.fill('#obsJson',json.dumps(rawj));pg.click('#obsRun');state(pg,'obsState','4 unverified');valid('incomplete supplied window no verdicts');pg.reload();assert pg.locator('#obsSave').is_disabled() and pg.locator('#obsVerify').is_disabled();valid('reload resets inputs/report')
 # No local page has made a request to another origin. No fake success in screenshots.
 dump({'set':'offline interactions','scope':origin,'width':w,'engine':b.version,'groups':len(steps),'passed':steps,'unexpected':outside,'pageErrors':errs})
 ctx.close()
def mock(b,w):
 ctx=b.new_context(viewport={'width':w,'height':844},has_touch=w<500,is_mobile=w<500,reduced_motion='reduce')
 pg=ctx.new_page();calls=[];bad=[];order=[];errs=[];mode={'val':'good'}
 pg.add_init_script("document.addEventListener('DOMContentLoaded',()=>{let n=document.querySelector('#liveBadge');if(n){window.badgeTrace=[n.dataset.state];new MutationObserver(ms=>{for(let m of ms)if(m.attributeName==='data-state')badgeTrace.push(n.dataset.state)}).observe(n,{attributes:true})}})")
 pg.on('pageerror',lambda x:errs.append(str(x)))
 def route(r):
  u=urlsplit(r.request.url)
  if u.scheme!='https' or u.netloc!='horizon-testnet.stellar.org' or u.path not in db or u.query or u.fragment or r.request.method!='GET' or r.request.post_data:
   bad.append(r.request.url);r.abort();return
  calls.append(u.path);obj=dict(db[u.path])
  if mode['val']=='bad' and u.path=='/ledgers/'+str(j['B'][0]):obj['hash']='different'
  r.fulfill(status=200,headers={'content-type':'application/hal+json','access-control-allow-origin':'null'},body=json.dumps(obj))
 pg.route('http*://**/*',route);pg.goto((D/'index.html').as_uri());pg.click('#live');state(pg,'liveState','MATCHED');state(pg,'liveBadge','MATCHED');assert len(calls)==14 and '3 transactions' in pg.locator('#liveBadge').get_attribute('title') and '6 ledger identities' in pg.locator('#liveBadge').get_attribute('aria-label')
 pg.evaluate('window.scrollTo(0,document.body.scrollHeight)');assert pg.locator('#liveBadge').bounding_box()['y']<50
 mode['val']='bad';pg.click('#live');state(pg,'liveState','UNVERIFIED');state(pg,'liveBadge','UNVERIFIED');assert not pg.locator('#liveDetails').inner_text() and 'transactions' not in pg.locator('#liveBadge').get_attribute('title');first=pg.evaluate('badgeTrace');assert 'checking' in first[first.index('matched')+1:]
 state(pg,'count','2 / 3');mode['val']='good';pg.click('#live');state(pg,'liveBadge','MATCHED');pg.reload();state(pg,'liveBadge','not checked');state(pg,'liveState','Not checked');assert not pg.locator('#liveDetails').inner_text();assert not bad and not errs
 dump({'set':'intercepted historical projections, not a real current live check','width':w,'firstMatchReads':14,'startThenFailureClearsMatch':True,'reloadClearsMatch':True,'stickyAtBottom':True,'states':first,'errors':errs});ctx.close()
def actual(b):
 ctx=b.new_context(viewport={'width':390,'height':844},is_mobile=True,has_touch=True)
 pg=ctx.new_page();attempt=[];bad=[];fail=[];pg.on('requestfailed',lambda r:fail.append([urlsplit(r.url).path,r.failure]))
 def bind(r):
  u=urlsplit(r.url)
  if u.scheme=='file': return
  attempt.append(u.path)
  if u.scheme!='https' or u.netloc!='horizon-testnet.stellar.org' or u.path not in db or u.query or u.fragment or r.method!='GET' or r.post_data:bad.append(r.url)
 pg.on('request',bind);pg.goto((D/'index.html').as_uri());assert not attempt;pg.click('#live');pg.wait_for_function("['matched','unverified'].includes(document.getElementById('liveBadge').dataset.state)",timeout=35000)
 status=pg.locator('#liveBadge').get_attribute('data-state');message=pg.inner_text('#liveState')
 assert not bad and (status!='matched' or len(attempt)==14)
 dump({'set':'actual live fixed testnet GETs via v5 button, browser defaults unchanged','width':390,'engine':b.version,'status':status,'reads':len(attempt),'failures':fail,'message':message,'outside':bad})
 ctx.close()
try:
 with sync_playwright() as pw:
  b=pw.chromium.launch(executable_path=args.chromium,headless=True,chromium_sandbox=True)
  for origin in ['file','loopback']:
   for w,h in [(1280,900),(390,844)]:checks(b,w,h,origin)
  for w in [1280,390]:mock(b,w)
  if args.live:actual(b)
  b.close()
finally:
 httpd.shutdown();thr.join();httpd.server_close()
 if args.evidence:args.evidence.write_text(json.dumps(dict(exactBuild=manifest,runs=results),indent=2)+'\n')
