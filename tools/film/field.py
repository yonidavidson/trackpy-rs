"""Illustrative three-dimensional streamlines for the opening and closing titles."""
from pathlib import Path
import math
import json
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

ROOT = Path(__file__).resolve().parents[2]
W, H = 1800, 1500

def curve(a, r, b, h):
    t = 2*a + b
    w = r + h*np.cos(t) + 26*np.sin(3*a+b*.2)
    x = w*np.cos(a)
    y = w*np.sin(a)*.77 + h*np.sin(t)*.81 + 45*np.cos(2*a+.3)
    return np.stack((W*.5 + .928*x + .373*y, H*.49 + .928*y - .373*x), -1)

def field():
    rng = np.random.default_rng(971)
    def batch(n):
        idx = rng.integers(0,9,n)
        radii = np.array([150,215,290,340,410,465,500,575,667])[idx]
        r = radii + rng.normal(0,17,n)
        a = rng.uniform(0,2*math.pi,n)
        b = idx*2.6+rng.normal(0,.12,n)
        h = rng.normal(110,19,n)
        return a,r,b,h,idx

    im = Image.new("RGB",(W,H))
    d = ImageDraw.Draw(im)
    for n,w,nseg,drift in [(6500,1,18,.6),(1500,2,28,1.12),(235,3,36,1.3)]:
        a,r,b,h,idx = batch(n)
        length = drift*rng.uniform(.25,1,n)
        pos = curve(a[:,None]-length[:,None]*np.linspace(1,0,nseg+1),
                    r[:,None],b[:,None],h[:,None])
        warm = rng.random(n)<.13
        for i in range(n):
            p = pos[i]
            tint = (255,151,55) if warm[i] else [(102,40,255),(100,78,255),(36,95,255),(201,132,255)][i%4]
            light = rng.lognormal(-1.95 if w==1 else -1.65 if w==2 else -.7,.76)
            for j in range(nseg):
                v = light*((j+1)/nseg)**1.6
                d.line(tuple(p[j])+tuple(p[j+1]),tuple(min(255,int(c*v)) for c in tint),w)
            x,y = p[-1]
            size = max(.7, w*rng.uniform(.5,1.55))
            d.ellipse((x-size,y-size,x+size,y+size),tuple(min(255,int((c+55)*light*4)) for c in tint))
    a,r,b,h,ix = batch(255000)
    p = curve(a,r,b,h)
    def density(p,spread):
        p = p + rng.normal(0,spread,p.shape)
        return np.histogram2d(p[:,1],p[:,0],bins=(H,W),range=((0,H),(0,W)))[0]
    haze = density(p,9)*.7 + density(p,70)*.3
    haze = Image.fromarray(np.minimum(255,haze*66).astype('uint8'))
    light = np.asarray(haze.filter(ImageFilter.GaussianBlur(17)),float)*.85
    light += np.asarray(haze.filter(ImageFilter.GaussianBlur(82)),float)*1.4
    a,r,b,h,ix = batch(28500)
    for (x,y),v in zip(curve(a,r,b,h)+rng.normal(0,40,(len(a),2)),rng.random(len(a))):
        s = rng.power(.46)*1.8
        c = (255,172,67) if rng.random()<.1 else (140,106,255)
        d.ellipse((x-s,y-s,x+s,y+s),tuple(int(z*(v**3)) for z in c))
    for j in range(86):
        i = rng.integers(0,len(a))
        x,y = curve(a[i],r[i],b[i],h[i])
        s = rng.uniform(2.5,6.8)
        c = (255,187,79) if j%8==0 else (169,148,255)
        d.ellipse((x-s,y-s,x+s,y+s),c)
        d.ellipse((x-.65*s,y-.65*s,x+.65*s,y+.65*s),(255,244,255))
    lights = np.array(im,dtype='f')*.94
    for rad,amount in [(2,1.06),(8,1.38),(26,.96)]:
        lights += np.asarray(im.filter(ImageFilter.GaussianBlur(rad)),dtype='f')*amount
    lights += light[:,:,None]*[.46,.32,1.58]
    lights = 268*(1-np.exp(-lights/330))
    lights += np.array(im,dtype='f')*.38
    lights += [6,6,14]
    result = Image.fromarray(np.clip(lights,0,255).astype('uint8'))
    result.save(ROOT/'docs/field.webp',quality=89,method=6)
    paths=[]
    for j in range(33):
        i=j*41
        pts=curve(a[i]+np.linspace(-1,1.6,110),r[i],b[i],h[i])
        paths.append(pts.round().astype(int).tolist())
    paths.insert(0,curve(np.linspace(.35,2.96,140),500,3.1,84).round().astype(int).tolist())
    (ROOT/'docs/paths.js').write_text('const PATHS='+json.dumps(paths,separators=(',',':'))+';\n')
if __name__ == '__main__':
    field()
