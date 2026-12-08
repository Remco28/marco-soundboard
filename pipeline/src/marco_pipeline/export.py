"""Export curated clips into cleaned MP3, iPhone M4R, lightweight MP4 video, posters, and web JSON."""

from __future__ import annotations

import hashlib
import json
import re
import subprocess
from collections import defaultdict
from pathlib import Path
from typing import Any

from rich.console import Console

from .config import (
    AUDIO_CLEANUP_PRESETS,
    CLIPS_FILE,
    DEFAULT_CLEANUP_PRESET,
    EXPORT_STATE_FILE,
    WEB_AUDIO_DIR,
    WEB_DATA_FILE,
    WEB_POSTERS_DIR,
    WEB_RINGTONES_DIR,
    WEB_VIDEO_DIR,
    ensure_dirs,
)
from .ingest import get_video_path

console = Console()


def _clean_caption(text: str) -> str:
    """Normalize raw Whisper caption text for crisp UI display (caps, terminal punctuation)."""
    cleaned = re.sub(r"\s+", " ", (text or "").strip())
    if not cleaned:
        return ""
    for i, ch in enumerate(cleaned):
        if ch.isalpha():
            cleaned = cleaned[:i] + ch.upper() + cleaned[i + 1 :]
            break
    cleaned = re.sub(r"[,;:\u2013\u2014-]+$", ".", cleaned)
    if not cleaned.endswith((".", "!", "?", "\u2026")):
        cleaned += "."
    return cleaned


def _short_video_title(title: str) -> str:
    """Strip repetitive BBC Maestro suffixes so source links fit cleanly without clipping."""
    cleaned = re.sub(r"\s*\|\s*Meet your Maestro\s*\|\s*BBC Maestro\s*$", "", title or "", flags=re.I)
    cleaned = re.sub(r"\s*\|\s*BBC Maestro\s*$", "", cleaned, flags=re.I)
    cleaned = re.sub(r"\s+with\s+Marco Pierre White\s*$", "", cleaned, flags=re.I)
    return cleaned.strip() or (title or "").strip()


def _clip_fingerprint(clip: dict[str, Any]) -> str:
    payload = {
        "video_id": clip["video_id"],
        "start": round(float(clip["start"]), 3),
        "audio_end": round(float(clip.get("audio_end", clip["end"])), 3),
        "end": round(float(clip["end"]), 3),
        "cleanup_preset": clip.get("cleanup_preset", DEFAULT_CLEANUP_PRESET),
        "v": 2,
    }
    return hashlib.sha1(json.dumps(payload, sort_keys=True).encode("utf-8")).hexdigest()


def _build_audio_filter(preset_name: str, duration: float) -> str:
    base = AUDIO_CLEANUP_PRESETS.get(preset_name, AUDIO_CLEANUP_PRESETS[DEFAULT_CLEANUP_PRESET])
    fade_out_dur = min(0.09, max(0.04, duration * 0.08))
    fade_out_start = max(0.05, duration - fade_out_dur)
    return f"{base},afade=t=in:st=0:d=0.015,afade=t=out:st={fade_out_start:.3f}:d={fade_out_dur:.3f}"


def _run_ffmpeg(args: list[str]) -> None:
    cmd = ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", *args]
    subprocess.run(cmd, check=True)


