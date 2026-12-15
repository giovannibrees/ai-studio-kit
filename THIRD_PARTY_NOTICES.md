# Third-party software and credits

AI Video Studio Kit includes or uses the following third-party work. Each keeps its own license, and the kit's
[LICENSE](LICENSE) does not change those terms.

## Included in this repository

### ffmpeg-skill
- **What:** an Agent Skill and 41 FFmpeg editing tools with built-in output checks (cut, join, reframe, captions,
  silence removal, loudness, platform delivery checks).
- **Author:** kajisho5, https://github.com/kajisho5/ffmpeg-skill
- **Version:** commit 041d3f3, copied 15 Dec 2026, unchanged.
- **License:** MIT. The full license text is in [.claude/skills/ffmpeg-skill/LICENSE](.claude/skills/ffmpeg-skill/LICENSE).
- **Where:** `.claude/skills/ffmpeg-skill/`. Claude Code loads it as a skill. `longclips.py` calls its `check.py` to
  verify every short against the platform's delivery rules.
- **What we changed:** nothing. We left out its demos, benchmarks, tests, website, brand assets, MCP server and npm
  installer. Details in `.claude/skills/ffmpeg-skill/UPSTREAM.md`.

Thank you to kajisho5 for publishing it under MIT.

## Downloaded on install (not stored in this repository)

| Component | Used by | License |
|---|---|---|
| FFmpeg | every tool | LGPL 2.1+ / GPL (installed separately) |
| faster-whisper | transcription (`longclips.py`, `align_voice.py`) | MIT |
| OpenCV, YuNet and SFace face models | face tracking and identity checks | Apache 2.0 |
| MediaPipe models | frame and people checks | Apache 2.0 |
| BiRefNet lite | `cutout.py` | MIT |

## Ideas only, no code
OpenMontage (AGPL-3.0) inspired some studio tools. We wrote our own code and copied none of theirs.
