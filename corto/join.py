import subprocess
# (archivo, desde, hasta, filtro de imagen)
full='scale=854:480:flags=lanczos'
P=[('bloque1',0,5,full),('bloque2',0,5,full),('bloque3',.5,6,full),('bloque4',0,5.5,full),('bloque5',0,3.5,'crop=790:444:32:19,'+full),('bloque5',3.5,5.5,'crop=724:406:65:60,colorbalance=rm=-.05:gm=.04:rh=-.07:gh=.03:bh=-.03,'+full),
   ('bloque6',0,37/24,full),('bloque6',37/24,68/24,'crop=796:448:29:16,'+full),('bloque6',68/24,4.75,full),('bloque7',0,6.75,full),('bloque8',0,7,full)]
fs=sorted({p[0] for p in P}); a=['ffmpeg','-y','-loglevel','error']; f=''; n=0; c=''
for x in fs:a+=['-i',x+'.mp4']
for k,(x,s,e,v) in enumerate(P):
    i=fs.index(x); sf,ef=round(s*24),round(e*24); n+=ef-sf; d=(ef-sf)/24
    f+=f'[{i}:v]trim=start_frame={sf}:end_frame={ef},setpts=PTS-STARTPTS,{v},setsar=1[v{k}];[{i}:a]atrim={sf/24}:{ef/24},asetpts=PTS-STARTPTS,aresample=48000,afade=t=in:d=0.03,afade=t=out:st={d-.03}:d=0.03[a{k}];'; c+=f'[v{k}][a{k}]'
assert n==1080,n
f+=f'{c}concat=n={len(P)}:v=1:a=1[v][a]'
subprocess.run(a+['-filter_complex',f,'-map','[v]','-map','[a]','-r','24','-c:v','libx264','-crf','15','-preset','slow','-pix_fmt','yuv420p','-c:a','aac','-b:a','192k','-movflags','+faststart','La_Ultima_Ola_45s.mp4'],check=True)
