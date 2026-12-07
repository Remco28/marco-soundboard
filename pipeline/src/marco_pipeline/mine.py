"""Phrase mining, bonus Marco-ism discovery, and curation manifest generation."""

from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path
from typing import Any

from rich.console import Console

from .config import CANDIDATES_FILE, CLIPS_FILE, PHRASES_FILE, TRANSCRIPTS_DIR, ensure_dirs
from .ingest import get_video_path, load_video_metadata
from .quality import analyze_clip_audio
from .trim import compute_clean_boundaries

console = Console()

UK_US_MAP = {
    "flavour": "flavor",
    "flavours": "flavors",
    "flavouring": "flavoring",
    "colour": "color",
    "colours": "colors",
    "favourite": "favorite",
    "honour": "honor",
    "humour": "humor",
    "behaviour": "behavior",
    "centre": "center",
    "recognise": "recognize",
    "realise": "realize",
    "caramelise": "caramelize",
}

# Keywords used for discovering memorable bonus Marco-isms not yet in phrases.json
DISCOVERY_KEYWORDS = {
    "perfection",
    "philosophy",
    "arrogance",
    "humble",
    "emotion",
    "respect",
    "nature",
    "artist",
    "acidity",
    "flavor",
    "method",
    "technique",
    "knorr",
    "intense",
    "magnificent",
    "extraordinary",
    "honest",
    "truth",
    "choice",
    "simple",
    "frightened",
    "magic",
    "soul",
    "discipline",
    "patience",
    "garbage",
    "nonsense",
    "rubbish",
    "beautiful",
    "wonderful",
    "generous",
    "mean",
    "meanness",
    "eating",
}


def normalize_token(token: str) -> str:
    """Normalize a single spoken word for reliable pattern matching."""
    t = token.lower().strip()
    # Keep internal apostrophe initially to distinguish contractions, then strip punctuation
    t = t.replace("\u2019", "'").replace("\u2018", "'")
    t = re.sub(r"[^a-z0-9']", "", t)
    t = t.strip("'")
    # Collapse common contractions so "it's" and "its" both match
    t_no_apos = t.replace("'", "")
    return UK_US_MAP.get(t_no_apos, t_no_apos)


def normalize_phrase(text: str) -> list[str]:
    return [tok for tok in (normalize_token(w) for w in text.split()) if tok]


def make_clip_id(phrase_id: str, video_id: str, start: float) -> str:
    """Stable deterministic clip ID based on phrase, source video, and timestamp."""
    key = f"{phrase_id}:{video_id}:{int(round(start * 10))}"
    short_hash = hashlib.sha1(key.encode("utf-8")).hexdigest()[:6]
    return f"{phrase_id}__{video_id}_{int(start):04d}_{short_hash}"


def load_phrases() -> list[dict[str, Any]]:
    data = json.loads(PHRASES_FILE.read_text(encoding="utf-8"))
    return data.get("phrases", [])


def _flatten_words(transcript: dict[str, Any]) -> list[dict[str, Any]]:
    """Build a flat word timeline with normalized tokens and segment references."""
    flat: list[dict[str, Any]] = []
    for seg_idx, seg in enumerate(transcript.get("segments", [])):
        seg_text = seg.get("text", "").strip()
        no_speech = float(seg.get("no_speech_prob", 0.05))
        words = seg.get("words") or []
        for w in words:
            norm = normalize_token(w.get("word", ""))
            if not norm:
                continue
            w_start = float(w["start"])
            w_end = float(w["end"])
            # Guard against Whisper stretching a single word across long silent cooking pauses
            if w_end - w_start > 2.2:
                w_start = max(w_start, w_end - 0.75)
            flat.append(
                {
                    "raw": w.get("word", "").strip(),
                    "norm": norm,
                    "start": w_start,
                    "end": w_end,
                    "prob": float(w.get("probability", 0.85)),
                    "seg_idx": seg_idx,
                    "seg_text": seg_text,
                    "no_speech_prob": no_speech,
                }
            )
    return flat


