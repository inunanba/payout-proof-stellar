"""Build six portable Payout Proof pages offline from pinned v4 HTML and v5 sources."""
import argparse,base64,hashlib,html,re
from pathlib import Path
D=Path(__file__).resolve().parent
parser=argparse.ArgumentParser()
parser.add_argument('--baseline',type=Path)
arg=parser.parse_args()
B=arg.baseline or (D.parent if (D.parent/'judge-v4/index.html').exists() else D.parent/'baseline')
V=B/'judge-v4'
PINS={'index.html':'19efff093e53e97a5940ae1f18345eb46910410e57667b33985f0c4e1d589828','csv.html':'0f9b9c92a37c571a6426e79634bd4eb954a471fd2dcc360c3ba882d696393a32','lenses.html':'6daef934e6faa3cd9a0c6a317ec9bb073b350bef28f150d6aa9abd49631d391c','puzzle.html':'df533bf5de41c974bce4b24d53ce5b50486acc97e098b2e9c0aaa5212306883d'}
pages=[('index','Real receipts','Team archive','Was every prize paid?'),('tamper','Tamper lab','Archived copy','Tamper with a copy'),('puzzle','Prize puzzle','Fictional puzzle','The equal-total puzzle'),('lenses','Four lenses','Teaching fixtures','Four competing lenses'),('csv','Team CSV','Your CSV × archive','Compare your CSV'),('observations','Your inputs','Local inputs','Compare independent observations')]
def sha(b):return hashlib.sha256(b).hexdigest()
def read(f):return (D/f).read_text()
def parts(raw,tag):return re.findall('<'+tag+'>(.*?)</'+tag+'>',raw,re.S|re.I)
def replace(s,a,b):
    assert s.count(a)==1,(a[:110],s.count(a));return s.replace(a,b)
def source(f):
    raw=(V/f).read_bytes();assert sha(raw)==PINS[f],(f,sha(raw));return raw.decode()
def nav(here):
    return '<nav class="route v5route" aria-label="Payout workbench">'+''.join('<a href="'+slug+'.html"'+(' aria-current="page"' if here==slug else '')+'><span class="n" aria-hidden="true">'+str(i).zfill(2)+'</span>'+label+'</a>' for i,(slug,label,_,_) in enumerate(pages,1))+'</nav>'
def mast(slug,label):
    live=('<a id="liveBadge" class="liveChip" data-state="idle" href="#livePanel" aria-live="polite">Live: not checked</a>' if slug=='index' else '')
    return '<header class="mast v5mast"><div class="mastin"><a class="brand" href="index.html"><span class="mark" aria-hidden="true">P</span>Payout Proof</a><div class="context"><span id="sourceChip" class="sourceChip">'+label+'</span>'+live+'</div></div></header>'
def foot(slug):
    idx=[p[0] for p in pages].index(slug);next_,label,*_=pages[(idx+1)%len(pages)]
    return '<footer class="routefoot"><a href="index.html#deep">↖ Guided tour</a><a href="'+next_+'.html">'+('Back to real receipts' if idx==len(pages)-1 else 'Next: '+label)+' →</a></footer>'
def wrap(slug,title,body,css):
    # Replace inherited fixed inline styles with stylesheet selectors; no unsafe-inline.
    attr_styles={}
    def strip(m):
        val=m[1];v='v5style'+str(attr_styles.setdefault(val,len(attr_styles)));return ' data-v5-style="'+v+'"'
    body=re.sub(r' style="([^"]*)"',strip,body)
    css+=''.join('[data-v5-style="v5style'+str(v)+'"]{'+k+'}' for k,v in attr_styles.items())
    def pin(s):return "'sha256-"+base64.b64encode(hashlib.sha256(s.encode()).digest()).decode()+"'"
    scripts=parts(body,'script');assert scripts
    csp="default-src 'none'; script-src "+' '.join(pin(s) for s in scripts)+"; style-src "+pin(css)+"; connect-src "+('https://horizon-testnet.stellar.org' if slug=='index' else "'none'")+"; img-src 'none'; font-src 'none'; object-src 'none'; frame-src 'none'; form-action 'none'; base-uri 'none'"
    return '<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="referrer" content="no-referrer"><meta http-equiv="Content-Security-Policy" content="'+csp+'"><title>'+html.escape(title)+' · Payout Proof</title><style>'+css+'</style></head><body>'+body+'</body></html>\n'
