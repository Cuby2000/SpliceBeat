"""Local audio analysis, speech splicing and video export."""
import hashlib, math, os, re, subprocess, tempfile, urllib.request, json
from pathlib import Path
from collections import defaultdict
from functools import lru_cache
from difflib import SequenceMatcher
import numpy as np
from scipy import signal
import parselmouth as pm
from parselmouth.praat import call
import imageio_ffmpeg, av, cmudict
from PIL import Image, ImageFont, ImageDraw, ImageOps
from faster_whisper import WhisperModel

SR=44100
FPS=25
CACHE=Path(os.environ.get('LOCALAPPDATA',Path.home()))/'SpliceBeat'/'models'
FF=imageio_ffmpeg.get_ffmpeg_exe()
flags=getattr(subprocess,'CREATE_NO_WINDOW',0)

def audio(path, rate=SR, channels=2):
    cmd=[FF,'-v','error','-i',str(path),'-vn','-ac',str(channels),'-ar',str(rate),'-f','f32le','-']
    r=subprocess.run(cmd,capture_output=True,creationflags=flags)
    if r.returncode or not r.stdout:
        raise ValueError('Cannot read audio from '+Path(path).name+'. Check for a playable audio track.')
    return np.frombuffer(r.stdout,'<f4').reshape(-1,channels)

