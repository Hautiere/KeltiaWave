#!/usr/bin/env python3
import argparse, json, subprocess, tempfile, time
from pathlib import Path

def run(*args):
    subprocess.run([str(x) for x in args], check=True)

def detect_ina(wav):
    from inaSpeechSegmenter import Segmenter
    return [(float(a),float(b),str(label)) for label,a,b in Segmenter()(str(wav))]

def detect_yamnet(wav):
    import csv, tensorflow as tf, tensorflow_hub as hub
    model=hub.load('https://tfhub.dev/google/yamnet/1')
    with open(model.class_map_path().numpy().decode(), encoding='utf-8') as f:
        names=[r['display_name'] for r in csv.DictReader(f)]
    audio,_=tf.audio.decode_wav(tf.io.read_file(str(wav)),desired_channels=1)
    scores,_,_=model(tf.squeeze(audio,axis=1))
    speech=[i for i,n in enumerate(names) if n in ('Speech','Conversation','Narration, monologue','Male speech, man speaking','Female speech, woman speaking','Child speech, kid speaking')]
    music=[i for i,n in enumerate(names) if n in ('Music','Singing','Choir','Song','Musical instrument')]
    result=[]
    for i,row in enumerate(scores.numpy()):
        s=max(row[j] for j in speech); m=max(row[j] for j in music)
        label='music' if m>=0.35 and m>s*1.5 and s<0.25 else 'keep'
        result.append((i*.48,(i+1)*.48,label))
    return result

def intervals(segments,duration,min_music,padding):
    merged=[]
    for a,b,label in segments:
        if label.lower()!='music': continue
        a=max(0,a); b=min(duration,b)
        if b<=a: continue
        if merged and a<=merged[-1][1]+.01: merged[-1][1]=max(b,merged[-1][1])
        else: merged.append([a,b])
    removed=[[a+padding,b-padding] for a,b in merged if b-a>=min_music and b-a>2*padding]
    keep=[]; pos=0
    for a,b in removed:
        if a>pos: keep.append([pos,a])
        pos=b
    if pos<duration: keep.append([pos,duration])
    return removed,keep

def main():
    p=argparse.ArgumentParser(description='Compare music detectors on a local podcast; never overwrite source.')
    p.add_argument('mp3',nargs='?',type=Path); p.add_argument('--engine',choices=['ina','yamnet','both'],default='ina')
    p.add_argument('--min-music',type=float,default=10); p.add_argument('--padding',type=float,default=1)
    p.add_argument('--minutes',type=float,default=0,help='Analyze only first N minutes; 0 means full episode')
    args=p.parse_args()
    if min(args.min_music,args.padding,args.minutes)<0: p.error('Parameters must be nonnegative')
    source=args.mp3
    if source is None:
        files=sorted((Path(__file__).resolve().parent/'download').glob('BreizhStorming*.mp3'))
        if not files: p.error('No MP3 found; supply a file path')
        for i,f in enumerate(files,1): print(i,f.name)
        choice=int(input('Episode number: ')); source=files[choice-1] if 1<=choice<=len(files) else None
        if source is None: p.error('Invalid choice')
    source=source.resolve(strict=True)
    out=source.parent/'music-tests'/source.stem; out.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        wav=Path(tmp)/'analysis.wav'
        limit=['-t',str(args.minutes*60)] if args.minutes else []
        run('ffmpeg','-v','error','-y','-i',source,*limit,'-vn','-ac','1','-ar','16000','-c:a','pcm_s16le',wav)
        import wave
        with wave.open(str(wav)) as w: duration=w.getnframes()/w.getframerate()
        for engine in (['ina','yamnet'] if args.engine=='both' else [args.engine]):
            start=time.monotonic(); print('Analyzing',engine,flush=True)
            segments=(detect_ina if engine=='ina' else detect_yamnet)(wav)
            removed,keep=intervals(segments,duration,args.min_music,args.padding)
            mapping=[]; offset=0
            for a,b in keep:
                mapping.append(dict(original_start=a,original_end=b,clean_start=offset,clean_end=offset+b-a)); offset+=b-a
            report=dict(engine=engine,source=str(source),duration=duration,removed_seconds=duration-offset,kept_seconds=offset,analysis_seconds=time.monotonic()-start,removed=removed,segments=segments,mapping=mapping)
            (out/f'{engine}.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
            if keep:
                filters=';'.join(f'[0:a]atrim=start={a:.6f}:end={b:.6f},asetpts=PTS-STARTPTS[a{i}]' for i,(a,b) in enumerate(keep))
                filters+=';'+''.join(f'[a{i}]' for i in range(len(keep)))+f'concat=n={len(keep)}:v=0:a=1[out]'
                run('ffmpeg','-v','error','-y','-i',source,'-filter_complex',filters,'-map','[out]','-c:a','libmp3lame','-q:a','2',out/f'{engine}.speech.mp3')
            print(f'{engine}: removed {duration-offset:.1f}s / {duration:.1f}s; kept {offset:.1f}s')
    print('Results:',out)
if __name__=='__main__': main()
