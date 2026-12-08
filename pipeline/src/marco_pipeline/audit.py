"""Automated Step-0 Quality Audit & Auto-Refinement Loop for exported soundboard clips.

Evaluates every exported clip across four concrete dimensions:
  1. Clarity (round-trip Whisper verification + noise/loudness check)
  2. Loopability (edge energy envelope: zero trailing noise spikes, clean fade-out)
  3. Memeability (punchy duration, standalone completeness, zero mid-word cutoffs)
  4. Visual Finish (valid MP4 streams, no jarring camera cut in trailing stare)

When `auto_fix=True`, automatically tightens noisy tails, upgrades cleanup presets
on noisy clips, demotes broken fragments, and re-exports only modified clips.
"""

from __future__ import annotations

import json
import os
import subprocess
from pathlib import Path
from typing import Any

import numpy as np
from rich.console import Console
from rich.table import Table

from .config import CLIPS_FILE, DATA_DIR, WEB_AUDIO_DIR, WEB_VIDEO_DIR
from .export import export_all
from .mine import normalize_phrase
from .trim import detect_scene_cuts, measure_exported_mp3_edges

console = Console()

AUDIT_REPORT_FILE = DATA_DIR / "audit_report.json"

PRESET_UPGRADE = {
    "raw": "gentle",
    "gentle": "standard",
    "standard": "kitchen_heavy",
    "kitchen_heavy": "kitchen_heavy",
}


def _decode_mp3_float32(mp3_path: Path, sr: int = 16000) -> np.ndarray:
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
        return np.zeros(0, dtype=np.float32)
    return np.frombuffer(proc.stdout, dtype=np.int16).astype(np.float32) / 32768.0


def _roundtrip_transcribe(model: Any, mp3_path: Path) -> dict[str, Any]:
    """Run Whisper directly on the exported MP3 to verify what listeners actually hear."""
    arr = _decode_mp3_float32(mp3_path)
    if len(arr) < 1600:
        return {"heard_text": "", "words": [], "avg_prob": 0.0}

    segs, _ = model.transcribe(
        arr,
        language="en",
        word_timestamps=True,
        vad_filter=False,
        condition_on_previous_text=False,
        beam_size=3,
    )
    words_out: list[dict[str, Any]] = []
    texts: list[str] = []
    for seg in segs:
        texts.append(seg.text.strip())
        for w in seg.words or []:
            words_out.append(
                {
                    "word": w.word.strip(),
                    "start": round(float(w.start), 3),
                    "end": round(float(w.end), 3),
                    "prob": round(float(w.probability), 3),
                }
            )
    avg_prob = sum(w["prob"] for w in words_out) / len(words_out) if words_out else 0.0
    return {
        "heard_text": " ".join(texts).strip(),
        "words": words_out,
        "avg_prob": round(avg_prob, 3),
    }


def _score_phrase_match(expected_text: str, heard_text: str) -> dict[str, Any]:
    exp_toks = normalize_phrase(expected_text)
    heard_toks = normalize_phrase(heard_text)
    if not exp_toks:
        return {"recall": 1.0, "precision": 1.0, "extra_leading": 0, "extra_trailing": 0}
    if not heard_toks:
        return {"recall": 0.0, "precision": 0.0, "extra_leading": 0, "extra_trailing": 0}

    # Find best contiguous alignment of exp_toks inside heard_toks
    exp_set = set(exp_toks)
    matched = sum(1 for t in exp_toks if t in heard_toks)
    recall = matched / len(exp_toks)

    # Estimate extra leading / trailing words outside expected tokens
    first_hit = next((i for i, t in enumerate(heard_toks) if t in exp_set), 0)
    last_hit = next(
        (i for i in range(len(heard_toks) - 1, -1, -1) if heard_toks[i] in exp_set),
        len(heard_toks) - 1,
    )
    extra_leading = first_hit
    extra_trailing = max(0, len(heard_toks) - 1 - last_hit)
    precision = min(1.0, len(exp_toks) / max(1, len(heard_toks)))

    return {
        "recall": round(recall, 3),
        "precision": round(precision, 3),
        "extra_leading": extra_leading,
        "extra_trailing": extra_trailing,
    }


