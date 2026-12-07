"""Precision audio energy-envelope trimming and scene-cut detection for clean clip edges."""

from __future__ import annotations

import re
import subprocess
import wave
from pathlib import Path
from typing import Any

import numpy as np

SCDET_TIME_RE = re.compile(r"lavfi\.scd\.time:\s*([0-9.]+)")


def _extract_pcm_window(video_path: Path, win_start: float, win_dur: float, sr: int = 16000) -> np.ndarray:
    """Extract a short mono float32 PCM slice via ffmpeg pipe (no temp file)."""
    cmd = [
        "ffmpeg",
        "-hide_banner",
        "-loglevel",
        "error",
        "-ss",
        f"{max(0.0, win_start):.3f}",
        "-t",
        f"{max(0.1, win_dur):.3f}",
        "-i",
        str(video_path),
        "-vn",
        "-ac",
        "1",
        "-ar",
        str(sr),
        "-f",
        "s16le",
        "pipe:1",
    ]
    proc = subprocess.run(cmd, capture_output=True, check=False)
    if proc.returncode != 0 or not proc.stdout:
        return np.zeros(0, dtype=np.float32)
    return np.frombuffer(proc.stdout, dtype=np.int16).astype(np.float32) / 32768.0


def _frame_rms_db(samples: np.ndarray, sr: int = 16000, frame_ms: int = 20) -> np.ndarray:
    """Compute per-frame RMS energy in dBFS."""
    frame_len = max(1, int(sr * frame_ms / 1000))
    n_frames = len(samples) // frame_len
    if n_frames == 0:
        return np.zeros(0, dtype=np.float32)
    trimmed = samples[: n_frames * frame_len].reshape(n_frames, frame_len)
    rms = np.sqrt(np.mean(trimmed * trimmed, axis=1) + 1e-12)
    return 20.0 * np.log10(rms)


def detect_scene_cuts(video_path: Path, start: float, end: float, threshold: float = 12.0) -> list[float]:
    """Return absolute timestamps (seconds) of visual scene cuts inside [start, end]."""
    dur = max(0.1, end - start)
    cmd = [
        "ffmpeg",
        "-hide_banner",
        "-ss",
        f"{max(0.0, start):.3f}",
        "-t",
        f"{dur:.3f}",
        "-i",
        str(video_path),
        "-an",
        "-vf",
        f"scdet=t={threshold}:s=1",
        "-f",
        "null",
        "-",
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True, check=False)
    cuts: list[float] = []
    for m in SCDET_TIME_RE.finditer(proc.stderr):
        rel_t = float(m.group(1))
        if rel_t > 0.08:  # ignore frame-0 decoder initialization
            cuts.append(round(start + rel_t, 3))
    return cuts


