"""Make the 136-second picture master from the web assets and experimental data."""
import json
import math
import subprocess
import sys
from functools import lru_cache
from io import BytesIO
from pathlib import Path
import numpy as np
from fontTools.ttLib import TTFont
from PIL import Image, ImageDraw, ImageFont, ImageColor

ROOT = Path(__file__).resolve().parents[1]
DOCS, WORK = ROOT/'docs', ROOT/'.film'
WORK.mkdir(exist_ok=True)
W, H, FPS = 1600, 900, 24
bg, paper, lilac, amber, muted, line = '#06060e','#f9f8ff','#c2afff','#ffbd64','#b3aecb','#393650'
colors = ['#ac90ff','#838bff','#b090f8','#a4cbff','#e8c7ff']
rows = json.loads((DOCS/'flow.js').read_text().strip()[11:-1])['rows']
paths = json.loads((DOCS/'paths.js').read_text().strip()[12:-1])
points = [{p[2]:p for p in row} for row in rows]
before, after = points[75][43], points[79][43]
assert before[3]==48 and after[3]==60 and after[5]==48
stats = json.loads((DOCS/'paired.json').read_text())['runs'][0]
water = json.loads((DOCS/"steps.js").read_text().strip().split("=",1)[1].rstrip(";"))
increase = 100*(water[1]["msd"]/water[0]["msd"]-1)
rng = np.random.default_rng(926)
walks = []
for radius in (90,169):
    path = [np.array([0.,0.])]
    for step in rng.normal(0,14,(180,2)):
        trial = path[-1]+step
        distance = np.linalg.norm(trial)
        if distance > radius:
            trial *= (2*radius-distance)/distance
        path.append(trial)
    walks.append(path)
fonts = {}
for key, name in zip('riu', ('dm-sans-400-normal','fraunces-400-italic','dm-mono-400-normal')):
    f = TTFont(DOCS/'fonts'/f'{name}.woff')
    f.flavor = None
    buf = BytesIO()
    f.save(buf)
    fonts[key] = buf.getvalue()

@lru_cache(None)
def font(size, face):
    return ImageFont.truetype(BytesIO(fonts[face]),size)

def ease(x):
    x = max(0,min(1,x))
    return x*x*(3-2*x)

@lru_cache(None)
def rgb(c):
    return ImageColor.getrgb(c)

def mix(a,b,v):
    return tuple(round(x+(y-x)*v) for x,y in zip(rgb(a),rgb(b)))

@lru_cache(None)
def halo(c, radius):
    s = radius*5
    grid = np.arange(-s,s+1,dtype=float)/radius
    r = np.hypot(grid[:,None],grid[None,:])
    alpha = np.clip(.33*np.exp(-.28*r*r)+.36*np.exp(-.93*r*r),0,1)
    a = Image.new('RGBA',(2*s+1,2*s+1),c)
    a.putalpha(Image.fromarray((255*alpha).astype('uint8')))
    return a

def backdrop():
    y,x = np.mgrid[0:H,0:W]
    aura = np.exp(-((x-1120)**2+(y-470)**2)/234000)
    array = np.array(rgb(bg)) + aura[:,:,None]*[17,11,39]
    rng = np.random.default_rng(42)
    array += rng.standard_normal((H,W,1))*.6
    base = Image.fromarray(np.maximum(array,0).astype('uint8'))
    d = ImageDraw.Draw(base)
    for x,y,r in rng.random((1350,3)):
        d.point((x*W,y*H),mix(bg,lilac,r**3*.6))
    return base

bench = backdrop()
cover = Image.new('RGB',(W,H),bg)
field = Image.open(DOCS/'field.webp').convert('RGB').resize((1200,1000),Image.Resampling.LANCZOS)
mask = Image.fromarray(np.tile((255*np.clip((np.arange(1200)-210)/347,0,1)).astype('uint8'),(1000,1)))
cover.paste(field,(427,-50),mask)

