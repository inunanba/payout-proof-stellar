"""Sandboxed Chromium checks for actual distributable HTML; --live invokes the public point checker."""
import argparse, hashlib, json, tempfile
from pathlib import Path
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright, expect
from playwright.sync_api import expect
D=Path(__file__).resolve().parent
ap=argparse.ArgumentParser();ap.add_argument('--chromium',required=True);ap.add_argument('--screens',type=Path);ap.add_argument('--live',action='store_true');args=ap.parse_args()
if args.screens:args.screens.mkdir(parents=True,exist_ok=True)
def screen(p,w,scene):
    if args.screens:
        p.evaluate('window.scrollTo(0,0)');p.screenshot(path=str(args.screens/f'{w}-{scene}.png'),full_page=False)
def overflow(p):assert p.evaluate('document.documentElement.scrollWidth<=innerWidth'),(p.url,p.evaluate('[document.documentElement.scrollWidth,innerWidth]'))
def state(p,k,contains):expect(p.locator('#'+k)).to_contain_text(contains,timeout=35000)
B=(D.parent if (D.parent/'team-proof-v1').exists() else D.parent/'baseline')
journal=json.loads((B/'team-proof-v1/journal.json').read_text()); allowed={'/'}|{'/ledgers/'+str(journal[k][0]) for k in ['lower','A','B']}
for r in journal['lines']:
    allowed.update(('/ledgers/'+str(r['ledger']),'/operations/'+r['op'],'/transactions/'+r['hash']))
def record(r,out,unexpected):
    q=urlsplit(r.url)
    if q.scheme in ['file','blob','data']:return
    if q.scheme!='https' or q.netloc!='horizon-testnet.stellar.org' or q.path not in allowed or q.query or r.method!='GET' or r.post_data:unexpected.append((r.method,r.url))
    out.append(q.path)
