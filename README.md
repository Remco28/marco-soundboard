# Marco Pierre White Soundboard

> *"The choice is yours."*

An audio + video soundboard of Marco Pierre White's most iconic phrases, stares, and culinary aphorisms — complete with multiple variations per saying, automated audio cleanup, downloadable phone notifications (`.mp3` for Android, `.m4r` for iPhone, `.mp4` meme clips), and a built-in **Audition & Prune Studio** for sifting through dozens of takes.

Built as a static web app ready for **GitHub Pages**, backed by a resumable Python extraction pipeline (`yt-dlp` + `faster-whisper` + `ffmpeg`).

---

## Features

- **Pure Marco Fine-Dining Design:** Starched 1995 London linen, cast-iron ink, and Michelin Guide crimson, built around Marco's actual values (**The Marco Code**) and interactive kitchen lore (hand back or reclaim his **3 Michelin Stars**, **Throw pan at Gordon**, and **Add Knorr stock pot**).
- **Dedicated Video Stage ("The Pass"):** Watch Marco's intense stare as he delivers each line, or switch to **Audio** mode (with optional rapid-fire **Overlap** mode).
- **Multiple Variations per Saying (Top 5 Active + Reserve Vault):** Click a saying repeatedly to cycle through takes, randomize takes, or pick a specific take number directly. Valid extras beyond the 5-take cap stay safely stored in `data/clips.json` as `reserve`.
- **Phone Notifications & Shareable Clips:** Every take exports as:
  - `.mp3` — cleaned & energy-trimmed audio (Android notification / universal)
  - `.m4r` — iPhone ringtone / text-tone format
  - `.mp4` — lightweight H.264 video with cleaned audio and a silent stare finish
- **Automated Quality Audit (`marco audit`):** Round-trip Whisper clarity verification, edge loopability scoring, cross-video duplicate detection, and automatic `Tone ready` tagging.
- **Built-in Curate / Prune Studio:** Toggle **Curate** in the header to audition takes side-by-side, inspect Clarity/Loop/Meme/Visual scores, star winners, cut weak takes, switch cleanup presets, and download an updated `clips.json`.

---

## Repository Layout

```text
marco-soundboard/
├── data/
│   ├── sources.json          # Master list of YouTube video URLs (organized in batches)
│   ├── phrases.json          # Target Marco phrases, pattern aliases, and stare padding
│   ├── candidates.json       # All auto-mined phrase hits + quality scores across all videos
│   └── clips.json            # Curated manifest (starred / keep / cut, timestamps, cleanup presets)
├── pipeline/                 # Python CLI (`uv run marco ...`)
│   ├── pyproject.toml
│   └── src/marco_pipeline/
│       ├── ingest.py         # Polite, batched, resumable yt-dlp downloader
│       ├── transcribe.py     # Local word-level transcription via faster-whisper
│       ├── mine.py           # Phrase matching + UK/US normalization + bonus gem discovery
│       ├── quality.py        # Audio SNR/dynamic-range scoring & cleanup preset suggestions
│       ├── export.py         # ffmpeg clip slicing, audio cleanup, MP3/M4R/MP4/poster export
│       └── cli.py            # CLI entrypoint
├── web/                      # Vite + React + TypeScript static app (GitHub Pages ready)
│   └── public/
│       ├── data/soundboard.json
│       └── media/{audio,ringtones,video,posters}/
├── docs/
│   └── PIPELINE.md           # Deep dive: adding batches, pruning takes, audio cleanup, deployment
├── work/                     # Gitignored cache for raw YouTube videos & cached transcripts
└── .github/workflows/deploy.yml
```

---

## Quick Start

### 1. Run the Soundboard Locally

```bash
cd web
npm install
npm run dev
```

### 2. Add New YouTube Videos (in Batches)

```bash
cd pipeline

# Register a new batch of YouTube links
uv run marco add \
  "https://www.youtube.com/watch?v=VIDEO_ID_1" \
  "https://www.youtube.com/watch?v=VIDEO_ID_2" \
  --batch 2

# Download, transcribe, mine phrases, and export new clips
uv run marco run --batch 2

# Check video status, variation counts, and total GitHub Pages footprint
uv run marco status
```

### 3. Curate & Prune Variations

1. Run `npm run dev` in `web/` and click **Curate / Prune** in the top bar.
2. Play through takes, click **Best** (`starred`), **Keep**, or **Cut**, and adjust any clip's audio cleanup preset (`gentle`, `standard`, `kitchen_heavy`, `raw`).
3. Click **Download Updated clips.json** and overwrite `data/clips.json`.
4. Re-export only the changed/kept clips (orphaned files for cut clips are automatically removed):

```bash
cd pipeline
uv run marco export
```

### 4. Deploy to GitHub Pages

Push to `main` and enable **Settings → Pages → Source: GitHub Actions**. The workflow in [deploy.yml](file:///home/frank/dev/marco-soundboard/.github/workflows/deploy.yml) builds `web/` with relative asset paths (`base: './'`) and publishes `web/dist` automatically.

For full pipeline options (rate-limit tips, custom phrases, timestamp tweaking, and audio cleanup presets), see [docs/PIPELINE.md](file:///home/frank/dev/marco-soundboard/docs/PIPELINE.md).
