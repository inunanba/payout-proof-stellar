"""Independent offline UI check. Browser dependency is optional, never part of live verifier."""
import argparse, pathlib, json, hashlib
from playwright.sync_api import sync_playwright
p=argparse.ArgumentParser();p.add_argument('--browser',required=True);p.add_argument('--html',default=str(pathlib.Path(__file__).with_name('index.html')));p.add_argument('--out',default='/tmp/stellar04-evidence');a=p.parse_args()
html=pathlib.Path(a.html).resolve();out=pathlib.Path(a.out);out.mkdir(parents=True,exist_ok=True)
report={'sha256':hashlib.sha256(html.read_bytes()).hexdigest(),'widths':[],'scope':'local rendered offline Playwright, scripted interaction, not human/iOS/live'}
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path=a.browser,chromium_sandbox=True)
 report['browser']=b.version
 for width,height in [(1280,900),(390,844)]:
  ctx=b.new_context(viewport={'width':width,'height':height},device_scale_factor=1,has_touch=width<500,offline=True)
  page=ctx.new_page();err=[];console=[];network=[]
  page.on('pageerror',lambda e:err.append(str(e)))
  page.on('console',lambda m:console.append(m.text) if m.type=='error' else None)
  page.on('request',lambda r:network.append(r.url) if not r.url.startswith('file:') else None)
  scenes=[]
  def check(label,selector,phrase,shot=False):
   assert page.locator(selector).is_visible(),label
   assert phrase in page.locator(selector).inner_text(),(label,page.locator(selector).inner_text())
   assert page.evaluate('document.documentElement.scrollWidth <= innerWidth'),label+' overflow'
   assert page.locator('button:visible').evaluate_all('(els)=>els.every(e=>e.getBoundingClientRect().height>=44)'),label+' small targets'
   assert not err and not console and not network,(err,console,network)
   scenes.append(label)
   if shot: page.screenshot(path=str(out/f'{width}-{label}.png'),full_page=True)
  page.goto(html.as_uri());check('complete','#syntheticResult','10 of 12 prizes match exactly',True)
  assert page.locator('#plannedAmount').inner_text()=='60 test XLM planned' and page.locator('#seenAmount').inner_text()=='60 test XLM observed'
  page.locator('#allRows summary').click();assert page.locator('#syntheticRows li').count()==12;check('all-rows','#syntheticRows','PRIZE-12')
  for case,phrase in [('partial','A page is missing'),('reuse','One receipt cannot cover two prizes'),('edit','The list changed from 5 to 50')]:
   button=page.locator(f'[data-case={case}]')
   if width<500: button.tap()
   else: button.click()
   check(case,'#syntheticResult',phrase,case=='partial')
   assert page.locator('#syntheticRows li').count()==0
   assert 'UNVERIFIED' in page.locator('#syntheticResult').inner_text().upper()
  page.locator('[data-view=recorded]').click();check('recorded-A','#teamResult','2 of 3 team transfers match')
  assert page.locator('#synthetic').is_hidden()
  page.locator('[data-stage=B]').focus();page.keyboard.press('Enter');check('recorded-B','#teamResult','3 of 3 team transfers match',True)
  page.locator('#teamRows details').first.locator('summary').click();check('recorded-B-detail','#teamRows','27417091237756929')
  page.locator('[data-view=synthetic]').focus();page.keyboard.press('Enter');check('return-to-synthetic','#syntheticResult','The list changed from 5 to 50')
  page.locator('[data-case=complete]').click();check('repeat-complete','#syntheticResult','10 of 12 prizes match exactly')
  report['widths'].append({'width':width,'height':height,'scenes':scenes,'errors':err,'console_errors':console,'non_file_requests':network})
  ctx.close()
 b.close()
print(json.dumps(report,indent=2))
(out/'browser-report.json').write_text(json.dumps(report,indent=2)+'\n')