with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path=args.chromium,headless=True,chromium_sandbox=True)
    for w,h in [(1280,900),(390,844)]:
        ctx=browser.new_context(viewport={'width':w,'height':h},offline=True,reduced_motion='reduce',accept_downloads=True,is_mobile=w<500,has_touch=w<500)
        p=ctx.new_page();err=[];other=[];net=[];checks=[]
        p.on('pageerror',lambda e:err.append(str(e)));p.on('request',lambda r:record(r,net,other))
        def c(n):overflow(p);assert not err and not other and not net,(n,err,other,net);checks.append(n)
        p.goto((D/'index.html').as_uri());state(p,'count','2 / 3');c('archive starts without network');assert p.locator('#rows a').count()==3;assert p.locator('#rows .tag.warn').count()==1;screen(p,w,'entry')
        p.click('#cutB');state(p,'count','3 / 3');assert p.locator('#rows .tag.warn').count()==0;c('B includes third');p.click('#cutA');c('A reversible');
        p.locator('.route').get_by_text('02 · Prize puzzle').click();state(p,'matched','10 / 12');state(p,'totals','60 / 60');screen(p,w,'puzzle');c('puzzle 10/12')
        p.fill('#ref','7012');p.fill('#memo','AWARD/12');assert p.locator('#pending').is_visible();c('draft prominent');p.click('#apply');state(p,'matched','12 / 12');state(p,'totals','60 / 60');c('counterfactual 12/12');p.click('#complete');state(p,'matched','— / 12');c('puzzle incomplete')
        p.get_by_text('Four lenses',exact=True).click()
        for i in range(5):p.locator('[data-case]').nth(i).click();assert p.locator('#lenses .card').count()==4;c('lenses '+str(i))
        state(p,'lenses','UNVERIFIED');screen(p,w,'lenses')
        p.locator('.route').get_by_text('04 · Your CSV').click();p.click('#run');state(p,'csvState','3 matched');assert p.locator('#csvRows .resultrow').count()==3;c('archive CSV B')
        p.select_option('#cut','A');assert p.locator('#downloadReport').is_disabled();p.click('#run');state(p,'csvState','1 not observed');c('A observed count');screen(p,w,'csv')
        with p.expect_download() as d:p.click('#downloadReport')
        report=json.loads(Path(d.value.path()).read_text());assert len(report['sha256'])==64 and len(report['report']['exceptions'])==1;c('actual JSON exception download')
        assert p.evaluate('b=>StellarCsv.verifyExceptionReport(b)',report)
        sample=p.locator('#csvText').input_value();p.fill('#csvText',sample.replace('5.0000000,text','5.0000001,text',1));p.click('#run');state(p,'csvState','1 mismatch');p.get_by_text('Compare differing fields').click();state(p,'csvRows','planned "5.0000001"; archived "5.0000000"');c('one stroop field-level differences')
        p.fill('#csvText',sample.replace('DEMO-01','USER-01',1));p.click('#run');state(p,'csvState','1 unverified');state(p,'csvRows','is not an assigned receipt');c('unknown id not auto-bound to matching terms')
        p.fill('#csvText','bad,data');assert p.locator('#downloadReport').is_disabled();p.click('#run');state(p,'csvState','UNVERIFIED');assert p.locator('#csvRows').count()==1 and not p.locator('#csvRows .resultrow').count();c('invalid CSV safe')
        raw=(B/'team-proof-v1/as-executed-v1.csv').read_bytes().replace(b'\n',b'\r\n')
        inp={'name':'expected.csv','mimeType':'text/csv','buffer':raw};p.set_input_files('#csvFile',inp);state(p,'origin','UTF-8 file bytes retained');p.click('#freeze');state(p,'freezeState',hashlib.sha256(raw).hexdigest());p.click('#matchFreeze');state(p,'freezeState','BYTE MATCH');c('freeze preserves exact CRLF bytes')
        with p.expect_download() as d:p.click('#saveFreeze')
        receipt=Path(d.value.path()).read_bytes();robj=json.loads(receipt);assert robj['receipt']['sourceSha256']==hashlib.sha256(raw).hexdigest();c('real receipt download')
        # New tab/load has no retained reference; import a real exported file and compare to changed local bytes.
        p.reload();assert p.locator('#matchFreeze').is_disabled();p.set_input_files('#loadFreeze',{'name':'prior.json','mimeType':'application/json','buffer':receipt});state(p,'freezeState','IMPORTED');p.click('#matchFreeze');state(p,'freezeState','CHANGED');c('fresh page import and changed bytes')
        p.set_input_files('#csvFile',inp);state(p,'origin','UTF-8 file bytes retained');p.click('#matchFreeze');state(p,'freezeState','BYTE MATCH');c('original imported reference matches')
        robj['receipt']['sourceSha256']='0'*64;p.set_input_files('#loadFreeze',{'name':'modified.json','mimeType':'application/json','buffer':json.dumps(robj).encode()});state(p,'freezeState','UNVERIFIED');assert p.locator('#matchFreeze').is_disabled();c('tampered receipt blocked')
        p.set_input_files('#csvFile',{'name':'not-utf8.csv','mimeType':'text/csv','buffer':b'\xff\xfe'});state(p,'csvState','UNVERIFIED');c('malformed UTF-8 no stale verdict')
        # File URLs and partner pages have not requested anything so far. A real user click offline should fail closed.
        p.goto((D/'index.html').as_uri());assert not net;p.click('#live');state(p,'liveState','UNVERIFIED');state(p,'count','2 / 3');overflow(p);assert not other and net and not err;(checks.append('offline click fails closed; actual request blocked'))
        print(json.dumps(dict(browser=browser.version,viewport=w,offline_scenarios=len(checks),scenarios=checks,offline_click_authorized_attempts=len(net),errors=err,unexpected=other)),flush=True);ctx.close()
        if not args.live:continue
        ctx=browser.new_context(viewport={'width':w,'height':h},reduced_motion='reduce',is_mobile=w<500,has_touch=w<500);p=ctx.new_page();attempts=[];outside=[];errors=[];failure=[]
        p.on('pageerror',lambda e:errors.append(str(e)));p.on('request',lambda r:record(r,attempts,outside));p.on('requestfailed',lambda r:failure.append([urlsplit(r.url).path,r.failure]));p.goto((D/'index.html').as_uri());assert not attempts;p.click('#live');expect(p.locator('#live')).to_be_enabled(timeout=40000);msg=p.locator('#liveState').inner_text()
        assert not errors and not outside and msg.startswith(('MATCHED','UNVERIFIED'));overflow(p)
        if msg.startswith('MATCHED'):assert len(attempts)==14 and p.locator('#liveDetails .detaillist>li').count()==4
        else:assert p.locator('#liveDetails .detaillist>li').count()==0
        print(json.dumps(dict(browser=browser.version,viewport=w,actual_public_live=msg,authorized_attempts=len(attempts),failures=failure,errors=errors,unexpected=outside)),flush=True);ctx.close()
    browser.close()