def export_clip_media(clip: dict[str, Any]) -> dict[str, str]:
    """Generate tight MP3, iPhone M4R, lightweight MP4 (with silent stare tail), and poster JPG."""
    cid = clip["id"]
    vid = clip["video_id"]
    start = max(0.0, float(clip["start"]))
    video_end = float(clip["end"])
    audio_end = min(video_end, float(clip.get("audio_end", video_end)))
    audio_dur = max(0.25, audio_end - start)
    video_dur = max(audio_dur, video_end - start)
    preset = clip.get("cleanup_preset", DEFAULT_CLEANUP_PRESET)

    video_path = get_video_path(vid)
    if not video_path.exists():
        raise FileNotFoundError(f"Missing raw video for {cid}: {video_path}")

    af = _build_audio_filter(preset, audio_dur)

    audio_out = WEB_AUDIO_DIR / f"{cid}.mp3"
    m4r_out = WEB_RINGTONES_DIR / f"{cid}.m4r"
    video_out = WEB_VIDEO_DIR / f"{cid}.mp4"
    poster_out = WEB_POSTERS_DIR / f"{cid}.jpg"

    # 1. Razor-clean MP3 cut tightly at audio_end (zero trailing kitchen noise, loopable!)
    _run_ffmpeg(
        [
            "-ss",
            f"{start:.3f}",
            "-t",
            f"{audio_dur:.3f}",
            "-i",
            str(video_path),
            "-vn",
            "-af",
            af,
            "-c:a",
            "libmp3lame",
            "-b:a",
            "128k",
            "-ac",
            "1",
            str(audio_out),
        ]
    )

    # 2. iPhone M4R notification/ringtone (AAC in mp4/m4r container, <= 30s)
    _run_ffmpeg(
        [
            "-i",
            str(audio_out),
            "-c:a",
            "aac",
            "-b:a",
            "128k",
            "-f",
            "ipod",
            str(m4r_out),
        ]
    )

    # 3. Lightweight MP4 video (640w H.264) paired with cleaned audio + silent stare tail!
    # Audio cleanly fades out at audio_end, padded with silence to video_dur so Marco's
    # lingering stare is dramatic and silent instead of clattering/sizzling.
    _run_ffmpeg(
        [
            "-ss",
            f"{start:.3f}",
            "-t",
            f"{video_dur:.3f}",
            "-i",
            str(video_path),
            "-i",
            str(audio_out),
            "-map",
            "0:v:0",
            "-map",
            "1:a:0",
            "-vf",
            "scale='min(640,iw)':-2",
            "-af",
            f"apad=whole_dur={video_dur:.3f}",
            "-c:v",
            "libx264",
            "-preset",
            "medium",
            "-crf",
            "26",
            "-pix_fmt",
            "yuv420p",
            "-c:a",
            "aac",
            "-b:a",
            "128k",
            "-movflags",
            "+faststart",
            "-t",
            f"{video_dur:.3f}",
            str(video_out),
        ]
    )

    # 4. Poster thumbnail captured near the end of the clip (~80% in — right on Marco's stare!)
    stare_offset = start + video_dur * 0.80
    _run_ffmpeg(
        [
            "-ss",
            f"{stare_offset:.3f}",
            "-i",
            str(video_path),
            "-frames:v",
            "1",
            "-vf",
            "scale='min(480,iw)':-2",
            "-q:v",
            "4",
            str(poster_out),
        ]
    )

    return {
        "audio": f"media/audio/{cid}.mp3",
        "ringtone": f"media/ringtones/{cid}.m4r",
        "video": f"media/video/{cid}.mp4",
        "poster": f"media/posters/{cid}.jpg",
    }


def _cleanup_orphans(active_ids: set[str]) -> int:
    removed = 0
    for folder, ext in (
        (WEB_AUDIO_DIR, ".mp3"),
        (WEB_RINGTONES_DIR, ".m4r"),
        (WEB_VIDEO_DIR, ".mp4"),
        (WEB_POSTERS_DIR, ".jpg"),
    ):
        for f in folder.glob(f"*{ext}"):
            if f.stem not in active_ids:
                f.unlink()
                removed += 1
    return removed


