#!/usr/bin/env python3
# Copyright (c) 2026 Giovanni Brees. Free to use, not for resale: see LICENSE.
# Uses the vendored ffmpeg-skill (MIT, kajisho5/ffmpeg-skill) for delivery checks: see THIRD_PARTY_NOTICES.md.
"""Long footage to short vertical clips (podcasts, interviews, talks, streams, 1 to 20+ hours).

Runs on your own machine. No cloud, no API keys, no credits. Needs ffmpeg, Python 3.10+,
faster-whisper and opencv-python (see requirements-checks.txt).

    python3 longclips.py scan   <footage folder or files...> --work work/   # transcribe everything once (cached, resumable)
    python3 longclips.py find   --work work/ [--min 20 --max 60 --top 40]  # rank self-contained moments
    python3 longclips.py render --work work/ [--top 10 | --ids 1,4,7]      # 9:16, face-tracked, captions, -14 LUFS
    python3 longclips.py review --work work/                                # one HTML page with every clip

The ranking is a first pass. In Claude Code, ask Claude to read work/candidates.md, drop weak or
out-of-context picks, tighten in and out points in work/candidates.json, and write a hook title per clip
before you render. Every rendered clip is then checked with the vendored ffmpeg-skill (check.py, reels).
"""
import argparse, json, os, re, subprocess, sys, math, html, shutil
from pathlib import Path
import numpy as np

VIDEO_EXT = {'.mp4', '.mov', '.mkv', '.m4v', '.webm', '.avi', '.mts', '.mxf'}
ROOT = Path(__file__).resolve().parent
FFSKILL = ROOT / '.claude' / 'skills' / 'ffmpeg-skill' / 'scripts'

HOOK_WORDS = set('''you your why how what secret mistake never always nobody everyone biggest worst best truth
problem stop wrong money free fast simple easy hard real actually honestly crazy insane important lesson learned
first last only because'''.split())
FILLER = {'um', 'uh', 'erm', 'like', 'you know', 'sort of', 'kind of'}


def run(cmd, **kw):
    return subprocess.run(cmd, check=True, **kw)


def probe_duration(p):
    out = subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', str(p)],
                         capture_output=True, text=True).stdout.strip()
    return float(out or 0)


def has_video(p):
    out = subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'v', '-show_entries', 'stream=codec_type',
                          '-of', 'csv=p=0', str(p)], capture_output=True, text=True).stdout
    return 'video' in out


# ---------------------------------------------------------------- scan
def scan(a):
    work = Path(a.work); (work / 'transcripts').mkdir(parents=True, exist_ok=True)
    files = []
    for s in a.inputs:
        s = Path(s)
        files += sorted(f for f in s.rglob('*') if f.suffix.lower() in VIDEO_EXT) if s.is_dir() else [s]
    if not files: sys.exit('no video files found')
    from faster_whisper import WhisperModel
    import numpy as np
    model = None
    index = json.loads((work / 'index.json').read_text()) if (work / 'index.json').exists() else {}
    total = sum(probe_duration(f) for f in files)
    print(f'{len(files)} files, {total/3600:.1f} h of footage')
    for f in files:
        key = f.stem
        out = work / 'transcripts' / f'{key}.json'
        if out.exists():
            print(f'  cached   {f.name}'); index[key] = str(f.resolve()); continue
        print(f'  transcribing {f.name} ({probe_duration(f)/60:.0f} min)...', flush=True)
        pcm = subprocess.run(['ffmpeg', '-nostdin', '-loglevel', 'error', '-i', str(f), '-vn', '-ac', '1', '-ar', '16000',
                              '-f', 'f32le', '-'], capture_output=True, check=True).stdout
        audio = np.frombuffer(pcm, np.float32)
        if model is None:
            model = WhisperModel(a.model, device='auto', compute_type='auto')
        segs, info = model.transcribe(audio, word_timestamps=True, vad_filter=True,
                                      language=a.language or None)
        words = [{'w': w.word.strip(), 's': round(w.start, 2), 'e': round(w.end, 2)}
                 for s in segs for w in (s.words or []) if w.word.strip()]
        # loudness per second (speech energy), for spotting lively moments
        sec = 16000; n = len(audio) // sec
        rms = [float(np.sqrt(np.mean(audio[i*sec:(i+1)*sec] ** 2)) + 1e-9) for i in range(n)]
        db = [round(20 * math.log10(r), 1) for r in rms]
        json.dump({'file': str(f.resolve()), 'language': info.language, 'duration': len(audio) / sec,
                   'has_video': has_video(f), 'words': words, 'db': db}, open(out, 'w'))
        index[key] = str(f.resolve())
        (work / 'index.json').write_text(json.dumps(index, indent=1))
        print(f'    {len(words)} words, language {info.language}')
    (work / 'index.json').write_text(json.dumps(index, indent=1))
    print('done. next: longclips.py find --work', a.work)


