"""Make the local, silent 36-second walkthrough. Requires Pillow and ffmpeg."""
import math, subprocess
from functools import lru_cache
from PIL import Image,ImageDraw,ImageFont
from flow import generate, ROOT

D=generate()
rows=D["rows"]
colors=D["colors"]
bg="#08131c"
mint="#72efce"
gold="#ffbb75"
white="#f2f7f7"
muted="#9baebf"
@lru_cache(None)
def font(sz):
    return ImageFont.load_default(size=sz)

def frame(n):
    im=Image.new("RGB",(1280,720),bg)
    d=ImageDraw.Draw(im)
    def label(x,y,s,size,color=white):
        d.text((x,y),s,font=font(size),fill=color,anchor="lt")
    scene=n//216
    u=n%216/215
    t=[round(u*69),round(65+u*27),round(65+u*27),round(92+u*87)][scene]
    k=3 if scene<2 else 5
    now=rows[t]
    before=next(p for p in rows[75] if p[2]==43)
    after=next(p for p in rows[79] if p[2]==43)
    assert before[3]!=after[3] and before[5]==after[5]
    count=len({p[k] for r in rows[:t+1] for p in r})
    label(62,43,"TRACKPY  /  RS",23,mint)
    label(957,47,"SYNTHETIC FLOW     /     2D",17,muted)
    d.line((62,89,1218,89),fill="#233744")
    label(62,154,["01    /    THE INPUT","02    /    MEMORY  0","03    /    MEMORY  5","04    /    THE RESULT"][scene],18,gold)
    titles=[("60 particles.","180 frames."),("Three frames","go missing."),("Keep the","same ID."),("63 tracks","become 60.")]
    for i,s in enumerate(titles[scene]):label(58,207+i*69,s,59)
    body=[("Each frame arrives in random order.", "Rust links the positions into paths."),
          ("Watch the highlighted particle.","Without memory, it returns with a new ID."),
          ("Replay the same gap. Five frames of","memory let the linker reconnect the path."),
          ("Across three gaps, every simulated","particle keeps one ID in this example.")][scene]
    for i,s in enumerate(body):label(63,387+i*33,s,22,muted)
    label(63,508,"FRAME",15,muted)
    label(214,508,"TRACKS SO FAR",15,muted)
    label(63,542,f"{t+1:03}",37)
    label(214,542,str(count),37,mint)
    cx,cy=905,361
    for r in [70,140,210,260]:d.ellipse((cx-r,cy-r,cx+r,cy+r),outline="#1c3343")
    for a in range(0,360,15):
        x,y=math.cos(math.radians(a)),math.sin(math.radians(a))
        d.line((cx+260*x,cy+260*y,cx+266*x,cy+266*y),fill="#527384")
    def pos(p):return (cx+int((p[0]-.5)*554),cy+int((p[1]-.5)*554))
    trace={}
    for j in range(max(0,t-31),t+1):
        for p in rows[j]:
            ident=p[k]
            focus=scene in (1,2) and p[2]==43
            col=gold if focus else colors[ident%6]
            if scene in (1,2) and not focus:col="#526f81"
            x,y=pos(p)
            if ident in trace:
                opacity=(32-t+j)/32
                c=tuple(int(int(col[h:h+2],16)*opacity+int(bg[h:h+2],16)*(1-opacity)) for h in [1,3,5])
                d.line((*trace[ident],x,y),fill=c,width=4 if focus else 2)
            trace[ident]=(x,y)
            if j==t:
                r=6 if focus else 4
                d.ellipse((x-r,y-r,x+r,y+r),fill=col)
    if scene in (1,2):
        p=next((p for p in now if p[2]==43),None)
        x,y=pos(before if p is None else p)
        d.ellipse((x-16,y-16,x+16,y+16),outline=gold,width=2)
        label(415,508,"FOCUS",15,muted)
        label(415,542,"GAP" if p is None else f"ID {p[k]}",32,gold)
    d.line((62,648,1218,648),fill="#2c4556",width=3)
    d.line((62,648,62+1156*n/863,648),fill=mint,width=3)
    label(62,671,"TRACKPY-RS    /    Rust + Python",15,muted)
    label(1106,671,f"00:{n//24:02}  /  00:36",15,muted)
    return im

if __name__=="__main__":
    frame(190).save(ROOT/"docs/poster.png")
    cmd=["ffmpeg","-loglevel","error","-y","-f","rawvideo","-pixel_format","rgb24",
         "-video_size","1280x720","-framerate","24","-i","-","-c:v","libx264","-preset","fast",
         "-crf","18","-pix_fmt","yuv420p","-movflags","+faststart",str(ROOT/"docs/trackpy-rs.mp4")]
    with subprocess.Popen(cmd,stdin=subprocess.PIPE) as proc:
        for n in range(864):
            proc.stdin.write(frame(n).tobytes())
    if proc.returncode: raise SystemExit(proc.returncode)