def _find_pattern_hits(
    words: list[dict[str, Any]],
    phrases: list[dict[str, Any]],
    video_id: str,
    video_duration: float,
    video_path: Path | None = None,
) -> list[dict[str, Any]]:
    """Find all target phrase matches in a single video's word stream."""
    raw_hits: list[dict[str, Any]] = []
    n_words = len(words)

    # Pre-tokenize patterns sorted longest-first
    compiled: list[tuple[dict[str, Any], list[str], str]] = []
    for ph in phrases:
        for pat in ph.get("patterns", []):
            toks = normalize_phrase(pat)
            if toks:
                compiled.append((ph, toks, pat))
    compiled.sort(key=lambda item: len(item[1]), reverse=True)

    norms = [w["norm"] for w in words]

    for ph, pat_toks, pat_str in compiled:
        plen = len(pat_toks)
        if plen > n_words:
            continue
        for i in range(n_words - plen + 1):
            if norms[i : i + plen] != pat_toks:
                continue
            # Ensure matched words don't span a massive pause (> 2.2s gap between consecutive words)
            span_words = words[i : i + plen]
            max_gap = max(
                (span_words[k + 1]["start"] - span_words[k]["end"] for k in range(plen - 1)),
                default=0.0,
            )
            if max_gap > 2.2:
                continue

            raw_start = span_words[0]["start"]
            raw_end = span_words[-1]["end"]
            pad_before = float(ph.get("pad_before", 0.15))
            pad_after = float(ph.get("pad_after", 0.8))

            # Smart energy-envelope & scene-cut trimming (eliminates trailing noise!)
            prev_end = words[i - 1]["end"] if i > 0 else 0.0
            next_start = words[i + plen]["start"] if i + plen < n_words else video_duration

            if video_path is not None and video_path.exists():
                bounds = compute_clean_boundaries(
                    video_path=video_path,
                    raw_start=raw_start,
                    raw_end=raw_end,
                    prev_word_end=prev_end,
                    next_word_start=next_start,
                    video_duration=video_duration,
                    max_pad_before=min(0.12, pad_before),
                    max_pad_after_audio=0.22,
                    max_pad_after_video=min(0.55, pad_after),
                )
                clip_start = bounds["start"]
                audio_end = bounds["audio_end"]
                clip_end = bounds["end"]
                trim_reason = bounds["trim_reason"]
            else:
                if raw_start - prev_end < pad_before:
                    clip_start = max(0.0, raw_start - min(0.08, max(0.02, (raw_start - prev_end) * 0.6)))
                else:
                    clip_start = max(0.0, raw_start - pad_before)
                gap_after = max(0.0, next_start - raw_end)
                audio_end = min(video_duration, raw_end + min(0.22, max(0.12, gap_after * 0.7)))
                clip_end = min(video_duration, raw_end + min(pad_after, max(0.22, gap_after * 0.82)))
                trim_reason = "timestamp_only"

            avg_prob = sum(w["prob"] for w in span_words) / plen
            avg_no_speech = sum(w["no_speech_prob"] for w in span_words) / plen
            spoken_text = " ".join(w["raw"] for w in span_words).strip()
            ctx_lo = max(0, i - 10)
            ctx_hi = min(n_words, i + plen + 10)
            context_snippet = " ".join(w["raw"] for w in words[ctx_lo:ctx_hi]).strip()
            if ctx_lo > 0:
                context_snippet = "…" + context_snippet
            if ctx_hi < n_words:
                context_snippet = context_snippet + "…"

            raw_hits.append(
                {
                    "phrase_id": ph["id"],
                    "phrase_label": ph["label"],
                    "category": ph.get("category", "General"),
                    "priority": ph.get("priority", "core"),
                    "matched_pattern": pat_str,
                    "pattern_len": plen,
                    "word_start_idx": i,
                    "word_end_idx": i + plen,
                    "video_id": video_id,
                    "raw_start": round(raw_start, 3),
                    "raw_end": round(raw_end, 3),
                    "start": round(clip_start, 3),
                    "audio_end": round(audio_end, 3),
                    "end": round(clip_end, 3),
                    "trim_reason": trim_reason,
                    "spoken_text": spoken_text,
                    "context_text": context_snippet,
                    "whisper_confidence": avg_prob,
                    "no_speech_prob": avg_no_speech,
                }
            )

    # Deduplicate overlapping hits (prefer longest pattern, then core over bonus)
    raw_hits.sort(
        key=lambda h: (
            0 if h["priority"] == "core" else 1,
            -h["pattern_len"],
            h["raw_start"],
        )
    )
    accepted: list[dict[str, Any]] = []
    for hit in raw_hits:
        overlaps = False
        for acc in accepted:
            if not (hit["word_end_idx"] <= acc["word_start_idx"] or hit["word_start_idx"] >= acc["word_end_idx"]):
                overlaps = True
                break
        if not overlaps:
            accepted.append(hit)

    accepted.sort(key=lambda h: h["start"])
    return accepted


