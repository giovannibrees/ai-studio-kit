#!/usr/bin/env python3
# Copyright (c) 2026 Giovanni Brees. Free to use, not for resale: see LICENSE.
"""Puts one fixed TTS voice on a generated talking clip, word by word, so the voice (and accent) is identical in every shot
while the words still land where the actor's mouth says them.
Whisper word timestamps on the clip's own speech and on the TTS line; each TTS word is time-stretched (atempo) to the length
of the same word in the clip and placed at its start. The two transcripts must match word for word, otherwise it stops.
This fits timing only: it does not change mouth shapes, so check the result by eye and ear.
Usage: python3 align_voice.py clip.mp4 tts.mp3 out.wav [--force]"""
import sys, subprocess, numpy as np, tempfile, os
from faster_whisper import WhisperModel
SR = 44100
def pcm(p, sr=16000):
    return np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', p, '-ac', '1', '-ar', str(sr), '-f', 's16le', '-'], capture_output=True).stdout, np.int16).astype(np.float32) / 32768
def words(m, p):
    s, _ = m.transcribe(pcm(p), word_timestamps=True, language='en')
    return [(w.word.strip(' .,?!').lower(), w.start, w.end) for x in s for w in x.words]
def stretch(seg, factor):
    d = tempfile.mkdtemp(); a, b = os.path.join(d, 'a.wav'), os.path.join(d, 'b.wav')
    import wave
    with wave.open(a, 'wb') as w: w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((np.clip(seg, -1, 1) * 32767).astype(np.int16).tobytes())
    chain = []
    while factor > 2: chain.append('atempo=2'); factor /= 2
    while factor < 0.5: chain.append('atempo=0.5'); factor /= 0.5
    chain.append(f'atempo={factor:.4f}')
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', a, '-af', ','.join(chain), b], check=True)
    return pcm(b, SR)
def main(clip, tts, out):
    m = WhisperModel('small.en', compute_type='int8')
    src, ref = words(m, clip), words(m, tts)
    if [w[0] for w in src] != [w[0] for w in ref]:
        msg = f"word mismatch: clip says {[w[0] for w in src]}, voice line says {[w[0] for w in ref]}"
        if '--force' not in sys.argv: raise SystemExit('STOPPED ' + msg + '. Regenerate the voice line with the exact words of the clip, or pass --force to pair words by position.')
        print('WARN ' + msg); n = min(len(src), len(ref)); src, ref = src[:n], ref[:n]
    t = pcm(tts, SR); L = len(pcm(clip, SR)); y = np.zeros(L, np.float32)
    c = pcm(clip); e = np.array([np.sqrt(np.mean(c[i:i + 320] ** 2)) for i in range(0, len(c) - 320, 320)])
    onset = np.where(e > e.max() * 0.1)[0][0] * 0.02
    if src and src[0][1] < onset: src[0] = (src[0][0], onset, max(src[0][2], onset + 0.1))   # whisper puts the first word at 0
    # each word runs to the next word's start (the last one gets its tail), so endings like "coffee" are not clipped
    ref = [(w, r0, (ref[k + 1][1] if k + 1 < len(ref) else min(len(t) / SR, r1 + 0.25))) for k, (w, r0, r1) in enumerate(ref)]
    src = [(w, s0, (src[k + 1][1] if k + 1 < len(src) else s1 + 0.25)) for k, (w, s0, s1) in enumerate(src)]
    for (w, s0, s1), (_, r0, r1) in zip(src, ref):
        seg = t[int(r0 * SR):int(r1 * SR)]
        if len(seg) < 50: continue
        f = (r1 - r0) / max(0.04, s1 - s0); f = min(max(f, 0.6), 1.7)   # keep the voice natural: limited stretch
        seg = stretch(seg, f); i = int(s0 * SR); seg = seg[:max(0, L - i)]
        fade = min(220, len(seg) // 4); seg[:fade] *= np.linspace(0, 1, fade); seg[-fade:] *= np.linspace(1, 0, fade)
        y[i:i + len(seg)] += seg
    import wave
    with wave.open(out, 'wb') as w: w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((np.clip(y, -1, 1) * 32767).astype(np.int16).tobytes())
    print('ok', out, [(w[0], round(w[1], 2)) for w in src])
if __name__ == '__main__': main(*sys.argv[1:4])
