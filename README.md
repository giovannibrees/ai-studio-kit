# AI Video Studio Kit

Make short AI films (brand films, UGC ads, music videos) from a script to a finished cut, with a person approving every
step before any money is spent on the next one.

![Real start frames on the review page](docs/img/review_frames.jpg)

You write the script, the kit checks it, draws a top-view plan of who stands and walks where, makes the start frames,
renders several video takes per shot, checks every take for typical AI defects, records the narration and the score, and
cuts the film. Between every step you approve or send back each item on a review page, and your note goes straight into
the next prompt.

> **Free to use, including for your own business and client work. Not for resale.** See [LICENSE](LICENSE).

---

## New: long footage to shorts

Drop in hours of podcasts, interviews or talks and get finished vertical shorts: every clip one complete thought,
picked by Claude from a word-timed transcript and voice measurements, cut between words, face kept in frame, captioned
and checked for Reels and Shorts. Tell it what you want in one line ("10 clips of 30 to 45 seconds about pricing").
Runs on your own computer, no credits. See [docs/LONG_FOOTAGE.md](docs/LONG_FOOTAGE.md).

---

## Long footage to shorts: how to use it

Turn hours of podcasts, interviews, webinars or talks into finished vertical shorts (TikTok, Reels, YouTube Shorts).
Runs on your own computer: no API keys, no credits. Full manual: [docs/LONG_FOOTAGE.md](docs/LONG_FOOTAGE.md).

**Install once**

```bash
pip install -r requirements-checks.txt
```

```bash
./get_models.sh
```

**Option A: ask Claude Code (easiest).** Open Claude Code in this folder and say what you want, for example:

> Make 10 shorts of 30 to 45 seconds about pricing from the videos in ~/Footage/podcast, only the guest, tight.

Claude transcribes the footage, reads every candidate with its word times and voice measurements, picks the best
complete thought for each clip, cuts between words, renders, checks each clip and shows you a review page. Ask for
changes in plain words ("start clip 4 at 'The real problem is'").

**Option B: run it yourself, four commands**

1. Transcribe everything once (cached, so you can stop and add files later):

```bash
python3 longclips.py scan ~/Footage/podcast --work work/podcast --language en
```

2. Make a longlist from a one-line brief (how many, how long, about what):

```bash
python3 longclips.py find --work work/podcast --brief "10 clips of 30 to 45 seconds about pricing"
```

3. Read `work/podcast/candidates.md` and record each clip you want, using the times shown in [brackets]. The tool
snaps to word boundaries and prints the exact first and last words:

```bash
python3 longclips.py pick --work work/podcast --source episode_12 --start 1832.4 --end 1871.0 --title "Why we doubled our price"
```

4. Render, then review in your browser (keep, drop, move a cut, change a title; Save, then render again and only the
changed clips are redone):

```bash
python3 longclips.py render --work work/podcast --formats 9x16,1x1
```

```bash
python3 longclips.py review --work work/podcast --serve
```

Footage that already has subtitles or on-screen text is detected automatically: no second layer of captions, and the
whole frame is kept so no text is cut in half. Override with `--layout crop|fit` and `--captions on|off`.

**What you get per clip:** 1080x1920 at 30 fps with the crop following whoever is talking, the hook title for the
first two seconds, word-by-word captions (fillers removed), loudness at -14 LUFS, a cover image, optional square and
4:5 versions, a `.txt` with title, text and source time code, and a check line: `cut OK` means the clip opens and
closes on the planned words, `PASS` means it meets the platform's delivery rules. Cuts start on the breath before the
first word and end once the last word has died away. Add `--pace tight` (or "tight" in the brief) to cut pauses and
"um"s. All options: [docs/LONG_FOOTAGE.md](docs/LONG_FOOTAGE.md).

---

## New: faces you believe, scenes that hold together

