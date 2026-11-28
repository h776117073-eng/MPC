#!/usr/bin/env python3
"""Render the first Pip & Pals preschool short from generated local artwork and offline audio."""
from __future__ import annotations
import subprocess, wave, json
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageEnhance

ROOT=Path(__file__).resolve().parent
ASSETS=ROOT/"assets"; SCENES=ROOT/"scenes"; AUDIO=ROOT/"audio"
OUT=ROOT/"Farmyard_Freeze_Dance.mp4"; THUMB=ROOT/"thumbnail.png"
W,H,FPS=1080,1920,30
DURATION=31.066667; SEG_DUR=4.2; SR=48000
FONT_PATH="/usr/share/fonts/truetype/noto/NotoSans-Black.ttf"
FONT=ImageFont.truetype(FONT_PATH,86)
FONT_LARGE=ImageFont.truetype(FONT_PATH,114)
FONT_SMALL=ImageFont.truetype(FONT_PATH,42)

shots=[
 {"image":"farm_poster_b.png","focus":(0.50,0.49),"title":"FARMYARD","subtitle":"FREEZE DANCE!","voice":"Come dance with Pip and Pals!","start":0.25,"hold":False},
 {"image":"farm_poster_c.png","focus":(0.35,0.48),"title":"STOMP LIKE","subtitle":"A COW!","voice":"Stomp like a cow!","start":4.45,"hold":False},
 {"image":"farm_poster_a.png","focus":(0.73,0.50),"title":"WIGGLE LIKE","subtitle":"A PIG!","voice":"Wiggle like a pig!","start":8.65,"hold":False},
 {"image":"farm_poster_c.png","focus":(0.23,0.76),"title":"WADDLE LIKE","subtitle":"A DUCK!","voice":"Waddle like a duck!","start":12.85,"hold":False},
 {"image":"farm_poster_b.png","focus":(0.53,0.61),"title":"DANCE, DANCE","subtitle":"DANCE!","voice":"Dance, dance, dance!","start":17.05,"hold":False},
 {"image":"farm_poster_a.png","focus":(0.49,0.54),"title":"READY...","subtitle":"FREEZE!","voice":"Freeze!","start":21.25,"hold":True},
 {"image":"farm_poster_c.png","focus":(0.50,0.50),"title":"CAN YOU","subtitle":"FREEZE?","voice":"Can you freeze?","start":25.45,"hold":False},
 {"image":"farm_poster_b.png","focus":(0.50,0.54),"title":"YOU DID","subtitle":"IT!","voice":"You did it!","start":29.65,"hold":False}
]

def run(cmd):
 print("$"," ".join(cmd[:8]),flush=True)
 subprocess.run(cmd,check=True)