def _discover_bonus_gems(
    transcript: dict[str, Any],
    existing_hits: list[dict[str, Any]],
    video_id: str,
    video_duration: float,
    video_path: Path | None = None,
) -> list[dict[str, Any]]:
    """Find short, punchy standalone Marco quotes that weren't in phrases.json yet."""
    gems: list[dict[str, Any]] = []
    occupied_spans = [(h["raw_start"] - 0.5, h["raw_end"] + 0.5) for h in existing_hits]

    for seg in transcript.get("segments", []):
        text = seg.get("text", "").strip()
        words = seg.get("words") or []
        if not text or not words:
            continue

        # Split segment into sentence-like chunks using punctuation on words
        sentences: list[list[dict[str, Any]]] = []
        current: list[dict[str, Any]] = []
        for w in words:
            current.append(w)
            wtext = w.get("word", "").strip()
            if wtext.endswith((".", "!", "?")):
                sentences.append(current)
                current = []
        if current:
            sentences.append(current)

        for sent in sentences:
            if not (3 <= len(sent) <= 13):
                continue
            s_start = float(sent[0]["start"])
            s_end = float(sent[-1]["end"])
            dur = s_end - s_start
            if not (1.1 <= dur <= 6.2):
                continue

            # Skip if it overlaps an already-matched target phrase
            if any(not (s_end < a or s_start > b) for a, b in occupied_spans):
                continue

            norms = [normalize_token(w.get("word", "")) for w in sent]
            matched_kws = [k for k in norms if k in DISCOVERY_KEYWORDS]
            if not matched_kws:
                continue

            avg_prob = sum(float(w.get("probability", 0.8)) for w in sent) / len(sent)
            if avg_prob < 0.78:
                continue

            sent_text = " ".join(w.get("word", "").strip() for w in sent).strip()
            # Clean leading conjunctions/ellipsis-like fragments and dangling clause endings
            if sent_text[0].islower() and not sent_text.lower().startswith(("it's", "that's", "you")):
                continue
            dangling_endings = (
                "the", "a", "an", "for", "of", "to", "in", "on", "with", "and", "or", "but",
                "is", "are", "was", "were", "very", "quite", "so", "for the simple",
            )
            cleaned_lower = sent_text.lower().rstrip(".,!?")
            if any(cleaned_lower.endswith(" " + d) or cleaned_lower == d for d in dangling_endings):
                continue

            slug_base = re.sub(r"[^a-z0-9]+", "-", sent_text.lower()).strip("-")[:36]
            phrase_id = f"gem-{slug_base}"
            if video_path is not None and video_path.exists():
                bounds = compute_clean_boundaries(
                    video_path=video_path,
                    raw_start=s_start,
                    raw_end=s_end,
                    prev_word_end=max(0.0, s_start - 0.25),
                    next_word_start=min(video_duration, s_end + 0.6),
                    video_duration=video_duration,
                    max_pad_before=0.10,
                    max_pad_after_audio=0.22,
                    max_pad_after_video=0.45,
                )
                clip_start = bounds["start"]
                audio_end = bounds["audio_end"]
                clip_end = bounds["end"]
                trim_reason = bounds["trim_reason"]
            else:
                clip_start = max(0.0, s_start - 0.12)
                audio_end = min(video_duration, s_end + 0.20)
                clip_end = min(video_duration, s_end + 0.45)
                trim_reason = "timestamp_only"

            gems.append(
                {
                    "phrase_id": phrase_id,
                    "phrase_label": sent_text.rstrip(".,"),
                    "category": "Discovered Gems",
                    "priority": "discovered",
                    "matched_pattern": f"keyword:{matched_kws[0]}",
                    "video_id": video_id,
                    "raw_start": round(s_start, 3),
                    "raw_end": round(s_end, 3),
                    "start": round(clip_start, 3),
                    "audio_end": round(audio_end, 3),
                    "end": round(clip_end, 3),
                    "trim_reason": trim_reason,
                    "spoken_text": sent_text,
                    "context_text": text if len(text) <= 220 else sent_text,
                    "whisper_confidence": avg_prob,
                    "no_speech_prob": float(seg.get("no_speech_prob", 0.05)),
                }
            )
            occupied_spans.append((s_start, s_end))

    return gems


