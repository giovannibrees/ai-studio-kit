"""Scene gate (30 Nov, after film B scene 2): no credit is spent and nothing goes to the client unless every check below
is filled with evidence for every shot. Each check is one complaint he already made once.
Usage: scene_gate.py scene.json render <shot>   -> before any paid take of that shot
       scene_gate.py scene.json send            -> before the scene goes to him
Exit 1 lists every missing item. scene.json: {"beats":[{shot, time, picture, action, framing, voice, talker_visible,
  vehicles, sound}], "checks": {shot: {check_name: "evidence (file path or reviewer note)"}}}"""
import sys, json
BEFORE_RENDER = {
 'actor_soul_id':   'every actor in the shot has a trained Soul ID / Element (PROCESS.md step 2), id recorded',
 'beat_table':      'beat row exists: picture, action, framing (waist-up or closer when faces matter), voice line',
 'start_frame_regen': 'start frame regenerated or chained from the restored out-frame, never a pasted object or vehicle',
 'faces_restored':  'face-standard pass on every face (SOFTEN + locked face), crop sized to the face, no ghost or seam',
 'skin_ok':         'each actor matches their locked skin reference: pores and stubble, no freckle speckles',
 'vehicles_real':   'every vehicle generated from a real photo reference, wheels on the road, plate blank',
 'talker_audio':    'anyone the beat says is talking has a voice-driven take (audio reference), mouth moves the whole time',
 'frame_review':    'independent reviewer PASS on the start frame against the beat row',
}
BEFORE_SEND = {
 'take_review':     'independent reviewer PASS on the picked take against the beat row (action, talker visibly talking, no frozen pose)',
 'story_sense':     'every cut makes sense to a viewer; named actions (nod) happen in their beat and stay true; no pointless zoom in/out',
 'joins_matched':   'match_joins.py: geometry step under 1 px, color and brightness matched on faces and background',
 'sharpness':       'face sharpness of every shot within 25% of the first shot (restore out-frames before chaining)',
 'sound':           'street bed, vehicle sound tied to the picture, background talk audible as fragments, narrator, dialogue clear (6 dB over bed, phone band)',
 'picture_untouched_by_mix': 'sound changes re-mux the picture with -c:v copy (framemd5 identical)',
 'desk':            'desk updated first, totals in the message',
}
def main():
    sc = json.load(open(sys.argv[1])); mode = sys.argv[2]; checks = sc.get('checks', {})
    beats = {b['shot']: b for b in sc.get('beats', [])}
    shots = [sys.argv[3]] if mode == 'render' else list(beats)
    need = BEFORE_RENDER if mode == 'render' else {**BEFORE_RENDER, **BEFORE_SEND}
    miss = []
    for s in shots:
        if s not in beats: miss.append(f'{s}: no beat row'); continue
        got = checks.get(s, {})
        for k, why in need.items():
            if not str(got.get(k, '')).strip(): miss.append(f'{s}: {k} missing ({why})')
    if miss:
        print('SCENE GATE: BLOCKED'); [print(' -', m) for m in miss]; sys.exit(1)
    print('SCENE GATE: OK for', mode, ', '.join(shots))
if __name__ == '__main__': main()