# ---------------------------------------------------------------- find
def _unit(ws, start_ok=True, end_ok=True):
    return {'s': ws[0]['s'], 'e': ws[-1]['e'], 'text': ' '.join(x['w'] for x in ws), 'words': ws,
            'start_ok': start_ok, 'end_ok': end_ok}


def sentences(words, pause=0.6, max_len=12.0):
    """Sentence-like units. Unpunctuated run-ons (common in podcasts) are split at their longest pauses."""
    out, cur = [], []
    for i, w in enumerate(words):
        cur.append(w)
        nxt = words[i + 1] if i + 1 < len(words) else None
        if w['w'].endswith(('.', '?', '!')) or nxt is None or nxt['s'] - w['e'] > pause:
            out.append(cur); cur = []
    res = []
    def split(ws, so, eo):
        if ws[-1]['e'] - ws[0]['s'] <= max_len or len(ws) < 6:
            res.append(_unit(ws, so, eo)); return
        gaps = [(ws[k + 1]['s'] - ws[k]['e'] + (0.3 if ws[k]['w'].endswith(',') else 0), k) for k in range(2, len(ws) - 3)]
        g, k = max(gaps)
        clean = g >= 0.45  # a real breath: safe to start or end a clip here
        split(ws[:k + 1], so, clean); split(ws[k + 1:], clean, eo)
    for ws in out: split(ws, True, True)
    return res


def hook_score(t):
    tl = t.lower(); toks = re.findall(r"[a-z']+", tl)
    sc = 0.0
    if t.strip().endswith('?'): sc += 1.0
    if re.search(r'\d', t): sc += 0.6
    sc += 0.4 * min(3, sum(1 for x in toks if x in HOOK_WORDS))
    if 4 <= len(toks) <= 16: sc += 0.5
    if toks and toks[0] in ('and', 'but', 'so', 'because', 'which', 'that', 'it', 'he', 'she', 'they', 'this'):
        sc -= 1.0  # starts mid-thought, needs earlier context
    if t[:1].islower(): sc -= 0.8  # transcript did not see a sentence start here
    return sc


def score_window(sents, db):
    text = ' '.join(s['text'] for s in sents)
    s0, e1 = sents[0]['s'], sents[-1]['e']; dur = e1 - s0
    words = [w for s in sents for w in s['words']]
    wps = len(words) / max(dur, 1)
    gaps = [b['s'] - a['e'] for a, b in zip(words, words[1:])]
    dead = sum(g for g in gaps if g > 1.2)
    filler = sum(1 for w in words if w['w'].lower().strip('.,!?') in FILLER) / max(len(words), 1)
    seg = db[int(s0):int(e1) + 1] or [-60]
    energy = (sum(seg) / len(seg)); spread = (max(seg) - min(seg)) if len(seg) > 1 else 0
    sc = hook_score(sents[0]['text']) * 1.5
    sc += 1.0 - min(1.0, abs(wps - 2.7) / 1.5)           # lively speaking pace
    last = sents[-1]['text'].strip()
    sc += 0.8 if last.endswith(('.', '!')) else (-0.8 if last.endswith('?') else -0.5)  # a closing question is usually the next speaker
    sc -= dead / 4 + filler * 8
    sc += max(0, min(1.0, (energy + 35) / 15)) * 0.6 + min(spread, 20) / 40
    return round(sc, 3), {'wps': round(wps, 2), 'dead_s': round(dead, 1), 'filler': round(filler, 3)}