def compute_clean_boundaries(
    video_path: Path,
    raw_start: float,
    raw_end: float,
    prev_word_end: float,
    next_word_start: float,
    video_duration: float,
    max_pad_before: float = 0.10,
    max_pad_after_audio: float = 0.24,
    max_pad_after_video: float = 0.50,
) -> dict[str, Any]:
    """Compute razor-clean audio_end (zero trailing noise) and video_end (clean stare, no scene cut).

    Uses 20ms RMS energy envelope around the spoken phrase to:
    1. Trim leading edge before raw_start without catching previous-word tail.
    2. Cut audio tightly once the final syllable decays into the noise floor, stopping
       immediately before any trailing kitchen clank, breath, or next-word onset.
    3. Keep up to max_pad_after_video of visual stare, clamped before any scene cut or next word.
    """
    sr = 16000
    frame_ms = 20
    frame_sec = frame_ms / 1000.0

    # Extract window spanning slightly before prev word to well after raw_end
    win_start = max(0.0, raw_start - 0.30)
    win_end = min(video_duration, raw_end + max_pad_after_video + 0.35)
    samples = _extract_pcm_window(video_path, win_start, win_end - win_start, sr=sr)

    # Default fallbacks if audio extraction fails
    gap_before = max(0.0, raw_start - prev_word_end)
    gap_after = max(0.0, next_word_start - raw_end)
    default_start = max(0.0, raw_start - min(max_pad_before, max(0.03, gap_before * 0.55)))
    default_audio_end = min(
        video_duration,
        raw_end + min(max_pad_after_audio, max(0.10, gap_after * 0.72)),
    )
    default_video_end = min(
        video_duration,
        raw_end + min(max_pad_after_video, max(0.16, gap_after * 0.80)),
    )

    if len(samples) < sr * 0.15:
        return {
            "start": round(default_start, 3),
            "audio_end": round(default_audio_end, 3),
            "end": round(max(default_audio_end, default_video_end), 3),
            "trim_reason": "fallback",
        }

    rms_db = _frame_rms_db(samples, sr=sr, frame_ms=frame_ms)
    n_frames = len(rms_db)

    def t_to_idx(t: float) -> int:
        return max(0, min(n_frames - 1, int(round((t - win_start) / frame_sec))))

    def idx_to_t(i: int) -> float:
        return win_start + i * frame_sec

    s_idx = t_to_idx(raw_start)
    e_idx = max(s_idx + 1, t_to_idx(raw_end))
    speech_frames = rms_db[s_idx : min(n_frames, e_idx + 1)]
    if len(speech_frames) == 0:
        speech_p75 = -22.0
    else:
        speech_p75 = float(np.percentile(speech_frames, 75))

    # Threshold defining "speech has decayed into ambient floor"
    decay_thresh = speech_p75 - 15.0

    # --- 1. Leading edge refinement ---
    # Walk backward from raw_start up to max_pad_before, keeping >= 50ms lead-in so first
    # syllable ("We're", "Think") is never clipped while avoiding previous word tail.
    min_start_t = max(0.0, raw_start - max_pad_before, prev_word_end + 0.02 if prev_word_end > 0 else 0.0)
    max_start_t = max(min_start_t, raw_start - 0.05)
    min_s_idx = t_to_idx(min_start_t)
    max_s_idx = t_to_idx(max_start_t)
    best_s_idx = max_s_idx
    if min_s_idx < max_s_idx:
        search_slice = rms_db[min_s_idx : max_s_idx + 1]
        quiet_rel = int(np.argmin(search_slice))
        best_s_idx = min_s_idx + quiet_rel
    clip_start = max(0.0, min(max_start_t, idx_to_t(best_s_idx)))

    # --- 2. Trailing audio edge refinement (eliminates trailing noise/clanks/breaths!) ---
    # Look forward from raw_end up to hard cap (before next word or max_pad_after_audio + 0.14s)
    hard_audio_cap = min(
        video_duration,
        raw_end + max_pad_after_audio + 0.16,
        next_word_start - 0.04 if next_word_start > raw_end + 0.10 else raw_end + 0.20,
    )
    cap_idx = t_to_idx(hard_audio_cap)

    # Allow final consonant/sibilant ("choice", "that", "artist") at least 140ms to finish decaying
    audio_end_idx = min(cap_idx, e_idx + 7)
    decayed = False
    min_rms_seen = float(rms_db[min(e_idx, n_frames - 1)])
    trim_reason = "tight_decay"

    for i in range(min(e_idx + 4, n_frames - 1), min(cap_idx + 1, n_frames)):
        val = float(rms_db[i])
        if val < min_rms_seen:
            min_rms_seen = val
        if not decayed:
            audio_end_idx = i
            if val <= decay_thresh:
                decayed = True
                # Include 3 frames (60ms) of smooth fade tail
                audio_end_idx = min(cap_idx, i + 3)
        else:
            # Already decayed! If energy jumps back up strongly (+8dB above trough AND above -32dB),
            # that's a real breath, utensil clank, or next syllable — cut BEFORE it!
            if val > min_rms_seen + 8.0 and val > speech_p75 - 16.0:
                audio_end_idx = max(e_idx + 4, i - 1)
                trim_reason = "cut_before_trailing_transient"
                break

    if not decayed and cap_idx > e_idx + 4:
        tail_slice = rms_db[e_idx + 4 : cap_idx + 1]
        if len(tail_slice) > 0:
            trough_rel = int(np.argmin(tail_slice))
            audio_end_idx = e_idx + 4 + trough_rel
            trim_reason = "cut_at_local_trough"

    audio_end = min(hard_audio_cap, max(raw_end + 0.12, idx_to_t(audio_end_idx)))

    # --- 3. Video stare edge refinement (avoid jarring camera cuts at the end!) ---
    raw_video_cap = min(
        video_duration,
        raw_end + max_pad_after_video,
        next_word_start - 0.05 if next_word_start > raw_end + 0.12 else audio_end + 0.08,
    )
    video_end = max(audio_end, raw_video_cap)

    if video_end - raw_end > 0.18:
        cuts = detect_scene_cuts(video_path, raw_end, video_end, threshold=12.0)
        if cuts:
            # Stop 40ms before the first scene cut after Marco finishes speaking
            first_cut = cuts[0]
            if first_cut > raw_end + 0.10:
                video_end = max(audio_end, first_cut - 0.04)
                trim_reason += "+cut_before_scene_change"

    return {
        "start": round(clip_start, 3),
        "audio_end": round(audio_end, 3),
        "end": round(video_end, 3),
        "trim_reason": trim_reason,
    }


