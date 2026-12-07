"""Word-level local transcription using faster-whisper with disk caching."""

from __future__ import annotations

import json
import os
import subprocess
import wave
from pathlib import Path
from typing import Any

import numpy as np
from rich.console import Console

from .config import RAW_DIR, TRANSCRIPTS_DIR, ensure_dirs
from .ingest import get_video_path, load_sources

console = Console()


def get_transcript_path(video_id: str) -> Path:
    return TRANSCRIPTS_DIR / f"{video_id}.json"


def _extract_wav_for_whisper(video_path: Path, wav_path: Path) -> None:
    """Extract 16kHz mono PCM wav with dynamic voice leveling so quiet whispers aren't missed."""
    cmd = [
        "ffmpeg",
        "-y",
        "-hide_banner",
        "-loglevel",
        "error",
        "-i",
        str(video_path),
        "-vn",
        "-af",
        "highpass=f=70,dynaudnorm=f=150:g=15:p=0.9:m=10",
        "-ac",
        "1",
        "-ar",
        "16000",
        "-c:a",
        "pcm_s16le",
        str(wav_path),
    ]
    subprocess.run(cmd, check=True)


def _load_wav_float32(wav_path: Path) -> np.ndarray:
    """Load 16kHz mono 16-bit PCM WAV directly into float32 numpy array (bypasses PyAV version quirks)."""
    with wave.open(str(wav_path), "rb") as wf:
        raw = wf.readframes(wf.getnframes())
    return np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0


def transcribe_videos(
    model_size: str = "small.en",
    video_ids: list[str] | None = None,
    batch: int | None = None,
    force: bool = False,
) -> list[str]:
    """Transcribe downloaded videos to word-level timestamped JSON."""
    ensure_dirs()
    sources = load_sources()
    videos = [v for v in sources.get("videos", []) if v.get("enabled", True)]
    if batch is not None:
        videos = [v for v in videos if int(v.get("batch", 1)) == batch]
    if video_ids:
        id_set = set(video_ids)
        videos = [v for v in videos if v["id"] in id_set]

    pending: list[str] = []
    done: list[str] = []
    for entry in videos:
        vid = entry["id"]
        tpath = get_transcript_path(vid)
        vpath = get_video_path(vid)
        if not vpath.exists():
            console.print(f"[yellow]Skipping {vid}: video not downloaded yet ({vpath}).[/yellow]")
            continue
        if tpath.exists() and not force:
            console.print(f"[dim]Already transcribed:[/dim] {vid}")
            done.append(vid)
            continue
        pending.append(vid)

    if not pending:
        return done

    # Lazy-import faster_whisper so fast commands (like export/status) stay instant
    from faster_whisper import WhisperModel

    cpu_threads = min(8, os.cpu_count() or 4)
    console.print(
        f"[bold cyan]Loading faster-whisper model '{model_size}'[/bold cyan] "
        f"(int8, {cpu_threads} CPU threads)..."
    )
    model = WhisperModel(model_size, device="cpu", compute_type="int8", cpu_threads=cpu_threads)

    for idx, vid in enumerate(pending):
        vpath = get_video_path(vid)
        wav_path = RAW_DIR / f"{vid}.16k.wav"
        console.print(f"[bold cyan]Transcribing [{idx + 1}/{len(pending)}]:[/bold cyan] {vid}")
        try:
            _extract_wav_for_whisper(vpath, wav_path)
            audio_array = _load_wav_float32(wav_path)
            segments_iter, info = model.transcribe(
                audio_array,
                language="en",
                word_timestamps=True,
                # Do NOT use aggressive VAD: Marco frequently drops into a quiet whisper
                # ("Think about it", "It's your choice") that Silero VAD drops as silence.
                vad_filter=False,
                condition_on_previous_text=False,
                beam_size=5,
                initial_prompt=(
                    "Marco Pierre White cooking video. Phrases: Knorr stock pot, "
                    "think about it, it's your choice, the choice is yours, it's as simple as that, "
                    "it's about the eating, think about the job in hand, don't be mean, meanness, "
                    "method creates flavour, perfection is lots of little things done well, "
                    "by removing the water we remove the acidity, aubergine, olive oil."
                ),
            )

            segments_out: list[dict[str, Any]] = []
            for seg in segments_iter:
                words_out = []
                for w in seg.words or []:
                    words_out.append(
                        {
                            "word": w.word,
                            "start": round(float(w.start), 3),
                            "end": round(float(w.end), 3),
                            "probability": round(float(w.probability), 4),
                        }
                    )
                segments_out.append(
                    {
                        "id": seg.id,
                        "start": round(float(seg.start), 3),
                        "end": round(float(seg.end), 3),
                        "text": seg.text.strip(),
                        "avg_logprob": round(float(seg.avg_logprob), 4),
                        "no_speech_prob": round(float(seg.no_speech_prob), 4),
                        "words": words_out,
                    }
                )

            payload = {
                "video_id": vid,
                "model": model_size,
                "language": info.language,
                "duration": round(float(info.duration), 3),
                "segments": segments_out,
            }
            get_transcript_path(vid).write_text(
                json.dumps(payload, indent=2) + "\n", encoding="utf-8"
            )
            console.print(
                f"[green]Transcribed {vid}:[/green] {len(segments_out)} segments "
                f"({payload['duration']:.1f}s)"
            )
            done.append(vid)
        finally:
            if wav_path.exists():
                wav_path.unlink()

    return done
