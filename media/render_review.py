"""Create two REVIEW ONLY videos; never publish or generate offers."""
import json, math, subprocess as sp, wave, array, hashlib
from pathlib import Path
out=Path("review"); out.mkdir(exist_ok=True)
sources=[
("7706957","https://www.pexels.com/video/close-up-video-of-a-headset-and-laptop-7706957/","MART PRODUCTION"),
("9141886","https://www.pexels.com/video/camera-straps-and-a-wireless-headphones-9141886/","Timur Weber"),
]
def run(*a): sp.run(a,check=True)
def ff(*a): run("ffmpeg","-hide_banner","-loglevel","error","-y",*a)
def probe(p):
    return json.loads(sp.check_output(["ffprobe","-v","error","-show_streams","-show_format","-of","json",str(p)]))
def digest(p):
    with open(p,"rb") as f: return hashlib.file_digest(f,"sha256").hexdigest()
for id,url,creator in sources:
    src=Path("clip-"+id+".mp4")
    run("curl","--fail","--location","--max-time","60","--max-filesize","200000000","--proto","=https","--proto-redir","=https","-o",str(src),"https://www.pexels.com/download/video/"+id+"/")
    p=probe(src)
    stream=next(s for s in p["streams"] if s["codec_type"]=="video")
    assert float(p["format"]["duration"])>=6
    assert min(stream["width"],stream["height"])>=720
font="/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
def text(t,size,y,color="white"):
    # Text files avoid FFmpeg filter escaping for localized strings.
    name="txt-"+hashlib.sha256(t.encode()).hexdigest()[:10]+".txt"
    Path(name).write_text(t,encoding="utf-8")
    return f"drawtext=fontfile={font}:textfile={name}:fontsize={size}:fontcolor={color}:x=(w-tw)/2:y={y}:line_spacing=18"
def clip(src, dest, headline, sub, n=7):
    vf="fps=30,scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,setsar=1,format=yuv420p"
    vf+=",drawbox=x=0:y=1350:w=iw:h=570:color=0x102e26@0.91:t=fill"
    vf+=","+text("AC GlobalShop",42,1390,"0xc9f0b0")+","+text(headline,64,1510)+","+text(sub,35,1690)
    ff("-stream_loop","-1","-i",str(src),"-t",str(n),"-vf",vf,"-an","-c:v","libx264","-preset","veryfast","-crf","20",str(dest))
def ending(dest, headline, sub):
    vf=text("AC GlobalShop",84,690,"0xc9f0b0")+","+text(headline,58,900)+","+text(sub,38,1090)
    ff("-f","lavfi","-i","color=c=0x102e26:s=1080x1920:r=30:d=6","-vf",vf,"-an","-c:v","libx264","-preset","veryfast","-crf","20","-pix_fmt","yuv420p",str(dest))
# Original restrained instrumental bed, no third-party recording.
sr=48000
with wave.open("bed.wav","wb") as w:
    w.setparams((1,2,sr,0,"NONE","not compressed"))
    samples=array.array("h")
    for i in range(20*sr):
        t=i/sr; root=[130.81,164.81,110,146.83][int(t/5)%4]
        edge=min(1,(t%5)/.4,(5-t%5)/.6,t/1,(20-t)/1)
        v=sum(math.sin(2*math.pi*root*k*t)*amp for k,amp in [(1,.35),(1.5,.20),(2,.12)])
        samples.append(round(32767*.11*edge*v))
    w.writeframes(samples.tobytes())
copy={
"de":("Clever vergleichen","Angebote im Blick","Gesamtpreise","Inklusive Versand","Bald verfügbar","Preisvergleich in Vorbereitung"),
"en":("Compare smarter","Explore merchant offers","Total prices","Including delivery","Coming soon","Price comparison in preparation")}
report=[]
for lang,(h1,s1,h2,s2,h3,s3) in copy.items():
    parts=[Path(f"{lang}-{i}.mp4") for i in range(3)]
    clip("clip-7706957.mp4",parts[0],h1,s1)
    clip("clip-9141886.mp4",parts[1],h2,s2)
    ending(parts[2],h3,s3)
    lst=Path(f"{lang}-concat.txt");lst.write_text("".join(f"file '{p}'\n" for p in parts))
    dst=out/f"AC-GlobalShop-review-{lang.upper()}.mp4"
    ff("-f","concat","-safe","0","-i",str(lst),"-i",f"voice-output/voice-{lang}.wav","-i","bed.wav",
        "-filter_complex","[1:a]aresample=48000,loudnorm=I=-16:TP=-1.5:LRA=7,adelay=600:all=1,apad[voice];[2:a]volume=0.25[bed];[voice][bed]amix=inputs=2:duration=shortest:normalize=0,alimiter=limit=0.8[a]",
        "-map","0:v","-map","[a]","-t","20","-c:v","copy","-c:a","aac","-b:a","192k","-movflags","+faststart",str(dst))
    p=probe(dst);v=next(s for s in p["streams"] if s["codec_type"]=="video");a=next(s for s in p["streams"] if s["codec_type"]=="audio")
    assert (v["width"],v["height"])==(1080,1920) and a["codec_name"]=="aac" and 19.8<=float(p["format"]["duration"])<=20.2
    report.append({"language":lang,"file":dst.name,"duration":p["format"]["duration"],"dimensions":[v["width"],v["height"]],"audio":a["codec_name"],"sha256":digest(dst),"review":"required"})
    ff("-ss","3","-i",str(dst),"-frames:v","1",str(out/f"frame-{lang}.jpg"))
(out/"sources-and-qa.json").write_text(json.dumps({"clips":sources,"license":"https://www.pexels.com/license/","voice":json.loads(Path("voice-output/voice-report.json").read_text()),"videos":report,"music":"original synthesized instrumental","creative_review":"required; stock illustrative, no endorsement or product availability implied"},indent=2))
print(json.dumps(report,indent=2))
