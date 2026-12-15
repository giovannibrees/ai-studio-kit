#!/usr/bin/env python3
# Copyright (c) 2026 Giovanni Brees. Free to use, not for resale: see LICENSE.
# Uses the vendored ffmpeg-skill (MIT, kajisho5/ffmpeg-skill) for delivery checks: see THIRD_PARTY_NOTICES.md.
"""Long footage to short vertical clips (podcasts, interviews, talks, streams, 1 to 20+ hours).

Runs on your own machine. No cloud, no API keys, no credits. Needs ffmpeg, Python 3.10+, faster-whisper, opencv,
librosa and scikit-learn (requirements-checks.txt); resemblyzer is optional for better speaker detection.

    python3 longclips.py scan   <footage or folder...> --work work/    # transcribe once (cached), tell speakers apart
    python3 longclips.py find   --work work/ --brief "10 clips of 30 to 45 seconds about pricing, only the guest, tight"
    python3 longclips.py pick   --work work/ --source <file> --start <s> --end <s> --title "..."   # Claude or you
    python3 longclips.py render --work work/ [--formats 9x16,1x1,4x5] [--pace tight] [--platform shorts]
    python3 longclips.py review --work work/ --serve                   # keep, drop, trim, retitle; only changes re-render

Manual: docs/LONG_FOOTAGE.md. Delivery checks use the vendored ffmpeg-skill (MIT).
"""
import argparse, json, os, re, subprocess, sys, math, html, shutil
from pathlib import Path
import numpy as np

VIDEO_EXT = {'.mp4', '.mov', '.mkv', '.m4v', '.webm', '.avi', '.mts', '.mxf',
             '.m4a', '.mp3', '.wav', '.aac', '.flac', '.ogg', '.opus'}  # audio-only podcasts work too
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


# ---------------------------------------------------------------- speakers (item 2)
def _voice_prints(audio, units, idx):
    """A voice print per sentence. Uses the resemblyzer speaker model (Apache 2.0) when installed: it tells similar
    voices apart. Falls back to MFCC statistics, which separate clearly different voices only."""
    try:
        from resemblyzer import VoiceEncoder
        enc = VoiceEncoder('cpu', verbose=False)
        X = np.array([enc.embed_utterance(audio[int(units[k]['s'] * 16000):int(units[k]['e'] * 16000)]) for k in idx])
        return X, 'cosine'
    except ImportError:
        import librosa
        print('    (pip install resemblyzer for better speaker detection; using a simple voice print)')
        F = []
        for k in idx:
            m = librosa.feature.mfcc(y=audio[int(units[k]['s'] * 16000):int(units[k]['e'] * 16000)], sr=16000, n_mfcc=24)[1:]
            F.append(np.concatenate([m.mean(1), m.std(1)]))
        X = np.array(F); return (X - X.mean(0)) / (X.std(0) + 1e-6), 'euclidean'


def diarize(audio, words, max_speakers=4):
    """Tell voices apart without a cloud service: a voice print per sentence, clustered. Labels S1, S2, ... in order of
    talking time, so S1 is the person who talks most. Writes w['spk'] on every word; returns the number of speakers."""
    from sklearn.cluster import AgglomerativeClustering
    from sklearn.metrics import silhouette_score
    units = sentences(words, max_len=6.0)
    idx = [k for k, u in enumerate(units) if u['e'] - u['s'] >= 1.0]
    if len(idx) < 6:
        for w in words: w['spk'] = 'S1'
        return 1
    X, metric = _voice_prints(audio, units, idx)
    link = 'average' if metric == 'cosine' else 'ward'
    best_k, best_lab, best_sil = 1, np.zeros(len(X), int), 0.10  # one speaker unless two groups are clearly apart
    for k in range(2, min(max_speakers, len(X) - 1) + 1):
        lab = AgglomerativeClustering(n_clusters=k, linkage=link, metric=metric).fit_predict(X)
        if min(np.bincount(lab)) < max(3, len(X) * 0.03): continue  # ignore tiny groups (laughs, noise)
        sil = silhouette_score(X, lab, metric=metric)
        if sil > best_sil + 0.01: best_k, best_lab, best_sil = k, lab, sil
    talk = [sum(units[idx[i]]['e'] - units[idx[i]]['s'] for i in range(len(idx)) if best_lab[i] == c) for c in range(best_k)]
    order = {c: f'S{r + 1}' for r, c in enumerate(np.argsort(talk)[::-1])}
    lab_of = {idx[i]: order[best_lab[i]] for i in range(len(idx))}
    if best_k > 1:  # short sentences: nearest voice print if we can make one, else the speaker before them
        cent = {order[c]: X[best_lab == c].mean(0) for c in range(best_k)}
        rest = [k for k, u in enumerate(units) if k not in lab_of and u['e'] - u['s'] >= 0.5]
        if rest and metric == 'cosine':
            Y, _ = _voice_prints(audio, units, rest)
            for k, y in zip(rest, Y): lab_of[k] = max(cent, key=lambda sp: float(y @ cent[sp]) / (np.linalg.norm(cent[sp]) + 1e-9))
    prev = 'S1'
    for k, u in enumerate(units):
        sp = lab_of.get(k, prev)
        for w in u['words']: w['spk'] = sp
        prev = sp
    return best_k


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
            t = json.load(open(out))
            if not a.no_speakers and 'speakers' not in t:  # older cache: add speakers without transcribing again
                au = decode_audio(f, 0, t['duration'] + 1)
                t['speakers'] = diarize(au, t['words']); json.dump(t, open(out, 'w'))
                print(f"  cached   {f.name} (speakers added: {t['speakers']})")
            else: print(f'  cached   {f.name}')
            index[key] = str(f.resolve()); continue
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
        nspk = None if a.no_speakers else diarize(audio, words)
        json.dump({'file': str(f.resolve()), 'language': info.language, 'duration': len(audio) / sec,
                   'has_video': has_video(f), 'words': words, 'db': db, 'speakers': nspk}, open(out, 'w'))
        index[key] = str(f.resolve())
        (work / 'index.json').write_text(json.dumps(index, indent=1))
        print(f'    {len(words)} words, language {info.language}' + (f', {nspk} speaker(s)' if nspk else ''))
    (work / 'index.json').write_text(json.dumps(index, indent=1))
    print('done. next: longclips.py find --work', a.work)


# ---------------------------------------------------------------- find
def _unit(ws, start_ok=True, end_ok=True):
    spk = [x.get('spk') for x in ws if x.get('spk')]
    return {'s': ws[0]['s'], 'e': ws[-1]['e'], 'text': ' '.join(x['w'] for x in ws), 'words': ws,
            'start_ok': start_ok, 'end_ok': end_ok, 'spk': max(set(spk), key=spk.count) if spk else None}


