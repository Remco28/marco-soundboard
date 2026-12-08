"""Paths, defaults, and audio cleanup presets for the pipeline."""

from __future__ import annotations

from pathlib import Path

# Resolve repository root from pipeline/src/marco_pipeline/config.py
REPO_ROOT = Path(__file__).resolve().parents[3]

DATA_DIR = REPO_ROOT / "data"
SOURCES_FILE = DATA_DIR / "sources.json"
PHRASES_FILE = DATA_DIR / "phrases.json"
CANDIDATES_FILE = DATA_DIR / "candidates.json"
CLIPS_FILE = DATA_DIR / "clips.json"
CURATION_LOG_FILE = DATA_DIR / "curation_log.json"

WORK_DIR = REPO_ROOT / "work"
RAW_DIR = WORK_DIR / "raw"
TRANSCRIPTS_DIR = WORK_DIR / "transcripts"
EXPORT_STATE_FILE = WORK_DIR / "export_state.json"

WEB_DIR = REPO_ROOT / "web"
WEB_PUBLIC_DIR = WEB_DIR / "public"
WEB_DATA_FILE = WEB_PUBLIC_DIR / "data" / "soundboard.json"
WEB_MEDIA_DIR = WEB_PUBLIC_DIR / "media"
WEB_AUDIO_DIR = WEB_MEDIA_DIR / "audio"
WEB_VIDEO_DIR = WEB_MEDIA_DIR / "video"
WEB_RINGTONES_DIR = WEB_MEDIA_DIR / "ringtones"
WEB_POSTERS_DIR = WEB_MEDIA_DIR / "posters"

# Audio cleanup filter chains (ffmpeg -af)
# Tailored for cooking videos (kitchen rumble, pan sizzle, inconsistent volume)
AUDIO_CLEANUP_PRESETS: dict[str, str] = {
    "gentle": (
        "highpass=f=75,"
        "afftdn=nf=-28:tn=1,"
        "loudnorm=I=-16:TP=-1.5:LRA=11"
    ),
    "standard": (
        "highpass=f=85,"
        "lowpass=f=12000,"
        "afftdn=nf=-24:tn=1,"
        "acompressor=threshold=-20dB:ratio=2.5:attack=10:release=120,"
        "loudnorm=I=-16:TP=-1.5:LRA=10"
    ),
    "kitchen_heavy": (
        "highpass=f=105,"
        "lowpass=f=9000,"
        "afftdn=nf=-20:tn=1,"
        "anlmdn=s=0.0002:p=0.002:r=0.006,"
        "acompressor=threshold=-18dB:ratio=3:attack=8:release=100,"
        "loudnorm=I=-16:TP=-1.5:LRA=9"
    ),
    "raw": "loudnorm=I=-16:TP=-1.5:LRA=11",
}

DEFAULT_CLEANUP_PRESET = "standard"


def ensure_dirs() -> None:
    """Create all required working and output directories."""
    for d in (
        DATA_DIR,
        RAW_DIR,
        TRANSCRIPTS_DIR,
        WEB_DATA_FILE.parent,
        WEB_AUDIO_DIR,
        WEB_VIDEO_DIR,
        WEB_RINGTONES_DIR,
        WEB_POSTERS_DIR,
    ):
        d.mkdir(parents=True, exist_ok=True)
