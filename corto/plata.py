"""El taxi amarillo entero que se coló detrás de los abuelitos pasa a auto plateado. uso: plata.py n7|n8"""
import subprocess, sys, numpy as np
W,H=854,480
K={'n7':[[(42,150,165,285,250),(60,140,165,280,250),(96,100,170,250,255)],[(98,0,60,60,170),(125,25,70,125,165),(167,0,65,75,160)]],
   'n8':[[(103,226,146,312,214),(110,218,146,308,212),(120,184,152,304,226),(126,176,150,302,230),(132,0,146,302,236),(149,0,180,250,312),(160,0,180,190,330),(168,0,180,90,335)]]}
ss=lambda a,b,x:np.clip((x-a)/(b-a),0,1)
b=sys.argv[1]; f=np.frombuffer(subprocess.run(['ffmpeg','-loglevel','error','-i',b+'.mp4','-f','rawvideo','-pix_fmt','rgb24','-'],capture_output=True).stdout,np.uint8).reshape(-1,H,W,3).copy()
for t in K[b]:
    k=np.array(t,float)
    for i in range(int(k[0,0]),min(int(k[-1,0])+1,len(f))):
        x0,y0,x1,y1=[int(round(np.interp(i,k[:,0],k[:,j]))) for j in (1,2,3,4)]; a=f[i,y0:y1,x0:x1].astype(np.float32)/255; r,g,bl=a[...,0],a[...,1],a[...,2]; mx=a.max(2); S=(mx-a.min(2))/(mx+1e-6)
        hue=60*(g-bl)/(r-bl+1e-6); m=(r>=g)*(g>=bl)*ss(20,28,hue)*(1-ss(52,60,hue))*ss(.32,.52,S)*ss(.18,.32,mx); h,w=m.shape
        e=np.minimum.outer(np.minimum(np.arange(h),np.arange(h)[::-1])/5,np.ones(w)); e=np.minimum(e,(np.minimum(np.arange(w),np.arange(w)[::-1])/5 if x0>0 else np.arange(w)[::-1]/5)[None]); m=(m*np.clip(e,0,1))[...,None]
        L=(.35*r+.55*g+.10*bl)[...,None]; gris=np.clip(L*1.02+.02,0,1)*np.array([1.,.995,.96],np.float32); f[i,y0:y1,x0:x1]=np.clip((a*(1-m)+gris*m)*255,0,255)
subprocess.run(['ffmpeg','-y','-loglevel','error','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r','24','-i','-','-i',b+'.mp4','-map','0:v','-map','1:a','-c:v','libx264','-crf','12','-pix_fmt','yuv420p','-c:a','copy',b+'p.mp4'],input=f.tobytes(),check=True)