def sentences(words, pause=0.6, max_len=12.0):
    """Sentence-like units. Unpunctuated run-ons (common in podcasts) are split at their longest pauses."""
    out, cur = [], []
    for i, w in enumerate(words):
        cur.append(w)
        nxt = words[i + 1] if i + 1 < len(words) else None
        if w['w'].endswith(('.', '?', '!')) or nxt is None or nxt['s'] - w['e'] > pause or \
                (w.get('spk') and nxt.get('spk') and nxt['spk'] != w['spk']):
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
    if re.search(r'only (the )?(guest|main speaker|expert|interviewee)|guest only|main speaker only', brief, re.I): out['speaker'] = 'main'
    m = re.search(r'only (?:speaker )?(S\d)\b', brief, re.I)
    if m: out['speaker'] = m.group(1).upper()
    if re.search(r'\btight\b|jump ?cuts?|no pauses', brief, re.I): out['pace'] = 'tight'
    brief = re.split(r'[,;]\s*only |, ?tight|, ?no pauses', brief, flags=re.I)[0]
    m = re.search(r'\babout\s+(.+)$', brief, re.I)
    if m: out['topics'] = [w for w in re.findall(r"[a-z0-9']+", m.group(1).lower()) if len(w) > 2 and w not in ('and', 'the', 'for', 'with')]
    return out


def find(a):
    work = Path(a.work); cands = []
    b = parse_brief(a.brief) if a.brief else {}
    a.min = b.get('min', a.min); a.max = b.get('max', a.max)
    topics = b.get('topics', [])
    want = b.get('count')
    speaker = (a.speaker or b.get('speaker') or 'any')
    speaker = 'S1' if speaker.lower() == 'main' else speaker.upper() if speaker.lower() != 'any' else 'any'
    if want: a.top = max(a.top, want * 3)  # longlist: three candidates per clip wanted
    (work / 'brief.json').write_text(json.dumps({'brief': a.brief, 'min': a.min, 'max': a.max, 'count': want, 'topics': topics,
                                                 'speaker': speaker, 'pace': b.get('pace', 'natural')}, indent=1))
    for tf in sorted((work / 'transcripts').glob('*.json')):
        t = json.load(open(tf)); S = sentences(t['words'])
        for i in range(len(S)):
            if not S[i]['start_ok']: continue
            for j in range(i, len(S)):
                dur = S[j]['e'] - S[i]['s']
                if dur > a.max: break
                if dur < a.min or not S[j]['end_ok']: continue
                spks = [x['spk'] for x in S[i:j + 1] if x.get('spk')]
                if speaker != 'any' and any(x != speaker for x in spks): continue
                if spks and spks[-1] != spks[0]: continue  # never end on someone else (the host's next question)
                changes = sum(1 for x, y in zip(spks, spks[1:]) if x != y)
                sc, m = score_window(S[i:j + 1], t['db'])
                sc -= 0.8 * changes; m['speakers'] = sorted(set(spks)) or None
                if topics:
                    tl = ' '.join(x['text'] for x in S[i:j + 1]).lower()
                    hits = sum(tl.count(w) for w in topics); m['topic_hits'] = hits
                    sc += min(hits, 4) * 0.8 - (1.5 if hits == 0 else 0)
                cands.append({'source': tf.stem, 'start': max(0, S[i]['s'] - 0.25), 'end': S[j]['e'] + 0.35,
                              'score': sc, 'hook': S[i]['text'], 'text': ' '.join(s['text'] for s in S[i:j + 1]), **m})
    picked = spread_pick(cands, a.top)
    for i, c in enumerate(picked, 1): c['id'] = i
    (work / 'candidates.json').write_text(json.dumps(picked, indent=1))
    md = ['# Clip candidates (longlist)', '',
          f"Brief: {a.brief or '(none)'} | length {a.min:.0f} to {a.max:.0f} s" + (f" | {want} clips wanted" if want else ''), '',
          'Machine ranking only. Claude picks the final clips with `longclips.py pick` (see docs/LONG_FOOTAGE.md).',
          'Times in [brackets] are seconds in the source file; use them for in and out points.', '']
    for c in picked:
        t = json.load(open(work / 'transcripts' / f"{c['source']}.json"))
        ws = [w for w in t['words'] if w['s'] >= c['start'] - 0.01 and w['e'] <= c['end'] + 0.01]
        parts, last = [], None
        for k, w in enumerate(ws):
            tag = f"<{w['spk']}> " if w.get('spk') and w.get('spk') != last else ''
            parts.append(tag + (f"[{w['s']:.1f}]" if k % 8 == 0 or tag else '') + w['w']); last = w.get('spk') or last
        timed = ' '.join(parts)
        md += [f"## {c['id']}. {c['source']} {fmt(c['start'])}-{fmt(c['end'])} ({c['end']-c['start']:.0f} s, score {c['score']})",
               f"Voice: {c['wps']} words/s, {c['dead_s']} s dead air, filler {c['filler']*100:.0f}%"
               + (f", topic hits {c.get('topic_hits', 0)}" if topics else '')
               + (f", speakers {'+'.join(c['speakers'])}" if c.get('speakers') else '')
               + (f" | Topic: {', '.join(c['topic'])}" if c.get('topic') else ''),
               f"**Hook:** {c['hook']}", '', timed, '']
    (work / 'candidates.md').write_text('\n'.join(md))
    print(f'{len(picked)} candidates from {len(cands)} windows -> {work/"candidates.md"}')


STOP = set('''the a an and or but so to of in on at for with is are was were be been it its this that these those i you he she
we they me my your our their them his her as by from not no yes do does did have has had will would can could should just
really very like what which who when where how there here then than about into out up down over also all any some more most
one two get got go going know think yeah okay well right because if gonna want'''.split())


def spread_pick(cands, top):
    """Item 8: pick the longlist so it covers the footage: best score first, but a clip loses points for every clip
    already taken from the same file and for sharing its topic with one, and overlapping clips are never both taken."""
    if not cands: return []
    docs = [[w for w in re.findall(r"[a-z']+", c['text'].lower()) if w not in STOP and len(w) > 2] for c in cands]
    df = {}
    for d in docs:
        for w in set(d): df[w] = df.get(w, 0) + 1
    N = len(docs)
    def vec(d):
        v = {}
        for w in d: v[w] = v.get(w, 0) + 1
        v = {w: n * math.log(N / df[w]) for w, n in v.items()}
        z = math.sqrt(sum(x * x for x in v.values())) or 1
        return {w: x / z for w, x in v.items()}
    order = sorted(range(N), key=lambda i: -cands[i]['score'])[:max(400, top * 30)]
    vecs = {i: vec(docs[i]) for i in order}
    nsrc = len({c['source'] for c in cands})
    picked, per_src = [], {}
    while len(picked) < top:
        best, bi = None, None
        for i in order:
            c = cands[i]
            if any(p['source'] == c['source'] and c['start'] < p['end'] and p['start'] < c['end'] for p in picked): continue
            sim = max((sum(vecs[i].get(w, 0) * x for w, x in vecs[p['_i']].items()) for p in picked), default=0)
            if sim > 0.6: continue  # the same story told twice
            eff = c['score'] - 2.5 * max(0, sim - 0.2) - (0.6 * per_src.get(c['source'], 0) if nsrc > 1 else 0)
            if best is None or eff > best: best, bi = eff, i
        if bi is None: break
        c = dict(cands[bi]); c['_i'] = bi
        c['topic'] = [w for w, _ in sorted(vecs[bi].items(), key=lambda kv: -kv[1])[:3]]
        picked.append(c); per_src[c['source']] = per_src.get(c['source'], 0) + 1
    for c in picked: c.pop('_i', None)
    return picked