def jaccard(a, b):
    a, b = set(re.findall(r'[a-z]+', a.lower())), set(re.findall(r'[a-z]+', b.lower()))
    return len(a & b) / max(1, len(a | b))


def parse_brief(brief):
    """Pull lengths and topic words out of a plain-language brief, e.g.
    '10 clips of 30 to 45 seconds about pricing and AI agents'."""
    out = {}
    m = re.search(r'(\d+)\s*(?:-|to)\s*(\d+)\s*(?:s\b|sec|second)', brief, re.I)
    if m: out['min'], out['max'] = float(m.group(1)), float(m.group(2))
    else:
        m = re.search(r'(\d+)\s*(?:s\b|sec|second)', brief, re.I)
        if m: v = float(m.group(1)); out['min'], out['max'] = max(5, v - 5), v + 5
    m = re.search(r'(\d+)\s*(?:clips|shorts|reels|videos)', brief, re.I)
    if m: out['count'] = int(m.group(1))
    m = re.search(r'\babout\s+(.+)$', brief, re.I)
    if m: out['topics'] = [w for w in re.findall(r"[a-z0-9']+", m.group(1).lower()) if len(w) > 2 and w not in ('and', 'the', 'for', 'with')]
    return out


def find(a):
    work = Path(a.work); cands = []
    b = parse_brief(a.brief) if a.brief else {}
    a.min = b.get('min', a.min); a.max = b.get('max', a.max)
    topics = b.get('topics', [])
    want = b.get('count')
    if want: a.top = max(a.top, want * 3)  # longlist: three candidates per clip wanted
    (work / 'brief.json').write_text(json.dumps({'brief': a.brief, 'min': a.min, 'max': a.max, 'count': want, 'topics': topics}, indent=1))
    for tf in sorted((work / 'transcripts').glob('*.json')):
        t = json.load(open(tf)); S = sentences(t['words'])
        for i in range(len(S)):
            if not S[i]['start_ok']: continue
            for j in range(i, len(S)):
                dur = S[j]['e'] - S[i]['s']
                if dur > a.max: break
                if dur < a.min or not S[j]['end_ok']: continue
                sc, m = score_window(S[i:j + 1], t['db'])
                if topics:
                    tl = ' '.join(x['text'] for x in S[i:j + 1]).lower()
                    hits = sum(tl.count(w) for w in topics); m['topic_hits'] = hits
                    sc += min(hits, 4) * 0.8 - (1.5 if hits == 0 else 0)
                cands.append({'source': tf.stem, 'start': max(0, S[i]['s'] - 0.25), 'end': S[j]['e'] + 0.35,
                              'score': sc, 'hook': S[i]['text'], 'text': ' '.join(s['text'] for s in S[i:j + 1]), **m})
    cands.sort(key=lambda c: -c['score'])
    picked = []
    for c in cands:  # no overlaps, no near-duplicate stories across files
        if any(p['source'] == c['source'] and c['start'] < p['end'] and p['start'] < c['end'] for p in picked): continue
        if any(jaccard(p['text'], c['text']) > 0.55 for p in picked): continue
        picked.append(c)
        if len(picked) >= a.top: break
    for i, c in enumerate(picked, 1): c['id'] = i
    (work / 'candidates.json').write_text(json.dumps(picked, indent=1))
    md = ['# Clip candidates (longlist)', '',
          f"Brief: {a.brief or '(none)'} | length {a.min:.0f} to {a.max:.0f} s" + (f" | {want} clips wanted" if want else ''), '',
          'Machine ranking only. Claude picks the final clips with `longclips.py pick` (see docs/LONG_FOOTAGE.md).',
          'Times in [brackets] are seconds in the source file; use them for in and out points.', '']
    for c in picked:
        t = json.load(open(work / 'transcripts' / f"{c['source']}.json"))
        ws = [w for w in t['words'] if w['s'] >= c['start'] - 0.01 and w['e'] <= c['end'] + 0.01]
        timed = ' '.join((f"[{w['s']:.1f}]" if k % 8 == 0 else '') + w['w'] for k, w in enumerate(ws))
        md += [f"## {c['id']}. {c['source']} {fmt(c['start'])}-{fmt(c['end'])} ({c['end']-c['start']:.0f} s, score {c['score']})",
               f"Voice: {c['wps']} words/s, {c['dead_s']} s dead air, filler {c['filler']*100:.0f}%"
               + (f", topic hits {c.get('topic_hits', 0)}" if topics else ''),
               f"**Hook:** {c['hook']}", '', timed, '']
    (work / 'candidates.md').write_text('\n'.join(md))
    print(f'{len(picked)} candidates from {len(cands)} windows -> {work/"candidates.md"}')


