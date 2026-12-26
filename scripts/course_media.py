"""Local reference voice, shot clock, two synchronized renders and review package."""
import argparse
from difflib import SequenceMatcher
from pathlib import Path
import html
import json
import math
import re
import shutil
import subprocess
import sys
import wave

from course_run import digest, snapshot


def read(p):
    return json.loads(p.read_text('utf-8'))


def save(p, data):
    p.write_text(json.dumps(data, ensure_ascii=False, indent=2), 'utf-8')


def stamp(frame):
    sec, ms = divmod(round(frame*1000/30), 1000)
    return f'{sec//3600:02}:{sec//60%60:02}:{sec%60:02},{ms:03}'


def speak(q, lesson):
    sys.path.insert(0, str(lesson))
    from voice import synthesize
    synthesize(q)


def align(q, lesson):
    from faster_whisper import WhisperModel
    model = WhisperModel('small.en', device='cpu', compute_type='int8', local_files_only=True,
                         download_root=str(lesson.parents[1]/'runtime/asr/models'))
    record = read(q/'voice.json')
    clips = record['clips']
    start = 0
    cues = []
    issues = []
    with wave.open(str(q/'master.wav'), 'wb') as master:
        master.setparams((1, 2, 48000, 0, 'NONE', ''))
        for i,(s,c) in enumerate(zip(read(q/'spoken.json'),clips,strict=True)):
            src = q/'audio'/record['voice']/c['file']
            if digest(src)!=c['sha256'] or s['id']!=c['id']:
                raise ValueError(s['id'])
            with wave.open(str(src),'rb') as wav:
                if wav.getparams()[:3] != (1,2,48000):
                    raise ValueError(src)
                n = wav.getnframes()
                frames = math.ceil(n/1600)+6
                master.writeframes(wav.readframes(n)+bytes((frames*1600-n)*2))
            segs,_ = model.transcribe(str(src), language='en', word_timestamps=True, condition_on_previous_text=False)
            words = [dict(word=w.word,start=w.start,end=w.end) for seg in segs for w in seg.words]
            tokens = lambda t: re.findall('[a-z]+|[0-9]+', t.lower())
            score = SequenceMatcher(None,tokens(s['voice']),tokens(''.join(w['word'] for w in words)),autojunk=False).ratio()
            if score < .8 or frames > 450 or not words:
                issues.append(s['id'])
            cues.append(dict(**s,start=start,frames=frames,score=score,words=words))
            start += frames
    save(q/'timeline.json', cues)
    for lang in ('en','zh','both'):
        rows = []
        for i,s in enumerate(cues,1):
            caption = s['en']+'\n'+s['zh'] if lang=='both' else s[lang]
            rows.append(f"{i}\n{stamp(s['start'])} --> {stamp(s['start']+s['frames'])}\n{caption}\n\n")
        (q/f'{lang}.srt').write_text(''.join(rows),'utf8')
    report = dict(frames=start, seconds=start/30, issues=issues, profile=record['voice'])
    save(q/'preflight.json',report)
    page = '<!doctype html><meta charset=utf-8><audio controls src="master.wav"></audio>'
    for i,s in enumerate(cues):
        page += f'<h2>{s["id"]} · {s["start"]/30:.2f}s · ASR {s["score"]:.1%}</h2>'
        page += f'<img width="960" src="both{i}.png"><p>'+html.escape(''.join(w['word'] for w in s['words']))+'</p>'
    (q/'preflight.html').write_text(page,'utf8')
    if issues or not 480<=start/30<=1200:
        raise ValueError(report)


def render(q):
    cues = read(q/'timeline.json')
    for mode in ['clean','both']:
        listing = ''.join(f"file '{mode}{i}.png'\noption framerate 30\nduration {s['frames']/30:.9f}\n"
                          for i,s in enumerate(cues))
        (q/'frames.txt').write_text(listing+f"file '{mode}{len(cues)-1}.png'\noption framerate 30\n",'ascii')
        subprocess.run(['ffmpeg','-v','error','-y','-f','concat','-safe','0','-i','frames.txt','-i','master.wav',
                        '-vf','fps=30','-t',str(sum(s['frames'] for s in cues)/30),
                        '-c:v','libx264','-pix_fmt','yuv420p','-crf','16','-c:a','aac','-b:a','192k',
                        '-movflags','+faststart',mode+'.mp4'],cwd=q,check=True)


def qc(q):
    frames = sum(s['frames'] for s in read(q/'timeline.json'))
    hashes = []
    for mode in ['clean','both']:
        file = str(q/(mode+'.mp4'))
        streams = json.loads(subprocess.check_output(['ffprobe','-v','error','-show_streams','-of','json',file]))['streams']
        v,a = streams
        if (v['width'],v['height'],v['r_frame_rate'],int(v['nb_frames']))!=(1920,1080,'30/1',frames) or abs(float(a['duration'])-frames/30)>.05:
            raise ValueError(file)
        r = subprocess.run(['ffmpeg','-nostats','-xerror','-i',file,'-vf','blackdetect=d=0.2,freezedetect=d=15',
                            '-f','null','-'],capture_output=True,check=True)
        if b'black_start:' in r.stderr or b'freeze_start:' in r.stderr:
            raise ValueError(r.stderr[-2000:])
        hashes.append(subprocess.check_output(['ffmpeg','-v','error','-i',file,'-map','0:a','-f','hash','-']))
    if hashes[0]!=hashes[1]:
        raise ValueError('Audio mismatch')
    save(q/'qc.json',dict(frames=frames,audio=hashes[0].decode().strip(),status='technical checks only'))


def package(q):
    target = q.parents[3]/'deliver'/q.parent.parent.name/q.parent.name/q.name
    files = ['clean.mp4','both.mp4','en.srt','zh.srt','both.srt','master.wav','timeline.json','computed_data.json',
             'references.md','calculation_check.md','preflight.json','qc.json','pages.md']
    checks = {name:digest(q/name) for name in files}
    if target.exists():
        if read(target/'manifest.json')!=checks or any(digest(target/n)!=h for n,h in checks.items()):
            raise FileExistsError(target)
        return
    temp = target.with_name(target.name+'.partial')
    temp.mkdir(parents=True)
    for name,h in checks.items():
        shutil.copyfile(q/name,temp/name)
        if digest(temp/name)!=h:
            raise ValueError(name)
    save(temp/'manifest.json',checks)
    temp.rename(target)


if __name__=='__main__':
    action,folder,lesson = sys.argv[1:]
    q = Path(folder).resolve()
    lesson = Path(lesson).resolve()
    if action=='prepare':
        save(q/'spoken.json',[dict(**s,voice=s['en'].replace('B-Class','B class')) for s in read(q/'voice-plan.json')['shots']])
    elif action in ('align','speak'):
        globals()[action](q,lesson)
    elif action in ('render','qc','package'):
        globals()[action](q)
    else:
        raise ValueError(action)
