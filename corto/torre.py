"""Mapocho aéreo: quita la franja amarilla de obra de la Costanera (cuadros 0-63) y lleva el agua verde limón a verde jade."""
import subprocess, numpy as np
W,H=854,480; ss=lambda a,b,x:np.clip((x-a)/(b-a),0,1)
f=np.frombuffer(subprocess.run(['ffmpeg','-loglevel','error','-i','m2.mp4','-f','rawvideo','-pix_fmt','rgb24','-'],capture_output=True).stdout,np.uint8).reshape(-1,H,W,3).copy()
for i in range(len(f)):
    a=f[i].astype(np.float32)/255; r,g,b=a[...,0],a[...,1],a[...,2]; mx=a.max(2); S=(mx-a.min(2))/(mx+1e-6)
    lim=ss(0,.05,g-r)*ss(.04,.14,g-b)*ss(.28,.42,mx)                      # agua: verde con poco azul
    if i<64: lim=lim*ss(.45,.6,mx)                                        # en la aérea no tocar los árboles oscuros
    k=lim[...,None]; J=np.stack([r*.87,g*.98,b+(g-b)*.30],-1); a=a*(1-k)+J*k
    if i<64:
        y0,y1,x0,x1=5,75,385,475; z=a[y0:y1,x0:x1]; m=(ss(.10,.22,z[...,0]-z[...,2])*ss(.4,.55,z.max(2)))[...,None]; L=z.mean(2,keepdims=True); a[y0:y1,x0:x1]=z*(1-m)+L*np.array([.78,.92,1.05])*m
        t=np.linspace(0,1,64)[None,:,None]; a[:14,396:460]=a[:14,394:395]*(1-t)+a[:14,461:462]*t         # grúa -> cielo
        z=a[14:98,408:446]; xs=np.arange(38); e=np.clip(np.minimum(xs,xs[::-1])/4,0,1)[None,:]*np.clip((84-np.arange(84))/8,0,1)[:,None]; L=z.mean(2,keepdims=True); osc=1-ss(.60,.72,z.min(2)); m=(e*osc*.75)[...,None]; a[14:98,408:446]=z*(1-m)+(L*np.array([.80,.95,1.10]))*m   # vidrio azulado
    f[i]=np.clip(a*255,0,255)
subprocess.run(['ffmpeg','-y','-loglevel','error','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r','24','-i','-','-i','m2.mp4','-map','0:v','-map','1:a','-c:v','libx264','-crf','12','-pix_fmt','yuv420p','-c:a','copy','m2j.mp4'],input=f.tobytes(),check=True)
