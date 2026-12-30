"""Offline, deterministic score rendering. Arrays use frames x stereo at 48 kHz."""
from pathlib import Path
import argparse, hashlib, json, math, re, shutil, struct, subprocess
from fractions import Fraction
import numpy as np
from quality import inspect_audio
from scipy import signal
from scipy.ndimage import gaussian_filter1d, maximum_filter1d

SR = 48000
TAU = math.tau
def frames(seconds):
    return round(SR * seconds)

def db(d):
    return 10.0 ** (d / 20)

def hz(m):
    return 440 * 2 ** ((m - 69) / 12)

def filt(x, cut, how='lowpass'):
    sos = signal.butter(2, cut, btype=how, fs=SR, output='sos')
    return signal.sosfilt(sos, x, axis=0).astype('f')

def envelope(n, attack, release):
    t = np.arange(n) / SR
    return (np.sin(np.clip(t/max(attack, .0001),0,1)*math.pi/2) *
            np.sin(np.clip(t[::-1]/max(release, .0001),0,1)*math.pi/2))**2

def normalized(x):
    return x / max(np.max(abs(x)), 1e-9)

def pcm(path):
    path = Path(path).resolve(strict=True)
    if not path.is_file():
        raise ValueError(path)
    data = subprocess.check_output(['ffmpeg','-nostdin','-v','error','-protocol_whitelist','file',
        '-i',str(path),'-ar',str(SR),'-ac','2','-f','f32le','-'])
    return np.frombuffer(data,'<f4').reshape(-1,2)

def voice(e, rng, base):
    kind = e['kind']
    n = frames(e['duration'])
    if n < 96:
        raise ValueError('Events need at least 2 ms')
    t = np.arange(n) / SR
    v = t / t[-1]
    pitch = hz(e.get('note',48)+e.get('cents',0)/100)
    phase = TAU*pitch*t
    a,r = .006,.095
    if kind == 'sample':
        if e.get('source') not in ('CC0','original'):
            raise ValueError('Declare verified source for each sample')
        raw = pcm(base/e['file'])[frames(e.get('offset',0)):]
        ratio = Fraction(float(e.get('speed',1)*pitch/hz(e.get('root',e.get('note',48))))).limit_denominator(1024)
        y = signal.resample_poly(raw[:math.ceil(n*ratio)+32],ratio.denominator,ratio.numerator,axis=0)[:n]
        a = .001
    elif kind in ('skin','metal','felt'):
        # The strike, moving resonant body and surface chatter have independent decays.
        partials = {'skin':[1,1.49,2.15,2.66,3.81,5.34],
                    'metal':[1,2.72,4.89,6.24,8.83,12.3],
                    'felt':[1,2.001,3.006,4.012,5.025,6.046]}[kind]
        a = .0014 if kind!='felt' else .004
        y = np.zeros(n)
        bend = {'skin':.28,'metal':.008,'felt':.001}[kind]
        for k,m in enumerate(partials):
            if m*pitch>17500: continue
            ph = (phase + TAU*pitch*bend*.033*(1-np.exp(-t/.033)))*m*rng.uniform(.999,1.001)
            y += np.sin(ph+rng.uniform(0,.5))*np.exp(-v*(4+k*1.46))/(k+1)**.93
        burst = filt(rng.standard_normal(n),[820,6300],'bandpass')
        y += (.22 if kind=='skin' else .058)*burst*np.exp(-t*57)
    elif kind == 'pad':
        # A slowly opening, independently detuned pair of voices.
        a,r = min(.52,t[-1]*.22),min(.76,t[-1]*.34)
        phi = phase[:,None]*np.array([.9984,1.0016])+np.sin(t[:,None]*[2.1,2.67])*.14
        y = sum(np.sin(phi*k+(.02*k*np.sin(5*t))[:,None])*
                (.58+.42*np.sin(v*math.pi))[:,None]**k/k**1.38
                for k in range(1,9) if pitch*k<17300)
    elif kind == 'swell':
        a,r = .1,.034
        air = rng.standard_normal((n,2))
        y = (filt(air,[100,1200],'bandpass')*3+
             filt(air,[1450,9500],'bandpass')*(v**3)[:,None])*(v**2.4)[:,None]
    elif kind == 'grains':
        # Scatter short filtered impulses. Density and pitch evolve over the shot.
        a,r = .042,.12
        y = np.zeros((n,2))
        for _ in range(round(t[-1]*e.get('density',48))):
            j = rng.integers(0,n-16)
            s = np.arange(min(n-j,rng.integers(200,2600))) / SR
            ring = np.sin(TAU*pitch*rng.uniform(.55,2.5)*s)
            ring_mix=e.get('ring',.09)
            z = (rng.normal(size=len(s))*.78+ring*ring_mix)*np.exp(-s*rng.uniform(255,710))
            z *= envelope(len(s),.0004,.002)
            y[j:j+len(z),rng.integers(2)] += z*rng.uniform(.25,1)*(.25+.75*j/n)
        y = filt(y,[910,13100],"bandpass")
    else:
        raise ValueError('Unknown voice '+kind)
    if not len(y): raise ValueError('Empty sample or offset outside recording')
    if e.get('reverse'): y=y[::-1]
    if y.ndim==1: y=np.repeat(y[:,None],2,axis=1)
    y = normalized(y)*envelope(len(y),e.get('attack',a),e.get('release',r))[:,None]
    return y.astype('f')