def separate(x,report):
    import onnxruntime as ort
    model=CACHE/'inst.onnx'
    if not model.exists():
        report(26,'Downloading the instrumental model (67 MB)')
        model.parent.mkdir(exist_ok=True,parents=True)
        tmp=model.with_suffix('.part')
        urllib.request.urlretrieve('https://github.com/TRvlvr/model_repo/releases/download/all_public_uvr_models/UVR-MDX-NET-Inst_HQ_3.onnx',tmp)
        if hashlib.sha256(tmp.read_bytes()).hexdigest()!='317554b07fe1ea5279a77f2b1520a41ea4b93432560c4ffd08792c30fddf9adc':
            raise ValueError('Instrumental model failed its download check.')
        tmp.replace(model)
    opts=ort.SessionOptions()
    opts.intra_op_num_threads=min(6,os.cpu_count() or 2)
    net=ort.InferenceSession(str(model),opts,providers=['CPUExecutionProvider'])
    n,hop,size=6144,1024,255*1024
    win=signal.windows.hann(n,sym=False).astype('f')
    step=192*hop
    pad=16*hop
    src=np.pad(x.T,((0,0),(pad,size)),mode='reflect')
    out=np.zeros_like(src)
    weight=np.zeros(src.shape[-1],'f')
    fade=signal.windows.tukey(size,0.24).astype('f')
    for i in range(0,len(x),step):
        report(27+int(25*i/len(x)),'Separating vocals and backing track')
        z=signal.stft(src[:,i:i+size],window=win,nperseg=n,noverlap=n-hop,boundary='even')[2]*win.sum()
        inp=np.stack([z.real,z.imag],axis=1).reshape(1,4,n//2+1,256)[:,:,:3072].copy()
        inp[:,:,:3]=0
        y=net.run(None,{net.get_inputs()[0].name:inp})[0].reshape(2,2,3072,256)
        z[:,-1]=0
        z[:,:3072]=(y[:,0]+1j*y[:,1])/win.sum()
        part=signal.istft(z,window=win,nperseg=n,noverlap=n-hop)[1]
        out[:,i:i+size]+=part*fade
        weight[i:i+size]+=fade
    backing=out[:,pad:pad+len(x)].T*(1.022/weight[pad:pad+len(x),None])
    return backing,(x-backing).mean(axis=1)

def transcribe(model,x):
    segments,_=model.transcribe(x,language='en',word_timestamps=True,beam_size=4,condition_on_previous_text=False)
    words=[]
    for s in segments:
        for w in s.words or []:
            key=re.sub("[^a-z0-9']",'',w.word.lower().replace('’',"'")).strip("'")
            if key and w.end>w.start:
                words.append((key,w.start,w.end))
    if not words:
        raise ValueError('No clear English words found. Try a recording with louder, clearer speech or vocals.')
    return words

def chorus():
    # Eighth-note grid, MIDI pitches. A short, independently arranged chorus.
    tick=60/130/2
    events=[]
    def line(start,words,notes,lengths):
        for w,p,d in zip(words.split(),notes,lengths,strict=True):
            events.append((w,start*tick,(start+d*.95)*tick,440*2**((p-69)/12)))
            start+=d
    for k in (8,40):
        line(k,"when i'm gone when i'm gone",[64,65,67,64,65,67],[1,1,5,1,1,5])
        line(k+14,"you're gonna miss me when i'm gone",[67,69,67,64,62,60,60],[1,2,2,2,1,1,6])
    line(72,"you're gonna miss me by my hair",[64,67,69,69,67,64,67],[1,2,2,2,1,1,5])
    line(88,"you're gonna miss me everywhere",[64,67,69,69,65],[1,2,2,2,7])
    line(104,"oh you're gonna miss me when i'm gone",[64,64,67,69,67,64,62,60],[2,1,2,2,2,1,1,8])
    track=np.zeros((round(128*tick*SR),2),'f')
    rng=np.random.default_rng(18)
    def hit(t,d,f,a,pan=0,noise=0):
        i=round(t*tick*SR)
        u=np.arange(round(d*SR))/SR
        tone=sum(np.sin(2*np.pi*f*h*u)/h**1.7 for h in (1,2,3,4))
        v=(tone+noise*rng.normal(size=len(u)))*a*np.exp(-5*u/d)*np.minimum(1,u*500)
        track[i:i+len(u)]+=v[:len(track)-i,None]*np.array([1-pan,1+pan])
    chords=[(48,52,55),(45,48,52),(41,45,48),(48,52,55),(43,47,50),(45,48,52),(41,45,48),(48,52,55),(48,52,55),(41,45,48),(48,52,55),(41,45,48),(43,47,50),(41,45,48),(43,47,50),(48,52,55)]
    for bar,ch in enumerate(chords):
        for j in (0,3,4,6):
            for m,p in enumerate(ch):
                hit(bar*8+j+.04*m,.65,440*2**((p+12-69)/12),.052,.3*(m-1))
        hit(bar*8,1.25,440*2**((ch[0]-69)/12),.17)
        for j in (0,4): hit(bar*8+j,.23,78,.21,noise=.1)
        for j in (2,6): hit(bar*8+j,.11,820,.06,.15,1.8)
        for j in (1,3,5,7): hit(bar*8+j,.065,490,.08,-.25,.35)
    return track,events

@lru_cache(None)
def phones(w):
    if not hasattr(phones,'lex'): phones.lex=cmudict.dict()
    return tuple(re.sub('[0-9]','',p) for p in phones.lex.get(w,[list(w)])[0])

def vowel(p): return p[0] in 'AEIOUaeiou'
def pieces(seq):
    nuclei=[i for i,p in enumerate(seq) if vowel(p)]
    split=[0]+[(a+b+1)//2 for a,b in zip(nuclei,nuclei[1:])]+[len(seq)]
    return [(seq[a:b],a/len(seq),b/len(seq)) for a,b in zip(split,split[1:])]

def matcher(words):
    exact=defaultdict(list)
    sounds=defaultdict(list)
    used=defaultdict(int)
    for w,a,b in words:
        exact[w].append((w,a,b))
        for ps,left,right in pieces(phones(w)):
            sounds[ps].append((w,a+(b-a)*left,a+(b-a)*right))
    @lru_cache(None)
    def nearest(ps):
        v=[p for p in ps if vowel(p)]
        def score(other):
            return (SequenceMatcher(None,ps,other).ratio()+.38*([p for p in other if vowel(p)]==v)+.11*(ps[0]==other[0]))
        return max(sounds,key=score)
    def pick(options,d):
        c=min(options,key=lambda c:abs(math.log(max(.01,c[2]-c[1])/d))+.7*used[c])
        used[c]+=1
        return c
    def find(w,d):
        if w in exact: return [pick(exact[w],d)]
        parts=pieces(phones(w))
        return [pick(sounds[nearest(ps)],d/len(parts)) for ps,_,_ in parts]
    return find

def pitch(x,sr):
    if len(x)<.055*sr: return 0
    freqs=pm.Sound(x,sr).to_pitch(.01,72,pitch_ceiling=750).selected_array['frequency']
    return float(np.median(freqs[freqs>0])) if np.any(freqs) else 0

def tune(x,n,hz):
    x=x.astype(float)
    if len(x)<2: return np.zeros(n)
    f=pitch(x,16000)
    if f and hz:
        while hz/f>1.85: hz/=2
        while hz/f<.55: hz*=2
    try:
        snd=pm.Sound(x,16000)
        m=call(snd,'To Manipulation',.01,72,600)
        if f and hz:
            tier=call(m,'Extract pitch tier')
            call(tier,'Remove points between',0,snd.duration)
            for t in (.2,.8): call(tier,'Add point',snd.duration*t,hz)
            call([tier,m],'Replace pitch tier')
        dur=call(m,'Extract duration tier')
        call(dur,'Add point',snd.duration/2,min(5,max(.25,n/SR/snd.duration)))
        call([dur,m],'Replace duration tier')
        x=call(m,'Get resynthesis (overlap-add)').values[0]
    except pm.PraatError:
        pass
    x=signal.resample(x,n)
    x*=min(8,.115/(np.mean(x*x)**.5+.0001))
    return x*signal.windows.tukey(n,min(1,600/n))

def render(video,output,clips,mix,temp,report):
    proxy=temp/'seek.mp4'
    raw=temp/'sound.raw'
    mix.astype('<f4').tofile(raw)
    report(70,'Preparing video for frame-accurate cuts')
    subprocess.run([FF,'-v','error','-i',str(video),'-an','-vf',
        'fps=25,scale=1280:720:force_original_aspect_ratio=decrease:force_divisible_by=2,pad=1280:720:(ow-iw)/2:(oh-ih)/2,setsar=1',
        '-pix_fmt','yuv420p','-c:v','libx264','-preset','ultrafast','-g','15','-crf','17',str(proxy)],check=True,creationflags=flags)
    cmd=[FF,'-v','error','-f','rawvideo','-s','1280x720','-pix_fmt','rgb24','-r','25','-i','-',
         '-f','f32le','-ar',str(SR),'-ac','2','-i',str(raw),'-c:v','libx264','-crf','18','-preset','veryfast','-pix_fmt','yuv420p','-c:a','aac','-b:a','192k','-movflags','+faststart',str(output)]
    fontpath='arialbd.ttf' if os.name=='nt' else 'DejaVuSans-Bold.ttf'
    total=math.ceil(len(mix)/SR*FPS)
    with av.open(str(proxy)) as reader, subprocess.Popen(cmd,stdin=subprocess.PIPE,creationflags=flags) as encoder:
        stream=reader.streams.video[0]
        stream.thread_count=2
        index=-1
        for frame in range(total):
            t=frame/FPS
            if frame%50==0: report(75+int(24*frame/total),'Rendering lyrics and video')
            if index<0 or (index+1<len(clips) and clips[index+1][0]<=t):
                while index+1<len(clips) and (index<0 or clips[index+1][0]<=t): index+=1
                start,end,w,a,b=clips[index]
                first=min(max(0,round(FPS*a)),max(0,stream.frames-1))
                reader.seek(int(first/FPS/stream.time_base),stream=stream)
                frames=reader.decode(stream)
                current=next(frames)
                previous=None
                font=ImageFont.truetype(fontpath,76)
                if font.getlength(w.upper())>1110:
                    font=ImageFont.truetype(fontpath,max(12,int(76*1110/font.getlength(w.upper()))))
            wanted=first+int(max(0,min(.999,(t-start)/(end-start)))*(b-a)*FPS)
            while current.time*FPS<wanted-.5:
                nxt=next(frames,None)
                if nxt is None: break
                current=nxt
            visible=start<=t<end
            if (current.pts,visible)!=previous:
                img=current.to_image()
                if visible:
                    d=ImageDraw.Draw(img)
                    label=w.upper()
                    half=font.getlength(label)/2+29
                    d.rounded_rectangle((640-half,545,640+half,655),20,fill='#11101c')
                    d.text((640,595),label,font=font,anchor='mm',fill='#c6ff61')
                data=img.tobytes()
                previous=(current.pts,visible)
            encoder.stdin.write(data)
        encoder.stdin.close()
        if encoder.wait(): raise RuntimeError('Video export failed. Check free disk space.')

def create(video,song,dest,report=print,model_name='base.en',balance=.82):
    dest=Path(dest)
    report(2,'Reading speech from video')
    src=audio(video,16000,1)[:,0]
    report(6,'Loading English speech model • first use downloads weights')
    CACHE.mkdir(parents=True,exist_ok=True)
    model=WhisperModel(model_name,device='cpu',compute_type='int8',download_root=str(CACHE))
    report(12,'Finding words in your video')
    words=[(w,a,min(b,len(src)/16000)) for w,a,b in transcribe(model,src) if a+.02<len(src)/16000]
    if not words: raise ValueError('No usable speech in the video.')
    report(24,f'Found {len(words)} spoken words')
    if song:
        backing,lead=separate(audio(song),report)
        report(53,'Recognizing lyrics and measuring sung notes')
        tokens=transcribe(model,signal.resample_poly(lead,160,441))
        events=[]
        for w,a,b in tokens:
            y=lead[int(SR*a):int(SR*b)]
            events.append((w,a,b,pitch(y,SR)))
    else:
        backing,events=chorus()
    del model
    report(59,'Matching words and syllables')
    find=matcher(words)
    backing*=min(3,.087/(np.mean(backing**2)**.5+1e-5))*balance
    voice=np.zeros(len(backing),'f')
    clips=[]
    log=[]
    for i,(w,start,end,f) in enumerate(events):
        report(60+int(9*i/len(events)),f'Tuning word {i+1} of {len(events)}  •  {w}')
        end=min(end,events[i+1][1] if i+1<len(events) else len(voice)/SR,len(voice)/SR)
        if end-start<.02: continue
        chosen=find(w,end-start)
        for j,(source,a,b) in enumerate(chosen):
            left=start+j*(end-start)/len(chosen)
            right=start+(j+1)*(end-start)/len(chosen)
            lo,hi=round(left*SR),round(right*SR)
            if hi<=lo: continue
            y=src[round(a*16000):round(b*16000)]
            voice[lo:hi]=tune(y,hi-lo,f)
            clips.append((left,right,w,a,b))
            log.append(dict(lyric=w,from_word=source,video_start=a,video_end=b,song_start=left,song_end=right,target_hz=f,exact=w==source))
    if not clips: raise ValueError('No timed lyrics were detected.')
    mixed=np.tanh(backing+voice[:,None]*1.2)
    with tempfile.TemporaryDirectory(dir=dest.parent) as folder:
        tmp=Path(folder)
        render(video,tmp/'out.mp4',clips,mixed,tmp,report)
        (tmp/'out.mp4').replace(dest)
    dest.with_suffix('.json').write_text(json.dumps(dict(transcript=words,cuts=log),indent=2),encoding='utf8')
    report(100,f'Exported {len(clips)} cuts • {sum(c["exact"] for c in log)} exact matches')