def frame(n):
    t = n/FPS
    scene,u = int(t//8),t%8
    im = (cover if scene in (0,16) else bench).copy()
    d = ImageDraw.Draw(im)
    def text(x,y,msg,size=28,c=paper,face='r',anchor='lm'):
        d.text((x,y),msg,font=font(size,face),anchor=anchor,fill=c)
    def dot(x,y,r,c,outline=None,w=2):
        d.ellipse((x-r,y-r,x+r,y+r),fill=c,outline=outline,width=w)
    def bead(x,y,r,c):
        h = halo(c,r*2)
        im.paste(h,(int(x-h.width/2),int(y-h.height/2)),h)
        dot(x,y,r,c)
        dot(x-r*.1,y-r*.12,r*.48,paper)
    def ring(x,y,r,c=amber):
        dot(x,y,r,None,c,2)
        for a,b in [(1,0),(0,1),(-1,0),(0,-1)]:
            d.line((x+a*(r-5),y+b*(r-5),x+a*(r+10),y+b*(r+10)),c,2)
    def headline(a,b,y=340,size=86):
        lift = round(27*(1-ease(u/.7)))
        text(91,y+lift,a,size,paper,'r')
        text(87,y+size*1.1+lift,b,int(size*1.13),lilac,'i')
    def dash(p,q,c,width=3):
        for i in range(0,20,2):
            d.line([tuple(a+(b-a)*j/20 for a,b in zip(p,q)) for j in (i,i+1)],c,width)
    def tag(s):
        text(95,88,s,24,amber,'u')
    if scene not in (0,16):
        d.line((95,133,1505,133),line,2)
    if scene in (0,16):
        for j,path in enumerate(paths):
            k = int(13+u*13) if j==0 else int(20+((u*11+j*37)%89))
            trail = [(427+2*x/3,-50+2*y/3) for x,y in path[max(0,k-(50 if j==0 else 17)):k+1]]
            c = amber if j%7==0 else lilac
            x,y = trail[-1]
            for i,(a,b) in enumerate(zip(trail,trail[1:])):
                d.line((a,b),mix('#492c57',c,(i+1)/len(trail)),6 if j==0 else 2)
            bead(x,y,11 if j==0 else 4,c)
            if not j:
                ring(x,y,29+4*math.sin(u*3))
        tag('TRACKPY-RS    /    PARTICLE LINKING')
        if scene==0:
            headline('What can a','bead tell us?',327,93)
            text(96,577,'Tracking motion under a microscope',32)
        else:
            headline('Can you keep','the same ID?',332,86)
            text(96,570,'Try the three gaps in your browser.',34)
            text(96,628,'yonidavidson.github.io/trackpy-rs/',30,amber,'u')
    elif scene in (1,2,3):
        tag(['01   /   HYDROGELS','02   /   MEMBRANES','03   /   MICROROBOTICS'][scene-1])
        text(1505,88,'TRACKPY STUDY    /    ILLUSTRATION',23,muted,'u','rm')
        text(95,742,['Rodell et al.   /   Soft Matter, 2016','Foley et al.   /   Nature Methods, 2021',
                     'Raj et al.   /   Small, 2025'][scene-1],24,amber,'u')
        if scene==1:
            headline('How freely','can beads move?',286,71)
            text(95,513,'Compare displacements over',33,muted)
            text(95,558,'the same amount of time.',33,muted)
            # Two illustrative random walks in circular pores, with reflective walls.
            for j,(x,y,r) in enumerate([(947,407,101),(1317,432,180)]):
                c=[lilac,amber][j]
                for k in range(5):
                    dot(x,y,r+11*k,None,mix('#171229',c,.52/(1+k)),2)
                trail=walks[j][:min(181,int(26*u)+1)]
                path=[(x+a,y+b) for a,b in trail]
                for i,(p,q) in enumerate(zip(path,path[1:])):
                    d.line((p,q),mix('#373050',c,(i+1)/len(path)),4)
                if len(path)>1:
                    dash(path[0],path[-1],paper,2)
                dot(*path[0],7,bg,paper)
                bead(*path[-1],10,c)
                text(x,699,['Small pore','Large pore'][j],25,c,'u','mm')
        elif scene==2:
            headline('Does cluster','size matter?',286,76)
            text(95,513,'The team compared mobility',33,muted)
            text(95,558,'across different cluster sizes.',33,muted)
            for j in range(2):
                for i in range(21):
                    x=813+i*32
                    y=535+35*math.sin(i*.32+u*.43)+106*j
                    d.line((x-6,y,x-6,y+(-1)**j*43),line,5)
                    d.line((x+6,y,x+6,y+(-1)**j*43),line,5)
                    dot(x,y,12,'#61519b','#a998df')
            for j,(count,c) in enumerate([(2,lilac),(6,amber)]):
                x=932+j*390+(90 if j==0 else 32)*math.sin(1.42*u+.6*j)
                y=490+35*math.sin((x-813)*.01+u*.43)
                for k in range(count):
                    bead(x+(k%2-.5)*48,y-45*(k//2),22,c)
                text(x,y-45*((count-1)//2)-70,str(count)+' molecules',23,c,'u','mm')
            text(1130,743,'MODEL MEMBRANE',22,muted,'u','mm')
        else:
            headline('How fast can','a robot swim?',286,74)
            text(95,513,'Track the helix. Fit a line to',33,muted)
            text(95,558,'its position over time.',33,muted)
            x0=833+440*min(1,u/7)
            # Project a rotating helix, shading the front and back of each turn.
            for i in range(205):
                a=i*.095-4*u
                z=math.cos(a)
                r=8+2*z
                dot(x0+i,307+45*math.sin(a),r,mix('#4d3540',amber,.5+.5*z))
            d.line((827,443,827,706,1480,706),muted,2)
            text(825,406,'Position',25,muted)
            text(1480,746,'Time',25,muted,'r','rm')
            v=min(1,u/7)
            d.line((855,680,855+600*v,680-218*v),amber,4)
            for j in range(int(v*14)+1):
                bead(855+600*j/14,680-218*j/14+7*math.sin(j*7),6,lilac)
            if u>3.8:
                text(1152,488,'Slope = velocity',26,amber,'r','mm')
    elif scene in (4,5,6):
        phase=scene-4
        tag(['04   /   DETECTIONS','05   /   TRAJECTORIES','06   /   THE DROPOUT'][phase])
        fr = [round(1+u*4),round(33+u*4),min(79,round(65+min(1,u/3.35)*11)+max(0,int((u-3.2)/.82)))][phase]
        text(1505,88,f'FRAME   {fr:03} / 180',24,paper,'u','rm')
        z = ease(u/4) if phase==2 else 0
        origin = (.5+z*(before[0]-.5),.5+z*(before[1]-.5))
        scale = 716+z*1360
        def xy(p):
            return (1120+(p[0]-origin[0])*scale,474+(p[1]-origin[1])*scale)
        for r in (104,208,313):
            dot(1120,474,r,None,'#2b2447',2)
        for a in np.arange(0,2*math.pi,.08726646):
            d.line([(1120+math.cos(a)*r,474+math.sin(a)*r) for r in [337,346]],'#625b83',2)
        for p in rows[fr-1]:
            selected = p[2]==43
            x,y = xy(p)
            if math.hypot(x-1120,y-474)>332: continue
            c = amber if selected else ('#7467ba' if phase==2 else colors[p[5]%5])
            tail = 0 if phase==0 else int(38*ease(u/4)) if phase==1 else 30
            for lag in range(1,tail+1):
                a,b = (xy(points[fr-j].get(p[2],p)) for j in (lag,lag+1))
                if math.hypot(b[0]-1120,b[1]-474)<334:
                    d.line((a,b),mix('#19172b',c,(1-lag/tail)**.8),5 if selected else 3)
            bead(x,y,8 if selected else 6,c)
            if selected and phase!=0:
                ring(x,y,24)
        if phase==0:
            headline('60 beads.','180 frames.',315,84)
            text(95,565,'Each frame gives us a list of positions.',30,muted)
            text(95,657,'TRACKPY-RS    /    SIMULATED FLOW',22,amber,'u')
        elif phase==1:
            headline('Which dots','belong together?',315,70)
            text(95,570,'One ID connects a series of detections.',30,muted)
            text(95,657,'HIGHLIGHT    /    ID 48',22,amber,'u')
        else:
            if fr>76:
                x,y = xy(before)
                for j in range(20):
                    d.line((xy(points[75-j][43]),xy(points[74-j][43])),mix(amber,"#291a32",j/20),4)
                ring(x,y,28+6*math.sin(4*u))
                text(x,y+74,'LAST SEEN',22,amber,'u','mm')
            headline('Particle 48', 'goes missing.' if fr>76 else 'in view.',303,83)
            for i in range(5):
                xx = 134+i*117
                c = amber if i+76<=fr else muted
                dot(xx,595,28,amber if i==0 and fr>=76 else None,c,2)
                if 0<i<4 and fr>=i+76:
                    d.line((xx-10,595,xx+10,595),c,3)
                text(xx,660,str(76+i),23,c,'u','mm')
    elif scene in (7,8):
        keep = scene==8
        tag('07   /   MEMORY   0' if not keep else '08   /   MEMORY   3')
        text(1505,88,'TIME   /   FRAMES',24,muted,'u','rm')
        show = ease((u-(3.1 if keep else .4))/1.04)
        text(90,249,'Keep the track open.' if keep else 'Start a new track.',78,paper)
        ps = {}
        for j in range(73,84):
            x = 141+(j-73)*131
            p = points[j-1].get(43)
            if p:
                y = 569+(p[1]-.3021)*3700
                ps[j] = (x,y)
            d.line((x,389,x,666),'#353049',2)
            text(x,713,str(j),24,muted if p else amber,'u','mm')
        for j in [73,74,75,76,80,81,82,83]:
            if j>=80 and not show: continue
            x,y = ps[j]
            c = amber if j<80 or keep else lilac
            if j-1 in ps:
                d.line((ps[j-1],(x,y)),c,4)
            if j==80 and keep:
                dash(ps[76],ps[80],amber)
            bead(x,y,11 if j<80 else max(1,round(11*show)),c)
            if j in (76,80):
                ring(x,y,24,c)
                text(x,y-65,'ID 48' if keep or j==76 else 'ID 60',29,c,'u','mm')
        text(796,619,'3 MISSING FRAMES',23,amber,'u','mm')
        text(95,792,'Vertical position vs. frame   /   No positions were filled in.',23,muted)
    elif scene==9:
        tag('09   /   DISPLACEMENT')
        text(1505,88,'SIMULATION    /    TOP VIEW',24,muted,'u','rm')
        headline('One step,','four intervals.',284,77)
        length=math.dist(before[:2],after[:2])
        text(95,546,f'{length*100:.2f}% of the field width',36,amber)
        text(95,631,'The endpoints are known.',29,muted)
        text(95,672,'The route between them is unknown.',29,muted)
        for j in range(8):
            d.line((868+j*80,179,868+j*80,738),'#29233f',2)
            d.line((868,179+j*80,1428,179+j*80),'#29233f',2)
        p=(1010,660)
        q=tuple(p[k]+22600*(after[k]-before[k]) for k in range(2))
        end=tuple(a+(b-a)*ease((u-.55)/2.6) for a,b in zip(p,q))
        dash(p,end,amber,4)
        for a,label in [(p,'76'),(q,'80')]:
            bead(*a,13,amber)
            ring(*a,28)
            text(a[0]+48,a[1],'F'+label,28,paper,'u')
    elif scene==10:
        tag('10   /   SEARCH RADIUS')
        text(1505,88,'ILLUSTRATION',24,muted,'u','rm')
        headline('How far is','too far?',288,88)
        text(95,544,'A wider search admits more candidates.',29,muted)
        radius = 60+116*ease((u-.4)/2.4)+124*ease((u-3)/2)
        x,y = 1125,466
        dot(x,y,radius,'#221934','#aa98f9',3)
        d.line((x,y,x+radius,y),lilac,2)
        ring(x,y,22)
        text(x-4,y+54,'LAST',23,amber,'u','mm')
        offsets = [(120,-80),(-215,123),(-153,-185),(282,171)]
        for a,b in offsets:
            inside = math.hypot(a,b)<radius
            if inside: dash((x,y),(x+a,y+b),muted,2)
            bead(x+a,y+b,10,lilac if inside else '#595677')
        text(95,631,str(sum(math.hypot(*p)<radius for p in offsets))+' in range',34,amber,'u')
    elif scene==11:
        tag('11   /   ONE-TO-ONE ASSIGNMENT')
        text(1505,88,'EXAMPLE   /   RADIUS 13',24,muted,'u','rm')
        headline('Two dots.', 'One claim each.',294,74)
        text(95,537,'Python supplies the positions.',30,muted)
        text(95,592,'Rust minimizes the total cost.',30,muted)
        for i,x in enumerate((922,1396)):
            text(x,246,['FRAME 1','FRAME 2'][i],23,muted,'u','mm')
        for a,b in [(0,0),(1,0),(1,1)]:
            p,q = (922,368+274*a),(1396,368+274*b)
            c = (amber if a==0 else lilac) if a==b and u>4.6 else '#837ca1'
            if u>2:
                if u<4.6 or a!=b: dash(p,q,c if u<4.6 else line)
                else: d.line((p,q),c,5)
            for x,y in (p,q):
                bead(x,y,13,amber if y==368 else lilac)
        for x,y,txt in [(922,420,'(0, 0)'),(922,694,'(8, 0)'),(1396,420,'(7, 8)'),(1396,694,'(15, 8)')]:
            text(x,y,txt,24,muted,'u','mm')
    elif scene in (12,13):
        tag('12   /   MICROSCOPY' if scene==12 else '13   /   SEARCH RADIUS')
        text(1505,88,'TRACKPY-RS    /    BULK WATER    /    2 FRAMES',23,muted,'u','rm')
        wide=scene==13
        sample=water[wide]
        headline(str(sample['radius'])+' px radius.',str(sample['count'])+' pairs.',266,80)
        text(95,504,'Mean squared displacement',32,muted)
        text(95,573,f"{sample['msd']:.3f} px²",53,paper)
        if wide and u>3.6:
            text(95,684,f"+{increase:.0f}% with five extra pairs",34,amber)
        else:
            text(95,684,'925 detected positions',30,muted)
        text(705,230,'Pairs per 0.1 px bin',26,paper)
        for y in (0,20,40,60):
            yy=650-y*6
            text(661,yy,str(y),22,muted,'u','rm')
            d.line((686,yy,1486,yy),line,2)
        for i in range(5):
            text(686+200*i,690,str(i),24,muted,'u','mm')
        text(1086,752,'Displacement  /  pixels',24,muted,'u','mm')
        for j,total in enumerate(sample['bins']):
            x=696+20*j
            if not total: continue
            k=ease((u-j*.04)/.65) if not wide else (1 if j<20 else ease((u-1.2-(j-20)*.09)/.55))
            if k:
                d.rectangle((x-7,650-total*k*6,x+7,650),lilac if j<20 else amber)
                if j>=20:
                    d.line((x,636,x,586),amber,2)
                    bead(x,580,6,amber)
        if wide and u>3.55: text(1300,505,'5 longer steps',25,amber,'u','mm')
    elif scene==14:
        tag('14   /   CHECK THE MATCHES')
        text(1505,88,'SQUARED DISTANCE    /    ILLUSTRATION',23,muted,'u','rm')
        headline('Long steps','count more.',277,79)
        text(95,526,'A step three times as long',32,muted)
        text(95,573,'adds nine times as much.',32,muted)
        text(95,699,'Check the images for mistaken links.',29,amber)
        for i,side in enumerate([1,3]):
            x=821+i*274
            c=[lilac,amber][i]
            v=ease((u-i*1.45)/1.3)
            text(x+side*60,241,str(side)+' px',30,c,'u','mm')
            d.line((x,289,x+side*120*v,289),c,5)
            bead(x,289,7,c)
            bead(x+side*120*v,289,7,c)
            for j in range(side**2):
                start=3+i+.18*j
                k=ease((u-start)/.4)
                if k:
                    a,b=x+(j%side)*120,345+(j//side)*120
                    d.rectangle((a,b,a+114,b+k*114),mix(bg,c,.35),c,2)
            if u>5.8:
                text(x+side*60,751,str(side**2)+' px²',31,c,'u','mm')
    elif scene==15:
        tag('15   /   REPEATING THE ANALYSIS')
        text(1505,88,'90,007 DETECTIONS    /    2D',24,muted,'u','rm')
        times = stats['median_ms']
        ratio = times['trackpy']/times['trackpy_rs']
        text(90,269,'Same paths.',80,paper)
        if u>4.1: text(610,268,f'{ratio:.1f}× faster.',87,lilac,'i')
        for i,(label,key) in enumerate([('Trackpy  /  SciPy LSA','trackpy'),('Trackpy-RS','trackpy_rs')]):
            y = 417+i*161
            v = ease((u-(.72 if not i else 4.15))/1.65)
            c = amber if i else lilac
            text(96,y,label,31,paper)
            text(1505,y,f'{v*times[key]:.2f} ms',32,c,'u','rm')
            d.line((95,y+60,1505,y+60),line,28)
            if v>0: d.line((95,y+60,95+1410*v*times[key]/times['trackpy'],y+60),c,28)
        text(95,739,'Median of 7 runs   /   Linux x86-64   /   100 synthetic frames   /   Linking only',26,muted)
    if scene not in (0,16):
        d.line((95,843,1505,843),line,2)
        d.line((95,843,95+1410*t/136,843),lilac,3)
    fade = min(1,(8-u)*4,u*4 if scene else 1)
    if fade<1: im=Image.blend(Image.new('RGB',im.size,bg),im,fade)
    return im

if __name__=='__main__':
    if '--proof' in sys.argv:
        proof = Image.new('RGB',(1440,1620))
        for i in range(17):
            proof.paste(frame(int((8*i+6.5)*FPS)).resize((480,270)),(480*(i%3),270*(i//3)))
        proof.save(WORK/'proof.jpg',quality=93)
    else:
        frame(5*FPS).save(WORK/'poster.jpg',quality=93)
        cmd = ['ffmpeg','-loglevel','error','-y','-f','rawvideo','-pixel_format','rgb24',
               '-video_size',f'{W}x{H}','-framerate',str(FPS),'-i','-','-c:v','libx264',
               '-preset','medium','-crf','24','-pix_fmt','yuv420p',str(WORK/'picture.mp4')]
        with subprocess.Popen(cmd,stdin=subprocess.PIPE) as proc:
            for n in range(136*FPS):
                proc.stdin.write(frame(n).tobytes())
        if proc.returncode: raise SystemExit(proc.returncode)
