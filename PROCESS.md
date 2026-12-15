# PROCESS: every step from script to final video (binding, 30 Nov 2026)

Built from `process_steps.json` by `process_build.py`. Edit the JSON, never this file.
This is the follow list. Every step is done, in order, for every video. No exceptions.

## Always
- Never spend a credit on a step whose gate the client has not passed.
- Desk first: every file and decision goes on the Video Production Desk before any chat message.
- Every status message gives the step cost and the running project total (credits and dollars, every service).
- Commit and push both repos after every step. No media, no keys, no project info in the kit.
- Every correction the client makes becomes a rule in both repos the same day, and a step on this list if it is a step.
- A defect flagged by a reviewer is fixed or the shot is dropped. It never goes forward as a small leftover.
- At most 3 fix rounds per shot. After that, report the shot with a fallback instead of trying a fourth time.
- Never reword a prompt to get past a content filter. Never AI-upscale a draft that shows a face.
- If a step on this list cannot be done, stop and tell the client. Never skip a step silently.

## Step 0. Intake
- 0.1 Copy INTAKE.md to the project folder and fill in client, product, audience, call to action, length, aspect ratio, delivery resolution, language, voices, budget, deadline and reference films.
- 0.2 List the client material on hand: product photos, location photos, actor photos, logos, brand rules.
- 0.3 Ask the client once, in one message, for every missing field. Never ask mid-project for anything the form covers.
- 0.4 Create the project ledger and the desk prefix, and record the starting balances of Higgsfield, kie.ai and ElevenLabs. (`ledger.py, desk_state.py`)

## Step 1. Script and beat tables
- 1.1 Watch the reference films and write down their grammar: shot length, framing, camera moves, how the narrator lands on the picture.
- 1.2 Write the promise (what the viewer must understand and feel) and three short concepts.
- 1.3 Draft the script: complete narration lines, words per second within range, brand names written phonetically for TTS, no product name that is also a common word.
- 1.4 Write a beat table per scene. Each row has the shot id, the time, who is in the shot, the picture, the one action, the framing (waist-up or closer when a face matters), the one camera move, the line over it, and what the viewer must understand. Why: Scene 2 zoomed in and out for no reason and the friend stood frozen for 8 s.
- 1.5 Check every beat: the action a line names happens in that shot and is still true in the next shot. The person a line is about is in the shot.
- 1.6 Plan any reaction as a readable sequence (puzzled, then a small visible 'oh', then a smile), never too subtle and never a big 'wow' face.
- 1.7 Run the script check and fix every FAIL. (`script_check.py --gate`)
- 1.8 Build the budget envelope per stage (actors, frames, takes, finals, voice, music), assuming two rounds per shot. (`plan_check.py`)
- 1.9 Put the script, the beat tables and the budget on the desk and send the client the link. Wait for their yes.
- **Gate 1: the client approves the script, the beat tables and the budget envelope.**

## Step 2. Actors and voices
- 2.1 Write each recurring actor's look: age, explicit skin tone, hair, build, and a locked wardrobe per day including trousers, belt and shoes.
- 2.2 Generate candidate faces, give each one the real-skin restore, and let the client pick one face per actor.
- 2.3 Lock that face as the actor's face crop.
- 2.4 Make about 25 photos per actor (angles, expressions, light, framing), with real unretouched skin and the same age. (`Higgsfield Soul ID photo set`)
- 2.5 Add about 10 photos per actor on real phone-photo bases, with a face check against the source person. (`real phone-photo bases`)
- 2.6 Remove speckles in code and convert the photos to JPG.
- 2.7 Run an independent reviewer at 100% (same person, no wax, no speckles, no age drift) and drop every bad photo. (`contact sheet + reviewer`)
- 2.8 Send the client the contact sheets. Drop whatever they flag. Train nothing before their OK.
- 2.9 Upload the best 20 photos and train one Soul ID per actor. (`show_characters train (soul_2)`)
- 2.10 Save each actor as an Element for video and two-person frames. (`elements_create`)
- 2.11 Record every id in assets/higgsfield-ids.md and push.
- 2.12 Make 3 test stills per actor from the trained face, run the reviewer on them, and put them on the desk beside the set.
- 2.13 Voices: send a 10 s sample of each candidate voice for every speaking character and the narrator. the client picks by ear. Lock one voice id per character. Why: A voice labeled American sounded British.
- 2.14 Wait for Gate 2.
- **Gate 2: the client approves each actor's photo set plus 3 test stills from the trained face, and each voice by ear.**

## Step 3. Locations, continuity and sound plan
- 3.1 Collect one real reference photo per location (their photos first) and per vehicle. Streets look like their references: mixed facades, cars parked on both sides, bikes, a few people.
- 3.2 Build each set in 3D Jutsu: facade, doors, windows, furniture, leads and extras, with one camera per shot (at most 2 renders per operation). (`blocking/, from_blocking.py`)
- 3.3 Write the location map per scene: where each shot stands, which way it faces, what is behind it. Two shots facing opposite ways never share a background.
- 3.4 Write the continuity sheet in shots.json: set, extras_timeline, props_timeline, wardrobe, and a moving block per shot (each moving car, bus or walker, its direction relative to camera, and where it is by the end).
- 3.5 Make product masters per angle with real-size anchors, and lock one product crop. (`render.py`)
- 3.6 Write the sound plan per scene: real recorded street bed (Epidemic), vehicle sounds tied to the picture, background talk as fragments, narrator lines, dialogue, Foley, music.
- 3.7 Write the look sheet (palette, lens, light states, grade). (`look.py`)
- 3.8 Create scenes/<scene>.json with the beat rows and empty evidence fields for the scene gate.
- 3.9 Lint every prompt: no signs, plates, text, logos, crowds, physics, more than one camera move, or watermarks. (`prompt_lint.py`)

