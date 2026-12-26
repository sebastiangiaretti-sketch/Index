import subprocess
# (archivo, desde, hasta, filtro de imagen)
full='scale=854:480:flags=lanczos'
F=lambda x,a,b,v=full:(x,a/24,b/24,v)
P=[F('163509',0,120),F('172534',0,99),F('n2',2,38),F('g3',12,38),F('g3',46,76),F('n3',8,92),F('g4',0,32),F('g4',38,63),F('g4',67,97),F('g4',101,129),F('n5',0,54),F('n5',55,93),
   F('g5',84,126,'crop=724:406:65:60,colorbalance=rm=-.05:gm=.04:rh=-.07:gh=.03:bh=-.03,'+full),F('n6',2,44,'crop=800:450:27:15,'+full),F('g6',42,64,'crop=796:448:29:16,'+full),F('g6',70,112),F('n7p',0,162),F('n8p',0,168)]
fs=sorted({p[0] for p in P}); a=['ffmpeg','-y','-loglevel','error']; f=''; n=0; c=''
for x in fs:a+=['-i',x+'.mp4']
for k,(x,s,e,v) in enumerate(P):
    i=fs.index(x); sf,ef=round(s*24),round(e*24); n+=ef-sf; d=(ef-sf)/24
    f+=f'[{i}:v]trim=start_frame={sf}:end_frame={ef},setpts=PTS-STARTPTS,{v},setsar=1[v{k}];[{i}:a]atrim={sf/24}:{ef/24},asetpts=PTS-STARTPTS,aresample=48000,afade=t=in:d=0.03,afade=t=out:st={d-.03}:d=0.03[a{k}];'; c+=f'[v{k}][a{k}]'
assert n==1080,n
f+=f'{c}concat=n={len(P)}:v=1:a=1[v][a]'
subprocess.run(a+['-filter_complex',f,'-map','[v]','-map','[a]','-r','24','-c:v','libx264','-crf','15','-preset','slow','-pix_fmt','yuv420p','-c:a','aac','-b:a','192k','-movflags','+faststart','La_Ultima_Ola_v2.mp4'],check=True)
