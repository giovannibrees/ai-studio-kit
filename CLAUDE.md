# AI Video Studio: guide for Claude Code

This repo makes short AI films (brand films, UGC ads, music videos) with a person approving every step.
Read `README.md` for the flow and `docs/SCRIPTS.md` before writing any script.

## The line (each step is a gate; never start a step before the previous one is approved)
1. Script: `projects/<name>/beats.json` (format in `docs/SCRIPTS.md`, templates in `templates/`).
   Run `python3 studio.py check <name>` and fix every FAIL before showing it.
2. Blocking: add a `sets` floor plan and a `blocking` block per row with people, then `python3 studio.py blocking <name>`.
3. The user approves the script and blocking on the review page (`python3 studio.py review <name>`).
4. `studio.py frames`: one sample first, then the batch after the sample is approved.
5. `studio.py takes`: several 480p draft takes per approved frame, each checked by `clip_qa.py`. A person picks one per shot.
6. `studio.py voices`, the user picks by ear, then `studio.py vo` and `studio.py music`.
7. `studio.py cut`: the draft film. Finals (`studio.py final`) only after the user approves the draft film.

## Rules
- Never spend credits on a step the user has not approved. `ledger.py` enforces sample-before-batch, three rounds per
  shot and a 10% reserve; never work around it.
- Show the cost before every paid step (`plan_check.py` for music videos, the estimate printed by each command).
- Keys live in `.env` only (written by `studio.py setup`). Never print, log or commit them.
- One subject, one action, one camera move per shot. No crowds, signs or writing in any prompt (`prompt_lint.py`).
- Describe every character's look explicitly (age, hair, skin tone, outfit) in `looks`, so the model does not drift.
- One cup per person, every prop listed once, people counted in every frame.
- Watch every take at full speed with `docs/REVIEW_CHECKLIST.md`; `clip_qa.py` catches about two thirds of defects.
- A "changes" note from the review page is added to the next prompt for that item; read it before regenerating.

## Realism rules (added 26 Nov 2026, method in `docs/REALISM.md`)
- All start frames go to the user as one board before any video credit. Never go shot by shot straight into video.
- One person per shot by default; voice-over is the safe default, talking-to-camera UGC needs a speech-driven route (approved
  audio drives the face), never a silent take with a voice laid over it. One shot type per route: one light source (a window, a lamp) as a starting point, not a rule. Ordinary
  faces with explicit age and skin detail. Prompts name equipment (lens, light in Kelvin, "handheld with low-frequency sway",
  "natural real-time pace"), never "cinematic", "realistic" or "8K".
- Location map per scene before any frame: each shot gets its own stretch of the set and its own camera direction. Two shots
  that face opposite ways never share a background.
- One fixed background plate per set; close and reverse shots are composites of the actor (`cutout.py`) on that plate.
- Run `frame_check.py` on every start frame and `peoplecheck.py`, `idcheck.py` and `clip_qa.py` on every take. Fix every
  FAIL before the user sees anything. An independent reviewer agent then checks every frame board and take batch with
  `docs/REVIEW_CHECKLIST.md`; never skip it for speed, and never show it your own conclusions.
- Never ask the video model to fold, open or close a product, to draw a caption, or to keep a product's shape while it
  moves through hands. Show start and end states; draw captions with `lens_caption.py`.
- Never put a product or brand name that is also a common word into a prompt. Describe the product instead.
- Props are clean unless the script says otherwise: cups clean with coffee in them, tables without crumbs or stains.
- Streets have a little life (one parked car, one far walker); interiors with extras give each extra a small action that
  changes across shots.
- Sound: dialogue, room tone, Foley and music on separate tracks. Room tone and plausible offscreen sound are fine; sound
  that contradicts the picture (traffic with no cars, a crowd in an empty room) is not. Check audibility on phone speakers
  (300 Hz to 8 kHz).
- A recurring character keeps one fixed voice; place it on talking takes with `align_voice.py`.
- Drafts for every shot first. Final resolution, `finish.py` and the sound mix happen once, on the approved draft film.
- Budgets assume two rounds per shot.

## Review of 27 Nov (independent code review) applied
- Delivery size and frame rate come from beats.json; finals default to 1080p; a cut that writes the wrong size stops.
- Short takes and narration longer than its row stop the cut instead of freezing frames or overlapping lines.
- finish.py keeps the soundtrack. align_voice.py stops on a transcript mismatch. idcheck/frame_check report UNKNOWN when no
  face is measurable instead of passing.
- Finals record which take and resolution they came from; a changed pick re-renders. A changed or rejected frame or take
  reopens the clip and cut approvals that depended on it.