deskcss=parts(source('index.html'),'style')[0];supp=read('v5.css')
for slug,label,provenance,title in pages:
    if slug in ['tamper','observations']:
        body=read(slug+'.in').replace('@@NAV@@',nav(slug)).replace('@@FOOT@@',foot(slug)).replace('@@CLI@@','node verify_report.cjs expected.csv observations.json exception-report.json')
        if slug=='tamper':
            body=body.replace('@@TAMPER@@',read('tamper.js'));body=replace(body,'</main>',foot(slug)+'</main>')
        else:
            body=body.replace('@@OBSENGINE@@',read('obs_engine.js')).replace('@@OBSUI@@',read('observations_ui.js'))
        css=deskcss
    else:
        raw=source(slug+'.html');css=parts(raw,'style')[0];body=raw.split('<main',1)[1].split('</body>',1)[0];body='<main'+body
        body=replace(body,'</main>',foot(slug)+'</main>')
        if slug!='puzzle':body,n=re.subn('<nav class="route".*?</nav>',lambda m:nav(slug),body,count=1,flags=re.S);assert n==1
        else:
            body,n=re.subn(r'<p style="margin-bottom:6px">.+?</p>',lambda m:nav(slug),body,count=1,flags=re.S);assert n==1
            body=body.replace('Open v4’s real evidence desk','Open the real evidence desk')
        if slug=='index':
            body=replace(body,'</p></header>','</p><div class="tour-choice"><a href="#quick">30-second tour ↓</a><a href="#deep">3-minute walkthrough ↓</a></div></header>')
            body=replace(body,'<section class="block" aria-labelledby="liveTitle">','<section class="block" id="livePanel" aria-labelledby="liveTitle">')
            body,n=re.subn(r'<section class="block" aria-labelledby="tour">.*?</section>',lambda m:read('tours.in'),body,count=1,flags=re.S);assert n==1
            start=body.index("$('live').onclick=async()=>")
            rawjs=body[start:body.index('</script>',start)]
            rawjs=replace(rawjs,"$('live').onclick=async()=>{","""let liveEpoch=0;function badge(state,text,detail){const b=$('liveBadge');b.dataset.state=state;b.textContent=text;b.title=detail||text;b.setAttribute('aria-label',detail?text+'. '+detail:text)}function resetFresh(){liveEpoch++;badge('idle','Live: not checked');$('liveState').textContent='Not checked live · You are viewing the saved evidence.';$('liveDetails').replaceChildren();$('live').disabled=false}window.addEventListener('pageshow',e=>{if(e.persisted)resetFresh()});$('live').onclick=async()=>{const epoch=++liveEpoch;badge('checking','Live: checking…');""")
            rawjs=replace(rawjs,'await StellarV4Live.recheck();','await StellarV4Live.recheck();if(epoch!==liveEpoch)return;')
            rawjs=replace(rawjs,"$('liveDetails').append(d)}catch(e){","$('liveDetails').append(d);badge('matched','Live: MATCHED · 3/3',result.asOfUTC+' · 3 transactions, 3 operations, '+c.ledgerIdentities+' ledger identities. Point checks only.')}catch(e){if(epoch!==liveEpoch)return;badge('unverified','Live: UNVERIFIED');")
            rawjs=replace(rawjs,"finally{$('live').disabled=false}","finally{if(epoch===liveEpoch)$('live').disabled=false}")
            body=body[:start]+rawjs+body[body.index('</script>',start):];body=body.replace('Payout Proof / v4','Payout Proof / v5')
        if slug=='csv':
            body+='''<script>(()=>{const chip=document.getElementById('sourceChip'),input=document.getElementById('csvText');const from=f=>{chip.textContent=f?'Team CSV × archive':'Your CSV × archive'};from(true);input.addEventListener('input',()=>from(false));document.getElementById('csvFile').addEventListener('change',()=>from(false));document.getElementById('example').addEventListener('click',()=>from(true))})();</script>'''
            body=replace(body,'<div class="hero">','<p class="chooser">Have your own observations as well as a plan? <a href="observations.html">Compare both on this device →</a></p><div class="hero">')
    assert not re.search(r'@@[A-Z]+@@',body),(slug,'unresolved token')
    text=wrap(slug,title,mast(slug,provenance)+body,css+'\n'+supp)
    (D/(slug+'.html')).write_text(text)
    print(slug+'.html',sha(text.encode()))
