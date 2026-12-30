#!/usr/bin/env python3
import argparse, json, subprocess, tempfile, time
from pathlib import Path
import os
import re
import shutil
import wave

from subtitle_format import choose_files

def run(*args):
    subprocess.run([str(x) for x in args], check=True)

def detect_yamnet(wav, model):
    import csv, tensorflow as tf, tensorflow_hub as hub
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

def result_paths(source):
    dest = source.with_name(source.stem+'-sans-musique'+source.suffix.lower())
    # Un MP3 et un MP4 homonymes peuvent coexister sans partager leur rapport.
    report = dest.with_suffix('.mp4.json' if dest.suffix == '.mp4' else '.json')
    return dest, report


def media_files(directory, media_type):
    return sorted(f for f in directory.rglob('*')
                  if f.is_file() and f.suffix.lower() == '.'+media_type
                  and not f.stem.casefold().endswith('-sans-musique'))


def load_yamnet():
    import tensorflow_hub as hub
    return hub.load('https://tfhub.dev/google/yamnet/1')


def process_file(source, model):
    dest, report_path = result_paths(source)
    if dest.exists() or report_path.exists():
        raise FileExistsError(f'Resultat existant conserve : {dest} / {report_path}')
    with tempfile.TemporaryDirectory(dir=source.parent) as tmp:
        wav = Path(tmp)/'analysis.wav'
        output = Path(tmp)/('clean'+source.suffix.lower())
        run('ffmpeg', '-nostdin', '-n', '-v', 'error', '-i', source, '-map', '0:a:0',
            '-vn', '-ac', '1', '-ar', '16000', '-c:a', 'pcm_s16le', wav)
        with wave.open(str(wav)) as w:
            duration = w.getnframes()/w.getframerate()
        start = time.monotonic()
        segments = detect_yamnet(wav, model)
        removed, keep = intervals(segments, duration, 10, 1)
        mapping = []
        offset = 0
        for a, b in keep:
            mapping.append(dict(original_start=a, original_end=b,
                                clean_start=offset, clean_end=offset+b-a))
            offset += b-a
        report = dict(engine='yamnet', source=str(source), duration=duration,
                      removed_seconds=duration-offset, kept_seconds=offset,
                      analysis_seconds=time.monotonic()-start, removed=removed,
                      segments=segments, mapping=mapping, min_music=10, padding=1)
        if not keep:
            raise ValueError('Aucun audio conserve')
        if not removed:
            shutil.copyfile(source, output)
        elif source.suffix.lower() == '.mp4':
            filters = []
            for j, (a, b) in enumerate(keep):
                filters.extend([
                    f'[0:v:0]trim=start={a:.6f}:end={b:.6f},setpts=PTS-STARTPTS[v{j}]',
                    f'[0:a:0]atrim=start={a:.6f}:end={b:.6f},asetpts=PTS-STARTPTS[a{j}]',
                ])
            filters.append(''.join(f'[v{j}][a{j}]' for j in range(len(keep)))
                           + f'concat=n={len(keep)}:v=1:a=1[vout][aout]')
            run('ffmpeg', '-nostdin', '-n', '-v', 'error', '-i', source,
                '-filter_complex', ';'.join(filters), '-map', '[vout]', '-map', '[aout]',
                '-c:v', 'libx264', '-preset', 'fast', '-crf', '20', '-pix_fmt', 'yuv420p',
                '-c:a', 'aac', '-b:a', '192k', '-movflags', '+faststart', output)
        else:
            filters = ';'.join(
                f'[0:a:0]atrim=start={a:.6f}:end={b:.6f},asetpts=PTS-STARTPTS[a{j}]'
                for j, (a, b) in enumerate(keep))
            filters += ';'+''.join(f'[a{j}]' for j in range(len(keep)))+f'concat=n={len(keep)}:v=0:a=1[out]'
            run('ffmpeg', '-nostdin', '-n', '-v', 'error', '-i', source,
                '-filter_complex', filters, '-map', '[out]', '-c:a', 'libmp3lame', '-q:a', '2', output)
        temp_report = Path(tmp)/'report.json'
        temp_report.write_text(json.dumps(report, indent=2), encoding='utf-8')
        os.link(temp_report, report_path)
        try:
            os.link(output, dest)
        except Exception:
            report_path.unlink()
            raise
    print(f'  {len(removed)} coupes; {duration-offset:.1f}s supprimees; {offset:.1f}s conservees', flush=True)
    return duration-offset


def main():
    p = argparse.ArgumentParser(description="Remove music passages from MP3/MP4 files with YAMNet.")
    p.add_argument('--directory', type=Path, default=Path(__file__).resolve().parent/'download')
    p.add_argument('--limit', type=int, default=0, help='Maximum number of pending episodes; 0 means all')
    p.add_argument('--interactive', action='store_true', help='Select files recursively in the directory')
    p.add_argument('--media-type', choices=('mp3', 'mp4'), default='mp3')
    args = p.parse_args()
    if args.limit < 0: p.error('Invalid limit')
    directory = args.directory.resolve(strict=True)
    if not directory.is_dir():
        p.error(f'Dossier introuvable : {directory}')
    if args.interactive:
        files = media_files(directory, args.media_type)
    elif args.media_type == 'mp4':
        files = media_files(directory, 'mp4')
    else:
        # Conserver le traitement historique sans selection des episodes d'origine.
        files = sorted(f for f in directory.iterdir() if f.is_file() and re.fullmatch(r'BreizhStorming-\d{4}-\d{2}-\d{2}-\d{4}\.mp3', f.name))
    pending = [f for f in files if not any(path.exists() for path in result_paths(f))]
    if args.interactive:
        if not pending:
            print(f'Aucun {args.media_type.upper()} en attente dans {directory}.')
            return 0
        for i, source in enumerate(pending, 1):
            print(f'{i}. {source.relative_to(directory)}')
        pending = choose_files(pending, 'Numeros (ex. 1,3,4) : ')
    if args.limit: pending = pending[:args.limit]
    print(f'{len(files)} originaux; {len(pending)} a traiter.', flush=True)
    if not pending: return
    if not shutil.which('ffmpeg'): p.error('ffmpeg introuvable')
    try:
        model = load_yamnet()
    except ImportError as exc:
        p.error(f'Dependances YAMNet manquantes : {exc}. Utiliser scripts/.venv-music/bin/python.')
    failures = []; total = 0
    for i, source in enumerate(pending, 1):
        print(f'[{i}/{len(pending)}] {source.name}', flush=True)
        try:
            total += process_file(source, model)
        except Exception as exc:
            failures.append(source.name); print(f'  ERREUR: {exc}',flush=True)
    print(f'Bilan: {len(pending)-len(failures)}/{len(pending)} termines; {total/60:.1f} minutes supprimees.')
    if failures: print('Echecs:', ', '.join(failures)); raise SystemExit(1)

if __name__ == '__main__': main()
