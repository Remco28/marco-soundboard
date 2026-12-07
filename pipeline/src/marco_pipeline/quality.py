"""Audio quality & speech-clarity scoring to rank multiple variations of a phrase."""

from __future__ import annotations

import re
import subprocess
from pathlib import Path
from typing import Any

MEAN_VOL_RE = re.compile(r"mean_volume:\s*([-\d.]+)\s*dB")
MAX_VOL_RE = re.compile(r"max_volume:\s*([-\d.]+)\s*dB")
RMS_PEAK_RE = re.compile(r"RMS peak dB:\s*([-\d.inf]+)")
RMS_TROUGH_RE = re.compile(r"RMS trough dB:\s*([-\d.inf]+)")


def analyze_clip_audio(
    video_path: Path,
    start: float,
    end: float,
    whisper_confidence: float = 0.85,
    no_speech_prob: float = 0.05,
) -> dict[str, Any]:
    """Measure audio cleanliness/dynamics and suggest a cleanup preset."""
    duration = max(0.2, end - start)
    cmd = [
        "ffmpeg",
        "-hide_banner",
        "-ss",
        f"{max(0.0, start):.3f}",
        "-t",
        f"{duration:.3f}",
        "-i",
        str(video_path),
        "-vn",
        "-af",
        "volumedetect,astats=metadata=0:reset=0",
        "-f",
        "null",
        "-",
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True, check=False)
    stderr = proc.stderr

    mean_m = MEAN_VOL_RE.search(stderr)
    max_m = MAX_VOL_RE.search(stderr)
    rms_peak_m = RMS_PEAK_RE.search(stderr)
    rms_trough_m = RMS_TROUGH_RE.search(stderr)

    mean_db = float(mean_m.group(1)) if mean_m else -24.0
    max_db = float(max_m.group(1)) if max_m else -6.0

    def _safe_db(m: re.Match[str] | None, default: float) -> float:
        if not m:
            return default
        val = m.group(1)
        if "inf" in val.lower():
            return default
        try:
            return float(val)
        except ValueError:
            return default

    rms_peak = _safe_db(rms_peak_m, mean_db + 4.0)
    rms_trough = _safe_db(rms_trough_m, mean_db - 18.0)

    # Higher spread between speech RMS peak and pause RMS trough => cleaner background
    dynamic_spread = max(0.0, min(40.0, rms_peak - rms_trough))
    crest_factor = max(0.0, min(30.0, max_db - mean_db))

    # Score components (0..100)
    # 1. Whisper speech confidence (45 pts)
    conf_score = max(0.0, min(1.0, whisper_confidence)) * 45.0
    # 2. Low no-speech probability (15 pts)
    speech_score = max(0.0, min(1.0, 1.0 - no_speech_prob)) * 15.0
    # 3. Dynamic cleanliness (25 pts): >= 22dB spread is crisp studio/clear audio
    clean_score = min(1.0, dynamic_spread / 24.0) * 25.0
    # 4. Clip punchiness / duration sanity (15 pts): ideal soundbite is 1.0s..6.5s
    if 1.0 <= duration <= 6.5:
        dur_score = 15.0
    elif duration < 1.0:
        dur_score = max(5.0, duration * 15.0)
    else:
        dur_score = max(4.0, 15.0 - (duration - 6.5) * 2.0)

    quality_score = round(conf_score + speech_score + clean_score + dur_score, 1)

    notes: list[str] = []
    if dynamic_spread < 11.0:
        notes.append("High background noise/sizzle")
        suggested_preset = "kitchen_heavy"
    elif dynamic_spread < 18.0:
        notes.append("Moderate kitchen ambience")
        suggested_preset = "standard"
    else:
        notes.append("Clean studio/voice audio")
        suggested_preset = "gentle"

    if mean_db < -30.0:
        notes.append("Quiet source (will boost)")
    if max_db > -0.3:
        notes.append("Near-clipping peak")
    if whisper_confidence < 0.72:
        notes.append("Lower speech clarity")

    return {
        "quality_score": quality_score,
        "whisper_confidence": round(whisper_confidence, 3),
        "mean_volume_db": round(mean_db, 1),
        "max_volume_db": round(max_db, 1),
        "dynamic_spread_db": round(dynamic_spread, 1),
        "crest_factor_db": round(crest_factor, 1),
        "suggested_preset": suggested_preset,
        "audio_notes": "; ".join(notes),
    }