def arrange(spec, base, dry=None):
    names = [row['name'] for row in spec['tracks']]
    n = frames(spec['seconds'])
    if n<SR//4 or not names or len(names)!=len(set(names)):
        raise ValueError('Use unique track names and a duration of at least 250 ms')
    rng = np.random.default_rng(spec.get('seed',41))
    shape = (len(names),n,2)
    buses = np.zeros(shape,'f') if dry is None else np.array(dry,dtype='f',copy=True)
    if buses.shape!=shape: raise ValueError('Dry track shape differs from score')
    for e in spec['events']:
        b = buses[names.index(e['track'])]
        if not 0<=e['at']<spec['seconds']:raise ValueError('Start outside score')
        jitter = e.get('jitter_ms',0)/1000
        i = max(0,frames(e['at']+rng.uniform(-jitter,jitter)))
        y = voice(e,rng,Path(base))[:max(0,n-i)]
        if not len(y): raise ValueError('Jitter moved event outside score')
        pan = np.linspace(e.get('pan',0),e.get('end_pan',e.get('pan',0)),len(y))
        if np.max(abs(pan))>1: raise ValueError('Pan outside [-1,1]')
        var = e.get('variation_db',0)
        y *= np.sqrt(np.column_stack([1-pan,1+pan]))*db(e['db']+rng.uniform(-var,var))
        b[i:i+len(y)] += y
    return buses

def smooth_gain(x, keys):
    if not keys:return
    ts,levels = zip(*keys)
    if np.any(np.diff(ts)<=0): raise ValueError('Gain times must increase')
    x *= np.interp(np.arange(len(x))/SR,ts,db(np.array(levels))).astype('f')[:,None]

def room(rng,seconds):
    t = np.arange(frames(seconds))/SR
    air = rng.normal(size=(len(t),2))
    ir = np.zeros_like(air)
    for band,decay,weight in [([150,780],6.6,.78),([780,3950],8,.55),([3950,13000],12,.29)]:
        tail = filt(air,band,'bandpass')*(np.exp(-decay*t/seconds)*np.clip((t-.022)/.045,0,1))[:,None]
        ir += weight*tail/max(np.linalg.norm(tail),1e-8)
    for ch in (0,1):
        for ms,v in [(15,.33),(23,.27),(36,-.18),(49,.14),(61,-.11)]:
            ir[frames((ms+rng.uniform(-2,2))/1000),ch]+=v
    return ir.astype('f')

def curve1ms(x,values):
    x *= np.interp(np.arange(len(x))/48,np.arange(len(values))+.5,values).astype('f')[:,None]

def peaks(x):
    return np.max(abs(np.pad(x,((0,(-len(x))%48),(0,0)))).reshape(-1,96),axis=1)

def mix(buses,spec):
    cfg = spec['tracks']
    if not np.isfinite(buses).all():raise ValueError('Non-finite audio')
    ir = room(np.random.default_rng(spec.get('seed',41)+1),max(.15,spec.get('room',2.5)))
    sidechains = {row['name']:peaks(x) for x,row in zip(buses,cfg)}
    for x,row in zip(buses,cfg):
        x[:]=filt(x,row.get('hp',25),'highpass')
        for center,q,decibels in row.get('eq',[]):
            # RBJ peaking EQ. Each filter stays within its instrument lane.
            w=TAU*center/SR
            alpha=math.sin(w)/(2*q)
            A=db(decibels/2)
            b=[1+alpha*A,-2*math.cos(w),1-alpha*A]
            a=[1+alpha/A,b[1],1-alpha/A]
            x[:]=signal.lfilter(b,a,x,axis=0)
        smooth_gain(x,row.get('gain'))
        x*=db(row.get('trim',0))
        if row.get('drive',0):
            d=row['drive']/max(np.max(abs(x)),1e-8)
            x[:]=np.tanh(x*d)/d
        if row.get('duck'):
            key,amount = row['duck']
            p = sidechains[key]
            env = gaussian_filter1d(maximum_filter1d(p,65),24)
            curve1ms(x,db(-amount*np.minimum(1,env/max(np.quantile(p,.99),1e-6))))
        if row.get('delay'):
            ms,g = row['delay']
            shift=frames(ms/1000)
            if not 0<shift<len(x):raise ValueError('Delay outside cue')
            x[shift:]+=filt(x[:-shift,::-1],[290,5100],'bandpass')*g
        if row.get('send',0):
            wash=signal.oaconvolve(filt(x,169,'highpass'),ir,axes=0)[:len(x)]
            x+=row['send']*(.8*wash+.2*wash[:,::-1])
        mid=x.mean(1)
        side=filt((x[:,0]-x[:,1])*.5,136,'highpass')*row.get('width',1)
        x[:,0],x[:,1]=mid+side,mid-side
        x*=envelope(len(x),.004,spec.get('fade',.76)).astype('f')[:,None]
    return buses