Every film now gets a real-skin restore from one locked face per actor, and an automatic continuity check at every cut that reads the background (people, buses, cars, bikes) and flags anything that jumps, vanishes or moves the wrong way. See [what's new](docs/UPDATES.md).


---

## Real examples

These frames and clips were made with this workflow for a music video, and each one passed review before it went into
the cut.

### Start frames

| | | |
|---|---|---|
| ![Golden hour tassels](docs/examples/frame_C75.jpg) | ![Smoke through bare bulbs](docs/examples/frame_C78.jpg) | ![Squid grill under a single bulb](docs/examples/frame_C85.jpg) |
| **Golden hour, close on colorful tassels and pompoms hanging.** Start frame, reviewer PASS. Video motion: the tassels swing as the tuk-tuk rolls gently, the flare pulses; camera fixed to the tuk-tuk. Remade without people or signs. | **Night, smoke rising through a string of bare light bulbs.** Start frame, reviewer PASS. Video motion: smoke rises up through the bulbs; static camera. Remade without people or signs. | **Night, grilled squid and skewers on a hot grill under a single bulb.** Start frame, reviewer PASS. Video motion: smoke rises in curls under the bulb, the grill glows; static camera. Background signs blank. |
| ![Canal-side walkway](docs/examples/frame_C45.jpg) | ![Long-tail boat propeller](docs/examples/frame_C46.jpg) | ![Banyan tree with ribbons](docs/examples/frame_C48.jpg) |
| **Day, a narrow canal-side walkway lined with potted plants.** Start frame, reviewer PASS. Video motion: hyperlapse forward along the walkway, plants and house fronts streaming past on both sides; the walkway stays continuous. No people or signs. | **Day, extreme close-up of a long-tail boat propeller churning.** Start frame, reviewer PASS. Video motion: the propeller spins and throws sparkling spray; the camera holds steady beside it. Remade without people or signs. | **Day, an old banyan tree wrapped with colorful ribbons.** Start frame, reviewer PASS. Video motion: the ribbons flutter in the wind, leaves sway; static camera. No people or text. |

### Video clips

| | | |
|---|---|---|
| [![Tassels clip](docs/examples/clip_C75.gif)](docs/examples/clip_C75.mp4) | [![Neon puddle clip](docs/examples/clip_C88.gif)](docs/examples/clip_C88.mp4) | [![One-way avenue clip](docs/examples/clip_C01.gif)](docs/examples/clip_C01.mp4) |
| **Golden hour tassels.** The tassels swing as the tuk-tuk rolls, the flare pulses; camera fixed to the tuk-tuk. Veo 720p, reviewer PASS. | **Night, camera pointing down at a puddle reflecting pink and blue neon.** Rain drops hit the puddle, rings spreading and colors rippling; static close camera. Remade without people or signs, reviewer PASS. | **Tuk-tuk point of view, one-way avenue (re-roll).** Re-rolled after review so all traffic moves one way, then trimmed to 2.5 s before the street starts to change. Veo 720p, reviewer PASS. |
| [![Clouds over towers clip](docs/examples/clip_C13.gif)](docs/examples/clip_C13.mp4) | [![Tuk-tuk row clip](docs/examples/clip_C22.gif)](docs/examples/clip_C22.mp4) | [![Park lake drone clip](docs/examples/clip_C23.gif)](docs/examples/clip_C23.mp4) |
| **Clouds racing over the towers.** A clean time-lapse. Veo 720p, reviewer PASS. | **A row of tuk-tuks in neon, one pulls out.** The first 1.0 s was trimmed because a second tuk-tuk merged into it. Veo 720p, reviewer PASS (marginal). | **Drone over a park lake with towers behind.** A clean slow push. Veo 720p, reviewer PASS. |

Click a clip to open the full-quality MP4. Each one started as an approved start frame, went through several takes,
the clip check and a human review, exactly as described below.

---

## Contents
1. [Real examples](#real-examples)
2. [How it works](#how-it-works)
3. [Install](#install)
4. [Your first project](#your-first-project)
5. [Step by step](#step-by-step)
6. [What it costs](#what-it-costs)
7. [The script format](#the-script-format)
8. [The extra tools](#the-extra-tools)
9. [Realism checks and finishing](#realism-checks-and-finishing)
10. [Folder layout](#folder-layout)
11. [Troubleshooting](#troubleshooting)
12. [Long footage to shorts: how to use it](#long-footage-to-shorts-how-to-use-it)
13. [Credits and third-party software](#credits-and-third-party-software)

---

## How it works

```mermaid
flowchart LR
    A[Script<br/>beats.json] --> B{Script check}
    B -->|approve| C[Blocking<br/>who walks where]
    C -->|approve| D[Start frames<br/>one sample first]
    D -->|approve each| E[Video takes<br/>4 drafts per shot]
    E --> F{Clip check<br/>PASS / REVIEW / FAIL}
    F -->|pick one per shot| G[Narrator samples<br/>pick by ear]
    G --> H[Narration + score]
    H --> I[Draft film]
    I -->|approve| J[Finals 720p or 1080p]
    J --> K[Final film]
    D -.->|changes + note| D
    E -.->|changes + note| E
```

| Gate | What you look at | What it protects |
|---|---|---|
| Script | brief, signed promise, three concepts, the shot table, the script check | Nothing is generated from a script nobody agreed to |
| Blocking | a top-view drawing per shot | People walking through tables, actors out of frame |
| Frames | one still per shot, one sample before the batch | Paying for 20 frames from a prompt that is wrong |
| Clips | several takes per shot with defect flags | Pop-ins, morphing, traffic driving through itself |
| Voice | a short sample of each narrator | A voice that sounds wrong once the whole film is read |
| Draft film | the full cut at 480p with narration and score | Paying for finals before the edit works |

---

## Install

You need a Mac or Linux computer (Windows works through WSL), Python 3.10 or newer, and two accounts:

| Service | Used for | Where to get the key |
|---|---|---|
| [kie.ai](https://kie.ai) | start frames (Nano Banana Pro), video takes (Seedance 2.5), music (Suno) | kie.ai, API Key page. Top up a few dollars first. |
| [ElevenLabs](https://elevenlabs.io) (optional) | narration | Settings, API Keys. Permissions: Text to Speech, Voices read |

```bash
git clone https://github.com/giovannibrees/ai-studio-kit.git
```

```bash
cd ai-studio-kit && ./install.sh
```

The installer adds ffmpeg, creates a Python environment, installs the packages, and then asks for your details:

```text
AI Video Studio setup. Keys are stored only in .env on this computer (never in git).

Your name (shown on review pages and approvals): Sam Rivera
Your studio or company name [optional, Enter to skip]: Northlight Films
  Images, video and music run on kie.ai. Get a key at https://kie.ai/api-key (top up a few dollars first).
kie.ai API key: ••••••••••••
  Narration runs on ElevenLabs. Permissions needed: Text to Speech, Voices read. Skip it if your films have no voice.
ElevenLabs API key [optional, Enter to skip]: ••••••••••••

Saved .env (readable only by you).
  kie.ai: OK, balance 4120 credits ($20.60)
  ElevenLabs: OK

Welcome, Sam Rivera. Next: python3 studio.py new my-first-film --from examples/first-pour
```

Your keys stay in `.env` on your own computer. That file is in `.gitignore` and is never uploaded. Run
`python3 studio.py setup` again at any time to change your name or keys.

---

## Your first project

The repo includes a complete example script: *The First Pour*, a 41-second brand film for Cafe Aurora, with
characters, a floor plan of the café and blocking for every shot. Start from it to see how a finished script looks:

```bash
source .venv/bin/activate
```

```bash
python3 studio.py new first-pour --from examples/first-pour
```

```bash
python3 studio.py review first-pour
```

Open http://localhost:8765 to read the script and the blocking. Checking a script and drawing the blocking are free;
credits are only spent from the frames step on, and every paid command shows its cost first.

---

## Step by step

### 1. Write the script

Start from a template or the example:

```bash
python3 studio.py new my-ad --format ugc_ad
```

Formats: `brand_film`, `ugc_ad`, `music_video`. Open `projects/my-ad/beats.json` and fill it in. The writing guide is
[docs/SCRIPTS.md](docs/SCRIPTS.md): hooks, arcs per format, narration speed, and what video models draw badly.
Every shot row answers seven questions: subject, what it does, scene, framing, camera move, why it is there, and its
role in the story.

Then check it:

```bash
python3 studio.py check my-ad
```

The check fails anything that would break in production or in review, before a single credit is spent:

![Script check output](docs/img/term_script_check.png)

It also checks every prompt the kit will build from your rows. Crowds, signs, menus, number plates, two-way traffic and
object physics are blocked, because the models get them wrong:

![Prompt check output](docs/img/term_prompt_lint.png)

On the review page the script, the signed promise, the three concepts and the shot table sit together, with
**Approve** and **Ask for changes** buttons:


### 2. Plan who stands and walks where (blocking)

Video models move people in odd ways: they walk through furniture, swap places, or vanish at the edge of the frame.
So before any picture exists, you draw the room once and place the camera and the people for each shot:

```json
"sets": {"cafe": {"size": [9, 6], "items": [
  {"name": "window", "x": 0, "y": 0, "w": 9, "d": 0.15, "kind": "window"},
  {"name": "counter", "x": 1, "y": 1.2, "w": 3.6, "d": 0.8},
  {"name": "table 2", "x": 7.2, "y": 3.2, "w": 1.0, "d": 1.0},
  {"name": "door", "x": 8.85, "y": 4.6, "w": 0.15, "d": 1.0, "kind": "door"}]}}
```

```json
"blocking": {"set": "cafe",
  "camera": {"x": 2.0, "y": 5.6, "aim": [8.0, 4.6], "pan_to": [3.8, 2.2], "lens": 28, "move": "pan"},
  "people": [{"name": "Tom", "from": [8.6, 5.1], "via": [[7.0, 4.8], [5.0, 3.4]], "to": [3.8, 2.6]},
             {"name": "Lena", "at": [2.8, 2.4], "facing": [3.8, 2.6]}]}
```

```bash
python3 studio.py blocking my-ad
```

Each shot becomes a top-view drawing: the camera and what it sees (yellow, blue for the end of a pan), every person,
and the footsteps of anyone who walks.

| A walk along the counter | A pan that follows Tom from the door |
|---|---|
| ![Blocking s04](docs/img/blocking_s04.png) | ![Blocking s06](docs/img/blocking_s06_pan.png) |

The check catches mistakes before they cost anything. Here Tom's path goes straight through a table, two people walk at
once, and the camera does not see either of them:

| The drawing | The check |
|---|---|
| ![Blocking with a mistake](docs/img/blocking_fail.png) | ![Blocking check output](docs/img/term_blocking.png) |

All shots side by side, for the review page:

![Blocking sheet](docs/img/blocking_sheet.png)

The blocking also goes into the frame prompts in plain words, worked out from the camera geometry
("Positions: Tom in the center of the frame, in the background; Lena on the left of the frame, in the foreground").

### 3. Start frames

```bash
python3 studio.py frames my-ad
```

The kit builds one prompt per shot from the row, the character looks, the blocking and your style line, checks it,
and shows the cost first. With more than three frames to make, it generates **one sample** and stops until you
approve it:

![Frames command](docs/img/term_frames.png)

Approve each frame, or write what should change. The note is added to the next prompt for that frame, the old version
is kept in `frames/old/`, and the page shows the version number:

![Real frames on the review page](docs/img/review_frames.jpg)

What sending a frame back looks like in practice. Both first versions had writing in them (a number plate, shop signs,
neon), which video models turn into garbled letters. The note asked for a remake without people or signs:

![Frames sent back and their approved remakes](docs/img/frame_before_after.jpg)

The first approved frame of each character is passed as a reference to every later frame with that character, so faces
and clothes stay the same across shots.

### 4. Video takes

```bash
python3 studio.py takes my-ad
```

Four 480p draft takes per approved frame (set the number with `--n`). Every take goes through the clip check, which
measures motion frame by frame and flags pop-ins, morphing, opposite motion streams, sudden jumps and garbled text:

![Takes command](docs/img/term_takes.png)

Each flagged take gets a frame strip with the bad moments marked in red, so you know exactly where to look.
Two real catches:

**A smoke cloud that balloons out of nothing** (flagged as a pop-in at 1.0 s; the clean part starts at 1.25 s):

![Clip check: smoke pop-in](docs/img/qa_smoke_popin.jpg)

**The road changing under the camera**: an overpass appears and the street swaps at 2.8 s, a take that is unusable
(FAIL, no clean range). This shot was re-rolled until all traffic moved one way:

![Clip check: road changes mid-take](docs/img/qa_road_change.jpg)

On the review page you watch every take at full speed, click the best one and approve it. Here the smoke shot has three
takes: two with the smoke pop-in (REVIEW) and one clean take (PASS), which the reviewer picks:

![Real takes on the review page](docs/img/review_clips.jpg)

From an approved frame to the approved clip:

| Start frame | Approved clip |
|---|---|
| ![Neon puddle frame](docs/examples/frame_C88.jpg) | [![Neon puddle clip](docs/examples/clip_C88.gif)](docs/examples/clip_C88.mp4) |
| ![Tassels frame](docs/examples/frame_C75.jpg) | [![Tassels clip](docs/examples/clip_C75.gif)](docs/examples/clip_C75.mp4) |

The check flags; a person decides. It flagged the swinging tassels as a direction reversal and the rain rings as
crossing motion. The reviewer watched both at full speed, saw natural motion, and passed them.

Pending shots sit at the top; approved shots collapse to the chosen take. The checklist for reviewers is
[docs/REVIEW_CHECKLIST.md](docs/REVIEW_CHECKLIST.md): the clip check catches about two thirds of the defects people
reject, so a human look is still part of the job.

### 5. Narrator and score

```bash
python3 studio.py voices my-ad
```

Every candidate narrator reads the first lines of your script. Listen and pick by ear: a label like "British" or
"American" is not proof of how a voice sounds. Then:

```bash
python3 studio.py vo my-ad
```

```bash
python3 studio.py music my-ad
```

The narration is recorded one file per shot, so each line lands on its own picture and a bad line is redone alone.
Brand names that a voice reads wrongly go in `"pronounce": {"AcmeHQ": "Acme H Q"}`. The score comes in two takes;
pick one.


### 6. Draft film, then finals

```bash
python3 studio.py cut my-ad
```

The draft film puts the chosen takes in order, trims each to its row length (starting at the clean range the clip check
found), lays each narration line on its shot, ducks the score under the voice, adds the end card and the letterbox, and
applies the look grade once over the whole film.

Only after you approve the draft film:

```bash
python3 studio.py final my-ad
```

renders the same chosen takes again at 720p (or `--res 1080p`), from their draft task ids so the motion stays the same,
and cuts the final film into `projects/my-ad/cut/final.mp4`.

At any moment:

```bash
python3 studio.py status my-ad
```


### Sharing the review page

The review page runs on your computer. To show it to a client, export a read-only copy and upload the folder anywhere
(a shared drive, any static host):

```bash
python3 studio.py review my-ad --export share/my-ad
```

---

## What it costs

Prices on kie.ai (November 2026, 200 credits = $1). The kit prints the estimate before every paid step and stops when
your balance does not cover it plus 10%.

| Item | Model | Price |
|---|---|---|
| Start frame, 2K | Nano Banana Pro | 18 credits ($0.09) |
| Video draft, 480p | Seedance 2.5 | 28 credits per second ($0.14/s) |
| Video final, 720p | Seedance 2.5 | 63 credits per second |
| Video final, 1080p | Seedance 2.5 | 158 credits per second |
| Music, two takes | Suno V4.5+ | about 12 credits |
| Narration | ElevenLabs | from your own ElevenLabs plan, about $0.08 per 1,000 characters |

Rough totals, counted from the templates (generated seconds include the margin each take needs, and retakes come on top):
the 18-second UGC template asks for about 22 generated seconds per round, so four 480p draft takes are about $12.30, its
start frames about $0.40 and 1080p finals about $17; with one round of retakes expect $35 to $45. A 60-second brand film
with 4 draft takes per shot and 1080p finals is about $90 to $130. `plan_check.py` and each command print the estimate
before anything is spent.

Three rules keep the spend in check (`ledger.py`):
- **Sample before batch**: more than three items in a step means one sample first, and the batch only after you approve it.
- **Three rounds per shot**: after three rounds a shot is redesigned in the script, not retried again.
- **Reserve**: nothing is submitted when the balance does not cover the estimate plus 10%.

For music videos, `plan_check.py` does the arithmetic before you write a single row: how many cuts the song asks for,
how many unique clips that needs, the expected retakes, and the total against your balance and budget:

![Plan check](docs/img/term_plan_check.png)

---

## The script format

`beats.json`, one file per project. The full guide is [docs/SCRIPTS.md](docs/SCRIPTS.md); the example is
[examples/first-pour/beats.json](examples/first-pour/beats.json).

```json
{
  "title": "Cafe Aurora: The First Pour",
  "format": "brand_film",
  "brief": "For people who start early. Feeling: ... Fact: ... 45 s, 2.39:1, calm narrator.",
  "promise": {"text": "One person, one café, one morning. Every shot moves. No text in shot.", "signed": "Client name, date"},
  "looks": {"Lena": "a woman in her early thirties, fair skin with light freckles, dark blond hair in a low bun, rust linen apron"},
  "style": "Cinematic film still, 35 mm anamorphic lens, soft motivated light, gentle film grain, photoreal, 16:9.",
  "aspect": "2.39:1",
  "pronounce": {"AcmeHQ": "Acme H Q"},
  "music": {"style": "warm solo piano and soft strings, slow, hopeful, 72 bpm", "title": "First Pour"},
  "concepts": [{"title": "...", "logline": "...", "hook": "...", "image": "...", "fit": "..."}],
  "chosen": "The First Pour",
  "sets": {"cafe": {"size": [9, 6], "items": []}},
  "rows": [
    {"id": "s02", "seconds": 5, "role": "setup",
     "subject": "Lena", "subject_motion": "ties her apron and breathes in",
     "scene": "the café behind the counter, one pendant lamp on", "framing": "medium close-up, three quarter",
     "camera": "slow push-in", "intent": "this hour is hers",
     "vo": "Lena likes it that way. One lamp, one apron, one deep breath.",
     "blocking": {"set": "cafe", "camera": {"x": 2.6, "y": 4.4, "aim": [2.6, 2.4], "lens": 50, "move": "push-in"},
                  "people": [{"name": "Lena", "at": [2.6, 2.4], "facing": [2.6, 4.4]}]}},
    {"id": "s08", "seconds": 6, "role": "brand", "subject": "the end card", "subject_motion": "holds",
     "scene": "black", "framing": "full frame", "camera": "locked-off", "intent": "brand",
     "vo": "Cafe Aurora. The first pour is yours.",
     "card": {"title": "Cafe Aurora", "line": "The first pour is yours."}}
  ]
}
```

Tips that save the most money:
- Describe every character's age, hair, skin tone and outfit in `looks`. Vague looks drift between shots.
- One subject, one action, one camera move per row.
- No crowds, signs or writing in any scene. Add text in the edit with `onscreen_text`, never in the picture.
- Magic the model can draw itself (light, steam, weather, water); brand logos only on the end card.

---

## The extra tools

`studio.py` runs these for you, and each one also works on its own.

| Tool | What it does |
|---|---|
| `script_check.py` | Fails scripts with missing fields, two camera moves, crowds or writing in a scene, incomplete lines, banned phrases; warns on narration speed and repeated words |
| `prompt_lint.py` | Blocks prompts that ask for what video models do badly; allows the same words when negated ("no people") |
| `blocking.py` | Top-view drawings per shot with camera cone, paths and collision checks; turns the plan into prompt words |
| `clip_qa.py` | Measures every take for pop-ins, morphing, crossing motion, reversals, jumps, text and people; writes a frame strip |
| `look.py` | One look per project: palette, lens, hero stills per light state, drift check across a batch, one final grade |
| `audiomap.py` | Song map for music videos: tempo, bars, energy, sections, drops, and how often to cut in each part |
| `plan_check.py` | Cuts vs unique clips vs retakes vs credits, before generating anything |
| `diversity.py` | Finds look-alike neighbors and flat stretches in a music-video cut and swaps them |
| `ledger.py` | Estimates, real spend, reject rates per model, decisions; enforces the spending rules |

The song map for a music video, made from the audio itself:

```bash
python3 audiomap.py song.mp3 projects/night-city/audiomap.json --png projects/night-city/audiomap.png
```

![Song map](docs/img/audiomap.png)

Quiet intros and breaks get long shots (every 4 bars), builds get a cut every 2 bars, drops a cut on every bar, and the
strongest shots go on the drops.

A shared look for a project (`look.json`, created with `python3 look.py new projects/my-ad`): every frame prompt then
starts with the palette, lens and film stock, the approved hero still goes in as reference image 1, and the grade runs
once over the finished film.

---

## Realism checks and finishing

Added 26 November 2026. These tools came out of a film with two recurring actors and a product, where the usual failures
were a drifting face, an extra person walking into a take, a set that changed between shots and footage that looked too
clean. The method behind them is in [`docs/REALISM.md`](docs/REALISM.md). They are optional and run on their own.

One-time install (about 280 MB of models, all Apache 2.0 or MIT):

```bash
pip install -r requirements-checks.txt
```

```bash
./get_models.sh
```

| Tool | What it does |
|---|---|
| `frame_check.py` | Start frames, before any video credit: people count, every face matched to your actors' real photos, one cup per person, no readable text |
| `peoplecheck.py` | Takes: fails a clip in which an extra person appears at any point |
| `idcheck.py` | Takes: how far the face drifts from the first frame (or a reference photo) across the clip |
| `lipcheck.py` | Talking takes: mouth movement against the speech, and mouth movement while nobody speaks |
| `align_voice.py` | Puts one fixed narrator or character voice on a talking take, word by word, so the voice and accent never change between shots |
| `cutout.py` | Cuts a person out of an approved frame, to place them on one fixed background plate per set |
| `lens_caption.py` | Draws a caption as light on a lens or screen, readable on bright backgrounds; the image model never writes text |
| `finish.py` | The finishing pass on the final cut: slight blur against AI sharpness, soft film curve, lower saturation, vignette, moving grain. Keeps the soundtrack. A style choice, not a fix for a bad take |

Check a start frame against your actors (one folder per actor with real photos, for example `projects/my-ad/actors/Alex/front.png`):

```bash
python3 frame_check.py projects/my-ad/frames/s02.png --people 1 --actors projects/my-ad/actors --cups 1
```

Check takes of a one-person shot for an extra person and for face drift:

```bash
python3 peoplecheck.py 1 projects/my-ad/takes/s02_*.mp4
```

```bash
python3 idcheck.py projects/my-ad/takes/s02_a.mp4
```

An `idcheck.py` minimum below 0.36 means the face may have become someone else; side views score low even when correct,
and `UNKNOWN` means the face was not measurable, so look at the take. The free delivery tests run with
`python3 tests/test_delivery.py` (synthetic clips, no credits). Finish the approved cut:

```bash
python3 finish.py projects/my-ad/cut/final.mp4 projects/my-ad/cut/final_finished.mp4
```

The checks count and measure. They do not judge physics, continuity or acting, so a person still watches every take.

Delivery size comes from `beats.json`: `"aspect": "9:16"` or `"1:1"` next to the 16:9 default, or an explicit
`"delivery": {"width": 1080, "height": 1920, "fps": 30}`. The draft film is cut at two thirds of that size, finals at full
size (1080p by default). A take shorter than its row, or a narration line longer than its row, stops the cut with a list
of what to fix (set `"vo_overlap": true` on a row for an intended overlap).

---

## Folder layout

```text
ai-studio-kit/
├── studio.py             the command line: setup, new, check, blocking, review, frames, takes, voices, vo, music, cut, final, status
├── review_server.py      the review page (review_page.html) and the static export
├── cut.py                the edit: takes, narration, ducked score, end card, letterbox, grade
├── kie.py  voice.py      the kie.ai and ElevenLabs clients
├── *.py                  the checks and tools listed above
├── templates/            beats_brand_film.json, beats_ugc_ad.json, beats_music_video.json, plan.json
├── examples/first-pour/  the example film script with blocking
├── docs/                 SCRIPTS.md, REVIEW_CHECKLIST.md, images
└── projects/<name>/      your films (not in git)
    ├── beats.json        the script
    ├── approvals.json    every decision: who, when, approved or changes, the note
    ├── ledger.jsonl      estimates, spend, outcomes
    ├── blocking/         top-view drawings
    ├── frames/           start frames, their prompts, older versions in old/
    ├── takes/<shot>/     t1.mp4 ... with .qa.json and .qa.jpg per take
    ├── vo/               samples/ and lines/
    ├── music/            score takes
    ├── finals/           final-resolution takes
    └── cut/              draft.mp4 and final.mp4
```

### Working with Claude Code

The repo includes a `CLAUDE.md` with the same gates and rules, so you can ask Claude Code to draft a script, fix a
failing check or set up the blocking, while the approvals stay with you.

---

## Troubleshooting

| Problem | Fix |
|---|---|
| `WAITING: the script is not approved yet` | Open the review page and approve the step it names |
| `STOPPED: ... without an approved sample` | Approve the one sample on the review page, then run the command again |
| `STOPPED: balance ... < estimate` | Top up kie.ai, or make fewer shots or takes (`--n 2`) |
| `BLOCKED by prompt check` | Rewrite the row: remove the crowd, sign or physics it names, or negate it ("no people") |
| `kie.ai: could not read the balance` | Check the key with `python3 studio.py setup`; new keys can take a minute |
| A take keeps failing the clip check | After three rounds, change the shot in the script: simpler action, closer framing |
| A narration line sounds wrong | Rephrase it in `beats.json` and run `studio.py vo` again |
| The browser does not play a take | The page streams from your computer; reload, or open the mp4 from `projects/<name>/takes/` |
| ffmpeg not found | macOS: `brew install ffmpeg`. Linux: `sudo apt-get install ffmpeg` |

Questions: open an issue in this repository.

---

## Credits and third-party software

The kit includes [ffmpeg-skill](https://github.com/kajisho5/ffmpeg-skill) by kajisho5, unchanged, under its MIT
license (`.claude/skills/ffmpeg-skill/`). Claude Code uses it for local video editing, and `longclips.py` uses its
checks on every short. Our own license does not cover it. The full list of third-party parts and their licenses is in
[THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).

---

## License

Copyright (c) 2026 Giovanni Brees.

You may use, copy and change this kit for free, for yourself and for your business, including paid video work for your
clients. You may not sell the kit itself, alone or bundled, in its original or a changed form (copies, access, a paid
hosted service, or a course or toolkit made mainly of it). The videos you make are yours. Full terms: [LICENSE](LICENSE).
Third-party parts keep their own licenses (see [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md)).