def fmt(t):
    t = int(t); return f'{t//3600}:{t%3600//60:02d}:{t%60:02d}'


# ---------------------------------------------------------------- pick
def snap(words, t, side):
    """Move a cut point to a word boundary so no word is cut in half. An out point never lands before the time asked
    for, and runs on to the end of the sentence when that ends within 1.5 s."""
    if side == 'in':
        w = min(words, key=lambda w: abs(w['s'] - t)); return max(0, w['s'] - 0.2), w
    after = [w for w in words if w['e'] >= t - 0.15]
    if not after: w = words[-1]; return w['e'] + 0.3, w
    w = after[0]
    for k, x in enumerate(after[:12]):
        if x['e'] - w['e'] > 1.5: break
        nxt = after[k + 1] if k + 1 < len(after) else None
        # stop at a full stop, or at a real pause when the transcript has no punctuation
        if x['w'].endswith(('.', '?', '!')) or nxt is None or nxt['s'] - x['e'] > 0.45: w = x; break
    return w['e'] + 0.3, w


def pick(a):
    """Record a final clip: source, in and out (seconds), title. Snaps to words and shows exactly what will be said."""
    work = Path(a.work); f = work / 'picks.json'
    picks = json.loads(f.read_text()) if f.exists() else []
    if a.clear: picks = []
    if a.source:
        t = json.load(open(work / 'transcripts' / f'{a.source}.json'))
        s, w0 = snap(t['words'], a.start, 'in'); e, w1 = snap(t['words'], a.end, 'out')
        said = [w['w'] for w in t['words'] if w['s'] >= w0['s'] and w['e'] <= w1['e']]
        p = {'id': len(picks) + 1, 'source': a.source, 'start': round(s, 2), 'end': round(e, 2), 'title': a.title,
             'first_words': ' '.join(said[:4]), 'last_words': ' '.join(said[-4:]), 'text': ' '.join(said), 'hook': ' '.join(said[:12])}
        picks.append(p)
        print(f"pick {p['id']}: {e - s:.1f} s  \"{p['first_words']} ... {p['last_words']}\"")
    f.write_text(json.dumps(picks, indent=1))
    print(f'{len(picks)} picks in {f}')


