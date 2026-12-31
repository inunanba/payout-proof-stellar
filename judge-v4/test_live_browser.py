"""Exercise the exact live module from file:// with default HTTPS certificate/CORS controls.
Usage: python test_live_browser.py [--live] [--chromium /path/to/chromium].
An unavailable live read is reported as evidence, never replaced by a mock success.
"""
import argparse, hashlib, json, os, tempfile, sys
from pathlib import Path
from urllib.parse import urlparse
from playwright.sync_api import sync_playwright

here = Path(__file__).resolve().parent
flags = argparse.ArgumentParser()
flags.add_argument('--live', action='store_true')
flags.add_argument('--env-proxy', action='store_true', help='Use the existing system HTTPS_PROXY without changing certificates or CORS')
flags.add_argument('--chromium', default='/usr/bin/chromium')
args = flags.parse_args()
src = (here / 'live.js').read_text()
baseline = (here.parent / 'team-proof-v1') if (here.parent / 'team-proof-v1').exists() else (here.parent / 'baseline' / 'team-proof-v1')
journal = json.loads((baseline / 'journal.json').read_text())
allowed = {'/'} | {'/ledgers/'+str(journal[k][0]) for k in ['A','B','lower']}
for r in journal['lines']:
    allowed.update(('/ledgers/'+str(r['ledger']),'/transactions/'+r['hash'],'/operations/'+r['op']))
html = """<!doctype html><meta charset=utf-8><meta http-equiv="Content-Security-Policy" content="default-src 'none'; script-src 'unsafe-inline'; connect-src https://horizon-testnet.stellar.org"><title>Scoped check</title><script>""" + src + '</script>'
with tempfile.TemporaryDirectory() as work, sync_playwright() as pw:
    f = Path(work)/'check.html'; f.write_text(html)
    opts = {}
    if args.env_proxy:
        proxy = urlparse(os.environ['HTTPS_PROXY'])
        if proxy.scheme not in ('http','https') or not proxy.hostname or proxy.username or proxy.password:
            raise ValueError('Expected configured HTTP(S) proxy without URL credentials.')
        opts['proxy'] = {'server': f'{proxy.scheme}://{proxy.hostname}'+(f':{proxy.port}' if proxy.port else '')}
    browser = pw.chromium.launch(executable_path=args.chromium, headless=True, chromium_sandbox=True, **opts)
    for live in ([False,True] if args.live else [False]):
        state = browser.new_context(offline=not live, accept_downloads=False)
        page = state.new_page(); attempts=[]; failures=[]; outside=[]
        def request(r):
            u = urlparse(r.url)
            if u.scheme=='file': return
            if u.scheme!='https' or u.netloc!='horizon-testnet.stellar.org' or u.path not in allowed or u.query or u.fragment or r.method!='GET' or r.post_data: outside.append(r.url)
            attempts.append(u.path)
        page.on('request', request)
        page.on('requestfailed',lambda r: failures.append([urlparse(r.url).path,r.failure]))
        page.goto(f.as_uri())
        assert page.evaluate('StellarV4Live.archive().records.length')==3 and not attempts
        result=page.evaluate('StellarV4Live.recheck()')
        assert not outside, outside
        assert result['checks']['census'] is False and result['source']=='live'
        assert page.evaluate('StellarV4Live.archive().status')=='archived'
        print(json.dumps(dict(browser=browser.version,scheme='file',online=live,moduleSha256=hashlib.sha256(src.encode()).hexdigest(),status=result['status'],records=len(result['records']),reason=result.get('reason'),reads=len(attempts),checked=result.get('asOfUTC'),failures=failures),ensure_ascii=True),flush=True)
        if live and result['status']=='matched':
            assert len(result['records'])==3 and len(attempts)==14
        else: assert result['status']=='unverified' and not result['records']
        if live and result['status']!='matched':
            state.close();browser.close();sys.exit(2)
        state.close()
    browser.close()
