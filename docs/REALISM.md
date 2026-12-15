# Making AI footage look real

Notes from November 2026: a research pass over published studio breakdowns and model guides, a close look at four AI ads that
pass as real, and what held up on a two-actor product film. Labels: [test] measured by us or in a study, [pro] studio or
practitioner breakdown.

## What the ads that pass as real have in common [test, measured on four ads of 12 to 53 s]
- Few cuts: each human shot holds 3 to 8 seconds.
- Nobody speaks on camera. One first-person voice-over, captions word by word, no lip sync anywhere.
- One person per shot, alone. No extras, traffic or crowds.
- Small real actions: sitting on a step, a hand on the face, looking at a phone, walking away from the camera.
- One motivated light source (a lamp, a window), dark muted color, shallow depth of field, faces often lowered or turned.
- Ordinary, older, imperfect people in lived-in places.
- The product shown as itself (its real screen or a real photo), not acted in the scene.
- Sound: the voice, and near silence under it. No ambience bed.

## What studios do [pro]
| Area | Studio practice |
|---|---|
| Acting | A real person is filmed per shot (often on a phone) and the performance is transferred to the AI character |
| Voices | A real person speaks the lines; the recording is converted to the locked character voice |
| Faces | Based on real people who licensed their likeness; close-up faces and the product are often not generated at all |
| Takes | 10 to 25 generations per kept hero shot; use the best 2 seconds and cut on motion |
| Finishing | Upscale the chosen take, match all shots to one look, light blur against AI sharpness, slight lens flaws, grain last on the timeline |
| Sound | Continuous room tone, Foley on every visible action, reverb matched to the space, one proper mix |
| Prompts | Equipment, not adjectives: lens, light source with Kelvin, restrained handheld wording, observable acting cues |

## The rules this kit applies
1. One person per shot, voice-over first. Two people in one frame only for a wide or a walk-away.
2. Start frames from real reference photos of the actors, with a real-skin pass (pores, fine lines, uneven stubble, same age) on every face larger than about 150 px. Check faces at 100%.
3. Prompt template for takes: lens, camera height, "handheld with low-frequency sway and small irregular drift, no zoom", "natural real-time pace", one action with weight, what must not change, who is in frame. No glossy words.
4. Four draft takes per shot at the lowest resolution, eight to twelve on the hero shots. Checks, then a person picks.
5. Trim the slow first half second of every clip and cut on motion.
6. Grain goes on the finished timeline (`finish.py`), not on start stills: the video model smooths it away.
7. Sound only of visible things, from real recordings. Generated ambience beds were mostly rumble below 500 Hz, which phone and laptop speakers do not play.
8. Enhancers that invent skin detail can age a face. Use them on product and wide shots, and re-check any face with `idcheck.py`.

## What the checks catch and miss [test]
- `peoplecheck.py` caught a take in which the model added a second person in the last second.
- `idcheck.py` catches a face that drifts to another person; side views score low even when correct, so look before rejecting.
- `lipcheck.py` is noisy on short clips. Use it to compare takes, not as a pass or fail.
- None of the checks judge physics (a floating product, a car on a crossing) or continuity (wardrobe, the same house in two opposite-facing shots). The reviewer and the location map cover those.

## Sources
- Veo prompting guide: cloud.google.com/blog/products/ai-machine-learning/ultimate-prompting-guide-for-veo-3-1
- Pro colorist grain method: blog.frame.io/2023/08/14/how-a-pro-colorist-uses-film-grain
- Steve Yedlin on grain emulation: yedlin.net/NerdyFilmTechStuff/OnFilmGrainEmulation
- Brand director rules on generated faces and products: blog.designhero.tv/ai-commercial-production-real-projects
- Starting from real footage: attentioncreative.com/insights/what-ai-changes-in-commercial-production
