# Clip review checklist

`studio.py takes` runs `clip_qa.py` on every take. Then a person (or a reviewer agent) watches each take with its
`.qa.json` flags and this list, zooms into every flagged time, and answers every line. `clip_qa.py` catches about two
thirds of the defects people reject (crossing streams, pop-ins, roads swapping); it misses slow fades, such as a car
slowly turning see-through. The human look is not optional.

## Defects that fail a clip
1. Vehicles drive through each other, or traffic in one lane moves both ways.
2. A road, rail track, bridge or lane appears, vanishes or swaps for another.
3. Anything pops in or out: a person, a vehicle, a pole, a cloud of smoke, headlights.
4. Anything morphs: a car going see-through, two boats merging, window slats rearranging, the moon changing phase.
5. A foot, hand or limb hitches, double-steps or bends wrong (a foot that lifts twice before one step).
6. A person anywhere when the shot promised none, including silhouettes and reflections.
7. Readable or garbled text, numbers, plates, logos, stickers.
8. Corrupt blocks or a flash in the first 0.5 s: trim it, do not fail the clip, if enough clean footage stays.
9. Motion that contradicts the row in a way the edit cannot use (a boat sailing backwards, an orbit where the cut needs a push-in).
10. A cartoon, waxy or over-smoothed look compared with the hero still (`look.py check`).

## For every clip, report
- PASS or FAIL, and the clean range (start to end in seconds).
- One line per defect, with its time.
- Whether the motion matches the row (direction, speed, camera move).

## Rules for the reviewer
- Assume a defect until the frames show none.
- Do not pass a clip because the defect is small: viewers see small things at full speed.
- Watch at full speed and frame by frame (8 fps sheets or more), never three stills.

## Added 29 Nov
- Does any background person or car move backwards or slide?
- Does the shot end on a finished action, or mid-gesture?
- Is the far background hazy or foggy where the light is meant to be clear?
- Are faces orange or over-saturated after the grade?
- Any watermark or sparkle in a frame corner?
- Eyes behind glasses: more than one blink in 4 s, or flicking gaze?

## Before every batch goes to the user (30 Nov)
- Same face as the locked face crop, same product look as the locked product crop, same wardrobe as the locked look.
- Every defect flagged on the start frame is gone in the take.
- People stand where the previous and next shot put them (no sudden 3 m jumps between angles).
- No arm or hand reaching into the lens in a first-person shot.

## Across the cut (30 Nov)
- Open the cut_check pair sheets: does every background person and vehicle continue from where it was in the previous shot?
- A bus or walker moving away must be the same size or smaller in the next shot; nothing appears, vanishes or turns around.
- Does the background match the camera direction (same side of the street, same buildings behind the same person)?

## Story sense across cuts
- Read the scene's beat table first. For every cut: does the next shot make sense after this one for a viewer who only watches? An action the voice names (a nod, a look) is shown in that shot and is still true in the next one. A sudden extreme close-up and back out again with nothing gained is a FAIL.
- A person the beat table says is talking must visibly talk in every frame of that beat. A frozen gesture or a still mouth under audible talk is a FAIL, never "acceptable".
- Vehicles in the first frames must look like real photographed vehicles (panel lines, wheels, reflections, weight), not flat or plastic. Compare the first second with the rest of the take.
- At every join, faces and background keep the same color and brightness.