def mine_all(max_gems_per_video: int = 8) -> dict[str, Any]:
    """Mine all transcripts, score audio quality, and update candidates.json + clips.json."""
    ensure_dirs()
    phrases = load_phrases()

    # Load existing clips.json so manual edits/status choices are NEVER lost
    existing_clips_by_id: dict[str, dict[str, Any]] = {}
    if CLIPS_FILE.exists():
        prev = json.loads(CLIPS_FILE.read_text(encoding="utf-8"))
        for c in prev.get("clips", []):
            existing_clips_by_id[c["id"]] = c

    transcript_files = sorted(TRANSCRIPTS_DIR.glob("*.json"))
    if not transcript_files:
        console.print("[yellow]No transcripts found in work/transcripts/. Run `marco transcribe` first.[/yellow]")
        return {"candidates": [], "clips": []}

    all_candidates: list[dict[str, Any]] = []

    for tf in transcript_files:
        transcript = json.loads(tf.read_text(encoding="utf-8"))
        vid = transcript["video_id"]
        vpath = get_video_path(vid)
        meta = load_video_metadata(vid)
        v_dur = float(transcript.get("duration") or meta.get("duration") or 0.0)

        words = _flatten_words(transcript)
        hits = _find_pattern_hits(words, phrases, vid, v_dur, video_path=vpath)
        gems = _discover_bonus_gems(transcript, hits, vid, v_dur, video_path=vpath)

        console.print(
            f"[cyan]{vid}[/cyan] ({meta['title'][:55]}): "
            f"[bold]{len(hits)}[/bold] target phrase hits, [bold]{len(gems)}[/bold] discovered gems"
        )

        # Score all target hits
        scored_hits: list[dict[str, Any]] = []
        for h in hits:
            q = analyze_clip_audio(
                vpath,
                h["start"],
                h["audio_end"],
                whisper_confidence=h["whisper_confidence"],
                no_speech_prob=h["no_speech_prob"],
            )
            clip_id = make_clip_id(h["phrase_id"], vid, h["raw_start"])
            scored_hits.append(
                {
                    "id": clip_id,
                    "phrase_id": h["phrase_id"],
                    "phrase_label": h["phrase_label"],
                    "category": h["category"],
                    "priority": h["priority"],
                    "matched_pattern": h["matched_pattern"],
                    "video_id": vid,
                    "video_title": meta["title"],
                    "video_channel": meta["channel"],
                    "video_url": meta["webpage_url"],
                    "raw_start": h["raw_start"],
                    "raw_end": h["raw_end"],
                    "start": h["start"],
                    "audio_end": h["audio_end"],
                    "end": h["end"],
                    "duration": round(h["end"] - h["start"], 2),
                    "audio_duration": round(h["audio_end"] - h["start"], 2),
                    "trim_reason": h.get("trim_reason", ""),
                    "spoken_text": h["spoken_text"],
                    "context_text": h["context_text"],
                    "cleanup_preset": q["suggested_preset"],
                    "quality": q,
                }
            )

        # Score discovered gems and keep top N per video so we have rich variety without junk
        scored_gems: list[dict[str, Any]] = []
        for g in gems:
            q = analyze_clip_audio(
                vpath,
                g["start"],
                g["audio_end"],
                whisper_confidence=g["whisper_confidence"],
                no_speech_prob=g["no_speech_prob"],
            )
            clip_id = make_clip_id(g["phrase_id"], vid, g["raw_start"])
            scored_gems.append(
                {
                    "id": clip_id,
                    "phrase_id": g["phrase_id"],
                    "phrase_label": g["phrase_label"],
                    "category": g["category"],
                    "priority": g["priority"],
                    "matched_pattern": g["matched_pattern"],
                    "video_id": vid,
                    "video_title": meta["title"],
                    "video_channel": meta["channel"],
                    "video_url": meta["webpage_url"],
                    "raw_start": g["raw_start"],
                    "raw_end": g["raw_end"],
                    "start": g["start"],
                    "audio_end": g["audio_end"],
                    "end": g["end"],
                    "duration": round(g["end"] - g["start"], 2),
                    "audio_duration": round(g["audio_end"] - g["start"], 2),
                    "trim_reason": g.get("trim_reason", ""),
                    "spoken_text": g["spoken_text"],
                    "context_text": g["context_text"],
                    "cleanup_preset": q["suggested_preset"],
                    "quality": q,
                }
            )

        scored_gems.sort(key=lambda x: x["quality"]["quality_score"], reverse=True)
        all_candidates.extend(scored_hits)
        all_candidates.extend(scored_gems[:max_gems_per_video])

    # Sort all candidates cleanly by phrase_id, then quality score descending
    all_candidates.sort(
        key=lambda c: (
            0 if c["priority"] == "core" else (1 if c["priority"] == "bonus" else 2),
            c["phrase_id"],
            -c["quality"]["quality_score"],
        )
    )

    CANDIDATES_FILE.write_text(
        json.dumps({"count": len(all_candidates), "candidates": all_candidates}, indent=2) + "\n",
        encoding="utf-8",
    )

    # Merge into clips.json: preserve existing manual curation, add newly discovered clips as "keep"
    merged_clips: list[dict[str, Any]] = []
    seen_ids: set[str] = set()

    # Track best variation per phrase so the top take gets auto-starred on first run
    best_seen_phrase: set[str] = set()

    for cand in all_candidates:
        cid = cand["id"]
        seen_ids.add(cid)
        if cid in existing_clips_by_id:
            prev_clip = existing_clips_by_id[cid]
            # Keep user's edits (status, start, end, cleanup_preset, phrase_label, notes)
            merged = {**cand, **prev_clip}
            merged["quality"] = cand["quality"]
            merged["duration"] = round(float(merged["end"]) - float(merged["start"]), 2)
            merged_clips.append(merged)
        else:
            is_first_best = cand["phrase_id"] not in best_seen_phrase and cand["priority"] == "core"
            best_seen_phrase.add(cand["phrase_id"])
            merged_clips.append(
                {
                    **cand,
                    "status": "starred" if is_first_best else "keep",
                    "notes": "",
                }
            )

    # Keep any manually added custom clips that weren't auto-mined
    for cid, prev_clip in existing_clips_by_id.items():
        if cid not in seen_ids:
            merged_clips.append(prev_clip)

    clips_payload = {
        "schema_version": 1,
        "instructions": (
            "Edit status ('starred', 'keep', 'cut'), start/end timestamps, or cleanup_preset "
            "('gentle', 'standard', 'kitchen_heavy', 'raw'), then run `uv run marco export`."
        ),
        "clips": merged_clips,
    }
    CLIPS_FILE.write_text(json.dumps(clips_payload, indent=2) + "\n", encoding="utf-8")

    console.print(
        f"[bold green]Mining complete![/bold green] "
        f"{len(all_candidates)} candidates saved to data/candidates.json, "
        f"{len(merged_clips)} clips in data/clips.json."
    )
    return {"candidates": all_candidates, "clips": merged_clips}
