# Long footage to shorts (`longclips.py`)

Turn hours of talking footage (podcasts, interviews, webinars, streams, talks) into finished vertical shorts for
TikTok, Reels and YouTube Shorts. Each short is one complete thought, starts on a strong line, ends on a finished
sentence, keeps the speaker's face in frame, has big captions, and passes the platform delivery checks.

Everything runs on your own computer. No cloud, no API keys, no credits.

## What makes the clips good

Most clip tools cut a fixed 30 seconds around a keyword. This one works the way an editor does:

1. **It reads everything.** Every hour is transcribed once, word by word, with the time of each word.
2. **It listens to the voice.** For every possible clip it measures the speaking pace, dead air, filler words ("um",
   "uh") and how lively the voice is.
3. **It makes a longlist.** It ranks clips that start on a real sentence start (never mid-thought), end on a finished
   sentence (never on a question, which is usually the other person speaking next), and match your brief.
4. **Claude picks the final clips.** Claude reads the longlist with the word times, chooses the best stretch of each
   candidate (often shorter or longer than the machine's guess), writes a hook title, and records each pick.
5. **Every cut lands between words.** In and out points snap to word boundaries. An out point runs on to the end of the
   sentence when that is close, so a clip never ends on "That's step" when the speaker said "That's step one."
6. **Every finished clip is checked.** The rendered short is transcribed again and must open and close on the planned
   words, then it runs through the vendored ffmpeg-skill check (resolution, frame rate, loudness, codec) for Reels.

## Install (once)

```bash
pip install -r requirements-checks.txt
```

```bash
./get_models.sh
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
Renders every pick to `work/podcast/clips/`: 1080x1920, 30 fps, the speaker's face kept in frame (the crop follows the
largest face smoothly and jumps only on a real speaker change), captions three words at a time with fillers removed,
loudness at -14 LUFS, plus a `.txt` with the title, the full text and the source time code. Add `--center` for a plain
centre crop, `--candidates --top 10` to render the machine's top ten without picking.

```bash
python3 longclips.py review --work work/podcast
```
Writes `work/podcast/review.html`: every clip side by side with its title, source, length and check results.

## Tips

- One speaker per clip works best. If a clip ends with the host's next question, pick an earlier out point.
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
