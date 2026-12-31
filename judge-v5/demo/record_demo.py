#!/usr/bin/env python3
"""Record real UI operations. No browser fixtures, injected results, data writes or payment APIs.
Usage: python3 demo/record_demo.py --chromium /path/to/chromium [--site judge-v5] [--out demo]
Requires Python 3, Playwright, Pillow, ffmpeg/ffprobe with libx264, and DejaVu Sans.
The editor captures actual browser frames at actions and during scroll/pointer movement.
Reading holds reuse the last captured browser frame. Presentation time is editorial, not live timing.
"""
import argparse, contextlib, functools, hashlib, http.server, io, json, math, re, subprocess as sp, threading
from pathlib import Path
from urllib.parse import urlsplit
from PIL import Image, ImageDraw, ImageFont, ImageStat
from playwright.sync_api import sync_playwright, expect
D=Path(__file__).resolve().parent
ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--chromium',required=True);ap.add_argument('--site',type=Path,default=D.parent);ap.add_argument('--out',type=Path,default=D);ap.add_argument('--fps',type=int,default=8);args=ap.parse_args();site=args.site.resolve();out=args.out.resolve();out.mkdir(parents=True,exist_ok=True)
W,H,VIEW=1280,720,622
FPS=args.fps
NAVY='#0c2430';INK='#f0f7f4';MINT='#baf2bd';SUB='#9fb8bb'
def font(name,size):
 return ImageFont.truetype('/usr/share/fonts/truetype/dejavu/'+name+'.ttf',size)
hfont=font('DejaVuSans',23); lfont=font('DejaVuSansMono-Bold',14); smfont=font('DejaVuSansMono',13)
S=[(0,4,'01 / ARCHIVE','Three prizes on Stellar testnet. Should the organizer send the last one again?'),
   (4,8,'01 / ARCHIVE','Cutoff A shows only two. The third receipt is outside this window.'),
   (8,11,'02 / RECHECK','At cutoff B, the original third payment appears. The replay does not resend.'),
   (11,15,'02 / RECHECK','Live point check: contacting the public Stellar testnet.'),
   (15,20,'03 / FICTION','In this fictional batch, 60 XLM balances, but only 10 of 12 prizes match.'),
   (20,24,'03 / FICTION','Change the simulated operation reference and its memo.'),
   (24,27,'03 / FICTION','Now all 12 match. The total never changed; the evidence did.'),
   (27,31,'04 / FOUR LENSES','The total, the success list and the memo hide different problems.'),
   (31,35,'04 / FOUR LENSES','Drop a page: missing evidence is not proof of a missed payment.'),
   (35,39,'05 / LOCAL CSV','Edit one planned amount by one stroop: 0.0000001 XLM.'),
   (39,44,'05 / LOCAL CSV','DEMO-01: 5.0000001 XLM planned, but only 5.0000000 XLM observed.'),
   (44,46,'05 / LOCAL CSV','Export one exception, not the entire list.'),
   (46,48,'05 / LOCAL CSV','Check the original receipt. Do not rerun the batch.')]
marks=[(6,'01-cutoff-a'),(9.25,'02-cutoff-b'),(14,'03-live'),(17,'04-fiction-before'),(25.75,'05-fiction-after'),(33,'06-four-lenses'),(42,'07-one-stroop'),(46.5,'08-export')]
def stamp(t):return f'00:00:{int(t):02d}.{round((t%1)*1000):03d}'
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
class Silent(http.server.SimpleHTTPRequestHandler):
 def log_message(self,*a):pass
