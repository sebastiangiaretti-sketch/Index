"""python3 join3.py -> v3 de 45 s y versión larga de 52 s. (archivo, cuadros en la larga, cuadros en la de 45 s)"""
import subprocess
full='scale=854:480:flags=lanczos'; g5='crop=724:406:65:60,colorbalance=rm=-.05:gm=.04:rh=-.07:gh=.03:bh=-.03,'+full
P=[('m3',(20,44),(24,42)),('163509',(20,48),(24,44)),('163509',(48,91),(50,84)),('163509',(91,109),(93,107)),('163509',(108,120),(108,120)),('172534',(0,22),(0,22)),
   ('m1',(8,73),(16,72)),('m1',(76,112),(78,104)),('m1',(122,164),(126,158)),('172534',(84,100),(84,100)),('n2',(2,34),(2,34)),
   ('m5',(4,34),(6,30)),('m4',(4,34),(8,32)),('m5',(44,78),(47,77)),('m2j',(2,60),(6,56)),('m2j',(66,106),(70,102)),('m2j',(114,164),(116,158)),
   ('n3',(14,92),(24,86)),('m4',(44,76),(44,76)),('n5',(4,52),(8,50)),('n5',(56,90),(60,88)),('n6',(2,42),(4,38)),('m4',(82,112),(84,110)),('m4',(130,154),(130,152)),
   ('g5',(88,118),None),('m5',(84,110),(84,108)),('n7p',(0,158),(0,158)),('n8p',(0,168),(0,168))]
def cut(k,out,total):
    S=[(p[0],*p[k]) for p in P if p[k]]; n=sum(b-a for _,a,b in S); assert n==total,(n,total)
    fs=sorted({s[0] for s in S}); a=['ffmpeg','-y','-loglevel','error']; f=c=''
    for x in fs: a+=['-i',x+'.mp4']
    for i,(x,s,e) in enumerate(S):
        j=fs.index(x); d=(e-s)/24; v='crop=800:450:27:15,'+full if x=='n6' else g5 if x=='g5' else full
        f+=f'[{j}:v]trim=start_frame={s}:end_frame={e},setpts=PTS-STARTPTS,{v},setsar=1[v{i}];[{j}:a]atrim={s/24}:{e/24},asetpts=PTS-STARTPTS,aresample=48000,afade=t=in:d=0.04,afade=t=out:st={d-0.04}:d=0.04[a{i}];'; c+=f'[v{i}][a{i}]'
    f+=f'{c}concat=n={len(S)}:v=1:a=1[v][a0x];[a0x]alimiter=limit=0.89[a]'
    subprocess.run(a+['-filter_complex',f,'-map','[v]','-map','[a]','-r','24','-c:v','libx264','-crf','15','-preset','slow','-pix_fmt','yuv420p','-c:a','aac','-b:a','192k','-movflags','+faststart',out],check=True)
if __name__=='__main__': cut(2,'La_Ultima_Ola_v3_45s.mp4',1080); cut(1,'La_Ultima_Ola_v3_larga_52s.mp4',1248)