# ---------------------------------------------------------------- burned-in text
def text_row(fr):
    import cv2
    """True when the frame has a line of overlaid text: several bright, thin, letter-sized marks on one baseline."""
    g = cv2.cvtColor(fr, cv2.COLOR_BGR2GRAY); H, W = g.shape
    k = max(3, H // 90)
    th = cv2.morphologyEx(g, cv2.MORPH_TOPHAT, cv2.getStructuringElement(cv2.MORPH_RECT, (k * 3, k * 3)))
    _, m = cv2.threshold(th, 60, 255, cv2.THRESH_BINARY)
    n, lab, st, cen = cv2.connectedComponentsWithStats(m, 8)
    hmin, hmax = H * 0.012, H * 0.06
    boxes = [(st[i, 1], st[i, 3], st[i, 0]) for i in range(1, n) if hmin <= st[i, 3] <= hmax and st[i, 2] <= st[i, 3] * 2.5 and st[i, 4] > 6]
    rows = {}
    for y, h, x in boxes:
        if y + h < H * 0.62: continue  # subtitles and captions sit in the lower third
        rows.setdefault((y + h) // max(4, H // 120), []).append(x)
    for xs in rows.values():
        xs = sorted(set(xs))
        if len(xs) < 8: continue
        mid = (xs[0] + xs[-1]) / 2
        gaps = np.diff(xs)
        if abs(mid - W / 2) < W * 0.18 and np.median(gaps) < W * 0.04: return True  # one centred line of letters
    return False
def burned_in_text(src, s, e, step=1.0):
    """Share of sampled frames (one per second) that carry a line of subtitles or other overlaid text."""
    import cv2
    cap = cv2.VideoCapture(src); hits = tot = 0; t = s
    while t < e:
        cap.set(cv2.CAP_PROP_POS_MSEC, t * 1000); ok, fr = cap.read()
        if ok: tot += 1; hits += text_row(fr)
        t += step
    return hits / max(tot, 1)

# ---------------------------------------------------------------- render
def face_track(src, start, end, W, H, out_w):
    """Crop x per sample time, centred on the largest face, smoothed so the frame never jumps."""
    import cv2
    yunet = ROOT / 'models' / 'face_detection_yunet_2023mar.onnx'
    if not yunet.exists():
        print('    no face model (run ./get_models.sh): using a centre crop'); return None
    det = cv2.FaceDetectorYN.create(str(yunet), '', (320, 320), 0.6)
    cap = cv2.VideoCapture(str(src)); xs = []
    t = start
    while t < end:
        cap.set(cv2.CAP_PROP_POS_MSEC, t * 1000); ok, fr = cap.read()
        cx = None
        if ok:
            det.setInputSize((fr.shape[1], fr.shape[0])); _, f = det.detect(fr)
            if f is not None: f = max(f, key=lambda r: r[2] * r[3]); cx = f[0] + f[2] / 2
        xs.append((t - start, cx)); t += 0.5
    known = [c for _, c in xs if c is not None]
    if not known: return None
    fill = known[0]; sm = []; ema = None
    for tt, c in xs:
        c = c if c is not None else (ema if ema is not None else fill)
        ema = c if ema is None else (0.85 * ema + 0.15 * c if abs(c - ema) < W * 0.25 else c)  # hard cut = new speaker
        sm.append((tt, min(max(ema - out_w / 2, 0), W - out_w)))
    return sm


def ass_captions(words, start, path, max_words=3):
    """Big, bold captions, 1 to 3 words at a time, lower middle of a 1080x1920 frame."""
    def ts(t): t = max(0, t); return f'{int(t//3600)}:{int(t%3600//60):02d}:{t%60:05.2f}'
    head = ('[Script Info]\nPlayResX: 1080\nPlayResY: 1920\nScaledBorderAndShadow: yes\n\n[V4+ Styles]\n'
            'Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, '
            'Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding\n'
            'Style: Cap,DejaVu Sans,82,&H00FFFFFF,&H00FFFFFF,&H00000000,&H64000000,-1,0,0,0,100,100,0,0,1,6,2,2,80,80,520,1\n\n'
            '[Events]\nFormat: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text\n')
    words = [w for w in words if w['w'].lower().strip('.,!?') not in ('um', 'uh', 'erm')]
    lines, chunk = [], []
    for w in words:
        chunk.append(w)
        if len(chunk) >= max_words or w['w'].endswith(('.', '?', '!', ',')):
            lines.append(chunk); chunk = []
    if chunk: lines.append(chunk)
    ev = []
    for i, c in enumerate(lines):
        s = c[0]['s'] - start; e = (lines[i + 1][0]['s'] - start) if i + 1 < len(lines) else c[-1]['e'] - start + 0.3
        txt = ' '.join(x['w'] for x in c).upper().replace('{', '').replace('}', '')
        txt = re.sub(r'\s+([-,.!?%])', r'\1', txt)  # transcript spacing: "DAY -TO -DAY", "4 ,500
        ev.append(f'Dialogue: 0,{ts(s)},{ts(min(e, c[-1]["e"] - start + 0.6))},Cap,,0,0,0,,{txt}')
    Path(path).write_text(head + '\n'.join(ev) + '\n')


def render(a):
    work = Path(a.work); index = json.loads((work / 'index.json').read_text())
    use_picks = (work / 'picks.json').exists() and not a.candidates
    cands = json.loads((work / ('picks.json' if use_picks else 'candidates.json')).read_text())
    if a.ids: cands = [c for c in cands if c['id'] in {int(x) for x in a.ids.split(',')}]
    elif not use_picks: cands = cands[:a.top]
    print(f"rendering {len(cands)} {'picks' if use_picks else 'candidates'}")
    out = work / 'clips'; out.mkdir(exist_ok=True)
    for c in cands:
        src = index[c['source']]; t = json.load(open(work / 'transcripts' / f"{c['source']}.json"))
        s, e = c['start'], c['end']; d = e - s
        name = re.sub(r'[^A-Za-z0-9_-]+', '-', f"{c['id']:02d}_{c['source']}_{int(s)}")[:80]
        mp4 = out / f'{name}.mp4'; ass = out / f'{name}.ass'
        words = [w for w in t['words'] if w['s'] >= s and w['e'] <= e + 0.1]
        ass_captions(words, s, ass)
        W, H = map(int, subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_entries', 'stream=width,height',
                                        '-of', 'csv=p=0', src], capture_output=True, text=True).stdout.strip().split(',')[:2]) if t['has_video'] else (0, 0)
        layout, captions = a.layout, a.captions
        if a.no_captions: captions = 'off'
        if t['has_video'] and 'auto' in (layout, captions):
            share = burned_in_text(src, s, e)
            if share >= 0.2:  # the footage already shows text: never add a second layer, never cut it in half
                if captions == 'auto': captions = 'off'
                if layout == 'auto': layout = 'fit'
                print(f"    on-screen text in {share:.0%} of the clip: captions off, whole frame kept (fit)")
        layout = 'crop' if layout == 'auto' else layout
        if captions == 'on' and t['has_video'] and layout == 'fit':
            print('    WARNING: captions on top of footage that may already show text')
        cap = '' if captions == 'off' else f",ass='{ass}'"
        if t['has_video'] and layout == 'fit':
            # whole 16:9 frame, centred, on a blurred copy of itself: keeps burned-in subtitles and on-screen text whole
            vf = ('split[bg][fg];[bg]scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,boxblur=24:4,'
                  'eq=brightness=-0.10[b];[fg]scale=1080:-2[f];[b][f]overlay=(W-w)/2:(H-h)/2,setsar=1' + cap)
            inputs = ['-ss', f'{s:.2f}', '-t', f'{d:.2f}', '-i', src]
        elif t['has_video']:
            cw = int(H * 9 / 16) // 2 * 2
            if cw >= W:  # already vertical or narrow: scale and pad
                vf = 'scale=1080:1920:force_original_aspect_ratio=decrease,pad=1080:1920:(ow-iw)/2:(oh-ih)/2'
            else:
                track = face_track(src, s, e, W, H, cw) if not a.center else None
                if track:
                    # piecewise-linear x(t) from the 0.5 s samples
                    expr = str(int(track[-1][1]))
                    for (t0, x0), (t1, x1) in reversed(list(zip(track, track[1:]))):
                        expr = f"if(lt(t,{t1:.2f}),{x0:.1f}+({x1:.1f}-{x0:.1f})*(t-{t0:.2f})/{max(t1-t0,0.01):.2f},{expr})"
                    (out / f'{name}.cropx').write_text(expr)
                    vf = f"crop={cw}:{H}:'{expr}':0,scale=1080:1920"
                else:
                    vf = f'crop={cw}:{H}:(iw-{cw})/2:0,scale=1080:1920'
            vf += ',setsar=1' + cap
            inputs = ['-ss', f'{s:.2f}', '-t', f'{d:.2f}', '-i', src]
        else:  # audio-only source: captions on a dark card
            vf = f"ass='{ass}'"  # audio only: the captions are the picture
            inputs = ['-f', 'lavfi', '-t', f'{d:.2f}', '-i', 'color=c=0x111111:s=1080x1920:r=30',
                      '-ss', f'{s:.2f}', '-t', f'{d:.2f}', '-i', src]
        amap = ['-map', '0:v', '-map', '1:a'] if not t['has_video'] else []
        if len(vf) > 60000:  # very long tracks: fall back to centre crop rather than a huge filter
            vf = re.sub(r"crop=[^,]+", f'crop={cw}:{H}:(iw-{cw})/2:0', vf, count=1)
        run(['ffmpeg', '-nostdin', '-y', '-loglevel', 'error', *inputs, *amap, '-vf', vf,
             '-af', 'loudnorm=I=-14:TP=-1.5:LRA=11', '-c:v', 'libx264', '-preset', a.preset, '-crf', '19',
             '-pix_fmt', 'yuv420p', '-r', '30', '-c:a', 'aac', '-b:a', '192k', '-ar', '48000', '-shortest', str(mp4)])
        (out / f'{name}.txt').write_text(f"{c.get('title') or c['hook']}\n\n{c['text']}\n\nSource: {Path(src).name} {fmt(s)}-{fmt(e)}\n")
        chk = 'skipped'
        if (FFSKILL / 'check.py').exists():
            r = subprocess.run([sys.executable, str(FFSKILL / 'check.py'), str(mp4), '--platform', 'reels', '--json-brief'],
                               capture_output=True, text=True)
            chk = 'PASS' if r.returncode == 0 else 'CHECK: ' + (r.stdout.strip().splitlines() or ['failed'])[0][:120]
        cut = verify_cut(mp4, c) if c.get('first_words') else ''
        if cut: chk = f'{chk}; {cut}'
        c['clip'] = str(mp4); c['check'] = chk
        print(f"  {mp4.name}  {d:.0f} s  {chk}")
    fn = work / ('picks.json' if use_picks else 'candidates.json')
    allc = json.loads(fn.read_text())
    for c in allc:
        for r in cands:
            if r['id'] == c['id']: c.update(clip=r['clip'], check=r['check'])
    fn.write_text(json.dumps(allc, indent=1))


