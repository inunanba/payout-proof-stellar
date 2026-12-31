"""Open file://index.html in a real sandboxed Chromium, no network. Optional screenshots."""
import argparse,hashlib,json
from pathlib import Path
from playwright.sync_api import sync_playwright
HERE=Path(__file__).resolve().parent
p=argparse.ArgumentParser();p.add_argument('--chromium',required=True);p.add_argument('--screens',type=Path);args=p.parse_args()
if args.screens:args.screens.mkdir(parents=True,exist_ok=True)
digest=hashlib.sha256((HERE/'index.html').read_bytes()).hexdigest();print('page_sha256',digest)
with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path=args.chromium,headless=True,chromium_sandbox=True)
    print('actual_browser',browser.version)
    for w,h in [(1280,900),(390,844)]:
        ctx=browser.new_context(viewport={'width':w,'height':h},device_scale_factor=1,offline=True,has_touch=w<500,is_mobile=w<500,reduced_motion='reduce')
        pg=ctx.new_page();errors=[];off=[];scenes=[]
        pg.on('pageerror',lambda e:errors.append(str(e)));pg.on('console',lambda e: errors.append(e.text) if e.type=='error' else None)
        pg.on('request',lambda r:off.append(r.url) if not r.url.startswith('file:') else None)
        pg.goto((HERE/'index.html').as_uri())
        def txt(sel): return pg.locator(sel).inner_text()
        def act(sel):pg.locator(sel).tap() if w<500 else pg.locator(sel).click()
        def check(name,match=None):
            assert pg.evaluate('document.documentElement.scrollWidth<=innerWidth'),name+' horizontal overflow'
            if match is not None:assert txt('#matched')==match,(name,txt('#matched'))
            assert not errors and not off,(name,errors,off)
            scenes.append(name)
        def capture(name):
            if args.screens:
                pg.evaluate('window.scrollTo(0,0)');pg.screenshot(path=str(args.screens/f'{w}-{name}.png'),full_page=True)
        check('original-balanced-exceptions','10 / 12');assert 'PRIZE-12' in txt('#lines') and 'PRIZE-04' in txt('#lines');capture('case')
        # Reveal all; raw evidence rendered as text, not interpreted as HTML.
        act('#only');assert pg.locator('.line').count()==12;check('show-all')
        pg.locator('#pick').select_option('0');pg.locator('#amount').fill('5.0000001');assert pg.locator('#pending').is_visible();check('unapplied-edit-labelled','10 / 12');pg.locator('#to').select_option('1');pg.locator('#memo').fill('<img onerror=alert(1)>');act('#apply');check('three-fields-edited','9 / 12');assert pg.locator('#pending').is_hidden()
        assert 'amount, destination, memo' in txt('#lines') and pg.locator('#lines img').count()==0
        act('#reset');pg.locator('#ref').fill('7012');pg.locator('#memo').fill('AWARD/12');act('#apply');check('clean-counterfactual','12 / 12');assert '60 / 60'==txt('#totals')
        act('#remove');check('drop-bound','11 / 12');act('#add');check('new-unassigned','11 / 12')
        pg.locator('#ref').fill('7012');pg.locator('#memo').fill('AWARD/12');act('#apply');check('added-and-bound','12 / 12')
        pg.locator('#ref').fill('7001');act('#apply');check('duplicated-locator','— / 12');assert 'TX_HASH_INVALID_OR_REUSED' in txt('#decision') and not pg.locator('.line').count()
        act('#reset');act('#complete');check('incomplete-window','— / 12');assert 'INCOMPLETE_EVIDENCE' in txt('#decision')
        act('#complete');check('window-restored','10 / 12')
        pg.locator('#amount').fill('999999999999.9999999');act('#apply');check('range-check','— / 12')
        act('#reset');pg.locator('#memo').fill('  ');act('#apply');check('blank-memo','— / 12');act('#reset')
        act('[data-tab=approval]');check('approval-initial');assert pg.locator('#compare').is_disabled()
        act('#freeze');pg.wait_for_function("!document.querySelector('#compare').disabled");fixed=txt('#receipt');assert 'SHA-256' in fixed
        act('#compare');pg.wait_for_function("document.querySelector('#verdict').textContent.startsWith('BYTE MATCH')");check('digest-matches-original')
        pg.locator('#later').fill('6.0000000');assert 'not checked yet' in txt('#verdict');act('#compare')
        pg.wait_for_function("document.querySelector('#verdict').textContent.startsWith('CHANGED')");assert txt('#receipt')==fixed;check('changed-copy-rejected');capture('freeze')
        pg.locator('#later').fill('5');act('#compare');pg.wait_for_function("document.querySelector('#verdict').textContent.startsWith('CHANGED')");check('same-economic-amount-different-bytes')
        pg.locator('#later').fill('5.0000000');act('#compare');pg.wait_for_function("document.querySelector('#verdict').textContent.startsWith('BYTE MATCH')");check('restore-bytes')
        act('#clearApproval');check('discard-local-receipt');assert pg.locator('#compare').is_disabled()
        act('[data-tab=replay]');check('real-data-separation');assert '156 seconds' in txt('#replay') and pg.locator('#replay a').get_attribute('href')=='../judge-v2/index.html'
        pg.locator('[data-tab=desk]').focus();pg.keyboard.press('Enter');check('keyboard-return','10 / 12')
        assert not off and not errors; print(json.dumps(dict(width=w,height=h,scenes=len(scenes),checks=scenes,network=off,errors=errors)))
        ctx.close()
    browser.close()