def fit_focus(src,center=(0.5,0.5)):
 sw,sh=src.size; ratio=W/H
 if sw/sh>ratio:
  cw=int(sh*ratio); cx=int(center[0]*sw); left=max(0,min(sw-cw,cx-cw//2))
  src=src.crop((left,0,left+cw,sh))
 else:
  ch=int(sw/ratio); cy=int(center[1]*sh); top=max(0,min(sh-ch,cy-ch//2))
  src=src.crop((0,top,sw,top+ch))
 return src.resize((W,H),Image.Resampling.LANCZOS)

def add_scene(index,shot):
 img=fit_focus(Image.open(ASSETS/shot["image"]).convert("RGB"),shot["focus"])
 img=ImageEnhance.Color(img).enhance(1.08)
 img=ImageEnhance.Contrast(img).enhance(1.035)
 img=img.convert("RGBA")
 veil=Image.new("RGBA",(W,H),(0,0,0,0)); vd=ImageDraw.Draw(veil)
 for y in range(540): vd.line((0,y,W,y),fill=(9,42,70,int(105*(1-y/540))))
 img=Image.alpha_composite(img,veil); d=ImageDraw.Draw(img)
 d.rounded_rectangle((62,70,1018,151),radius=38,fill=(11,72,91,218),outline=(255,255,255,215),width=4)
 brand="PIP & PALS PLAYTIME"; bf=ImageFont.truetype(FONT_PATH,35); bb=d.textbbox((0,0),brand,font=bf)
 d.text(((W-(bb[2]-bb[0]))//2,85),brand,font=bf,fill=(255,255,255,255))
 d.rounded_rectangle((52,205,1028,515),radius=54,fill=(4,39,71,218),outline=(255,255,255,240),width=6)
 f1=FONT; f2=FONT_LARGE
 b1=d.textbbox((0,0),shot["title"],font=f1,stroke_width=2)
 b2=d.textbbox((0,0),shot["subtitle"],font=f2,stroke_width=2)
 d.text(((W-(b1[2]-b1[0]))//2,245),shot["title"],font=f1,fill="white",stroke_width=3,stroke_fill=(7,46,72,255))
 d.text(((W-(b2[2]-b2[0]))//2,365),shot["subtitle"],font=f2,fill=(255,221,75,255),stroke_width=4,stroke_fill=(7,46,72,255))
 d.rounded_rectangle((150,1745,930,1845),radius=42,fill=(255,255,255,225),outline=(17,89,113,230),width=4)
 small="MOVE WITH PIP & PALS!" if index not in (5,7) else ("HOLD STILL!" if index==5 else "SEE YOU NEXT TIME!")
 sf=ImageFont.truetype(FONT_PATH,42); sb=d.textbbox((0,0),small,font=sf)
 d.text(((W-(sb[2]-sb[0]))//2,1770),small,font=sf,fill=(10,66,91,255))
 for x,y,r,c in [(90,650,19,(255,220,75,245)),(985,700,16,(255,255,255,235)),(100,1250,13,(255,156,62,240)),(970,1335,18,(255,220,75,245))]:
  d.ellipse((x-r,y-r,x+r,y+r),fill=c); d.ellipse((x-r//3,y-r//3,x+r//3,y+r//3),fill=(255,255,255,200))
 if shot["hold"]:
  d.rounded_rectangle((310,650,770,785),radius=48,fill=(255,220,72,245),outline="white",width=7)
  pf=ImageFont.truetype(FONT_PATH,70); t="STOP!"; pb=d.textbbox((0,0),t,font=pf)
  d.text(((W-(pb[2]-pb[0]))//2,680),t,font=pf,fill=(16,61,82,255))
 p=SCENES/f"scene_{index+1:02d}.png"; img.convert("RGB").save(p); return p

def synth_music(path):
 n=int(SR*DURATION); audio=np.zeros(n,dtype=np.float32); bpm=116; beat=60/bpm
 melody=[72,76,79,84,79,76,74,79,72,76,79,84,83,79,76,74,69,72,76,81,76,72,71,74,65,69,72,77,76,72,69,67]
 def hz(m): return 440.0*(2.0**((m-69)/12.0))
 for j,midi in enumerate(melody*5):
  t0=j*beat/2
  if t0>=DURATION: break
  length=min(.27,DURATION-t0); count=int(length*SR); t=np.arange(count,dtype=np.float32)/SR; f=hz(midi)
  env=np.exp(-t*8.5); tone=(np.sin(2*np.pi*f*t)+.28*np.sin(4*np.pi*f*t)+.08*np.sin(6*np.pi*f*t))*env
  start=int(t0*SR); audio[start:start+count]+=.12*tone
 rng=np.random.default_rng(20261129)
 for b in range(int(DURATION/beat)+1):
  t0=b*beat
  if t0>=DURATION: break
  count=min(int(.16*SR),n-int(t0*SR)); t=np.arange(count,dtype=np.float32)/SR
  kick=np.sin(2*np.pi*(78-30*t/.16)*t)*np.exp(-t*23); start=int(t0*SR); audio[start:start+count]+=.16*kick
  if b%2:
   clen=min(int(.075*SR),n-start); noise=rng.normal(0,1,clen).astype(np.float32); decay=np.exp(-np.arange(clen,dtype=np.float32)/SR*45); audio[start:start+clen]+=.018*noise*decay
 fade=int(.8*SR); audio[:fade]*=np.linspace(0,1,fade); audio[-fade:]*=np.linspace(1,0,fade)
 audio=np.tanh(audio*1.35)*.65; stereo=np.column_stack([audio,audio]); pcm=(stereo*32767).astype("<i2")
 with wave.open(str(path),"wb") as wf:
  wf.setnchannels(2); wf.setsampwidth(2); wf.setframerate(SR); wf.writeframes(pcm.tobytes())

def main():
 SCENES.mkdir(exist_ok=True); AUDIO.mkdir(exist_ok=True)
 scenes=[]
 for i,shot in enumerate(shots):
  p=SCENES/f"scene_{i+1:02d}.png"; scenes.append(p if p.exists() else add_scene(i,shot))
 music=AUDIO/"original_playful_instrumental.wav"; synth_music(music)
 voices=[]
 for i,shot in enumerate(shots,1):
  p=AUDIO/f"voice_{i:02d}.wav"
  if not p.exists(): run(["espeak","-v","en-us","-s","145","-p","68","-a","175","-w",str(p),shot["voice"]])
  voices.append(p)
 segments=[]; frames=int(SEG_DUR*FPS)
 for i,scene in enumerate(scenes,1):
  p=ROOT/f"segment_{i:02d}.mp4"
  if not p.exists():
   z="1.0002" if shots[i-1]["hold"] else "min(zoom+0.00042,1.045)"
   run(["ffmpeg","-y","-hide_banner","-loglevel","error","-loop","1","-framerate",str(FPS),"-t",str(SEG_DUR),"-i",str(scene),"-vf",f"zoompan=z='{z}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d={frames}:s={W}x{H}:fps={FPS},format=yuv420p","-frames:v",str(frames),"-an","-c:v","libx264","-preset","veryfast","-crf","19","-pix_fmt","yuv420p",str(p)])
  segments.append(p)
 concat=ROOT/"segments.txt"; concat.write_text("".join(f"file '{p.resolve()}'\n" for p in segments))
 joined=ROOT/"concat_video.mp4"
 run(["ffmpeg","-y","-hide_banner","-loglevel","error","-f","concat","-safe","0","-i",str(concat),"-t",str(DURATION),"-an","-c:v","copy",str(joined)])
 cmd=["ffmpeg","-y","-hide_banner","-loglevel","error"]
 for p in voices: cmd+=["-i",str(p)]
 cmd+=["-i",str(music)]
 filters=[]; labels=[]
 for i,shot in enumerate(shots):
  label=f"v{i+1}"; ms=int(shot["start"]*1000)
  filters.append(f"[{i}:a]adelay={ms}|{ms},aresample={SR},volume=1.28[{label}]"); labels.append(f"[{label}]")
 filters.append(f"[{len(voices)}:a]volume=.82,afade=t=out:st=29.8:d=1.2[music]")
 filters.append("".join(labels)+"[music]amix=inputs=9:duration=longest:dropout_transition=0,alimiter=limit=.92,aresample=48000[aout]")
 mix=AUDIO/"final_mix.wav"
 cmd+=["-filter_complex",";".join(filters),"-map","[aout]","-t",str(DURATION),"-c:a","pcm_s16le",str(mix)]
 run(cmd)
 run(["ffmpeg","-y","-hide_banner","-loglevel","error","-i",str(joined),"-i",str(mix),"-map","0:v:0","-map","1:a:0","-t",str(DURATION),"-c:v","copy","-c:a","aac","-b:a","192k","-movflags","+faststart",str(OUT)])
 Image.open(scenes[0]).save(THUMB)
 def tc(t):
  ms=int(round(t*1000)); h=ms//3600000; m=(ms%3600000)//60000; s=(ms%60000)//1000; milli=ms%1000
  return f"{h:02d}:{m:02d}:{s:02d},{milli:03d}"
 srt=[]
 for i,shot in enumerate(shots,1): srt.append(f"{i}\n{tc(shot['start'])} --> {tc(min(DURATION,shot['start']+3.2))}\n{shot['voice']}\n")
 (ROOT/"captions.srt").write_text("\n".join(srt))
 meta={"title":"Farmyard Freeze Dance!","channel":"Pip & Pals Playtime","format":"YouTube Shorts 9:16","resolution":"1080x1920","fps":FPS,"duration_seconds":DURATION,"audio":{"voice":"Local eSpeak en-US TTS prototype","music":"Original procedural instrumental","sample_rate_hz":SR,"channels":2},"visuals":{"scenes":8,"motion":"Slow Ken Burns zoom; hard cuts on beat","fully_frame_animated_characters":False},"api_usage":{"Google_AI_Studio":False,"Runway":False,"Canva_video_generation":False},"note":"Local review draft using generated still illustrations and offline audio; not a fully animated production."}
 (ROOT/"render_metadata.json").write_text(json.dumps(meta,indent=2))
 print("VIDEO_CREATED",OUT,OUT.stat().st_size,"bytes")

if __name__=="__main__": main()
