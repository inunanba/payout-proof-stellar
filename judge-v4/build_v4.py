"""Assemble portable offline pages. Source layout: judge-v4 next to unmodified versions."""
import argparse, base64, hashlib, html, json, re
from pathlib import Path
D=Path(__file__).resolve().parent
p=argparse.ArgumentParser()
p.add_argument('--baseline',type=Path,default=None)
a=p.parse_args()
B=a.baseline or (D.parent if (D.parent/'judge-v3/index.html').is_file() else D.parent/'baseline')
CSS=(D/'desk.css').read_text()
J=json.dumps
links=[('index.html','01 · Real evidence'),('puzzle.html','02 · Prize puzzle'),('lenses.html','03 · Four lenses'),('csv.html','04 · Your CSV')]
def nav(name):
    return '<nav class="route" aria-label="Workbench">'+''.join('<a href="'+f+'"'+(' aria-current="page"' if f==name else '')+'>'+t+'</a>' for f,t in links)+'</nav>'
def assemble(out,title,src,repl={}):
    body=(D/src).read_text().replace('@@NAV@@',nav(out))
    for k,s in repl.items(): body=body.replace(k,s)
    assert not re.search(r'@@[A-Z]+@@',body)
    def allow(s): return "'sha256-"+base64.b64encode(hashlib.sha256(s.encode()).digest()).decode()+"'"
    scripts=' '.join(allow(s) for s in re.findall('<script>(.*?)</script>',body,flags=re.S)); assert scripts
    connect='https://horizon-testnet.stellar.org' if out=='index.html' else "'none'"
    csp=f"default-src 'none'; script-src {scripts}; style-src {allow(CSS)}; img-src 'none'; connect-src {connect}; font-src 'none'; object-src 'none'; frame-src 'none'; form-action 'none'; base-uri 'none'"
    head='<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="referrer" content="no-referrer"><meta http-equiv="Content-Security-Policy" content="'+csp+'"><title>'+html.escape(title)+' · Payout Proof</title><style>'+CSS+'</style></head>'
    mast='<body><header class="mast"><div class="mastin"><a class="brand" href="index.html"><span class="mark" aria-hidden="true">P</span>Payout Proof</a><span class="mastlabel">'+('Stellar · archival desk' if out=='index.html' else 'Offline by design')+'</span></div></header>'
    (D/out).write_text(head+mast+body+'</body></html>\n')
def replace1(s,a,b):
    if s.count(a)!=1: raise ValueError('unrecognized v3 structure: '+a[:60])
    return s.replace(a,b)
def puzzle():
    raw=(B/'judge-v3/index.html').read_bytes()
    assert hashlib.sha256(raw).hexdigest()=='a8d5b9f5c7d26321501023d02fd031768a34a479329d3f9c015391a3c2832052'
    s=raw.decode()
    s=replace1(s,'<div class="head">','<p style="margin-bottom:6px"><a href="index.html">← Real testnet desk</a> · <a href="lenses.html">Four lenses</a> · <a href="csv.html">Check your CSV →</a></p><div class="head">')
    s=replace1(s,'<h2>Edit the evidence</h2>','<h2>Edit the evidence</h2><div class="tag warn">All 12 rows and edits are fictional. This tab never connects to Stellar.</div>')
    s=replace1(s,'<div class="call"><b>Do not rerun the batch.</b>','<div class="call" style="border-left:6px solid #ffae7c;background:#602b1f;color:#fff;padding:12px"><b style="display:block;font-size:19px;color:white">Do not rerun the batch.</b>')
    s=replace1(s,'<h3>Try a counterfactual</h3>','<h3 id="counterfactual">Try a counterfactual</h3>')
    s=replace1(s,'<div id="receipt" class="hash">','<p>Tab only · local clock, not trusted time. For portable demo receipts, <a href="csv.html#approval">open local CSV</a>.</p><div id="receipt" class="hash">')
    s=replace1(s,'<div id="verdict" class="extract"','<p>Tab-only comparison, not proof of identity or time.</p><div id="verdict" class="extract"')
    s=replace1(s,'../judge-v2/index.html','index.html')
    s=replace1(s,'Open preserved v2 replay →','Open v4’s real evidence desk →')
    s=replace1(s,'In v2, choose the recorded team tab. No network connection is required for its saved evidence.','The separate real desk starts with three recorded team payments; only its live button contacts Horizon.')
    s=replace1(s,'Field notes / 03','Field notes / 04')
    (D/'puzzle.html').write_text(s)
def read(f):return (D/f).read_text()
assemble('index.html','Real evidence','real.in',{'@@LIVE@@':read('live.js')})
assemble('lenses.html','Four lenses','lenses.in')
assemble('csv.html','Your CSV','csv.in',{'@@ENGINE@@':read('csv_engine.js'),'@@EXAMPLE@@':J((B/'team-proof-v1/as-executed-v1.csv').read_bytes().decode())})
puzzle()
print('Built index.html, puzzle.html, lenses.html and csv.html.')