def fmt(t):
    t = int(t); return f'{t//3600}:{t%3600//60:02d}:{t%60:02d}'


# ---------------------------------------------------------------- pick
def snap(words, t, side):
    """Move a cut point to a word boundary so no word is cut in half. An out point never lands before the time asked
    for, and runs on to the end of the sentence when that ends within 1.5 s."""
    if side == 'in':
        # 1) a sentence start within 1 s (after a full stop or a real pause), 2) the word starting at t,
        # 3) the nearest word. Never open on a word that only closes the sentence before ("ad spend.").
        starts = [w for k, w in enumerate(words) if abs(w['s'] - t) <= 1.0 and
                  (k == 0 or words[k - 1]['w'].endswith(('.', '?', '!')) or w['s'] - words[k - 1]['e'] > 0.45)]
        exact = [w for w in words if abs(w['s'] - t) <= 0.25 and not w['w'].endswith(('.', '?', '!'))]
        w = min(starts or exact or words, key=lambda w: abs(w['s'] - t)); return max(0, w['s'] - 0.2), w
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

# ---------------------------------------------------------------- render: building blocks
FORMATS = {'9x16': (1080, 1920), '1x1': (1080, 1080), '4x5': (1080, 1350)}
FILLER_SOUNDS = {'um', 'uh', 'erm', 'uhm', 'hmm', 'mm'}


def decode_audio(src, s, e, sr=16000):
    pcm = subprocess.run(['ffmpeg', '-nostdin', '-loglevel', 'error', '-ss', f'{max(0, s):.3f}', '-t', f'{e - max(0, s):.3f}',
                          '-i', str(src), '-vn', '-ac', '1', '-ar', str(sr), '-f', 'f32le', '-'],
                         capture_output=True, check=True).stdout
    return np.frombuffer(pcm, np.float32)


def refine_bounds(src, words, s, e):
    """Item 3: start on the breath before the first word and end once the last word has died away, using the audio
    itself (20 ms energy), instead of fixed padding around the transcript times."""
    inside = [w for w in words if w['s'] >= s - 0.05 and w['e'] <= e + 0.05]
    if not inside: return s, e
    w0, w1 = inside[0], inside[-1]
    a0 = max(0.0, w0['s'] - 0.8)
    au = decode_audio(src, a0, w1['e'] + 0.9)
    hop = 320; n = len(au) // hop
    if n < 5: return s, e
    db = 20 * np.log10(np.sqrt(np.mean(au[:n * hop].reshape(n, hop) ** 2, axis=1)) + 1e-6)
    floor = np.percentile(db, 10)
    quiet = floor + 6
    t_of = lambda k: a0 + k * hop / 16000
    k_first = int((w0['s'] - a0) * 50)
    # walk back from the first word to the last quiet frame (the breath is the soft sound just after it)
    k = k_first
    while k > 0 and (w0['s'] - t_of(k)) < 0.6 and db[k] > quiet: k -= 1
    new_s = max(t_of(k) - 0.04, w0['s'] - 0.6)
    k_last = min(n - 1, int((w1['e'] - a0) * 50))
    k = k_last
    while k < n - 1 and (t_of(k) - w1['e']) < 0.6 and db[k] > quiet: k += 1
    new_e = min(t_of(k) + 0.12, w1['e'] + 0.7)
    # never run into the next spoken word
    nxt = [w for w in words if w['s'] > w1['e'] + 0.01]
    if nxt: new_e = min(new_e, nxt[0]['s'] - 0.05)
    prv = [w for w in words if w['e'] < w0['s'] - 0.01]
    if prv: new_s = max(new_s, prv[-1]['e'] + 0.05)
    return round(new_s, 3), round(new_e, 3)


def scene_cuts(src, a, b):
    """Times of hard picture cuts between a and b (histogram change between consecutive frames)."""
    import cv2
    cap = cv2.VideoCapture(str(src)); cap.set(cv2.CAP_PROP_POS_MSEC, max(0, a) * 1000)
    fps = cap.get(cv2.CAP_PROP_FPS) or 30; prev = None; cuts = []; t = max(0, a)
    while t <= b:
        ok, fr = cap.read()
        if not ok: break
        sm = cv2.cvtColor(cv2.resize(fr, (96, 54)), cv2.COLOR_BGR2HSV)
        h = cv2.calcHist([sm], [0, 1], None, [16, 8], [0, 180, 0, 256]); cv2.normalize(h, h)
        if prev is not None and cv2.compareHist(prev, h, cv2.HISTCMP_CORREL) < 0.55: cuts.append(t)
        prev = h; t += 1 / fps
    return cuts


def snap_to_cuts(src, words, s, e):
    """Item 3: a few frames of the neighbouring shot at either end look like a glitch. If a picture cut falls between
    the in point and the first word, start on the cut; if one falls between the last word and the out point, end on it."""
    inside = [w for w in words if w['s'] >= s - 0.05 and w['e'] <= e + 0.05]
    if not inside: return s, e
    c_in = [c for c in scene_cuts(src, s, inside[0]['s']) if c <= inside[0]['s'] - 0.02]
    if c_in: s = c_in[-1]
    c_out = [c for c in scene_cuts(src, inside[-1]['e'], e) if c >= inside[-1]['e'] + 0.02]
    if c_out: e = c_out[0] - 0.01
    return s, e


def keep_segments(words, s, e, pace):
    """Item 4: 'natural' keeps the clip whole; 'tight' removes um/uh and pauses longer than 0.6 s inside the clip."""
    if pace != 'tight': return [(s, e)]
    ws = [w for w in words if w['s'] >= s - 0.05 and w['e'] <= e + 0.05]
    ws = [w for w in ws if w['w'].lower().strip('.,!?') not in FILLER_SOUNDS] or ws
    segs = []; a = s
    for w, nx in zip(ws, ws[1:]):
        gap = nx['s'] - w['e']
        filler_between = gap > 0.25 and any(f['s'] >= w['e'] and f['e'] <= nx['s'] for f in words
                                            if f['w'].lower().strip('.,!?') in FILLER_SOUNDS)
        if gap > 0.6 or filler_between:
            segs.append((a, w['e'] + 0.09)); a = nx['s'] - 0.08
    segs.append((a, e))
    out = []
    for x, y in segs:  # merge pieces shorter than 0.35 s into their neighbour
        if out and (y - x < 0.35 or x - out[-1][1] < 0.05): out[-1] = (out[-1][0], y)
        else: out.append((x, y))
    return out


def out_time(segs, t):
    """Map a source time to the time in the finished clip (None if it was cut out)."""
    acc = 0.0
    for a, b in segs:
        if a <= t <= b: return acc + t - a
        acc += b - a
    return None