def export_all(force: bool = False) -> dict[str, Any]:
    """Export all non-cut clips from data/clips.json and build web/public/data/soundboard.json."""
    ensure_dirs()
    if not CLIPS_FILE.exists():
        raise FileNotFoundError(f"{CLIPS_FILE} not found. Run `marco mine` first.")

    clips_data = json.loads(CLIPS_FILE.read_text(encoding="utf-8"))
    all_clips = clips_data.get("clips", [])
    active_clips = [c for c in all_clips if c.get("status", "keep") not in ("cut", "reserve")]
    reserve_counts: dict[str, int] = defaultdict(int)
    for c in all_clips:
        if c.get("status") == "reserve":
            reserve_counts[c["phrase_id"]] += 1

    prev_state: dict[str, str] = {}
    if EXPORT_STATE_FILE.exists() and not force:
        prev_state = json.loads(EXPORT_STATE_FILE.read_text(encoding="utf-8"))

    new_state: dict[str, str] = {}
    encoded_count = 0
    skipped_count = 0

    for idx, clip in enumerate(active_clips):
        cid = clip["id"]
        fp = _clip_fingerprint(clip)
        expected_files = [
            WEB_AUDIO_DIR / f"{cid}.mp3",
            WEB_RINGTONES_DIR / f"{cid}.m4r",
            WEB_VIDEO_DIR / f"{cid}.mp4",
            WEB_POSTERS_DIR / f"{cid}.jpg",
        ]
        if not force and prev_state.get(cid) == fp and all(p.exists() for p in expected_files):
            skipped_count += 1
            new_state[cid] = fp
            continue

        console.print(
            f"[cyan]Exporting [{idx + 1}/{len(active_clips)}]:[/cyan] "
            f"{clip['phrase_label']} ({clip['video_id']} @ {clip['start']:.1f}s)"
        )
        export_clip_media(clip)
        encoded_count += 1
        new_state[cid] = fp

    active_ids = {c["id"] for c in active_clips}
    removed_files = _cleanup_orphans(active_ids)
    EXPORT_STATE_FILE.write_text(json.dumps(new_state, indent=2) + "\n", encoding="utf-8")

    # Group clips by phrase_id for the soundboard UI (multiple variations per saying!)
    grouped: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for clip in active_clips:
        grouped[clip["phrase_id"]].append(clip)

    phrase_groups: list[dict[str, Any]] = []
    priority_rank = {"core": 0, "bonus": 1, "discovered": 2}

    for phrase_id, takes in grouped.items():
        # Sort takes: starred first, then highest quality score
        takes.sort(
            key=lambda c: (
                0 if c.get("status") == "starred" else 1,
                -float(c.get("quality", {}).get("quality_score", 0)),
            )
        )
        lead = takes[0]
        variations = []
        for idx, t in enumerate(takes):
            cid = t["id"]
            start_int = int(float(t["start"]))
            variations.append(
                {
                    "id": cid,
                    "takeNumber": idx + 1,
                    "status": t.get("status", "keep"),
                    "spokenText": _clean_caption(t.get("spoken_text", lead["phrase_label"])),
                    "contextText": t.get("context_text", ""),
                    "start": round(float(t["start"]), 3),
                    "audioEnd": round(float(t.get("audio_end", t["end"])), 3),
                    "end": round(float(t["end"]), 3),
                    "duration": round(float(t["end"]) - float(t["start"]), 2),
                    "audioDuration": round(
                        float(t.get("audio_end", t["end"])) - float(t["start"]), 2
                    ),
                    "cleanupPreset": t.get("cleanup_preset", DEFAULT_CLEANUP_PRESET),
                    "qualityScore": t.get("quality", {}).get("quality_score", 0),
                    "audioNotes": t.get("quality", {}).get("audio_notes", ""),
                    "notificationReady": bool(t.get("audit", {}).get("notification_ready", False)),
                    "audit": t.get("audit"),
                    "videoId": t["video_id"],
                    "videoTitle": _short_video_title(t.get("video_title", "")),
                    "videoChannel": t.get("video_channel", ""),
                    "youtubeUrl": f"https://www.youtube.com/watch?v={t['video_id']}&t={start_int}s",
                    "media": {
                        "audio": f"media/audio/{cid}.mp3",
                        "ringtone": f"media/ringtones/{cid}.m4r",
                        "video": f"media/video/{cid}.mp4",
                        "poster": f"media/posters/{cid}.jpg",
                    },
                }
            )

        phrase_groups.append(
            {
                "id": phrase_id,
                "label": lead["phrase_label"],
                "category": lead.get("category", "General"),
                "priority": lead.get("priority", "core"),
                "variationCount": len(variations),
                "reserveCount": reserve_counts.get(phrase_id, 0),
                "bestQualityScore": max(v["qualityScore"] for v in variations),
                "defaultPoster": variations[0]["media"]["poster"],
                "variations": variations,
            }
        )

    phrase_groups.sort(
        key=lambda g: (
            priority_rank.get(g["priority"], 3),
            -g["variationCount"],
            -g["bestQualityScore"],
            g["label"].lower(),
        )
    )

    # Collect unique source videos for attribution panel
    sources_map: dict[str, dict[str, str]] = {}
    for c in active_clips:
        vid = c["video_id"]
        if vid not in sources_map:
            sources_map[vid] = {
                "id": vid,
                "title": _short_video_title(c.get("video_title", vid)),
                "channel": c.get("video_channel", ""),
                "url": c.get("video_url", f"https://www.youtube.com/watch?v={vid}"),
            }

    manifest = {
        "title": "Marco Pierre White Soundboard",
        "subtitle": "The choice is yours.",
        "stats": {
            "phraseCount": len(phrase_groups),
            "clipCount": len(active_clips),
            "sourceVideoCount": len(sources_map),
        },
        "categories": sorted({g["category"] for g in phrase_groups}),
        "sources": list(sources_map.values()),
        "phrases": phrase_groups,
    }
    WEB_DATA_FILE.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")

    console.print(
        f"[bold green]Export complete![/bold green] "
        f"Encoded: {encoded_count}, Cached: {skipped_count}, Pruned files: {removed_files}. "
        f"Manifest: {len(phrase_groups)} phrases ({len(active_clips)} total takes)."
    )
    return manifest