- Run `python3 tests/test_delivery.py` after touching cut.py, finish.py, kie.py or studio.py.
- Not done yet (open): a speech-driven talking-head route, cast and location reference packs, versioned approvals by hash,
  the Seedance draft-to-final schema check against kie.ai's current docs, one QA runner that also checks finals.

## Lessons of 29 Nov (a full film, measured)
- Render 10 s takes for shots that must end on a finished action (a nod, a look down); 5 s takes end mid-gesture and the cut feels abrupt.
- An image edit keeps the layout of its source (street width, room size) even when told otherwise. Change geometry in the 3D set and regenerate from its camera.
- One approved face still per recurring actor goes into every frame and take as a reference; edit chains drift faces.
- Streets need life (parked and passing cars, walkers), but generated walkers and cars can move backwards. State each one's direction in the prompt, match it in the start frame, and reject takes with any reversal.
- Never add saturation or contrast to faces in a per-shot grade, and do not dehaze in post (white turns pink). Fix haze in the start frame.
- Blink and gaze detectors fail behind reflective lenses; check those eyes by eye at 100%.
- Review copies at 1080p and 2.6 Mbps or more; a low-bitrate proxy reads as a soft film.
- Check frame corners for image-model watermarks.
- Report the running project total (all services, credits and money) with every status message.

## Clip by clip, always (30 Nov, after a draft film that was full of defects)
- Clips are made in batches of three (`CLIP_BATCH`). Each take is checked by `clip_qa.py` and then by an independent reviewer
  agent BEFORE anyone sees it; record the verdict with `python3 studio.py reviewed <project> <shot> <take> PASS|FAIL --note`.
- Only the three reviewed clips go to the user. The next batch starts only after the user approves this one
  (`studio.py takes` refuses while clips wait). Approving a take that did not pass review, or cutting with one, is refused.
- A defect the reviewer flags on a frame or a take is fixed or the shot is dropped. It never goes to video or into a cut.
- Takes reused from another film get the same side-by-side check (face, glasses or props, wardrobe) before they are used.
- One locked face crop per actor and one locked product crop per film; every frame and take is compared to them at 100%.

## Notes from a reviewed batch (30 Nov)
- A silent take where someone talks needs sound under it (muffled talk under room or street noise); otherwise the next talking take reads as the same words said twice.
- Keep talking takes from the first word; no laugh or open mouth before the line.
- A scene whose story is noise (a busy street) shows and plays the noise: a bus or traffic passing in a stated direction, real recorded street sound.
- When the user prefers an untouched generated take, deliver it whole; remove plates and signs in the start frame, not by painting the video.
- Streets read as real with mixed facades, cars on both sides, bikes and a few people; use the user's own location photos as the look reference.

## Scene logic across cuts (30 Nov, from a client review)
- Shots of one scene are made in story order and chained: the start frame of shot N+1 is built from the LAST frame of the
  approved take of shot N (a crop for a closer framing, an edit for a small pose change). Never start a later shot from the
  scene's first master frame: the background would jump back in time (a bus that drove away comes back, walkers reset).
- Every moving background element gets a line in the shot list's `moving` block, per shot: what it is, which way it moves
  relative to the camera, and where it should be by the end of the shot. Far walkers walk away from camera, seen from behind,
  so they keep getting farther while the leads walk toward camera.
- Camera direction decides the background: a reverse angle shows what is behind the leads in the first angle. A bus seen
  from behind driving away stays a bus seen from behind in every shot looking the same way; it only shows its front in a
  shot looking the other way, after it has passed. Plan reverse angles in the 3D set first.