# ---------------------------------------------------------------- render: who is speaking (item 1)
def speaker_track(src, s, e, W, H, step=0.2):
    """Faces every 0.2 s with YuNet, tracked by position. Mouth activity = change in the mouth patch between samples.
    Returns per-sample [(t, [(track_id, cx, cy, fw, fh, activity)])]."""
    import cv2
    yunet = ROOT / 'models' / 'face_detection_yunet_2023mar.onnx'
    if not yunet.exists():
        print('    no face model (run ./get_models.sh): centre crop'); return []
    det = cv2.FaceDetectorYN.create(str(yunet), '', (320, 320), 0.6)
    scale = 640 / W if W > 640 else 1.0
    det.setInputSize((int(W * scale), int(H * scale)))
    cap = cv2.VideoCapture(str(src)); cap.set(cv2.CAP_PROP_POS_MSEC, s * 1000)
    fps = cap.get(cv2.CAP_PROP_FPS) or 30
    tracks = {}; nid = 0; out = []; t = s; frame_t = s; last_patch = {}
    while t < e:
        while frame_t < t - 0.5 / fps:  # read forward (seeking every sample is slow)
            if not cap.grab(): break
            frame_t += 1 / fps
        ok, fr = cap.read(); frame_t += 1 / fps
        if not ok: break
        small = cv2.resize(fr, (int(W * scale), int(H * scale))) if scale != 1 else fr
        _, f = det.detect(small)
        faces = []
        if f is not None:
            f = [r / scale for r in f[:, :14]]
            hmax = max(r[3] for r in f)
            f = [r for r in f if r[3] >= 0.4 * hmax]  # ignore small picture-in-picture faces
            g = cv2.cvtColor(fr, cv2.COLOR_BGR2GRAY)
            for r in f:
                x, y, w, h = r[:4]; cx, cy = x + w / 2, y + h / 2
                best = min(tracks.items(), key=lambda kv: abs(kv[1][0] - cx) + abs(kv[1][1] - cy), default=None)
                if best and abs(best[1][0] - cx) < 0.15 * W and abs(best[1][1] - cy) < 0.2 * H: tid = best[0]
                else: tid = nid; nid += 1
                tracks[tid] = (cx, cy)
                # mouth box from the landmarks: mouth corners (10..13), nose (8,9)
                mx0, mx1 = min(r[10], r[12]) - 0.08 * w, max(r[10], r[12]) + 0.08 * w
                my0, my1 = r[9] + 0.02 * h, max(r[11], r[13]) + 0.16 * h
                patch = g[int(max(0, my0)):int(min(H, my1)), int(max(0, mx0)):int(min(W, mx1))]
                act = 0.0
                if patch.size > 20:
                    p = cv2.resize(patch, (32, 16)).astype(np.float32)
                    p = (p - p.mean()) / (p.std() + 1e-3)
                    if tid in last_patch: act = float(np.mean(np.abs(p - last_patch[tid])))
                    last_patch[tid] = p
                faces.append((tid, cx, cy, w, h, act))
        out.append((t - s, faces)); t += step
    return out


def crop_path(track, W, H, cw, dur, fps_out):
    """Per output frame: x of the crop window. Follows the active speaker (mouth moving), holds at least 1.5 s before
    switching, cuts hard to the new speaker (as editors do), and only drifts gently when the speaker moves."""
    if not track: return None
    ids = sorted({f[0] for _, fs in track for f in fs})
    if not ids: return None
    # drop picture-in-picture boxes and passing faces: a track must be at least 45% of the main face's size
    # and visible in at least 15% of the samples
    med = {i: np.median([f[4] for _, fs in track for f in fs if f[0] == i]) for i in ids}
    cnt = {i: sum(1 for _, fs in track for f in fs if f[0] == i) for i in ids}
    big = max(med.values())
    ids = [i for i in ids if med[i] >= 0.45 * big and cnt[i] >= 0.15 * len(track)] or [max(ids, key=lambda i: cnt[i])]
    track = [(t, [f for f in fs if f[0] in ids]) for t, fs in track]
    T = len(track)
    act = {i: np.zeros(T) for i in ids}; pos = {i: np.full(T, np.nan) for i in ids}; size = {i: np.zeros(T) for i in ids}
    for k, (_, fs) in enumerate(track):
        for tid, cx, cy, w, h, a in fs: act[tid][k] = a; pos[tid][k] = cx; size[tid][k] = w
    win = 5  # 1 s moving average
    sm = {i: np.convolve(act[i], np.ones(win) / win, mode='same') for i in ids}
    present = {i: ~np.isnan(pos[i]) for i in ids}
    cur = max(ids, key=lambda i: present[i].sum() + sm[i].sum()); held = 0
    target = []
    for k in range(T):
        here = [i for i in ids if present[i][k]]
        if here:
            best = max(here, key=lambda i: sm[i][k])
            if cur not in here: cur = best; held = 0
            elif best != cur and sm[best][k] > 1.25 * sm[cur][k] + 0.02 and held >= 7: cur = best; held = 0
        held += 1
        cx = pos[cur][k] if present[cur][k] else (target[-1] if target else W / 2)
        # a two-shot that fits in the window: frame both
        others = [i for i in here if i != cur]
        if others:
            o = min(others, key=lambda i: abs(pos[i][k] - cx))
            lo = min(cx - size[cur][k] / 2, pos[o][k] - size[o][k] / 2); hi = max(cx + size[cur][k] / 2, pos[o][k] + size[o][k] / 2)
            if hi - lo < cw * 0.85: cx = (lo + hi) / 2
        target.append(cx)
    xs = []; x = None; prev_tgt = None
    for k, tgt in enumerate(target):
        jump = prev_tgt is not None and abs(tgt - prev_tgt) > 0.25 * W
        if x is None or jump: x = tgt  # new speaker: hard cut
        elif abs(tgt - x) > 0.06 * cw: x += (tgt - x) * 0.25  # dead zone, then ease
        prev_tgt = tgt
        xs.append(min(max(x - cw / 2, 0), W - cw))
    ts = np.arange(T) * 0.2
    n = int(round(dur * fps_out)) + 2
    tt = np.arange(n) / fps_out
    xi = np.interp(tt, ts, xs)
    # keep hard cuts hard: no interpolation across a jump
    for k in range(1, T):
        if abs(xs[k] - xs[k - 1]) > 0.2 * W:
            m = (tt >= ts[k - 1]) & (tt < ts[k]); xi[m] = xs[k - 1]
    return xi


