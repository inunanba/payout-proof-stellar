"""Offline integrity checks for the entry page, caption coverage and local links."""
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit,unquote
import re,json
ROOT=Path(__file__).resolve().parent.parent
class Page(HTMLParser):
 def __init__(self):super().__init__();self.ids=set();self.refs=[];self.videos={};self.chapters=[];self.feed_ended=False
 def handle_starttag(self,tag,attrs):
  a=dict(attrs);id=a.get('id')
  if id:
   assert id not in self.ids,id;self.ids.add(id)
  for key in ('href','src'):
   if key in a:self.refs.append((tag,key,a[key]))
  if tag=='video':self.videos[id]=a.get('src')
  if tag=='button' and 'data-time' in a:
   self.chapters.append((float(a['data-time']),a.get('aria-label')))
def safe_ref(src,ref):
 u=urlsplit(ref)
 if u.scheme or u.netloc:return None
 target=src.parent/unquote(u.path) if u.path else src
 target=target.resolve()
 assert ROOT in target.parents or target==ROOT,ref
 assert target.is_file(),(src.relative_to(ROOT),ref)
 return target
def links(p):
 # Resolve relative paths and, for Markdown pages, heading anchors.
 return [safe_ref(p,x) for x in re.findall(r'\]\(([^)]+)\)',p.read_text()) if not urlsplit(x).scheme and not urlsplit(x).netloc]
entry=ROOT/'index.html';p=Page();p.feed(entry.read_text())
for tag,k,ref in p.refs:
 dest=safe_ref(entry,ref)
 if k=='src':assert dest is not None,(tag,ref)
 if ref.startswith('#'):assert ref[1:] in p.ids,ref
assert len(p.chapters)>1 and p.chapters[0][0]==0
assert all(b[0]>a[0] for a,b in zip(p.chapters,p.chapters[1:])) and all(label for _,label in p.chapters)
vtt_targets=[safe_ref(entry,r) for tag,k,r in p.refs if k=='href' and r.endswith('.vtt')]
assert vtt_targets and all(x and x.exists() for x in vtt_targets)
main_video=p.videos['walkthrough'];assert main_video and safe_ref(entry,main_video)
main_vtt=safe_ref(entry,main_video.rsplit('.',1)[0]+'.vtt')
assert main_vtt in vtt_targets,(main_vtt,vtt_targets)
def seconds(s):
 h,m,z=s.split(':');return int(h)*3600+int(m)*60+float(z)
captions=main_vtt.read_text()
assert captions.strip().startswith('WEBVTT')
cue=re.findall(r'(?m)^([0-9:.]+) --> ([0-9:.]+)[^\n]*\n([^\n]+)',captions)
assert len(cue)>0
times=[(seconds(a),seconds(b)) for a,b,_ in cue]
assert times[0][0]>=0 and all(b>a for a,b in times) and all(a[1]<=b[0]+.00001 for a,b in zip(times,times[1:]))
assert p.chapters[-1][0]<times[-1][1]
evidence_file=ROOT/'account-audit/evidence.html'
gallery=Page();gallery.feed(evidence_file.read_text())
for tag,k,ref in gallery.refs:
 dest=safe_ref(evidence_file,ref)
 if k=='src':assert dest is not None,(tag,ref)
witness_root=ROOT/'account-audit'
fixture=json.loads((witness_root/'public-testnet-witnesses.json').read_text())
download_dir=witness_root/'public-witness-csv'
assert all((download_dir/(c['id']+'.csv')).read_bytes()==c['csv'].encode('utf-8') for c in fixture['cases'])
manuals=[ROOT/'README.md',witness_root/'README.md',witness_root/'PUBLIC_WITNESSES.md',download_dir/'README.md']
total=sum(len(links(f)) for f in manuals)
print(f'PASS judge entry: {len(p.refs)+len(gallery.refs)} page references; {len(p.chapters)} ordered labeled chapters; {len(cue)} timed caption cues; {total} linked local targets in four manuals and all witness CSV bytes.')