def pipe(x,args):
    return subprocess.run(['ffmpeg','-nostdin','-hide_banner','-nostats','-y','-f','f32le',
        '-ar',str(SR),'-ac','2','-i','-',*args],input=x.astype('<f4').tobytes(),capture_output=True,check=True).stderr.decode()

def measure(x):
    log=pipe(x,['-af','ebur128=peak=true:framelog=verbose','-f','null','-'])
    return [float(re.findall(k+r'\s+(-?[0-9.]+)',log)[-1]) for k in ['I:','Peak:']]

def master(buses,lufs=-14,ceiling=-2.1):
    # Link the limiter across all lanes. Independent limiting would change the sum.
    if np.max(abs(buses))<1e-7: raise ValueError('Silent score')
    x=buses.sum(0)
    level=measure(x)[0]
    if level<=-69:raise ValueError('Score below integrated loudness gate')
    buses*=db(lufs-level)
    margin=.24
    for _ in range(12):
        m=buses.sum(0)
        profile=maximum_filter1d(peaks(m),19)
        g=gaussian_filter1d(np.minimum(1,db(ceiling-margin)/np.maximum(profile,1e-7)),2.9)
        for x in buses:curve1ms(x,g)
        loud,peak=measure(buses.sum(0))
        if peak>ceiling+.05:
            margin=min(3,margin+peak-ceiling)
        adjust=min(lufs-loud,.9) if _<11 else min(lufs-loud,ceiling-peak)
        buses*=db(adjust)
        if abs(adjust)<.055 and peak<=ceiling+.05: break
    return buses

def chunk(tag,data):
    return tag+struct.pack('<I',len(data))+data+b'\0'*(len(data)%2)

def mark(path,marks,n):
    if not marks:return
    buf=path.read_bytes()
    assert buf[:4]==b'RIFF' and buf[8:12]==b'WAVE'
    cue=struct.pack('<I',len(marks))
    labels=b'adtl'
    prev=-1
    for i,(t,label) in enumerate(marks,1):
        pos=frames(t)
        if not prev<pos<n:raise ValueError('Check marker times')
        prev=pos
        cue+=struct.pack('<II4sIII',i,pos,b'data',0,0,pos)
        labels+=chunk(b'labl',struct.pack('<I',i)+label.encode()+b'\0')
    path.write_bytes(chunk(b'RIFF',buf[8:]+chunk(b'cue ',cue)+chunk(b'LIST',labels)))

def export(spec,buses,folder):
    folder=Path(folder)
    folder.mkdir(parents=True,exist_ok=False)
    y=buses.sum(0)
    if not np.isfinite(y).all() or np.max(abs(buses))>=1:raise ValueError('Stem clipping or invalid samples')
    wav=folder/'mix.wav'
    pipe(y,['-c:a','pcm_s24le',str(wav)])
    mark(wav,spec.get('marks',[]),len(y))
    pipe(y,['-b:a','320k',str(folder/'preview.mp3')])
    check=np.zeros_like(y)
    for i,x in enumerate(buses):
        path=folder/f'{i:02}.flac'
        pipe(x,['-sample_fmt','s32','-c:a','flac',str(path)])
        check+=pcm(path)
    fp=pcm(wav)
    residual=float(np.max(abs(fp-check)))
    if residual>2e-6:raise ValueError('The exported parts diverge from the WAV')
    stats={}
    for label,x in [('master',fp),('preview',pcm(folder/'preview.mp3'))]:
        l,p=measure(x)
        if len(x)!=frames(spec['seconds']) or p>-1.5 or abs(l-spec.get('lufs',-14))>.55:
            raise ValueError((label,l,p,len(x)))
        mono=10*np.log10(np.mean(x.mean(1)**2)/np.mean(x**2))
        stats[label]=dict(**inspect_audio(x),lufs=l,peak_dbtp=p,mono_db=round(float(mono),2))
    stats['max_sum_error']=residual
    stats['sha256']=hashlib.sha256(wav.read_bytes()).hexdigest()
    (folder/'measurements.json').write_text(json.dumps(stats,indent=2))
    (folder/'score.json').write_text(json.dumps(spec,indent=2))
    return stats

def produce(spec,base,folder,dry=None):
    x=arrange(spec,base,dry)
    return export(spec,master(mix(x,spec),spec.get('lufs',-14),spec.get('ceiling',-2.1)),folder)

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('score',type=Path)
    p.add_argument('destination',type=Path)
    args=p.parse_args()
    print(produce(json.loads(args.score.read_text()),args.score.parent,args.destination))