# ---------------------------------------------------------------- render: captions, title, cover (items 5, 6)
def ass_file(words, segs, path, OW, OH, title='', captions=True, style='word', title_secs=2.2):
    """Captions 1 to 3 words at a time; style 'word' highlights the word being spoken. Optional hook title on top for
    the first seconds. Positions sit inside the platforms' safe area."""
    def ts(t): t = max(0, t); return f'{int(t//3600)}:{int(t%3600//60):02d}:{t%60:05.2f}'
    fs = int(OH * 0.043); ts_title = int(OH * 0.034)
    cap_v = int(OH * 0.27); title_v = int(OH * 0.16)  # inside the apps' safe zones (top 15%, bottom 22%)
    head = ('[Script Info]\nPlayResX: %d\nPlayResY: %d\nScaledBorderAndShadow: yes\nWrapStyle: 0\n\n[V4+ Styles]\n'
            'Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, '
            'Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding\n'
            'Style: Cap,DejaVu Sans,%d,&H00FFFFFF,&H00FFFFFF,&H00000000,&H64000000,-1,0,0,0,100,100,0,0,1,%d,2,2,80,80,%d,1\n'
            'Style: Title,DejaVu Sans,%d,&H00FFFFFF,&H00FFFFFF,&H00000000,&HB4000000,-1,0,0,0,100,100,0,0,3,%d,0,8,90,90,%d,1\n\n'
            '[Events]\nFormat: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text\n'
            ) % (OW, OH, fs, max(4, fs // 13), cap_v, ts_title, max(10, ts_title // 3), title_v)
    clean = lambda x: re.sub(r'\s+([-,.!?%])', r'\1', x.replace('{', '').replace('}', ''))
    ev = []
    if title:
        ev.append(f"Dialogue: 1,{ts(0)},{ts(title_secs)},Title,,0,0,0,,{{\\fad(150,250)}}{clean(title)}")
    if captions:
        ws = []
        for w in words:
            if w['w'].lower().strip('.,!?') in FILLER_SOUNDS: continue
            a, b = out_time(segs, w['s']), out_time(segs, w['e'])
            if a is None or b is None: continue
            if ws and re.match(r'^[,.\-%]', w['w']) and a - ws[-1]['e'] < 0.3:  # "4" ",500" -> "4,500"
                ws[-1]['w'] += w['w']; ws[-1]['e'] = b; continue
            ws.append({'w': w['w'], 's': a, 'e': b})
        lines, chunk = [], []
        for w in ws:
            chunk.append(w)
            if len(chunk) >= 3 or w['w'].endswith(('.', '?', '!', ',')): lines.append(chunk); chunk = []
        if chunk: lines.append(chunk)
        for i, c in enumerate(lines):
            end = min((lines[i + 1][0]['s'] if i + 1 < len(lines) else c[-1]['e'] + 0.3), c[-1]['e'] + 0.6)
            if style == 'word':
                for j, w in enumerate(c):  # one event per word: that word in yellow, the rest white
                    a = w['s'] if j else c[0]['s']; b = c[j + 1]['s'] if j + 1 < len(c) else end
                    up = [clean(x['w']).upper() for x in c]  # clean the words first, then add the colour tags
                    txt = ' '.join(('{\\c&H00E5FF&}' + u + '{\\c&HFFFFFF&}') if k == j else u for k, u in enumerate(up))
                    ev.append(f'Dialogue: 0,{ts(a)},{ts(b)},Cap,,0,0,0,,{txt}')
            else:
                ev.append(f"Dialogue: 0,{ts(c[0]['s'])},{ts(end)},Cap,,0,0,0,,{clean(' '.join(x['w'] for x in c).upper())}")
    Path(path).write_text(head + '\n'.join(ev) + '\n')


def cover_score(fr, faces, cur_act):
    """Item 5: a cover frame wants a sharp face with eyes open and mouth at rest."""
    import cv2
    if not faces: return -1
    g = cv2.cvtColor(fr, cv2.COLOR_BGR2GRAY)
    tid, cx, cy, w, h, act = max(faces, key=lambda f: f[3])
    x0, y0 = int(max(0, cx - w / 2)), int(max(0, cy - h / 2))
    face = g[y0:int(y0 + h), x0:int(x0 + w)]
    if face.size < 100: return -1
    sharp = cv2.Laplacian(face, cv2.CV_64F).var()
    eyes = face[int(h * 0.25):int(h * 0.48)]  # open eyes: dark pupils on light whites = high contrast
    eye_c = float(eyes.std()) if eyes.size else 0
    mouth = face[int(h * 0.68):int(h * 0.88), int(w * 0.3):int(w * 0.7)]  # an open mouth shows a dark gap
    open_m = float((mouth < 0.45 * np.median(face)).mean()) if mouth.size else 0
    return np.log1p(sharp) + eye_c / 12 - act * 3 - open_m * 12


def compose(fr, layout, x, cw, OW, OH):
    import cv2
    H, W = fr.shape[:2]
    if layout == 'fit':
        sc = max(OW / W, OH / H); bw, bh = int(W * sc / 8), int(H * sc / 8)
        bg = cv2.GaussianBlur(cv2.resize(fr, (bw, bh), interpolation=cv2.INTER_AREA), (0, 0), 4)
        bg = cv2.resize(bg, (int(W * sc), int(H * sc)))
        oy, ox = (bg.shape[0] - OH) // 2, (bg.shape[1] - OW) // 2
        canvas = (bg[oy:oy + OH, ox:ox + OW] * 0.82).astype(np.uint8)
        fh = int(H * OW / W) // 2 * 2
        fg = cv2.resize(fr, (OW, fh), interpolation=cv2.INTER_AREA)
        y = (OH - fh) // 2; canvas[y:y + fh] = fg
        return canvas
    ch = H; cwf = int(round(ch * OW / OH))
    if cwf > W:  # source narrower than the target: scale and pad
        canvas = np.zeros((OH, OW, 3), np.uint8); sc = min(OW / W, OH / H)
        im = cv2.resize(fr, (int(W * sc), int(H * sc))); y, x0 = (OH - im.shape[0]) // 2, (OW - im.shape[1]) // 2
        canvas[y:y + im.shape[0], x0:x0 + im.shape[1]] = im; return canvas
    cx = (x + cw / 2) if x is not None else W / 2
    x0 = int(min(max(cx - cwf / 2, 0), W - cwf))
    return cv2.resize(fr[:, x0:x0 + cwf], (OW, OH), interpolation=cv2.INTER_LINEAR)


# ---------------------------------------------------------------- render (item 7: frames piped, one pass per clip)
def render_clip(c, t, src, out, name, a):
    import cv2
    words = t['words']
    s, e = c['start'], c['end']
    if not a.keep_bounds:
        s, e = refine_bounds(src, words, s, e)
        if t['has_video']: s, e = snap_to_cuts(src, words, s, e)
    segs = keep_segments(words, s, e, a.pace)
    d = sum(b - x for x, b in segs)
    formats = [f.strip() for f in a.formats.split(',') if f.strip()]
    for f in formats:
        if f not in FORMATS: sys.exit(f'unknown format {f}: use {", ".join(FORMATS)}')
    title = (c.get('title') or '') if a.title_card else ''
    info = {'start': s, 'end': e, 'segments': segs, 'duration': round(d, 2)}
    if not t['has_video']:  # audio only: captions are the picture
        outs = {}
        for f in formats:
            OW, OH = FORMATS[f]; ass = out / f'{name}_{f}.ass'
            ass_file(words, segs, ass, OW, OH, title, True, a.caption_style)
            mp4 = out / (f'{name}.mp4' if f == '9x16' else f'{name}_{f}.mp4')
            _encode(None, src, segs, ass, mp4, OW, OH, 30, a, color=True); outs[f] = str(mp4)
        info['files'] = outs; return info
    cap = cv2.VideoCapture(str(src))
    W, H = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)), int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    fps = cap.get(cv2.CAP_PROP_FPS) or 30
    layout, captions = a.layout, a.captions
    if a.no_captions: captions = 'off'
    if 'auto' in (layout, captions):
        share = burned_in_text(src, s, e)
        if share >= 0.2:
            if captions == 'auto': captions = 'off'
            if layout == 'auto': layout = 'fit'
            print(f"    on-screen text in {share:.0%} of the clip: captions off, whole frame kept (fit)")
    layout = 'crop' if layout == 'auto' else layout
    info.update(layout=layout, captions=captions)
    cw = int(H * 9 / 16)
    track = speaker_track(src, s, e, W, H) if (layout == 'crop' and not a.center) else []
    xs = crop_path(track, W, H, cw, e - s, fps) if track else None
    procs, asses, mp4s = {}, {}, {}
    for f in formats:
        OW, OH = FORMATS[f]; ass = out / f'{name}_{f}.ass'
        ass_file(words, segs, ass, OW, OH, title, captions != 'off', a.caption_style)
        mp4 = out / (f'{name}.mp4' if f == '9x16' else f'{name}_{f}.mp4')
        procs[f] = _encode('pipe', src, segs, ass, mp4, OW, OH, fps, a); mp4s[f] = mp4
    cap.set(cv2.CAP_PROP_POS_MSEC, s * 1000)
    k = 0; best = (-9, None); tk = 0
    while True:
        st = s + k / fps
        if st > e: break
        ok, fr = cap.read()
        if not ok: break
        if out_time(segs, st) is not None:
            x = float(xs[min(k, len(xs) - 1)]) if xs is not None else None
            frames = {f: compose(fr, layout, x, cw, *FORMATS[f]) for f in formats}
            for f in formats: procs[f].stdin.write(frames[f].tobytes())
            # cover candidate every 0.4 s, judged on the source face that the 9:16 frame shows
            if track and k % max(1, int(fps * 0.4)) == 0:
                while tk + 1 < len(track) and track[tk + 1][0] <= st - s: tk += 1
                faces = track[tk][1]
                sc = cover_score(fr, faces, 0)
                if sc > best[0]: best = (sc, frames.get('9x16', next(iter(frames.values()))).copy())
            elif best[1] is None and '9x16' in frames: best = (-8, frames['9x16'].copy())
        k += 1
    for f in formats:
        procs[f].stdin.close(); procs[f].wait()
        if procs[f].returncode: sys.exit(f'ffmpeg failed on {mp4s[f]}')
    if best[1] is not None: cv2.imwrite(str(out / f'{name}_cover.jpg'), best[1], [cv2.IMWRITE_JPEG_QUALITY, 92])
    info['files'] = {f: str(p) for f, p in mp4s.items()}
    if track: info['speakers_seen'] = len({f[0] for _, fs in track for f in fs})
    return info


