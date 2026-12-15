#!/usr/bin/env python3
"""Generate an original Indonesian melodic male-voice soundtrack for the date invitation."""
import math, os, subprocess, tempfile, wave
import numpy as np

SR = 22050
BPM = 86
BEAT = 60.0 / BPM
BAR = 4.0 * BEAT

# Original lyrics and melody contour. One row is one musical bar.
LINES = [
    ("Pa-gi ki-ta ber-te-mu", [64,67,69,67,64,62,60]),
    ("A-ku me-li-hat se-nyum-mu", [60,62,64,67,69,67,64,62]),
    ("Ko-ta me-nyim-pan ce-ri-ta", [60,64,67,69,67,64,62,60]),
    ("Ha-ti ki-ta le-bih te-nang", [62,64,65,69,67,65,64,62]),
    ("Nazhifa de-ngar-kan la-gu", [65,67,69,72,71,69,67]),
    ("Ba-ni me-nyim-pan ha-rap-an", [64,65,67,69,72,71,69,67]),
    ("Se-mo-ga ki-ta ber-sa-ma", [65,67,69,72,74,72,69,67]),
    ("sam-pai u-si-a me-nu-a", [67,69,72,74,72,69,67,65]),
    ("Nazhifa pu-ja-an ha-ti", [69,72,74,76,74,72,69]),
    ("Ba-ni te-tap me-mi-lih-mu", [67,69,72,74,76,74,72,69]),
    ("Se-ti-ap lang-kah ber-sa-ma", [69,72,74,76,79,76,74,72]),
    ("Kau ja-di ru-mah ba-gi-ku", [72,74,76,79,76,74,72,67]),
    ("Di an-ta-ra ri-uh ko-ta", [64,67,69,72,69,67,64,62]),
    ("kau ha-dir ba-wa ca-ha-ya", [64,67,69,72,74,72,69,67]),
    ("Ka-lau ma-lam mu-lai ti-ba", [65,69,72,74,72,69,67,65]),
    ("lam-pu ko-ta ja-di sak-si", [65,67,69,72,74,72,69,67]),
    ("Nazhifa pu-ja-an ha-ti", [69,72,74,76,79,76,74]),
    ("Ba-ni te-tap me-mi-lih-mu", [67,69,72,74,79,76,74,72]),
    ("Se-ti-ap lang-kah ber-sa-ma", [69,72,74,76,81,79,76,74]),
    ("Kau ja-di ru-mah ba-gi-ku", [72,74,76,79,81,79,76,72]),
]

CHORDS = [
    ([60,64,67,71],48), ([59,62,67,71],47), ([57,60,64,67],45), ([53,57,60,65],41),
    ([55,59,62,65],43), ([57,60,64,67],45), ([53,57,60,65],41), ([55,59,62,65],43),
]
ARP = [0,2,1,2,3,2,1,2]


def tokens(line):
    parts=[]
    for word in line.split():
        parts.extend(word.split("-") if "-" in word else [word])
    return [p for p in parts if p]


def read_wav(path):
    with wave.open(path,"rb") as w:
        sr=w.getframerate(); ch=w.getnchannels(); width=w.getsampwidth(); n=w.getnframes(); raw=w.readframes(n)
    if width!=2: raise RuntimeError("eSpeak WAV was not 16-bit PCM")
    y=np.frombuffer(raw,dtype="<i2").astype(np.float32)/32768.0
    if ch>1: y=y.reshape(-1,ch).mean(axis=1)
    if sr!=SR:
        old=np.arange(len(y))/sr; new=np.arange(int(len(y)*SR/sr))/SR
        y=np.interp(new,old,y).astype(np.float32)
    return y


