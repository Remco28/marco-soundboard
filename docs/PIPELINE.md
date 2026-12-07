# Pipeline & Curation Guide

This guide documents how the automated clip pipeline works and how to scale it smoothly across dozens of Marco Pierre White YouTube videos.

---

## Pipeline Stages

All commands run from `pipeline/` via `uv run marco <command>`.

| Stage | Command | Input | Output | Cached? |
| --- | --- | --- | --- | --- |
| 1. Register | `marco add <urls...> --batch N` | YouTube URLs | `data/sources.json` | Yes (deduped) |
| 2. Ingest | `marco ingest [--batch N]` | `data/sources.json` | `work/raw/<id>.mp4` + `.info.json` | Yes |
| 3. Transcribe | `marco transcribe [--batch N]` | `work/raw/<id>.mp4` | `work/transcripts/<id>.json` | Yes |
| 4. Mine | `marco mine` | `work/transcripts/*.json` + `data/phrases.json` | `data/candidates.json` + `data/clips.json` | Preserves manual edits |
| 5. Export | `marco export` | `data/clips.json` + `work/raw/*.mp4` | `web/public/media/*` + `soundboard.json` | Incremental (fingerprint hash) |
| 6. Audit (Step 0) | `marco audit` | Exported MP3/MP4 + `data/clips.json` | `data/audit_report.json` + auto-trimmed clips | Auto-re-exports fixes only |

Run everything end-to-end with `uv run marco run --batch N`.

---

## Handling YouTube Rate Limits

When adding many videos:

1. **Group into small batches** (e.g., 3–6 videos per `--batch`).
2. `ingest.py` automatically spaces requests with `--sleep-requests 2` and randomized `--sleep-interval 3..6`, skips subtitle downloads (which YouTube rate-limits aggressively with HTTP 429), and uses Node.js + `--remote-components ejs:github` to solve YouTube JS challenges.
3. Because downloads are cached in `work/raw/`, if a batch stops midway, re-running `uv run marco ingest --batch N` picks up right where it left off.
4. If YouTube ever requests authentication, pass `--cookies-from-browser chrome` (or `firefox`) to `marco ingest` or `marco run`.

---

## Transcription Notes (Catching Marco's Whispers)

Marco frequently drops his voice into a quiet, dramatic whisper for signature lines like *"Think about it."* or *"It's your choice."* Standard voice-activity detection (`vad_filter=True`) mistakenly strips those quiet lines out as silence before Whisper ever hears them.

To prevent dropped quotes, `transcribe.py`:
- Applies dynamic voice leveling (`highpass=f=70,dynaudnorm=...`) to the temporary 16 kHz WAV sent to `faster-whisper` (the exported soundboard clips still cut cleanly from the original source video audio).
- Keeps `vad_filter=False` and `condition_on_previous_text=False` so quiet deliveries are preserved without hallucination loops during silent cooking stretches.

---

## Adding or Refining Target Phrases

Edit [data/phrases.json](file:///home/frank/dev/marco-soundboard/data/phrases.json):

- **`patterns`**: List exact or shortened phrasing variants. The miner automatically normalizes punctuation, contractions (`it's` / `its`), and UK/US spelling (`flavour` / `flavor`).
- **`pad_before` / `pad_after`**: Controls how much lead-in and trailing **Marco Stare** buffer is kept (default `0.15s` before, `0.75–0.95s` after, clamped cleanly if he starts another sentence immediately).
- **`priority`**: `"core"` phrases appear first on the board; `"bonus"` phrases follow; `"discovered"` gems are auto-found punchy quotes from transcripts so you don't miss unexpected gold.

After editing `data/phrases.json`, re-run:

```bash
uv run marco mine
uv run marco export
```

Your existing manual statuses (`starred` / `keep` / `cut`), custom timestamps, and cleanup presets in `data/clips.json` are preserved on re-mine.

---

## Sifting Through 10+ Variations & Audio Cleanup

When a saying like *"it's your choice"* shows up 15 times across videos:

1. **Automatic Quality Ranking (`quality.py`):** Every candidate is scored `0–100` using Whisper word confidence, speech-vs-silence probability, audio dynamic spread (higher spread = cleaner voice with less pan sizzle or background music), and clip duration.
2. **Audio Cleanup Presets (`config.py`):** Each clip gets an auto-suggested preset that you can override in `data/clips.json` or in the web **Curate / Prune** studio:
   - `gentle` — light high-pass rumble cut (75 Hz) + mild FFT denoise + EBU R128 loudness normalization (`-16 LUFS`). Best for clean BBC Maestro / interview audio.
   - `standard` — voice bandpass (85 Hz–12 kHz) + moderate FFT denoise + light compression + `-16 LUFS` normalization.
   - `kitchen_heavy` — aggressive rumble/sizzle reduction (`afftdn` + `anlmdn` non-local means denoiser) + voice compression + `-16 LUFS` normalization. Best for loud frying pans or bustling kitchens.
   - `raw` — loudness normalization only (no denoising).
3. **Tweaking Timestamps:** If a clip cuts off slightly early or catches a stray word, edit `start` / `end` (in seconds) for that clip in `data/clips.json` and run `uv run marco export` — only the modified clip is re-encoded!

---

## Smart Tail Trimming & Automated QA Audit (`marco audit`)

To eliminate extra kitchen noise, breaths, or stray next-word syllables at the end of clips without manual editing:

1. **Dual-boundary trimming (`trim.py`):**
   - `audio_end` cuts `.mp3` and `.m4r` tightly right after Marco's final syllable decays into the noise floor (stopping immediately before any trailing pan clank, inhale, or next-word onset) for crisp, loopable playback.
   - `end` keeps a brief visual stare hold (up to ~0.5s) for `.mp4`, clamped before any camera scene cut (`scdet`), while fading the audio track to clean silence at `audio_end` (`apad`) so Marco's stare is quiet and dramatic instead of noisy.
2. **Step-0 Mechanical Audit (`uv run marco audit`):**
   - Runs up to 2 automated review-and-refine rounds on the *actual exported* `.mp3` and `.mp4` files across four dimensions: **Clarity** (round-trip Whisper verification + noise/loudness), **Loopability** (leading/trailing RMS energy envelope), **Memeability** (punchy duration & standalone completeness), and **Visual Finish** (scene-cut check in trailing stare).
   - Automatically trims stray trailing words/noise spikes, trims before late scene cuts, upgrades noisy clips' `cleanup_preset`, and writes a full report to `data/audit_report.json`.

---

## GitHub Pages Size Guidelines

- Raw full-length videos live in `work/raw/` and are **gitignored** (never committed).
- Exported clips are compressed specifically for fast static web playback:
  - MP3: `128 kbps` mono (~30–60 KB/clip)
  - M4R: `128 kbps` AAC (~30–60 KB/clip)
  - MP4: `640px` wide H.264 CRF 26 + `faststart` (~150–450 KB/clip)
  - Poster JPG: `480px` wide (~15–25 KB/clip)
- At ~350–500 KB total per take, even **150 curated takes** stays well under ~75 MB — super snappy on GitHub Pages! Run `uv run marco status` anytime to inspect total media size.