def _score_memeability(clip: dict[str, Any], duration: float, recall: float, extra_trailing: int) -> tuple[float, list[str]]:
    score = 100.0
    notes: list[str] = []

    if duration < 0.65:
        score -= 30.0
        notes.append("very_short")
    elif duration > 5.5:
        score -= min(30.0, (duration - 5.5) * 8.0)
        notes.append("long_for_soundbite")

    if recall < 0.7:
        score -= 35.0
        notes.append("low_phrase_match")

    if extra_trailing >= 2:
        score -= 20.0
        notes.append(f"extra_trailing_words_{extra_trailing}")

    # Penalize obviously awkward single-word/fragment context
    spoken_toks = normalize_phrase(clip.get("spoken_text", ""))
    if len(spoken_toks) == 1 and clip.get("priority") != "bonus":
        score -= 15.0
        notes.append("single_word_fragment")

    return round(max(0.0, score), 1), notes


def audit_clips(
    auto_fix: bool = True,
    max_rounds: int = 2,
    model_size: str = "base.en",
    max_active_per_phrase: int = 5,
) -> dict[str, Any]:
    """Run mechanical QA audit (and optional auto-refinement loop) across all active clips.

    Confirmed owner rules:
    - Audio clarity & clean edges are priority #1 (never cut takes solely for B-roll visuals).
    - Auto-cut garbled takes (including core phrases, provided >= 1 clean take remains)
      when round-trip Whisper clarity < 45.
    - Cap active published takes to `max_active_per_phrase` (default 5); keep valid extras
      preserved in data/clips.json with status='reserve' so nothing is ever lost.
    """
    if not CLIPS_FILE.exists():
        raise FileNotFoundError(f"{CLIPS_FILE} not found. Run `marco mine` + `marco export` first.")

    from faster_whisper import WhisperModel

    cpu_threads = min(8, os.cpu_count() or 4)
    console.print(f"[bold cyan]Loading Whisper '{model_size}' for round-trip clip verification...[/bold cyan]")
    model = WhisperModel(model_size, device="cpu", compute_type="int8", cpu_threads=cpu_threads)

    rounds_run = 0
    final_results: list[dict[str, Any]] = []
    total_fixes = 0

    for round_idx in range(1, (max_rounds if auto_fix else 1) + 1):
        rounds_run = round_idx
        clips_payload = json.loads(CLIPS_FILE.read_text(encoding="utf-8"))
        clips = clips_payload.get("clips", [])
        active = [c for c in clips if c.get("status", "keep") not in ("cut", "reserve")]

        # Count active takes per phrase so core auto-cut never leaves a phrase empty
        phrase_active_counts: dict[str, int] = {}
        for c in active:
            pid = c["phrase_id"]
            phrase_active_counts[pid] = phrase_active_counts.get(pid, 0) + 1

        console.print(f"\n[bold]Audit Round {round_idx}: inspecting {len(active)} exported clips...[/bold]")
        round_results: list[dict[str, Any]] = []
        fixes_this_round = 0

        for clip in active:
            cid = clip["id"]
            mp3_path = WEB_AUDIO_DIR / f"{cid}.mp3"
            mp4_path = WEB_VIDEO_DIR / f"{cid}.mp4"

            if not mp3_path.exists() or not mp4_path.exists():
                round_results.append({"id": cid, "verdict": "MISSING_MEDIA"})
                continue

            edge = measure_exported_mp3_edges(mp3_path)
            rt = _roundtrip_transcribe(model, mp3_path)
            match = _score_phrase_match(clip.get("spoken_text", clip["phrase_label"]), rt["heard_text"])

            # Visual scene-cut check on the exported MP4 tail
            mp4_dur = float(clip.get("end", 0)) - float(clip.get("start", 0))
            tail_cuts = detect_scene_cuts(mp4_path, max(0.0, mp4_dur - 0.45), mp4_dur, threshold=13.0) if mp4_dur > 0.6 else []
            visual_score = 100.0 if not tail_cuts else 72.0

            clarity_score = round(
                min(100.0, match["recall"] * 55.0 + rt["avg_prob"] * 30.0 + match["precision"] * 15.0),
                1,
            )
            loopability_score = float(edge.get("loopability_score", 75.0))
            meme_score, meme_notes = _score_memeability(
                clip,
                edge.get("duration_sec", mp4_dur),
                match["recall"],
                match["extra_trailing"],
            )
            overall = round(
                clarity_score * 0.35 + loopability_score * 0.30 + meme_score * 0.25 + visual_score * 0.10,
                1,
            )

            actions_taken: list[str] = []

            # Auto-refinement rules (only on rounds before the final verification pass;
            # never override manually verified trims marked with "[done:")
            is_manually_verified = "[done:" in clip.get("notes", "")
            if auto_fix and round_idx < max_rounds and not is_manually_verified:
                audio_end = float(clip.get("audio_end", clip["end"]))
                clip_start = float(clip["start"])
                clip_end = float(clip["end"])

                # Fix 1: Extra trailing words caught in round-trip Whisper!
                # ONLY trim when full phrase recall >= 0.90 (so we never chop off a misheard final word!)
                # and never trim earlier than raw_end + 0.06s.
                raw_end_floor = float(clip.get("raw_end", clip_start + 0.5)) + 0.06
                if (
                    match["recall"] >= 0.90
                    and match["extra_trailing"] >= 1
                    and len(rt["words"]) > match["extra_trailing"]
                ):
                    keep_count = len(rt["words"]) - match["extra_trailing"]
                    last_good_rel_end = rt["words"][keep_count - 1]["end"]
                    new_audio_end = round(max(raw_end_floor, clip_start + last_good_rel_end + 0.08), 3)
                    if new_audio_end < audio_end - 0.06 and new_audio_end > clip_start + 0.45:
                        clip["audio_end"] = new_audio_end
                        clip["end"] = round(min(clip_end, new_audio_end + 0.28), 3)
                        actions_taken.append(f"trimmed_trailing_words({audio_end:.2f}->{new_audio_end:.2f})")

                # Fix 2: Trailing noise spike or long silent tail on exported MP3 (never clip raw_end!)
                elif edge.get("trailing_spike") or edge.get("trailing_silence_sec", 0) > 0.35:
                    trim_by = 0.12 if edge.get("trailing_spike") else max(0.10, edge["trailing_silence_sec"] - 0.18)
                    new_audio_end = round(max(raw_end_floor, audio_end - trim_by), 3)
                    if new_audio_end < audio_end - 0.04 and new_audio_end > clip_start + 0.45:
                        clip["audio_end"] = new_audio_end
                        clip["end"] = round(min(clip_end, new_audio_end + 0.30), 3)
                        actions_taken.append(f"trimmed_trailing_noise(-{audio_end - new_audio_end:.2f}s)")

                # Fix 3: Scene cut inside trailing video stare
                if tail_cuts:
                    cut_rel = tail_cuts[0]
                    new_end = round(clip_start + cut_rel - 0.05, 3)
                    if new_end >= float(clip.get("audio_end", clip_end)) and new_end < clip_end - 0.04:
                        clip["end"] = new_end
                        actions_taken.append(f"trimmed_before_scene_cut({clip_end:.2f}->{new_end:.2f})")

                # Fix 4: Low clarity + gentle preset => bump cleanup preset
                if clarity_score < 72.0 and clip.get("cleanup_preset") == "gentle":
                    clip["cleanup_preset"] = PRESET_UPGRADE["gentle"]
                    actions_taken.append("upgraded_cleanup_preset(gentle->standard)")

                # Fix 5: Auto-cut genuinely garbled clips (audio-first rule: clarity < 45)
                # For core phrases, only auto-cut if at least one other active take remains.
                pid = clip["phrase_id"]
                can_cut_core = phrase_active_counts.get(pid, 1) > 1
                if (match["recall"] < 0.45 and clip.get("priority") != "core") or (
                    clarity_score < 45.0 and (clip.get("priority") != "core" or can_cut_core)
                ):
                    clip["status"] = "cut"
                    clip["notes"] = (
                        clip.get("notes", "")
                        + f" [auto-cut: low round-trip clarity {clarity_score:.1f}]"
                    ).strip()
                    phrase_active_counts[pid] = max(0, phrase_active_counts.get(pid, 1) - 1)
                    actions_taken.append(f"auto_cut_low_clarity({clarity_score:.1f})")

                if actions_taken:
                    clip["duration"] = round(float(clip["end"]) - float(clip["start"]), 2)
                    fixes_this_round += 1

            # Store audit scores right on the clip so the web UI & export sort by overall quality!
            audio_dur = float(edge.get("duration_sec", mp4_dur))
            notification_ready = (
                audio_dur <= 3.0
                and loopability_score >= 85.0
                and clarity_score >= 80.0
                and not edge.get("trailing_spike")
            )
            clip["audit"] = {
                "overall": overall,
                "clarity": clarity_score,
                "loopability": loopability_score,
                "memeability": meme_score,
                "visual": visual_score,
                "notification_ready": notification_ready,
                "heard_text": rt["heard_text"],
                "issues": [*edge.get("edge_issues", []), *meme_notes, *(["trailing_scene_cut"] if tail_cuts else [])],
            }
            if "quality" in clip:
                # Blend audit overall into quality_score so best takes bubble to #1 automatically
                clip["quality"]["quality_score"] = round(
                    clip["quality"].get("quality_score", overall) * 0.35 + overall * 0.65,
                    1,
                )

            verdict = "PASS" if overall >= 82.0 and not edge.get("trailing_spike") else ("WARN" if overall >= 65.0 else "REVIEW")
            round_results.append(
                {
                    "id": cid,
                    "phrase_label": clip["phrase_label"],
                    "expected_text": clip.get("spoken_text", ""),
                    "heard_text": rt["heard_text"],
                    "overall": overall,
                    "clarity": clarity_score,
                    "loopability": loopability_score,
                    "memeability": meme_score,
                    "visual": visual_score,
                    "edge": edge,
                    "match": match,
                    "actions_taken": actions_taken,
                    "verdict": verdict,
                }
            )

        # Audio-first ordering, single-word demotion, and 5-take active cap (valid extras -> 'reserve')
        if auto_fix and max_active_per_phrase > 0:
            by_phrase: dict[str, list[dict[str, Any]]] = {}
            for c in clips:
                if c.get("status", "keep") in ("starred", "keep"):
                    by_phrase.setdefault(c["phrase_id"], []).append(c)
            for pid, items in by_phrase.items():
                # Rank cleanly by: no trailing spike > multi-word (if multi-word takes exist) > audit overall
                has_multiword = any(len(normalize_phrase(x.get("spoken_text", ""))) > 1 for x in items)

                def _rank_key(x: dict[str, Any]) -> tuple[int, int, int, float]:
                    aud = x.get("audit") or {}
                    issues = aud.get("issues") or []
                    spiky = 1 if "trailing_noise_spike" in issues or "abrupt_hot_ending" in issues else 0
                    single_frag = (
                        1
                        if has_multiword and len(normalize_phrase(x.get("spoken_text", ""))) <= 1
                        else 0
                    )
                    # Prefer takes whose spoken words closely match the button's main label (so e.g.
                    # "a little bit of understanding" ranks #1 ahead of "so we understand what's happening")
                    label_toks = set(normalize_phrase(x.get("phrase_label", "")))
                    spoken_toks = set(normalize_phrase(x.get("spoken_text", "")))
                    label_overlap = len(label_toks & spoken_toks) / max(1, len(label_toks))
                    off_label = 0 if label_overlap >= 0.5 else 1
                    score = float(aud.get("overall", x.get("quality", {}).get("quality_score", 0)))
                    return (spiky, single_frag, off_label, -score)

                items.sort(key=_rank_key)

                # Deduplicate cross-video reused footage (same phrase + >= 65% context overlap across videos)
                kept_contexts: list[tuple[str, set[str]]] = []
                deduped_active: list[dict[str, Any]] = []
                for item in items:
                    ctx_toks = set(normalize_phrase(item.get("context_text", "")))
                    is_reused = False
                    if len(ctx_toks) >= 6:
                        for prev_vid, prev_toks in kept_contexts:
                            if prev_vid != item["video_id"]:
                                overlap = len(ctx_toks & prev_toks) / max(1, min(len(ctx_toks), len(prev_toks)))
                                if overlap >= 0.65:
                                    is_reused = True
                                    break
                    if is_reused:
                        if item.get("status") != "reserve":
                            item["status"] = "reserve"
                            item["notes"] = (
                                item.get("notes", "") + " [reserve: cross-video reused footage duplicate]"
                            ).strip()
                            fixes_this_round += 1
                    else:
                        kept_contexts.append((item["video_id"], ctx_toks))
                        deduped_active.append(item)

                # Re-star the single cleanest audio-first winner; demote stale stars on weaker takes
                for idx, item in enumerate(deduped_active):
                    if idx == 0:
                        if item.get("status") != "starred":
                            item["status"] = "starred"
                    elif idx < max_active_per_phrase:
                        # Demote single-word fragments into reserve if multi-word takes exist
                        if has_multiword and len(normalize_phrase(item.get("spoken_text", ""))) <= 1:
                            if item.get("status") != "reserve":
                                item["status"] = "reserve"
                                item["notes"] = (
                                    item.get("notes", "") + " [reserve: single-word fragment]"
                                ).strip()
                                fixes_this_round += 1
                        elif item.get("status") == "starred":
                            item["status"] = "keep"
                    else:
                        if item.get("status") != "reserve":
                            item["status"] = "reserve"
                            item["notes"] = (
                                item.get("notes", "") + " [reserve: preserved beyond active cap]"
                            ).strip()
                            fixes_this_round += 1

        CLIPS_FILE.write_text(json.dumps(clips_payload, indent=2) + "\n", encoding="utf-8")
        final_results = round_results
        total_fixes += fixes_this_round

        if auto_fix and fixes_this_round > 0 and round_idx < max_rounds:
            console.print(
                f"[yellow]Round {round_idx} auto-refined {fixes_this_round} clips — re-exporting changed clips...[/yellow]"
            )
            export_all(force=False)
        else:
            # Always re-write soundboard.json with updated audit scores / rankings
            export_all(force=False)
            break

    # Summary stats
    passed = sum(1 for r in final_results if r.get("verdict") == "PASS")
    warned = sum(1 for r in final_results if r.get("verdict") == "WARN")
    review = sum(1 for r in final_results if r.get("verdict") == "REVIEW")
    avg_overall = (
        round(sum(r.get("overall", 0) for r in final_results) / len(final_results), 1)
        if final_results
        else 0.0
    )
    avg_loop = (
        round(sum(r.get("loopability", 0) for r in final_results) / len(final_results), 1)
        if final_results
        else 0.0
    )

    report = {
        "rounds": rounds_run,
        "total_clips_audited": len(final_results),
        "total_auto_fixes": total_fixes,
        "summary": {
            "pass": passed,
            "warn": warned,
            "review": review,
            "avg_overall": avg_overall,
            "avg_loopability": avg_loop,
        },
        "clips": sorted(final_results, key=lambda r: r.get("overall", 0)),
    }
    AUDIT_REPORT_FILE.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")

    # Print concise table of lowest-scoring clips (if any) + overall summary
    table = Table(title=f"Step-0 Quality Audit Summary (Avg Overall: {avg_overall}, Avg Loopability: {avg_loop})")
    table.add_column("Metric", style="bold")
    table.add_column("Count / Value", justify="right")
    table.add_row("Total audited clips", str(len(final_results)))
    table.add_row("PASS (>= 82, clean tail)", f"[green]{passed}[/green]")
    table.add_row("WARN (65..81)", f"[yellow]{warned}[/yellow]")
    table.add_row("REVIEW (< 65)", f"[red]{review}[/red]")
    table.add_row("Auto-fixes applied", str(total_fixes))
    console.print(table)

    flagged = [r for r in final_results if r.get("verdict") != "PASS"][:10]
    if flagged:
        ft = Table(title="Clips Still Flagged for Attention (Lowest First)")
        ft.add_column("Phrase")
        ft.add_column("Score", justify="right")
        ft.add_column("Loop", justify="right")
        ft.add_column("Heard (Round-Trip)")
        ft.add_column("Issues")
        for r in flagged:
            ft.add_row(
                r["phrase_label"][:32],
                f"{r['overall']:.1f}",
                f"{r['loopability']:.1f}",
                r["heard_text"][:40],
                ", ".join(r["edge"].get("edge_issues", []))[:34],
            )
        console.print(ft)

    return report