_wm = None
def verify_cut(mp4, c):
    """Transcribe the finished clip and confirm it opens and closes on the planned words."""
    global _wm
    import numpy as np
    from faster_whisper import WhisperModel
    if _wm is None: _wm = WhisperModel('small', device='auto', compute_type='auto')
    pcm = subprocess.run(['ffmpeg', '-nostdin', '-loglevel', 'error', '-i', str(mp4), '-vn', '-ac', '1', '-ar', '16000',
                          '-f', 'f32le', '-'], capture_output=True, check=True).stdout
    segs, _ = _wm.transcribe(np.frombuffer(pcm, np.float32), language='en' if c.get('lang') is None else c['lang'])
    got = re.findall(r"[a-z0-9']+", ' '.join(x.text for x in segs).lower())
    want0 = re.findall(r"[a-z0-9']+", c['first_words'].lower())[:3]; want1 = re.findall(r"[a-z0-9']+", c['last_words'].lower())[-3:]
    def near(w, pool):  # tolerate small mishearings: plurals, endings, "AI" heard as "a"
        return any(w == g or (len(w) > 3 and len(g) > 3 and (w[:4] == g[:4])) for g in pool)
    ok0 = sum(near(w, got[:8]) for w in want0) >= max(1, len(want0) - 1)
    ok1 = sum(near(w, got[-8:]) for w in want1) >= max(1, len(want1) - 1)
    return 'cut OK' if ok0 and ok1 else f"CUT CHECK FAILED (heard: {' '.join(got[:5])} ... {' '.join(got[-5:])})"


