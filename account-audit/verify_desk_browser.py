"""Optional Playwright test: live read-only Testnet, no credentials. Execute from account-audit/."""
import os,sys,threading,json,tempfile
from pathlib import Path
sys.path.insert(0,str(Path.cwd()))
import serve_audit as w
from playwright.sync_api import sync_playwright
with w.make_server(0) as server, sync_playwright() as p:
    t=threading.Thread(target=server.serve_forever,daemon=True);t.start()
    browser=p.chromium.launch(executable_path=os.environ.get('CHROMIUM_EXECUTABLE') or None)
    try:
        out=[]
        for width,height in [(390,844),(1280,820)]:
            page=browser.new_page(viewport={'width':width,'height':height},accept_downloads=True)
            bad=[];page.on('pageerror',lambda e:bad.append(str(e)))
            page.goto('http://127.0.0.1:%d/'%server.server_port)
            page.locator('#sample').click();page.get_by_text("Loaded:",exact=False).wait_for()
            if width==390:
                page.locator('#file').set_input_files(str(Path('example-sdp-shape.csv').resolve()))
            page.locator('#go').click();page.wait_for_selector('#download:visible',timeout=90000)
            summary=page.locator('#summary').inner_text()
            assert 'MATCHED: 3' in summary,(summary,page.locator('#scope').inner_text())
            assert page.locator('#items li').count()==3 and not bad
            assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
            with page.expect_download() as dl:page.locator('#download').click()
            data=json.loads(Path(dl.value.path()).read_text());assert data['summary']=={'MATCHED':3}
            assert data['format']==('SDP_PAYMENT_EXPORT' if width==390 else 'PAYOUT_PROOF')
            capture=os.environ.get('CAPTURE_DIR')
            if capture:page.screenshot(path=str(Path(capture)/f'audit-{width}.png'),full_page=True)
            page.locator('#source').fill('bad');assert not page.locator('#download').is_visible()
            out.append({'viewport':[width,height],'summary':summary,'real_testnet':True,'format':data['format'],'download_checked':True,'no_overflow':True,'stale_cleared':True})
            page.close()
        print(json.dumps(out))
    finally:browser.close();server.shutdown();t.join()