## Step 4. Start frames
- 4.1 Generate each scene's first frame from the actor Elements or Soul IDs, the location photo, the 3D camera render and the vehicle photos. Vehicles are always generated, never pasted. Why: A pasted coach looked flat and fake.
- 4.2 Write the prompt with the equipment (lens, light), the stated direction of every moving element, one cup per seated person, clean props, and 'no text, no logos, no watermarks'.
- 4.3 Run the face-standard pass on every visible face, wide shots included: soften the face crop (SOFTEN 2.0, CROP=2 on 4K), then one Nano Banana Pro restore with the locked face, with pose and expression locked in the prompt. (`patch_edit.py, alex_face_pass.py`)
- 4.4 Remove speckles in code and compare each face with the locked skin standard at 100%.
- 4.5 Check the plates are blank, the frame corners are free of watermarks, and the edit depth is 2 at most.
- 4.6 Run the frame checks: people count, identity against the locked faces, cups, text, cars near crossings. (`frame_qa.py, qa.py keys`)
- 4.7 Run an independent reviewer on every frame against its beat row, the location map and the continuity sheet. Never show it my own conclusions.
- 4.8 Fix everything flagged (targeted edit first, regenerate second) and re-run the checks. 3 rounds at most.
- 4.9 Run the render gate for each shot. BLOCKED means no spend. (`scene_gate.py <scene>.json render <shot>`)
- 4.10 Put the frame board on the desk, update the totals, push, and wait for Gate 3.
- **Gate 3: the client approves the frame board of the scene.**

## Step 5. Takes, clip by clip
- 5.1 Pick the route per shot: MAGI-2 for silent takes; Seedance 2.5 omni_reference with audio_references for anyone who talks, background talkers included (audio padded to 2-30 s). Why: the friend held his hand out with a still mouth while the voice said he was talking.
- 5.2 Set the take length: 10 s when the shot must end on a finished action.
- 5.3 Write the take prompt: one action, one camera move, the extras' small action, each mover's direction, the actor Elements as references.
- 5.4 Show the estimate and check the balance covers it plus 10%. (`ledger.py gate`)
- 5.5 Render two 480p drafts per shot, in batches of 3 shots.
- 5.6 Run the motion gate and the clip checks (reversals, pop-ins, morphs, text, people count). (`takes.py score, clip_qa.py`)
- 5.7 Watch every draft at full speed against the beat action: talkers talk the whole time, reactions read, eyelines and mouths are right, nothing moves backwards.
- 5.8 Run an independent reviewer per take (face against the locked crop, product, wardrobe, positions against the neighbouring shots, the beat) and record the verdict. (`studio.py reviewed`)
- 5.9 Render the picked draft at 1080p from its draft job id. Compare it with the draft frame by frame and run the motion gate on it. If the final is blocked, retry it identically or re-take; never reword, never upscale.
- 5.10 For the next shot in a chained scene, restore the out-frame of the approved take and start from it (2 to 3 chained shots at most, then a fresh frame). (`face-standard pass on the out-frame`)
- 5.11 Put the 3 reviewed clips on the desk with the totals, push, and wait for their yes.
- **Gate 4: the client approves each batch of 3 reviewed clips before the next batch starts.**

## Step 6. Assemble and mix the scene
- 6.1 Assemble frame-exact with every join matched in position, color and sharpness. No frame-rate filters. (`assemble.py`) Why: The 0:05 and 0:08 hops and color jumps.
- 6.2 Check each cut pair for movers that grow, appear or vanish. (`cut_check.py`)
- 6.3 Measure jitter and sharpness: jitter within limits, sharpness within 25% across shots. (`qa.py motion`)
- 6.4 Mix per the sound plan: street bed, vehicle sounds, muffled talk under any silent talking, narrator lines on their pictures, the spoken line 6 dB over the bed, ducking, and only the speaker's own voice kept from talking takes. (`mix_scene2.sh pattern`)
- 6.5 Transcribe every voice line and check it word for word. (`faster-whisper`)
- 6.6 Check audibility in the phone range (300 Hz to 8 kHz) and export an ambience-only check file.
- 6.7 Confirm the mix did not touch the picture (framemd5).
- 6.8 Run an independent reviewer on the whole scene with the beat table: story sense, joins, faces, background, sound.
- 6.9 Run the send gate. BLOCKED means it does not go to the client. (`scene_gate.py <scene>.json send`)

## Step 7. Deliver the scene
- 7.1 Upload a 1080p review copy at 2.6 Mbps or more to the desk, with a review flag, the status, spend against the envelope, and the totals.
- 7.2 Commit and push both repos.
- 7.3 Send one message: what changed, what needs their yes, the step cost and the project total.
- 7.4 Turn every note he gives into a rule in both repos the same day, then fix and resend.
- **Gate 5: the client approves the scene. Only then does the next scene start (back to step 4).**

## Step 8. Film and delivery
- 8.1 Cut all approved scenes together with music, the end card and the one grade from the look sheet. Run the variety check. (`look.py grade, diversity.py`)
- 8.2 Final mix to -16 LUFS, check phone-range audibility again.
- 8.3 Run the motion checks and an independent reviewer on the whole film.
- 8.4 Put the draft film on the desk with the totals and wait for Gate 6.
- 8.5 Render any remaining finals, make the 1080p master, and make a 4K version if asked (topaz upscale of the master).
- 8.6 Deliver: desk, Google Drive with link sharing (ask the first time in a session), cost sheet, final totals.
- 8.7 Update the handover file, delete superseded renders, and push both repos.
- **Gate 6: the client approves the full draft film. Gate 7: he signs off the final.**