page_pins={name:sha(site/(name+'.html')) for name in ['index','puzzle','lenses','csv']}
with contextlib.ExitStack() as stack:
 server=stack.enter_context(http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(Silent,directory=str(site))))
 threading.Thread(target=server.serve_forever,daemon=True).start();stack.callback(server.shutdown);origin='http://127.0.0.1:'+str(server.server_address[1])
 pw=stack.enter_context(sync_playwright());browser=pw.chromium.launch(executable_path=args.chromium,chromium_sandbox=True,headless=True);stack.callback(browser.close)
 ctx=browser.new_context(viewport={'width':W,'height':VIEW},reduced_motion='reduce',accept_downloads=True,service_workers='block');p=ctx.new_page()
 actions=[];requests=[];errors=[];blocked=[];live='';dl_meta={};story=[]
 p.on('pageerror',lambda e:errors.append(str(e)))
 # The archives are first-party local pages. All nonlocal requests must be from the explicit
 # read-only button to fixed IDs; no mocks, proxy substitutions or TLS overrides.
 index=(site/'index.html').read_text()
 allowed={'/'}|{'/ledgers/'+n for n in re.findall(r'\b63835[0-9]{2}\b',index)}|{'/operations/'+n for n in re.findall(r'\b[1-9][0-9]{15,17}\b',index)}|{'/transactions/'+n for n in re.findall(r'\b[a-f0-9]{64}\b',index)}
 def guard(route):
  req=route.request;q=urlsplit(req.url)
  if req.method=='GET' and not req.post_data and (req.url.startswith(origin+'/') or (q.scheme=='https' and q.netloc=='horizon-testnet.stellar.org' and not q.query and q.path in allowed)):
   if not req.url.startswith(origin+'/'):requests.append(q.path)
   route.continue_()
  else:blocked.append(req.url);route.abort()
 ctx.route('**/*',guard);p.set_default_timeout(12000)
 log=lambda what:actions.append({'at_s':round(t/FPS,3),'event':what})
 t=0;pos=[1100,54];shot=None;markimages={};progress=-1;flash=-200
 video=out/'payout-proof-demo.mp4'
 proc=sp.Popen(['ffmpeg','-nostdin','-hide_banner','-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r',str(FPS),'-i','-','-an','-c:v','libx264','-preset','veryslow','-threads','2','-crf','31','-x264-params','keyint=384:scenecut=0','-force_key_frames','0,15,27,35','-pix_fmt','yuv420p','-movflags','+faststart',str(video)],stdin=sp.PIPE)
 def refresh():
  global shot
  shot=Image.open(io.BytesIO(p.screenshot(animations='disabled'))).convert('RGB')
 def draw():
  global t
  sec=t/FPS
  s=next(x for x in S if x[0]<=sec<x[1])
  fr=Image.new('RGB',(W,H),NAVY);fr.paste(shot,(0,0));g=ImageDraw.Draw(fr)
  x,y=pos
  if 0<=x<W-2 and 0<=y<VIEW-4:
   if 0<=t-flash<4:g.ellipse((x-12,y-12,x+12,y+12),outline='#d18d1a',width=3)
   g.polygon([(x,y),(x+1,y+19),(x+6,y+14),(x+10,y+22),(x+14,y+20),(x+10,y+13),(x+18,y+12)],fill='#172a29',outline='white',width=2)
  # Bottom editorial caption is outside the browser, not an altered result.
  g.rectangle((0,VIEW,W,VIEW+2),fill='#407567')
  g.text((32,VIEW+14),s[2],font=lfont,fill=MINT)
  g.text((W-32,VIEW+14),f'PAYOUT PROOF    /    00:{int(sec):02d} / 00:48',font=smfont,fill=SUB,anchor='ra')
  g.text((32,VIEW+40),s[3],font=hfont,fill=INK)
  g.rectangle((0,H-3,round((t+1)/(48*FPS)*W),H),fill=MINT)
  for when,name in marks:
   if t==round(when*FPS):markimages[name]=fr.copy();story.append({'time':when,'frame':t,'marker':name,'caption':s[3]})
  proc.stdin.write(fr.tobytes());t+=1
 def hold(until):
  while t<round(until*FPS):draw()
 def scroll(sel,top=58,frames=4):
  y0,y1=p.locator(sel).first.evaluate('(e,top)=>[window.scrollY,Math.max(0,Math.min(window.scrollY+e.getBoundingClientRect().top-top,document.documentElement.scrollHeight-innerHeight))]',top)
  for i in range(1,frames+1):
   q=i/frames;q=q*q*(3-2*q);p.evaluate("y=>window.scrollTo({top:y,behavior:'instant'})",y0+(y1-y0)*q);refresh();draw()
 def mouse(sel,steps=4):
  a=p.locator(sel).first;box=a.bounding_box();assert box,sel
  dest=[round(box['x']+box['width']*.53),round(box['y']+box['height']*.5)];assert 0<=dest[1]<VIEW,(sel,dest,VIEW)
  start=list(pos)
  for i in range(1,steps+1):
   w=i/steps;pos[:]=[round(start[n]+(dest[n]-start[n])*w) for n in (0,1)]
   p.mouse.move(*pos);refresh();draw()
 def click(sel,steps=4):
  global flash
  mouse(sel,steps);p.mouse.click(*pos);flash=t;log('click '+sel);refresh();draw()
 def go(name):
  log('open '+name);p.goto(origin+'/'+name+'.html',wait_until='load');p.mouse.move(1100,54);pos[:]=[1100,54];refresh()
 def typeval(sel,value):
  global flash
  mouse(sel,3);p.mouse.click(*pos);flash=t;p.keyboard.press('Control+A')
  for c in value:p.keyboard.type(c);refresh();draw()
  log('type '+sel+' = '+value)
 try:
  go('index');assert p.locator('#count').inner_text().replace(' ','')=='2/3';hold(1.5)
  scroll('#cutA',210,6);hold(4);mouse('#cutA',4);hold(6.75);mouse('#cutB',6);hold(8);click('#cutB',1);assert p.locator('#count').inner_text().replace(' ','')=='3/3';hold(10)
  scroll('#live',130,5);mouse('#live',3);hold(11);click('#live',1)
  expect(p.locator('#live')).to_be_enabled(timeout=60000);live=p.locator('#liveState').inner_text().strip();assert live.startswith(('MATCHED','UNVERIFIED')),live;assert requests,'Live checker did not perform its fixed testnet GET';assert not blocked,blocked
  S[3]=(11,15,'02 / RECHECK',('Live point check agrees with the archived records. No transfer was made.' if live.startswith('MATCHED') else 'Live check: UNVERIFIED. A failed read is not evidence of nonpayment.'))
  log('live result: '+live);refresh();hold(15)
  go('puzzle');assert '10 / 12' in p.locator('#matched').inner_text() and '60 / 60' in p.locator('#totals').inner_text();scroll('#matched',110,4);hold(18.5)
  scroll('#ref',100,6);typeval('#ref','7012');typeval('#memo','AWARD/12');scroll('#apply',220,3);hold(23.375);click('#apply',2);assert '12 / 12' in p.locator('#matched').inner_text();scroll('#matched',110,4);hold(27)
  go('lenses');scroll('#caseBtns',54,3);click('[data-case="2"]',4);assert len(p.locator('#lenses .card').all())==4;hold(30.5);mouse('[data-case="4"]',4);click('[data-case="4"]',1);assert 'UNVERIFIED' in p.locator('#lenses').inner_text();refresh();hold(35)
  go('csv');scroll('#csvText',48,4);a=p.locator('#csvText');x=a.input_value();target='5.0000000,text';assert x.count(target)==1;idx=x.index(target)+8
  # Use the textarea selection API to position the actual keyboard cursor on the final decimal;
  # only browser keyboard input changes the CSV. Retain the actual control and origin.
  mouse('#csvText',3);p.mouse.click(*pos);a.evaluate('(e,i)=>{e.focus();e.setSelectionRange(i,i+1)}',idx);refresh();draw();hold(37);p.keyboard.type('1');assert a.input_value()==x.replace(target,'5.0000001,text');log('type 1 into final fractional digit of DEMO-01 amount');refresh();draw();scroll('#run',170,4);hold(39)
  click('#run',3);expect(p.locator('#csvState')).to_contain_text('1 mismatch');row=p.locator('#csvRows details summary');assert row.count()==1;scroll('#csvRows details',240,4);click('#csvRows details summary',4);diff=p.locator('#csvRows').inner_text();assert '5.0000001' in diff and '5.0000000' in diff,diff;hold(43)
  scroll('#downloadReport',90,4);mouse('#downloadReport',3);hold(44)
  with p.expect_download() as dl:click('#downloadReport',1)
  saved=dl.value;data=Path(saved.path()).read_bytes();report=json.loads(data);assert len(report['report']['exceptions'])==1 and p.evaluate('r=>StellarCsv.verifyExceptionReport(r)',report);dl_meta={'filename':saved.suggested_filename,'bytes':len(data),'sha256':hashlib.sha256(data).hexdigest(),'exceptions':1};log('download completed: '+saved.suggested_filename);refresh();hold(48)
  assert t==FPS*48 and not errors and not blocked,(t,errors,blocked)
  assert page_pins=={name:sha(site/(name+'.html')) for name in page_pins},'UI changed during capture; record again'
  (out/'sample-exception.json').write_bytes(data)
 finally:
  proc.stdin.close();ret=proc.wait();assert ret==0,ret
 proof=json.loads(sp.check_output(['ffprobe','-v','error','-show_entries','stream=codec_name,width,height,nb_frames,r_frame_rate:format=duration,size','-of','json',str(video)]))
 assert float(proof['format']['duration'])==48 and proof['streams'][0]['codec_name']=='h264' and int(proof['streams'][0]['nb_frames'])==48*FPS
 # Decode the published bitstream, not just the capture buffer, for storyboard and no-black checks.
 sheet=Image.new('RGB',(640*2,385*4),NAVY);ss=ImageDraw.Draw(sheet)
 for i,(when,name) in enumerate(marks):
  raw=sp.check_output(['ffmpeg','-v','error','-ss',str(when),'-i',str(video),'-frames:v','1','-f','image2pipe','-vcodec','png','-threads','1','-']);im=Image.open(io.BytesIO(raw)).convert('RGB');assert sum(ImageStat.Stat(im.crop((0,0,W,VIEW))).stddev)>15
  im.save(out/(name+'.webp'),quality=82,method=6);xy=((i%2)*640,(i//2)*385);sheet.paste(im.resize((640,360),Image.Resampling.LANCZOS),xy);ss.text((xy[0]+12,xy[1]+363),f'{when:05.2f}s   /   {name}',font=smfont,fill=MINT)
 sheet.save(out/'storyboard.webp',quality=86,method=6)
 (out/'captions.vtt').write_text('WEBVTT\n\n'+'\n\n'.join(f'{stamp(a)} --> {stamp(b)}\n{c}' for a,b,_,c in S)+'\n')
 (out/'capture-evidence.json').write_text(json.dumps({'format':'payout-proof-screen-demo-v1','duration_note':'Edited original browser operations, not a real-time performance benchmark.','chromium':browser.version,'viewport':[W,VIEW],'site_page_sha256':page_pins,'video_sha256':sha(video),'probe':proof,'live_result':live,'actual_live_get_paths':requests,'unexpected_requests':blocked,'page_errors':errors,'export':dl_meta,'actions':actions,'storyboard':story},indent=2)+'\n')
 print(json.dumps({'video':str(video),'probe':proof,'live':live,'export':dl_meta,'video_sha256':sha(video)}))