def _encode(mode, src, segs, ass, mp4, OW, OH, fps, a, color=False):
    """Audio: the kept pieces of the source with 10 ms fades at every join, loudness to -14 LUFS.
    Video: frames from stdin (or a dark card for audio-only), captions burned in."""
    s0 = segs[0][0]; e1 = segs[-1][1]
    parts = []
    for i, (x, y) in enumerate(segs):
        parts.append(f"[1:a]atrim={x - s0:.3f}:{y - s0:.3f},asetpts=PTS-STARTPTS,afade=t=in:d=0.01,"
                     f"afade=t=out:st={max(0, y - x - 0.01):.3f}:d=0.01[a{i}]")
    fc = ';'.join(parts) + ';' + ''.join(f'[a{i}]' for i in range(len(segs))) + \
         f"concat=n={len(segs)}:v=0:a=1,loudnorm=I=-14:TP=-1.5:LRA=11[ao];[0:v]ass='{ass}',format=yuv420p[vo]"
    if mode == 'pipe':
        vin = ['-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', f'{OW}x{OH}', '-r', f'{fps:.5f}', '-i', '-']
    else:
        dur = sum(y - x for x, y in segs)
        vin = ['-f', 'lavfi', '-t', f'{dur:.3f}', '-i', f'color=c=0x111111:s={OW}x{OH}:r=30']
    cmd = ['ffmpeg', *([] if mode == 'pipe' else ['-nostdin']), '-hide_banner', '-y', '-loglevel', 'error', *vin,
           '-ss', f'{s0:.3f}', '-t', f'{e1 - s0:.3f}', '-i', str(src),
           '-filter_complex', fc, '-map', '[vo]', '-map', '[ao]', '-c:v', 'libx264', '-preset', a.preset, '-crf', '19',
           '-r', '30', '-c:a', 'aac', '-b:a', '192k', '-ar', '48000', '-shortest', '-movflags', '+faststart', str(mp4)]
    if mode == 'pipe':
        return subprocess.Popen(cmd, stdin=subprocess.PIPE)
    run(cmd)


def pick_sig(c, a):
    keys = ('source', 'start', 'end', 'title')
    opts = (a.pace, a.formats, a.layout, a.captions, a.no_captions, a.caption_style, a.title_card, a.center, a.keep_bounds)
    import hashlib
    return hashlib.sha1(json.dumps([c.get(k) for k in keys] + [str(o) for o in opts]).encode()).hexdigest()[:12]


def render(a):
    work = Path(a.work); index = json.loads((work / 'index.json').read_text())
    use_picks = (work / 'picks.json').exists() and not a.candidates
    fn = work / ('picks.json' if use_picks else 'candidates.json')
    allc = json.loads(fn.read_text())
    cands = [c for c in allc if not c.get('dropped')]
    if a.ids: cands = [c for c in cands if c['id'] in {int(x) for x in a.ids.split(',')}]
    elif not use_picks: cands = cands[:a.top]
    plat = platform_spec(a.platform)
    if a.pace is None:
        bj = work / 'brief.json'
        a.pace = (json.loads(bj.read_text()).get('pace') if bj.exists() else None) or 'natural'
    out = work / 'clips'; out.mkdir(exist_ok=True)
    todo = [c for c in cands if a.force or c.get('sig') != pick_sig(c, a) or not Path(c.get('clip', '')).exists()]
    print(f"rendering {len(todo)} of {len(cands)} {'picks' if use_picks else 'candidates'} "
          f"({len(cands) - len(todo)} unchanged, kept)")
    import time
    for c in todo:
        t0 = time.time()
        src = index[c['source']]; t = json.load(open(work / 'transcripts' / f"{c['source']}.json"))
        name = re.sub(r'[^A-Za-z0-9_-]+', '-', f"{c['id']:02d}_{c['source']}_{int(c['start'])}")[:80]
        info = render_clip(c, t, src, out, name, a)
        mp4 = Path(info['files'].get('9x16') or next(iter(info['files'].values())))
        (out / f'{name}.txt').write_text(f"{c.get('title') or c['hook']}\n\n{c['text']}\n\n"
                                         f"Source: {Path(src).name} {fmt(info['start'])}-{fmt(info['end'])}\n")
        chk = 'skipped'
        if (FFSKILL / 'check.py').exists() and '9x16' in info['files']:
            r = subprocess.run([sys.executable, str(FFSKILL / 'check.py'), str(mp4), '--platform', a.platform, '--json-brief'],
                               capture_output=True, text=True)
            chk = 'PASS' if r.returncode == 0 else 'CHECK: ' + (r.stdout.strip().splitlines() or ['failed'])[0][:120]
        if plat and info['duration'] > plat.get('max_duration', 1e9):
            chk += f"; TOO LONG for {a.platform} ({info['duration']:.0f} s > {plat['max_duration']} s)"
        cut = verify_cut(mp4, c) if c.get('first_words') else ''
        if cut: chk = f'{chk}; {cut}'
        c.update(clip=str(mp4), check=chk, files=info['files'], cover=str(out / f'{name}_cover.jpg'),
                 rendered=info, sig=pick_sig(c, a))
        trim = f", {len(info['segments']) - 1} gaps cut" if len(info['segments']) > 1 else ''
        print(f"  {mp4.name}  {info['duration']:.1f} s{trim}  {chk}  [{time.time() - t0:.0f} s]")
    for c in allc:
        for r in todo:
            if r['id'] == c['id']: c.update({k: r[k] for k in ('clip', 'check', 'files', 'cover', 'rendered', 'sig')})
    fn.write_text(json.dumps(allc, indent=1))


