# Long footage to shorts (`longclips.py`)

Turn hours of talking footage (podcasts, interviews, webinars, streams, talks) into finished vertical shorts for
TikTok, Reels and YouTube Shorts. Each short is one complete thought, starts on a strong line, ends on a finished
sentence, keeps the speaker's face in frame, has big captions, and passes the platform delivery checks.

Everything runs on your own computer. No cloud, no API keys, no credits.

## What makes the clips good

Most clip tools cut a fixed 30 seconds around a keyword. This one works the way an editor does:

1. **It reads everything.** Every hour is transcribed once, word by word, with the time of each word.
2. **It knows who is speaking.** Each sentence gets a speaker label (S1 is whoever talks most, usually the guest). A clip
   never ends on the other person's next question, and the brief can ask for one speaker only ("only the guest").
3. **It listens to the voice.** For every possible clip it measures the speaking pace, dead air, filler words and how
   lively the voice is.
4. **It makes a longlist that covers the footage.** Clips start on a real sentence start and end on a finished one,
   match your brief, and are spread across files and topics, so ten clips never tell the same story ten times.
5. **Claude picks the final clips.** Claude reads the longlist with the word times, chooses the best stretch of each
   candidate, writes a hook title, and records each pick.
6. **Every cut is clean.** In points land on a sentence start, out points on a finished sentence. At render time the
   cut moves to the breath before the first word and to where the last word has died away, measured on the audio,
   and onto a picture cut when one is within half a second, so no stray frames of the neighbouring shot remain.
7. **The frame follows whoever is talking.** The crop watches every face's mouth and stays on the person speaking,
   holds at least 1.5 seconds before switching, cuts to the new speaker the way an editor would, and frames both
   people when they fit. Small picture-in-picture boxes are ignored.
8. **It looks like a finished short.** The hook title shows for the first two seconds, captions highlight each word
   as it is spoken (fillers removed), a cover image is saved with eyes open and mouth at rest, and loudness is set to
   -14 LUFS. Footage that already shows subtitles or text keeps the whole frame and gets no second layer of captions.
9. **Every clip is checked.** The finished short is transcribed again and must open and close on the planned words,
   and it runs through the vendored ffmpeg-skill delivery check for your platform (Reels, Shorts or TikTok).

## Install (once)

```bash
pip install -r requirements-checks.txt
```

```bash
./get_models.sh
```

Optional, for podcasts with two or more speakers (better at telling similar voices apart; installs PyTorch, about 1 GB):

```bash
pip install resemblyzer
```

You also need FFmpeg 6.1 or newer (macOS: `brew install ffmpeg`, Linux: `sudo apt-get install ffmpeg`).

## The easy way: ask Claude Code

Open Claude Code in this folder and write what you want, for example:

> Make 10 shorts of 30 to 45 seconds about pricing and hiring from the videos in ~/Footage/podcast. Strong hooks,
> no clips that start mid-sentence.

Claude runs the steps below, reads the longlist, picks and titles the clips, renders them and shows you the review
page. Say which ones to drop or trim ("make 4 start at 'The real problem is'") and Claude fixes them.

The brief understands:
- **How many:** "10 clips", "5 shorts"
- **How long:** "30 to 45 seconds", "about 20 seconds", "60 s"
- **What about:** everything after "about" ("about pricing and AI agents") ranks clips that talk about it higher
- **Who:** "only the guest" (the person who talks most) or "only S2"
- **Pace:** "tight" cuts um, uh and pauses longer than 0.6 seconds as quick jump cuts; without it the clip plays as spoken

## The steps by hand

```bash
python3 longclips.py scan ~/Footage/podcast --work work/podcast --language en
```
Transcribes every video in the folder once. Results are cached in `work/podcast/transcripts/`, so you can stop and
start again, or add new files later; only new files are transcribed. On a laptop CPU the `small` model runs about 6
times faster than real time (20 hours of footage is roughly 3 to 4 hours). Use `--model medium` or `large-v3` for
better accuracy on a GPU.

```bash
python3 longclips.py find --work work/podcast --brief "10 clips of 30 to 45 seconds about pricing"
```
Writes `work/podcast/candidates.md`: a longlist (three candidates per clip you asked for), each with its voice
measurements, its hook and the transcript with times in [brackets].

```bash
python3 longclips.py pick --work work/podcast --source episode_12 --start 1832.4 --end 1871.0 --title "Why we doubled our price"
```
Records one final clip. Use the times from the longlist; the tool snaps them to words and prints the first and last
words so you can see exactly what the clip will say. Run it once per clip. `--clear` empties the list.

```bash
python3 longclips.py render --work work/podcast
```
Renders every pick to `work/podcast/clips/`: 1080x1920, the crop following whoever is talking, the hook title for two
seconds, word-by-word captions, -14 LUFS, a `_cover.jpg`, and a `.txt` with the title, the text and the source time
code. Options:

| Option | What it does |
|---|---|
| `--pace tight` | cut um, uh and pauses over 0.6 s (default: from the brief, else natural) |
| `--formats 9x16,1x1,4x5` | make square and 4:5 feed versions in the same pass |
| `--platform shorts` | delivery check for Shorts, Reels (default) or TikTok; warns when a clip is longer than the platform allows |
| `--caption-style block` | plain captions instead of the word highlight |
| `--layout crop` or `fit`, `--captions on` or `off` | override the automatic choice for footage with text on screen |
| `--no-title-card` | no hook title on top |
| `--keep-bounds` | use the in and out points exactly as picked, no breath or picture-cut adjustment |
| `--force` | render again even when nothing changed (normally only new or changed picks render) |

```bash
python3 longclips.py review --work work/podcast --serve
```
Opens a review page at http://127.0.0.1:8765/review.html: every clip with its cover, title, length and check results,
and buttons to keep or drop it, move the in or out point by one or two seconds, or change the title. **Save** writes
your decisions straight into the pick list; run `render` again and only the changed clips are made again. Without
`--serve`, the page downloads `decisions.json` instead, which `python3 longclips.py apply --work work/podcast decisions.json`
reads.

## Tips

- Audio-only files (podcasts without video) work too: the clip gets captions on a dark card.
- Footage that is already vertical is scaled and padded, never cropped.
- Footage that already shows subtitles or other text (a finished film, a webinar with slides) is detected
  automatically: the render then adds no captions of its own and keeps the whole frame on a blurred background, so no
  text appears twice or gets cut in half. Raw talking footage gets the face-following crop and our captions. Override
  with `--layout crop|fit` and `--captions on|off`.
- For a series, keep one `--work` folder per show; the cache makes reruns fast.

## Credits

The delivery checks use [ffmpeg-skill](https://github.com/kajisho5/ffmpeg-skill) by kajisho5 (MIT), included in
`.claude/skills/ffmpeg-skill/`. See [THIRD_PARTY_NOTICES.md](../THIRD_PARTY_NOTICES.md).