- A close-up inside a walking scene is a crop of the previous approved take's last frame, restored with one Nano Banana Pro edit (the actor's locked face as image 2, "nothing added, removed or moved"). A cut-out actor on a crop from another part of the street put the walkers on the wrong side and at the wrong distance.
- A talking take that cuts back to a wider shot starts from the same last frame the close-up came from, with every actor's locked face crop as a reference (a talking take with only one face reference dropped the background walkers and drifted the other actor's face).
- Background walkers who face the leads and walk the same way may keep pace or close in slowly (client note); walkers walking away must shrink. Either way they keep their side and distance across cuts.
- Face standard: the real-skin restore of a close start frame (one Nano Banana Pro edit, the actor's real photo as image 2, "real unretouched skin with pores and fine lines, same age") is the look every face must reach. The client approved it as "the one we always need". The restored close-up then becomes that actor's locked face crop for every later frame and take.
- Every frame where an actor's face shows, wide shots included, gets the face-standard pass before video (16:9 crop around the face, one image edit with the locked face, feathered paste back). A locked face given only as a video reference left the face soft in a wide shot.
- A scene's preview and draft always carry the script's narrator lines; never send a street scene with only ambience and muffled talk. Background talk stays low with fragments coming through; the narrator names the problem, the listener reacts on the line, then the speaker repeats the line clearly.
- Faces in wide shots: the video model paints faces smaller than about 250 px tall, even from a restored start frame. Frame people waist-up or closer whenever their face matters; keep full-body wides for establishing only.
- Face-standard recipe (30 Nov, measured): soften the 16:9 face crop first (downscale by 2.6 and back up, a soft crop), then one Nano Banana Pro restore with the locked face as image 2. A restore on clean AI skin keeps the wax; a soft crop makes the model rebuild pores, marks and stubble hairs.
- Scene plan before every round: when anything in a scene changes (framing, a shot dropped or added), rewrite the scene's beat table first: per shot the picture, the action, the framing, the line over it, and what the viewer must understand. Check every cut against it: an action the narrator names (a nod) happens in the shot it is named in and is still true in the next shot. No extreme close-up insert unless the beat needs one; a close-up planned for a wide scene is dropped when the scene goes waist-up. The reviewer gets the beat table and fails any cut that does not make story sense, not only object continuity.
- Chaining loses detail: a take started from a 1080p video frame comes out about 35% softer (face sharpness 195, then 123, then 86 over three chained takes), and sharpening in the edit does not bring pores back. Before each chained take, run the face-standard pass (SOFTEN + restore with the locked faces) on the out frame at full size and start from that; a slightly sharper face at the join reads as fine, a waxy last shot does not. Match the joins with `match_joins.py` (background-only affine, warp the incoming take).
- A person the voice says is talking must visibly talk the whole time. Background talk is a voice-driven take too: give the talker's low talk as the audio reference, so the mouth moves with what we hear. A held gesture with a still mouth is a FAIL, even when the reviewer calls it acceptable; check every take against the beat table action, not only for defects.
- Never composite or patch a vehicle into a start frame. Regenerate the whole frame with a real reference photo of the vehicle (R7: regenerate, never patch).
- Match color at every join: per-channel mean and spread of the incoming take matched to the outgoing frame, eased out over the take, measured on faces and background.
- SCENE GATE, binding: every scene has `scenes/<scene>.json` (beat table plus per-shot evidence). Run `python3 scene_gate.py <scene>.json render <shot>` before ANY paid take and `... send` before anything goes to the client; a BLOCKED result means no spend and no send. Each check is one complaint the client already made: beat row, regenerated frames (no pasted objects), restored faces with a face-sized crop (`CROP=2` on 4K frames), actor skin standard, real vehicles, voice-driven talkers, frame and take review against the beat, story sense across cuts, matched joins (geometry and color), sharpness within 25% across shots, full sound plan, picture untouched by sound changes, desk and totals.
- PROCESS.md is binding: every new clip and video follows its 8 steps and gates. Hard rule: every recurring actor gets about 25 photos from the approved face and a trained Higgsfield Soul ID / Element BEFORE any frame; one reference photo per take is never enough. The scene gate blocks any take without the actor's trained id.
- `python3 cut_check.py cutlist.json out_dir` puts the last frame of each shot next to the first frame of the next, measures
  background people and vehicles relative to the leads, and fails a bus or walker that grows while moving away, a vehicle
  that appears or vanishes, or far people that change in number. The pair sheets go to the independent reviewer with every
  batch.

## Long footage to shorts (15 Dec)
- `longclips.py` (manual: `docs/LONG_FOOTAGE.md`): scan (cached transcripts) -> find (longlist from the user's brief)
  -> YOU pick (read candidates.md with the word times and the voice measurements, choose the best complete thought per
  clip, record it with `longclips.py pick`) -> render -> review.
- Never pick a clip that starts mid-sentence, ends on a question or another speaker, or runs past the length in the brief.
  Read the transcript before every pick; the machine ranking is only a longlist.
- A render line with CUT CHECK FAILED is fixed (new in or out point) before anyone sees the clip.
- Speakers: transcripts carry S1, S2 (S1 talks most). Honor "only the guest" (S1) or a named label from the brief;
  never pick a clip whose last sentence is another speaker. Check the speaker tags in candidates.md before picking.
- Look at the cover image and two frames of every rendered clip before sending: the crop must sit on the person
  speaking, and no text may appear twice.
- The user's review decisions (review --serve or apply) are final; render again, which only redoes changed clips.
- `.claude/skills/ffmpeg-skill/` is kajisho5/ffmpeg-skill (MIT, unchanged). Keep its LICENSE and UPSTREAM.md, and keep
  the credit in README.md and THIRD_PARTY_NOTICES.md.