def platform_spec(name):
    """Length and format limits from the vendored ffmpeg-skill's platform table (guidance, dated in that table)."""
    try:
        sys.path.insert(0, str(FFSKILL)); import _platforms
        return _platforms.spec_of(_platforms.resolve(name) or name)
    except Exception:
        return None


_wm = None
def verify_cut(mp4, c):
    """Transcribe the finished clip and confirm it opens and closes on the planned words."""
    global _wm
    from faster_whisper import WhisperModel
    if _wm is None: _wm = WhisperModel('small', device='auto', compute_type='auto')
    pcm = subprocess.run(['ffmpeg', '-nostdin', '-loglevel', 'error', '-i', str(mp4), '-vn', '-ac', '1', '-ar', '16000',
                          '-f', 'f32le', '-'], capture_output=True, check=True).stdout
    segs, _ = _wm.transcribe(np.frombuffer(pcm, np.float32), language=c.get('lang') or 'en')
    got = re.findall(r"[a-z0-9']+", ' '.join(x.text for x in segs).lower())
    want0 = re.findall(r"[a-z0-9']+", c['first_words'].lower())[:3]; want1 = re.findall(r"[a-z0-9']+", c['last_words'].lower())[-3:]
    def near(w, pool):  # tolerate small mishearings: plurals, endings, "AI" heard as "a"
        return any(w == g or (len(w) > 3 and len(g) > 3 and (w[:4] == g[:4])) for g in pool)
    ok0 = sum(near(w, got[:8]) for w in want0) >= max(1, len(want0) - 1)
    ok1 = sum(near(w, got[-8:]) for w in want1) >= max(1, len(want1) - 1)
    return 'cut OK' if ok0 and ok1 else f"CUT CHECK FAILED (heard: {' '.join(got[:5])} ... {' '.join(got[-5:])})"


# ---------------------------------------------------------------- review (item 10)
def apply_decisions(work, dec):
    """Write review decisions into picks.json: drop, move the in or out point, new title. Changed picks re-render."""
    f = work / 'picks.json'; picks = json.loads(f.read_text())
    n = 0
    for p in picks:
        d = dec.get(str(p['id']))
        if not d: continue
        t = json.load(open(work / 'transcripts' / f"{p['source']}.json"))
        if d.get('drop') is not None: p['dropped'] = bool(d['drop'])
        if d.get('title') is not None: p['title'] = d['title']
        ds, de = float(d.get('start_shift') or 0), float(d.get('end_shift') or 0)
        if ds or de:
            s, w0 = snap(t['words'], p['start'] + 0.2 + ds, 'in'); e, w1 = snap(t['words'], p['end'] - 0.3 + de, 'out')
            said = [w['w'] for w in t['words'] if w['s'] >= w0['s'] and w['e'] <= w1['e']]
            p.update(start=round(s, 2), end=round(e, 2), first_words=' '.join(said[:4]), last_words=' '.join(said[-4:]),
                     text=' '.join(said), hook=' '.join(said[:12]))
        n += 1
    f.write_text(json.dumps(picks, indent=1))
    return n