def make_syllable(text,midi,tmp_path,voice_bin):
    pitch=max(34,min(78,round(53+(midi-60)*1.45)))
    subprocess.run([voice_bin,"-v","id","-s","205","-p",str(pitch),"-a","150","-z","-w",tmp_path,text],check=True,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
    y=read_wav(tmp_path)
    if not len(y): return np.zeros(int(.1*SR),dtype=np.float32)
    peak=float(np.max(np.abs(y)))
    if peak>0:
        ix=np.where(np.abs(y)>max(.008,peak*.035))[0]
        if len(ix): y=y[max(0,int(ix[0])-100):min(len(y),int(ix[-1])+int(.09*SR))]
    return y.astype(np.float32)


def tone_add(buf,start,duration,freq,amp,decay,kind="sine"):
    a=max(0,int(start*SR)); b=min(len(buf),a+int(duration*SR))
    if b<=a: return
    t=np.arange(b-a,dtype=np.float32)/SR
    phase=2*np.pi*freq*t
    if kind=="triangle":
        x=(2/np.pi)*np.arcsin(np.sin(phase))
    else:
        x=np.sin(phase)+.22*np.sin(2*phase)+.06*np.sin(3*phase)
    env=np.exp(-t/max(.04,decay))
    buf[a:b]+=amp*x*env


def midi_hz(m): return 440.0*2.0**((m-69)/12.0)


def main():
    voice_bin="espeak-ng" if subprocess.call(["bash","-lc","command -v espeak-ng >/dev/null 2>&1"])==0 else "espeak"
    vocals=[]
    with tempfile.TemporaryDirectory() as td:
        for row,(line,notes) in enumerate(LINES):
            syll=tokens(line)
            if len(notes)!=len(syll):
                pos=np.linspace(0,len(notes)-1,len(syll))
                notes=[notes[int(round(x))] for x in pos]
            slot=BAR/len(syll)
            bar=np.zeros(int(BAR*SR),dtype=np.float32)
            for k,(sy,note) in enumerate(zip(syll,notes)):
                wav_path=os.path.join(td,f"syllable_{row}_{k}.wav")
                seg=make_syllable(sy,note,wav_path,voice_bin)
                target=int(slot*.87*SR)
                if len(seg)>target: seg=seg[:target]
                fade=min(int(.012*SR),len(seg)//3)
                if fade>0:
                    seg[:fade]*=np.linspace(0,1,fade)
                    seg[-fade:]*=np.linspace(1,0,fade)
                start=int(k*slot*SR); end=min(len(bar),start+len(seg))
                if end>start: bar[start:end]+=seg[:end-start]
            vocals.append(bar)
    voice=np.concatenate(vocals)
    voice=np.tanh(voice*1.5)*.76

    duration=len(voice)/SR
    music=np.zeros_like(voice)
    for bar_idx in range(len(LINES)):
        chord,root=CHORDS[bar_idx%len(CHORDS)]
        start=bar_idx*BAR
        for note in chord:
            tone_add(music,start,BAR,midi_hz(note+12),.012,2.7,"sine")
        for step in range(8):
            note=chord[ARP[step]]+12+(12 if step==4 else 0)
            tone_add(music,start+step*BEAT/2,.58,midi_hz(note),.12,.48,"triangle")
        tone_add(music,start,1.35,midi_hz(root),.095,.8,"sine")
        tone_add(music,start+2*BEAT,1.35,midi_hz(root+7),.07,.8,"sine")
        for beat in (1.5,3.5):
            tone_add(music,start+beat*BEAT,.45,midi_hz(chord[2]+19),.035,.25,"triangle")

    mix=voice*.88+music*.44
    for delay,gain in ((.11,.12),(.23,.07),(.39,.035)):
        n=int(delay*SR); mix[n:]+=mix[:-n]*gain
    fade=int(.8*SR)
    mix[:fade]*=np.linspace(0,1,fade); mix[-fade:]*=np.linspace(1,0,fade)
    mix=np.tanh(mix*1.12)
    outdir=os.path.join(os.getcwd(),"assets"); os.makedirs(outdir,exist_ok=True)
    wavfile=os.path.join(outdir,"satu-hari-bersamamu-vokal.wav")
    mp3file=os.path.join(outdir,"satu-hari-bersamamu-vokal.mp3")
    pcm=np.clip(mix,-1,1)
    pcm=(pcm*32767).astype("<i2")
    with wave.open(wavfile,"wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes(pcm.tobytes())
    subprocess.run(["ffmpeg","-y","-hide_banner","-loglevel","error","-i",wavfile,"-codec:a","libmp3lame","-b:a","40k","-ar",str(SR),"-ac","1",mp3file],check=True)
    os.remove(wavfile)
    print(f"Generated {mp3file} ({duration:.1f}s)")


if __name__=="__main__": main()