# ---------------------------------------------------------------- review
def review(a):
    work = Path(a.work); cands = [c for c in json.loads((work / 'candidates.json').read_text()) if c.get('clip')]
    cards = ''.join(f'''<article><video src="{html.escape(os.path.relpath(c['clip'], work))}" controls preload="metadata"></video>
<h2>{c['id']}. {html.escape(c.get('title') or c['hook'])}</h2><p class=m>{html.escape(c['source'])} {fmt(c['start'])} to {fmt(c['end'])},
{c['end']-c['start']:.0f} s, score {c['score']}, {html.escape(c.get('check',''))}</p><p>{html.escape(c['text'])}</p></article>''' for c in cands)
    page = f'''<!doctype html><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1"><title>Clip review</title>
<style>body{{font:15px system-ui;margin:16px;background:#f6f6f4;color:#222}}main{{display:grid;grid-template-columns:repeat(auto-fill,minmax(260px,1fr));gap:16px}}
article{{background:#fff;border-radius:10px;padding:10px}}video{{width:100%;aspect-ratio:9/16;background:#000;border-radius:6px}}h2{{font-size:15px;margin:8px 0 4px}}
.m{{color:#666;font-size:12px}}@media(prefers-color-scheme:dark){{body{{background:#161616;color:#ddd}}article{{background:#222}}}}</style>
<h1>Clip review ({len(cands)} clips)</h1><main>{cards}</main>'''
    (work / 'review.html').write_text(page); print(work / 'review.html')


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = p.add_subparsers(dest='cmd', required=True)
    s = sp.add_parser('scan'); s.add_argument('inputs', nargs='+'); s.add_argument('--work', default='work')
    s.add_argument('--model', default=os.environ.get('LONGCLIPS_MODEL', 'small'), help='faster-whisper model (small, medium, large-v3)')
    s.add_argument('--language', default='', help='spoken language code, e.g. en; empty = detect')
    f = sp.add_parser('find'); f.add_argument('--work', default='work'); f.add_argument('--min', type=float, default=20)
    f.add_argument('--brief', default='', help='plain-language brief, e.g. "10 clips of 30 to 45 seconds about pricing"')
    f.add_argument('--max', type=float, default=60); f.add_argument('--top', type=int, default=40)
    r = sp.add_parser('render'); r.add_argument('--work', default='work'); r.add_argument('--top', type=int, default=10)
    r.add_argument('--ids', default=''); r.add_argument('--center', action='store_true', help='centre crop, no face tracking')
    r.add_argument('--candidates', action='store_true', help='render raw candidates instead of picks.json')
    k = sp.add_parser('pick'); k.add_argument('--work', default='work'); k.add_argument('--source', default='')
    k.add_argument('--start', type=float, default=0); k.add_argument('--end', type=float, default=0)
    k.add_argument('--title', default=''); k.add_argument('--clear', action='store_true')
    r.add_argument('--preset', default='veryfast')
    r.add_argument('--layout', choices=['auto', 'crop', 'fit'], default='auto',
                   help='auto (default): fit when the footage already shows text, else crop. crop: fill 9:16 following the '
                        'face. fit: whole frame on a blurred background')
    r.add_argument('--captions', choices=['auto', 'on', 'off'], default='auto',
                   help='auto (default): add captions only when the footage has no subtitles or on-screen text of its own')
    r.add_argument('--no-captions', action='store_true', help='same as --captions off')
    v = sp.add_parser('review'); v.add_argument('--work', default='work')
    a = p.parse_args()
    if not shutil.which('ffmpeg'): sys.exit('ffmpeg is not installed')
    {'scan': scan, 'find': find, 'pick': pick, 'render': render, 'review': review}[a.cmd](a)


if __name__ == '__main__':
    main()
