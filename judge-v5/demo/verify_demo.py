#!/usr/bin/env python3
"""Offline verification of delivered MP4, source-page pins, captioned decoded frames, and action audit.
Usage: python3 demo/verify_demo.py [demo-directory]. Only ffmpeg, ffprobe and Pillow required.
Does not re-run the live check or perform any network request.
"""
from pathlib import Path
from io import BytesIO
from PIL import Image, ImageChops, ImageStat
import hashlib, json, statistics, subprocess, sys
d=Path(sys.argv[1]).resolve() if len(sys.argv)>1 else Path(__file__).resolve().parent
j=json.loads((d/'capture-evidence.json').read_text());v=d/'payout-proof-demo.mp4'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
assert sha(v)==j['video_sha256']
assert all(sha(d.parent/(k+'.html'))==s for k,s in j['site_page_sha256'].items())
info=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_streams','-show_format','-of','json',str(v)]))
assert len(info['streams'])==1
st=info['streams'][0];assert (st['codec_name'],st['width'],st['height'])==('h264',1280,720) and float(info['format']['duration'])==48
assert len(j['actual_live_get_paths'])>0 and j['live_result'].startswith(('UNVERIFIED','MATCHED')) and not j['unexpected_requests'] and not j['page_errors']
assert j['export']['exceptions']==1 and j['export']['sha256']==sha(d/'sample-exception.json')
actions='\n'.join(x['event'] for x in j['actions']);assert all(x in actions for x in ['click #cutB','click #live','type #ref = 7012','type #memo = AWARD/12','click #apply','click #run','click #downloadReport','download completed'])
raw=subprocess.check_output(['ffmpeg','-v','error','-i',str(v),'-vf','crop=1280:622:0:0,scale=160:78','-pix_fmt','gray','-f','rawvideo','-threads','1','-'])
n=160*78;frames=[Image.frombytes('L',(160,78),raw[i:i+n]) for i in range(0,len(raw),n)]
freq=len(frames)/48;assert len(frames)==int(st['nb_frames'])
sd=[ImageStat.Stat(f).stddev[0] for f in frames];assert min(sd)>8,'blank/flat browser frame'
motion=[]
for a,b in [(0,8),(8,15),(15,27),(27,35),(35,48)]:
 i,k=round(a*freq),round(b*freq)
 # Exclude editorial caption and progress bar; quantify larger in-page changes.
 delta=[ImageStat.Stat(ImageChops.difference(frames[h-1],frames[h])).mean[0] for h in range(i+1,k)]
 count=sum(q>0.55 for q in delta)
 assert count>=2,(a,b,count)
 motion.append({'seconds':[a,b],'frames_with_visible_browser_area_change':count})
for m in j['storyboard']:
 name=m['marker'];im=Image.open(d/(name+'.webp'));assert im.size==(1280,720);assert m['caption'] in (d/'captions.vtt').read_text()
 sheet=Image.open(d/'storyboard.webp');assert sheet.size==(1280,1540)
print(json.dumps({'video_sha256':sha(v),'frames_decoded':len(frames),'duration_s':48,'min_browser_plane_luma_sd':round(min(sd),2),'all_source_pins_match':True,'checked_storyboard_frames':len(j['storyboard']),'chapters':motion},indent=2))