def review(a):
    work = Path(a.work)
    fn = work / ('picks.json' if (work / 'picks.json').exists() else 'candidates.json')
    cands = [c for c in json.loads(fn.read_text()) if c.get('clip')]
    def rel(p): return html.escape(os.path.relpath(p, work)) if p and Path(p).exists() else ''
    cards = []
    for c in cands:
        r = c.get('rendered', {}); extra = ' '.join(f'<a href="{rel(p)}">{f}</a>' for f, p in (c.get('files') or {}).items())
        cards.append(f'''<article data-id="{c['id']}" class="{'dropped' if c.get('dropped') else ''}">
<video src="{rel(c['clip'])}" poster="{rel(c.get('cover'))}" controls preload="none"></video>
<input class=title value="{html.escape(c.get('title') or '')}" placeholder="Hook title">
<p class=m>{c['id']}. {html.escape(c['source'])} {fmt(r.get('start', c['start']))} to {fmt(r.get('end', c['end']))},
{r.get('duration', c['end'] - c['start']):.0f} s · {html.escape(c.get('check', ''))} · {extra}</p>
<p class=tx>{html.escape(c['text'])}</p>
<div class=row><button data-k=keep>Keep</button><button data-k=drop>Drop</button></div>
<div class=row><span>In</span><button data-s=-2>−2 s</button><button data-s=-1>−1 s</button><button data-s=1>+1 s</button><button data-s=2>+2 s</button></div>
<div class=row><span>Out</span><button data-e=-2>−2 s</button><button data-e=-1>−1 s</button><button data-e=1>+1 s</button><button data-e=2>+2 s</button></div>
<p class=st></p></article>''')
    page = f'''<!doctype html><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1"><title>Clip review</title>
<style>:root{{--bg:#f6f6f4;--card:#fff;--ink:#222;--mute:#666;--acc:#1f6feb}}
@media(prefers-color-scheme:dark){{:root{{--bg:#161616;--card:#222;--ink:#ddd;--mute:#999;--acc:#5b9dff}}}}
body{{font:15px system-ui;margin:16px;background:var(--bg);color:var(--ink)}}
main{{display:grid;grid-template-columns:repeat(auto-fill,minmax(270px,1fr));gap:16px}}
article{{background:var(--card);border-radius:10px;padding:10px}}article.dropped{{opacity:.4}}
video{{width:100%;aspect-ratio:9/16;background:#000;border-radius:6px}}
.title{{width:100%;box-sizing:border-box;font:600 15px system-ui;margin:8px 0 4px;padding:6px;border:1px solid #8884;border-radius:6px;background:transparent;color:inherit}}
.m,.st{{color:var(--mute);font-size:12px}}.tx{{font-size:13px}}.row{{display:flex;gap:6px;align-items:center;margin:6px 0;flex-wrap:wrap}}
.row span{{width:28px;font-size:12px;color:var(--mute)}}button{{padding:6px 9px;border-radius:6px;border:1px solid #8886;background:transparent;color:inherit;cursor:pointer}}
button.on{{background:var(--acc);color:#fff;border-color:var(--acc)}}
header{{display:flex;gap:12px;align-items:center;flex-wrap:wrap;margin-bottom:12px}}#save{{background:var(--acc);color:#fff;border:0;padding:9px 14px}}</style>
<header><h1 style="margin:0">Clip review ({len(cands)})</h1><button id=save>Save decisions</button><span id=msg class=m></span></header>
<main>{''.join(cards)}</main>
<script>
const dec={{}};const D=id=>dec[id]||(dec[id]={{start_shift:0,end_shift:0}});
document.querySelectorAll('article').forEach(el=>{{const id=el.dataset.id,st=el.querySelector('.st');
 const show=()=>{{const d=dec[id]||{{}};st.textContent=[d.drop===true?'DROP':d.drop===false?'keep':'',d.start_shift?'in '+(d.start_shift>0?'+':'')+d.start_shift+' s':'',d.end_shift?'out '+(d.end_shift>0?'+':'')+d.end_shift+' s':'',d.title!=null?'new title':''].filter(Boolean).join(' · ');
  el.classList.toggle('dropped',d.drop===true)}};
 el.querySelectorAll('button').forEach(b=>b.onclick=()=>{{const d=D(id);if(b.dataset.k)d.drop=b.dataset.k==='drop';
  if(b.dataset.s)d.start_shift+=+b.dataset.s;if(b.dataset.e)d.end_shift+=+b.dataset.e;show()}});
 el.querySelector('.title').oninput=e=>{{D(id).title=e.target.value;show()}};}});
document.getElementById('save').onclick=async()=>{{const m=document.getElementById('msg');
 try{{const r=await fetch('/save',{{method:'POST',headers:{{'Content-Type':'application/json'}},body:JSON.stringify(dec)}});
  if(!r.ok)throw 0;m.textContent='Saved. Run: python3 longclips.py render --work <folder> (only changed clips re-render)';}}
 catch(e){{const a=document.createElement('a');a.href=URL.createObjectURL(new Blob([JSON.stringify(dec,null,1)],{{type:'application/json'}}));
  a.download='decisions.json';a.click();m.textContent='Downloaded decisions.json. Run: python3 longclips.py apply --work <folder> decisions.json';}}}};
</script>'''
    (work / 'review.html').write_text(page); print(work / 'review.html')
    if a.serve:
        import http.server, functools
        class H(http.server.SimpleHTTPRequestHandler):
            def do_POST(self):
                if self.path != '/save': self.send_error(404); return
                body = json.loads(self.rfile.read(int(self.headers.get('Content-Length', 0))) or b'{}')
                n = apply_decisions(work, body)
                self.send_response(200); self.end_headers(); self.wfile.write(json.dumps({'updated': n}).encode())
                print(f'saved decisions for {n} clips')
        srv = http.server.ThreadingHTTPServer(('127.0.0.1', a.port), functools.partial(H, directory=str(work)))
        print(f'review page: http://127.0.0.1:{a.port}/review.html  (Ctrl+C to stop)')
        srv.serve_forever()


def apply_cmd(a):
    n = apply_decisions(Path(a.work), json.loads(Path(a.decisions).read_text()))
    print(f'updated {n} picks; run render to re-render the changed ones')


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = p.add_subparsers(dest='cmd', required=True)
    s = sp.add_parser('scan'); s.add_argument('inputs', nargs='+'); s.add_argument('--work', default='work')
    s.add_argument('--model', default=os.environ.get('LONGCLIPS_MODEL', 'small'), help='faster-whisper model (small, medium, large-v3)')
    s.add_argument('--language', default='', help='spoken language code, e.g. en; empty = detect')
    s.add_argument('--no-speakers', action='store_true', help='skip telling speakers apart')
    f = sp.add_parser('find'); f.add_argument('--work', default='work'); f.add_argument('--min', type=float, default=20)
    f.add_argument('--brief', default='', help='plain-language brief, e.g. "10 clips of 30 to 45 seconds about pricing, only the guest"')
    f.add_argument('--max', type=float, default=60); f.add_argument('--top', type=int, default=40)
    f.add_argument('--speaker', default='', help='any (default), main (who talks most), or a label such as S2')
    k = sp.add_parser('pick'); k.add_argument('--work', default='work'); k.add_argument('--source', default='')
    k.add_argument('--start', type=float, default=0); k.add_argument('--end', type=float, default=0)
    k.add_argument('--title', default=''); k.add_argument('--clear', action='store_true')
    r = sp.add_parser('render'); r.add_argument('--work', default='work'); r.add_argument('--top', type=int, default=10)
    r.add_argument('--ids', default=''); r.add_argument('--center', action='store_true', help='centre crop, no speaker tracking')
    r.add_argument('--candidates', action='store_true', help='render raw candidates instead of picks.json')
    r.add_argument('--preset', default='veryfast')
    r.add_argument('--layout', choices=['auto', 'crop', 'fit'], default='auto',
                   help='auto (default): fit when the footage already shows text, else crop following the speaker')
    r.add_argument('--captions', choices=['auto', 'on', 'off'], default='auto',
                   help='auto (default): captions only when the footage has no subtitles or on-screen text of its own')
    r.add_argument('--no-captions', action='store_true', help='same as --captions off')
    r.add_argument('--caption-style', choices=['word', 'block'], default='word', help='word: highlight each word as it is spoken')
    r.add_argument('--pace', choices=['natural', 'tight'], default=None, help='tight: cut um/uh and pauses over 0.6 s (default: from the brief, else natural)')
    r.add_argument('--formats', default='9x16', help='comma list of 9x16, 1x1, 4x5 (one pass makes all)')
    r.add_argument('--platform', default='reels', help='delivery check: reels, shorts, tiktok (ffmpeg-skill table)')
    r.add_argument('--no-title-card', dest='title_card', action='store_false', help='do not show the hook title on top')
    r.add_argument('--keep-bounds', action='store_true', help='use the in and out points exactly as picked')
    r.add_argument('--force', action='store_true', help='re-render clips that did not change')
    v = sp.add_parser('review'); v.add_argument('--work', default='work')
    v.add_argument('--serve', action='store_true', help='serve the page locally so Save writes straight into picks.json')
    v.add_argument('--port', type=int, default=8765)
    ap = sp.add_parser('apply'); ap.add_argument('decisions'); ap.add_argument('--work', default='work')
    a = p.parse_args()
    if not shutil.which('ffmpeg'): sys.exit('ffmpeg is not installed')
    {'scan': scan, 'find': find, 'pick': pick, 'render': render, 'review': review, 'apply': apply_cmd}[a.cmd](a)


if __name__ == '__main__':
    main()