def measure_exported_mp3_edges(mp3_path: Path) -> dict[str, Any]:
    """Measure edge cleanliness & loopability on an ACTUAL exported MP3 clip."""
    sr = 16000
    cmd = [
        "ffmpeg",
        "-hide_banner",
        "-loglevel",
        "error",
        "-i",
        str(mp3_path),
        "-vn",
        "-ac",
        "1",
        "-ar",
        str(sr),
        "-f",
        "s16le",
        "pipe:1",
    ]
    proc = subprocess.run(cmd, capture_output=True, check=False)
    if proc.returncode != 0 or not proc.stdout:
        return {"ok": False, "error": "decode_failed"}

    samples = np.frombuffer(proc.stdout, dtype=np.int16).astype(np.float32) / 32768.0
    rms_db = _frame_rms_db(samples, sr=sr, frame_ms=20)
    if len(rms_db) < 10:
        return {"ok": False, "error": "too_short"}

    dur_sec = len(samples) / sr
    speech_p80 = float(np.percentile(rms_db, 80))
    lead_rms = float(np.mean(rms_db[:3]))  # first 60ms
    tail_last_160 = rms_db[-8:]  # last 160ms
    tail_max_db = float(np.max(tail_last_160))
    tail_mean_db = float(np.mean(tail_last_160))

    # Detect a REAL trailing noise spike:
    # Energy must decay into ambient floor (< speech_p80 - 18dB) for >= 2 consecutive frames,
    # AND THEN rebound strongly (> speech_p80 - 12dB and > trough + 10dB) in the final 100ms,
    # AND NOT already be cleanly faded to silence at the very end (last 40ms > speech_p80 - 20dB).
    # This avoids false positives on natural final stop-consonants (/t/, /k/) that fade cleanly to -50dB.
    trailing_spike = False
    if len(rms_db) >= 20:
        final_40_db = float(np.mean(rms_db[-2:]))
        if final_40_db > speech_p80 - 20.0:
            pre_tail = rms_db[-14:-5]  # -280ms..-100ms
            end_tail = rms_db[-5:]     # last 100ms
            trough = float(np.min(pre_tail))
            peak_end = float(np.max(end_tail))
            if (
                trough < speech_p80 - 18.0
                and peak_end > speech_p80 - 12.0
                and peak_end > trough + 10.0
            ):
                trailing_spike = True

    # Detect excessive dead silence at the end (> 320ms below speech_p80 - 22dB)
    quiet_frames_at_end = 0
    for val in reversed(rms_db):
        if val < speech_p80 - 22.0:
            quiet_frames_at_end += 1
        else:
            break
    trailing_silence_sec = round(quiet_frames_at_end * 0.02, 2)

    leading_bleed = lead_rms > speech_p80 - 6.0
    trailing_hot = tail_mean_db > speech_p80 - 9.0

    # Loopability score (0..100)
    score = 100.0
    issues: list[str] = []
    if trailing_spike:
        score -= 35.0
        issues.append("trailing_noise_spike")
    if trailing_hot:
        score -= 20.0
        issues.append("abrupt_hot_ending")
    if trailing_silence_sec > 0.35:
        score -= min(25.0, (trailing_silence_sec - 0.35) * 40.0)
        issues.append(f"long_trailing_tail_{trailing_silence_sec}s")
    if leading_bleed:
        score -= 18.0
        issues.append("hot_leading_edge")

    return {
        "ok": True,
        "duration_sec": round(dur_sec, 2),
        "speech_p80_db": round(speech_p80, 1),
        "lead_rms_db": round(lead_rms, 1),
        "tail_mean_db": round(tail_mean_db, 1),
        "tail_max_db": round(tail_max_db, 1),
        "trailing_silence_sec": trailing_silence_sec,
        "trailing_spike": trailing_spike,
        "leading_bleed": leading_bleed,
        "loopability_score": round(max(0.0, score), 1),
        "edge_issues": issues,
    }
